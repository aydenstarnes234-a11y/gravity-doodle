# Shot list 14. A focus timer that plays sounds between sessions

- Script: [../scripts/14-focus-timer.md](../scripts/14-focus-timer.md)
- Length: 34 s, 6 clips
- Clips folder: `clips/14/`, one file per row below, named exactly as shown
- See [README.md](README.md) for the recording setup checklist.

## Clips

| # | File | Section | Time | Length | Record this | Cut |
|---|------|---------|------|--------|-------------|-----|
| 1 | `1-hook.mov` | HOOK | 0:00.0-0:02.0 | 2 s | Timer hits 0:00, page flashes, break starts. | Start mid-action: the result or problem must be visible on frame 1. No cursor travel, no loading. Cut the first and last 0.5 s of the raw take. |
| 2 | `2-beat1.mov` | BEAT 1 | 0:02.0-0:08.0 | 6 s | Claude Code, type the prompt, hold 1 s. | Keep: the prompt being typed (speed 2x) and a 1 s hold on the full prompt. Cut: opening the terminal, typos you fixed, pauses. |
| 3 | `3-beat2.mov` | BEAT 2 | 0:08.0-0:16.0 | 8 s | Ask Claude for a 10-second test mode. Start it. Hits zero. Show what happens. | Cut Claude's thinking/waiting entirely, or speed it 4-8x. Keep the moment the result first appears at normal speed. |
| 4 | `4-beat3.mov` | BEAT 3 | 0:16.0-0:24.0 | 8 s | Browser console or Claude's explanation on screen. | This is the failure. Keep it at NORMAL speed and hold 1 s on it. Never cut away before the viewer sees what went wrong. Cut the time you spent figuring it out. |
| 5 | `5-beat4.mov` | BEAT 4 | 0:24.0-0:30.0 | 6 s | The fix in action (e.g. Start button). Test mode: sound plays. | Keep: pasting the problem back + the re-run result. Speed the fix 4x or jump-cut straight to the re-run. |
| 6 | `6-ending.mov` | ENDING | 0:30.0-0:34.0 | 4 s | Real 25-minute session counter, session count. | Clean final state, no cursor. Hold the last frame; assemble.sh freezes it if the clip is short. |

## Specific to this video

- Turn on system-audio recording; check the sound is actually in the raw file before you continue.
- Use the 10-second test mode so viewers don't wait 25 minutes.

## Assemble

```bash
python3 tools/caption.py content/scripts/14-focus-timer.md --check   # must pass: no [brackets] left
tools/assemble.sh -s content/scripts/14-focus-timer.md -a vo/14.m4a clips/14
```
