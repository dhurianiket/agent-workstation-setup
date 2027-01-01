#!/usr/bin/env python3
"""
Aegis Studio v19.0 Forensic Video/Audio, Visual-Body Static-Slide Detector,
motionmaxxing look.py Bridge & Blind-Critic Packet Generator.

Eliminates:
  1. Video/Audio stream drift (> 0.15s)
  2. Static freezes & stuck ACT02/editorial frames (ffmpeg freezedetect)
  3. PIL PowerPoint slide decks masked by moving bottom karaoke captions:
     crops strictly to the visual body (y=220..1260px, excluding top HUD & bottom captions)
     at 16 sample timestamps and flags STATIC_SLIDE_DECK_DETECTED if >= 4 consecutive pairs
     have mean L1 visual-body delta < 2.0!
  4. Optional motionmaxxing/scripts/look.py G0/G2/G3 motion-band & end-hold verification.
  5. Exports clean stream-only watch_proxy_clean.mp4 + 12-frame contact sheet for the
     Blind Independent Critic Gauntlet subagent.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
from PIL import Image

FFMPEG = "~/.miniforge_ssd_link/bin/ffmpeg"
FFPROBE = "~/.miniforge_ssd_link/bin/ffprobe"
PY = "~/.miniforge_ssd_link/bin/python3"
LOOK_PY = Path("~/.agent-workstation/repo/tools/motionmaxxing/scripts/look.py")


def measure_visual_body_motion(mp4_path: Path, dur: float, samples: int = 16) -> Dict[str, Any]:
    """
    Sample `samples` frames across [1.0s, dur-3.0s], crop strictly to visual body
    (y=220..1260 of 1080x1920 -> ignores top HUD & bottom karaoke captions!),
    and compute consecutive L1 pixel deltas to catch static PIL slide decks!
    """
    if dur < 6.0:
        return {"samples": 0, "static_pairs": 0, "median_body_delta": 0.0, "static_slide_deck": False}

    t_start = 1.0
    t_end = max(t_start + 1.0, dur - 3.0)
    fps = samples / max(1.0, t_end - t_start)

    with tempfile.TemporaryDirectory(prefix="aegis_body_") as td:
        subprocess.run(
            [
                FFMPEG, "-y", "-v", "error",
                "-ss", f"{t_start:.2f}", "-t", f"{(t_end - t_start):.2f}",
                "-i", str(mp4_path),
                "-map", "0:v:0",
                "-vf", f"fps={fps:.5f},crop=1080:1040:0:220,scale=180:173",
                f"{td}/f_%03d.png",
            ],
            check=False,
        )
        imgs = sorted(Path(td).glob("f_*.png"))
        if len(imgs) < 3:
            return {"samples": len(imgs), "static_pairs": 0, "median_body_delta": 0.0, "static_slide_deck": False}
        arrs = [np.asarray(Image.open(p).convert("RGB"), dtype=np.float32) for p in imgs]
        deltas = [float(np.mean(np.abs(arrs[i + 1] - arrs[i]))) for i in range(len(arrs) - 1)]
        static_pairs = sum(1 for d in deltas if d < 2.0)
        med = float(np.median(deltas)) if deltas else 0.0
        return {
            "samples": len(imgs),
            "static_pairs": static_pairs,
            "pair_count": len(deltas),
            "median_body_delta": round(med, 2),
            "static_slide_deck": static_pairs >= 4 or med < 2.2,
        }


def run_motionmaxxing_look(mp4_path: Path, out_dir: Path) -> Dict[str, Any]:
    """Run motionmaxxing/scripts/look.py for objective G0/G2/G3 motion-band & end-hold gates."""
    if not LOOK_PY.is_file():
        return {"available": False}
    out_dir.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(
        [PY, str(LOOK_PY), str(mp4_path), "--out", str(out_dir), "--expect-audio"],
        capture_output=True, text=True, check=False, timeout=180,
    )
    gates_p = out_dir / "gates.json"
    gates = json.loads(gates_p.read_text(encoding="utf-8")) if gates_p.is_file() else {}
    return {
        "available": True,
        "exit_code": proc.returncode,
        "gates": gates,
        "sheet_jpg": str(out_dir / "sheet.jpg") if (out_dir / "sheet.jpg").is_file() else None,
        "summary_tail": "\n".join((proc.stdout or "").splitlines()[-12:]),
    }


def audit_mp4(mp4_path: Path, freeze_min_sec: float = 0.5, run_look_dir: Optional[Path] = None) -> Dict[str, Any]:
    """Run ffprobe stream drift + ffmpeg freezedetect + visual-body motion check + ebur128 loudness."""
    pr = json.loads(
        subprocess.check_output(
            [FFPROBE, "-v", "error", "-show_streams", "-show_format", "-of", "json", str(mp4_path)],
            text=True,
        )
    )
    streams = pr.get("streams") or []
    v_stream = next(
        (s for s in streams if s.get("codec_type") == "video" and not (s.get("disposition") or {}).get("attached_pic")),
        None,
    )
    a_stream = next((s for s in streams if s.get("codec_type") == "audio"), None)
    v_dur = float(v_stream.get("duration") or 0.0) if v_stream else 0.0
    a_dur = float(a_stream.get("duration") or 0.0) if a_stream else 0.0
    drift = round(abs(v_dur - a_dur), 4)

    inspect_dur = max(5.0, v_dur - 5.0) if v_dur > 10.0 else v_dur
    fz = subprocess.run(
        [
            FFMPEG, "-hide_banner", "-nostats",
            "-t", f"{inspect_dur:.2f}",
            "-i", str(mp4_path),
            "-map", "0:v:0",
            "-vf", f"freezedetect=n=0.004:d={freeze_min_sec:.2f}",
            "-an", "-f", "null", "-",
        ],
        capture_output=True, text=True, check=False,
    )
    freezes: List[float] = [float(m.group(1)) for m in re.finditer(r"freeze_duration:\s*([\d.]+)", fz.stderr)]
    total_freeze = round(sum(freezes), 3)
    max_freeze = round(max(freezes), 3) if freezes else 0.0

    lufs_proc = subprocess.run(
        [FFMPEG, "-hide_banner", "-nostats", "-i", str(mp4_path), "-af", "ebur128=framelog=quiet", "-f", "null", "-"],
        capture_output=True, text=True, check=False,
    )
    m_i = re.findall(r"\bI:\s*(-?\d+(?:\.\d+)?)\s*LUFS", lufs_proc.stderr)
    lufs = float(m_i[-1]) if m_i else None

    body_motion = measure_visual_body_motion(mp4_path, v_dur)
    look_res = run_motionmaxxing_look(mp4_path, run_look_dir) if run_look_dir else None

    flags: List[str] = []
    if drift > 0.15:
        flags.append(f"AV_DRIFT:{drift}s")
    if max_freeze >= 2.2:
        flags.append(f"FREEZE_GE_2_2S:{max_freeze}s")
    if (total_freeze / max(1.0, inspect_dur)) > 0.22:
        flags.append(f"FREEZE_RATIO_GT_22PCT:{round((total_freeze / max(1.0, inspect_dur)) * 100, 1)}%")
    if body_motion.get("static_slide_deck"):
        flags.append(
            f"STATIC_SLIDE_DECK_DETECTED:static_pairs={body_motion['static_pairs']}/{body_motion['pair_count']},"
            f"median_delta={body_motion['median_body_delta']}"
        )
    if look_res and look_res.get("available"):
        luma_diff = look_res.get("gates", {}).get("motion_mean_luma_diff")
        if isinstance(luma_diff, (int, float)) and luma_diff < 2.2:
            flags.append(f"LOOK_PY_DEAD_MOTION:mean_luma_diff={luma_diff:.2f}/255 (< 2.2 floor; pro human median 6.8)")

    out: Dict[str, Any] = {
        "schema_version": "19.0",
        "file": str(mp4_path),
        "video_dur_sec": round(v_dur, 4),
        "audio_dur_sec": round(a_dur, 4),
        "av_drift_sec": drift,
        "freeze_count": len(freezes),
        "max_freeze_sec": max_freeze,
        "total_freeze_sec": total_freeze,
        "freeze_ratio_pct": round((total_freeze / max(1.0, inspect_dur)) * 100.0, 2),
        "integrated_lufs": lufs,
        "visual_body_motion": body_motion,
        "flags": flags,
        "passed": len(flags) == 0,
    }
    if look_res is not None:
        out["motionmaxxing_look"] = look_res
    return out


def export_watch_proxy(mp4_path: Path, out_path: Path) -> Path:
    """Export clean video+audio stream copy (strips attached_pic) for full read_file VideoOptions playback."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [FFMPEG, "-y", "-v", "error", "-i", str(mp4_path), "-map", "0:v:0", "-map", "0:a:0", "-c", "copy", str(out_path)],
        check=True,
    )
    return out_path


def make_12frame_grid(mp4_path: Path, out_jpg: Path) -> Path:
    """Extract 12 evenly-spaced 9:16 keyframes into a 4x3 inspection contact sheet."""
    dur = float(
        subprocess.check_output(
            [FFPROBE, "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=duration", "-of", "default=nw=1:nk=1", str(mp4_path)],
            text=True,
        ).strip()
        or "60"
    )
    fps = 12.0 / max(1.0, dur)
    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            FFMPEG, "-y", "-v", "error",
            "-i", str(mp4_path),
            "-map", "0:v:0",
            "-vf", f"fps={fps:.5f},scale=360:640,tile=4x3:padding=8:margin=8:color=0x111827",
            "-frames:v", "1", "-q:v", "3",
            str(out_jpg),
        ],
        check=True,
    )
    return out_jpg


def main() -> int:
    ap = argparse.ArgumentParser(description="Aegis Forensic Reel Video/Audio, Slide-Deck & Critic QA Tool (v19.0)")
    ap.add_argument("mp4", help="Path to MP4 file to audit")
    ap.add_argument("--grid", help="Optional output JPG path for 12-frame 4x3 contact sheet")
    ap.add_argument("--watch-proxy", help="Optional output MP4 path (strips attached_pic for read_file playback)")
    ap.add_argument("--look-dir", help="Optional output directory to run motionmaxxing/scripts/look.py")
    args = ap.parse_args()

    mp4 = Path(args.mp4)
    res = audit_mp4(mp4, run_look_dir=Path(args.look_dir) if args.look_dir else None)
    if args.grid:
        res["grid_jpg"] = str(make_12frame_grid(mp4, Path(args.grid)))
    if args.watch_proxy:
        res["watch_proxy"] = str(export_watch_proxy(mp4, Path(args.watch_proxy)))
    print(json.dumps(res, indent=2))
    return 0 if res["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
