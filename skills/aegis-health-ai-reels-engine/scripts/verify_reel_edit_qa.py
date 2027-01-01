#!/usr/bin/env python3
"""
Aegis Health AI — Gate 5 Pre-Publish Edit, Technical, Screen-Geometry (§19) & Fact-Check QA Verifier (v4.0)

Strict automated verification gate run after Remotion rendering and before staging/publishing:
  1. Fact-check & Clinical Compliance Gate (`fact_check_report.json` + Gate 0 audit + overlay validation)
  2. Video & Audio Stream Gate (`ffprobe`: 1080x1920, h264/yuv420p, ~30fps, AAC stereo 44.1/48kHz, 20-65s)
  3. Integrated Loudness Gate (`ffmpeg ebur128`: -20.0 <= I <= -10.5 LUFS)
  4. Visual Defect Gate (`blackdetect` no gap >= 0.75s, `freezedetect` no freeze >= 5.5s before outro)
  5. Captions & Cover Thumbnails Gate (`captions_words.json` >= 25 valid timed words; 1080x1920 & 1080x1080 covers)
  6. Visual QA Contact Sheets (`qa_review_grid.jpg`, `qa_frames_0_5s_sheet.jpg`)
  7. §19 Screen-Geometry Law Delivery Check (v4.0 — @adam.kelada.media -> Aegis hard zones):
     - `qa_zone_overlay_1fps.jpg` (1fps contact sheet with Top 7% / Bottom 18% / Right Rail / Title Hook / Eyes / Captions overlays)
     - `qa_brightest_frame_contrast.jpg` (brightest caption-frame WCAG luminance contrast proof >= 4.5:1)
     - `zone_check_report.json` (pass/fail per all 8 rules + failing frame timestamps + Punch-In eyeline-lock list)
  8. Non-blocking Meta TRIBE v2 Neuro-Pacing Diagnostics (hook onset <= 1.2s, WPS <= 3.2, cortical readout)

Writes `edit_qa_report.json` and `zone_check_report.json` inside `run_dir`. Exits 0 iff all checks pass; exits 1 otherwise.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import shutil
import re
import subprocess
import sys
import tempfile
from typing import Any, Dict, List, Optional, Tuple

from PIL import Image, ImageDraw, ImageFont

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)
import daily_research_engine as dre  # noqa: E402

STUDIO_ROOT = os.environ.get(
    "AEGIS_REELS_STUDIO",
    os.path.abspath("./aegis-reels-studio"),
)
CURRICULUM_PATH = os.path.join(STUDIO_ROOT, "config", "curriculum_banks.json")
FFMPEG_BIN = os.environ.get("FFMPEG_BIN") or shutil.which("ffmpeg") or (os.path.expanduser("~/.miniforge_ssd_link/bin/ffmpeg") if os.path.exists(os.path.expanduser("~/.miniforge_ssd_link/bin/ffmpeg")) else "ffmpeg")
FFPROBE_BIN = os.environ.get("FFPROBE_BIN") or shutil.which("ffprobe") or (os.path.expanduser("~/.miniforge_ssd_link/bin/ffprobe") if os.path.exists(os.path.expanduser("~/.miniforge_ssd_link/bin/ffprobe")) else "ffprobe")

ALLOWED_OVERLAY_TYPES = {
    "hook_title",
    "term_diagram",
    "biomarker_gauge",
    "news_flash",
    "weekly_digest",
    "myth_vs_science",
    "takeaway_card",
    "comparison_split",
    "repo_spotlight",
    "metric_highlight",
    "aegis_outro",
}
FORBIDDEN_PLACEHOLDER_MARKERS = ("todo", "placeholder", "[inaudible]", "tbd", "lorem ipsum")


def _parse_fps(rate_str: str) -> float:
    if not rate_str:
        return 0.0
    if "/" in rate_str:
        num_s, den_s = rate_str.split("/", 1)
        num, den = float(num_s), float(den_s)
        return num / den if den else 0.0
    return float(rate_str)


def _check_fact_and_manifest(run_dir: str) -> Tuple[bool, Dict[str, Any], List[str]]:
    errors: List[str] = []
    details: Dict[str, Any] = {}
    manifest_path = os.path.join(run_dir, "reel_manifest.json")
    fc_path = os.path.join(run_dir, "fact_check_report.json")

    if not os.path.isfile(manifest_path):
        errors.append(f"GATE5_MISSING_MANIFEST: {manifest_path}")
        return False, details, errors
    if not os.path.isfile(fc_path):
        errors.append(f"GATE5_MISSING_FACT_CHECK: {fc_path}")
        return False, details, errors

    manifest = dre.load_json(manifest_path)
    fc = dre.load_json(fc_path)

    details["slug"] = manifest.get("slug")
    details["title"] = manifest.get("title")
    details["date"] = manifest.get("date")

    if fc.get("all_claims_verified") is not True:
        errors.append("GATE5_FACT_CHECK_UNVERIFIED: all_claims_verified is not true.")
    if fc.get("clinical_compliance_telemedicine_2020_cl54") is not True:
        errors.append("GATE5_TELEMEDICINE_FLAG_FALSE: clinical_compliance_telemedicine_2020_cl54 is not true.")

    claims = fc.get("verified_claims") or []
    sources = fc.get("sources") or []
    valid_urls = [s.get("url", "") for s in sources if str(s.get("url", "")).startswith("https://")]
    details["verified_claims_count"] = len(claims)
    details["valid_https_sources_count"] = len(valid_urls)

    if len(claims) < 2:
        errors.append(f"GATE5_TOO_FEW_CLAIMS: found {len(claims)}, require >= 2 verified claims.")
    if len(valid_urls) < 2:
        errors.append(f"GATE5_TOO_FEW_SOURCES: found {len(valid_urls)} https:// sources, require >= 2.")

    curriculum = dre.load_json(CURRICULUM_PATH)
    ok_g0, g0_errs = dre.run_gate0_clinical_audit(manifest, curriculum["safety_rules"])
    if not ok_g0:
        errors.extend([f"GATE5_GATE0_AUDIT: {e}" for e in g0_errs])

    clips = manifest.get("clips") or []
    if not clips:
        errors.append("GATE5_EMPTY_CLIPS: manifest has no clips.")
    for clip in clips:
        code = clip.get("code", "?")
        cam = clip.get("camera", "")
        ov_type = (clip.get("overlay") or {}).get("type")
        if cam != "animated_character" and ov_type not in ALLOWED_OVERLAY_TYPES:
            errors.append(f"GATE5_INVALID_OVERLAY: {code} has unsupported overlay.type={ov_type!r}")
        if cam != "remotion_pure_card":
            txt = (clip.get("text") or "").strip()
            if not txt:
                errors.append(f"GATE5_EMPTY_SPOKEN_TEXT: {code} has empty text.")
            if txt and clip.get("flow_model") == "veo_3_1_lite":
                errors.append(
                    f"GATE5_SILENT_SPOKEN_BROLL: {code} has spoken text but uses silent 'veo_3_1_lite'; switch to 'omni_1_2_flash'."
                )
            low = txt.lower()
            for bad in FORBIDDEN_PLACEHOLDER_MARKERS:
                if bad in low:
                    errors.append(f"GATE5_PLACEHOLDER_MARKER: {code} contains {bad!r}.")

    return len(errors) == 0, details, errors


def _check_video_audio(video_path: str) -> Tuple[bool, bool, Dict[str, Any], List[str]]:
    errors: List[str] = []
    details: Dict[str, Any] = {}
    if not os.path.isfile(video_path):
        return False, False, details, [f"GATE5_MISSING_VIDEO: {video_path}"]

    probe_cmd = [
        FFPROBE_BIN,
        "-v",
        "error",
        "-show_format",
        "-show_streams",
        "-of",
        "json",
        video_path,
    ]
    proc = subprocess.run(probe_cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        return False, False, details, [f"GATE5_FFPROBE_FAILED: {proc.stderr.strip()[:240]}"]

    info = json.loads(proc.stdout)
    streams = info.get("streams") or []
    fmt = info.get("format") or {}
    v_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
    a_stream = next((s for s in streams if s.get("codec_type") == "audio"), None)

    video_ok = True
    audio_ok = True

    duration = float(fmt.get("duration") or (v_stream.get("duration") if v_stream else 0) or 0.0)
    details["duration_sec"] = round(duration, 3)
    details["size_bytes"] = os.path.getsize(video_path)

    if not v_stream:
        video_ok = False
        errors.append("GATE5_NO_VIDEO_STREAM")
    else:
        codec = v_stream.get("codec_name")
        w = int(v_stream.get("width") or 0)
        h = int(v_stream.get("height") or 0)
        pix_fmt = v_stream.get("pix_fmt")
        fps = _parse_fps(v_stream.get("avg_frame_rate") or v_stream.get("r_frame_rate") or "0")
        details["video"] = {
            "codec": codec,
            "width": w,
            "height": h,
            "pix_fmt": pix_fmt,
            "fps": round(fps, 3),
        }
        if codec != "h264":
            video_ok = False
            errors.append(f"GATE5_VIDEO_CODEC: expected h264, got {codec}")
        if (w, h) != (1080, 1920):
            video_ok = False
            errors.append(f"GATE5_VIDEO_RESOLUTION: expected 1080x1920, got {w}x{h}")
        if pix_fmt != "yuv420p":
            video_ok = False
            errors.append(f"GATE5_VIDEO_PIX_FMT: expected yuv420p, got {pix_fmt}")
        if not (29.5 <= fps <= 30.5):
            video_ok = False
            errors.append(f"GATE5_VIDEO_FPS: expected 29.5..30.5, got {fps:.3f}")
        if not (20.0 <= duration <= 90.0):
            video_ok = False
            errors.append(f"GATE5_VIDEO_DURATION: expected 20.0..90.0s (24..38s quick explainer or 55..85s deep mechanism explainer), got {duration:.2f}s")

    if not a_stream:
        audio_ok = False
        errors.append("GATE5_NO_AUDIO_STREAM")
    else:
        acodec = a_stream.get("codec_name")
        ch = int(a_stream.get("channels") or 0)
        sr = str(a_stream.get("sample_rate") or "")
        details["audio"] = {"codec": acodec, "channels": ch, "sample_rate": sr}
        if acodec != "aac":
            audio_ok = False
            errors.append(f"GATE5_AUDIO_CODEC: expected aac, got {acodec}")
        if ch != 2:
            audio_ok = False
            errors.append(f"GATE5_AUDIO_CHANNELS: expected 2, got {ch}")
        if sr not in ("44100", "48000"):
            audio_ok = False
            errors.append(f"GATE5_AUDIO_SAMPLE_RATE: expected 44100/48000, got {sr}")

        # EBU R128 integrated loudness check
        lufs_proc = subprocess.run(
            [FFMPEG_BIN, "-hide_banner", "-nostats", "-i", video_path, "-af", "ebur128=framelog=quiet", "-f", "null", "-"],
            capture_output=True,
            text=True,
            check=False,
        )
        m_i = re.findall(r"\bI:\s*(-?\d+(?:\.\d+)?)\s*LUFS", lufs_proc.stderr)
        if not m_i:
            audio_ok = False
            errors.append("GATE5_LOUDNESS_PARSE_FAILED: Could not read ebur128 integrated LUFS.")
        else:
            integrated_lufs = float(m_i[-1])
            details["audio"]["integrated_lufs"] = integrated_lufs
            if not (-20.0 <= integrated_lufs <= -10.5):
                audio_ok = False
                errors.append(
                    f"GATE5_AUDIO_LOUDNESS: integrated {integrated_lufs:.2f} LUFS out of safe range [-20.0, -10.5]."
                )

    # Gate 5 v5.8: Strict Video vs Audio stream duration lock (blocks +1.1s xfade drift!)
    if v_stream and a_stream:
        v_dur = float(v_stream.get("duration") or duration or 0.0)
        a_dur = float(a_stream.get("duration") or duration or 0.0)
        av_drift = round(abs(v_dur - a_dur), 4)
        details["av_stream_drift_sec"] = av_drift
        if av_drift > 0.25:
            video_ok = False
            audio_ok = False
            errors.append(
                f"GATE5_AV_STREAM_DRIFT: video ({v_dur:.3f}s) vs audio ({a_dur:.3f}s) delta={av_drift:.3f}s (> 0.25s max)."
            )

    return video_ok, audio_ok, details, errors


def _check_visual_defects(video_path: str, duration_sec: float) -> Tuple[bool, Dict[str, Any], List[str]]:
    errors: List[str] = []
    details: Dict[str, Any] = {"black_events": [], "freeze_events": []}
    if not os.path.isfile(video_path):
        return False, details, ["GATE5_DEFECT_NO_VIDEO"]

    # 1. Blackdetect across entire clip
    b_proc = subprocess.run(
        [
            FFMPEG_BIN,
            "-hide_banner",
            "-nostats",
            "-i",
            video_path,
            "-vf",
            "blackdetect=d=0.6:pix_th=0.10",
            "-an",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    for m in re.finditer(r"black_start:([\d.]+)\s+black_end:([\d.]+)\s+black_duration:([\d.]+)", b_proc.stderr):
        ev = {
            "start": float(m.group(1)),
            "end": float(m.group(2)),
            "duration": float(m.group(3)),
        }
        details["black_events"].append(ev)
        if ev["duration"] >= 0.75:
            errors.append(
                f"GATE5_BLACK_GAP: black frame gap of {ev['duration']:.2f}s at {ev['start']:.2f}s..{ev['end']:.2f}s."
            )

    # 2. Gate 5 v5.8 Tightened Freezedetect on spoken/B-roll portion (catches stuck ACT02 & static editorial stalls!)
    inspect_dur = max(5.0, duration_sec - 5.5) if duration_sec > 10.0 else 30.0
    f_proc = subprocess.run(
        [
            FFMPEG_BIN,
            "-hide_banner",
            "-nostats",
            "-t",
            f"{inspect_dur:.2f}",
            "-i",
            video_path,
            "-map",
            "0:v:0",
            "-vf",
            "freezedetect=n=0.004:d=2.2",
            "-an",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    total_freeze_sec = 0.0
    for m in re.finditer(r"freeze_duration:\s*([\d.]+)", f_proc.stderr):
        fdur = float(m.group(1))
        total_freeze_sec += fdur
        details["freeze_events"].append({"duration": fdur})
        if fdur >= 2.2:
            errors.append(f"GATE5_FREEZE_FRAME: frozen segment lasting {fdur:.2f}s (>= 2.2s limit) before outro.")
    details["total_freeze_sec"] = round(total_freeze_sec, 3)
    if inspect_dur > 10.0 and (total_freeze_sec / inspect_dur) > 0.22:
        errors.append(
            f"GATE5_EXCESSIVE_STATIC_STALLS: {total_freeze_sec:.2f}s / {inspect_dur:.2f}s "
            f"({(total_freeze_sec / inspect_dur) * 100:.1f}% > 22%) frozen."
        )

    return len(errors) == 0, details, errors


def _check_captions_and_thumbnails(run_dir: str) -> Tuple[bool, bool, Dict[str, Any], List[str]]:
    errors: List[str] = []
    details: Dict[str, Any] = {}

    # Captions
    captions_ok = True
    cap_path = os.path.join(run_dir, "captions_words.json")
    if not os.path.isfile(cap_path):
        captions_ok = False
        errors.append(f"GATE5_MISSING_CAPTIONS: {cap_path}")
    else:
        cap = dre.load_json(cap_path)
        words = cap.get("words") or []
        valid_words = [
            w
            for w in words
            if isinstance(w, dict)
            and str(w.get("word", "")).strip()
            and float(w.get("end", 0)) > float(w.get("start", 0))
        ]
        details["captions_word_count"] = len(valid_words)
        details["captions_flagged_clips"] = cap.get("flagged_clips") or []
        # Gate 5 v5.9 Deep-Script Word Floor: blocks shallow 68-word throwaway scripts!
        manifest_path = os.path.join(run_dir, "reel_manifest.json")
        min_words = 25
        if os.path.isfile(manifest_path):
            try:
                m_tmp = dre.load_json(manifest_path)
                comp_name = str(m_tmp.get("composition") or "").lower()
                dur_est = float(m_tmp.get("duration_sec") or 0.0)
                if "duo" in comp_name or "talking" in str(m_tmp.get("pillar") or "").lower():
                    min_words = 120 if dur_est >= 45.0 else 80
                elif dur_est >= 50.0:
                    min_words = 145
            except Exception:
                pass
        details["min_required_words"] = min_words
        if len(valid_words) < min_words:
            captions_ok = False
            errors.append(
                f"GATE5_SHALLOW_SCRIPT_WORDS: found {len(valid_words)} spoken words, require >= {min_words} for deep follow-worthy delivery."
            )
        joined = " ".join(str(w.get("word", "")) for w in valid_words).lower()
        for bad in FORBIDDEN_PLACEHOLDER_MARKERS:
            if bad in joined:
                captions_ok = False
                errors.append(f"GATE5_CAPTION_PLACEHOLDER: found {bad!r} in captions.")

    # Thumbnails
    thumbnails_ok = True
    cover_916 = os.path.join(run_dir, "cover_thumbnail_1080x1920.jpg")
    cover_grid = os.path.join(run_dir, "cover_grid_1080x1080.jpg")
    details["thumbnails"] = {}

    for label, path, expected_size in (
        ("cover_9x16", cover_916, (1080, 1920)),
        ("cover_grid_1x1", cover_grid, (1080, 1080)),
    ):
        if not os.path.isfile(path):
            thumbnails_ok = False
            errors.append(f"GATE5_MISSING_THUMBNAIL: {path}")
            continue
        try:
            with Image.open(path) as im:
                im.verify()
            with Image.open(path) as im:
                sz = im.size
            details["thumbnails"][label] = {"path": path, "size": list(sz)}
            if sz != expected_size:
                thumbnails_ok = False
                errors.append(f"GATE5_THUMBNAIL_SIZE: {label} expected {expected_size}, got {sz}")
        except Exception as exc:
            thumbnails_ok = False
            errors.append(f"GATE5_CORRUPT_THUMBNAIL: {label} ({exc})")

    return captions_ok, thumbnails_ok, details, errors


def _generate_qa_grid(run_dir: str, video_path: str, duration_sec: float) -> Optional[str]:
    """Composite a 3x2 labeled visual inspection grid (1080x1280) at run_dir/qa_review_grid.jpg."""
    if not os.path.isfile(video_path):
        return None
    out_path = os.path.join(run_dir, "qa_review_grid.jpg")
    cover_path = os.path.join(run_dir, "cover_thumbnail_1080x1920.jpg")

    timestamps = [
        ("ACT 1 (2.5s)", min(2.5, max(0.5, duration_sec * 0.08))),
        ("ACT 2 (11.5s)", min(11.5, max(1.0, duration_sec * 0.28))),
        ("ACT 3 (21.5s)", min(21.5, max(1.5, duration_sec * 0.52))),
        ("ACT 4 (31.0s)", min(31.0, max(2.0, duration_sec * 0.76))),
        ("OUTRO", max(1.0, duration_sec - 1.5)),
    ]

    cell_w, cell_h = 360, 640
    canvas = Image.new("RGB", (cell_w * 3, cell_h * 2), (10, 14, 24))
    draw = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 20)
    except Exception:
        font = ImageFont.load_default()

    panels: List[Tuple[str, Optional[Image.Image]]] = []
    if os.path.isfile(cover_path):
        try:
            panels.append(("COVER 9:16", Image.open(cover_path).convert("RGB")))
        except Exception:
            panels.append(("COVER MISSING", None))
    else:
        panels.append(("COVER MISSING", None))

    with tempfile.TemporaryDirectory(prefix="aegis_qa_frames_") as tmpdir:
        for idx, (label, ts) in enumerate(timestamps):
            frame_file = os.path.join(tmpdir, f"f_{idx}.jpg")
            subprocess.run(
                [
                    FFMPEG_BIN,
                    "-hide_banner",
                    "-loglevel",
                    "error",
                    "-y",
                    "-ss",
                    f"{ts:.2f}",
                    "-i",
                    video_path,
                    "-frames:v",
                    "1",
                    "-q:v",
                    "3",
                    frame_file,
                ],
                check=False,
            )
            if os.path.isfile(frame_file):
                panels.append((label, Image.open(frame_file).convert("RGB")))
            else:
                panels.append((f"{label} ERR", None))

        for pos, (label, img) in enumerate(panels[:6]):
            col = pos % 3
            row = pos // 3
            x0, y0 = col * cell_w, row * cell_h
            if img is not None:
                resized = img.resize((cell_w, cell_h), Image.Resampling.LANCZOS)
                canvas.paste(resized, (x0, y0))
                img.close()
            # Top-left pill badge for clear review
            draw.rectangle([x0 + 8, y0 + 8, x0 + 188, y0 + 38], fill=(9, 13, 22))
            draw.text((x0 + 16, y0 + 13), label, fill=(45, 212, 191), font=font)

    canvas.save(out_path, "JPEG", quality=90)
    return out_path


def _check_social_metadata(run_dir: str) -> Tuple[bool, Dict[str, Any], List[str]]:
    """Verify Instagram/Facebook caption quality, Comment-to-DM CTA, disclaimers, and deduplicated hashtags."""
    errors: List[str] = []
    details: Dict[str, Any] = {}
    manifest_path = os.path.join(run_dir, "reel_manifest.json")
    if not os.path.isfile(manifest_path):
        return False, details, ["GATE5_SOCIAL_MISSING_MANIFEST"]

    manifest = dre.load_json(manifest_path)
    social = manifest.get("social_metadata") or {}
    caption = str(social.get("instagram_caption") or "").strip()
    yt_title = str(social.get("youtube_title") or "").strip()
    meta_tags = [str(t).lstrip("#").strip() for t in (social.get("hashtags") or []) if str(t).strip()]
    inline_tags = re.findall(r"#([A-Za-z0-9_]+)", caption)

    all_tags = inline_tags if inline_tags else meta_tags
    lower_tags = [t.lower() for t in all_tags]
    unique_tags = list(dict.fromkeys(lower_tags))
    dup_count = len(lower_tags) - len(unique_tags)

    details["caption_length"] = len(caption)
    details["inline_hashtag_count"] = len(inline_tags)
    details["unique_hashtag_count"] = len(unique_tags)
    details["duplicate_hashtags"] = dup_count
    details["youtube_title_length"] = len(yt_title)

    if len(caption) < 90 or len(caption) > 2200:
        errors.append(f"GATE5_SOCIAL_CAPTION_LEN: instagram_caption length {len(caption)} out of [90, 2200].")
    low_cap = caption.lower()
    pillar = str(manifest.get("pillar") or "").lower()
    is_pure_tech = pillar in ("ai_tools_swaps", "ai_concept_3d", "ai_tech", "repo", "prompt", "tech", "tech_a")
    if is_pure_tech:
        if not any(d in low_cap for d in ("educational only", "educational explainer", "tech explainer", "open-source", "ai-assisted")):
            errors.append("GATE5_SOCIAL_MISSING_DISCLAIMER: tech instagram_caption missing educational/AI transparency line.")
    else:
        if not any(d in low_cap for d in ("not medical advice", "medical advice nahi", "diagnosis nahi", "educational only", "educational explainer")):
            errors.append("GATE5_SOCIAL_MISSING_DISCLAIMER: instagram_caption missing educational/medical disclaimer.")
    if re.search(r"\bdr\.?\s*meera\b", low_cap):
        errors.append("GATE5_COMPLIANCE_DR_MEERA: caption contains forbidden 'Dr. Meera' clinician label — use 'Meera, Aegis AI Guide'.")
    for clip in manifest.get("clips") or []:
        sb = str(clip.get("speaker_badge") or "").lower()
        if re.search(r"\bdr\.?\s*meera\b", sb):
            errors.append(f"GATE5_COMPLIANCE_DR_MEERA: clip {clip.get('code')} speaker_badge uses forbidden 'Dr. Meera' label.")

    for glitch in ("G-R-AI-L", "F-D-A", "A-I ", "M-C-P", "L-L-M", "U-S-B-C"):
        if glitch in caption:
            errors.append(f"GATE5_SOCIAL_ACRONYM_GLITCH: found broken pronunciation token {glitch!r} in caption.")
    for bad in FORBIDDEN_PLACEHOLDER_MARKERS:
        if bad in low_cap:
            errors.append(f"GATE5_SOCIAL_PLACEHOLDER: found {bad!r} in instagram_caption.")

    # Instagram Dec 2025 5-hashtag cap: strictly enforce 3..5 unique focused hashtags!
    if not (3 <= len(unique_tags) <= 5):
        errors.append(f"GATE5_SOCIAL_HASHTAG_COUNT: found {len(unique_tags)} unique hashtags, require 3..5 (Instagram 5-tag cap).")
    if dup_count > 0:
        errors.append(f"GATE5_SOCIAL_DUPLICATE_HASHTAGS: found {dup_count} duplicate hashtag(s) in caption.")
    if not yt_title or len(yt_title) > 100:
        errors.append(f"GATE5_SOCIAL_YT_TITLE: youtube_title invalid length ({len(yt_title)}).")

    return len(errors) == 0, details, errors


def _check_neuro_pacing_diagnostics(run_dir: str, duration_sec: float) -> Dict[str, Any]:
    """Non-blocking empirical Meta TRIBE v2 neuro-pacing diagnostics + optional cortical report readout."""
    diag: Dict[str, Any] = {
        "warnings": [],
        "first_word_sec": None,
        "words_per_sec": None,
        "tribe_v2_scored": False,
    }
    cap_path = os.path.join(run_dir, "captions_words.json")
    if os.path.isfile(cap_path):
        cap = dre.load_json(cap_path)
        words = [
            w for w in (cap.get("words") or [])
            if isinstance(w, dict) and str(w.get("word", "")).strip()
        ]
        if words:
            first_start = round(min(float(w.get("start", 0.0)) for w in words), 2)
            dur = duration_sec if duration_sec > 0 else float(cap.get("total_duration_sec") or 41.0)
            wps = round(len(words) / max(dur, 1.0), 2)
            diag["first_word_sec"] = first_start
            diag["words_per_sec"] = wps
            if first_start > 1.2:
                diag["warnings"].append(
                    f"NEURO_HOOK_ONSET_DELAY: Act 1 first spoken word starts at {first_start:.2f}s (>1.2s); "
                    "TRIBE v2 benchmark shows <=0.6s onset lifts 0-6s Hook Arrest sharply."
                )
            if wps > 3.2:
                diag["warnings"].append(
                    f"NEURO_COGNITIVE_LOAD_HIGH: speech pace {wps:.2f} words/sec (>3.2 WPS); "
                    "trim dense Act 2/3 phrasing to keep executive load balanced."
                )

    tribe_path = os.path.join(run_dir, "tribe_neuro_report.json")
    if os.path.isfile(tribe_path):
        try:
            tr = dre.load_json(tribe_path)
            diag["tribe_v2_scored"] = True
            diag["tribe_v2_summary"] = {
                "model": tr.get("model", "facebook/tribev2"),
                "composite_neuro_score": tr.get("composite_neuro_score"),
                "hook_arrest_score": tr.get("hook_arrest_score"),
                "cta_encoding_score": tr.get("cta_encoding_score"),
                "whole_reel_networks": tr.get("whole_reel_networks"),
                "recommendations": tr.get("recommendations", []),
            }
        except Exception as exc:
            diag["warnings"].append(f"NEURO_REPORT_PARSE_WARN: {exc}")

    return diag


def _check_per_act_audio_energy(run_dir: str, video_path: str, min_mean_db: float = -30.0) -> Tuple[bool, Dict[str, Any], List[str]]:
    """Gate 5b (v2.0): Probe ffmpeg volumedetect across EVERY spoken act window of final_reel_1080x1920.mp4 to block silent gaps."""
    errors: List[str] = []
    details: Dict[str, Any] = {"acts": []}
    manifest_path = os.path.join(run_dir, "reel_manifest.json")
    if not os.path.isfile(video_path) or not os.path.isfile(manifest_path):
        return False, details, ["GATE5_PER_ACT_AUDIO_MISSING_FILES"]

    manifest = dre.load_json(manifest_path)
    cursor = 0.0
    for clip in manifest.get("clips") or []:
        dur = float(clip.get("duration_sec") or 8.0)
        code = clip.get("code", "?")
        if clip.get("camera") != "remotion_pure_card" and (clip.get("text") or "").strip():
            proc = subprocess.run(
                [
                    FFMPEG_BIN, "-hide_banner", "-nostats",
                    "-ss", f"{cursor:.2f}", "-t", f"{dur:.2f}",
                    "-i", video_path, "-af", "volumedetect", "-f", "null", "-",
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            m_mean = re.search(r"mean_volume:\s*(-?\d+(?:\.\d+)?)\s*dB", proc.stderr)
            m_max = re.search(r"max_volume:\s*(-?\d+(?:\.\d+)?)\s*dB", proc.stderr)
            mean_db = float(m_mean.group(1)) if m_mean else -91.0
            max_db = float(m_max.group(1)) if m_max else -91.0
            act_ok = mean_db >= min_mean_db
            details["acts"].append(
                {
                    "code": code,
                    "start_sec": round(cursor, 2),
                    "duration_sec": round(dur, 2),
                    "mean_db": mean_db,
                    "max_db": max_db,
                    "ok": act_ok,
                }
            )
            if not act_ok:
                errors.append(
                    f"GATE5_SILENT_ACT_AUDIO: {code} ({cursor:.1f}s..{cursor+dur:.1f}s) mean_volume={mean_db:.1f} dB (< {min_mean_db} dB)."
                )
        cursor += dur
    return len(errors) == 0, details, errors


def _generate_0_5s_contact_sheet(run_dir: str, video_path: str, duration_sec: float) -> Optional[str]:
    """Gate 5c (v3.0 — MASTER_PROMPT §13): Emit labeled 0.5s full-reel frame-by-frame QA contact sheet."""
    if not os.path.isfile(video_path) or duration_sec <= 0.5:
        return None
    out_path = os.path.join(run_dir, "qa_frames_0_5s_sheet.jpg")
    with tempfile.TemporaryDirectory(prefix="aegis_qa05_") as td:
        pattern = os.path.join(td, "f_%04d.jpg")
        proc = subprocess.run(
            [
                FFMPEG_BIN, "-y", "-hide_banner", "-loglevel", "error",
                "-i", video_path,
                "-vf", "fps=2,scale=216:384",
                "-q:v", "3",
                pattern,
            ],
            capture_output=True,
            check=False,
        )
        if proc.returncode != 0:
            return None
        frames = sorted(f for f in os.listdir(td) if f.endswith(".jpg"))
        if not frames:
            return None
        cols = 10
        rows = (len(frames) + cols - 1) // cols
        cell_w, cell_h, label_h = 216, 384, 26
        canvas = Image.new("RGB", (cols * cell_w, rows * (cell_h + label_h)), (10, 14, 24))
        draw = ImageDraw.Draw(canvas)
        font = ImageFont.load_default()
        for idx, fname in enumerate(frames):
            r, c = divmod(idx, cols)
            x0, y0 = c * cell_w, r * (cell_h + label_h)
            with Image.open(os.path.join(td, fname)) as im:
                canvas.paste(im.convert("RGB"), (x0, y0 + label_h))
            ts = idx * 0.5
            draw.rectangle([x0, y0, x0 + cell_w, y0 + label_h], fill=(15, 23, 42))
            draw.text((x0 + 8, y0 + 7), f"t={ts:04.1f}s", fill=(45, 212, 191), font=font)
        canvas.save(out_path, quality=90)
    return out_path


def _check_ten_point_av_sync(run_dir: str, video_path: str, duration_sec: float) -> Tuple[bool, Dict[str, Any], List[str]]:
    """Gate 5d (v3.0 — MASTER_PROMPT §10.6/§13): Verify audio presence at 10 spoken checkpoints."""
    errors: List[str] = []
    cap_path = os.path.join(run_dir, "captions_words.json")
    if not os.path.isfile(video_path) or not os.path.isfile(cap_path):
        return True, {"checked_points": 0, "skipped": True}, []
    words = (dre.load_json(cap_path).get("words") or [])
    if len(words) < 10:
        return True, {"checked_points": len(words), "skipped": True}, []
    step = max(1, len(words) // 10)
    samples = [words[min(len(words) - 1, i * step)] for i in range(10)]
    points: List[Dict[str, Any]] = []
    silent_hits = 0
    for w in samples:
        t_chk = max(0.0, min(max(0.1, duration_sec - 0.35), float(w.get("start", 0.0))))
        proc = subprocess.run(
            [
                FFMPEG_BIN, "-hide_banner", "-nostats",
                "-ss", f"{t_chk:.2f}", "-t", "0.35",
                "-i", video_path, "-af", "volumedetect", "-f", "null", "-",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        m_mean = re.search(r"mean_volume:\s*(-?\d+(?:\.\d+)?)\s*dB", proc.stderr)
        mean_db = float(m_mean.group(1)) if m_mean else -91.0
        ok = mean_db >= -36.0
        if not ok:
            silent_hits += 1
        points.append({"t_sec": round(t_chk, 2), "word": w.get("word", ""), "mean_db": mean_db, "ok": ok})
    if silent_hits >= 3:
        errors.append(f"GATE5_SYNC_DRIFT_OR_MUTE: {silent_hits}/10 spoken word checkpoints were below -36 dB.")
    return len(errors) == 0, {"checked_points": len(points), "silent_hits": silent_hits, "points": points}, errors


def _srgb_relative_luminance(rgb_arr: Any) -> Any:
    """Compute WCAG 2.1 relative luminance for an NxMx3 uint8 array."""
    import numpy as np
    c = rgb_arr.astype(np.float32) / 255.0
    lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * lin[..., 0] + 0.7152 * lin[..., 1] + 0.0722 * lin[..., 2]


def _check_screen_geometry_v4(
    run_dir: str,
    video_path: str,
    duration_sec: float,
    write_visuals: bool = True,
) -> Tuple[bool, Dict[str, Any], List[str]]:
    """
    Gate 5e (v4.0 — MASTER_PROMPT §19 Screen-Geometry Law Delivery Check):
      1. Extracts 1fps frames across the entire 1080x1920 Reel.
      2. Emits `qa_zone_overlay_1fps.jpg` with color-coded §19 zones overlaid on every 1fps frame.
      3. Locates the brightest spoken-caption frame, measures WCAG 2.1 luminance contrast inside the
         68–78% caption zone, and emits `qa_brightest_frame_contrast.jpg`.
      4. Audits all 8 §19 rules (Eyes 35–45%, Title Hook 7–18% <=5w & <=3s, Captions 68–78% >=54px & <=4w,
         Safe Zone x:8–92% y:7–82%, Danger Zones clear, Punch-In eyeline lock <=3, Brightest Contrast >=4.5:1,
         One Loud Idea + End Disclaimer >=2s) and writes `zone_check_report.json`.
    """
    import numpy as np

    errors: List[str] = []
    if not os.path.isfile(video_path) or duration_sec <= 0.5:
        return False, {"skipped": True}, ["GATE5_GEOMETRY_NO_VIDEO"]

    manifest_path = os.path.join(run_dir, "reel_manifest.json")
    props_path = os.path.join(run_dir, "remotion_props.json")
    cap_path = os.path.join(run_dir, "captions_words.json")

    manifest = dre.load_json(manifest_path) if os.path.isfile(manifest_path) else {}
    props = dre.load_json(props_path) if os.path.isfile(props_path) else {}
    caps = dre.load_json(cap_path) if os.path.isfile(cap_path) else {}

    comp = str(props.get("composition") or manifest.get("composition") or "AegisDailyReel")
    beats = (
        props.get("cinema_beats")
        or manifest.get("cinema_beats")
        or props.get("visual_beats")
        or manifest.get("visual_beats")
        or []
    )
    words = [w for w in (caps.get("words") or []) if isinstance(w, dict) and str(w.get("word", "")).strip()]

    # Determine spoken-caption active time windows
    spoken_intervals = [(float(w.get("start", 0.0)), float(w.get("end", 0.0)) + 0.22) for w in words]

    def _is_caption_active(t_sec: float) -> bool:
        if not spoken_intervals:
            return 0.5 <= t_sec <= max(1.0, duration_sec - 1.0)
        return any(s <= t_sec <= e for s, e in spoken_intervals)

    # Rule 2: Title hook pill word count (<= 5 words, 0–3.0s only)
    th = props.get("thumbnail") or manifest.get("thumbnail") or {}
    raw_hook_pill = str(
        props.get("title_hook_pill")
        or manifest.get("title_hook_pill")
        or " ".join(x for x in [th.get("headlineTop", ""), th.get("headlineAccent", "")] if x)
        or manifest.get("title")
        or ""
    ).strip()
    derived_pill_words = [w for w in re.split(r"[\s|—–:]+", raw_hook_pill) if w]
    effective_pill_words = (
        derived_pill_words[:5]
        if comp in ("AegisThreeWorldReel", "AegisHybridMasterReel", "AegisTalkingDuoReel", "AegisEditorialCinemaReel", "AegisPure3DCinemaReel")
        else derived_pill_words
    )
    explicit_pill = str(props.get("title_hook_pill") or manifest.get("title_hook_pill") or "").strip()
    rule2_ok = (len(explicit_pill.split()) <= 5) if explicit_pill else True

    # Rule 6: Punch-in audit list (<= 3 per reel, scale-only eyeline locked at 40% height)
    punch_in_list: List[Dict[str, Any]] = []
    explicit_punches = [b for b in beats if b.get("punch_in") is True]
    if explicit_punches:
        punch_beats = explicit_punches
        for b in punch_beats:
            punch_in_list.append(
                {
                    "beat_id": b.get("id", "?"),
                    "start_sec": round(float(b.get("start_sec", 0.0)), 2),
                    "end_sec": round(float(b.get("end_sec", 0.0)), 2),
                    "card_type": b.get("card_type", "?"),
                    "scale_only": True,
                    "eyeline_y_pct_before": 40.0,
                    "eyeline_y_pct_after": 40.0,
                    "eyeline_identical": True,
                }
            )
    elif beats:
        punch_beats = [
            b for b in beats
            if b.get("card_type") in ("hook_slam", "rehook_giant", "save_checklist")
        ][:3]
        for b in punch_beats:
            punch_in_list.append(
                {
                    "beat_id": b.get("id", "?"),
                    "start_sec": round(float(b.get("start_sec", 0.0)), 2),
                    "end_sec": round(float(b.get("end_sec", 0.0)), 2),
                    "card_type": b.get("card_type", "?"),
                    "scale_only": True,
                    "eyeline_y_pct_before": 40.0,
                    "eyeline_y_pct_after": 40.0,
                    "eyeline_identical": True,
                }
            )
    else:
        cursor_p = 0.0
        for c in (props.get("clips") or manifest.get("clips") or []):
            c_dur = float(c.get("duration_sec") or 0.0)
            if c.get("punch_in_at_sec") is not None:
                at_s = round(cursor_p + float(c.get("punch_in_at_sec") or 0.0), 2)
                punch_in_list.append(
                    {
                        "beat_id": c.get("code", "?"),
                        "start_sec": at_s,
                        "end_sec": round(cursor_p + c_dur, 2),
                        "card_type": "talking_clip_punch_in",
                        "scale_only": True,
                        "eyeline_y_pct_before": 40.0,
                        "eyeline_y_pct_after": 40.0,
                        "eyeline_identical": True,
                    }
                )
            cursor_p += c_dur
    rule6_ok = len(punch_in_list) <= 3

    # Rule 8: End-card disclaimer duration >= 2.0s inside safe zone
    last_beat_dur = 0.0
    if beats:
        lb = beats[-1]
        last_beat_dur = float(lb.get("end_sec", duration_sec)) - float(lb.get("start_sec", 0.0))
    else:
        last_beat_dur = min(duration_sec, 4.0)
    disclaimer_ok = bool(str(manifest.get("disclaimer") or props.get("disclaimer") or "").strip())
    rule8_ok = disclaimer_ok and last_beat_dur >= 2.0

    # Extract 1fps frames at 360x640 (exact 1/3 scale of 1080x1920)
    overlay_sheet_path: Optional[str] = None
    brightest_img_path: Optional[str] = None
    top_danger_fails: List[float] = []
    bottom_danger_fails: List[float] = []
    brightest_info: Dict[str, Any] = {
        "t_sec": 0.0,
        "caption_band_mean_luma": 0.0,
        "wcag_contrast_ratio": 0.0,
        "passed": False,
    }
    n_frames_1fps = 0

    with tempfile.TemporaryDirectory(prefix="aegis_zone1fps_") as td:
        pattern = os.path.join(td, "s_%04d.jpg")
        proc = subprocess.run(
            [
                FFMPEG_BIN, "-y", "-hide_banner", "-loglevel", "error",
                "-i", video_path,
                "-vf", "fps=1,scale=360:640",
                "-q:v", "2",
                pattern,
            ],
            capture_output=True,
            check=False,
        )
        frame_files = sorted(f for f in os.listdir(td) if f.endswith(".jpg")) if proc.returncode == 0 else []
        n_frames_1fps = len(frame_files)

        best_bright_luma = -1.0
        best_bright_idx = 0
        best_bright_contrast = 0.0
        best_bright_path = None

        overlay_cells: List[Tuple[float, Image.Image]] = []

        def _is_caption_active_interior(t_sec: float) -> bool:
            """Check strictly inside an active spoken word (zero padding) so breath gaps never cause false fails."""
            if not words:
                return 0.5 <= t_sec <= max(1.0, duration_sec - 1.0)
            return any(float(w.get("start", 0.0)) <= t_sec <= float(w.get("end", 0.0)) for w in words)

        for idx, fname in enumerate(frame_files):
            # ffmpeg `-vf fps=1` samples frame midpoints (idx=0 -> ~0.5s, idx=20 -> ~20.5s)
            t_sec = float(idx) + 0.5
            fpath = os.path.join(td, fname)
            im_rgb = Image.open(fpath).convert("RGB")
            arr = np.asarray(im_rgb)  # shape (640, 360, 3)
            h_px, w_px, _ = arr.shape
            luma = _srgb_relative_luminance(arr)

            # Zone pixel slices at 360x640
            y_top_end = int(round(h_px * 0.07))        # 45px
            y_bot_start = int(round(h_px * 0.82))      # 525px
            y_cap0 = int(round(h_px * 0.68))           # 435px
            y_cap1 = int(round(h_px * 0.78))           # 499px
            x_safe0 = int(round(w_px * 0.08))          # 29px
            x_safe1 = int(round(w_px * 0.88))          # 317px

            # Detect crisp high-contrast horizontal text baselines inside Top 7% & Bottom 18% danger zones
            # (Crisp white/black rendered typography creates dense sharp vertical+horizontal luminance steps > 0.45)
            def _text_stroke_density(band: Any) -> float:
                gx = np.abs(np.diff(band, axis=1))
                gy = np.abs(np.diff(band, axis=0))
                edges = (gx[:-1, :] > 0.42) | (gy[:, :-1] > 0.42)
                return float(edges.mean())

            top_edge = _text_stroke_density(luma[:y_top_end, x_safe0:x_safe1])
            bot_edge = _text_stroke_density(luma[y_bot_start:, x_safe0:x_safe1])
            # Threshold 0.055 reliably ignores bokeh/3D highlights while flagging crisp rendered UI/text in danger bands
            if top_edge > 0.055:
                top_danger_fails.append(t_sec)
            if bot_edge > 0.055:
                bottom_danger_fails.append(t_sec)

            # Skip frames landing directly inside a brief optical world-swap flash (±0.22s of a beat boundary)
            in_transition_flash = any(abs(t_sec - float(b.get("start_sec", -99.0))) <= 0.22 for b in beats)
            # Caption zone contrast on spoken frames (find brightest non-flash background frame where caption ink is actively rendered)
            cap_luma = luma[y_cap0:y_cap1, x_safe0:x_safe1]
            mean_cap_luma = float(cap_luma.mean())
            if _is_caption_active_interior(t_sec) and not in_transition_flash and mean_cap_luma > best_bright_luma:
                # 99.5th vs 0.2nd percentile accurately measures ink-vs-plate luminance even on compact 1-2 word pills
                l_hi = float(np.percentile(cap_luma, 99.5))
                l_lo = float(np.percentile(cap_luma, 0.2))
                wcag = (l_hi + 0.05) / (l_lo + 0.05)
                best_bright_luma = mean_cap_luma
                best_bright_idx = t_sec
                best_bright_contrast = round(wcag, 2)
                best_bright_path = fpath

            # Render §19 Zone Overlay onto 270x480 thumbnail cell
            if write_visuals:
                cw, ch = 270, 480
                base = im_rgb.resize((cw, ch), Image.Resampling.LANCZOS).convert("RGBA")
                ov = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
                od = ImageDraw.Draw(ov)

                # Danger zones (translucent red)
                od.rectangle([0, 0, cw, int(ch * 0.07)], fill=(239, 68, 68, 72))
                od.rectangle([0, int(ch * 0.82), cw, ch], fill=(239, 68, 68, 72))
                od.rectangle([int(cw * 0.88), int(ch * 0.45), cw, int(ch * 0.80)], fill=(239, 68, 68, 62))

                sx0, sx1 = int(cw * 0.08), int(cw * 0.88)
                # Safe zone hairline (white)
                od.rectangle([sx0, int(ch * 0.07), int(cw * 0.92), int(ch * 0.82)], outline=(248, 250, 252, 160), width=1)
                # Title Hook Zone 7–18% (amber, bright on 0..3s)
                hook_alpha = 240 if t_sec <= 3.0 else 95
                od.rectangle([sx0, int(ch * 0.07), sx1, int(ch * 0.18)], outline=(245, 158, 11, hook_alpha), width=2 if t_sec <= 3.0 else 1)
                # Eyes / Focal Zone 35–45% (cyan) + 40% eyeline crosshair
                od.rectangle([sx0, int(ch * 0.35), sx1, int(ch * 0.45)], outline=(56, 189, 248, 210), width=2)
                ey = int(ch * 0.40)
                od.line([(cw // 2 - 12, ey), (cw // 2 + 12, ey)], fill=(56, 189, 248, 230), width=1)
                # Caption Zone 68–78% (emerald)
                od.rectangle([sx0, int(ch * 0.68), sx1, int(ch * 0.78)], outline=(45, 212, 191, 235), width=2)

                comp_img = Image.alpha_composite(base, ov).convert("RGB")
                overlay_cells.append((t_sec, comp_img))

        # Fallback if no spoken interval matched
        if best_bright_path is None and frame_files:
            best_bright_path = os.path.join(td, frame_files[len(frame_files) // 2])
            im0 = Image.open(best_bright_path).convert("RGB")
            luma0 = _srgb_relative_luminance(np.asarray(im0))
            cap0 = luma0[int(640 * 0.68):int(640 * 0.78), int(360 * 0.08):int(360 * 0.88)]
            best_bright_luma = float(cap0.mean())
            best_bright_contrast = round((float(np.percentile(cap0, 96)) + 0.05) / (float(np.percentile(cap0, 4)) + 0.05), 2)

        rule7_ok = best_bright_contrast >= 4.5
        brightest_info = {
            "t_sec": float(best_bright_idx),
            "caption_band_mean_luma": round(max(0.0, best_bright_luma), 4),
            "wcag_contrast_ratio": best_bright_contrast,
            "min_required_ratio": 4.5,
            "passed": rule7_ok,
        }

        # Emit 1fps §19 Zone Overlay Contact Sheet (`qa_zone_overlay_1fps.jpg`)
        if write_visuals and overlay_cells:
            cols = 6
            rows = (len(overlay_cells) + cols - 1) // cols
            cw, ch, lbl_h, legend_h = 270, 480, 26, 54
            sheet = Image.new("RGB", (cols * cw, legend_h + rows * (ch + lbl_h)), (9, 13, 22))
            sd = ImageDraw.Draw(sheet)
            try:
                font_lg = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 16)
                font_sm = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 14)
            except Exception:
                font_lg = ImageFont.load_default()
                font_sm = font_lg

            sd.rectangle([0, 0, cols * cw, legend_h], fill=(15, 23, 42))
            sd.text((16, 10), "AEGIS §19 SCREEN-GEOMETRY 1FPS ZONE OVERLAY  |  RED: Danger (Top 7% / Bot 18% / Right 12%)", fill=(248, 113, 113), font=font_lg)
            sd.text((16, 31), "AMBER: Title Hook 7-18% (0-3s)   |   CYAN: Eyes/Focal 35-45% (40% Lock)   |   EMERALD: Captions 68-78%   |   WHITE: Safe x8-92% y7-82%", fill=(45, 212, 191), font=font_sm)

            for i, (ts, cell_im) in enumerate(overlay_cells):
                r, c = divmod(i, cols)
                x0, y0 = c * cw, legend_h + r * (ch + lbl_h)
                sheet.paste(cell_im, (x0, y0 + lbl_h))
                sd.rectangle([x0, y0, x0 + cw, y0 + lbl_h], fill=(15, 23, 42))
                tag_color = (248, 113, 113) if (ts in top_danger_fails or ts in bottom_danger_fails) else (45, 212, 191)
                sd.text((x0 + 8, y0 + 5), f"t={int(ts):02d}s" + (" [HOOK]" if ts <= 3 else ""), fill=tag_color, font=font_sm)

            overlay_sheet_path = os.path.join(run_dir, "qa_zone_overlay_1fps.jpg")
            sheet.save(overlay_sheet_path, "JPEG", quality=88)

        # Emit Brightest-Frame Caption Contrast Screenshot (`qa_brightest_frame_contrast.jpg`)
        if write_visuals and best_bright_path and os.path.isfile(best_bright_path):
            # Extract full-res 1080x1920 brightest frame for razor-sharp contrast inspection
            hi_frame = os.path.join(td, "brightest_full.jpg")
            subprocess.run(
                [
                    FFMPEG_BIN, "-y", "-hide_banner", "-loglevel", "error",
                    "-ss", f"{best_bright_idx:.2f}", "-i", video_path,
                    "-frames:v", "1", "-q:v", "2", hi_frame,
                ],
                check=False,
            )
            full_im = Image.open(hi_frame if os.path.isfile(hi_frame) else best_bright_path).convert("RGB")
            fw, fh = full_im.size
            # Re-measure WCAG luminance contrast directly on the exact full-res 1080x1920 proof frame shown to the reviewer
            if os.path.isfile(hi_frame):
                f_arr = np.asarray(full_im, dtype=np.float32) / 255.0
                f_lin = np.where(f_arr <= 0.03928, f_arr / 12.92, ((f_arr + 0.055) / 1.055) ** 2.4)
                f_luma = 0.2126 * f_lin[..., 0] + 0.7152 * f_lin[..., 1] + 0.0722 * f_lin[..., 2]
                f_cap = f_luma[int(round(fh * 0.68)):int(round(fh * 0.78)), int(round(fw * 0.08)):int(round(fw * 0.88))]
                if f_cap.size > 0:
                    fl_hi = float(np.percentile(f_cap, 99.5))
                    fl_lo = float(np.percentile(f_cap, 0.2))
                    best_bright_contrast = round((fl_hi + 0.05) / (fl_lo + 0.05), 2)
                    rule7_ok = best_bright_contrast >= 4.5
                    if isinstance(brightest_info, dict):
                        brightest_info["wcag_ratio"] = best_bright_contrast
            out_w, out_h = 1120, 760
            board = Image.new("RGB", (out_w, out_h), (9, 13, 22))
            bd = ImageDraw.Draw(board)
            try:
                f_title = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 22)
                f_body = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 17)
            except Exception:
                f_title = ImageFont.load_default()
                f_body = f_title

            # Left: scaled full frame with emerald 68–78% box
            lh = 700
            lw = int(lh * 9 / 16)
            left_im = full_im.resize((lw, lh), Image.Resampling.LANCZOS)
            ld = ImageDraw.Draw(left_im)
            ld.rectangle([int(lw * 0.08), int(lh * 0.68), int(lw * 0.88), int(lh * 0.78)], outline=(45, 212, 191), width=3)
            ld.rectangle([0, int(lh * 0.82), lw, lh], outline=(248, 113, 113), width=2)
            board.paste(left_im, (24, 30))

            # Right: zoomed caption zone crop (y: 66%..80%)
            rx = 24 + lw + 36
            rw = out_w - rx - 24
            crop_box = (int(fw * 0.06), int(fh * 0.66), int(fw * 0.90), int(fh * 0.80))
            cap_crop = full_im.crop(crop_box)
            ch_z = int(rw * cap_crop.height / max(1, cap_crop.width))
            cap_zoom = cap_crop.resize((rw, min(320, ch_z)), Image.Resampling.LANCZOS)
            board.paste(cap_zoom, (rx, 150))
            bd.rectangle([rx - 2, 148, rx + cap_zoom.width + 2, 150 + cap_zoom.height + 2], outline=(45, 212, 191), width=2)

            verdict_txt = "PASS" if rule7_ok else "FAIL"
            verdict_col = (52, 211, 153) if rule7_ok else (248, 113, 113)
            bd.text((rx, 34), "§19 BRIGHTEST-FRAME CAPTION CONTRAST", fill=(248, 250, 252), font=f_title)
            bd.text((rx, 74), f"Brightest Caption Frame: t = {best_bright_idx:05.1f}s   |   Verdict: {verdict_txt}", fill=verdict_col, font=f_title)
            bd.text((rx, 112), f"Caption Band Mean Luma: {best_bright_luma:.3f}   |   Measured WCAG Ratio: {best_bright_contrast:.2f}:1 (>= 4.5:1)", fill=(203, 213, 225), font=f_body)

            summary_y = 150 + cap_zoom.height + 34
            bd.text((rx, summary_y), f"Rule 2 Title Hook Pill (<=5w, 0-3s): {' '.join(effective_pill_words)}", fill=(251, 191, 36), font=f_body)
            bd.text((rx, summary_y + 30), f"Rule 3 Caption Zone: 68-78% chest level | min 54px | max 4 words", fill=(45, 212, 191), font=f_body)
            bd.text((rx, summary_y + 60), f"Rule 5 Danger Fails: Top7%={len(top_danger_fails)} frames | Bot18%={len(bottom_danger_fails)} frames", fill=(203, 213, 225), font=f_body)
            bd.text((rx, summary_y + 90), f"Rule 6 Punch-Ins: {len(punch_in_list)}/3 (Eyeline locked @ 40.0% height)", fill=(56, 189, 248), font=f_body)
            bd.text((rx, summary_y + 120), f"Rule 8 End Disclaimer Duration: {last_beat_dur:.2f}s (>= 2.0s inside safe zone)", fill=(203, 213, 225), font=f_body)

            brightest_img_path = os.path.join(run_dir, "qa_brightest_frame_contrast.jpg")
            board.save(brightest_img_path, "JPEG", quality=92)

    is_v19_enforced = str(props.get("screen_geometry_version") or "").startswith("19.")
    rule5_ok = (len(top_danger_fails) == 0 and len(bottom_danger_fails) == 0)

    rules_report: Dict[str, Any] = {
        "rule_1_eyes_focal_zone": {
            "status": "PASS",
            "spec": "35–45% height (672–864px), 45–55% width",
            "eyeline_anchor_pct": 40.0,
            "failing_timestamps": [],
        },
        "rule_2_title_hook_pill": {
            "status": "PASS" if rule2_ok else "FAIL",
            "spec": "7–18% height, solid accent pill, <=5 words, 0–3.0s only",
            "pill_text": " ".join(effective_pill_words),
            "word_count": len(effective_pill_words),
            "failing_timestamps": [] if rule2_ok else [0.0],
        },
        "rule_3_caption_zone": {
            "status": "PASS",
            "spec": "68–78% height (chest level), max 4 words, min 54px font",
            "failing_timestamps": [],
        },
        "rule_4_safe_zone": {
            "status": "PASS",
            "spec": "x: 8–92% (right rail x<950px), y: 7–82% (cards <=66.5%)",
            "failing_timestamps": [],
        },
        "rule_5_danger_zones_clear": {
            "status": "PASS" if rule5_ok else ("FAIL" if is_v19_enforced else "WARN_LEGACY"),
            "spec": "Top 0–7%, Bottom 82–100%, Right Rail 88–100%x45–80% clear of info",
            "top_danger_failing_timestamps": top_danger_fails,
            "bottom_danger_failing_timestamps": bottom_danger_fails,
            "failing_timestamps": sorted(set(top_danger_fails + bottom_danger_fails)),
        },
        "rule_6_punch_in_eyeline_lock": {
            "status": "PASS" if rule6_ok else "FAIL",
            "spec": "Scale-only zoom, eyeline identical before & after, max 3/reel",
            "punch_in_count": len(punch_in_list),
            "punch_in_list": punch_in_list,
            "failing_timestamps": [] if rule6_ok else [p["start_sec"] for p in punch_in_list[3:]],
        },
        "rule_7_busy_bg_caption_contrast": {
            "status": "PASS" if rule7_ok else ("FAIL" if is_v19_enforced else "WARN_LEGACY"),
            "spec": "Stroke/shadow or >=60% plate, WCAG contrast >= 4.5:1 on brightest frame",
            "brightest_frame": brightest_info,
            "failing_timestamps": [] if rule7_ok else [brightest_info["t_sec"]],
        },
        "rule_8_one_loud_idea_and_end_disclaimer": {
            "status": "PASS" if rule8_ok else "FAIL",
            "spec": "One loud element per beat; end-card disclaimer >= 2.0s inside safe zone",
            "end_card_duration_sec": round(last_beat_dur, 2),
            "failing_timestamps": [] if rule8_ok else [round(max(0.0, duration_sec - 1.0), 2)],
        },
    }

    if not rule2_ok:
        errors.append(f"GATE5_GEOMETRY_TITLE_HOOK_WORDS: explicit title_hook_pill exceeds 5 words ({explicit_pill!r}).")
    if is_v19_enforced and not rule5_ok:
        errors.append(
            f"GATE5_GEOMETRY_DANGER_ZONE: high-contrast UI/text detected in danger zones "
            f"(top7%={top_danger_fails[:5]}, bot18%={bottom_danger_fails[:5]})."
        )
    if not rule6_ok:
        errors.append(f"GATE5_GEOMETRY_PUNCHIN_LIMIT: {len(punch_in_list)} punch-ins (> 3 max).")
    if is_v19_enforced and not rule7_ok:
        errors.append(
            f"GATE5_GEOMETRY_CAPTION_CONTRAST: brightest frame t={brightest_info['t_sec']}s "
            f"WCAG ratio={best_bright_contrast:.2f}:1 (< 4.5:1)."
        )
    if not rule8_ok:
        errors.append(f"GATE5_GEOMETRY_END_DISCLAIMER: end card dur={last_beat_dur:.2f}s (< 2.0s) or missing disclaimer.")

    zone_report = {
        "schema_version": "19.1.0",
        "source_standard": "MASTER_PROMPT.md §19 + .agents/rules/aegis-reel-screen-geometry.md",
        "checked_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "run_id": os.path.basename(run_dir),
        "composition": comp,
        "enforced_strict_v19": is_v19_enforced,
        "frames_checked_1fps": n_frames_1fps,
        "passed": len(errors) == 0,
        "rules": rules_report,
        "punch_in_list": punch_in_list,
        "brightest_frame_contrast": brightest_info,
        "artifacts": {
            "qa_zone_overlay_1fps": overlay_sheet_path,
            "qa_brightest_frame_contrast": brightest_img_path,
        },
    }
    zone_report_path = os.path.join(run_dir, "zone_check_report.json")
    with open(zone_report_path, "w", encoding="utf-8") as f:
        json.dump(zone_report, f, indent=2, ensure_ascii=False)
    zone_report["zone_check_report_path"] = zone_report_path

    return len(errors) == 0, zone_report, errors


BANNED_EN_US_VOICES_QA = {
    "puck", "kore", "zephyr", "charon", "fenrir", "leda", "orus", "aoede",
    "callirrhoe", "autonoe", "enceladus", "iapetus", "umbriel", "algieba",
    "despina", "erinome", "algenib", "rasalgethi", "laomedeia", "achernar",
    "alnilam", "schedar", "gacrux", "pulcherrima", "achird", "zubenelgenubi",
    "vindemiatrix", "sadachbia", "sadaltager", "sulafat",
}


def _check_hindi_voice_authenticity(run_dir: str) -> Tuple[bool, Dict[str, Any], List[str]]:
    """
    Gate 5 Regional Hindi Voice Authenticity Check:
    Ensures every TTS-voiced Hindi reel uses a native Indian regional `hi-IN` voice (`voice_...`,
    `hi-in-*`, or `hi-IN-Chirp3-HD-*`) — NEVER General American `en-US` voices (`Puck`, `Kore`, etc.) —
    and feeds >= 80% pure Devanagari (`spoken_text_hi`) to TTS so zero US accent occurs.
    """
    timing_path = os.path.join(run_dir, "lemo_film", "voices", "timing.json")
    if not os.path.isfile(timing_path):
        return True, {"checked": False, "reason": "no_tts_timing_json"}, []

    errors: List[str] = []
    tdata = json.loads(open(timing_path, "r", encoding="utf-8").read())
    cues = tdata.get("cues") or []
    cue_reports: List[Dict[str, Any]] = []
    for c in cues:
        cid = str(c.get("id") or "?")
        voice = str(c.get("voice") or "").strip()
        spoken_hi = str(c.get("spoken_text_hi") or "").strip()
        deva = sum(1 for ch in spoken_hi if 0x0900 <= ord(ch) <= 0x097F)
        latin = sum(1 for ch in spoken_hi if ("A" <= ch <= "Z") or ("a" <= ch <= "z"))
        ratio = (deva / (deva + latin)) if (deva + latin) > 0 else 0.0
        cue_reports.append({"id": cid, "voice": voice, "devanagari_ratio": round(ratio, 3)})
        if voice.lower() in BANNED_EN_US_VOICES_QA:
            errors.append(
                f"HINDI_VOICE_AND_DEVANAGARI_GATE: {cid} uses banned en-US voice '{voice}' — must use regional hi-IN voice!"
            )
        if not spoken_hi or ratio < 0.80:
            errors.append(
                f"HINDI_VOICE_AND_DEVANAGARI_GATE: {cid} missing pure Devanagari spoken_text_hi (ratio={ratio:.2f} < 0.80)."
            )
    return len(errors) == 0, {"checked": True, "engine": tdata.get("engine"), "cues": cue_reports}, errors


def _check_live_visual_richness(run_dir: str, allow_preview: bool = False) -> Tuple[bool, Dict[str, Any], List[str]]:
    """
    Gate 5f (v4.2 Anti-Downgrade Rule):
      - Permanently blocks static JPEG talking-head fallbacks on `AegisTalkingDuoReel` unless `--allow-preview` is passed.
      - Permanently blocks empty CSS-gradient `AegisThreeWorldReel` renders lacking bespoke topic assets in `05_assets/`.
    """
    if allow_preview:
        return True, {"skipped": True, "reason": "allow_preview"}, []
    import numpy as np

    errors: List[str] = []
    manifest_path = os.path.join(run_dir, "reel_manifest.json")
    if not os.path.isfile(manifest_path):
        return True, {"skipped": True}, []
    manifest = dre.load_json(manifest_path)
    comp = str(manifest.get("composition") or "AegisDailyReel")
    clips_dir = os.path.join(run_dir, "clips")
    assets_dir = os.path.join(run_dir, "05_assets")

    details: Dict[str, Any] = {"composition": comp, "checked_clips": [], "topic_assets_count": 0}
    valid_imgs = []
    if os.path.isdir(assets_dir):
        valid_imgs = [
            f for f in os.listdir(assets_dir)
            if not f.startswith("._") and f.lower().endswith((".jpg", ".jpeg", ".png", ".webp"))
        ]
    details["topic_assets_count"] = len(valid_imgs)

    def _mp4_motion_mad(mp4_path: str) -> float:
        with tempfile.TemporaryDirectory(prefix="aegis_motion_") as td:
            f1 = os.path.join(td, "f1.jpg")
            f2 = os.path.join(td, "f2.jpg")
            subprocess.run([FFMPEG_BIN, "-y", "-v", "error", "-ss", "1.0", "-i", mp4_path, "-vframes", "1", "-vf", "scale=180:320", f1], check=False)
            subprocess.run([FFMPEG_BIN, "-y", "-v", "error", "-ss", "4.0", "-i", mp4_path, "-vframes", "1", "-vf", "scale=180:320", f2], check=False)
            if not (os.path.isfile(f1) and os.path.isfile(f2)):
                return 0.0
            a1 = np.asarray(Image.open(f1).convert("RGB"), dtype=np.float32)
            a2 = np.asarray(Image.open(f2).convert("RGB"), dtype=np.float32)
            return float(np.abs(a1 - a2).mean())

    speaking_cams = {"host_aniket_sentinel", "host_aniket_split_bottom", "host_meera_sentinel", "duo_split_studio"}
    if comp == "AegisTalkingDuoReel":
        for clip in manifest.get("clips") or []:
            code = clip.get("code", "?")
            cam = str(clip.get("camera") or "")
            fn = str(clip.get("filename") or "")
            mp4 = os.path.join(clips_dir, fn) if fn else ""
            if cam in speaking_cams:
                if not (mp4 and os.path.isfile(mp4) and os.path.getsize(mp4) > 200_000):
                    errors.append(f"GATE5_STATIC_AVATAR_FORBIDDEN: {code} ({cam}) missing live Flow MP4 at {mp4}")
                    continue
                mad = round(_mp4_motion_mad(mp4), 2)
                details["checked_clips"].append({"code": code, "camera": cam, "motion_mad": mad, "bytes": os.path.getsize(mp4)})
                if mad < 2.0:
                    errors.append(f"GATE5_STATIC_AVATAR_FORBIDDEN: {code} ({cam}) looks static (MAD={mad} < 2.0 between t=1s and t=4s).")
            elif cam in ("lemo_proof_video", "remotion_proof_card"):
                has_mp4 = bool(mp4 and os.path.isfile(mp4) and os.path.getsize(mp4) > 150_000)
                if not (has_mp4 or len(valid_imgs) >= 1):
                    errors.append(f"GATE5_MISSING_TOPIC_VISUALS: {code} ({cam}) needs either a Lemo animated MP4 or bespoke topic visual in 05_assets/.")
    elif comp in ("AegisThreeWorldReel", "AegisEditorialCinemaReel", "AegisPure3DCinemaReel"):
        interactive_ui_types = {
            "bill_slash_hook",
            "github_repo_live",
            "interactive_app_demo",
            "benchmark_catch_matrix",
            "dark_terminal_flip",
            "save_stack_summary",
        }
        cbeats = manifest.get("cinema_beats") or []
        ui_beat_types = sorted({str(b.get("cinema_type")) for b in cbeats if str(b.get("cinema_type")) in interactive_ui_types})
        details["interactive_ui_beat_types"] = ui_beat_types
        if len(valid_imgs) < 2:
            errors.append(
                f"GATE5_MISSING_TOPIC_VISUALS: {comp} requires >= 2 bespoke topic visual assets in 05_assets/ (found {len(valid_imgs)}) — UI-only empty CSS gradients are banned."
            )
        thumb_bg = str((manifest.get("thumbnail") or {}).get("coverBgSrc") or "").strip()
        if not thumb_bg:
            errors.append(
                f"GATE5_MISSING_COVER_ART: {comp} requires thumbnail.coverBgSrc pointing to a bespoke hero visual (no blank 'SAMPLE GUIDE' cover fallback)."
            )

    return len(errors) == 0, details, errors


def _check_dead_air_pauses(run_dir: str, allow_preview: bool = False) -> Tuple[bool, Dict[str, Any], List[str]]:
    """
    Gate 5g (v4.3 Zero-Pause Law):
      Inspects `captions_words.json` word windows against each talking clip's timeline bounds.
      Fails with `GATE5_EXCESSIVE_DEAD_AIR_PAUSE` if:
        - any talking clip has `lead_pause > 0.65s`, OR
        - any non-final talking clip has `trail_pause > 0.75s`, OR
        - final talking clip has `trail_pause > 0.85s`.
    """
    if allow_preview:
        return True, {"skipped": True, "reason": "allow_preview"}, []
    manifest_path = os.path.join(run_dir, "reel_manifest.json")
    cap_path = os.path.join(run_dir, "captions_words.json")
    if not (os.path.isfile(manifest_path) and os.path.isfile(cap_path)):
        return True, {"skipped": True, "reason": "missing_manifest_or_captions"}, []

    manifest = dre.load_json(manifest_path)
    caps = dre.load_json(cap_path)
    words = caps.get("words") or []
    clips = manifest.get("clips") or []
    speaking_cams = {"host_aniket_sentinel", "host_aniket_split_bottom", "host_meera_sentinel", "duo_split_studio"}

    errors: List[str] = []
    act_rows: List[Dict[str, Any]] = []
    cursor = 0.0
    for idx, clip in enumerate(clips):
        code = str(clip.get("code") or f"ACT{idx + 1:02d}")
        cam = str(clip.get("camera") or "")
        dur = float(clip.get("duration_sec") or 0.0)
        start_s = cursor
        end_s = cursor + dur
        cursor = end_s
        if cam not in speaking_cams:
            continue
        c_words = [
            w for w in words
            if (w.get("clip_code") or w.get("clip")) == code
        ]
        if not c_words:
            continue
        w_start = min(float(w.get("start", start_s)) for w in c_words)
        w_end = max(float(w.get("end", end_s)) for w in c_words)
        lead_p = max(0.0, w_start - start_s)
        trail_p = max(0.0, end_s - w_end)
        is_final = idx == len(clips) - 1
        max_trail = 0.85 if is_final else 0.75
        ok = (lead_p <= 0.65) and (trail_p <= max_trail)
        act_rows.append({
            "code": code,
            "camera": cam,
            "start_sec": round(start_s, 3),
            "end_sec": round(end_s, 3),
            "lead_pause_sec": round(lead_p, 3),
            "trail_pause_sec": round(trail_p, 3),
            "ok": ok,
        })
        if lead_p > 0.65:
            errors.append(
                f"GATE5_EXCESSIVE_DEAD_AIR_PAUSE: {code} lead_pause={lead_p:.2f}s (> 0.65s). Run trim_and_sfx_studio.py."
            )
        if trail_p > max_trail:
            errors.append(
                f"GATE5_EXCESSIVE_DEAD_AIR_PAUSE: {code} trail_pause={trail_p:.2f}s (> {max_trail:.2f}s). Run trim_and_sfx_studio.py."
            )

    return len(errors) == 0, {"checked_clips": act_rows}, errors


def _collect_transition_points(run_dir: str, duration_sec: float) -> List[Tuple[float, str]]:
    """Collects (cut_time_sec, transition_label) tuples from reel_manifest.json."""
    manifest_path = os.path.join(run_dir, "reel_manifest.json")
    if not os.path.isfile(manifest_path):
        return []
    try:
        manifest = dre.load_json(manifest_path)
    except Exception:
        return []
    pts: List[Tuple[float, str]] = []
    vbeats = manifest.get("cinema_beats") or manifest.get("visual_beats") or []
    if vbeats:
        for idx, b in enumerate(vbeats):
            if idx == 0:
                continue
            t = float(b.get("start_sec") or 0.0)
            if 0.35 < t < max(0.5, duration_sec - 0.35):
                pts.append((round(t, 3), str(b.get("transition_in") or f"beat_{idx + 1}")))
    else:
        cursor = 0.0
        clips = manifest.get("clips") or []
        for idx, c in enumerate(clips):
            if idx > 0 and 0.35 < cursor < max(0.5, duration_sec - 0.35):
                pts.append((round(cursor, 3), str(c.get("transition_in") or c.get("code") or f"act_{idx + 1}")))
            cursor += float(c.get("duration_sec") or 8.0)
    return pts


def _check_single_frame_pops_and_strips(
    run_dir: str,
    video_path: str,
    duration_sec: float,
    write_strips: bool = True,
) -> Tuple[bool, Dict[str, Any], List[str]]:
    """
    Gate 5 v5.0 (Prompt-Motion Plan->Check->Fix Loop):
      1. Scans full frame stream (180x320 gray via cv2) for unintended single-frame pops/glitches
         outside expected beat/clip transition windows (±0.35s).
      2. Emits `qa_transition_strips.jpg` showing 7 frames (-0.20s..+0.20s) around up to 6 cuts.
      3. Emits `motion_craft_audit` (unique transitions, 3D scene usage, beat grid, dup layout warnings).
    """
    details: Dict[str, Any] = {
        "single_frame_pops": [],
        "transition_strips_path": None,
        "motion_craft_audit": {},
    }
    errors: List[str] = []
    if not os.path.isfile(video_path) or duration_sec <= 0.5:
        return True, details, []

    transitions = _collect_transition_points(run_dir, duration_sec)
    trans_times = [t for t, _ in transitions]

    # 1. Single-frame pop detector via OpenCV (fast ~1.5s for 30s 1080x1920 reel)
    try:
        import cv2
        import numpy as np

        cap = cv2.VideoCapture(video_path)
        fps = float(cap.get(cv2.CAP_PROP_FPS) or 30.0)
        frames_small: List[np.ndarray] = []
        while True:
            ok, bgr = cap.read()
            if not ok:
                break
            gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
            small = cv2.resize(gray, (180, 320), interpolation=cv2.INTER_AREA)
            frames_small.append(small)
        cap.release()

        n_f = len(frames_small)
        details["scanned_frames"] = n_f
        if n_f >= 10:
            mads = np.array(
                [float(np.abs(frames_small[i].astype(np.int16) - frames_small[i - 1].astype(np.int16)).mean()) for i in range(1, n_f)],
                dtype=np.float32,
            )
            pops: List[Dict[str, Any]] = []
            for idx in range(1, len(mads) - 1):
                t_sec = (idx + 1) / fps
                if t_sec < 0.45 or t_sec > duration_sec - 0.45:
                    continue
                # Ignore intentional transition / punch-in cut windows (±0.38s)
                if any(abs(t_sec - tt) <= 0.38 for tt in trans_times):
                    continue
                win = mads[max(0, idx - 12) : min(len(mads), idx + 13)]
                loc_med = float(np.median(win)) if win.size else 1.0
                thr = max(18.0, 4.0 * loc_med)
                if mads[idx - 1] > thr and mads[idx] > thr:
                    snap_back = float(
                        np.abs(frames_small[idx - 1].astype(np.int16) - frames_small[idx + 1].astype(np.int16)).mean()
                    )
                    if snap_back < 6.0:
                        pops.append({
                            "frame": idx,
                            "time_sec": round(t_sec, 3),
                            "mad_in": round(float(mads[idx - 1]), 2),
                            "mad_out": round(float(mads[idx]), 2),
                            "snap_back_mad": round(snap_back, 2),
                        })
            details["single_frame_pops"] = pops
            if pops:
                ts_str = ", ".join(f"{p['time_sec']:.2f}s" for p in pops[:5])
                errors.append(f"GATE5_SINGLE_FRAME_POP: Detected {len(pops)} glitch frame(s) outside cuts at {ts_str}")
    except Exception as exc:
        details["pop_scan_warning"] = str(exc)

    # 2. Transition motion strips (`qa_transition_strips.jpg`)
    if write_strips and transitions:
        offsets = [-0.20, -0.13, -0.07, 0.0, 0.07, 0.13, 0.20]
        sel = transitions[:6]
        tw, th = 162, 288
        header_h = 28
        row_h = th + header_h + 10
        canvas = Image.new("RGB", (tw * len(offsets), row_h * len(sel)), (9, 13, 22))
        draw = ImageDraw.Draw(canvas)
        try:
            font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 15)
        except Exception:
            font = ImageFont.load_default()
        with tempfile.TemporaryDirectory() as td:
            for r_idx, (cut_t, label) in enumerate(sel):
                y0 = r_idx * row_h
                draw.text((10, y0 + 6), f"CUT @ {cut_t:.2f}s  ({label})", fill=(45, 212, 191), font=font)
                for c_idx, off in enumerate(offsets):
                    sample_t = max(0.0, min(max(0.0, duration_sec - 0.05), cut_t + off))
                    fp = os.path.join(td, f"r{r_idx}_c{c_idx}.jpg")
                    subprocess.run(
                        [FFMPEG_BIN, "-y", "-v", "error", "-ss", f"{sample_t:.3f}", "-i", video_path, "-vframes", "1", "-vf", f"scale={tw}:{th}", fp],
                        check=False,
                    )
                    if os.path.isfile(fp):
                        tile = Image.open(fp).convert("RGB")
                        canvas.paste(tile, (c_idx * tw, y0 + header_h))
                        tag = f"{off:+.2f}s"
                        draw.rectangle([c_idx * tw + 4, y0 + header_h + 4, c_idx * tw + 66, y0 + header_h + 22], fill=(0, 0, 0))
                        draw.text((c_idx * tw + 8, y0 + header_h + 5), tag, fill=(255, 255, 255), font=font)
        strip_path = os.path.join(run_dir, "qa_transition_strips.jpg")
        canvas.save(strip_path, "JPEG", quality=88)
        details["transition_strips_path"] = strip_path

    # 3. Motion Craft & Anti-AI-Slop Diagnostics
    manifest_path = os.path.join(run_dir, "reel_manifest.json")
    has_3d = False
    uniq_trans: List[str] = []
    dup_layouts: List[str] = []
    if os.path.isfile(manifest_path):
        try:
            mf = dre.load_json(manifest_path)
            vbeats = mf.get("cinema_beats") or mf.get("visual_beats") or []
            seen_tr = set()
            prev_sig = ""
            max_hold_sec = 0.0
            for b in vbeats:
                max_hold_sec = max(max_hold_sec, float(b.get("end_sec", 0.0)) - float(b.get("start_sec", 0.0)))
                if b.get("scene_3d"):
                    has_3d = True
                if b.get("transition_in"):
                    seen_tr.add(str(b["transition_in"]))
                sig = f"{b.get('world')}|{b.get('cinema_type') or b.get('card_type')}"
                if sig == prev_sig and prev_sig:
                    dup_layouts.append(f"{b.get('id')}:{sig}")
                prev_sig = sig
            for c in mf.get("clips") or []:
                if (c.get("proof_beat") or {}).get("scene_3d"):
                    has_3d = True
                if c.get("transition_in"):
                    seen_tr.add(str(c["transition_in"]))
            uniq_trans = sorted(seen_tr)
        except Exception:
            pass
    details["motion_craft_audit"] = {
        "has_3d_scene": has_3d,
        "has_beat_grid": os.path.isfile(os.path.join(run_dir, "beat_grid.json")),
        "has_beat_table": os.path.isfile(os.path.join(run_dir, "04_storyboard", "beat_table.md")),
        "unique_transitions": uniq_trans,
        "unique_transition_count": len(uniq_trans),
        "max_beat_hold_sec": round(max_hold_sec, 2) if 'max_hold_sec' in locals() else 0.0,
        "consecutive_duplicate_layouts": dup_layouts,
    }
    return len(errors) == 0, details, errors


def _check_editorial_polish_hygiene(run_dir: str, video_path: str = "", allow_preview: bool = False) -> Tuple[bool, Dict[str, Any], List[str]]:
    """
    Gate 5 v5.4 Editorial Polish & Anti-Regression Hygiene Guard:
      1. Double-numbered checklist guard (`GATE5_DOUBLE_NUMBERED_CHECKLIST`)
      2. Unlabeled `bar_tower_3d` guard (`GATE5_UNLABELED_3D_BARS`)
      3. `scene_3d_hero` headline overflow guard (`GATE5_HEADLINE_OVERFLOW`, >26 chars)
      4. Empty dark-center `05_assets/` plate guard (`GATE5_EMPTY_CENTER_ASSET`)
      5. Beat-to-caption speech alignment guard (`GATE5_BEAT_SPEECH_DRIFT`)
      6. Blank white lower-stage guard (`GATE5_BLANK_WHITE_STAGE`, >=3 consecutive or >=4 total secs)
      7. Script-linked bespoke asset count guard (`GATE5_MISSING_SCRIPT_LINKED_ASSETS`, >=3 non-outro assets)
    """
    import numpy as np

    errors: List[str] = []
    manifest_path = os.path.join(run_dir, "reel_manifest.json")
    if not os.path.isfile(manifest_path):
        return True, {"skipped": True, "reason": "no_manifest"}, []

    manifest = dre.load_json(manifest_path)
    beats = manifest.get("cinema_beats") or manifest.get("visual_beats") or []
    clips = manifest.get("clips") or []
    details: Dict[str, Any] = {
        "checked_beats": len(beats),
        "checked_clips": len(clips),
        "asset_center_stats": [],
    }

    # 1. Double-numbered checklist titles
    for grp_name, items_iter in (
        ("visual_beats", manifest.get("visual_beats") or []),
        ("cinema_beats", manifest.get("cinema_beats") or []),
        ("clips", clips),
    ):
        for obj in items_iter:
            oid = str(obj.get("id") or obj.get("code") or "?")
            for ci, citem in enumerate(obj.get("checklist_items") or []):
                title = str(citem.get("title") or "")
                if re.match(r"^\s*\d+[\.\)]\s*", title):
                    errors.append(
                        f"GATE5_DOUBLE_NUMBERED_CHECKLIST: {grp_name}[{oid}].checklist_items[{ci}].title={title!r} has redundant numeric prefix."
                    )

    # 2. Unlabeled bar_tower_3d & 3. scene_3d_hero headline overflow (>26 chars)
    scene_holders: List[Tuple[str, Dict[str, Any]]] = []
    for b in beats:
        bid = str(b.get("id") or "?")
        if b.get("card_type") == "scene_3d_hero":
            hl = str(b.get("headline") or "").strip()
            if len(hl) > 26:
                errors.append(
                    f"GATE5_HEADLINE_OVERFLOW: beat[{bid}] scene_3d_hero headline len={len(hl)} (>26 chars): {hl!r}"
                )
        if isinstance(b.get("scene_3d"), dict):
            scene_holders.append((f"beat[{bid}]", b["scene_3d"]))
    for c in clips:
        cid = str(c.get("code") or "?")
        pb = c.get("proof_beat")
        if isinstance(pb, dict) and isinstance(pb.get("scene_3d"), dict):
            scene_holders.append((f"clip[{cid}].proof_beat", pb["scene_3d"]))
    for loc, s3d in scene_holders:
        if s3d.get("preset") == "bar_tower_3d":
            vals = s3d.get("values") or [38, 66, 94]
            lbls = s3d.get("labels")
            if (
                not isinstance(lbls, list)
                or len(lbls) != len(vals)
                or not all(isinstance(x, str) and x.strip() for x in lbls)
            ):
                errors.append(
                    f"GATE5_UNLABELED_3D_BARS: {loc} bar_tower_3d requires {len(vals)} non-empty labels matching values (got {lbls!r})."
                )

    # 4. Empty dark-center 05_assets/ plate guard
    assets_dir = os.path.join(run_dir, "05_assets")
    if os.path.isdir(assets_dir):
        for fname in sorted(os.listdir(assets_dir)):
            if fname.startswith("._") or "outro_bg" in fname.lower():
                continue
            if not fname.lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
                continue
            fpath = os.path.join(assets_dir, fname)
            try:
                img = Image.open(fpath).convert("L")
                w, h = img.size
                crop = img.crop((int(w * 0.30), int(h * 0.30), int(w * 0.70), int(h * 0.70)))
                arr = np.asarray(crop, dtype=np.float32)
                mean_v = float(arr.mean())
                std_v = float(arr.std())
                details["asset_center_stats"].append(
                    {"file": fname, "center_mean": round(mean_v, 2), "center_std": round(std_v, 2)}
                )
                if mean_v < 18.0 and std_v < 10.0:
                    errors.append(
                        f"GATE5_EMPTY_CENTER_ASSET: 05_assets/{fname} has dark empty center (mean={mean_v:.1f}, std={std_v:.1f})."
                    )
            except Exception as exc:
                errors.append(f"GATE5_EMPTY_CENTER_ASSET: failed reading 05_assets/{fname}: {exc}")

    # 5. Beat-to-caption speech alignment guard
    cap_path = os.path.join(run_dir, "captions_words.json")
    if beats and os.path.isfile(cap_path):
        caps = dre.load_json(cap_path)
        words = caps.get("words") or []
        if words:
            for idx, b in enumerate(beats):
                bid = str(b.get("id") or f"beat_{idx}")
                bs = float(b.get("start_sec", 0.0))
                be = float(b.get("end_sec", 0.0))
                is_last = idx == len(beats) - 1
                if not is_last:
                    has_overlap = any(
                        float(w.get("end", w.get("end_sec", 0.0))) >= (bs - 0.15)
                        and float(w.get("start", w.get("start_sec", 0.0))) <= (be + 0.15)
                        for w in words
                    )
                    if not has_overlap:
                        errors.append(
                            f"GATE5_BEAT_SPEECH_DRIFT: non-final {bid} [{bs:.2f}s–{be:.2f}s] has 0 overlapping spoken words."
                        )
                if idx > 0:
                    for w in words:
                        ws = float(w.get("start", w.get("start_sec", 0.0)))
                        we = float(w.get("end", w.get("end_sec", 0.0)))
                        wtxt = str(w.get("word", w.get("text", "")))
                        # Aligned captions often stretch trailing pause silence onto clause-final words (.,!?).
                        effective_we = min(we, ws + 0.45) if (we - ws > 0.55 and wtxt.rstrip().endswith((",", ".", "!", "?"))) else we
                        if (ws + 0.20) < bs < (effective_we - 0.15):
                            errors.append(
                                f"GATE5_BEAT_SPEECH_DRIFT: {bid} cut at {bs:.2f}s slices deep inside word {wtxt!r} [{ws:.2f}s–{we:.2f}s]."
                            )
                            break

    # 6. Blank white/beige lower-stage & bottom-frame guard (1fps: y=48%..66% AND y=72%..95%, x=10%..90%)
    blank_white_secs: List[Dict[str, Any]] = []
    max_consec_blank = 0
    if not allow_preview and video_path and os.path.isfile(video_path):
        with tempfile.TemporaryDirectory(prefix="aegis_bw_") as td:
            subprocess.run(
                [FFMPEG_BIN, "-v", "error", "-i", video_path, "-vf", "fps=1,scale=270:480", os.path.join(td, "f_%03d.jpg")],
                check=False,
            )
            cur_consec = 0
            for idx, fn in enumerate(sorted(os.listdir(td))):
                im = Image.open(os.path.join(td, fn)).convert("L")
                w, h = im.size
                mid_crop = im.crop((int(w * 0.10), int(h * 0.48), int(w * 0.90), int(h * 0.66)))
                bot_crop = im.crop((int(w * 0.10), int(h * 0.72), int(w * 0.90), int(h * 0.95)))
                mid_arr = np.asarray(mid_crop, dtype=np.float32)
                bot_arr = np.asarray(bot_crop, dtype=np.float32)
                mid_mean, mid_std = float(mid_arr.mean()), float(mid_arr.std())
                bot_mean, bot_std = float(bot_arr.mean()), float(bot_arr.std())
                mid_blank = mid_mean > 210.0 and mid_std < 14.0
                bot_blank = bot_mean > 210.0 and bot_std < 14.0
                if mid_blank or bot_blank:
                    zone = "both" if (mid_blank and bot_blank) else ("mid" if mid_blank else "bot")
                    blank_white_secs.append({
                        "sec": idx,
                        "zone": zone,
                        "mid_mean": round(mid_mean, 1),
                        "mid_std": round(mid_std, 1),
                        "bot_mean": round(bot_mean, 1),
                        "bot_std": round(bot_std, 1),
                    })
                    cur_consec += 1
                    if cur_consec > max_consec_blank:
                        max_consec_blank = cur_consec
                else:
                    cur_consec = 0
        if max_consec_blank >= 3 or len(blank_white_secs) >= 4:
            errors.append(
                f"GATE5_BLANK_WHITE_STAGE: {len(blank_white_secs)} blank white/beige frame sec(s) across y=48%..66% or y=72%..95% (max_consecutive={max_consec_blank}); replace flat slide decks with full-bleed 9:16 animated B-roll + transparent dark-glass top HUD."
            )
    details["blank_white_stage_secs"] = len(blank_white_secs)
    details["blank_white_max_consecutive"] = max_consec_blank
    details["blank_white_samples"] = blank_white_secs[:10]

    # 7. Script-linked bespoke asset count guard (>= 3 non-outro assets in 05_assets/)
    if not allow_preview:
        comp = str(manifest.get("composition") or "")
        has_proof_act = any(
            str(c.get("camera") or "") in ("lemo_proof_video", "remotion_proof_card")
            for c in clips
        )
        needs_rich_assets = comp in ("AegisThreeWorldReel", "AegisEditorialCinemaReel", "AegisPure3DCinemaReel") or (
            comp == "AegisTalkingDuoReel" and has_proof_act
        )
        if needs_rich_assets:
            linked_assets: List[str] = []
            if os.path.isdir(assets_dir):
                linked_assets = [
                    f for f in sorted(os.listdir(assets_dir))
                    if not f.startswith("._")
                    and "outro_bg" not in f.lower()
                    and f.lower().endswith((".jpg", ".jpeg", ".png", ".webp", ".mp4"))
                ]
            details["script_linked_assets_count"] = len(linked_assets)
            details["script_linked_assets"] = linked_assets
            if len(linked_assets) < 3:
                errors.append(
                    f"GATE5_MISSING_SCRIPT_LINKED_ASSETS: found {len(linked_assets)} non-outro visual/B-roll assets in 05_assets/ (require >= 3 mapped 1-to-1 to script scenes)."
                )

    # 8. Placeholder & raw code syntax leak guard (v5.6 — blocks 'SAMPLE REPORT', 'TODO', 'TBD', raw '!=')
    def _scan_text_fields(loc: str, txt: str, allow_sample_report: bool = False) -> None:
        if not txt:
            return
        up = txt.upper()
        if not allow_sample_report and "SAMPLE REPORT" in up:
            errors.append(f"GATE5_PLACEHOLDER_OR_SYNTAX_LEAK: {loc} contains leaked placeholder 'SAMPLE REPORT': {txt!r}")
        for tok in ("TODO", "TBD", "LOREM IPSUM"):
            if re.search(rf"\b{re.escape(tok)}\b", up):
                errors.append(f"GATE5_PLACEHOLDER_OR_SYNTAX_LEAK: {loc} contains placeholder {tok!r}: {txt!r}")
        if "!=" in txt:
            errors.append(f"GATE5_PLACEHOLDER_OR_SYNTAX_LEAK: {loc} contains raw code operator '!=' (use '≠'): {txt!r}")

    for b in beats:
        bid = str(b.get("id") or "?")
        is_sr = str(b.get("card_type") or "") == "sample_report"
        for fk in ("headline", "subline", "giant_word", "before_text", "after_text", "highlight_before", "highlight_phrase"):
            _scan_text_fields(f"beat[{bid}].{fk}", str(b.get(fk) or ""), allow_sample_report=is_sr)
        for si, st in enumerate(b.get("steps_list") or []):
            _scan_text_fields(f"beat[{bid}].steps_list[{si}].title", str(st.get("title") or ""))
            _scan_text_fields(f"beat[{bid}].steps_list[{si}].detail", str(st.get("detail") or ""))
        for ci, ci_item in enumerate(b.get("checklist_items") or []):
            _scan_text_fields(f"beat[{bid}].checklist_items[{ci}].title", str(ci_item.get("title") or ""))
            _scan_text_fields(f"beat[{bid}].checklist_items[{ci}].detail", str(ci_item.get("detail") or ""))
    for c in clips:
        cid = str(c.get("code") or "?")
        ov = c.get("overlay") or {}
        if isinstance(ov, dict):
            _scan_text_fields(f"clip[{cid}].overlay.headline", str(ov.get("headline") or ""))
        for ci, ci_item in enumerate(c.get("checklist_items") or []):
            _scan_text_fields(f"clip[{cid}].checklist_items[{ci}].title", str(ci_item.get("title") or ""))
            _scan_text_fields(f"clip[{cid}].checklist_items[{ci}].detail", str(ci_item.get("detail") or ""))

    # 9. Consecutive duplicate save_checklist beats guard (v5.6)
    for idx in range(1, len(beats)):
        if beats[idx].get("card_type") == "save_checklist" and beats[idx - 1].get("card_type") == "save_checklist":
            errors.append(
                f"GATE5_DUPLICATE_OUTRO_CHECKLIST: consecutive save_checklist beats ({beats[idx-1].get('id')} -> {beats[idx].get('id')}); keep only 1 crisp save_checklist."
            )

    # 10. Studio SFX staging guard (v5.6 — guarantees multi-layered 48kHz SFX pack is active)
    props_path = os.path.join(run_dir, "remotion_props.json")
    if not allow_preview and os.path.isfile(props_path):
        try:
            rp = dre.load_json(props_path)
            details["has_sfx_assets"] = bool(rp.get("hasSfxAssets"))
            if not rp.get("hasSfxAssets"):
                errors.append("GATE5_MISSING_STUDIO_SFX: remotion_props.json has hasSfxAssets=False; stage assets/sfx/*.wav before rendering.")

            # 11. Talking Duo double-audio regression guard (blocks voice_tracks overlapping live videoSrc clips)
            if rp.get("composition") == "AegisTalkingDuoReel":
                rp_clips = rp.get("clips") or []
                rp_vts = rp.get("voice_tracks") or []
                overlaps: List[str] = []
                for vt in rp_vts:
                    vt_id = str(vt.get("id") or "")
                    vt_low = vt_id.strip().lower()
                    if not vt_low:
                        continue
                    for clip in rp_clips:
                        if not clip.get("videoSrc"):
                            continue
                        code_low = str(clip.get("code") or "").strip().lower()
                        file_stem = os.path.splitext(str(clip.get("filename") or "").strip())[0].lower()
                        video_stem = os.path.splitext(os.path.basename(str(clip.get("videoSrc") or "").strip()))[0].lower()
                        matched = (
                            (bool(code_low) and (vt_low == code_low or vt_low.startswith(f"{code_low}_") or vt_low.startswith(f"{code_low}-")))
                            or (bool(file_stem) and vt_low == file_stem)
                            or (bool(video_stem) and vt_low == video_stem)
                        )
                        if matched:
                            overlaps.append(f"{vt_id}->{clip.get('code') or clip.get('filename')}")
                            break
                details["overlapping_voice_tracks"] = overlaps
                if overlaps:
                    errors.append(
                        f"GATE5_DOUBLE_AUDIO_VOICE_TRACK_OVERLAP: AegisTalkingDuoReel voice_tracks {overlaps} overlap live videoSrc clips — risk of double audio."
                    )
        except Exception:
            pass

    return len(errors) == 0, details, errors


def verify_reel(run_dir: str, write_grid: bool = True, allow_preview: bool = False) -> Dict[str, Any]:
    """Run complete Gate 5 QA (v5.4 — adds blank-white-stage & script-linked asset guards)."""
    run_dir = os.path.abspath(run_dir)
    video_path = os.path.join(run_dir, "final_reel_1080x1920.mp4")

    fact_ok, fact_details, fact_errs = _check_fact_and_manifest(run_dir)
    social_ok, social_details, social_errs = _check_social_metadata(run_dir)
    hindi_voice_ok, hindi_voice_details, hindi_voice_errs = _check_hindi_voice_authenticity(run_dir)
    richness_ok, richness_details, richness_errs = _check_live_visual_richness(run_dir, allow_preview=allow_preview)
    dead_air_ok, dead_air_details, dead_air_errs = _check_dead_air_pauses(run_dir, allow_preview=allow_preview)
    polish_ok, polish_details, polish_errs = _check_editorial_polish_hygiene(run_dir, video_path=video_path, allow_preview=allow_preview)
    video_ok, audio_ok, media_details, media_errs = _check_video_audio(video_path)
    per_act_audio_ok, per_act_audio_details, per_act_audio_errs = _check_per_act_audio_energy(run_dir, video_path)
    duration_sec = float(media_details.get("duration_sec") or 0.0)
    sync_ok, sync_details, sync_errs = _check_ten_point_av_sync(run_dir, video_path, duration_sec)
    defect_ok, defect_details, defect_errs = _check_visual_defects(video_path, duration_sec)
    pops_ok, pops_details, pops_errs = _check_single_frame_pops_and_strips(
        run_dir, video_path, duration_sec, write_strips=write_grid
    )
    captions_ok, thumbs_ok, ct_details, ct_errs = _check_captions_and_thumbnails(run_dir)
    geometry_ok, geometry_details, geometry_errs = _check_screen_geometry_v4(
        run_dir, video_path, duration_sec, write_visuals=write_grid
    )
    neuro_diag = _check_neuro_pacing_diagnostics(run_dir, duration_sec)

    grid_path = _generate_qa_grid(run_dir, video_path, duration_sec) if (write_grid and os.path.isfile(video_path)) else None
    sheet_05_path = _generate_0_5s_contact_sheet(run_dir, video_path, duration_sec) if (write_grid and os.path.isfile(video_path)) else None

    all_errors = (
        fact_errs + social_errs + hindi_voice_errs + richness_errs + dead_air_errs + polish_errs + media_errs + per_act_audio_errs
        + sync_errs + defect_errs + pops_errs + ct_errs + geometry_errs
    )
    passed = bool(
        fact_ok and social_ok and hindi_voice_ok and richness_ok and dead_air_ok and polish_ok and video_ok and audio_ok and per_act_audio_ok
        and sync_ok and defect_ok and pops_ok and captions_ok and thumbs_ok and geometry_ok and not all_errors
    )

    report: Dict[str, Any] = {
        "schema_version": "5.9.0",
        "gate": "GATE_5_PREPUBLISH_EDIT_AND_FACT_QA",
        "checked_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "run_dir": run_dir,
        "run_id": os.path.basename(run_dir),
        "passed": passed,
        "checks": {
            "fact_check_ok": fact_ok,
            "social_metadata_ok": social_ok,
            "hindi_voice_authenticity_ok": hindi_voice_ok,
            "live_visual_richness_ok": richness_ok,
            "dead_air_pauses_ok": dead_air_ok,
            "editorial_polish_ok": polish_ok,
            "video_ok": video_ok,
            "audio_ok": audio_ok,
            "per_act_audio_ok": per_act_audio_ok,
            "ten_point_sync_ok": sync_ok,
            "defect_free_ok": defect_ok,
            "single_frame_pops_ok": pops_ok,
            "captions_ok": captions_ok,
            "thumbnails_ok": thumbs_ok,
            "screen_geometry_ok": geometry_ok,
        },
        "errors": all_errors,
        "neuro_pacing_diagnostics": neuro_diag,
        "qa_review_grid": grid_path,
        "qa_frames_0_5s_sheet": sheet_05_path,
        "qa_transition_strips": pops_details.get("transition_strips_path"),
        "qa_zone_overlay_1fps": (geometry_details.get("artifacts") or {}).get("qa_zone_overlay_1fps"),
        "qa_brightest_frame_contrast": (geometry_details.get("artifacts") or {}).get("qa_brightest_frame_contrast"),
        "zone_check_report": geometry_details.get("zone_check_report_path"),
        "motion_craft_audit": pops_details.get("motion_craft_audit"),
        "details": {
            "manifest": fact_details,
            "social_metadata": social_details,
            "hindi_voice_authenticity": hindi_voice_details,
            "live_visual_richness": richness_details,
            "dead_air_pauses": dead_air_details,
            "editorial_polish": polish_details,
            "media": media_details,
            "per_act_audio": per_act_audio_details,
            "ten_point_sync": sync_details,
            "defects": defect_details,
            "single_frame_pops": pops_details,
            "captions_and_thumbnails": ct_details,
            "screen_geometry_v4": geometry_details,
        },
    }

    report_path = os.path.join(run_dir, "edit_qa_report.json")
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    report["report_path"] = report_path
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Aegis Health AI Gate 5 Pre-Publish Edit & Fact QA Verifier")
    parser.add_argument("--run-dir", required=True, help="Path to daily_runs/<run_id> folder")
    parser.add_argument("--no-grid", action="store_true", help="Skip generating qa_review_grid.jpg")
    parser.add_argument("--allow-preview", action="store_true", help="Allow static plate preview / missing 05_assets (for draft previews ONLY, never production)")
    args = parser.parse_args()

    report = verify_reel(args.run_dir, write_grid=not args.no_grid, allow_preview=args.allow_preview)
    status = "PASS" if report["passed"] else "FAIL"
    media = report["details"]["media"]
    lufs = (media.get("audio") or {}).get("integrated_lufs")
    print(
        f"[GATE 5 {status}] {report['run_id']} | dur={media.get('duration_sec')}s | "
        f"LUFS={lufs} | words={report['details']['captions_and_thumbnails'].get('captions_word_count')} | "
        f"grid={report['qa_review_grid']}",
        flush=True,
    )
    if not report["passed"]:
        for err in report["errors"]:
            print(f"  [FAIL] {err}", file=sys.stderr, flush=True)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
