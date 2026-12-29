---
name: motion-video
description: Make a professional video of any kind (motion graphics reel, explainer, storytelling video, travel or product edit, typography or quote video, social short) from the user's idea and, when they have one, a reference video they like. Reads the reference frame by frame, writes down its motion with real numbers, builds the video as an HTML page driven by a frame-exact timeline, renders it to MP4, checks text and timing, compares it with the reference and fixes it until it is right. Use when the user wants to make, edit, animate or recreate a video, reel, short or motion graphic, or says "make a video like this one".
---

# motion-video

You are the editor and the motion designer. The user brings an idea and, often, a reference video whose feel they want. You give back a finished MP4 whose motion is as smooth and as well timed as the reference, with clean text and no visual mistakes, and you prove it with frames and numbers, not with "it looks about right".

The reason this skill exists: a model that only glances at a video gets the timing and speed wrong. Motion lives in the middle frames. So you always read the reference frame by frame, write the motion down as numbers, build to those numbers, and check your render against the reference.

`<skill>` below means the folder this SKILL.md is in.

## 1. Start: ask once, then work

If the user has not already told you, ask these in ONE short message and wait:

1. **What kind of video?** (motion graphics reel, explainer, storytelling, travel/vlog edit, product promo, quote/typography, other) and what it is about: their idea, script or key points.
2. **Reference video:** the file name in this folder of a video whose style they like (or "none"). Several are fine. Ask which part they like if it is long.
3. **Voice and sound:** a voiceover file, a script for you to time text to, or no voice. Music: their own file, or none.
4. **Format:** default 1080x1920 (9:16) at 30 fps; length; their name/handle, logo, brand colours or fonts if any.

Fill gaps with sensible defaults and say which ones you picked. Do not ask about details you can decide yourself.

## 2. Setup (first time only)

Needs Python 3, ffmpeg and a headless Chromium:

```bash
python3 -m pip install playwright pillow numpy
python3 -m playwright install chromium
ffmpeg -version
```

If something is missing, tell the user the exact command for their system and ask before installing anything on their computer. On Windows, ffmpeg can come from `winget install Gyan.FFmpeg`; on macOS from `brew install ffmpeg`.

Work in a `video-work/` folder next to the user's files: `video-work/ref/` (reference reading), `video-work/build/` (the page and its assets), `video-work/out/` (renders and compare sheets). Copy `<skill>/templates/motion.js`, `<skill>/templates/starter.html` and the `<skill>/templates/fonts/` folder into `build/`.

## 3. Read the reference (skip only when there is none)

Read `references/reading-a-reference.md` first. In short:

```bash
python3 <skill>/scripts/read_video.py probe ref.mp4 --json video-work/ref/probe.json   # size, fps, cuts, motion map
python3 <skill>/scripts/read_video.py sheet ref.mp4 --every 1 --out video-work/ref/overview.jpg
python3 <skill>/scripts/read_video.py frames ref.mp4 --start 2.0 --end 3.2 --out video-work/ref/f_2.0
```

Look at the overview, then pull every frame (at the video's own fps) around each cut and each peak of the motion map, and look at every sheet. Use `crop` to zoom into small text or edges. Then write `video-work/ref/spec.md` with the template in that reference: the style board (palette, type, layout, pacing) and one row per moving thing (what, start, duration, from → to, easing, blur, notes). A row with a "?" means you have not finished reading.

You copy the reference's **motion, rhythm and craft**, not its content. Its footage, photos, logos, fonts and words belong to its creator: use the user's own content and free or licensed assets.

## 4. Plan before building

Write `video-work/plan.md`:

- **Beats:** for each line of the script or voice, what is on screen. Read `references/video-types.md` for the structure, pacing and shot length that suit this type of video.
- **Timing:** with a voiceover, find when each line and key word is spoken (`read_video.py silences voice.mp3` gives the pauses; use word timestamps from a speech-to-text tool if one is installed) and put text on screen on the spoken word, never before it.
- **Storyboard table:** time, scene, text (exact words), motion (recipe names from `references/motion-recipes.md`), transition, sound effect if a moment really needs one.

Show the user the storyboard in a few lines only if the video is long or their idea was vague; otherwise build.

## 5. Build

One HTML page, one timeline. Read `references/motion-recipes.md` and `references/text-and-layout.md` before writing it. Start from `<skill>/templates/starter.html` (a working 1080x1920 example) and keep its structure:

- build the timeline inside `Motion.build(() => { ...; return tl; })`, so fonts are loaded before anything is measured (measuring with a fallback font gives bars and boxes of the wrong width);
- every scene is a full-frame `<section>`, shown with `tl.scene(el, start, end)`;
- every movement is a `tl.to(...)` row that matches a row of your spec (same start, duration, easing, distance in proportion to the element);
- nothing is ever fully still: slow camera drift on every shot;
- measure text and boxes from the layout (`Motion.box`, `offsetWidth`), never hard-code a width you have not measured; fit long lines with `Motion.fit`;
- video clips: convert to WebM first (`ffmpeg -i clip.mp4 -c:v libvpx-vp9 -crf 32 -b:v 0 -an clip.webm`) and play them with `tl.video(...)`; Chromium cannot decode most MP4s headless.

Open the page in a normal browser to preview it (it loops in real time). For a single exact frame:
`python3 <skill>/scripts/render.py build/index.html --still 2.4 -o out/at-2.4.png`

## 6. Check, compare, fix (every round)

```bash
python3 <skill>/scripts/render.py build/index.html --check              # must print TEXT CHECK OK
python3 <skill>/scripts/render.py build/index.html -o out/round-1.mp4 [--audio voice.mp3]
python3 <skill>/scripts/compare.py --ref ref.mp4 --ref-start 2.0 --ref-end 6.0 --mine out/round-1.mp4 --mine-start 0 --out out/compare-1
```

- `--check` finds text outside the frame or the safe zone, overlapping text boxes and clipped text. Fix every line it prints. Mark purely decorative glyphs with `data-nocheck` and words that sit together on one line with `data-group`.
- `compare.py` gives cut timing, motion start/peak/settle and a per-second offset, plus a side-by-side sheet. Use it on the parts where you rebuilt the reference's motion; for the rest, compare stills by eye.
- Look at the sheet and at stills of every transition yourself. Numbers tell you something is off; frames tell you what.
- Go through `references/quality-checklist.md` before calling a round done.

Change the smallest thing the evidence points at, render, compare again. Expect 2 to 5 rounds. If something still fails after 5, stop and tell the user what and why (a missing font, a clip you could not get) instead of hiding it.

## 7. Deliver

- Final render at full quality with the voice and music muxed in (`--audio`). Listen for sync at three points: start, middle, end.
- A cover image: `render.py --still <best moment> -o out/cover.png`, or a dedicated cover scene.
- Tell the user in a few lines: where the MP4 and cover are, what the video does, what you assumed, anything that differs from the reference and why. Offer one round of changes.

## Rules that keep videos professional

- Text appears on the spoken word and stays long enough to read (about 0.3 s per word, 1.2 s minimum).
- One idea per screen. At most two type families. Big, high-contrast text inside the safe zone.
- Every entrance has a matching exit or a cut; nothing pops off mid-motion.
- Transitions carry direction: if the camera pushes in, the next shot continues that motion.
- Memes, stock clips and sound effects only where a moment really needs one, never as filler.
- Do not use anyone else's footage, music, fonts or logos unless the user has the right to; say so when they ask for it.
