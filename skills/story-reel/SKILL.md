---
name: story-reel
description: Makes a vertical 9:16 Instagram reel from a short script and a voice recording, with warm paper, big type that appears on the spoken word, and glass that really bends the text behind it. Use when someone asks for a reel like the STORY reel by @letsdecode.shivam, or gives you this kit.
---

# STORY reel kit: instructions for the AI tool

You build a reel of about 20 seconds, 1440 x 2560, 60 fps, in plain JavaScript. No Blender and no graphics card needed. Everything is in this folder: do not look for other files of ours. Do the steps in order and show the person pictures before the full render.

## 1. Ask for three things
- voice.mp3 (or voice.wav, voice.m4a): their own voice, or a voice they are allowed to use.
- script.txt: the same words as the voice. Tags like [energetic] are ignored.
- Their handle, for example @name.
If there is no script yet, write one with them (pattern below) and stop until the voice is recorded.

## 2. Set up (needs Node.js 22, 24 or 26)
Run these in an empty folder, one at a time:
```
npm init -y
npm install playwright@1 ffmpeg-static@5 @huggingface/transformers@4
npm install @fontsource/anton@5 @fontsource/instrument-serif@5
npm install @fontsource/space-mono@5 @fontsource-variable/inter@5
node node_modules/ffmpeg-static/install.js
npx playwright install chromium
```
The install.js line matters: npm 12 does not run install scripts by itself, so FFmpeg would be missing. On Linux, if the browser does not start, run: npx playwright install --with-deps chromium

## 3. Copy the five files
index.html, engine.js, film.js, words.mjs and render.mjs lie beside this SKILL.md. Copy them into the person's project folder and change only the copies.

## 4. Time the words
Run: node words.mjs (for another language: node words.mjs hi). It listens to the voice and writes words.json: every script word with its second. The first run downloads a speech model of about 80 MB. Read the printed list. Where it says "heard: ...", check that the time still fits between its neighbours, and correct words.json by hand if not.

## 5. Fit film.js to the script
- Set NAME to the person's handle.
- at(n) is the time of word n in words.json, counted from 0. Change every at(...) number, the words on screen, the scene starts in S and the lists FAST, SFX and HITS so that they match the new script.
- Keep one idea per scene. Use the scene that fits the line, leave out what you do not need, and do not leave words from the old script. They also sit in FEED, PAGE, WORDS, letters('FX') and coverFrame().
- Fewer or more scenes: S, SCENES and HITS must fit each other, and window.END is the end of the reel in seconds.
- The words on screen are the words in the voice. Do not invent facts, numbers or logos.

## 6. Look before you render
Run: node render.mjs still 1 3 5 (any seconds). Open every picture in the folder stills and check:
- Every word appears when it is spoken. Take a still 0.3 s after each key word.
- No two words touch or overlap, and nothing is cut.
- Text stays between x 176 and 1264. Below the middle it ends before x 1100, because Instagram's buttons sit there. Nothing important above y 256 or below y 2040.
- A word under a glass tile fits its flat middle: letter height under half of the tile height.
Fix, take the stills again, then show them to the person and ask if you should render.

## 7. Render and check
Run: node render.mjs (writes reel.mp4) and node render.mjs cover (writes cover.png). A 20 second reel took about 5 minutes on a 4-core computer. For a quick test set FPS to 30 in engine.js. Then check the length, and tell the person to listen once with earphones. Music: they add it in Instagram when they post.

## The script pattern (about 50 words, 20 seconds)
1. Hook: a problem they feel. 2. Not this: the thing they blame. 3. It's this: the real cause, one word. 4. Proof: what goes wrong without it. 5. Plan: three short steps. 6. Payoff: what they get. 7. Ask: comment one word.

## The look
- Paper #f9f4e9 with soft window light from the top left. Ink #17181c, red #e2210f, orange #ff7a00, green #009a58, grey #a59d8e. One loud colour per scene, never a black or neon background.
- Type: Anton for the one key word (200 to 720 px), Inter 800 and 300 for the sentence, Instrument Serif italic for the soft word, Space Mono for tiny labels.
- Words rise in 0.3 s. The key word punches in from 1.7 times its size. Scenes change in 0.4 s with motion blur.
- Glass goes on last, over text that is already there, so that it has something to bend.
- Sounds follow what you see: whoosh on a scene change, thud on the key word, glass when glass lands. Not on every word.

## Scenes you can reuse from film.js
- hook: a round lens slides over scrolling grey text, a huge number, letters that lose their grip.
- problem: a glass object with a red strike through its name.
- truth: a page of small text, the lens lands on the key word and makes it bigger.
- proof: thick glass letters that shatter on the word.
- plan: three glass tiles drop on a sheet, one for each step.
- ask: a glass comment bar that types the word to comment.

## Functions in engine.js
- text(c, words, x, y, font, size, colour, {align, a, blur}): flat text. Fonts: big, bold, thin, serif, mono.
- word(...same, t, start): rises in at start. punch(...same, t, start): slams in. sag(c, words, x, y, font, size, colour, t, start): letters tilt after start.
- strike(c, x0, x1, y, t, start), handle(c, name), light(c), camera(c, zoom, dx, dy), width(c, words, font, size).
- makeGlass(w, h, paint, {bevel, thick}): any shape becomes glass. paint(ctx, w, h) draws it in black. Ready shapes: disc, roundBox(radius), letters('AB'). For a dome use bevel = half the width.
- drawGlass(c, glass, x, y, {s, r, a}): centre, scale, turn, opacity. Call light(c) first, glass last.
- makeShards(w, h, paint) and drawShards(c, shards, x, y, seconds): the shatter.
- Sounds: whoosh, thud, glass, shatter, tick, pop.
Make glass once in setup(), never inside a scene.

## When something fails
- "Executable doesn't exist": run npx playwright install chromium. Or set the environment variable CHROME_PATH to a Chrome that is already on the computer.
- FFmpeg not found: run node node_modules/ffmpeg-static/install.js
- Out of memory or very slow: close other programs, set FPS to 30.
- Hourglass, camera or another real 3D object: model it in Blender (free), render it on a transparent background as PNG, and draw it with c.drawImage before the glass. This step is optional and takes longer.

## Do not
Do not copy another creator's script, voice, footage, logo or character. Do not clone a voice without that person's permission. Do not post anything for the person.
