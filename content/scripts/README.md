# Script format

One file per idea: `NN-short-name.md`. `tools/caption.py` will read this format later, so keep the markers exact.

- Each section starts with `## NAME [m:ss-m:ss]`: HOOK, BEAT 1–4, ENDING.
- `SCREEN:` what the screen recording shows (the recording cue).
- `VO:` the voiceover. **All VO lines together stay under 120 words.**
- `CAPTIONS:` one caption per `- ` line, **under 8 words each**. caption.py spreads them evenly across the section's time window.
- `[BRACKETS]` are things you fill in **after** the build is filmed. Don't publish a script that still has brackets in it.

The HOOK has to show the result or the problem by the 2-second mark.
