# Video types: structure and pace

Pick the closest type, then let the reference (if any) override the numbers.

## Motion graphics reel (kinetic type, 20–60 s)
- Structure: hook line (0–2 s) -> promise -> 3–7 points -> payoff -> call to action.
- Text carries the video. One phrase per screen, words timed to the voice.
- Shots 0.5–2 s in the hook, 2–4.5 s for points. A transition between every point (push-in, whip or card zoom), the same family throughout.
- Background: designed, never flat (gradient, grain, paper, soft shapes) with slow drift.

## Explainer (30 s – 3 min)
- Structure: question -> why it matters -> how it works in 3–5 steps -> example -> recap.
- Show, then label: the diagram or screenshot first, the words second.
- Build diagrams piece by piece in the order the voice names them; highlight the part being talked about and dim the rest (opacity .35).
- Screenshots: real ones from the official source, cropped to the part that matters, with a zoom-in on the detail and a highlight box that draws in.
- Numbered steps with a persistent progress marker (1/4, 2/4…).

## Storytelling (40 s – 3 min)
- Structure: a person and a want -> the obstacle -> the turn -> the result -> the lesson in one line that echoes the opening.
- Slower: shots 3–6 s, read-along text, camera breathing. Music and silence matter more than effects.
- Use cuts on emotion, not on a timer. Hold the key line longer than feels comfortable (1.5–2 s after the last word).

## Travel / vlog edit (15–60 s)
- Structure: arrival hook (best shot first) -> journey in beats -> best moment -> end card with the place name.
- Cut on the music beat (find beats with `read_video.py probe` on the song: peaks in the motion map do not help here, so mark the beats by ear or with an onset tool). Speed ramps into transitions: 1x -> 3x over 0.2 s -> cut.
- Text: location labels (bar wipe + text), dates, small facts. Colour-grade all clips to one look.

## Product / promo (15–45 s)
- Structure: the problem in one shot -> the product as the answer -> 3 features, each with a close-up and a one-line label -> price or offer -> call to action.
- Close-ups and UI zooms; every feature gets the same reveal so the viewer learns the pattern.

## Quote / typography video (10–30 s)
- One sentence, read-along words, one highlight bar on the key phrase, one accent word in a script font, a camera breath before the last line. See the recipes.

## Talking-head with captions
- Captions 2–4 words at a time, centre-lower third, above the platform's buttons; the spoken word in an accent colour; punch-in (scale 1 -> 1.12, a hard cut) on emphasis; B-roll and screenshots cover jump cuts.

## Social formats
- 9:16 1080x1920 (Reels, Shorts, TikTok): keep text inside x 60–1020, y 180–1600. The bottom 320 px and the right 140 px hold the platform's buttons.
- 1:1 1080x1080 and 16:9 1920x1080: safe margin 5% on every side.
- The first 1.5 s decide whether people stay: motion from frame 1, the hook as text on screen.
