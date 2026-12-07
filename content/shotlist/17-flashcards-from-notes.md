# Shot list 17. A flashcard quiz from my own notes

- Script: [../scripts/17-flashcards-from-notes.md](../scripts/17-flashcards-from-notes.md)
- Length: 38 s, 6 clips
- Clips folder: `clips/17/`, one file per row below, named exactly as shown
- See [README.md](README.md) for the recording setup checklist.

## Clips

| # | File | Section | Time | Length | Record this | Cut |
|---|------|---------|------|--------|-------------|-----|
| 1 | `1-hook.mov` | HOOK | 0:00.0-0:02.0 | 2 s | Quiz page: question, you answer, it marks you right/wrong. | Start mid-action: the result or problem must be visible on frame 1. No cursor travel, no loading. Cut the first and last 0.5 s of the raw take. |
| 2 | `2-beat1.mov` | BEAT 1 | 0:02.0-0:09.0 | 7 s | Scroll your notes file. Claude Code, type the prompt, hold 1 s. | Keep: the prompt being typed (speed 2x) and a 1 s hold on the full prompt. Cut: opening the terminal, typos you fixed, pauses. |
| 3 | `3-beat2.mov` | BEAT 2 | 0:09.0-0:17.0 | 8 s | Quiz runs. Answer three cards. | Cut Claude's thinking/waiting entirely, or speed it 4-8x. Keep the moment the result first appears at normal speed. |
| 4 | `4-beat3.mov` | BEAT 3 | 0:17.0-0:28.0 | 11 s | The bad card. Then your notes showing the right answer. Hold 1 s. | This is the failure. Keep it at NORMAL speed and hold 1 s on it. Never cut away before the viewer sees what went wrong. Cut the time you spent figuring it out. |
| 5 | `5-beat4.mov` | BEAT 4 | 0:28.0-0:34.0 | 6 s | Prompt the fix (e.g. show which line of notes each card came from). Re-run. | Keep: pasting the problem back + the re-run result. Speed the fix 4x or jump-cut straight to the re-run. |
| 6 | `6-ending.mov` | ENDING | 0:34.0-0:38.0 | 4 s | Final score screen. | Clean final state, no cursor. Hold the last frame; assemble.sh freezes it if the clip is short. |

## Specific to this video

- Use notes you're fine making public (a class, a hobby).
- Capture the wrong card next to the line in your notes that proves it.

## Assemble

```bash
python3 tools/caption.py content/scripts/17-flashcards-from-notes.md --check   # must pass: no [brackets] left
tools/assemble.sh -s content/scripts/17-flashcards-from-notes.md -a vo/17.m4a clips/17
```
