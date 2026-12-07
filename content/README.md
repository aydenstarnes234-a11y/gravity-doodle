# TikTok: building things with Claude Code as a non-programmer

30–45 s vertical (9:16) videos. Every video shows a real build on screen, with one real failure or surprise. Nothing is claimed that wasn't actually produced.

## Files

- `ideas.md`: 20 build ideas with status (planned → built → filmed → posted)
- `scripts/`: one script per idea; format in `scripts/README.md`
- `shotlist/`: what to record per script, timing, and what to cut; setup checklist in `shotlist/README.md`
- `trends.md`: weekly trend log and which ideas fit which format

## Workflow for one video

1. **Build it for real**, with the screen recorder running the whole time.
2. **Fill in the script**: replace every `[BRACKET]` with what really happened. If the failure was different, rewrite that beat.
3. **Check it**: `python3 tools/caption.py content/scripts/NN-*.md --check`. Must pass: under 120 VO words, captions under 8 words, no brackets left, 30–45 s.
4. **Cut clips** per the shot list into `clips/NN/`.
5. **Record VO** into `vo/NN.m4a`, reading the filled-in script.
6. **Assemble**: `tools/assemble.sh -s content/scripts/NN-*.md -a vo/NN.m4a clips/NN` → `out/NN-*.mp4` (1080x1920, captions burned in).
   - Draft cut before the script is final: add `-d`.
   - Want to add captions in TikTok instead: add `-n`, and get the SRT with `python3 tools/caption.py SCRIPT`.

Needs `ffmpeg` (macOS: `brew install ffmpeg`) and `python3`.
