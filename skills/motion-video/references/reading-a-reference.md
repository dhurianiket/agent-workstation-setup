# Reading a reference video

The goal is a written spec precise enough that someone who never saw the video could rebuild its motion.

## Order of work

1. **Probe.** `read_video.py probe ref.mp4` gives size, fps, length, the cuts and a motion map in 0.1 s bins. Note the median shot length: it is the pace of the video.
2. **Overview.** `read_video.py sheet ref.mp4 --every 1` (or `--every 0.5` for short clips). Name each section: hook, intro, point 1, transition, outro…
3. **Frames at every event.** For each cut and each peak in the motion map, extract every frame from 0.3 s before to 0.6 s after at the video's own fps (`frames --fps 30`). Look at every sheet. Sheets one second apart miss everything that matters.
4. **Zoom on details.** `read_video.py crop` on small text, edges of a moving word (blur or no blur?), the edge of a wipe (soft or hard?).
5. **Write the spec** (template below). Times are frame numbers divided by fps; write them to 0.01 s.

## What to read in the frames

- **First and last frame of each movement:** start time and duration. Count frames: 3 frames at 30 fps = 0.1 s.
- **The middle frames:** the easing. Big jumps early and tiny steps late = ease-out (most entrances). Tiny steps early, big late = ease-in (most exits and push-ins). Goes past the end position and comes back = overshoot (outBack or spring). Even steps = linear (drifts, tickers).
- **Smear or blur on moving things:** motion blur. Note on which frames it appears; it usually lasts only the 2–4 fastest frames.
- **Direction and distance:** relative to the element's own size ("slides in from the right by about one word width").
- **Stagger:** the delay between similar items (words, list rows, cards).
- **Order and overlap:** what starts before what finishes. Pros overlap: the next word starts while the previous one is still settling.
- **The camera:** is the whole frame slowly zooming or drifting? Almost always yes in good motion work. Note the speed (for example 4% scale over the whole shot).
- **Transitions:** cut, flash, push-in with blur, whip pan, mask reveal (circle, bar, shape), match cut, zoom-through. Note what the last frame of the old shot and the first frame of the new one look like.
- **Text:** font style (serif, grotesk, condensed, script), weight, size as a share of frame width, case, line spacing, where it sits, how many words per screen, highlight colour, how long it stays.
- **Colour:** background, text, one accent. Grain, vignette, gradients.
- **Sound:** where hits, whooshes and risers land relative to the picture (usually on the first frame of the movement, or 1–2 frames before a cut).

## Spec template (`video-work/ref/spec.md`)

```markdown
# Reference: <file>, <w>x<h>, <fps> fps, <duration> s
Pace: median shot <x> s; cuts at <list>
Style board: background <...>; text <font kind, weight, size % of width, colour>; accent <...>; texture <...>
Camera: <drift / zoom per shot>

| # | element | start | dur | from -> to | easing | blur | notes |
|---|---------|-------|-----|------------|--------|------|-------|
| 1 | word "Ever" | 0.10 | 0.10 | scale 0.6 -> 1, opacity 0 -> 1 | outBack | 8 -> 0 | pops in 3 frames |
| 2 | word "Wondered" | 0.33 | 0.20 | y -140 -> 0 | outBack (overshoot ~6%) | motion blur on 0.33-0.40 | yellow bar wipes in under it at 0.40 |
| 3 | camera | 0.00 | 1.00 | scale 1 -> 1.04 | linear | - | slow push for the whole shot |
| 4 | cut to image | 1.07 | 0.07 | white flash 0 -> 0.9 -> 0 | - | - | then focus pull blur 16 -> 0 over 0.2 s |
```

When you build for the user's own content, keep the rows (timing, easing, blur, direction) and replace the content.
