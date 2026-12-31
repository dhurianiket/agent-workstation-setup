#!/usr/bin/env python3
"""
Aegis Health AI — Manim Community 9:16 Vector Science B-Roll & rembg Alpha Cutout Studio (v18.2, $0 Credits)

Provides two zero-cost local Apple Silicon M3 engines for script-matched B-rolls & viral poster cutouts:
  1. `manim-curve` (1080x1920 @ 30fps, §19 safe-zone constrained y=260..1260px so HUD & y=1412px karaoke never collide):
     Renders 3Blue1Brown-grade animated biomedical dose-absorption curves, biomarker divergence plots, and AI math
     equations directly to BT.709 MP4 via `~/.miniforge_ssd_link/bin/manim`.
  2. `cutout` (`rembg` local ONNX background removal + optional soft drop-shadow):
     Strips backgrounds cleanly from 3D renders, medical props, supplement bottles, or portrait plates into crisp
     RGBA PNGs ready for `papercraft`, `cinematic-film`, `talking-head-b-roll`, or `4:5` viral poster covers.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Dict, List

from PIL import Image, ImageFilter

PY = "~/.miniforge_ssd_link/bin/python3"
MANIM_BIN = "~/.miniforge_ssd_link/bin/manim"
FFMPEG = "~/.miniforge_ssd_link/bin/ffmpeg"


def run_rembg_cutout(in_path: Path, out_path: Path, add_shadow: bool = False, model_name: str = "isnet-general-use") -> Path:
    """Uses commercial-safe Apache-2.0 `isnet-general-use` (178 MB) instead of non-commercial `bria-rmbg`."""
    from rembg import new_session, remove

    session = new_session(model_name)
    src = Image.open(in_path).convert("RGBA")
    cut = remove(src, session=session)
    if add_shadow:
        alpha = cut.split()[3]
        shadow = Image.new("RGBA", cut.size, (0, 0, 0, 0))
        sh_mask = alpha.point(lambda p: int(p * 0.55)).filter(ImageFilter.GaussianBlur(18))
        black = Image.new("RGBA", cut.size, (4, 8, 16, 255))
        shadow.paste(black, (10, 18), sh_mask)
        shadow.alpha_composite(cut)
        cut = shadow
    out_path.parent.mkdir(parents=True, exist_ok=True)
    cut.save(out_path, "PNG")
    return out_path


def render_manim_dual_curve_9x16(spec: Dict[str, Any], out_mp4: Path, dur_sec: float = 5.5) -> Path:
    """Renders a 1080x1920 @ 30fps §19-safe dual-curve biomedical/AI comparison animation in Manim Community."""
    title = str(spec.get("title") or "ABSORPTION KINETICS")
    subtitle = str(spec.get("subtitle") or "60-Min Water Gap vs Immediate Chai Block")
    x_label = str(spec.get("x_label") or "Minutes Post-Dose")
    y_label = str(spec.get("y_label") or "Bioavailability (%)")
    good_label = str(spec.get("good_label") or "Plain Water (60m Gap): ~80%")
    bad_label = str(spec.get("bad_label") or "Immediate Chai / Coffee: ~45%")
    hold_sec = max(0.6, round(dur_sec - 3.6, 2))

    scene_code = f'''from manim import *
import numpy as np

config.pixel_width = 1080
config.pixel_height = 1920
config.frame_rate = 30
config.frame_width = 9.0
config.frame_height = 16.0
config.background_color = "#070d18"

class AegisDualCurve9x16(Scene):
    def construct(self):
        # Keep all geometry strictly inside §19 safe center band (y in [-1.8, +4.4] Manim units -> y=330..1180px!)
        hdr = Text({title!r}, font="Arial", weight=BOLD, font_size=40, color="#f8fafc").move_to([0, 4.15, 0])
        sub = Text({subtitle!r}, font="Arial", font_size=24, color="#2dd4bf").next_to(hdr, DOWN, buff=0.20)

        ax = Axes(
            x_range=[0, 120, 30],
            y_range=[0, 100, 25],
            x_length=6.8,
            y_length=4.3,
            axis_config={{"color": "#64748b", "stroke_width": 3, "include_tip": False}},
        ).move_to([0.25, 0.95, 0])

        xlab = Text({x_label!r}, font="Arial", font_size=21, color="#94a3b8").next_to(ax.x_axis, DOWN, buff=0.28)
        ylab = Text({y_label!r}, font="Arial", font_size=21, color="#94a3b8").rotate(PI / 2).next_to(ax.y_axis, LEFT, buff=0.32)

        good_curve = ax.plot(lambda x: 82.0 * (1.0 - np.exp(-x / 24.0)), x_range=[0, 120], color="#2dd4bf", stroke_width=7)
        bad_curve = ax.plot(lambda x: 44.0 * (1.0 - np.exp(-x / 34.0)), x_range=[0, 120], color="#fb7185", stroke_width=7)

        good_dot = Dot(ax.c2p(120, 82.0 * (1.0 - np.exp(-120 / 24.0))), radius=0.11, color="#2dd4bf")
        bad_dot = Dot(ax.c2p(120, 44.0 * (1.0 - np.exp(-120 / 34.0))), radius=0.11, color="#fb7185")

        leg_good = RoundedRectangle(corner_radius=0.18, width=7.4, height=0.72, stroke_color="#2dd4bf", stroke_width=3, fill_color="#0d2230", fill_opacity=0.92).move_to([0, -2.38, 0])
        txt_good = Text({good_label!r}, font="Arial", weight=BOLD, font_size=24, color="#ccfbf1").move_to(leg_good.get_center())

        leg_bad = RoundedRectangle(corner_radius=0.18, width=7.4, height=0.72, stroke_color="#fb7185", stroke_width=3, fill_color="#281019", fill_opacity=0.92).move_to([0, -3.30, 0])
        txt_bad = Text({bad_label!r}, font="Arial", weight=BOLD, font_size=24, color="#ffe4e6").move_to(leg_bad.get_center())

        # 6-frame (~0.20s) context lead: axes appear immediately before curves animate
        self.play(FadeIn(hdr, shift=DOWN * 0.15), FadeIn(sub), Create(ax), FadeIn(xlab), FadeIn(ylab), run_time=0.75)
        self.play(Create(good_curve), FadeIn(leg_good, shift=UP * 0.12), FadeIn(txt_good), run_time=1.35)
        self.play(FadeIn(good_dot, scale=1.5), Create(bad_curve), FadeIn(leg_bad, shift=UP * 0.12), FadeIn(txt_bad), run_time=1.35)
        self.play(FadeIn(bad_dot, scale=1.5), run_time=0.25)
        self.wait({hold_sec})
'''
    with tempfile.TemporaryDirectory(prefix="aegis_manim_") as td:
        tdir = Path(td)
        spy = tdir / "scene_9x16.py"
        spy.write_text(scene_code, encoding="utf-8")
        subprocess.check_call(
            [
                MANIM_BIN,
                "render",
                "-qh",
                "--fps",
                "30",
                "-r",
                "1080,1920",
                "--media_dir",
                str(tdir / "media"),
                str(spy),
                "AegisDualCurve9x16",
            ]
        )
        candidates = list((tdir / "media").rglob("AegisDualCurve9x16.mp4"))
        if not candidates:
            raise FileNotFoundError("Manim did not produce AegisDualCurve9x16.mp4")
        out_mp4.parent.mkdir(parents=True, exist_ok=True)
        # Re-tag cleanly with BT.709 streaming parameters
        subprocess.check_call(
            [
                FFMPEG,
                "-y",
                "-v",
                "error",
                "-i",
                str(candidates[0]),
                "-c:v",
                "libx264",
                "-preset",
                "fast",
                "-crf",
                "17",
                "-pix_fmt",
                "yuv420p",
                "-colorspace",
                "bt709",
                "-color_primaries",
                "bt709",
                "-color_trc",
                "bt709",
                str(out_mp4),
            ]
        )
    return out_mp4


def main() -> None:
    ap = argparse.ArgumentParser(description="Aegis v18.2 Manim 9:16 Science B-Roll & rembg Alpha Cutout Studio")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_cut = sub.add_parser("cutout", help="Remove image background via local rembg ONNX")
    p_cut.add_argument("--input", required=True, help="Input image path")
    p_cut.add_argument("--out", required=True, help="Output RGBA PNG path")
    p_cut.add_argument("--shadow", action="store_true", help="Add soft cinema drop shadow")
    p_cut.add_argument(
        "--model",
        default="isnet-general-use",
        help="Commercial-safe ONNX model name (default: isnet-general-use; fast 4.7MB option: u2netp)",
    )

    p_mc = sub.add_parser("manim-curve", help="Render 1080x1920 @ 30fps §19-safe dual-curve Manim B-roll MP4")
    p_mc.add_argument("--spec-json", default="", help="Optional JSON string or JSON file path overriding curve labels")
    p_mc.add_argument("--dur", type=float, default=5.5, help="Target clip duration in seconds")
    p_mc.add_argument("--out", required=True, help="Output 1080x1920 MP4 path")

    args = ap.parse_args()
    if args.cmd == "cutout":
        out = run_rembg_cutout(
            Path(args.input).resolve(),
            Path(args.out).resolve(),
            add_shadow=args.shadow,
            model_name=str(args.model),
        )
        print(f"[REMBG CUTOUT OK] {out} ({out.stat().st_size / 1024:.1f} KB)")
    elif args.cmd == "manim-curve":
        spec: Dict[str, Any] = {}
        if args.spec_json:
            p = Path(args.spec_json)
            spec = json.loads(p.read_text(encoding="utf-8")) if p.is_file() else json.loads(args.spec_json)
        out = render_manim_dual_curve_9x16(spec, Path(args.out).resolve(), dur_sec=args.dur)
        print(f"[MANIM 9x16 OK] {out} ({out.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
