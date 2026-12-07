# Shot list 01. Gravity Doodle: my drawings fall with real physics

- Script: [../scripts/01-gravity-doodle.md](../scripts/01-gravity-doodle.md)
- Length: 40 s, 6 clips
- Clips folder: `clips/01/`, one file per row below, named exactly as shown
- See [README.md](README.md) for the recording setup checklist.

## Clips

| # | File | Section | Time | Length | Record this | Cut |
|---|------|---------|------|--------|-------------|-----|
| 1 | `1-hook.mov` | HOOK | 0:00.0-0:02.0 | 2 s | Full-screen browser. A scribble is drawn and released; it drops and bounces off the floor. Already moving on frame 1. | Start mid-action: the result or problem must be visible on frame 1. No cursor travel, no loading. Cut the first and last 0.5 s of the raw take. |
| 2 | `2-beat1.mov` | BEAT 1 | 0:02.0-0:09.0 | 7 s | Terminal with Claude Code open in an empty folder. Type the prompt (speed up 2x). Hold on the prompt text for 1 s so it's readable. | Keep: the prompt being typed (speed 2x) and a 1 s hold on the full prompt. Cut: opening the terminal, typos you fixed, pauses. |
| 3 | `3-beat2.mov` | BEAT 2 | 0:09.0-0:17.0 | 8 s | Claude creating index.html (speed through). Cut to opening the file in the browser. Tap three dots: three balls. Draw a long stroke: a solid bar. | Cut Claude's thinking/waiting entirely, or speed it 4-8x. Keep the moment the result first appears at normal speed. |
| 4 | `4-beat3.mov` | BEAT 3 | 0:17.0-0:29.0 | 12 s | Draw a cup shape, drop balls into it. Show what actually happens at normal speed. Then cut to pasting the problem back into Claude Code and its reply. | This is the failure. Keep it at NORMAL speed and hold 1 s on it. Never cut away before the viewer sees what went wrong. Cut the time you spent figuring it out. |
| 5 | `5-beat4.mov` | BEAT 4 | 0:29.0-0:36.0 | 7 s | Click "flip gravity". Every shape flies to the ceiling. Click again, they fall back. | Keep: pasting the problem back + the re-run result. Speed the fix 4x or jump-cut straight to the re-run. |
| 6 | `6-ending.mov` | ENDING | 0:36.0-0:40.0 | 4 s | Fill the screen with colorful shapes, flip gravity one last time, freeze on the pile. | Clean final state, no cursor. Hold the last frame; assemble.sh freezes it if the clip is short. |

## Specific to this video

- Capture the cup test as one unbroken take so it's clearly not edited.
- If a scribble turns into a ball, capture the stroke you drew AND the ball, in the same take.
- Extra: 5 s of filling the screen with shapes for the ending.

## Assemble

```bash
python3 tools/caption.py content/scripts/01-gravity-doodle.md --check   # must pass: no [brackets] left
tools/assemble.sh -s content/scripts/01-gravity-doodle.md -a vo/01.m4a clips/01
```
