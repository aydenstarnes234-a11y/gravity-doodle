# Shot lists

One file per script. Each row is one clip for `tools/assemble.sh`, in order. Name the files exactly as listed and put them in `clips/NN/`.

## How to record a build

1. **Record the whole build session in one go.** Start the screen recorder before you open Claude Code and stop it after the final result. Failures are unpredictable, so you can't film them "later". Cut the clips out of this one long recording afterwards.
2. Note the time (or press a marker key) when: the prompt is fully typed, the first result appears, something goes wrong, the fix works.
3. Then record the **hook** and **ending** clips separately, clean, with no cursor wandering.
4. Cut each clip out of the long recording (QuickTime Trim, CapCut, or `ffmpeg -ss START -to END -i full.mov -c copy clips/NN/3-beat2.mov`).
5. Clips can be any length: `assemble.sh` trims a clip that runs long and freezes the last frame of one that runs short. Still, aim close to the length in the table. A frozen frame longer than 2 s looks broken.

## Recording setup checklist

- [ ] Do Not Disturb on, notifications hidden, other apps closed.
- [ ] Terminal font 20pt or bigger; browser zoom 150%. Phone viewers need to read it.
- [ ] Recording at 1080p or higher. Landscape is fine: `assemble.sh -f blur` (default) puts it on a blurred 9:16 background. Use `-f crop` for phone recordings.
- [ ] Only fake or anonymized data on screen. Check the desktop, tab titles and file names too.
- [ ] System audio on only if the video needs sound (timer, voice memo).
- [ ] Voiceover recorded separately into `vo/NN.m4a` after the edit, read from the filled-in script.

## Cutting rules for every video

- The hook shows the result or the problem in the first 2 seconds. No intro, no logo.
- Never speed up or cut away from the failure. That moment is the reason people watch.
- Hold 1 s on any text the viewer has to read (prompt, error, wrong number).
- Cut all waiting. Speed generation 4-8x or jump-cut.
- Don't use any clip from a different attempt to make a step look like it worked. If you rebuilt something, the video shows the rebuild.
