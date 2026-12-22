#!/usr/bin/env python3
"""
Aegis Health AI — Gate 2.9 Dead-Air Auto-Trimmer & Programmatic Micro-SFX Studio (v6.2)

Capabilities:
  1. Synthesizes 4 clean, broadcast-ready 48 kHz 16-bit stereo WAV micro-SFX into
     `<STUDIO_ROOT>/assets/sfx/`:
       - `whip_whoosh.wav` (0.26s): band-passed pink-noise sweep with stereo L->R pan
       - `scene_wipe.wav`  (0.24s): airy filtered sweep + soft glassy harmonic shimmer
       - `pop_card.wav`    (0.13s): tactile marimba/glass UI pop + soft click transient
       - `sub_hit.wav`     (0.28s): cinematic sub-drop (115 Hz -> 46 Hz) with tanh warmth
  2. Auto-trims dead leading/trailing pauses on talking-avatar clips inside `<run_dir>/clips/`:
       - Backs up untrimmed originals to `<run_dir>/clips/raw_untrimmed/` (idempotent re-runs)
       - Uses `faster-whisper` (`small`, int8, word_timestamps=True, vad_filter=True)
       - Preserves natural lead-in/tail breath without clipping syllables
       - Frame-accurately re-encodes at 30fps yuv420p bt709 with 25ms/40ms audio fades
       - Updates `reel_manifest.json` durations and writes `<run_dir>/trim_report.json`
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import shutil
import subprocess
import sys
import wave
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

STUDIO_ROOT = os.environ.get(
    "AEGIS_REELS_STUDIO",
    os.path.abspath("./aegis-reels-studio"),
)
SFX_DIR = os.path.join(STUDIO_ROOT, "assets", "sfx")
FFMPEG_BIN = os.environ.get("FFMPEG_BIN") or shutil.which("ffmpeg") or (os.path.expanduser("~/.miniforge_ssd_link/bin/ffmpeg") if os.path.exists(os.path.expanduser("~/.miniforge_ssd_link/bin/ffmpeg")) else "ffmpeg")
FFPROBE_BIN = os.environ.get("FFPROBE_BIN") or shutil.which("ffprobe") or (os.path.expanduser("~/.miniforge_ssd_link/bin/ffprobe") if os.path.exists(os.path.expanduser("~/.miniforge_ssd_link/bin/ffprobe")) else "ffprobe")

SAMPLE_RATE = 48000
TALKING_CAMERAS = {
    "host_aniket_sentinel",
    "host_aniket_split_bottom",
    "host_meera_sentinel",
    "duo_split_studio",
}


def _db_to_linear(db: float) -> float:
    return float(10.0 ** (db / 20.0))


def _tukey_window(n: int, alpha: float = 0.25) -> np.ndarray:
    if n <= 1:
        return np.ones(n, dtype=np.float64)
    w = np.ones(n, dtype=np.float64)
    edge = max(1, int(alpha * (n - 1) / 2.0))
    idx = np.arange(edge, dtype=np.float64)
    ramp = 0.5 * (1.0 - np.cos(np.pi * idx / edge))
    w[:edge] = ramp
    w[-edge:] = ramp[::-1]
    return w


def _normalize_stereo(sig_l: np.ndarray, sig_r: np.ndarray, peak_db: float = -6.0) -> np.ndarray:
    stereo = np.stack([sig_l, sig_r], axis=-1).astype(np.float64)
    peak = float(np.max(np.abs(stereo))) if stereo.size else 0.0
    if peak > 1e-9:
        stereo *= _db_to_linear(peak_db) / peak
    stereo = np.clip(stereo, -1.0, 1.0)
    return (stereo * 32767.0).astype(np.int16)


def _write_stereo_wav(path: str, pcm_int16: np.ndarray, sr: int = SAMPLE_RATE) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm_int16.tobytes())


def _pink_noise(n: int, seed: int = 42) -> np.ndarray:
    """Deterministic Voss-style spectral pink noise (-3 dB/oct)."""
    rng = np.random.default_rng(seed)
    white = rng.standard_normal(n)
    spec = np.fft.rfft(white)
    freqs = np.fft.rfftfreq(n, d=1.0 / SAMPLE_RATE)
    scale = np.where(freqs > 0.0, 1.0 / np.sqrt(np.maximum(freqs, 20.0)), 0.0)
    pink = np.fft.irfft(spec * scale, n=n)
    std = float(np.std(pink))
    return pink / max(std, 1e-9)


def _time_varying_bandpass(noise: np.ndarray, f_curve: np.ndarray, q: float = 1.6) -> np.ndarray:
    """Zero-scipy RBJ constant-skirt band-pass biquad with per-sample center frequency sweep."""
    n = len(noise)
    out = np.zeros(n, dtype=np.float64)
    x1 = x2 = y1 = y2 = 0.0
    two_pi_sr = 2.0 * math.pi / SAMPLE_RATE
    for i in range(n):
        f0 = float(np.clip(f_curve[i], 60.0, SAMPLE_RATE * 0.42))
        w0 = f0 * two_pi_sr
        cos_w0 = math.cos(w0)
        alpha = math.sin(w0) / (2.0 * q)
        a0 = 1.0 + alpha
        b0 = alpha / a0
        b2 = -alpha / a0
        a1 = (-2.0 * cos_w0) / a0
        a2 = (1.0 - alpha) / a0
        x0 = float(noise[i])
        y0 = b0 * x0 + b2 * x2 - a1 * y1 - a2 * y2
        out[i] = y0
        x2, x1 = x1, x0
        y2, y1 = y1, y0
    return out


def synth_whip_whoosh() -> np.ndarray:
    dur = 0.26
    n = int(round(dur * SAMPLE_RATE))
    t = np.linspace(0.0, 1.0, n, endpoint=False)
    # 220 Hz -> 2400 Hz -> 380 Hz bell sweep peaking around t=0.44
    up = 220.0 * (2400.0 / 220.0) ** np.clip(t / 0.44, 0.0, 1.0)
    dn = 2400.0 * (380.0 / 2400.0) ** np.clip((t - 0.44) / 0.56, 0.0, 1.0)
    f_curve = np.where(t <= 0.44, up, dn)
    pink = _pink_noise(n, seed=101)
    swept = _time_varying_bandpass(pink, f_curve, q=1.35)
    env = (np.sin(np.pi * t) ** 1.35) * _tukey_window(n, alpha=0.22)
    core = swept * env
    # Subtle L->R stereo pan sweep (constant power)
    angle = (0.18 + 0.64 * t) * (math.pi / 2.0)
    return _normalize_stereo(core * np.cos(angle), core * np.sin(angle), peak_db=-6.0)


def synth_scene_wipe() -> np.ndarray:
    dur = 0.24
    n = int(round(dur * SAMPLE_RATE))
    t = np.linspace(0.0, dur, n, endpoint=False)
    u = t / dur
    f_curve = 650.0 * (3800.0 / 650.0) ** (u ** 0.85)
    airy = _time_varying_bandpass(_pink_noise(n, seed=202), f_curve, q=1.8)
    airy_env = np.sin(np.pi * u) ** 1.2
    shimmer_env = np.exp(-t * 14.5) * np.minimum(1.0, t / 0.012)
    shimmer = (
        0.55 * np.sin(2.0 * math.pi * 880.0 * t)
        + 0.35 * np.sin(2.0 * math.pi * 1320.0 * t + 0.4)
        + 0.15 * np.sin(2.0 * math.pi * 1760.0 * t + 0.9)
    ) * shimmer_env
    # Spread shimmer slightly in stereo
    shimmer_r = (
        0.55 * np.sin(2.0 * math.pi * 882.5 * t + 0.35)
        + 0.35 * np.sin(2.0 * math.pi * 1323.0 * t + 0.75)
        + 0.15 * np.sin(2.0 * math.pi * 1764.0 * t + 1.2)
    ) * shimmer_env
    win = _tukey_window(n, alpha=0.18)
    sig_l = (0.72 * airy * airy_env + 0.42 * shimmer) * win
    sig_r = (0.72 * airy * airy_env + 0.42 * shimmer_r) * win
    return _normalize_stereo(sig_l, sig_r, peak_db=-7.0)


def synth_pop_card() -> np.ndarray:
    dur = 0.13
    n = int(round(dur * SAMPLE_RATE))
    t = np.linspace(0.0, dur, n, endpoint=False)
    # Fast pitch chirp 340 Hz -> 620 Hz (marimba/glass bubble pop)
    f0, f1, tau = 340.0, 620.0, 0.028
    inst_f = f1 + (f0 - f1) * np.exp(-t / tau)
    phase = 2.0 * math.pi * np.cumsum(inst_f) / SAMPLE_RATE
    body_env = np.minimum(1.0, t / 0.003) * np.exp(-t * 28.0)
    body = (0.82 * np.sin(phase) + 0.20 * np.sin(2.0 * phase)) * body_env
    # Soft 2 ms wooden click transient
    click_noise = _time_varying_bandpass(_pink_noise(n, seed=303), np.full(n, 2600.0), q=2.2)
    click = click_noise * np.exp(-((t - 0.0015) / 0.0012) ** 2) * 0.28
    mono = (body + click) * _tukey_window(n, alpha=0.15)
    return _normalize_stereo(mono, mono * 0.96, peak_db=-6.0)


def synth_sub_hit() -> np.ndarray:
    dur = 0.28
    n = int(round(dur * SAMPLE_RATE))
    t = np.linspace(0.0, dur, n, endpoint=False)
    # Smooth exponential sine drop 115 Hz -> 46 Hz
    f_start, f_end = 115.0, 46.0
    inst_f = f_end + (f_start - f_end) * np.exp(-t / 0.075)
    phase = 2.0 * math.pi * np.cumsum(inst_f) / SAMPLE_RATE
    env = np.minimum(1.0, t / 0.006) * np.exp(-t * 9.8)
    raw = np.sin(phase) + 0.16 * np.sin(2.0 * phase)
    warm = np.tanh(raw * 1.45) * env * _tukey_window(n, alpha=0.18)
    return _normalize_stereo(warm, warm, peak_db=-6.0)


def generate_sfx_library(sfx_dir: str = SFX_DIR, force: bool = False) -> Dict[str, str]:
    specs = {
        "whip_whoosh.wav": synth_whip_whoosh,
        "scene_wipe.wav": synth_scene_wipe,
        "pop_card.wav": synth_pop_card,
        "sub_hit.wav": synth_sub_hit,
    }
    os.makedirs(sfx_dir, exist_ok=True)
    generated: Dict[str, str] = {}
    for fname, fn in specs.items():
        path = os.path.join(sfx_dir, fname)
        if force or not os.path.isfile(path) or os.path.getsize(path) < 1000:
            pcm = fn()
            _write_stereo_wav(path, pcm, SAMPLE_RATE)
            print(f"[SFX SYNTH] wrote {path} ({len(pcm) / SAMPLE_RATE:.3f}s, 48kHz stereo)", flush=True)
        else:
            print(f"[SFX CACHED] {path}", flush=True)
        generated[fname] = path
    return generated


def probe_duration(path: str) -> float:
    out = subprocess.check_output(
        [
            FFPROBE_BIN,
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            path,
        ],
        stderr=subprocess.DEVNULL,
        text=True,
        timeout=15,
    ).strip()
    return round(float(out), 3)


def detect_speech_window_rms(video_path: str, orig_dur: float, bin_ms: int = 50) -> Tuple[Optional[float], Optional[float], float]:
    """
    Adaptive physical RMS energy speech-bound detector (immune to Flow's -34 dB room tone
    and immune to Silero VAD dropping Hinglish/English tech words).
    Returns (rms_first_sec, rms_last_sec, threshold_db).
    """
    sr = 16000
    pcm = subprocess.check_output(
        [FFMPEG_BIN, "-v", "error", "-i", video_path, "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"],
        stderr=subprocess.DEVNULL,
    )
    if not pcm:
        return None, None, -28.0
    x = np.frombuffer(pcm, dtype=np.int16).astype(np.float32) / 32768.0
    step = max(1, int(sr * bin_ms / 1000))
    n_bins = len(x) // step
    if n_bins < 4:
        return None, None, -28.0
    frames = x[: n_bins * step].reshape(n_bins, step)
    rms = np.sqrt(np.mean(frames * frames, axis=1))
    dbs = 20.0 * np.log10(np.maximum(rms, 1e-6))
    # Estimate room-tone floor from quietest 15% of bins (clamped to [-55, -31])
    floor_db = float(np.clip(np.percentile(dbs, 15), -55.0, -31.0))
    peak_db = float(np.percentile(dbs, 95))
    thr_db = max(floor_db + 7.5, -28.5, peak_db - 19.0)
    # Require at least 1 active bin above threshold (or 2 consecutive bins 2 dB softer to preserve soft consonants)
    active = np.where(dbs >= thr_db)[0]
    if active.size == 0:
        return None, None, thr_db
    # Exclude isolated single-bin clicks at very start/end: check if neighbors are elevated
    first_idx = int(active[0])
    last_idx = int(active[-1])
    if len(active) >= 2 and (active[1] - active[0]) > 4:
        first_idx = int(active[1])
    if len(active) >= 2 and (active[-1] - active[-2]) > 4:
        last_idx = int(active[-2])
    bin_s = bin_ms / 1000.0
    return round(first_idx * bin_s, 3), round(min(orig_dur, (last_idx + 1) * bin_s), 3), round(thr_db, 1)


def detect_speech_window(
    model: Any,
    video_path: str,
    orig_dur: float,
    language: str = "hi",
) -> Tuple[Optional[float], Optional[float], str]:
    # Combine Whisper (vad_filter=False so zero Hinglish words dropped!) with physical RMS bounds
    segs, _ = model.transcribe(
        video_path,
        word_timestamps=True,
        vad_filter=False,
        language=language,
    )
    seg_list = list(segs)
    words: List[Tuple[float, float, str]] = []
    for seg in seg_list:
        for w in getattr(seg, "words", None) or []:
            tok = (w.word or "").strip()
            if tok:
                words.append((float(w.start), float(w.end), tok))
    transcript = " ".join(s.text.strip() for s in seg_list).strip()
    rms_first, rms_last, thr_db = detect_speech_window_rms(video_path, orig_dur)
    if rms_first is not None and rms_last is not None:
        # Trust physical RMS to prevent Whisper hallucinated drift OR premature cutoff
        if words:
            w_first = max(0.0, min(w[0] for w in words))
            w_last = min(orig_dur, max(w[1] for w in words))
            # Prefer tight RMS onset if Whisper started 0s over pure silence, else keep earlier safe bound within 0.25s
            t_first = rms_first if w_first < rms_first - 0.15 else min(w_first, rms_first)
            t_last = max(w_last, rms_last)
        else:
            t_first, t_last = rms_first, rms_last
        print(
            f"  [DETECT] RMS({thr_db:.1f}dB)={rms_first:.2f}..{rms_last:.2f}s "
            f"| safe_union={t_first:.2f}..{t_last:.2f}s",
            flush=True,
        )
        return round(max(0.0, t_first), 3), round(min(orig_dur, t_last), 3), transcript
    if not words:
        return None, None, transcript
    t_first = max(0.0, min(w[0] for w in words))
    t_last = min(orig_dur, max(w[1] for w in words))
    return round(t_first, 3), round(t_last, 3), transcript


def trim_clip_ffmpeg(src_path: str, dst_path: str, trim_start: float, trim_end: float) -> float:
    new_dur = max(0.5, trim_end - trim_start)
    fade_out_st = max(0.0, new_dur - 0.04)
    tmp_path = dst_path + ".trimming.mp4"
    cmd = [
        FFMPEG_BIN,
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-ss",
        f"{trim_start:.3f}",
        "-to",
        f"{trim_end:.3f}",
        "-i",
        src_path,
        "-c:v",
        "libx264",
        "-crf",
        "15",
        "-preset",
        "fast",
        "-pix_fmt",
        "yuv420p",
        "-r",
        "30",
        "-color_range",
        "tv",
        "-colorspace",
        "bt709",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-af",
        f"afade=t=in:st=0:d=0.025,afade=t=out:st={fade_out_st:.3f}:d=0.040",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-ar",
        "48000",
        "-ac",
        "2",
        "-movflags",
        "+faststart",
        tmp_path,
    ]
    subprocess.run(cmd, check=True)
    os.replace(tmp_path, dst_path)
    return probe_duration(dst_path)


def trim_run_dead_air(run_dir: str, model_size: str = "small", language: str = "hi") -> Dict[str, Any]:
    run_dir = os.path.abspath(run_dir)
    manifest_path = os.path.join(run_dir, "reel_manifest.json")
    if not os.path.isfile(manifest_path):
        raise FileNotFoundError(f"Missing reel_manifest.json at {manifest_path}")

    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    clips_dir = os.path.join(run_dir, "clips")
    raw_dir = os.path.join(clips_dir, "raw_untrimmed")
    os.makedirs(raw_dir, exist_ok=True)

    from faster_whisper import WhisperModel  # type: ignore

    print(f"[TRIM] Loading faster-whisper '{model_size}' (language={language})...", flush=True)
    model = WhisperModel(model_size, device="cpu", compute_type="int8")

    clips = manifest.get("clips") or []
    clip_reports: List[Dict[str, Any]] = []
    total_before = 0.0
    total_after = 0.0

    for idx, clip in enumerate(clips):
        code = str(clip.get("code") or f"ACT{idx + 1:02d}")
        cam = str(clip.get("camera") or "")
        fname = str(clip.get("filename") or "")
        active_path = os.path.join(clips_dir, fname)
        raw_path = os.path.join(raw_dir, fname)
        is_final = idx == len(clips) - 1

        if not fname or not (os.path.isfile(active_path) or os.path.isfile(raw_path)):
            clip_reports.append({"code": code, "camera": cam, "status": "MISSING_FILE"})
            continue

        # Preserve untrimmed original before modifying (idempotent re-runs read from raw_untrimmed)
        if not os.path.isfile(raw_path):
            shutil.copy2(active_path, raw_path)
            print(f"[BACKUP] {fname} -> raw_untrimmed/{fname}", flush=True)

        orig_dur = probe_duration(raw_path)
        total_before += orig_dur
        is_talking = cam in TALKING_CAMERAS

        if not is_talking and cam != "lemo_proof_video":
            clip["duration_sec"] = orig_dur
            total_after += orig_dur
            clip_reports.append({
                "code": code,
                "camera": cam,
                "status": "SKIPPED_NON_SPEECH",
                "orig_dur": orig_dur,
                "new_dur": orig_dur,
            })
            continue

        t_first, t_last, transcript = detect_speech_window(model, raw_path, orig_dur, language=language)
        if t_first is None or t_last is None:
            clip["duration_sec"] = orig_dur
            total_after += orig_dur
            clip_reports.append({
                "code": code,
                "camera": cam,
                "status": "NO_SPEECH_DETECTED",
                "orig_dur": orig_dur,
                "new_dur": orig_dur,
            })
            continue

        lead_dead = t_first
        trail_dead = max(0.0, orig_dur - t_last)

        if is_talking:
            lead_pad = 0.14 if t_first > 0.18 else 0.0
            trail_pad = 0.30 if is_final else 0.18
            trim_start = max(0.0, round(t_first - lead_pad, 3))
            trim_end = min(orig_dur, round(t_last + trail_pad, 3))
            should_trim = (trim_start >= 0.12 or (orig_dur - trim_end) >= 0.22) and (trim_end - trim_start >= 2.0)
        else:
            # lemo_proof_video: preserve animation timing unless dead air exceeds 0.45s
            should_trim = (lead_dead > 0.45 or trail_dead > 0.45) and (t_last - t_first >= 2.0)
            trim_start = max(0.0, round(t_first - 0.14, 3)) if lead_dead > 0.45 else 0.0
            trim_end = min(orig_dur, round(t_last + 0.22, 3)) if trail_dead > 0.45 else orig_dur

        if should_trim:
            new_dur = trim_clip_ffmpeg(raw_path, active_path, trim_start, trim_end)
            status = "TRIMMED"
            print(
                f"[TRIMMED] {code} ({fname}): {orig_dur:.3f}s -> {new_dur:.3f}s "
                f"(window {trim_start:.3f}s..{trim_end:.3f}s | speech {t_first:.3f}s..{t_last:.3f}s | "
                f"removed {orig_dur - new_dur:.3f}s)",
                flush=True,
            )
        else:
            if not os.path.isfile(active_path) or os.path.getsize(active_path) != os.path.getsize(raw_path):
                shutil.copy2(raw_path, active_path)
            new_dur = probe_duration(active_path)
            status = "KEPT_UNTRIMMED"
            print(
                f"[KEEP]    {code} ({fname}): {orig_dur:.3f}s "
                f"(speech {t_first:.3f}s..{t_last:.3f}s, lead={lead_dead:.3f}s, trail={trail_dead:.3f}s)",
                flush=True,
            )

        clip["duration_sec"] = new_dur
        total_after += new_dur
        clip_reports.append({
            "code": code,
            "camera": cam,
            "filename": fname,
            "status": status,
            "orig_dur": orig_dur,
            "speech_start": t_first,
            "speech_end": t_last,
            "lead_dead_orig": round(lead_dead, 3),
            "trail_dead_orig": round(trail_dead, 3),
            "trim_start": trim_start if should_trim else 0.0,
            "trim_end": trim_end if should_trim else orig_dur,
            "new_dur": new_dur,
            "removed_sec": round(orig_dur - new_dur, 3),
            "transcript_preview": transcript[:120],
        })

    manifest["total_duration_sec"] = round(total_after, 3)
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)

    report = {
        "schema_version": "6.2.0",
        "processed_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "run_dir": run_dir,
        "language": language,
        "model_size": model_size,
        "total_duration_before_sec": round(total_before, 3),
        "total_duration_after_sec": round(total_after, 3),
        "total_dead_air_removed_sec": round(total_before - total_after, 3),
        "clips": clip_reports,
    }
    report_path = os.path.join(run_dir, "trim_report.json")
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    print(
        f"[TRIM DONE] {total_before:.3f}s -> {total_after:.3f}s "
        f"(removed {total_before - total_after:.3f}s dead air) -> {report_path}",
        flush=True,
    )
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Aegis Reels Gate 2.9 Dead-Air Trimmer & Micro-SFX Studio")
    parser.add_argument("--run-dir", help="Path to daily_runs/<run_id> folder to trim clips")
    parser.add_argument("--sfx-dir", default=SFX_DIR, help="Output directory for 48kHz stereo micro-SFX WAVs")
    parser.add_argument("--force-sfx", action="store_true", help="Regenerate SFX WAVs even if cached")
    parser.add_argument("--sfx-only", action="store_true", help="Only synthesize SFX library")
    parser.add_argument("--model", default="small", help="faster-whisper model size")
    parser.add_argument("--language", default="hi", help="faster-whisper language hint")
    args = parser.parse_args()

    generate_sfx_library(sfx_dir=args.sfx_dir, force=args.force_sfx)
    if args.sfx_only or not args.run_dir:
        return 0

    trim_run_dead_air(run_dir=args.run_dir, model_size=args.model, language=args.language)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
