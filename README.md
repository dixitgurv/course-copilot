# Course Copilot

A skill for Claude that turns an online course link into a study plan that fits your calendar, then helps you learn the material.

Give it a link from Coursera, edX, Udemy or a similar site. It will:

- list the course's videos, readings, quizzes, deadlines and total hours
- find free time in your calendar, inside the study hours you choose
- tell you if your target date isn't realistic, and by how much
- add study sessions to your calendar, after you say yes
- re-plan when you miss a session
- make notes, flashcards and practice quizzes

**It doesn't take the course for you.** You watch the content, take the graded quizzes and submit the assignments, so the certificate reflects your own work.

## What you need

- Claude, either the app or website (claude.ai) or Claude Code
- Python 3.9 or newer, only if you use Claude Code. Check with `python3 --version`.
- Google Calendar, optional. Without it, you tell Claude when you're busy and get a calendar file to import.

## Install

Choose **one** option.

### Option A: Claude app or website

1. Download [course-copilot.zip](https://github.com/dixitgurv/course-copilot/raw/main/dist/course-copilot.zip). Don't unzip it.
2. In Claude's settings, make sure **Code execution and file creation** is on.
3. Go to **Customize > Skills**, click **+**, then **Create skill**, then **Upload a skill**.
4. Choose the zip file and make sure the skill is switched on.

Menu names can change. If yours look different, see [Use Skills in Claude](https://support.claude.com/en/articles/12512180-use-skills-in-claude).

### Option B: Claude Code

Type these in a Claude Code session, one at a time:

```
/plugin marketplace add dixitgurv/course-copilot
```

```
/plugin install course-copilot@dixitgurv-course-copilot
```

If the skill doesn't show up, run `/reload-plugins` or start a new session.

## Connect Google Calendar (optional)

1. In Claude, open the connectors settings and find **Google Calendar**.
2. Click **Connect**, sign in to Google and approve access.
3. Start a new chat and make sure the connector is on for it.

## Use it

Start a new chat and paste a course link with your goal:

> Plan this course around my calendar. I want to finish by 28 February: https://www.coursera.org/learn/your-course

Claude will then:

1. **Read the course.** If the full syllabus needs a login, sign in yourself. If Claude can't open the page, copy the syllabus text into the chat.
2. **Ask about your study hours.** Accept the defaults or give your own.
3. **Show you a plan.** Ask for any changes, such as "nothing on Fridays".
4. **Ask before adding events.** Nothing goes on your calendar until you say yes.

### Other things to say

| You want to | Say |
|---|---|
| Catch up | "I missed yesterday's session, re-plan the rest" |
| Record progress | "I finished module 2" |
| Skip what you know | "Quiz me on module 1 to see what I can skim" |
| Study | "Make notes and flashcards for today's session" |
| Prepare for a quiz | "Give me a practice quiz on module 3" |
| Change the pace | "Make sessions 30 minutes, 4 days a week" |

To re-plan in a later chat, use the same folder in Claude Code. In the app or website, continue the same chat.

### Default settings

| Setting | Default |
|---|---|
| Study hours | Weekdays 7:00-9:30 PM, weekends 10 AM-1 PM |
| Session length | 25-60 minutes |
| Daily limit | 2 hours |
| Gap around calendar events | 10 minutes |
| Extra time for pausing and notes | 20% on top of the course's estimate |

## Your privacy

- The skill has no server of its own and collects nothing. Claude reads your calendar through the connection you approve.
- It is instructed to use only the start and end times of your events for planning, not their titles or guests.
- It is instructed to change or delete only study events it created, which carry a `course-copilot:` tag in their description.
- Never paste your passwords into a chat.

## Troubleshooting

| Problem | Try |
|---|---|
| Claude doesn't use the skill | Check it's switched on, start a new chat and say "Use the course-copilot skill" |
| Claude can't read the course page | Paste the syllabus into the chat |
| Claude can't see your calendar | Check that Google Calendar is connected and on for this chat |
| Some work didn't fit | Choose a later date, add study hours or raise the daily limit |
| "No time zone found" on Windows | Run `pip install tzdata` |
| Duplicate sessions after importing a new calendar file | Delete the old study events first; importing doesn't replace them |

## Uninstall

- **App or website:** remove it in **Customize > Skills**.
- **Claude Code:** `/plugin uninstall course-copilot@dixitgurv-course-copilot`

Study events already on your calendar stay there. To clear them, ask Claude to delete the course's future sessions before you uninstall.

## For developers

- [`skills/course-copilot/SKILL.md`](skills/course-copilot/SKILL.md): the instructions Claude follows
- [`skills/course-copilot/scripts/plan_schedule.py`](skills/course-copilot/scripts/plan_schedule.py): the scheduler, with no dependencies beyond Python (and `tzdata` on Windows)
- [`example/`](example): sample input and the plan it produces

Run the tests and the example from the repository folder:

```bash
python3 tests/test_planner.py
python3 skills/course-copilot/scripts/plan_schedule.py example/input.json
```

After changing the skill, rebuild the download:

```bash
rm -f dist/course-copilot.zip && (cd skills && zip -rX ../dist/course-copilot.zip course-copilot -x '*__pycache__*' '*.DS_Store')
```

Found a problem? [Open an issue](https://github.com/dixitgurv/course-copilot/issues). Please leave out personal calendar details.

## License

[MIT](LICENSE). You can use, change and share this, as long as you keep the copyright notice.
