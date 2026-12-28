import random, sys, unittest
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
sys.path.insert(0, str(Path(__file__).parent.parent / "skills/course-copilot/scripts"))
import plan_schedule as p

ALL = {d: [["19:00", "21:30"]] for d in p.DAYS}
def cfg(**k):
    c = dict(course="C", timezone="America/New_York", start_date="2027-01-04", calendar_until="2027-01-31",
             now="2027-01-01T00:00", windows=ALL, busy=[], pace_multiplier=1,
             tasks=[dict(id="a", title="A", minutes=50)])
    c.update(k); return c
def T(s): return datetime.fromisoformat(s)

class Planner(unittest.TestCase):
    def test_simple(self):
        s = p.plan(cfg())["sessions"]
        self.assertEqual(s[0]["start"], "2027-01-04T19:00:00-05:00"); self.assertEqual(s[0]["minutes"], 50)
    def test_busy_buffer_and_other_timezone(self):
        r = p.plan(cfg(busy=[dict(start="2027-01-05T00:00:00Z", end="2027-01-05T01:00:00Z")]))
        self.assertEqual(r["sessions"][0]["start"], "2027-01-04T20:10:00-05:00")
    def test_all_day_exclusive_end(self):
        r = p.plan(cfg(busy=[dict(start="2027-01-04", end="2027-01-05")]))
        self.assertEqual(r["sessions"][0]["start"], "2027-01-05T19:00:00-05:00")
    def test_skips_past_time_today(self):
        r = p.plan(cfg(now="2027-01-04T19:32"))
        self.assertEqual(r["sessions"][0]["start"], "2027-01-04T19:35:00-05:00")
    def test_impossible_quiz_does_not_block(self):
        r = p.plan(cfg(tasks=[dict(id="q", title="Q", minutes=300, splittable=False), dict(id="a", title="A", minutes=30)]))
        self.assertEqual([u["id"] for u in r["unplaced"]], ["q"]); self.assertEqual(len(r["sessions"]), 1)
    def test_long_quiz_one_sitting(self):
        r = p.plan(cfg(tasks=[dict(id="q", title="Q", minutes=90, splittable=False)]))
        self.assertEqual([s["minutes"] for s in r["sessions"]], [90])
    def test_target_and_due(self):
        r = p.plan(cfg(target_date="2027-01-05", tasks=[dict(id="a", title="A", minutes=360, due="2027-01-05")]))
        self.assertFalse(r["summary"]["meets_target"]); self.assertEqual(r["summary"]["minutes_past_target"], 120)
        self.assertEqual(len(r["late"]), 1)
    def test_dst_keeps_wall_clock(self):
        r = p.plan(cfg(start_date="2027-03-13", calendar_until="2027-03-20", daily_max_minutes=60,
                       tasks=[dict(id="a", title="A", minutes=120)]))
        self.assertEqual([s["start"][11:] for s in r["sessions"]], ["19:00:00-05:00", "19:00:00-04:00"])
    def test_midnight_window(self):
        r = p.plan(cfg(windows={"mon": [["23:30", "00:30"]]}))
        self.assertEqual(r["sessions"][0]["end"], "2027-01-05T00:20:00-05:00")
    def test_ics(self):
        r = p.plan(cfg(tasks=[dict(id="a", title="Loops, lists; é" * 12, minutes=30)]))
        out = p.to_ics(r, "C")
        self.assertTrue(all(len(l.encode()) <= 75 for l in out.split("\r\n")))
        self.assertIn("DTSTART:20270105T000000Z", out)
    def test_quiz_whose_only_slot_is_used_does_not_block(self):
        w = {"mon": [["19:00", "21:00"]], "tue": [["19:00", "20:00"]]}
        r = p.plan(cfg(windows=w, calendar_until="2027-01-06", tasks=[dict(id="a", title="A", minutes=60),
            dict(id="q", title="Q", minutes=90, splittable=False), dict(id="b", title="B", minutes=30)]))
        self.assertEqual([u["id"] for u in r["unplaced"]], ["q"])
        self.assertEqual(r["sessions"][-1]["items"][0]["id"], "b")
    def test_random_invariants(self):
        tz = ZoneInfo("America/New_York")
        for seed in range(1500):
            g = random.Random(seed)
            busy = []
            for _ in range(g.randint(0, 40)):
                b = datetime(2027, 3, 1, tzinfo=tz) + timedelta(minutes=g.randint(0, 28*1440))
                busy.append(dict(start=b.isoformat(), end=(b + timedelta(minutes=g.randint(5, 300))).isoformat()))
            tasks = [dict(id=str(i), title=str(i), minutes=g.randint(1, 150), splittable=g.random() < .7) for i in range(g.randint(1, 25))]
            c = cfg(start_date="2027-03-01", calendar_until="2027-03-28", now="2027-02-28T00:00", busy=busy, tasks=tasks,
                    weekly_max_minutes=g.choice([None, 300]))
            r = p.plan(c); days, weeks, placed, prev = {}, {}, {}, None
            for s in r["sessions"]:
                a, b = T(s["start"]), T(s["end"])
                self.assertEqual((b - a).total_seconds() / 60, s["minutes"], seed)
                self.assertTrue("19:00" <= a.strftime("%H:%M") and b.strftime("%H:%M") <= "21:30", seed)
                for x in busy:
                    self.assertTrue(b + timedelta(minutes=10) <= T(x["start"]) or a >= T(x["end"]) + timedelta(minutes=10), seed)
                if prev: self.assertGreaterEqual(a, prev + timedelta(minutes=10), seed)
                prev = b; days[a.date()] = days.get(a.date(), 0) + s["minutes"]
                w = a.isocalendar()[:2]; weeks[w] = weeks.get(w, 0) + s["minutes"]
                for i in s["items"]: placed.setdefault(i["id"], []).append(i["minutes"])
            self.assertLessEqual(max(days.values(), default=0), 120, seed)
            if c["weekly_max_minutes"]: self.assertLessEqual(max(weeks.values(), default=0), 300, seed)
            left = {u["id"]: u["minutes"] for u in r["unplaced"]}
            for t in tasks:
                self.assertEqual(sum(placed.get(t["id"], [])) + left.get(t["id"], 0), t["minutes"], seed)
                if not t["splittable"]: self.assertLessEqual(len(placed.get(t["id"], [])), 1, seed)
unittest.main()
