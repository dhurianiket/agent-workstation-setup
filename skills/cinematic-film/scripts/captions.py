"""Burned-in caption styles, chunked from the voiceover timing. Used by render.py (--captions) and burn_captions.py.

Captions are drawn in screen space on their own layer after the film finish, so they stay crisp.
Supports both 16:9 landscape documentaries and 9:16 vertical Reels / Shorts (1080x1920):
  - In 9:16 portrait mode (height > width), captions automatically anchor at Aegis §19 chest-level
    y = 73.5% (1411px at 1080x1920) and center at x = 47% (max width 78%), clearing both the bottom 18%
    Instagram/YouTube caption overlay (y >= 1574px) and the right-hand 88-100% engagement icon rail.
  - Supports exact word-level timestamps when seg["words"] is present, or Unicode-aware (Latin + Devanagari)
    character-share timing.

Styles:
  aegis_karaoke  rounded obsidian-glass pill w/ #2dd4bf teal (Aniket) / #fbbf24 amber (Meera) active word pill (>=18:1 WCAG)
  highlighter    condensed caps on a dark band, the current word swiped in yellow (grunge newsprint)
  clean          sentence case with a soft shadow over a gradient (classic documentary subtitle)
  paper          typewriter text typing onto a torn paper strip
  redbar         white condensed caps on a red bar (matches name labels)
"""
from __future__ import annotations

import re
from typing import Any

import numpy as np
import skia

from engine import HILITE, Res, draw_text, ease_out_cubic, paint, ramp, text_width

MAX_WORDS_LANDSCAPE = {"highlighter": 6, "clean": 9, "paper": 8, "redbar": 5, "aegis_karaoke": 5}
MAX_WORDS_PORTRAIT = {"highlighter": 4, "clean": 6, "paper": 5, "redbar": 4, "aegis_karaoke": 4}

AEGIS_TEAL = (45, 212, 191)
AEGIS_AMBER = (251, 191, 36)


def words_with_times(seg: dict[str, Any]) -> list[tuple[str, float]]:
    """[(word as displayed, start time)] for one line: exact word timestamps if present, else Unicode letter share."""
    explicit_words = seg.get("words")
    disp = seg["caption"].replace('"', "").split()
    if isinstance(explicit_words, list) and len(explicit_words) == len(disp) and explicit_words:
        out_exact: list[tuple[str, float]] = []
        for w_disp, w_obj in zip(disp, explicit_words):
            t_start = float(w_obj.get("start", w_obj.get("start_sec", seg["start"])))
            out_exact.append((w_disp, t_start))
        return out_exact

    lens: list[int] = []
    for w in disp:
        letters = len(re.sub(r"[\W_0-9]", "", w, flags=re.UNICODE))
        if re.search(r"\d", w):  # 1929 is long when spoken ("nineteen twenty-nine")
            letters = max(letters, 6 * len(re.sub(r"[^0-9]", "", w)) // 2 + 4)
        lens.append(max(1, letters))
    s = max(1, sum(lens))
    acc = 0
    out: list[tuple[str, float]] = []
    dur = float(seg["end"]) - float(seg["start"])
    for w, l in zip(disp, lens):
        out.append((w, float(seg["start"]) + dur * acc / s))
        acc += l
    return out


def chunks_for(timing: dict[str, Any], style: str, is_portrait: bool = False) -> list[dict[str, Any]]:
    """[{'words': [(w, t)], 't0', 't1', 'speaker'}], breaking at punctuation where possible."""
    table = MAX_WORDS_PORTRAIT if is_portrait else MAX_WORDS_LANDSCAPE
    mx = table.get(style, 5 if not is_portrait else 4)
    out: list[dict[str, Any]] = []
    for seg in timing["segments"]:
        ws = words_with_times(seg)
        if not ws:
            continue
        speaker = str(seg.get("speaker", "aniket")).strip().lower()
        cur: list[tuple[str, float]] = []
        line: list[dict[str, Any]] = []
        for i, (w, t) in enumerate(ws):
            cur.append((w, t))
            if len(cur) >= mx or (w[-1] in ".,?!;:" and len(cur) >= max(2, mx // 2)) or i == len(ws) - 1:
                line.append({"words": cur, "t0": cur[0][1], "speaker": speaker})
                cur = []
        for a, b in zip(line, line[1:]):
            a["t1"] = b["t0"]
        line[-1]["t1"] = float(seg["end"]) + 0.25
        out += line
    return out


class Captions:
    def __init__(self, style: str, width: int, height: int, timing: dict[str, Any], fonts_dir: str | None = None):
        self.style, self.W, self.H = style, width, height
        self.is_portrait = height > width
        self.k = (width / 1080.0) * 0.90 if self.is_portrait else width / 1920.0
        self.cx = width * 0.47 if self.is_portrait else width * 0.50
        self.max_w = width * 0.78 if self.is_portrait else width * 0.86
        self.y_base = height * 0.735 if self.is_portrait else height * 0.897
        res_scale = (width / 1080.0) * 0.50 if self.is_portrait else width / 3840.0
        self.res = Res(res_scale, None, fonts_dir)
        self.chunks = chunks_for(timing, style, is_portrait=self.is_portrait)
        self.surface = skia.Surface.MakeRaster(
            skia.ImageInfo.Make(width, height, skia.ColorType.kRGBA_8888_ColorType, skia.AlphaType.kPremul_AlphaType)
        )

    def active(self, t: float) -> dict[str, Any] | None:
        for c in self.chunks:
            if c["t0"] - 0.05 <= t < c["t1"]:
                return c
        return None

    def y_slice_start(self) -> int:
        """Top row of the screen band where captions can appear (for fast slice alpha compositing)."""
        return int(self.H * 0.60) if self.is_portrait else int(self.H * 0.72)

    def layer(self, t: float) -> np.ndarray | None:
        """Premultiplied RGBA caption layer for time t, or None."""
        c = self.active(t)
        if c is None:
            return None
        with self.surface as cv:
            cv.clear(skia.Color(0, 0, 0, 0))
            getattr(self, "_" + self.style)(cv, c, t)
        return self.surface.makeImageSnapshot().toarray(colorType=skia.ColorType.kRGBA_8888_ColorType)

    def composite_into(self, frame_rgb: np.ndarray, t: float) -> np.ndarray:
        """Composites active caption layer in-place onto an HxWx3 uint8 RGB frame (single-pass render)."""
        layer = self.layer(t)
        if layer is None:
            return frame_rgb
        y0 = self.y_slice_start()
        out = frame_rgb.copy()
        a = layer[y0:, :, 3:4].astype(np.float32) * (1.0 / 255.0)
        # layer RGB is premultiplied by Skia (kPremul_AlphaType)
        out[y0:] = np.clip(out[y0:].astype(np.float32) * (1.0 - a) + layer[y0:, :, :3], 0, 255).astype(np.uint8)
        return out

    def _text(self, c: dict[str, Any], upper: bool = False) -> str:
        txt = " ".join(w for w, _ in c["words"])
        return txt.upper() if upper else txt

    def _fit_words(
        self,
        words: list[str],
        base_size: float,
        font: str,
        track: float,
        gap_ratio: float,
        pad_px: float,
    ) -> tuple[float, list[float], float, float]:
        size = base_size
        gap = size * gap_ratio
        widths = [text_width(self.res, w, size, font, track) for w in words]
        total = sum(widths) + gap * max(0, len(words) - 1)
        if total + 2 * pad_px > self.max_w and total > 0:
            ratio = max(0.58, (self.max_w - 2 * pad_px) / total)
            size *= ratio
            gap = size * gap_ratio
            widths = [text_width(self.res, w, size, font, track) for w in words]
            total = sum(widths) + gap * max(0, len(words) - 1)
        return size, widths, gap, total

    def _aegis_karaoke(self, cv: skia.Canvas, c: dict[str, Any], t: float) -> None:
        k = self.k
        f = "label"
        words = [w for w, _ in c["words"]]
        pad = 28 * k
        size, widths, gap, total = self._fit_words(words, 52 * k, f, 0.01, 0.28, pad)
        y = self.y_base
        x = self.cx - total / 2
        a = ramp(t, c["t0"] - 0.05, 0.10) * (1.0 - 0.35 * ramp(t, c["t1"] - 0.08, 0.08))
        cur = max(i for i, (_, wt) in enumerate(c["words"]) if wt <= t + 0.02) if t >= c["words"][0][1] else 0
        accent = AEGIS_AMBER if "meera" in str(c.get("speaker", "")).lower() else AEGIS_TEAL

        box_h = size * 1.48
        box_y = y - size * 0.98
        pill = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x - pad, box_y, total + 2 * pad, box_h), 18 * k, 18 * k)
        cv.save()
        cv.translate(0, 6 * k)
        cv.drawRRect(pill, paint((0, 0, 0), 0.50 * a, blur=14 * k))
        cv.restore()
        cv.drawRRect(pill, paint((6, 10, 18), 0.92 * a))
        cv.drawRRect(pill, paint((255, 255, 255), 0.16 * a, stroke=max(1.2, 1.5 * k)))

        for i, (w, wd) in enumerate(zip(words, widths)):
            if i == cur:
                u = ease_out_cubic(ramp(t, c["words"][i][1], 0.09))
                wp_pad_x = 11 * k
                full_w = wd + 2 * wp_pad_x
                anim_w = full_w * (0.86 + 0.14 * u)
                wp_rect = skia.Rect.MakeXYWH(x - wp_pad_x + (full_w - anim_w) * 0.5, y - size * 0.84, anim_w, size * 1.12)
                wp_rr = skia.RRect.MakeRectXY(wp_rect, 10 * k, 10 * k)
                cv.drawRRect(wp_rr, paint(accent, 0.98 * a))
                draw_text(cv, self.res, w, x, y, size, f, (6, 14, 20), a, 0.01)
            else:
                draw_text(cv, self.res, w, x, y, size, f, (248, 250, 252), 0.97 * a, 0.01)
            x += wd + gap

    def _highlighter(self, cv: skia.Canvas, c: dict[str, Any], t: float) -> None:
        k = self.k
        f = "cond"
        words = [w.upper() for w, _ in c["words"]]
        pad = 26 * k
        size, widths, gap, total = self._fit_words(words, 66 * k, f, 0.03, 0.28, pad)
        y = self.y_base
        x = self.cx - total / 2
        a = ramp(t, c["t0"] - 0.05, 0.12)
        cur = max(i for i, (_, wt) in enumerate(c["words"]) if wt <= t + 0.02) if t >= c["words"][0][1] else 0
        cv.drawRoundRect(
            skia.Rect.MakeXYWH(x - pad, y - size * 0.95, total + 2 * pad, size * 1.25),
            8 * k,
            8 * k,
            paint((10, 9, 8), (0.84 if self.is_portrait else 0.68) * a),
        )
        for i, (w, wd) in enumerate(zip(words, widths)):
            if i == cur:
                u = ease_out_cubic(ramp(t, c["words"][i][1], 0.12))
                box = skia.Rect.MakeXYWH(x - 10 * k, y - size * 0.78, (wd + 20 * k) * u, size * 0.92)
                draw_text(cv, self.res, w, x, y, size, f, (250, 247, 240), a, 0.03)
                cv.drawRect(box, paint(HILITE, 0.95 * a))
                cv.save()
                cv.clipRect(box)
                draw_text(cv, self.res, w, x, y, size, f, (18, 16, 14), a, 0.03)
                cv.restore()
            else:
                cv.save()
                cv.translate(3 * k, 4 * k)
                draw_text(cv, self.res, w, x, y, size, f, (0, 0, 0), 0.6 * a, 0.03)
                cv.restore()
                draw_text(cv, self.res, w, x, y, size, f, (250, 247, 240), a, 0.03)
            x += wd + gap

    def _clean(self, cv: skia.Canvas, c: dict[str, Any], t: float) -> None:
        k = self.k
        size = 50 * k if self.is_portrait else 52 * k
        f = "labelm"
        txt = self._text(c)
        a = ramp(t, c["t0"] - 0.05, 0.15) * (1 - ramp(t, c["t1"] - 0.12, 0.12))
        if not self.is_portrait:
            g = skia.GradientShader.MakeLinear(
                [skia.Point(0, self.H * 0.68), skia.Point(0, self.H)],
                [skia.Color(0, 0, 0, 0), skia.Color(0, 0, 0, int(190 * a))],
            )
            gp = skia.Paint()
            gp.setShader(g)
            cv.drawRect(skia.Rect.MakeXYWH(0, self.H * 0.68, self.W, self.H * 0.32), gp)
        lines = [txt]
        wrap_limit = self.max_w * 0.92 if self.is_portrait else self.W * 0.70
        if text_width(self.res, txt, size, f) > wrap_limit:
            ws = txt.split()
            half = len(ws) // 2 + (len(ws) % 2)
            lines = [" ".join(ws[:half]), " ".join(ws[half:])]
        base_y = self.y_base if self.is_portrait else self.H * 0.885
        y0 = base_y - (len(lines) - 1) * size * 1.25
        if self.is_portrait:
            max_lw = max(text_width(self.res, ln, size, f) for ln in lines)
            pad = 24 * k
            cv.drawRoundRect(
                skia.Rect.MakeXYWH(self.cx - max_lw / 2 - pad, y0 - size * 0.95, max_lw + 2 * pad, len(lines) * size * 1.28 + size * 0.18),
                14 * k,
                14 * k,
                paint((8, 10, 14), 0.84 * a),
            )
        for i, ln in enumerate(lines):
            y = y0 + i * size * 1.25
            cv.save()
            cv.translate(0, 3 * k)
            tw = text_width(self.res, ln, size, f)
            cv.drawString(ln, self.cx - tw / 2, y, self.res.font(f, size), paint((0, 0, 0), 0.85 * a, blur=6 * k))
            cv.restore()
            draw_text(cv, self.res, ln, self.cx, y, size, f, (252, 250, 245), a, 0.0, "center")

    def _paper(self, cv: skia.Canvas, c: dict[str, Any], t: float) -> None:
        k = self.k
        size = 42 * k
        f = "mono"
        txt = self._text(c)
        tw = text_width(self.res, txt, size, f, 0.02)
        if tw + 64 * k > self.max_w and tw > 0:
            size *= max(0.60, (self.max_w - 64 * k) / tw)
            tw = text_width(self.res, txt, size, f, 0.02)
        a = ramp(t, c["t0"] - 0.05, 0.12)
        W, H = tw + 64 * k, size * 1.75
        py = self.y_base - size * 0.25 if self.is_portrait else self.H * 0.865
        cv.save()
        cv.translate(self.cx, py)
        cv.rotate(-0.8)
        rng = np.random.default_rng(int(c["t0"] * 10))
        p = skia.Path()
        n = 28
        p.moveTo(-W / 2, -H / 2)
        for i in range(1, n + 1):
            p.lineTo(-W / 2 + W * i / n, -H / 2 + rng.uniform(-3, 3) * k)
        for i in range(n + 1):
            p.lineTo(W / 2 - W * i / n, H / 2 + rng.uniform(-3, 3) * k)
        p.close()
        cv.save()
        cv.translate(6 * k, 8 * k)
        cv.drawPath(p, paint((0, 0, 0), 0.5 * a, blur=8 * k))
        cv.restore()
        cv.drawPath(p, paint((240, 236, 226), 0.97 * a))
        n_chars = len(txt) * ramp(t, c["t0"], 0.035 * len(txt) + 0.05)
        draw_text(cv, self.res, txt, -tw / 2, size * 0.32, size, f, (24, 22, 20), a, 0.02, reveal=n_chars + 0.999)
        cv.restore()

    def _redbar(self, cv: skia.Canvas, c: dict[str, Any], t: float) -> None:
        k = self.k
        size = 60 * k
        f = "cond"
        txt = self._text(c, upper=True)
        tw = text_width(self.res, txt, size, f, 0.04)
        if tw + 50 * k > self.max_w and tw > 0:
            size *= max(0.60, (self.max_w - 50 * k) / tw)
            tw = text_width(self.res, txt, size, f, 0.04)
        u = ease_out_cubic(ramp(t, c["t0"] - 0.05, 0.22))
        a = ramp(t, c["t0"] - 0.05, 0.08)
        W, H = tw + 50 * k, size * 1.22
        ry = self.y_base if self.is_portrait else self.H * 0.865
        x0, y0 = self.cx - W / 2, ry - H * 0.72
        cv.drawRect(skia.Rect.MakeXYWH(x0 + 6 * k, y0 + 8 * k, W * u, H), paint((0, 0, 0), 0.45 * a, blur=8 * k))
        cv.drawRect(skia.Rect.MakeXYWH(x0, y0, W * u, H), paint((176, 24, 20), 0.97 * a))
        cv.save()
        cv.clipRect(skia.Rect.MakeXYWH(x0, y0, W * u, H))
        draw_text(cv, self.res, txt, self.cx, y0 + H * 0.8, size, f, (252, 249, 242), a, 0.04, "center")
        cv.restore()
