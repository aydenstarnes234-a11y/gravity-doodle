# Shot list 18. Plant-watering reminders in my calendar

- Script: [../scripts/18-plant-watering-calendar.md](../scripts/18-plant-watering-calendar.md)
- Length: 36 s, 6 clips
- Clips folder: `clips/18/`, one file per row below, named exactly as shown
- See [README.md](README.md) for the recording setup checklist.

## Clips

| # | File | Section | Time | Length | Record this | Cut |
|---|------|---------|------|--------|-------------|-----|
| 1 | `1-hook.mov` | HOOK | 0:00.0-0:02.0 | 2 s | Calendar month view filling with "water the fern" events. | Start mid-action: the result or problem must be visible on frame 1. No cursor travel, no loading. Cut the first and last 0.5 s of the raw take. |
| 2 | `2-beat1.mov` | BEAT 1 | 0:02.0-0:08.0 | 6 s | List of plants and how often each needs water. Claude Code prompt, hold 1 s. | Keep: the prompt being typed (speed 2x) and a 1 s hold on the full prompt. Cut: opening the terminal, typos you fixed, pauses. |
| 3 | `3-beat2.mov` | BEAT 2 | 0:08.0-0:16.0 | 8 s | Double-click the .ics file, import, calendar fills up. | Cut Claude's thinking/waiting entirely, or speed it 4-8x. Keep the moment the result first appears at normal speed. |
| 4 | `4-beat3.mov` | BEAT 3 | 0:16.0-0:26.0 | 10 s | Open one event: wrong time or day. Hold 1 s. | This is the failure. Keep it at NORMAL speed and hold 1 s on it. Never cut away before the viewer sees what went wrong. Cut the time you spent figuring it out. |
| 5 | `5-beat4.mov` | BEAT 4 | 0:26.0-0:32.0 | 6 s | Delete old events, prompt the fix, re-import, right times. | Keep: pasting the problem back + the re-run result. Speed the fix 4x or jump-cut straight to the re-run. |
| 6 | `6-ending.mov` | ENDING | 0:32.0-0:36.0 | 4 s | Phone notification from the calendar (only if it really came). | Clean final state, no cursor. Hold the last frame; assemble.sh freezes it if the clip is short. |

## Specific to this video

- Import into a test calendar first so you can delete the bad events in one go.
- Capture the event detail popup showing the wrong time.

## Assemble

```bash
python3 tools/caption.py content/scripts/18-plant-watering-calendar.md --check   # must pass: no [brackets] left
tools/assemble.sh -s content/scripts/18-plant-watering-calendar.md -a vo/18.m4a clips/18
```
