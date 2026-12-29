#!/usr/bin/env python3
"""
Aegis Health AI — Audio Beat-Sync Director & Pre-Render Beat Table Generator (v7.0)

Uses pure `numpy` + `scipy.signal` + `ffmpeg` (ZERO `librosa` dependency):
  1. Decodes pillar-matched Google Flow Music track (via `render_composite.select_flow_music_track`)
     or an explicit `--music` file to mono 22,050 Hz PCM float32.
  2. Computes STFT spectral flux onset strength -> autocorrelation tempo estimation (80–150 BPM)
     -> beat & downbeat peak extraction (`beat_times_sec`, `downbeat_times_sec`).
  3. Extracts `speech_emphasis_sec` from `captions_words.json` (clause breaks & hook energy words).
  4. Writes `<run_dir>/beat_grid.json` (consumed automatically by `render_composite.py` + Three.js 3D camera!).
  5. Optional `--snap-manifest`: gently snaps `visual_beats` cut points, `punch_in_at_sec`,
     and `sfx_cues` to nearest strong beat/emphasis within ±0.18s while guaranteeing monotonic order.
  6. Emits `<run_dir>/04_storyboard/beat_table.md` following Prompt-Motion's pre-render plan table.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from scipy.signal import find_peaks, stft

STUDIO_ROOT = os.environ.get(
    "AEGIS_REELS_STUDIO",
    os.path.abspath("./aegis-reels-studio"),
)
FFMPEG_BIN = os.environ.get("FFMPEG_BIN") or shutil.which("ffmpeg") or (os.path.expanduser("~/.miniforge_ssd_link/bin/ffmpeg") if os.path.exists(os.path.expanduser("~/.miniforge_ssd_link/bin/ffmpeg")) else "ffmpeg")
MUSIC_LIBRARY_PATH = os.path.join(STUDIO_ROOT, "assets", "music", "music_library.json")

SR = 22050
HOP = 512
NPERSEG = 1024


def _select_music_track(pillar: str, slug: str) -> Tuple[Optional[str], float]:
    """Mirrors `render_composite.select_flow_music_track` without importing Remotion scripts."""
    import hashlib

    if not os.path.isfile(MUSIC_LIBRARY_PATH):
        return None, 0.0
    try:
        lib = json.loads(Path(MUSIC_LIBRARY_PATH).read_text(encoding="utf-8"))
    except Exception:
        return None, 0.0
    tracks = lib.get("tracks") or []
    matches = [t for t in tracks if pillar in (t.get("pillars") or []) and os.path.isfile(t.get("file", ""))]
    if not matches:
        matches = [t for t in tracks if os.path.isfile(t.get("file", ""))]
    if not matches:
        return None, 0.0
    h = int(hashlib.sha256(slug.encode("utf-8")).hexdigest()[:8], 16)
    track = matches[h % len(matches)]
    offsets = track.get("safe_start_offsets_sec") or [14.0]
    start_sec = float(offsets[h % len(offsets)])
    return str(track["file"]), start_sec


def _decode_audio_mono(audio_path: str, start_sec: float, duration_sec: float) -> np.ndarray:
    cmd = [
        FFMPEG_BIN,
        "-v", "error",
        "-ss", f"{max(0.0, start_sec):.2f}",
        "-t", f"{max(4.0, duration_sec + 1.0):.2f}",
        "-i", audio_path,
        "-ac", "1",
        "-ar", str(SR),
        "-f", "f32le",
        "-",
    ]
    raw = subprocess.check_output(cmd)
    if not raw:
        return np.zeros(0, dtype=np.float32)
    return np.frombuffer(raw, dtype=np.float32)


def _detect_beats_spectral_flux(samples: np.ndarray, duration_sec: float) -> Tuple[float, List[float], List[float]]:
    if samples.size < SR * 2:
        # Clean 108 BPM fallback grid if audio file is unavailable or too short
        bpm = 108.0
        period = 60.0 / bpm
        beats = [round(i * period, 3) for i in range(int(duration_sec / period) + 1) if i * period <= duration_sec]
        downbeats = [b for i, b in enumerate(beats) if i % 4 == 0]
        return bpm, beats, downbeats

    _, _, zxx = stft(samples, fs=SR, nperseg=NPERSEG, noverlap=NPERSEG - HOP, boundary="zeros")
    mag = np.log1p(10.0 * np.abs(zxx))
    diff = np.diff(mag, axis=1, prepend=mag[:, :1])
    flux = np.maximum(0.0, diff).mean(axis=0)
    # Normalize & light smoothing
    kernel = np.array([0.2, 0.6, 0.2], dtype=np.float32)
    flux_s = np.convolve(flux, kernel, mode="same")
    std = float(np.std(flux_s)) or 1.0
    env = (flux_s - float(np.mean(flux_s))) / std
    env = np.maximum(0.0, env)

    fps_env = SR / HOP
    # Autocorrelation tempo estimation strictly in 80–150 BPM
    ac = np.correlate(env, env, mode="full")[len(env) - 1 :]
    lag_min = max(1, int(fps_env * 60.0 / 150.0))
    lag_max = min(len(ac) - 1, int(fps_env * 60.0 / 80.0))
    if lag_max <= lag_min:
        bpm = 108.0
    else:
        best_lag = lag_min + int(np.argmax(ac[lag_min : lag_max + 1]))
        bpm = float(np.clip(60.0 * fps_env / max(1, best_lag), 80.0, 150.0))

    period_frames = max(6, int(round(fps_env * 60.0 / bpm)))
    min_dist = max(5, int(period_frames * 0.72))
    prom = max(0.25, float(np.percentile(env, 70)) * 0.45)
    peaks, props = find_peaks(env, distance=min_dist, prominence=prom)

    beat_times = [round(float(pk * HOP / SR), 3) for pk in peaks if pk * HOP / SR <= duration_sec]
    if len(beat_times) < 4:
        period = 60.0 / bpm
        beat_times = [round(i * period, 3) for i in range(int(duration_sec / period) + 1) if i * period <= duration_sec]

    # Build regular-ish downbeat markers (every 4th beat anchored on strongest first-bar onset)
    downbeats: List[float] = []
    if len(peaks) >= 4 and len(props.get("prominences", [])) >= 4:
        first_prom = props["prominences"][:4]
        phase = int(np.argmax(first_prom))
    else:
        phase = 0
    for idx, bt in enumerate(beat_times):
        if idx >= phase and (idx - phase) % 4 == 0:
            downbeats.append(bt)

    return round(bpm, 1), beat_times, downbeats


def _extract_speech_emphasis(captions_path: Path) -> List[float]:
    if not captions_path.is_file():
        return []
    try:
        data = json.loads(captions_path.read_text(encoding="utf-8"))
    except Exception:
        return []
    words = data.get("words") or []
    emphasis: List[float] = []
    prev_end = -10.0
    for w in words:
        st = float(w.get("start", 0.0))
        en = float(w.get("end", st))
        txt = str(w.get("word") or "")
        # Clause boundary / pause > 0.22s / emphatic punctuation or numbers
        if (st - prev_end) > 0.22 or any(ch in txt for ch in ("?", "!", "—", "।")) or any(ch.isdigit() for ch in txt):
            emphasis.append(round(st, 3))
        prev_end = max(prev_end, en)
    return sorted(set(emphasis))


def _nearest_within(t: float, candidates: List[float], max_delta: float = 0.18) -> Optional[float]:
    best: Optional[float] = None
    best_d = max_delta + 1e-6
    for c in candidates:
        d = abs(c - t)
        if d <= max_delta and d < best_d:
            best = c
            best_d = d
    return best


def _load_caption_words(captions_path: Path) -> List[Dict[str, Any]]:
    if not captions_path.is_file():
        return []
    try:
        data = json.loads(captions_path.read_text(encoding="utf-8"))
        return [w for w in (data.get("words") or []) if isinstance(w, dict)]
    except Exception:
        return []


def _effective_word_span(w: Dict[str, Any]) -> Tuple[float, float]:
    ws = float(w.get("start", w.get("start_sec", 0.0)))
    we = float(w.get("end", w.get("end_sec", ws)))
    wtxt = str(w.get("word", w.get("text", "")))
    if (we - ws > 0.55) and wtxt.rstrip().endswith((",", ".", "!", "?")):
        we = min(we, ws + 0.45)
    return ws, we


def _is_safe_speech_cut(t: float, words: List[Dict[str, Any]]) -> bool:
    """Matches Gate 5 v5.5 GATE5_BEAT_SPEECH_DRIFT rule with safety margin."""
    for w in words:
        ws, we = _effective_word_span(w)
        if (ws + 0.17) < t < (we - 0.13):
            return False
    return True


def _nearest_safe_speech_boundary(t: float, words: List[Dict[str, Any]], lo: float, hi: float) -> float:
    """If t slices inside a spoken word, nudge to nearest clean word gap inside [lo, hi]."""
    if not words or _is_safe_speech_cut(t, words):
        return t
    gaps: List[float] = []
    for w in words:
        ws, we = _effective_word_span(w)
        if lo <= ws <= hi and _is_safe_speech_cut(max(lo, ws - 0.01), words):
            gaps.append(round(max(lo, ws - 0.01), 3))
        if lo <= we <= hi and _is_safe_speech_cut(min(hi, we + 0.01), words):
            gaps.append(round(min(hi, we + 0.01), 3))
    if not gaps:
        return t
    return min(gaps, key=lambda g: abs(g - t))


def _snap_manifest(
    manifest: Dict[str, Any],
    beats: List[float],
    emphasis: List[float],
    words: Optional[List[Dict[str, Any]]] = None,
) -> Tuple[Dict[str, Any], int]:
    pool = sorted(set(beats + emphasis))
    word_list = words or []
    snapped = 0

    vbeats = manifest.get("cinema_beats") or manifest.get("visual_beats") or []
    if len(vbeats) >= 2:
        total_dur = float(vbeats[-1].get("end_sec") or manifest.get("total_duration_sec") or 30.0)
        for i in range(len(vbeats) - 1):
            cur_end = float(vbeats[i]["end_sec"])
            nxt_start = float(vbeats[i]["start_sec"])
            nxt_end = float(vbeats[i + 1]["end_sec"])
            lo = nxt_start + 1.2
            hi = nxt_end - 1.2
            if lo >= hi:
                continue
            # 1. If current cut already slices deep inside a word, repair it to nearest clean word gap first!
            if word_list and not _is_safe_speech_cut(cur_end, word_list):
                repaired = _nearest_safe_speech_boundary(cur_end, word_list, lo, hi)
                if abs(repaired - cur_end) > 0.005:
                    vbeats[i]["end_sec"] = round(repaired, 3)
                    vbeats[i + 1]["start_sec"] = round(repaired, 3)
                    cur_end = repaired
                    snapped += 1
                    continue
            # 2. Otherwise snap to nearest beat/emphasis ONLY if it does NOT slice inside a spoken word!
            safe_pool = [c for c in pool if lo <= c <= hi and (not word_list or _is_safe_speech_cut(c, word_list))]
            cand = _nearest_within(cur_end, safe_pool, max_delta=0.18)
            if cand is not None:
                vbeats[i]["end_sec"] = round(cand, 3)
                vbeats[i + 1]["start_sec"] = round(cand, 3)
                snapped += 1
        vbeats[-1]["end_sec"] = round(total_dur, 3)

    for clip in manifest.get("clips") or []:
        dur = float(clip.get("duration_sec") or 8.0)
        if clip.get("punch_in_at_sec") is not None:
            pt = float(clip["punch_in_at_sec"])
            cand = _nearest_within(pt, beats, max_delta=0.18)
            if cand is not None and 0.6 <= cand <= max(0.8, dur - 0.8):
                clip["punch_in_at_sec"] = round(cand, 3)
                snapped += 1
        for cue in clip.get("sfx_cues") or []:
            ct = float(cue.get("at_sec") or 0.0)
            cand = _nearest_within(ct, beats, max_delta=0.16)
            if cand is not None and 0.05 <= cand <= max(0.2, dur - 0.2):
                cue["at_sec"] = round(cand, 3)
                snapped += 1

    return manifest, snapped


def _emit_beat_table(manifest: Dict[str, Any], out_path: Path, bpm: float) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        f"# Pre-Render Beat Table — {manifest.get('title', manifest.get('slug', 'Reel'))}",
        "",
        f"- **Composition:** `{manifest.get('composition', 'AegisThreeWorldReel')}`",
        f"- **Detected Music Tempo:** `{bpm:.1f} BPM`",
        f"- **Total Duration:** `{manifest.get('total_duration_sec', 0)}s`",
        "",
        "| Time | World / Camera | Layout / Card | 3D / Visual Focal | Transition In | Words / Headline | Why Beat Exists |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]

    vbeats = manifest.get("cinema_beats") or manifest.get("visual_beats") or []
    if vbeats:
        for b in vbeats:
            t_range = f"{float(b.get('start_sec', 0)):.2f}–{float(b.get('end_sec', 0)):.2f}s"
            world = str(b.get("world") or "sentinel_dark")
            card = str(b.get("cinema_type") or b.get("card_type") or "hook_slam")
            s3d = b.get("scene_3d") or {}
            focal = f"3D:{s3d.get('preset')}" if s3d.get("preset") else (Path(str(b.get("asset_src") or b.get("bg_image_src") or "")).name or "editorial card")
            tr = str(b.get("transition_in") or "auto_cycle")
            hl = str(b.get("headline_line1") or b.get("headline") or b.get("eyebrow") or "").replace("|", "/")[:48]
            why = str(b.get("why_beat") or f"Deliver {b.get('chapter_label', b.get('eyebrow', card))} beat cleanly")
            lines.append(f"| {t_range} | `{world}` | `{card}` | {focal} | `{tr}` | {hl} | {why} |")
    else:
        cursor = 0.0
        for c in manifest.get("clips") or []:
            dur = float(c.get("duration_sec") or 8.0)
            t_range = f"{cursor:.2f}–{cursor + dur:.2f}s"
            cursor += dur
            cam = str(c.get("camera") or "")
            lmode = str(c.get("layout_mode") or "full_host")
            pb = c.get("proof_beat") or {}
            s3d = pb.get("scene_3d") or {}
            focal = f"3D:{s3d.get('preset')}" if s3d.get("preset") else ("Live Flow Omni" if "host" in cam or "duo" in cam else "Proof Card")
            tr = str(c.get("transition_in") or "auto_cycle")
            hl = str(c.get("text") or "").replace("|", "/")[:48]
            why = str(c.get("overlay", {}).get("badge") or f"Act {c.get('code')}")
            lines.append(f"| {t_range} | `{cam}` | `{lmode}` | {focal} | `{tr}` | {hl} | {why} |")

    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Aegis Audio Beat-Sync Director (v7.0)")
    parser.add_argument("--run-dir", required=True, help="Path to daily_runs/<run_id>")
    parser.add_argument("--music", default="", help="Optional explicit music WAV/MP3 path")
    parser.add_argument("--snap-manifest", action="store_true", help="Snap cuts/punch-ins/SFX cues within ±0.18s to nearest beat")
    parser.add_argument("--no-beat-table", action="store_true", help="Skip writing 04_storyboard/beat_table.md")
    args = parser.parse_args()

    run_dir = Path(args.run_dir).resolve()
    manifest_path = run_dir / "reel_manifest.json"
    if not manifest_path.is_file():
        print(f"[BEAT SYNC ERROR] Missing manifest: {manifest_path}", file=sys.stderr)
        return 1

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    duration_sec = float(manifest.get("total_duration_sec") or 0.0)
    if duration_sec <= 0:
        vbeats = manifest.get("cinema_beats") or manifest.get("visual_beats") or []
        clip_sum = sum(float(c.get("duration_sec") or 8.0) for c in manifest.get("clips") or [])
        duration_sec = max((float(b.get("end_sec") or 0.0) for b in vbeats), default=0.0) or clip_sum or 30.0

    music_file: Optional[str] = args.music if (args.music and os.path.isfile(args.music)) else None
    start_offset = 0.0
    if not music_file:
        music_file, start_offset = _select_music_track(
            str(manifest.get("pillar") or "tech_ai_news"),
            str(manifest.get("slug") or run_dir.name),
        )

    samples = np.zeros(0, dtype=np.float32)
    if music_file and os.path.isfile(music_file):
        try:
            samples = _decode_audio_mono(music_file, start_offset, duration_sec)
        except Exception as exc:
            print(f"[BEAT SYNC WARN] Could not decode music ({exc}); using fallback 108 BPM grid", flush=True)

    bpm, beat_times, downbeats = _detect_beats_spectral_flux(samples, duration_sec)
    speech_emphasis = _extract_speech_emphasis(run_dir / "captions_words.json")
    caption_words = _load_caption_words(run_dir / "captions_words.json")

    snapped_count = 0
    if args.snap_manifest:
        manifest, snapped_count = _snap_manifest(manifest, beat_times, speech_emphasis, words=caption_words)
        manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    payload: Dict[str, Any] = {
        "schema_version": "7.0.0",
        "generated_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "run_id": run_dir.name,
        "music_file": music_file,
        "music_start_offset_sec": round(start_offset, 2),
        "duration_sec": round(duration_sec, 3),
        "music_bpm": bpm,
        "beat_count": len(beat_times),
        "beat_times_sec": beat_times,
        "downbeat_times_sec": downbeats,
        "speech_emphasis_sec": speech_emphasis,
        "snapped_events_count": snapped_count,
    }
    out_grid = run_dir / "beat_grid.json"
    out_grid.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    if not args.no_beat_table:
        _emit_beat_table(manifest, run_dir / "04_storyboard" / "beat_table.md", bpm)

    print(
        f"[BEAT SYNC OK] {run_dir.name} | bpm={bpm:.1f} | beats={len(beat_times)} | "
        f"speech_emphasis={len(speech_emphasis)} | snapped={snapped_count} | grid={out_grid}",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
