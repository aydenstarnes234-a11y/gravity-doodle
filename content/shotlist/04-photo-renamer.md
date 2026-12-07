# Shot list 04. Renaming vacation photos by the date they were taken

- Script: [../scripts/04-photo-renamer.md](../scripts/04-photo-renamer.md)
- Length: 38 s, 6 clips
- Clips folder: `clips/04/`, one file per row below, named exactly as shown
- See [README.md](README.md) for the recording setup checklist.

## Clips

| # | File | Section | Time | Length | Record this | Cut |
|---|------|---------|------|--------|-------------|-----|
| 1 | `1-hook.mov` | HOOK | 0:00.0-0:02.0 | 2 s | Finder list of IMG_4821.jpg, IMG_4822.jpg… then a hard cut to 2025-07-14_001.jpg names. | Start mid-action: the result or problem must be visible on frame 1. No cursor travel, no loading. Cut the first and last 0.5 s of the raw take. |
| 2 | `2-beat1.mov` | BEAT 1 | 0:02.0-0:09.0 | 7 s | Duplicate the folder first (show it). Claude Code, type the prompt, hold 1 s. | Keep: the prompt being typed (speed 2x) and a 1 s hold on the full prompt. Cut: opening the terminal, typos you fixed, pauses. |
| 3 | `3-beat2.mov` | BEAT 2 | 0:09.0-0:16.0 | 7 s | Claude shows a preview list of old → new names. You approve. Folder refreshes. | Cut Claude's thinking/waiting entirely, or speed it 4-8x. Keep the moment the result first appears at normal speed. |
| 4 | `4-beat3.mov` | BEAT 3 | 0:16.0-0:27.0 | 11 s | Scroll to the photos it couldn't date. Open one: it's a screenshot or a messaging-app photo. | This is the failure. Keep it at NORMAL speed and hold 1 s on it. Never cut away before the viewer sees what went wrong. Cut the time you spent figuring it out. |
| 5 | `5-beat4.mov` | BEAT 4 | 0:27.0-0:34.0 | 7 s | Prompt with the fix. Re-run. Leftovers land in their own folder. | Keep: pasting the problem back + the re-run result. Speed the fix 4x or jump-cut straight to the re-run. |
| 6 | `6-ending.mov` | ENDING | 0:34.0-0:38.0 | 4 s | Final folder sorted by date, scroll top to bottom. | Clean final state, no cursor. Hold the last frame; assemble.sh freezes it if the clip is short. |

## Specific to this video

- Work on a copy of the folder; film yourself making the copy (it's part of the story).
- Capture the preview of old -> new names before Claude renames anything.
- Cut: personal photos. Scroll fast or use thumbnails at small size.

## Assemble

```bash
python3 tools/caption.py content/scripts/04-photo-renamer.md --check   # must pass: no [brackets] left
tools/assemble.sh -s content/scripts/04-photo-renamer.md -a vo/04.m4a clips/04
```
