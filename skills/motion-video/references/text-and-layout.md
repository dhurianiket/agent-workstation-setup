# Text and layout

Most "the video looks cheap" problems are text problems. These rules prevent them.

## Type
- At most two families: one display face for big lines, one clean sans for labels. A script or serif accent for one word is allowed as a third voice.
- Load fonts from files in the build folder with `@font-face` (free fonts with an open licence, such as those on Google Fonts, or the user's own). Never rely on fonts installed on the computer: the render must look the same everywhere. `Motion.ready` waits for fonts before the first frame.
- Hindi, Arabic and other scripts need a font that has those letters (for example Noto Sans Devanagari). Check a still: missing letters show as boxes.
- Sizes for a 1080 px wide frame: hook word 140–220 px, headline 80–120 px, body line 52–64 px, label 30–38 px. Never under 30 px.
- Line height 0.95–1.1 for display text, 1.25–1.4 for sentences. Letter spacing slightly negative for big display text (-1% to -3%), positive for small caps labels (+5% to +12%).
- Max about 4–6 words per line, 3 lines per screen. Break lines by meaning, not by width.

## Layout
- Work on a grid: 60 px side margins, content aligned to one left edge or centred, never both on one screen.
- Keep the safe zone (see video-types.md). `render.py --check` reports anything outside it.
- Leave space: text should cover less than about 40% of the frame.
- Group things that belong together; separate groups by at least one line height.

## Measuring, not guessing
- Read sizes from the layout: `Motion.box(el)` (ignores transforms in flight), `el.offsetWidth`. A width read with `getBoundingClientRect` while the element is scaled or sliding is wrong.
- When a bar, underline or box must fit text, measure the text after fonts load (inside the script that runs before `Motion.ready`).
- Long or user-supplied lines: `Motion.fit(el, maxWidth)` shrinks the font until it fits; then check the result is still above the minimum size.

## Colour and contrast
- Text on images: a gradient or blurred panel behind it, or a soft text shadow; contrast must hold on the busiest frame of the clip.
- One accent colour used for one purpose (the key word, the highlight bar), the rest neutral.
- Do not put light grey text on a light background, or saturated red on saturated blue.

## Words themselves
- Copy every on-screen word from the script, then read each screen against the script once more: spelling, numbers, names, punctuation.
- Numbers and prices exactly as the source says them, with the currency.
- Brand and product names with their official capitalisation.
