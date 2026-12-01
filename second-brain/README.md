# Second Brain

A local, password-protected personal dashboard you talk to in plain language. You tell it about your schedule, money, food and
what happened today. It turns that into structured facts and builds your daily brief: timeline, open time,
priorities, workout, meal and wind-down times with a reason for each, 3 meals with short recipes, and one money move.

Runs on your machine. Data lives in one SQLite file.

Two parts:
- **Back end (Python + Flask):** planning logic, budget math, Claude calls, password, database, and a JSON API at `/api`.
- **Dashboard (React + TypeScript + Tailwind + Framer Motion)** in `web/`, served by Flask. `/` opens it
  (at `/app/`). The original server-rendered pages still work at `/classic`.

## Setup

Requires Python 3.10+ and Node.js 20+.

```bash
cd second-brain
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

cd web && npm install && npm run build && cd ..   # build the React dashboard (again after any change in web/)

export ANTHROPIC_API_KEY=sk-ant-...      # get one at https://console.anthropic.com/
python -m secondbrain                    # open http://127.0.0.1:5000
```

### Open it by typing `ayden`

Run the installer once. It adds an `ayden` command to your terminal:

```bash
bash scripts/install-ayden.sh                                        # macOS / Linux
powershell -ExecutionPolicy Bypass -File scripts\install-ayden.ps1   # Windows
```

Then open a new terminal and type:

- `ayden`: starts Second Brain in the background if it isn't running (rebuilding the dashboard first if
  anything in `web/` changed), then opens the dashboard in your browser. If it's already running, it just opens the browser.
- `ayden stop`: stops it.

The installer adds a small marked block to `~/.zshrc`, `~/.bashrc` or `~/.bash_profile` (Windows: your PowerShell
profile). Running it again replaces that block. To remove `ayden`, delete the lines between
`# >>> second-brain ayden >>>` and `# <<< second-brain ayden <<<`. The background app's log is `~/.second-brain/server.log`.
`ayden` starts the app with your terminal's environment, so keep `export ANTHROPIC_API_KEY=...` in your shell startup file.

### As a Claude page (free with your Claude plan)

The same dashboard also builds as a page that lives in your Claude account. No server and no API key:

- The assistant, the quick-input box and the daily brief ask Claude **on your own Claude plan** (it counts toward
  your plan's usage; the first time, Claude asks you to allow the page to use it).
- Your data is saved in the page's Claude storage, readable and writable only by you, the owner, and it survives
  reloads and updates.
- Planning (schedule, school calendar, routine, budget) runs in the page: `web/src/engine/` is a TypeScript port of the
  Python code, tested to give identical results (`web/src/engine/golden.json`, regenerated with `python scripts/make_golden.py`).

Build it with `cd web && npm run build:artifact` (output in `web/dist-artifact/`); it's published from there.

### Hosted on Render (a link that works from any device)

The repo includes a `Dockerfile` that builds the React dashboard and runs the app with gunicorn. On Render it runs as a
Docker web service from `second-brain/` with these environment variables:

| Variable | Why |
|---|---|
| `SECOND_BRAIN_PASSWORD` | The sign-in password (any length; 8+ characters recommended). Re-applied on every start, so a wiped database can't be taken over. Change it here, not in the app. |
| `SECOND_BRAIN_SECRET_KEY` | Any long random string; keeps you signed in across restarts. |
| `ANTHROPIC_API_KEY` | Optional: turns on the AI parts. |

On Render's **free** plan the app sleeps after ~15 minutes idle (the first visit takes about a minute to wake) and the
database is wiped on every restart or deploy, so it goes back to the seed profile. A paid instance with a disk
(set `SECOND_BRAIN_DB` to a path on the disk) keeps your data.

### Working on the dashboard (live reload)

Run the back end and the Vite dev server side by side; Vite forwards `/api` calls to Flask:

```bash
python -m secondbrain              # terminal 1 (port 5000)
cd web && npm run dev              # terminal 2, open http://localhost:5173/app/
```

`npm test` runs the front-end tests; `npm run typecheck` checks the TypeScript.

**First visit:** you're asked to create a password (8+ characters). After that, every page needs it.
Click **Lock** (top right) to sign out; sessions otherwise last 7 days. The React dashboard and the classic
pages share the same password and sign-in.

On first run the app loads the **seed profile** in `secondbrain/seed.py`, so it plans your real week immediately:

- School at Richmond Hill High, Mon-Fri 7:30-12:45, 30 min drive each way (leave at 7:00), Aug 5, 2026 - May 21, 2027,
  plus every no-school day on the 2026-2027 Bryan County calendar
- Shifts at Uncle June's / T-Rex Barbecue in Savannah: Tue 5pm, Fri and Sat 4pm, Sun 3pm until close
  (stored as 10:45pm), 30 min drive each way, so you're home at 11:15pm. Mondays are off unless you say you got a shift.
- Wake 6:15am, lights out 11:45pm (wind-down starts when you get home)
- YMCA alternating with HotWorx, with 60 min of soccer before the gym when there's time
- Income about $494/week ($19/hr x ~26 hrs, before taxes; an estimate), car payment $215.85/week (gas not included)
- Goals: best version of yourself in 90 days (health and money), quit smoking, stop spending money you don't need to

Still to tell it: your savings goal, the foods you like, and your actual hours or paychecks.

**Already ran the app before?** The seed only loads into an empty database. Go to
**What I know > Reset to seed profile** (replaces all facts and messages; your password is kept).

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
- Use the arrows to look at any other day. The look is a dark "glass" theme: frosted cards, gradient icon badges, and headline cards that lift when you hover them.
- In the React dashboard, charts and cards animate in, tooltips work on hover and keyboard focus, recipes expand
  in place, and pages slide between tabs. Animations turn off if your system's "reduce motion" setting is on.

## How to add information

Type or paste into the box at the top of the **Dashboard** like you'd text a friend. Examples:

- `School ends at 2:45, I work Tue/Thu 5-10pm at Target, gym is Planet Fitness, I'm free on weekends after noon.`
- `I make $400 per week, rent is $600, I want to save $300 a month.`
- `I like chicken, rice, eggs, and spicy food. I hate mushrooms. I have 20 minutes to cook.`
- `I skipped the gym today and ordered food.` (logged as progress; it asks roughly what the food cost)
- `I don't work Thursdays anymore.` (the old fact is replaced, not duplicated)
- `I usually wake up at 6:30 and want to be asleep by 10:30.`
- `I got a shift Monday 5 to close.` / `No school Friday.` / `It's a 40 minute drive to work now.`
- `I want to save $100 a week.` (sets the savings goal the brief keeps asking for)
- `I want to work out 4 times a week and have $1,000 saved by March.`

Under the box you'll see what it understood: green **+** for facts added, grey **-** for facts removed,
red **x** for anything rejected. It asks one short follow-up question only when something essential is missing.
Pasted notes and voice-to-text transcripts work the same way.

## The assistant ("Ask your brain")

The button at the bottom right of the dashboard opens a chat with an assistant that can change anything the
app stores. Ask in plain language:

- "Move my Sunday shift to 4pm" / "I got a Monday shift 5 to close"
- "I want to save $100 a week" / "I spent $14 on lunch today"
- "Delete the note about Costco" / "What does Saturday look like?"

Each reply lists exactly what it added, changed or removed, and the dashboard refreshes right away. Every change
goes through the same checks as editing by hand (bad times or amounts are refused), and edits it makes are tagged
`user` on the What I know page. It asks you to confirm before deleting more than three things or resetting
everything. It can't change your password, your API key, or the app's design or code. The chat history is kept
locally (trash icon to clear it); **Delete everything** clears it too. It needs `ANTHROPIC_API_KEY` to work.

## Correcting what it knows

- **What I know** lists every stored or inferred fact, with its source (`ai` / `user` / `seed`) and a link
  to the message it came from. Edit any field (it's re-validated) or delete the fact.
- **History** shows every message you've sent and exactly what was added or removed because of it.
  You can delete a message alone, or together with everything learned from it.
- **Export JSON** downloads everything. **Delete everything** wipes the database.

## What gets sent to the AI provider

Only three kinds of request ever leave your machine, all to Anthropic's API:

**1. When you send a message (extraction):**
- the text of that one message
- today's date and weekday
- your currently stored facts (schedule, sleep, gym, income, expenses, savings goal, foods, cooking limits,
  goals, notes) plus progress logs from the last 14 days, each with its numeric id so the AI can say which ones to replace

Not sent: your earlier messages, older logs.

**2. When the daily brief is generated** (once for each day you view, again whenever your profile changes, and when you click Regenerate):
- the date and that day's computed timeline: start/end time, kind and label of each block
  (e.g. "Work", "School", "Drive to work", "Soccer", "Workout at YMCA")
- open time gaps and a one-line workout status ("1 of 4 workouts done this week")
- goals (area, text, target), liked and disliked foods, max cooking minutes, daily food budget
- budget numbers (monthly income, fixed costs, savings goal, free cash, weekly allowance, spent and left this week) and budget warnings
- the last 7 days of logs (date, type, description, amount)

Not sent with the brief: locations, workplace and school names, income source and expense names, notes
(age, employer, owner's name, memberships), or any message text. The gym name does go out as part of a workout's
timeline label.

**3. When you chat with the assistant:**
- your new chat message and the last 20 chat turns (text only)
- today's date
- the results of the tools it uses to answer, which can include any stored fact (notes included), logs from the
  last 30 days, your recent dashboard messages, and a day's computed plan and budget numbers

Nothing is sent when you open the profile or history pages, edit, delete, export, or sign in. Your password and
API key are never sent, and the assistant has no tool that can read or change them.
The exact payload builders are `build_user_payload` in `secondbrain/extract.py`, `_brief_payload` in
`secondbrain/brief.py`, and the tools in `secondbrain/assistant.py`.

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
  around your blocks. It plans each real date: school is skipped on no-school days and outside the school year, and
  drive time before and after school and work counts as busy. With soccer time set, a workout is soccer then the gym
  (or just the gym if the gap is too short); with a second gym set, sessions alternate between the two gyms.
  It re-plans from current facts every time, so a new shift or a skipped workout moves the plan.
- `budget.py` converts everything to monthly and weekly amounts, tracks this week's spending, and flags overspending.
- Defaults until you say otherwise: wake 07:00, bed 23:00, 60-minute sessions with 15 minutes travel each way, 30 minutes to cook.
  (The seed profile sets wake/bed; gym session and travel time still use the defaults.)

## Tests

```bash
python -m pytest                 # back end
cd web && npm test               # React components
```

Covers the seed profile (school calendar, shift days, drive time, soccer + gym split), schedule parsing and conflicts, budget math, plan adjustment (new shift, skipped or completed workouts, sleep changes),
extraction from 8 sample messages using fixed model outputs in `tests/fixtures/extraction/`, the brief (disliked-food filter,
caching, minimal payload), the dashboard numbers, the password gate (setup, login, lockout, change, reset), the JSON API, and the web flows.
No test calls the network.

## Not built yet

90-day plan generator, progress charts, scheduled reminders and notifications, voice input (pasting a phone transcript works today).
