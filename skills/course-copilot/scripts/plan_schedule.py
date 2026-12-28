#!/usr/bin/env python3
"""Fit course tasks into the free time around a calendar.

Usage: plan_schedule.py input.json [--out plan.json] [--ics plan.ics]

Input format: see references/planner-input.md. Standard library only (3.9+).
"""
import argparse
import hashlib
import json
import math
import sys
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
UTC = timezone.utc
MIN_CHUNK = 10  # never start a splittable task for less than this, unless it finishes it


def mins(delta):
    return int(delta.total_seconds() // 60)


def local_dt(day, hhmm, tz):
    """Wall-clock time on a day, as UTC. '24:00' means the next midnight."""
    h, m = (int(x) for x in hhmm.split(":"))
    if h == 24:
        day, h = day + timedelta(days=1), 0
    return datetime.combine(day, time(h, m), tzinfo=tz).astimezone(UTC)


def parse_when(value, tz):
    """ISO datetime or date, as UTC. Values without an offset are in the user's timezone."""
    if len(value) == 10:
        return local_dt(date.fromisoformat(value), "00:00", tz)
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=tz)
    return parsed.astimezone(UTC)


def ceil_to_5(moment):
    base = moment.replace(second=0, microsecond=0)
    if base < moment:
        base += timedelta(minutes=1)
    return base + timedelta(minutes=-base.minute % 5)


def merge(intervals):
    out = []
    for start, end in sorted(intervals):
        if end <= start:
            continue
        if out and start <= out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], end))
        else:
            out.append((start, end))
    return out


def subtract(window, busy):
    start, end = window
    free = []
    for b_start, b_end in busy:
        if b_end <= start or b_start >= end:
            continue
        if b_start > start:
            free.append((start, b_start))
        start = max(start, b_end)
    if start < end:
        free.append((start, end))
    return free


def free_slots(cfg, tz, now, first, last, min_session):
    buffer = timedelta(minutes=cfg.get("buffer_minutes", 10))
    busy = []
    for event in cfg.get("busy", []):
        start, end = parse_when(event["start"], tz), parse_when(event["end"], tz)
        whole_day = len(event["start"]) == 10
        busy.append((start, end) if whole_day else (start - buffer, end + buffer))
    busy = merge(busy)
    slots, day = [], first
    while day <= last:
        windows = []
        for w_start, w_end in cfg["windows"].get(DAYS[day.weekday()], []):
            start, end = local_dt(day, w_start, tz), local_dt(day, w_end, tz)
            if end <= start:  # window runs past midnight
                end = local_dt(day + timedelta(days=1), w_end, tz)
            windows.append((max(start, now), end))
        for window in merge(windows):
            for start, end in subtract(window, busy):
                start = ceil_to_5(start)
                if mins(end - start) >= min_session:
                    slots.append((day, start, end))
        day += timedelta(days=1)
    return slots


def plan(cfg):
    tz = ZoneInfo(cfg["timezone"])
    now = parse_when(cfg["now"], tz) if cfg.get("now") else datetime.now(UTC)
    first = max(date.fromisoformat(cfg["start_date"]), now.astimezone(tz).date())
    target = date.fromisoformat(cfg["target_date"]) if cfg.get("target_date") else None
    calendar_until = date.fromisoformat(cfg["calendar_until"])
    min_s = cfg.get("session_min_minutes", 25)
    max_s = cfg.get("session_max_minutes", 60)
    rest = cfg.get("break_minutes", 10)
    day_cap = cfg.get("daily_max_minutes", 120)
    week_cap = cfg.get("weekly_max_minutes") or 10 ** 9
    pace = cfg.get("pace_multiplier", 1.2)
    if not 0 < min_s <= max_s:
        raise ValueError("session_min_minutes must be positive and no larger than session_max_minutes")
    unknown = set(cfg["windows"]) - set(DAYS)
    if unknown:
        raise ValueError(f"unknown days in windows: {sorted(unknown)}; use {DAYS}")

    queue = []
    for task in cfg["tasks"]:
        need = max(1, math.ceil(task["minutes"] * pace))
        queue.append({"task": task, "left": need, "split": task.get("splittable", True)})
    needed = sum(q["left"] for q in queue)

    slots = free_slots(cfg, tz, now, first, calendar_until, min_s)
    sessions, day_used, week_used, unplaced, finished = [], {}, {}, [], {}

    def session_limit(day, cursor, end, item):
        """Longest session allowed here. A long unsplittable task may exceed session_max."""
        length = max_s if item["split"] else max(max_s, item["left"])
        week = day - timedelta(days=day.weekday())
        return min(length, mins(end - cursor), day_cap - day_used.get(day, 0),
                   week_cap - week_used.get(week, 0))

    def drop_impossible(remaining):
        """Set aside unsplittable tasks no remaining slot can hold, so they don't block the rest."""
        longest = max((mins(e - s) for _, s, e in remaining), default=0)
        ceiling = min(longest, day_cap, week_cap)
        for item in [q for q in queue if not q["split"] and q["left"] > ceiling]:
            queue.remove(item)
            unplaced.append({"id": item["task"]["id"], "title": item["task"]["title"],
                             "minutes": item["left"],
                             "reason": f"needs {item['left']} min in one sitting; "
                                       f"the longest remaining is {max(0, ceiling)} min"})

    drop_impossible(slots)
    for index, (day, start, end) in enumerate(slots):
        drop_impossible(slots[index:])
        cursor = start
        while queue:
            limit = session_limit(day, cursor, end, queue[0])
            if limit < min_s:
                break
            items, used = [], 0
            while queue:
                item, room = queue[0], limit - used
                if item["left"] <= room:
                    take = item["left"]
                elif item["split"] and room >= MIN_CHUNK:
                    take = room
                    if item["left"] - take < MIN_CHUNK:  # avoid leaving a tiny remainder
                        take = item["left"] - MIN_CHUNK
                    if take < MIN_CHUNK:
                        break
                else:
                    break
                item["left"] -= take
                used += take
                items.append({"id": item["task"]["id"], "title": item["task"]["title"],
                              "minutes": take, "completes": item["left"] == 0})
                if item["left"]:
                    break
                finished[item["task"]["id"]] = cursor + timedelta(minutes=used)
                queue.pop(0)
            if not items:
                break  # the next task must be done in one sitting and needs a longer slot
            stop = cursor + timedelta(minutes=used)
            sessions.append({"start": cursor.astimezone(tz).isoformat(),
                             "end": stop.astimezone(tz).isoformat(),
                             "minutes": used, "items": items})
            week = day - timedelta(days=day.weekday())
            day_used[day] = day_used.get(day, 0) + used
            week_used[week] = week_used.get(week, 0) + used
            cursor = ceil_to_5(stop + timedelta(minutes=rest))
        if not queue:
            break

    for item in queue:
        unplaced.append({"id": item["task"]["id"], "title": item["task"]["title"],
                         "minutes": item["left"], "reason": "ran out of free time before "
                         f"{calendar_until.isoformat()}"})

    late = []
    for task in cfg["tasks"]:
        done = finished.get(task["id"])
        if task.get("due") and done:
            due = parse_when(task["due"], tz)
            if len(task["due"]) == 10:  # a bare date means the end of that day
                due = local_dt(date.fromisoformat(task["due"]), "24:00", tz)
            if done > due:
                late.append({"id": task["id"], "title": task["title"], "due": task["due"],
                             "planned_finish": done.astimezone(tz).isoformat()})

    finish = datetime.fromisoformat(sessions[-1]["end"]).date() if sessions and not unplaced else None
    after_target = 0
    if target:
        after_target = sum(s["minutes"] for s in sessions
                           if datetime.fromisoformat(s["start"]).date() > target)
        after_target += sum(u["minutes"] for u in unplaced)
    return {
        "summary": {
            "sessions": len(sessions),
            "needed_minutes": needed,
            "scheduled_minutes": sum(s["minutes"] for s in sessions),
            "finish_date": finish.isoformat() if finish else None,
            "target_date": target.isoformat() if target else None,
            "meets_target": bool(finish and finish <= target) if target else None,
            "minutes_past_target": after_target,
        },
        "sessions": sessions, "unplaced": unplaced, "late": late,
    }


def ics_escape(text):
    return (text.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,")
            .replace("\r", "").replace("\n", "\\n"))


def fold(line):
    """iCalendar lines are at most 75 bytes; longer ones continue after CRLF + space."""
    out, current = [], ""
    for ch in line:
        if len((current + ch).encode()) > 74:
            out.append(current)
            current = " "
        current += ch
    return "\r\n".join(out + [current])


def to_ics(result, course):
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//course-copilot//EN"]
    for s in result["sessions"]:
        start, end = (datetime.fromisoformat(s[k]).astimezone(UTC).strftime("%Y%m%dT%H%M%SZ")
                      for k in ("start", "end"))
        uid = hashlib.sha1(f"{course}|{start}".encode()).hexdigest()[:20]
        body = "\n".join(f"- {i['title']} ({i['minutes']} min)" for i in s["items"])
        lines += ["BEGIN:VEVENT", f"UID:{uid}@course-copilot", f"DTSTAMP:{stamp}",
                  f"DTSTART:{start}", f"DTEND:{end}",
                  "SUMMARY:" + ics_escape(f"Study: {course}"),
                  "DESCRIPTION:" + ics_escape(body), "END:VEVENT"]
    lines.append("END:VCALENDAR")
    return "\r\n".join(fold(line) for line in lines) + "\r\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input")
    parser.add_argument("--out", help="write the plan here instead of printing it")
    parser.add_argument("--ics", help="also write an importable calendar file")
    args = parser.parse_args()
    with open(args.input, encoding="utf-8") as f:
        cfg = json.load(f)
    try:
        result = plan(cfg)
    except (KeyError, ValueError) as err:
        sys.exit(f"Invalid planner input: {err!r}")
    text = json.dumps(result, indent=2, ensure_ascii=False)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(text + "\n")
        print(json.dumps(result["summary"], indent=2))
    else:
        print(text)
    if args.ics:
        with open(args.ics, "w", encoding="utf-8", newline="") as f:
            f.write(to_ics(result, cfg.get("course", "Course")))


if __name__ == "__main__":
    main()
