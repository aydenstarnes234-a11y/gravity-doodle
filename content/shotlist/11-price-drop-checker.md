# Shot list 11. A checker that tells me when a price drops

- Script: [../scripts/11-price-drop-checker.md](../scripts/11-price-drop-checker.md)
- Length: 40 s, 6 clips
- Clips folder: `clips/11/`, one file per row below, named exactly as shown
- See [README.md](README.md) for the recording setup checklist.

## Clips

| # | File | Section | Time | Length | Record this | Cut |
|---|------|---------|------|--------|-------------|-----|
| 1 | `1-hook.mov` | HOOK | 0:00.0-0:02.0 | 2 s | Product page with a price, plus your script's log of prices by day. | Start mid-action: the result or problem must be visible on frame 1. No cursor travel, no loading. Cut the first and last 0.5 s of the raw take. |
| 2 | `2-beat1.mov` | BEAT 1 | 0:02.0-0:09.0 | 7 s | Claude Code, paste the product link, type the prompt, hold 1 s. | Keep: the prompt being typed (speed 2x) and a 1 s hold on the full prompt. Cut: opening the terminal, typos you fixed, pauses. |
| 3 | `3-beat2.mov` | BEAT 2 | 0:09.0-0:20.0 | 11 s | First run in the terminal. Show the actual output. Hold 1 s. | Cut Claude's thinking/waiting entirely, or speed it 4-8x. Keep the moment the result first appears at normal speed. |
| 4 | `4-beat3.mov` | BEAT 3 | 0:20.0-0:29.0 | 9 s | Paste the problem into Claude Code. Its fix. Re-run: real price printed. | This is the failure. Keep it at NORMAL speed and hold 1 s on it. Never cut away before the viewer sees what went wrong. Cut the time you spent figuring it out. |
| 5 | `5-beat4.mov` | BEAT 4 | 0:29.0-0:36.0 | 7 s | Price log after [N] days of daily runs. If it dropped: the alert. If not: the flat line. | Keep: pasting the problem back + the re-run result. Speed the fix 4x or jump-cut straight to the re-run. |
| 6 | `6-ending.mov` | ENDING | 0:36.0-0:40.0 | 4 s | Log + product page side by side. | Clean final state, no cursor. Hold the last frame; assemble.sh freezes it if the clip is short. |

## Specific to this video

- Don't run the checker more than once a day; film the first run, then come back after [N] days.
- Capture the price log file each day you check it (a screenshot a day is enough).
- Never fake the alert. If the price didn't drop, the flat log IS the ending.

## Assemble

```bash
python3 tools/caption.py content/scripts/11-price-drop-checker.md --check   # must pass: no [brackets] left
tools/assemble.sh -s content/scripts/11-price-drop-checker.md -a vo/11.m4a clips/11
```
