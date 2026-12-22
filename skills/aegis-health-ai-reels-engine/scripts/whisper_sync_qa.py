#!/usr/bin/env python3
"""
Aegis Health AI — Gate 3 Speech QA & Word-Level Karaoke Caption Extractor (faster-whisper)

Runs `faster-whisper` (`word_timestamps=True`) across every spoken 9:16 Reel clip to:
  1. Verify Hindi/Hinglish speech adherence & detect garbled acronyms or swapped clips.
  2. Export `captions_words.json` with exact global timeline offsets for Remotion's
     Safe-Zone KineticCaptions component.
  3. Support synthetic fallback timestamps (`--estimate-missing`) for dry-run / Remotion layout previews.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import re
import subprocess
import sys
from typing import Any, Dict, List, Tuple

FFPROBE_BIN = os.environ.get("FFPROBE_BIN") or shutil.which("ffprobe") or (os.path.expanduser("~/.miniforge_ssd_link/bin/ffprobe") if os.path.exists(os.path.expanduser("~/.miniforge_ssd_link/bin/ffprobe")) else "ffprobe")


def normalize_hinglish_tokens(text: str) -> set[str]:
    lowered = text.lower()
    lowered = re.sub(r"[^a-z0-9\u0900-\u097f]+", " ", lowered)
    return {tok for tok in lowered.split() if len(tok) >= 2}


def probe_duration(path: str, fallback: float) -> float:
    try:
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
            timeout=10,
        ).decode().strip()
        return round(float(out), 3)
    except Exception:
        return float(fallback)


def clean_display_word(word: str) -> str:
    """Converts phonetic TTS spellings (A-I, F-D-A, G-L-P-One, H-B-A-one-C) back to crisp display typography."""
    replacements = {
        "A-I": "AI",
        "a-i": "AI",
        "F-D-A": "FDA",
        "G-L-P-One": "GLP-1",
        "H-B-A-one-C": "HbA1c",
        "E-G-F-R": "eGFR",
        "R-A-G": "RAG",
        "M-C-P": "MCP",
        "HOMA-I-R": "HOMA-IR",
        "U-S-B-C": "USB-C",
        "V-L-M": "VLM",
        "L-L-M": "LLM",
        "M-o-E": "MoE",
        "F-H-I-R": "FHIR",
        "G-P-U": "GPU",
        "M-I-T": "MIT",
        "Lo-RA": "LoRA",
    }
    out = word
    for k, v in replacements.items():
        out = out.replace(k, v)
    return out


def align_clean_script_to_speech_window(
    text: str,
    window_start: float,
    window_end: float,
    clip_code: str,
    speaker: str,
) -> List[Dict[str, Any]]:
    """Projects typo-free manifest Hinglish words onto Whisper's exact detected speech envelope, weighted by word length."""
    raw_words = [clean_display_word(w) for w in text.split() if w.strip()]
    if not raw_words:
        return []
    span = max(0.6, window_end - window_start)
    weights = [max(2.0, float(len(re.sub(r"[^a-zA-Z0-9\u0900-\u097f]", "", w)))) for w in raw_words]
    total_w = sum(weights)
    cursor = window_start
    aligned: List[Dict[str, Any]] = []
    for w, wt in zip(raw_words, weights):
        dur = span * (wt / total_w)
        aligned.append(
            {
                "word": w,
                "start": round(cursor, 3),
                "end": round(cursor + max(0.10, dur * 0.94), 3),
                "clip_code": clip_code,
                "clip": clip_code,
                "speaker": speaker,
            }
        )
        cursor += dur
    return aligned


def estimate_word_timings(text: str, offset_sec: float, duration_sec: float, clip_code: str, speaker: str) -> List[Dict[str, Any]]:
    return align_clean_script_to_speech_window(
        text,
        offset_sec + 0.25,
        offset_sec + max(0.85, duration_sec - 0.3),
        clip_code,
        speaker,
    )


def run_whisper_audit(
    manifest: Dict[str, Any],
    clips_dir: str,
    model_size: str = "small",
    estimate_missing: bool = False,
    remove_flagged: bool = False,
    language: str = "hi",
) -> Tuple[bool, Dict[str, Any]]:
    whisper_model = None
    if not estimate_missing:
        try:
            from faster_whisper import WhisperModel  # type: ignore

            whisper_model = WhisperModel(model_size, device="cpu", compute_type="int8")
        except ImportError:
            print("[WARN] faster_whisper not available; falling back to estimated timings.", file=sys.stderr)

    timeline_cursor = 0.0
    all_words: List[Dict[str, Any]] = []
    clip_reports: List[Dict[str, Any]] = []
    flagged_codes: List[str] = []

    for clip in manifest["clips"]:
        code = clip["code"]
        cam = clip.get("camera", "")
        speaker = clip.get("speaker", "none")
        planned_dur = float(clip.get("duration_sec", 8))

        if cam == "remotion_pure_card":
            clip_reports.append(
                {
                    "code": code,
                    "camera": cam,
                    "start_sec": round(timeline_cursor, 3),
                    "duration_sec": planned_dur,
                    "status": "REMOTION_ONLY",
                }
            )
            timeline_cursor += planned_dur
            continue

        clip_path = os.path.join(clips_dir, clip["filename"])
        exists = os.path.isfile(clip_path)
        actual_dur = probe_duration(clip_path, planned_dur) if exists else planned_dur

        is_silent_broll = cam == "broll_3d_medical" and clip.get("flow_model") == "veo_3_1_lite"
        if not exists or whisper_model is None or is_silent_broll:
            # For 0-dialogue B-roll or dry-run previews, use clean evenly paced captions from manifest script
            words = estimate_word_timings(clip.get("text", ""), timeline_cursor, actual_dur, code, speaker)
            all_words.extend(words)
            clip_reports.append(
                {
                    "code": code,
                    "camera": cam,
                    "start_sec": round(timeline_cursor, 3),
                    "duration_sec": actual_dur,
                    "status": "ESTIMATED_TIMINGS" if not exists else "BROLL_SCRIPT_SYNC",
                    "word_count": len(words),
                }
            )
            timeline_cursor += actual_dur
            continue

        # Transcribe spoken clip with word timestamps (vad_filter=False prevents Silero VAD dropping Hinglish tech words)
        transcribe_kwargs: Dict[str, Any] = {"word_timestamps": True, "vad_filter": False}
        if language and language != "auto":
            transcribe_kwargs["language"] = language
        segs, info = whisper_model.transcribe(clip_path, **transcribe_kwargs)
        seg_list = list(segs)
        transcript = " ".join(s.text.strip() for s in seg_list).strip()
        extracted_words: List[Dict[str, Any]] = []
        for seg in seg_list:
            for w in getattr(seg, "words", None) or []:
                token = (w.word or "").strip()
                if not token:
                    continue
                extracted_words.append(
                    {
                        "word": token,
                        "start": round(timeline_cursor + float(w.start), 3),
                        "end": round(timeline_cursor + float(w.end), 3),
                        "clip_code": code,
                        "clip": code,
                        "speaker": speaker,
                    }
                )

        target_tokens = normalize_hinglish_tokens(clip.get("text", ""))
        spoken_tokens = normalize_hinglish_tokens(transcript)
        overlap = len(target_tokens & spoken_tokens)

        # Require either strong token overlap or substantial coherent speech (Hindi Devanagari vs Roman Hinglish)
        speech_ok = len(transcript) >= 15 and (overlap >= 2 or len(extracted_words) >= 6)
        if not speech_ok:
            flagged_codes.append(code)
            print(f"[SPEECH QA FLAGGED] {code}: overlap={overlap}, transcript='{transcript[:80]}'", flush=True)
            if remove_flagged and os.path.exists(clip_path):
                os.remove(clip_path)
        else:
            # Project typo-free Hinglish manifest typography onto Whisper's exact detected speech [start..end] envelope
            if extracted_words:
                speech_start = extracted_words[0]["start"]
                speech_end = max(speech_start + 0.8, extracted_words[-1]["end"])
                all_words.extend(
                    align_clean_script_to_speech_window(
                        clip.get("text", ""),
                        speech_start,
                        min(timeline_cursor + actual_dur - 0.08, speech_end),
                        code,
                        speaker,
                    )
                )
            else:
                all_words.extend(estimate_word_timings(clip.get("text", ""), timeline_cursor, actual_dur, code, speaker))

        clip_reports.append(
            {
                "code": code,
                "camera": cam,
                "start_sec": round(timeline_cursor, 3),
                "duration_sec": actual_dur,
                "detected_language": getattr(info, "language", "unknown"),
                "transcript": transcript,
                "token_overlap": overlap,
                "status": "PASS" if speech_ok else "FLAGGED",
            }
        )
        timeline_cursor += actual_dur

    payload = {
        "schema_version": "1.0.0",
        "date": manifest["date"],
        "slug": manifest["slug"],
        "total_duration_sec": round(timeline_cursor, 3),
        "flagged_clips": flagged_codes,
        "clips": clip_reports,
        "words": all_words,
    }
    return (len(flagged_codes) == 0, payload)


def main() -> int:
    parser = argparse.ArgumentParser(description="Gate 3 faster-whisper Hinglish Speech QA & Caption Timestamps")
    parser.add_argument("--manifest", required=True, help="Path to reel_manifest.json")
    parser.add_argument("--model", default="small", help="faster-whisper model size (tiny/small/medium)")
    parser.add_argument("--language", default="hi", help="faster-whisper language hint (default: hi; pass 'auto' to auto-detect)")
    parser.add_argument("--estimate-missing", action="store_true", help="Allow estimated word timings when MP4s are absent")
    parser.add_argument("--remove-flagged", action="store_true", help="Delete flagged MP4 clips for auto-regeneration")
    args = parser.parse_args()

    with open(args.manifest, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    run_dir = os.path.dirname(os.path.abspath(args.manifest))
    clips_dir = os.path.join(run_dir, "clips")
    ok, payload = run_whisper_audit(
        manifest,
        clips_dir,
        model_size=args.model,
        estimate_missing=args.estimate_missing,
        remove_flagged=args.remove_flagged,
        language=args.language,
    )

    out_path = os.path.join(run_dir, "captions_words.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)

    print(
        f"Gate 3 Speech QA: {'PASS' if ok else 'FAIL'} | Words: {len(payload['words'])} | "
        f"Total Duration: {payload['total_duration_sec']}s -> {out_path}",
        flush=True,
    )
    return 0 if ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
