# Second Brain

A local, password-protected personal dashboard you talk to in plain language. You tell it about your schedule, money, food and
what happened today. It turns that into structured facts and builds your daily brief: timeline, open time,
priorities, workout, meal and wind-down times with a reason for each, 3 meals with short recipes, and one money move.

Day 1 version. Runs on your machine. Data lives in one SQLite file.

## Setup

Requires Python 3.10+.

```bash
cd second-brain
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

export ANTHROPIC_API_KEY=sk-ant-...      # get one at https://console.anthropic.com/
python -m secondbrain                    # open http://127.0.0.1:5000
```

**First visit:** you're asked to create a password (8+ characters). After that, every page needs it.
Click **Lock** (top right) to sign out; sessions otherwise last 7 days.

On first run the app also loads an **example profile** (a student with school, two evening shifts, a gym, a budget
and food preferences) so everything works immediately. Replace it by talking to the app, or go to
**What I know > Delete everything** to start blank.

### Password

- Stored only as a salted scrypt hash in your local database. The plain password is never saved or sent anywhere.
- Change it under **What I know > Change password**. Changing it signs out every other browser.
- 5 wrong attempts in a row lock login for 60 seconds.
- **Forgot it?** Stop the app and run `python -m secondbrain reset-password`, then open the app and set a new one. Your data is kept.
- **Delete everything** wipes your data but keeps your password.
- The app only listens on 127.0.0.1 (your own computer). The password protects it from other people using
  that computer's browser; it is not meant to expose the app to the internet.

### API key

The key is read from the `ANTHROPIC_API_KEY` environment variable and never stored by the app.
To keep it set, add the `export` line to `~/.zshrc` / `~/.bashrc`
(Windows PowerShell: `setx ANTHROPIC_API_KEY "sk-ant-..."`, then open a new terminal).

Without a key the app still runs. Schedule, routine, budget math and a rule-based brief all work offline,
but messages are only saved, not understood, and you get no AI meals or priorities.

### Settings (environment variables)

| Variable | Default | What it does |
|---|---|---|
| `ANTHROPIC_API_KEY` | none | Claude API key (required for the AI parts) |
| `SECOND_BRAIN_DB` | `~/.second-brain/brain.db` | Where your data is stored |
| `SECOND_BRAIN_PROVIDER` | `anthropic` | `anthropic` or `none` (fully offline) |
| `SECOND_BRAIN_MODEL` | `claude-opus-5-5` | Model used for extraction and briefs |
| `SECOND_BRAIN_EFFORT` | `medium` | `low` is faster and cheaper; `high` is more thorough |
| `SECOND_BRAIN_NO_SEED` | unset | Set to `1` to start with an empty profile |
| `PORT` | `5000` | Web port (the app only listens on 127.0.0.1) |

Requests use Anthropic's server-side refusal fallback (`fallbacks: "default"`). If the main model declines
a request, the API re-runs it on a fallback model instead of failing.

## The dashboard

One page shows:

- **Headline numbers:** spent this week vs. your weekly allowance (the bar turns amber when you're ahead of pace,
  red when you're over), workouts done vs. your weekly target, free cash per month, savings per month.
- **This week:** school, work, other commitments and planned gym sessions for each day, 6am to midnight, with today outlined
  and a ✓ or ✕ next to days you worked out or skipped. Hover or tab onto a block to see its time; "View as table" lists them all.
- **Today's priorities and money move.**
- **Today's plan:** the timeline with meals (tap Recipe), workout and wind-down, each with its reason, and your open time.
- **Spending this week:** a bar per day against your daily budget line. Days over budget turn red.
- Use the arrows to look at any other day. Light and dark mode follow your system setting.

## How to add information

Type or paste into the box at the top of the **Dashboard** like you'd text a friend. Examples:

- `School ends at 2:45, I work Tue/Thu 5-10pm at Target, gym is Planet Fitness, I'm free on weekends after noon.`
- `I make $400 per week, rent is $600, I want to save $300 a month.`
- `I like chicken, rice, eggs, and spicy food. I hate mushrooms. I have 20 minutes to cook.`
- `I skipped the gym today and ordered food.` (logged as progress; it asks roughly what the food cost)
- `I don't work Thursdays anymore.` (the old fact is replaced, not duplicated)
- `I usually wake up at 6:30 and want to be asleep by 10:30.`
- `I want to work out 4 times a week and have $1,000 saved by March.`

Under the box you'll see what it understood: green **+** for facts added, grey **-** for facts removed,
red **x** for anything rejected. It asks one short follow-up question only when something essential is missing.
Pasted notes and voice-to-text transcripts work the same way.

## Correcting what it knows

- **What I know** lists every stored or inferred fact, with its source (`ai` / `user` / `seed`) and a link
  to the message it came from. Edit any field (it's re-validated) or delete the fact.
- **History** shows every message you've sent and exactly what was added or removed because of it.
  You can delete a message alone, or together with everything learned from it.
- **Export JSON** downloads everything. **Delete everything** wipes the database.

## What gets sent to the AI provider

Only two kinds of request ever leave your machine, both to Anthropic's API:

**1. When you send a message (extraction):**
- the text of that one message
- today's date and weekday
- your currently stored facts (schedule, sleep, gym, income, expenses, savings goal, foods, cooking limits,
  goals, notes) plus progress logs from the last 14 days, each with its numeric id so the AI can say which ones to replace

Not sent: your earlier messages, older logs.

**2. When the daily brief is generated** (once for each day you view, again whenever your profile changes, and when you click Regenerate):
- the date and that day's computed timeline: start/end time, kind and label of each block (e.g. "Work", "School")
- open time gaps and a one-line workout status ("1 of 4 workouts done this week")
- goals (area, text, target), liked and disliked foods, max cooking minutes, daily food budget
- budget numbers (monthly income, fixed costs, savings goal, free cash, weekly allowance, spent and left this week) and budget warnings
- the last 7 days of logs (date, type, description, amount)

Not sent with the brief: locations, workplace, gym name, income source names, expense names, notes, or any message text.

Nothing is sent when you open the profile or history pages, edit, delete, export, or sign in. Your password never leaves your computer.
The exact payload builders are `build_user_payload` in `secondbrain/extract.py` and `_brief_payload` in `secondbrain/brief.py`.

## How it works

```
message -> SQLite (raw) -> AI extraction (structured JSON) -> local validation -> facts table
facts -> schedule/routine/budget engines (deterministic, no AI) -> timeline, gaps, workouts, money math
      -> one AI call for meals + priorities + money move -> local check (no disliked foods, cook time) -> brief
```

- `secondbrain/ai/` holds the single AI interface (`generate_json`). To swap providers, write a class with that one method and
  register it in `get_provider()`.
- `schedule.py` parses times and days, detects overlaps and computes free gaps.
- `routine.py` places workouts on roomy, non-adjacent days (default 4/week, or your goal) and puts meals and wind-down
  around your blocks. It re-plans from current facts every time, so a new shift or a skipped workout moves the plan.
- `budget.py` converts everything to monthly and weekly amounts, tracks this week's spending, and flags overspending.
- Defaults until you say otherwise: wake 07:00, bed 23:00, 60-minute sessions with 15 minutes travel each way, 30 minutes to cook.

## Tests

```bash
python -m pytest
```

Covers schedule parsing and conflicts, budget math, plan adjustment (new shift, skipped or completed workouts, sleep changes),
extraction from 8 sample messages using fixed model outputs in `tests/fixtures/extraction/`, the brief (disliked-food filter,
caching, minimal payload), the dashboard numbers, the password gate (setup, login, lockout, change, reset), and the web flows.
No test calls the network.

## Not built yet

90-day plan generator, progress charts, scheduled reminders and notifications, voice input (pasting a phone transcript works today).
