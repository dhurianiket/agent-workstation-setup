# motion-video skill

Makes professional videos with Claude Code from your idea and a reference video you like.
Read Motion-Video-Guide.pdf for setup. In short: put this folder, the guide, your reference video
and your files in one folder, open Claude Code there, and say:

  Read motion-video/SKILL.md and Motion-Video-Guide.pdf in this folder and follow the skill.
  Then ask me what video I want to make.

Needs Python 3, ffmpeg, and `pip install playwright pillow numpy` + `python -m playwright install chromium`
(Claude sets these up for you, after asking).

Fonts in templates/fonts are under the SIL Open Font License (see templates/fonts/LICENSES.md).
