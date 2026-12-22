#!/usr/bin/env python3
"""
Aegis Health AI — Tier A Lemo-Opuscar + Google Flow Music Broadcast Masterer (v1.0)

Automates end-to-end audio/video mastering for 0-Flow-video-credit Lemo-Opuscar 9:16 Reels:
  1. Loads voice WAVs from `<run_dir>/lemo_film/voices/` (synthesized by `gemini_voice_studio.py` v2.1 using `state/voice_profiles.json` — Aniket's cloned `voice_...` or regional `hi-IN` Male/Female voices in pure Devanagari)
  2. Selects a pillar-matched Google Flow Music (`Lyria 4`) instrumental bed from `assets/music/music_library.json`
  3. Smoothly ducks Flow Music under speech (-15.5 dB under voice, blooming to -7.5 dB in breaths & Outro)
  4. Layers subtle tactile UI foley from `<run_dir>/lemo_film/events.json`
  5. Two-pass masters to -14.0 LUFS (-1.0 dBTP) + TV-range yuv420p (bt709) +faststart -> `final_reel_1080x1920.mp4`
  6. Renders 1080x1920 & 1080x1080 viral covers via `render_composite.py --still-only` and runs Gate 5 QA
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import pathlib
import subprocess
import sys
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import soundfile as sf

SR = 48000
STUDIO_ROOT = pathlib.Path(
    os.environ.get("AEGIS_REELS_STUDIO", os.path.abspath("./aegis-reels-studio"))
)
MUSIC_LIB = STUDIO_ROOT / "assets/music/music_library.json"
RENDER_COMPOSITE = STUDIO_ROOT / "remotion-engine/scripts/render_composite.py"
VERIFY_QA = pathlib.Path("~/.gemini/config/skills/aegis-health-ai-reels-engine/scripts/verify_reel_edit_qa.py")
FFMPEG = "~/.miniforge_ssd_link/bin/ffmpeg"
PY_STUDIO = "~/.miniforge_ssd_link/bin/python3"


def select_music(pillar: str, slug: str) -> Tuple[Optional[pathlib.Path], float, str]:
    if not MUSIC_LIB.is_file():
        return None, 0.0, ""
    lib = json.loads(MUSIC_LIB.read_text(encoding="utf-8"))
    tracks = [t for t in (lib.get("tracks") or []) if os.path.isfile(t.get("file", ""))]
    matches = [t for t in tracks if pillar in (t.get("pillars") or [])] or tracks
    if not matches:
        return None, 0.0, ""
    h = int(hashlib.sha256(slug.encode("utf-8")).hexdigest()[:8], 16)
    tr = matches[h % len(matches)]
    offsets = tr.get("safe_start_offsets_sec") or [14.0]
    return pathlib.Path(tr["file"]), float(offsets[h % len(offsets)]), tr.get("title", tr["id"])


def decode_48k_stereo(path: pathlib.Path, start_s: float = 0.0, dur_s: Optional[float] = None) -> np.ndarray:
    cmd = [FFMPEG, "-y", "-loglevel", "error"]
    if start_s > 0:
        cmd += ["-ss", f"{start_s:.3f}"]
    cmd += ["-i", str(path)]
    if dur_s is not None:
        cmd += ["-t", f"{dur_s:.3f}"]
    cmd += ["-ar", str(SR), "-ac", "2", "-f", "f32le", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).reshape(-1, 2).copy()


def master_lemo_reel(run_dir: pathlib.Path, placements: List[Tuple[str, float]], dur: float) -> pathlib.Path:
    mf_path = run_dir / "reel_manifest.json"
    manifest = json.loads(mf_path.read_text(encoding="utf-8"))
    proj = run_dir / "lemo_film"
    voices_dir = proj / "voices"
    video_in = proj / "out/video.mp4"
    if not video_in.is_file():
        raise FileNotFoundError(f"Missing rendered Lemo-Opuscar video: {video_in}")

    n_samples = int(round(dur * SR))
    voice_bus = np.zeros((n_samples, 2), dtype=np.float32)
    vad = np.zeros(n_samples, dtype=np.float32)
    for cid, t0 in placements:
        wp = voices_dir / f"{cid}.wav"
        if not wp.is_file():
            raise FileNotFoundError(f"Missing voice WAV: {wp}")
        w = decode_48k_stereo(wp)
        rms = float(np.sqrt(np.mean(w ** 2) + 1e-12))
        w = np.clip(w * (10 ** (-15.0 / 20.0) / rms), -0.95, 0.95)
        s0 = int(round(t0 * SR))
        s1 = min(n_samples, s0 + len(w))
        voice_bus[s0:s1] += w[: s1 - s0]
        vad[max(0, s0 - int(0.18 * SR)) : min(n_samples, s1 + int(0.28 * SR))] = 1.0

    win = int(0.28 * SR)
    vad_smooth = np.clip(np.convolve(vad, np.ones(win, dtype=np.float32) / win, mode="same"), 0.0, 1.0)

    music_path, m_start, m_title = select_music(manifest.get("pillar", "ai_concept"), manifest.get("slug", run_dir.name))
    music_bus = np.zeros((n_samples, 2), dtype=np.float32)
    if music_path is not None:
        m = decode_48k_stereo(music_path, start_s=m_start, dur_s=dur + 0.5)[:n_samples]
        if len(m) < n_samples:
            m = np.pad(m, ((0, n_samples - len(m)), (0, 0)))
        m_rms = float(np.sqrt(np.mean(m ** 2) + 1e-12))
        m *= 10 ** (-16.0 / 20.0) / m_rms
        duck = (1.0 - vad_smooth) * (10 ** (-7.5 / 20.0)) + vad_smooth * (10 ** (-15.5 / 20.0))
        fi, fo = int(0.45 * SR), int(2.0 * SR)
        duck[:fi] *= np.linspace(0.0, 1.0, fi, dtype=np.float32)
        duck[-fo:] *= np.linspace(1.0, 0.0, fo, dtype=np.float32)
        music_bus = m * duck[:, None]
        print(f"[FLOW MUSIC] Layered '{m_title}' ({music_path.name}) @ +{m_start:.1f}s (ducked -15.5/-7.5 dB)", flush=True)

    foley_bus = np.zeros((n_samples, 2), dtype=np.float32)
    ev_path = proj / "events.json"
    if ev_path.is_file():
        ev_data = json.loads(ev_path.read_text(encoding="utf-8"))
        rng = np.random.default_rng(42)

        def add_snd(mono: np.ndarray, t_sec: float, gain_db: float, pan: float = 0.0) -> None:
            s0 = int(round(t_sec * SR))
            s1 = min(n_samples, s0 + len(mono))
            if s0 >= n_samples or s1 <= s0:
                return
            g = 10 ** (gain_db / 20.0)
            l = math.cos((pan + 1) * math.pi / 4)
            r = math.sin((pan + 1) * math.pi / 4)
            seg = mono[: s1 - s0] * g
            foley_bus[s0:s1, 0] += seg * l
            foley_bus[s0:s1, 1] += seg * r

        for ev in ev_data.get("ev") or []:
            t_ev, et = float(ev["t"]), ev["type"]
            if et == "notif":
                tt = np.linspace(0, 0.14, int(0.14 * SR), dtype=np.float32)
                add_snd((np.sin(2 * np.pi * 640 * tt) * 0.6 + np.sin(2 * np.pi * 960 * tt) * 0.4) * np.exp(-tt * 28), t_ev, -24.0, float(rng.uniform(-0.3, 0.3)))
            elif et == "click":
                tt = np.linspace(0, 0.045, int(0.045 * SR), dtype=np.float32)
                add_snd(np.sin(2 * np.pi * 1200 * tt) * np.exp(-tt * 95) + np.sin(2 * np.pi * 180 * tt) * np.exp(-tt * 55) * 0.6, t_ev, -16.0)
            elif et == "digit":
                tt = np.linspace(0, 0.06, int(0.06 * SR), dtype=np.float32)
                add_snd(np.sin(2 * np.pi * 1480 * tt) * np.exp(-tt * 65), t_ev, -20.0)
            elif et == "lock":
                tt = np.linspace(0, 0.22, int(0.22 * SR), dtype=np.float32)
                add_snd((np.sin(2 * np.pi * 880 * tt) * 0.55 + np.sin(2 * np.pi * 1320 * tt) * 0.45) * np.exp(-tt * 16), t_ev, -21.0)
            elif et in ("sweep", "whoosh"):
                dw = 0.35 if et == "whoosh" else 0.55
                tt = np.linspace(0, dw, int(dw * SR), dtype=np.float32)
                env = np.maximum(0.0, np.sin(np.pi * tt / dw)) ** 1.6
                noise = np.convolve(rng.standard_normal(len(tt)).astype(np.float32), np.ones(18, dtype=np.float32) / 18, mode="same")
                tone = np.sin(2 * np.pi * (420 + 260 * tt / dw) * tt) * 0.25 if et == "sweep" else 0.0
                add_snd((noise * 0.65 + tone) * env, t_ev, -20.0 if et == "whoosh" else -21.0)
            elif et == "tick":
                tt = np.linspace(0, 0.03, int(0.03 * SR), dtype=np.float32)
                add_snd(np.sin(2 * np.pi * 1900 * tt) * np.exp(-tt * 120), t_ev, -23.0)

    mix = np.nan_to_num(voice_bus + music_bus + foley_bus, nan=0.0, posinf=0.0, neginf=0.0)
    peak = float(np.max(np.abs(mix)))
    if peak > 0.94:
        mix *= 0.94 / peak
    mix_wav = proj / "out/mix_48k.wav"
    sf.write(str(mix_wav), mix, SR, subtype="PCM_24")

    p1 = subprocess.run(
        [FFMPEG, "-hide_banner", "-i", str(mix_wav), "-af", "loudnorm=I=-14:TP=-1.0:LRA=7:print_format=json", "-f", "null", "-"],
        capture_output=True, text=True, check=True,
    )
    ln = json.loads(p1.stderr[p1.stderr.rfind("{") : p1.stderr.rfind("}") + 1])
    af2 = (
        f"loudnorm=I=-14:TP=-1.0:LRA=7:linear=true"
        f":measured_I={ln['input_i']}:measured_TP={ln['input_tp']}"
        f":measured_LRA={ln['input_lra']}:measured_thresh={ln['input_thresh']}"
        f":offset={ln['target_offset']}"
    )
    final_mp4 = run_dir / "final_reel_1080x1920.mp4"
    subprocess.run(
        [
            FFMPEG, "-y", "-hide_banner", "-loglevel", "warning",
            "-i", str(video_in), "-i", str(mix_wav),
            "-map", "0:v:0", "-map", "1:a:0",
            "-vf", "scale=in_range=full:out_range=tv,format=yuv420p",
            "-c:v", "libx264", "-preset", "medium", "-crf", "17",
            "-pix_fmt", "yuv420p", "-color_range", "tv",
            "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
            "-r", "30", "-af", af2,
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
            "-movflags", "+faststart", "-shortest",
            str(final_mp4),
        ],
        check=True,
    )
    # Animated Thumbnail Rule (v4.3): NEVER put Aniket/Dr. Meera faces on pure-animated Reel covers!
    # Prefer bespoke Nano Banana 3 animated hero art (`lemo_film/assets/hero_cover_clean.jpg` or
    # `nb3_assets/*cover*.jpg/png`), or fall back to extracting a clean 3D hero frame from the Reel.
    hero_candidates = [
        run_dir / "lemo_film/assets/hero_cover_clean.jpg",
        run_dir / "lemo_film/assets/hero_cover.png",
        *sorted((run_dir / "nb3_assets").glob("*cover*.jpg")),
        *sorted((run_dir / "nb3_assets").glob("*cover*.png")),
    ]
    hero_bg = next((p for p in hero_candidates if p.exists()), None)
    if hero_bg is not None or not (run_dir / "plates/duo_split_studio.jpg").exists():
        from PIL import Image, ImageDraw, ImageFilter, ImageFont
        if hero_bg is None:
            hero_bg = run_dir / "lemo_film/out/hero_frame_fallback.jpg"
            subprocess.run(
                [FFMPEG, "-y", "-ss", str(min(11.5, max(1.0, dur * 0.25))), "-i", str(final_mp4),
                 "-frames:v", "1", "-q:v", "2", str(hero_bg)],
                check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
        th = manifest.get("thumbnail") or {}
        badge = str(th.get("eyebrow") or manifest.get("category_badge") or "AI MADE EASY")
        line1 = str(th.get("headlineTop") or manifest.get("title", "AI EXPLAINED")[:18]).upper()
        line2 = str(th.get("headlineAccent") or "IN 45 SECONDS!").upper()
        sub = str(th.get("subBadge") or manifest.get("topic_term") or "Aegis Health AI")

        def _font(sz: int):
            for fp in ("/System/Library/Fonts/Supplemental/Arial Bold.ttf", "/System/Library/Fonts/HelveticaNeue.ttc", "/System/Library/Fonts/Helvetica.ttc"):
                if pathlib.Path(fp).exists():
                    try:
                        return ImageFont.truetype(fp, sz)
                    except Exception:
                        pass
            return ImageFont.load_default()

        im = Image.open(hero_bg).convert("RGBA").resize((1080, 1920), Image.LANCZOS)
        W_c, H_c = im.size
        scrim = Image.new("RGBA", (W_c, H_c), (0, 0, 0, 0))
        sd = ImageDraw.Draw(scrim)
        for y in range(0, 320):
            sd.line([(0, y), (W_c, y)], fill=(6, 11, 22, int(175 * (1 - y / 320.0) ** 1.4)))
        for y in range(1180, H_c):
            u = (y - 1180) / float(H_c - 1180)
            sd.line([(0, y), (W_c, y)], fill=(6, 11, 22, int(238 * (u ** 1.25))))
        im = Image.alpha_composite(im, scrim)
        d = ImageDraw.Draw(im)
        acc = (34, 211, 238)
        d.rounded_rectangle([24, 24, W_c - 24, H_c - 24], radius=34, outline=acc + (70,), width=2)
        f_pill = _font(24)
        d.rounded_rectangle([58, 76, 370, 134], radius=29, fill=(9, 17, 32, 215), outline=acc + (125,), width=2)
        d.ellipse([82, 95, 102, 115], fill=acc + (255,))
        d.text((118, 91), "AEGIS HEALTH AI", fill=(248, 250, 252, 255), font=f_pill)
        bw = int(d.textlength(badge, font=f_pill)) + 64
        d.rounded_rectangle([W_c - 58 - bw, 76, W_c - 58, 134], radius=29, fill=(10, 42, 54, 220), outline=acc + (210,), width=2)
        d.text((W_c - 58 - bw + 32, 91), badge, fill=acc + (255,), font=f_pill)
        f1, f2, fsub, furl = _font(86), _font(94), _font(28), _font(26)
        w1, w2 = d.textlength(line1, font=f1), d.textlength(line2, font=f2)
        glow = Image.new("RGBA", (W_c, H_c), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow)
        gd.text(((W_c - w1) / 2, 1295), line1, fill=(0, 0, 0, 220), font=f1)
        gd.text(((W_c - w2) / 2, 1396), line2, fill=acc + (180,), font=f2)
        im = Image.alpha_composite(im, glow.filter(ImageFilter.GaussianBlur(14)))
        d = ImageDraw.Draw(im)
        d.text(((W_c - w1) / 2, 1295), line1, fill=(255, 255, 255, 255), font=f1)
        d.text(((W_c - w2) / 2, 1396), line2, fill=acc + (255,), font=f2)
        sub_txt = f"•  {sub}"
        sw = int(d.textlength(sub_txt, font=fsub)) + 72
        sx = (W_c - sw) // 2
        d.rounded_rectangle([sx, 1528, sx + sw, 1592], radius=32, fill=(9, 17, 32, 228), outline=acc + (185,), width=2)
        d.text((sx + 36, 1545), sub_txt, fill=(241, 245, 249, 255), font=fsub)
        uw = d.textlength("aegishealthai.co.in", font=furl)
        d.text(((W_c - uw) / 2, 1786), "aegishealthai.co.in", fill=(203, 213, 225, 230), font=furl)
        rgb = im.convert("RGB")
        rgb.save(run_dir / "cover_thumbnail_1080x1920.jpg", quality=94)
        rgb.crop((0, 560, 1080, 1640)).save(run_dir / "cover_grid_1080x1080.jpg", quality=94)
    else:
        subprocess.run([PY_STUDIO, str(RENDER_COMPOSITE), "--manifest", str(mf_path), "--still-only"], check=True)
    subprocess.run([PY_STUDIO, str(VERIFY_QA), "--run-dir", str(run_dir)], check=True)
    return final_mp4


def main() -> int:
    ap = argparse.ArgumentParser(description="Tier A Lemo-Opuscar + Google Flow Music Masterer")
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--dur", type=float, default=39.5)
    ap.add_argument("--placements", default="act01:0.25,act02:7.10,act03:19.00,act04:28.00")
    args = ap.parse_args()
    pairs = [(p.split(":")[0], float(p.split(":")[1])) for p in args.placements.split(",") if ":" in p]
    out = master_lemo_reel(pathlib.Path(args.run_dir), pairs, args.dur)
    print(f"[TIER A MASTER OK] {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
