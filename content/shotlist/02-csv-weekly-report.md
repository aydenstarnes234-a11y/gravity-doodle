# Shot list 02. CSV sales data → weekly report

- Script: [../scripts/02-csv-weekly-report.md](../scripts/02-csv-weekly-report.md)
- Length: 42 s, 6 clips
- Clips folder: `clips/02/`, one file per row below, named exactly as shown
- See [README.md](README.md) for the recording setup checklist.

## Clips

| # | File | Section | Time | Length | Record this | Cut |
|---|------|---------|------|--------|-------------|-----|
| 1 | `1-hook.mov` | HOOK | 0:00.0-0:02.0 | 2 s | Split screen: messy CSV open in a spreadsheet (left), finished one-page report with a chart (right). Both visible on frame 1. | Start mid-action: the result or problem must be visible on frame 1. No cursor travel, no loading. Cut the first and last 0.5 s of the raw take. |
| 2 | `2-beat1.mov` | BEAT 1 | 0:02.0-0:10.0 | 8 s | Folder with sales.csv. Open Claude Code, type the prompt (speed up 2x), hold 1 s on the full prompt. | Keep: the prompt being typed (speed 2x) and a 1 s hold on the full prompt. Cut: opening the terminal, typos you fixed, pauses. |
| 3 | `3-beat2.mov` | BEAT 2 | 0:10.0-0:18.0 | 8 s | Claude writing the script and running it (speed through). The report file opens in the browser. | Cut Claude's thinking/waiting entirely, or speed it 4-8x. Keep the moment the result first appears at normal speed. |
| 4 | `4-beat3.mov` | BEAT 3 | 0:18.0-0:31.0 | 13 s | Zoom on the report total: [WRONG TOTAL]. Cut to the spreadsheet with a SUM of the same column: [REAL TOTAL]. Hold on the mismatch for 1 s. Then show the cell that caused it. | This is the failure. Keep it at NORMAL speed and hold 1 s on it. Never cut away before the viewer sees what went wrong. Cut the time you spent figuring it out. |
| 5 | `5-beat4.mov` | BEAT 4 | 0:31.0-0:38.0 | 7 s | Paste the mismatch into Claude Code. Show its fix, re-run, the total now matches. | Keep: pasting the problem back + the re-run result. Speed the fix 4x or jump-cut straight to the re-run. |
| 6 | `6-ending.mov` | ENDING | 0:38.0-0:42.0 | 4 s | Run the one command; report opens with the correct total. Freeze on the chart. | Clean final state, no cursor. Hold the last frame; assemble.sh freezes it if the clip is short. |

## Specific to this video

- Prepare a made-up sales.csv before filming; keep a copy of the messy original so the failure reproduces.
- Capture the spreadsheet SUM yourself (select column, read total in the status bar) so the real total is on screen.
- Cut: any customer names in the CSV, even fake-looking ones, unless you invented them.

## Assemble

```bash
python3 tools/caption.py content/scripts/02-csv-weekly-report.md --check   # must pass: no [brackets] left
tools/assemble.sh -s content/scripts/02-csv-weekly-report.md -a vo/02.m4a clips/02
```
