# Shot list 08. A habit tracker that lives in a browser tab

- Script: [../scripts/08-habit-tracker.md](../scripts/08-habit-tracker.md)
- Length: 36 s, 6 clips
- Clips folder: `clips/08/`, one file per row below, named exactly as shown
- See [README.md](README.md) for the recording setup checklist.

## Clips

| # | File | Section | Time | Length | Record this | Cut |
|---|------|---------|------|--------|-------------|-----|
| 1 | `1-hook.mov` | HOOK | 0:00.0-0:02.0 | 2 s | Grid of habits with a row of green checks and a streak counter. | Start mid-action: the result or problem must be visible on frame 1. No cursor travel, no loading. Cut the first and last 0.5 s of the raw take. |
| 2 | `2-beat1.mov` | BEAT 1 | 0:02.0-0:08.0 | 6 s | Claude Code, type the prompt, hold 1 s. | Keep: the prompt being typed (speed 2x) and a 1 s hold on the full prompt. Cut: opening the terminal, typos you fixed, pauses. |
| 3 | `3-beat2.mov` | BEAT 2 | 0:08.0-0:16.0 | 8 s | Open the file. Add three habits, tap checks, streak counts up. | Cut Claude's thinking/waiting entirely, or speed it 4-8x. Keep the moment the result first appears at normal speed. |
| 4 | `4-beat3.mov` | BEAT 3 | 0:16.0-0:26.0 | 10 s | Open the same file in another browser (or private window). Empty grid. Hold 1 s. | This is the failure. Keep it at NORMAL speed and hold 1 s on it. Never cut away before the viewer sees what went wrong. Cut the time you spent figuring it out. |
| 5 | `5-beat4.mov` | BEAT 4 | 0:26.0-0:32.0 | 6 s | Prompt the fix (e.g. export/import button). Show it working. | Keep: pasting the problem back + the re-run result. Speed the fix 4x or jump-cut straight to the re-run. |
| 6 | `6-ending.mov` | ENDING | 0:32.0-0:36.0 | 4 s | Streak counter, close up. | Clean final state, no cursor. Hold the last frame; assemble.sh freezes it if the clip is short. |

## Specific to this video

- Capture the empty grid in the second browser right after the full grid, so the contrast is obvious.
- Extra: close-up of the streak counter for the ending.

## Assemble

```bash
python3 tools/caption.py content/scripts/08-habit-tracker.md --check   # must pass: no [brackets] left
tools/assemble.sh -s content/scripts/08-habit-tracker.md -a vo/08.m4a clips/08
```
