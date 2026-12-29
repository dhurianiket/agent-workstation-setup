# Quality checklist (go through it before every delivery)

## Text
- [ ] `render.py --check` prints TEXT CHECK OK.
- [ ] Every on-screen word matches the script; names, numbers and prices checked against their source.
- [ ] No text appears before its word is spoken; every line stays at least 1.2 s (about 0.3 s per word).
- [ ] No line touches the frame edge or the platform's button area.
- [ ] No letters missing (boxes) in any language; no line wraps into a lonely last word.

## Motion
- [ ] Every entrance has an easing from the cheat sheet (no linear entrances, no ease-out exits).
- [ ] Every shot has some camera movement; nothing freezes for more than about 1 s except on purpose.
- [ ] Transitions continue their motion across the cut; one transition family per video.
- [ ] No element jumps (a frame where it is suddenly in another place or size): scrub stills on both sides of every cut.
- [ ] Motion blur only on fast moves; nothing stays blurry after it has stopped.
- [ ] Where the reference was rebuilt: `compare.py` within 80 ms on cuts and motion marks, and the side-by-side sheet looks right.

## Visuals
- [ ] Backgrounds are designed (texture, gradient, light), not flat empty colour, unless the style calls for it.
- [ ] Images are sharp at their displayed size (no upscaled thumbnails); screenshots cropped to what matters.
- [ ] Logos and screenshots are real and current, from the official source.
- [ ] Colour is consistent across clips; no stray borders or black bars from clips of another shape.

## Sound
- [ ] Voice clear and on top; music at least 12–15 dB under the voice.
- [ ] Sound effects only on real moments (a slam, a transition, a reveal), landing on the first frame of the move.
- [ ] Sync checked by eye and ear at the start, middle and end.

## Rights
- [ ] Footage, music, fonts and logos are the user's own, free to use, or licensed; anything else is pointed out to the user.
- [ ] Clips from other creators are short, credited and only where the user decided to use them.

## Delivery
- [ ] Final MP4 is H.264, yuv420p, the right size and fps, with audio.
- [ ] A cover image.
- [ ] A short note: what was made, what was assumed, what differs from the reference.
