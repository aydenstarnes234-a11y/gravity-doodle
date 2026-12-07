# Shot list 03. Receipt photos → expense spreadsheet

- Script: [../scripts/03-receipts-to-spreadsheet.md](../scripts/03-receipts-to-spreadsheet.md)
- Length: 40 s, 6 clips
- Clips folder: `clips/03/`, one file per row below, named exactly as shown
- See [README.md](README.md) for the recording setup checklist.

## Clips

| # | File | Section | Time | Length | Record this | Cut |
|---|------|---------|------|--------|-------------|-----|
| 1 | `1-hook.mov` | HOOK | 0:00.0-0:02.0 | 2 s | Grid of receipt photos on the left, filled spreadsheet on the right. Both on frame 1. | Start mid-action: the result or problem must be visible on frame 1. No cursor travel, no loading. Cut the first and last 0.5 s of the raw take. |
| 2 | `2-beat1.mov` | BEAT 1 | 0:02.0-0:09.0 | 7 s | Folder of receipt photos (scroll fast). Claude Code open, type the prompt, hold 1 s on it. | Keep: the prompt being typed (speed 2x) and a 1 s hold on the full prompt. Cut: opening the terminal, typos you fixed, pauses. |
| 3 | `3-beat2.mov` | BEAT 2 | 0:09.0-0:17.0 | 8 s | Claude building and running it (speed up). Spreadsheet opens with [N] rows. | Cut Claude's thinking/waiting entirely, or speed it 4-8x. Keep the moment the result first appears at normal speed. |
| 4 | `4-beat3.mov` | BEAT 3 | 0:17.0-0:29.0 | 12 s | Highlight the wrong row. Cut to the matching photo, zoom on the real number. Hold the two side by side for 1 s. | This is the failure. Keep it at NORMAL speed and hold 1 s on it. Never cut away before the viewer sees what went wrong. Cut the time you spent figuring it out. |
| 5 | `5-beat4.mov` | BEAT 4 | 0:29.0-0:36.0 | 7 s | Prompt asking for the fix. Re-run. Show the corrected row and [what you added, e.g. a "check me" column]. | Keep: pasting the problem back + the re-run result. Speed the fix 4x or jump-cut straight to the re-run. |
| 6 | `6-ending.mov` | ENDING | 0:36.0-0:40.0 | 4 s | Drop new photos in the folder, run it, new rows appear. | Clean final state, no cursor. Hold the last frame; assemble.sh freezes it if the clip is short. |

## Specific to this video

- Photograph receipts flat, good light. Blur card digits and address in the edit.
- Capture: the wrong row AND the photo it came from, same zoom level, for a side-by-side.

## Assemble

```bash
python3 tools/caption.py content/scripts/03-receipts-to-spreadsheet.md --check   # must pass: no [brackets] left
tools/assemble.sh -s content/scripts/03-receipts-to-spreadsheet.md -a vo/03.m4a clips/03
```
