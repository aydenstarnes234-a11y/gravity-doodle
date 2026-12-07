# Shot list 10. A website for my friend's business

- Script: [../scripts/10-friend-business-website.md](../scripts/10-friend-business-website.md)
- Length: 40 s, 6 clips
- Clips folder: `clips/10/`, one file per row below, named exactly as shown
- See [README.md](README.md) for the recording setup checklist.

## Clips

| # | File | Section | Time | Length | Record this | Cut |
|---|------|---------|------|--------|-------------|-----|
| 1 | `1-hook.mov` | HOOK | 0:00.0-0:02.0 | 2 s | Split: their current page (or "no website" search result) vs. the new site. | Start mid-action: the result or problem must be visible on frame 1. No cursor travel, no loading. Cut the first and last 0.5 s of the raw take. |
| 2 | `2-beat1.mov` | BEAT 1 | 0:02.0-0:09.0 | 7 s | Text file with their hours, services, address, photos folder. Claude Code, type the prompt, hold 1 s. | Keep: the prompt being typed (speed 2x) and a 1 s hold on the full prompt. Cut: opening the terminal, typos you fixed, pauses. |
| 3 | `3-beat2.mov` | BEAT 2 | 0:09.0-0:17.0 | 8 s | Open the site on a laptop browser, scroll top to bottom. | Cut Claude's thinking/waiting entirely, or speed it 4-8x. Keep the moment the result first appears at normal speed. |
| 4 | `4-beat3.mov` | BEAT 3 | 0:17.0-0:29.0 | 12 s | Open it on your phone (screen record the phone). Show what breaks. Hold 1 s. | This is the failure. Keep it at NORMAL speed and hold 1 s on it. Never cut away before the viewer sees what went wrong. Cut the time you spent figuring it out. |
| 5 | `5-beat4.mov` | BEAT 4 | 0:29.0-0:36.0 | 7 s | Phone screenshot pasted into Claude Code. Fix. Phone reload: works. | Keep: pasting the problem back + the re-run result. Speed the fix 4x or jump-cut straight to the re-run. |
| 6 | `6-ending.mov` | ENDING | 0:36.0-0:40.0 | 4 s | Friend's reaction text (with permission) or the final site on the phone. | Clean final state, no cursor. Hold the last frame; assemble.sh freezes it if the clip is short. |

## Specific to this video

- Get your friend's OK in writing before filming their business.
- Record the phone screen with the phone's own screen recorder, at the same time as you change things on the laptop if possible.
- Cut: the friend's personal contact details unless they're public on the site.

## Assemble

```bash
python3 tools/caption.py content/scripts/10-friend-business-website.md --check   # must pass: no [brackets] left
tools/assemble.sh -s content/scripts/10-friend-business-website.md -a vo/10.m4a clips/10
```
