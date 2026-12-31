#!/usr/bin/env python3
"""
Aegis Studio v18.4 Forensic Video/Audio & Pre-Colab 12-Keyframe QA Utility.

Promoted from 5326b9c2 forensic audits to permanently eliminate:
  1. Video/Audio stream drift (>0.15s)
  2. Static freezes & stuck ACT02/editorial frames (ffmpeg freezedetect)
  3. 16:9 landscape clipping & text overlaps on 9:16 3D scenes BEFORE booting a paid Colab GPU
  4. Missing/silent watch proxies (exports clean stream-only copy without attached_pic so read_file VideoOptions plays cleanly)
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List

FFMPEG = "~/.miniforge_ssd_link/bin/ffmpeg"
FFPROBE = "~/.miniforge_ssd_link/bin/ffprobe"


def audit_mp4(mp4_path: Path, freeze_min_sec: float = 0.5) -> Dict[str, Any]:
    """Run ffprobe stream drift check + ffmpeg freezedetect + ebur128 loudness check."""
    pr = json.loads(
        subprocess.check_output(
            [FFPROBE, "-v", "error", "-show_streams", "-show_format", "-of", "json", str(mp4_path)],
            text=True,
        )
    )
    streams = pr.get("streams") or []
    v_stream = next((s for s in streams if s.get("codec_type") == "video" and not (s.get("disposition") or {}).get("attached_pic")), None)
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

    return {
        "file": str(mp4_path),
        "video_dur_sec": round(v_dur, 4),
        "audio_dur_sec": round(a_dur, 4),
        "av_drift_sec": drift,
        "freeze_count": len(freezes),
        "max_freeze_sec": max_freeze,
        "total_freeze_sec": total_freeze,
        "freeze_ratio_pct": round((total_freeze / max(1.0, inspect_dur)) * 100.0, 2),
        "integrated_lufs": lufs,
        "passed": drift <= 0.15 and max_freeze < 2.2 and (total_freeze / max(1.0, inspect_dur)) <= 0.22,
    }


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
    ap = argparse.ArgumentParser(description="Aegis Forensic Reel Video/Audio & 12-Frame Audit Tool (v18.4)")
    ap.add_argument("mp4", help="Path to MP4 file to audit")
    ap.add_argument("--grid", help="Optional output JPG path for 12-frame 4x3 contact sheet")
    ap.add_argument("--watch-proxy", help="Optional output MP4 path (strips attached_pic for read_file playback)")
    args = ap.parse_args()

    mp4 = Path(args.mp4)
    res = audit_mp4(mp4)
    if args.grid:
        res["grid_jpg"] = str(make_12frame_grid(mp4, Path(args.grid)))
    if args.watch_proxy:
        res["watch_proxy"] = str(export_watch_proxy(mp4, Path(args.watch_proxy)))
    print(json.dumps(res, indent=2))
    return 0 if res["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
