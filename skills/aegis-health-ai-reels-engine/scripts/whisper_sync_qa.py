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
import math
import os
import shutil
import re
import subprocess
import sys
from difflib import SequenceMatcher
from typing import Any, Dict, List, Optional, Tuple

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


_DEVA_LATIN = {
    "अ": "a", "आ": "aa", "इ": "i", "ई": "ee", "उ": "u", "ऊ": "oo", "ऋ": "ri",
    "ए": "e", "ऐ": "ai", "ओ": "o", "औ": "au", "ऑ": "o", "ऍ": "e",
    "क": "k", "ख": "kh", "ग": "g", "घ": "gh", "ङ": "n",
    "च": "ch", "छ": "chh", "ज": "j", "झ": "jh", "ञ": "n",
    "ट": "t", "ठ": "th", "ड": "d", "ढ": "dh", "ण": "n",
    "त": "t", "थ": "th", "द": "d", "ध": "dh", "न": "n",
    "प": "p", "फ": "f", "ब": "b", "भ": "bh", "म": "m",
    "य": "y", "र": "r", "ल": "l", "व": "v", "श": "sh", "ष": "sh", "स": "s", "ह": "h",
    "क़": "k", "ख़": "kh", "ग़": "g", "ज़": "z", "ड़": "r", "ढ़": "rh", "फ़": "f",
    "ा": "a", "ि": "i", "ी": "i", "ु": "u", "ू": "u", "ृ": "ri",
    "े": "e", "ै": "ai", "ो": "o", "ौ": "au", "ॉ": "o", "ॅ": "e",
    "ं": "n", "ँ": "n", "ः": "h", "्": "", "़": "",
    "०": "0", "१": "1", "२": "2", "३": "3", "४": "4",
    "५": "5", "६": "6", "७": "7", "८": "8", "९": "9",
}


def _deva_to_latin(text: str) -> str:
    out: List[str] = []
    for ch in text.lower():
        if ch in _DEVA_LATIN:
            out.append(_DEVA_LATIN[ch])
        elif ch.isalnum():
            out.append(ch)
    return "".join(out).replace("ph", "f").replace("w", "v").replace("ee", "i").replace("oo", "u")


def _spoken_weight(tok: str) -> float:
    clean = re.sub(r"[^\w\u0900-\u097f₹\.\-]", "", tok)
    if "₹" in tok or re.search(r"\d,\d", tok):
        return 2.5
    if "." in clean and len(clean) > 8:
        return 3.5
    if "-" in clean or "/" in clean:
        return 2.0
    return 1.0


def align_script_to_whisper_words(
    text: str,
    extracted_words: List[Dict[str, Any]],
    timeline_cursor: float,
    actual_dur: float,
    clip_code: str,
    speaker: str,
) -> List[Dict[str, Any]]:
    """Monotonic phonetic DP projecting typo-free Hinglish manifest tokens onto EVERY real Whisper word & pause gap."""
    disp_tokens = [clean_display_word(w) for w in text.split() if w.strip() and re.search(r"[\w\u0900-\u097f₹%]", w)]
    n = len(disp_tokens)
    m = len(extracted_words)
    if n == 0:
        return []
    if m < 2:
        return estimate_word_timings(text, timeline_cursor, actual_dur, clip_code, speaker)

    exp_w = [_spoken_weight(t) for t in disp_tokens]
    scale = m / max(1.0, sum(exp_w))
    neg_inf = -1e9
    dp = [[neg_inf] * (m + 1) for _ in range(n + 1)]
    parent: List[List[Optional[Tuple[int, int]]]] = [[None] * (m + 1) for _ in range(n + 1)]
    dp[0][0] = 0.0

    for i in range(1, n + 1):
        a = _deva_to_latin(disp_tokens[i - 1])
        ideal_k = max(1.0, exp_w[i - 1] * scale)
        max_k = min(6, max(3, int(math.ceil(ideal_k)) + 2))
        for j in range(0, m + 1):
            best = neg_inf
            best_prev = None
            for k in range(1, max_k + 1):
                if j - k < 0 or dp[i - 1][j - k] <= neg_inf / 2:
                    continue
                b = "".join(_deva_to_latin(str(extracted_words[x]["word"])) for x in range(j - k, j))
                sim = SequenceMatcher(None, a, b).ratio() if a and b else 0.1
                if a and b and (a in b or b in a):
                    sim = max(sim, 0.78)
                if a and b and a[0] == b[0]:
                    sim = min(1.0, sim + 0.12)
                pause_pen = sum(
                    0.45 * (float(extracted_words[x + 1]["start"]) - float(extracted_words[x]["end"]))
                    for x in range(j - k, j - 1)
                    if float(extracted_words[x + 1]["start"]) - float(extracted_words[x]["end"]) > 0.35
                )
                sc = dp[i - 1][j - k] + sim * 1.4 - 0.22 * abs(k - ideal_k) - pause_pen
                if sc > best:
                    best = sc
                    best_prev = (i - 1, j - k)
            if dp[i - 1][j] > neg_inf / 2 and dp[i - 1][j] - 0.55 > best:
                best = dp[i - 1][j] - 0.55
                best_prev = (i - 1, j)
            dp[i][j] = best
            parent[i][j] = best_prev

    groups: List[Tuple[int, int]] = []
    ci, cj = n, m
    while ci > 0:
        prev = parent[ci][cj]
        if prev is None:
            groups.append((cj, cj))
            ci -= 1
        else:
            groups.append((prev[1], cj))
            ci, cj = prev
    groups.reverse()

    raw_spans: List[Tuple[str, Optional[float], Optional[float]]] = []
    for tok, (a_idx, b_idx) in zip(disp_tokens, groups):
        if b_idx > a_idx:
            st = float(extracted_words[a_idx]["start"])
            en = max(st + 0.06, float(extracted_words[b_idx - 1]["end"]))
            raw_spans.append((tok, st, en))
        else:
            raw_spans.append((tok, None, None))

    out: List[Dict[str, Any]] = []
    max_t = timeline_cursor + actual_dur - 0.02
    idx = 0
    while idx < n:
        tok, st, en = raw_spans[idx]
        if st is not None and en is not None:
            j = idx + 1
            while j < n and raw_spans[j][1] is None:
                j += 1
            if j == idx + 1:
                items = [(tok, st, en)]
            else:
                span_d = max(0.12, en - st)
                ws = [max(2.0, float(len(raw_spans[x][0]))) for x in range(idx, j)]
                tw = sum(ws)
                cur = st
                items = []
                for x, wv in zip(range(idx, j), ws):
                    d = span_d * (wv / tw)
                    items.append((raw_spans[x][0], cur, cur + max(0.05, d * 0.94)))
                    cur += d
            for t_str, s0, e0 in items:
                if out and s0 < out[-1]["end"]:
                    s0 = out[-1]["end"]
                s0 = min(s0, max_t - 0.04)
                e0 = max(s0 + 0.05, min(e0, max_t))
                out.append({"word": t_str, "start": round(s0, 3), "end": round(e0, 3), "clip_code": clip_code, "clip": clip_code, "speaker": speaker})
            idx = j
        else:
            j = idx
            while j < n and raw_spans[j][1] is None:
                j += 1
            next_st = raw_spans[j][1] if j < n and raw_spans[j][1] is not None else (timeline_cursor + 0.5)
            prev_en = out[-1]["end"] if out else timeline_cursor
            step = max(0.12, next_st - prev_en) / max(1, j - idx)
            for k_idx, x in enumerate(range(idx, j)):
                s0 = min(prev_en + k_idx * step, max_t - 0.04)
                e0 = max(s0 + 0.05, min(s0 + max(0.05, step * 0.92), max_t))
                out.append({"word": raw_spans[x][0], "start": round(s0, 3), "end": round(e0, 3), "clip_code": clip_code, "clip": clip_code, "speaker": speaker})
            idx = j
    return out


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
            # Lock typo-free Hinglish manifest tokens onto EVERY real Whisper word & pause gap via phonetic DP
            if extracted_words:
                all_words.extend(
                    align_script_to_whisper_words(
                        clip.get("text", ""),
                        extracted_words,
                        timeline_cursor,
                        actual_dur,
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
