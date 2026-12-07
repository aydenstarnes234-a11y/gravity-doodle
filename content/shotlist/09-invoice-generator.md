# Shot list 09. An invoice generator so I stop editing a Word template

- Script: [../scripts/09-invoice-generator.md](../scripts/09-invoice-generator.md)
- Length: 36 s, 6 clips
- Clips folder: `clips/09/`, one file per row below, named exactly as shown
- See [README.md](README.md) for the recording setup checklist.

## Clips

| # | File | Section | Time | Length | Record this | Cut |
|---|------|---------|------|--------|-------------|-----|
| 1 | `1-hook.mov` | HOOK | 0:00.0-0:02.0 | 2 s | Fill a short form, click "Make PDF", a clean invoice opens. | Start mid-action: the result or problem must be visible on frame 1. No cursor travel, no loading. Cut the first and last 0.5 s of the raw take. |
| 2 | `2-beat1.mov` | BEAT 1 | 0:02.0-0:08.0 | 6 s | Your old Word template with highlighted bits you always edit. Cut to Claude Code, type the prompt, hold 1 s. | Keep: the prompt being typed (speed 2x) and a 1 s hold on the full prompt. Cut: opening the terminal, typos you fixed, pauses. |
| 3 | `3-beat2.mov` | BEAT 2 | 0:08.0-0:15.0 | 7 s | Form opens. Fill client, items, rate. PDF appears with the invoice number. | Cut Claude's thinking/waiting entirely, or speed it 4-8x. Keep the moment the result first appears at normal speed. |
| 4 | `4-beat3.mov` | BEAT 3 | 0:15.0-0:26.0 | 11 s | Type a very long client name and ten line items. PDF breaks (show exactly how). Hold 1 s. | This is the failure. Keep it at NORMAL speed and hold 1 s on it. Never cut away before the viewer sees what went wrong. Cut the time you spent figuring it out. |
| 5 | `5-beat4.mov` | BEAT 4 | 0:26.0-0:32.0 | 6 s | Prompt the fix, re-make the same invoice, it fits. | Keep: pasting the problem back + the re-run result. Speed the fix 4x or jump-cut straight to the re-run. |
| 6 | `6-ending.mov` | ENDING | 0:32.0-0:36.0 | 4 s | Scroll the final PDF. | Clean final state, no cursor. Hold the last frame; assemble.sh freezes it if the clip is short. |

## Specific to this video

- Invent the client and amounts. Capture the old Word template with your real details covered.
- Capture the broken PDF at 100% zoom so viewers can see exactly what broke.

## Assemble

```bash
python3 tools/caption.py content/scripts/09-invoice-generator.md --check   # must pass: no [brackets] left
tools/assemble.sh -s content/scripts/09-invoice-generator.md -a vo/09.m4a clips/09
```
