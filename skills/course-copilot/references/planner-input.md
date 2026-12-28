# Planner input

```json
{
  "course": "Machine Learning Basics",
  "timezone": "America/New_York",
  "start_date": "2027-01-04",
  "target_date": "2027-02-15",
  "calendar_until": "2027-03-01",
  "windows": {"mon": [["19:00", "21:30"]], "sat": [["10:00", "13:00"]]},
  "busy": [
    {"start": "2027-01-04T19:00:00-05:00", "end": "2027-01-04T20:00:00-05:00"},
    {"start": "2027-01-09", "end": "2027-01-10"}
  ],
  "tasks": [
    {"id": "m1-v1", "title": "Intro video", "minutes": 12},
    {"id": "m1-q", "title": "Module 1 graded quiz", "minutes": 30, "splittable": false, "due": "2027-01-17"}
  ]
}
```

| Field | Meaning | Default |
|---|---|---|
| `calendar_until` | Last day the calendar was read for. Nothing is planned after it. | required |
| `target_date` | Date the user wants to finish by | none |
| `windows` | Study hours by day (`mon`-`sun`). Omitted days get nothing. `24:00` is midnight. | required |
| `busy` | Date-only entries block whole days, and `end` is exclusive: Jan 9 to 10 blocks only the 9th. | none |
| `tasks` | In study order; the order is kept | required |
| `splittable` | `false` for anything done in one sitting, such as a timed quiz | `true` |
| `due` | Date or datetime of a course deadline | none |
| `session_min_minutes`, `session_max_minutes` | Time available needed to start a session, and its longest length. A one-sitting task may run longer. | 25, 60 |
| `break_minutes` | Gap between sessions | 10 |
| `buffer_minutes` | Gap around timed events | 10 |
| `daily_max_minutes` | Study limit per day | 120 |
| `weekly_max_minutes` | Study limit per week, Monday to Sunday | none |
| `pace_multiplier` | Extra time for pausing and notes. Use 1 for tasks whose minutes already include it. | 1.2 |
| `now` | Current time, only for testing | computer clock |

Durations are planned at `minutes × pace_multiplier`, so tell the user about the allowance.
