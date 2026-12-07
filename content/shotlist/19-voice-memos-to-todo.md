# Shot list 19. Voice memos → to-do list

- Script: [../scripts/19-voice-memos-to-todo.md](../scripts/19-voice-memos-to-todo.md)
- Length: 40 s, 6 clips
- Clips folder: `clips/19/`, one file per row below, named exactly as shown
- See [README.md](README.md) for the recording setup checklist.

## Clips

| # | File | Section | Time | Length | Record this | Cut |
|---|------|---------|------|--------|-------------|-----|
| 1 | `1-hook.mov` | HOOK | 0:00.0-0:02.0 | 2 s | Waveform of a rambling voice memo playing, checklist appears beside it. | Start mid-action: the result or problem must be visible on frame 1. No cursor travel, no loading. Cut the first and last 0.5 s of the raw take. |
| 2 | `2-beat1.mov` | BEAT 1 | 0:02.0-0:09.0 | 7 s | Drop a memo file in a folder. Claude Code, type the prompt, hold 1 s. | Keep: the prompt being typed (speed 2x) and a 1 s hold on the full prompt. Cut: opening the terminal, typos you fixed, pauses. |
| 3 | `3-beat2.mov` | BEAT 2 | 0:09.0-0:19.0 | 10 s | Setup steps it ran (speed up), then the transcript and list. | Cut Claude's thinking/waiting entirely, or speed it 4-8x. Keep the moment the result first appears at normal speed. |
| 4 | `4-beat3.mov` | BEAT 3 | 0:19.0-0:30.0 | 11 s | Play the clip of the word it got wrong, then show the transcript line. Hold 1 s. | This is the failure. Keep it at NORMAL speed and hold 1 s on it. Never cut away before the viewer sees what went wrong. Cut the time you spent figuring it out. |
| 5 | `5-beat4.mov` | BEAT 4 | 0:30.0-0:36.0 | 6 s | Prompt the fix (e.g. a list of names it should know). Re-run. | Keep: pasting the problem back + the re-run result. Speed the fix 4x or jump-cut straight to the re-run. |
| 6 | `6-ending.mov` | ENDING | 0:36.0-0:40.0 | 4 s | Final checklist, tick one off. | Clean final state, no cursor. Hold the last frame; assemble.sh freezes it if the clip is short. |

## Specific to this video

- Record a fresh memo for the video with nothing private in it.
- Capture the audio clip of the misheard word; make sure system audio is recorded.
- Setup steps (installing a transcription tool) can be long: speed 8x or replace with a caption.

## Assemble

```bash
python3 tools/caption.py content/scripts/19-voice-memos-to-todo.md --check   # must pass: no [brackets] left
tools/assemble.sh -s content/scripts/19-voice-memos-to-todo.md -a vo/19.m4a clips/19
```
