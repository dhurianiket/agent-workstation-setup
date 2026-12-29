# Motion recipes

Measured from professional reels, frame by frame, at 30 fps. Use them as starting values, then match the user's reference. Every recipe is written for `motion.js` (`tl.to(target, {start, dur, from, to, ease, mblur})`). Distances are for a 1080 px wide frame; scale them for other sizes.

## Text entrances

**Pop-in word** (hooks, single punchy words): 3 frames.
`from {scale: .6, opacity: 0, blur: 10} to {scale: 1, opacity: 1, blur: 0}`, dur 0.10, ease `outBack`.

**Slam word** (the word that carries the hook): falls in from above, slight overshoot, motion blur.
`from {y: -180, scale: 1.12, opacity: 0} to {y: 0, scale: 1, opacity: 1}`, dur 0.20, ease `outBack`, `mblur: 1`. Follow with a highlight bar (below) 0.05 s after it lands, and a 1–2 frame camera shake (y ±6 px) if the sound has an impact.

**Slide-in with blur** (second word of a line, labels): from the side by about one word width.
`from {x: 220, opacity: 0} to {x: 0, opacity: 1}`, dur 0.25, ease `outExpo`, `mblur: 1.2`.

**Read-along words** (quotes, narration lines, the word appears as it is spoken):
two-step opacity, grey first then full: `{opacity: 0 -> .42}` in 0.07 s linear, then `{opacity: .42 -> 1}` in 0.30 s `outQuad`;
plus `{x: 39 -> 0}` over 0.5 s with ease `[.2, .7, .2, 1]` from the same start. Each word starts on its spoken time; the gap between words is the voice's own rhythm, typically 0.13–0.27 s.

**Rise-up line** (titles, list points): `{y: 60 -> 0, opacity: 0 -> 1, blur: 8 -> 0}`, dur 0.35, ease `outCubic`, stagger 0.06 per word or 0.12 per line.

**Bar wipe + text inside** (subtitles, labels): a colour bar wipes in `{clipR: 100 -> 0}` 0.25 s `inOutCubic`, then the text inside reveals left to right `{clipR: 100 -> 0}` 0.40 s `outCubic`, starting 0.10 s after the bar.

## Emphasis

**Highlight bar behind words**: a solid bar (accent or black) grows from the left: `{scaleX: 0 -> 1}` with `transform-origin: left`, dur 0.45, ease `[.45, 0, .3, 1]`. Text under it changes colour exactly where the bar has passed: put a copy of the text on top in the new colour and animate its `clipR` with the same timing. Measure the bar width from the words (`Motion.box`), never guess it.

**Accent word**: one word per screen in the accent colour or a script font, 1.2–1.3x larger. Never two accents on one screen.

**Underline draw**: an SVG line, `stroke-dashoffset` from its length to 0 in 0.35 s `outCubic` (use `tl.call`).

**Count-up number**: `tl.call(t => el.textContent = Math.round(lerp))` with `outExpo` over 0.8 s; lock the width with `font-variant-numeric: tabular-nums` so the line does not jiggle.

## Camera (wrap each scene's content in a "cam" div)

**Drift**: every shot moves. `{scale: 1 -> 1.04}` (or `y: 0 -> -20`) linear over the whole shot.

**Breath**: a quick step back that makes room for the next line. `{scale: 1 -> .855}` in 0.28 s `[.3, 0, .2, 1]`, then to `.83` by 0.7 s `outCubic`; blur 0 -> 4 -> 0 across the first 0.26 s.

**Open zoom-out** (first shot): `{scale: 2.4 -> 1}` in 0.45 s `outExpo`, blur 12 -> 0.

**Shake on impact**: y +8, -6, +3, 0 over 4 frames (`linear` steps).

## Transitions

**Push-in through** (the strongest default): old scene `{scale: 1 -> 2.2, blur: 0 -> 16, opacity: 1 -> 0}` in 0.20 s `inExpo`; new scene starts at `{scale: 1.6, blur: 12}` and settles `{scale: 1, blur: 0}` in 0.6 s `outExpo`. The motion continues across the cut, so it reads as one move.

**Flash cut**: a white full-frame layer `opacity 0 -> .9 -> 0` over 0.10 s centred on the cut, then the new image focus-pulls `{blur: 16 -> 0}` in 0.20 s.

**Whip**: old scene `{x: 0 -> -1200}` 0.18 s `inExpo` with `mblur: 1.5`; new scene `{x: 1200 -> 0}` 0.25 s `outExpo` with `mblur: 1.5`.

**Circle reveal**: new scene clip-path `circle(0% at x y) -> circle(80% at x y)` over 0.30 s `inOutCubic` (use `tl.call`), starting from the object the eye is on.

**Blur-zoom cut**: last 0.1 s of the old shot `{scale: 1 -> 1.15, blur: 0 -> 10}`; new shot from `{scale: .9, blur: 10}` to rest in 0.25 s.

**Window / card zoom**: push into a UI window or card until it fills the frame, cut to the next content already full-frame, then pull back to show it inside its new frame (0.7 s `outCubic`). Good for explainers that move between topics.

## Pace by moment

| moment | shot length | entrance dur |
|---|---|---|
| hook (first 2 s) | 0.4–1.0 s | 0.07–0.2 s |
| explaining a point | 2–4.5 s | 0.25–0.5 s |
| emotional / quote | 3–6 s | 0.3–0.6 s, read-along |
| list of items | 0.8–1.5 s per item | 0.2–0.3 s |
| outro / call to action | 2–3 s | 0.3 s, then hold |

## Easing cheat sheet

- Things arriving: `outCubic`, `outExpo` (snappier), `outBack` (playful overshoot), `spring` (bouncy).
- Things leaving or pushing in: `inExpo`, `inCubic`.
- Things moving across: `inOutCubic`, `inOutExpo`.
- Drifts and tickers: `linear`.
- Never `linear` for an entrance; never an ease-out for an exit.
