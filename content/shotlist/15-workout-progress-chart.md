# Shot list 15. A workout log that charts my progress

- Script: [../scripts/15-workout-progress-chart.md](../scripts/15-workout-progress-chart.md)
- Length: 38 s, 6 clips
- Clips folder: `clips/15/`, one file per row below, named exactly as shown
- See [README.md](README.md) for the recording setup checklist.

## Clips

| # | File | Section | Time | Length | Record this | Cut |
|---|------|---------|------|--------|-------------|-----|
| 1 | `1-hook.mov` | HOOK | 0:00.0-0:02.0 | 2 s | Chart of one lift over [N] weeks. | Start mid-action: the result or problem must be visible on frame 1. No cursor travel, no loading. Cut the first and last 0.5 s of the raw take. |
| 2 | `2-beat1.mov` | BEAT 1 | 0:02.0-0:09.0 | 7 s | Scroll your messy notes app log. Claude Code, type the prompt, hold 1 s. | Keep: the prompt being typed (speed 2x) and a 1 s hold on the full prompt. Cut: opening the terminal, typos you fixed, pauses. |
| 3 | `3-beat2.mov` | BEAT 2 | 0:09.0-0:17.0 | 8 s | Run it. Chart page opens, pick an exercise. | Cut Claude's thinking/waiting entirely, or speed it 4-8x. Keep the moment the result first appears at normal speed. |
| 4 | `4-beat3.mov` | BEAT 3 | 0:17.0-0:28.0 | 11 s | Zoom on the weird point in the line. Show the log entry behind it. Hold 1 s. | This is the failure. Keep it at NORMAL speed and hold 1 s on it. Never cut away before the viewer sees what went wrong. Cut the time you spent figuring it out. |
| 5 | `5-beat4.mov` | BEAT 4 | 0:28.0-0:34.0 | 6 s | Prompt the fix, re-run, the line smooths out. | Keep: pasting the problem back + the re-run result. Speed the fix 4x or jump-cut straight to the re-run. |
| 6 | `6-ending.mov` | ENDING | 0:34.0-0:38.0 | 4 s | Final chart, slow pan. | Clean final state, no cursor. Hold the last frame; assemble.sh freezes it if the clip is short. |

## Specific to this video

- Capture your real notes app scrolling fast; blur anything that isn't workouts.
- Capture the weird data point on the chart AND the note entry behind it.

## Assemble

```bash
python3 tools/caption.py content/scripts/15-workout-progress-chart.md --check   # must pass: no [brackets] left
tools/assemble.sh -s content/scripts/15-workout-progress-chart.md -a vo/15.m4a clips/15
```
