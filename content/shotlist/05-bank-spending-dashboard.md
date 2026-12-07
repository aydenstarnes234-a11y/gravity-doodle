# Shot list 05. Bank export → spending dashboard

- Script: [../scripts/05-bank-spending-dashboard.md](../scripts/05-bank-spending-dashboard.md)
- Length: 40 s, 6 clips
- Clips folder: `clips/05/`, one file per row below, named exactly as shown
- See [README.md](README.md) for the recording setup checklist.

## Clips

| # | File | Section | Time | Length | Record this | Cut |
|---|------|---------|------|--------|-------------|-----|
| 1 | `1-hook.mov` | HOOK | 0:00.0-0:02.0 | 2 s | Dashboard with a big monthly spending number. Already on screen at frame 1. | Start mid-action: the result or problem must be visible on frame 1. No cursor travel, no loading. Cut the first and last 0.5 s of the raw take. |
| 2 | `2-beat1.mov` | BEAT 1 | 0:02.0-0:09.0 | 7 s | Bank site → download CSV (blur account). Claude Code, type prompt, hold 1 s. | Keep: the prompt being typed (speed 2x) and a 1 s hold on the full prompt. Cut: opening the terminal, typos you fixed, pauses. |
| 3 | `3-beat2.mov` | BEAT 2 | 0:09.0-0:17.0 | 8 s | Claude builds a local web page. Open it: category bars, month picker. | Cut Claude's thinking/waiting entirely, or speed it 4-8x. Keep the moment the result first appears at normal speed. |
| 4 | `4-beat3.mov` | BEAT 3 | 0:17.0-0:29.0 | 12 s | Click the biggest category. Show the rows inside it: transfers between your own accounts (blur numbers). | This is the failure. Keep it at NORMAL speed and hold 1 s on it. Never cut away before the viewer sees what went wrong. Cut the time you spent figuring it out. |
| 5 | `5-beat4.mov` | BEAT 4 | 0:29.0-0:36.0 | 7 s | Prompt the fix. Reload. Number drops to [REAL TOTAL]. | Keep: pasting the problem back + the re-run result. Speed the fix 4x or jump-cut straight to the re-run. |
| 6 | `6-ending.mov` | ENDING | 0:36.0-0:40.0 | 4 s | Scroll the fixed dashboard. | Clean final state, no cursor. Hold the last frame; assemble.sh freezes it if the clip is short. |

## Specific to this video

- Use fake data, or blur every amount, merchant and account number in the edit.
- Capture: clicking into the category and the rows that were wrong.
- Cut: the bank login. Start the recording on the downloaded CSV.

## Assemble

```bash
python3 tools/caption.py content/scripts/05-bank-spending-dashboard.md --check   # must pass: no [brackets] left
tools/assemble.sh -s content/scripts/05-bank-spending-dashboard.md -a vo/05.m4a clips/05
```
