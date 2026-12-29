---
name: stage-type-motion
description: Makes "stage-set kinetic typography" motion videos from ANY script, with no footage: every line becomes one lit stage world (flat coloured wall + glowing floor), one small lead-in line, one big sliced slab KEYWORD that glitches in, and one hero prop (a figure built from tiny glyph characters, a lit object, a 3D-tilted UI/poster/image card, a crowd with one highlighted person, or a spotlight on a lone builder), joined by whip / glitch / zoom / dip transitions and synced SFX. Use when a script, voice-over or idea should become a reel or 16:9 video in this look, or when Shivam asks for "us reference jaisi" motion video. Works standalone; for Shivam's own reels combine it with reel-editing-style (see the house section at the end).
---

# stage-type-motion

Built Dec 20, 2026 from Shivam's reference video (62 s, 16:9, "nobody drew this video" style essay) read frame by
frame, plus ideas from the Motion Video Director skill on GitHub (that repo says "All rights reserved": nothing was
copied from it; this skill, its engine and tools are our own code and words). Fonts are OFL (licences in engine/fonts).

## 1. The look in one paragraph
A video essay told as a chain of **stage sets**. Each sentence gets its own world: a saturated back wall (red, cream,
emerald, crimson, teal, gold) meeting a floor at a soft glowing horizon, vignette, film grain, faint vertical scan
texture. The words come in two sizes: a quiet **lead-in** ("no", "think about", "AI could barely finish a sentence")
typed word by word in a thin grotesk, then the **KEYWORD** in a heavy slab serif, white, glowing, with thin cuts through
the letters, always ending in a full stop ("DESIGNER." "2024." "MAKING THINGS UP."). The keyword arrives with a
horizontal slice glitch and RGB split, then settles. Beside the words stands **one hero prop** on the floor, lit,
floating, with a tiny twinkling star. Sometimes the keyword is crossed out with a red line and slides apart in two
halves ("AFTER EFFECTS." "TALENT."). Worlds change with a horizontal whip-smear, a slice glitch, a zoom-through or a
quick dip. One idea per world, about 1.6-2.5 s each, never a static frame longer than ~1.5 s.

## 2. Where each device appears in the reference (so you know when to use it)
| Device | Reference moment | Use it for |
|---|---|---|
| Glyph-particle figure (object made of tiny characters, assembles from scattered dots, shimmers) | hand drawing (0-2 s), horse "every frame" (5-7 s), money (40 s), runners (44 s) | anything "made of code/data", living things, abstract nouns |
| Lit hero object on the floor | pen, film camera, reel, clock, robot head, trophy, sword | concrete nouns, proof, the thing the line talks about |
| 3D-tilted card (poster, website, chart, screen) | "it designs POSTERS / builds WEBSITES / directs ANIMATIONS" (20-24 s), YouTube card (51 s) | real screenshots, UI, products, results (house rule: real ones only) |
| Strike + split | "no AFTER EFFECTS." "the gap isn't TALENT." | negations: na / nahi / not / isn't / without |
| Crowd + one highlighted person | "SCROLLING. WATCHING. SLEEPING ON IT. while a few are QUIETLY BUILDING." (32-40 s) | majority vs the few, "most people..." lines |
| Spotlight cone on a lone builder | "most people still think AI is JUST A CHATBOT" (30 s), "KNOWING" (42 s) | the person who acts, a reveal, focus |
| Condensed italic keyword (red/white, letters decode) | SCROLLING / WATCHING / SLEEPING ON IT | quick lists inside one world |
| Glitch-scramble of a whole line | "MAKING THINGS UP." (17 s) | errors, AI hallucination, "fake" |
| Macro push-in (eye with focus brackets) | "you're still HERE. that means you NOTICED." (46-50 s) | the viewer moment, the turn |
| Final 3D laptop showing comments | 54-62 s | CTA (house: follow card instead) |

## 3. Engine (engine/)
`film.html` + `stage.js` + your `plan.js` (+ optional `extra.js` with custom scenes). Logical canvas 1080x1920
(vertical) or 1920x1080 (horizontal); output scaled by `?w=` (1440 = 2K vertical). Deterministic `draw(t)`.
A beat in plan.js:
```js
{ dur: 2.0, world: 'red', lead: 'ye poori reel', key: 'CODE HAI.', label: 'kisi ne draw nahi ki',
  prop: { type: 'glyph', emoji: '🐎', mode: 'ink', at: -0.25, cells: 80, drift: 45 },
  trans: 'whip',            // whip | glitch | zoom | dip | cut   (td = transition length, default 0.32 s)
  strike: true,             // red cross-out + split (strikeAt auto = keyAt + 0.75)
  cond: true, condCol: '#ff3b3b',   // condensed italic decoding keyword instead of the slab
  push: true, pushX, pushY,         // camera dives into a point in the last 0.5 s (text fades first)
  swap: { key: 'MONEY.', at: 1.2 }, // second keyword in the same slot
  leadTimes: [..], keyAt: 0.9,      // exact times from the voice (plan.py --timing fills these)
  scene: 'myScene', cues: [{ k: 'chime', t: 1.1 }] }
```
Props: `glyph` (any emoji silhouette -> glyph particles; modes ink / ember (glowing) / ghost), `glyph2` (several),
`solid` (colour emoji lit like a studio object), `card` (kind web | poster | chart | code | image with `src`),
`crowd` (`hi`, `hiAt`), `spot` (`custom: true` to put your own character under it), `none`.
Worlds: red, crimson, cream, emerald, teal, gold (house-safe) and navy, ink (reference copies: navy wall / near-black,
NOT for Shivam's reels). Add your own via `STAGE.API.WORLDS.name = {...}` in extra.js.
Custom scenes: `STAGE.register('name', (c, lt, B, api) => {...})` draws inside the beat's camera; `__overlay`
draws on top of everything; `__boot` runs before the first frame. `api` exposes drawFigure, drawCard, drawSpot,
keyword, lead, label, sparkle, easing helpers, WORLDS, horizon(), propPos().

## 4. Making a video from any script (think it through, line by line)
1. **Script -> beats.** One sentence = one beat. For every line decide: what is the ONE word the viewer must keep?
   That is the KEYWORD (1-3 words, caps, full stop). Everything before it is the lead (2-6 words). If the line is a
   negation, strike the keyword. If it compares many vs few, use the crowd. If it names a real product/site, use a
   card with its real screenshot/logo. If it is an object, a lit solid; if it is an idea / living thing / "made by
   code", a glyph figure. Pick worlds so no two neighbours repeat and warm/cool alternate.
   `python3 tools/plan.py script.txt -o film/plan.js [--house] [--timing timing.json] [--handle @name]` does a first
   pass (keyword split, emoji choice from the words, strike on negations, world rotation, transitions); then read the
   plan and fix every beat by hand: better emoji, better keyword, card where proof exists.
2. **Timing.** With a voice: run Whisper per line (house tool reel-editing-style/tools/transcribe_segments.py), make
   `{"lines":[{"start","end","words":[{"w","start"}]}]}` and pass `--timing`; the keyword lands on its spoken word.
   Without voice: plan.py uses reading time (0.9 s + 0.3 s per word, min 1.6 s).
3. **Look at the motion, not stills:** `python3 tools/render.py film --sheet 0 8 -o sheet.jpg` (8 fps contact sheet,
   seconds) for each part. Check: frame 0 already has something on screen; no static stretch > 1.5 s; text never
   over a busy prop; transitions read; strike happens after the keyword is readable (~0.7 s).
4. **Text check** (house): `/opt/videoenv/bin/python -I ../reel-editing-style/tools/text_check.py film --fonts Key,Lead,Label,Cond,Glyph,Mono`
   must say OK. Glyph figures are sprites, so they are not counted as text.
5. **Render:** `python3 tools/render.py film --w 1440 -o video.mp4` (2K vertical, 60 fps, 4 browsers; ~16 s took
   a few minutes). Horizontal plan: `--w 1920` or `--w 2560`.
6. **Sound:** `python3 tools/render.py film --events -o events.json` then
   `python3 tools/sound.py events.json --dur <s> -o mix.wav [--voice vo.wav] [--music bed.wav]`.
   One sound per visible event (key = low boom, whip = whoosh, glitch = glitch burst, strike = glitch/thump,
   crowd highlight = chime, card/solid pop = click, lead = soft tick), rotated so no file repeats back to back.
   Missing files are synthesized. Mix -14 LUFS / -1.5 dBTP; music ducked under the voice.
7. **Mux:** `ffmpeg -i video.mp4 -i mix.wav -map 0:v -map 1:a -c:v libx264 -crf 17 -preset slow -pix_fmt yuv420p -c:a aac -b:a 192k -shortest -movflags +faststart out.mp4`.

## 5. Type and layout rules
- Fonts: Key = Alfa Slab One (keyword), Lead = Inter Display Light, Label = Anek Latin Bold (spaced caps), Cond =
  Archivo Bold Italic, Glyph = Space Mono Bold (particles).
- Vertical: lead at 20% height, keyword under it (150 px, fitted to 84% width), prop centred above the horizon (70%),
  label 150 px under the horizon. Horizontal: text block left (6.5% x, 40% y), prop right third.
- Keyword: max ~14 characters at full size; longer gets fitted smaller, so split long ideas into two beats.
- Keep the top ~220 px and bottom ~320 px (1080 scale) free of important text on 9:16 (Instagram UI).
- One accent only per world (the red strike / red highlight); everything else white or ink.

## 6. QA before sending
- Every frame checked in sheets; no cropped text, no text over the prop, no half-drawn card at a cut.
- First frame not empty; last beat holds >= 2 s; no beat static > 1.5 s (use drift, push, swap, cues).
- Real logos/screenshots only on cards; emoji silhouettes are fine for generic objects.
- text_check OK; ffprobe shows the right size, 60 fps, audio present.

## 7. House use (Shivam's reels)
See reel-editing-style SKILL.md, section "Stage-type moments (Dec 20)": his reels keep the v9 Claude Duet base
(warm sunburst canvas, Shivam alive on screen, pills) and borrow these devices for hooks, negations, "most people vs
you" lines and chapter breaks. Never the navy/ink worlds there (no black, no blue), always 2K 60 fps, watermark
@letsdecode.shivam, cover photo with every reel.
Sample: films/stage-type-sample/ (plan.js + extra.js show the Shivam spotlight scene and the v9-style end card).
