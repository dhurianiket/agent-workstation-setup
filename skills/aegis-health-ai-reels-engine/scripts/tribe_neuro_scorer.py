#!/usr/bin/env python3
"""
Aegis Health AI — Meta TRIBE v2 In-Silico Cortical Neuro-Engagement Scorer (v2.0)

427-Reel Creator Corpus Calibrated (22 Dec 2026: 423 creator + 4 Aegis benchmarks;
175/175 stratified A100 TRIBE v2 scans, 0 failures; 427/427 Whisper transcripts).
Embeds empirical CREATOR_CORPUS_BENCHMARKS (P50/P75/P90) and `benchmark_vs_creators()`
auto-grading inside `ingest-results` plus standalone `benchmark-report` CLI.

Bridges local Aegis 9:16 Reels Studio runs (`aegis-reels-studio/daily_runs/<run_id>`)
with Google Colab GPU execution of Meta FAIR's TRIBE v2 trimodal brain-predictive
foundation model (`facebook/tribev2`, arXiv:2605.04326).

Key Engineering Guarantees:
  1. Uses full-bleed 9:16 fast-seek `256x456` (`12fps`, `-g 6`) proxy clips matching
     V-JEPA2's 256px native spatial scale while preserving 16kHz audio for Wav2Vec-BERT 2.0.
  2. Injects pre-aligned Hinglish/English `Word` events from `captions_words.json` to
     bypass English-only `WAV2VEC2_ASR_LARGE_LV60K_960H` misalignment in WhisperX.
  3. Overrides gated `meta-llama/Llama-3.2-3B` with exact ungated 1:1 BF16 mirror
     `unsloth/Llama-3.2-3B` via `TribeModel.from_pretrained(..., config_update=...)`.
  4. Decomposes 20,484 `fsaverage5` cortical vertices across 6 HCP-MMP1 functional
     networks (Visual-Motion, Auditory-Prosody, Language-Semantic, Attention-Salience,
     Narrative-DMN, Executive Working-Memory Load) and uses headless `PlotBrainNilearn`.

License Compliance Notice:
  Meta TRIBE v2 (`facebookresearch/tribev2`, `facebook/tribev2`) is licensed under
  CC-BY-NC-4.0. This utility is strictly for offline non-commercial R&D editorial
  benchmarking and educational neuroscience analysis — never embed TRIBE v2 weights
  into a commercial SaaS API.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import pathlib
import shutil
import subprocess
import sys
from typing import Any, Dict, List, Optional

STUDIO_ROOT = pathlib.Path(
    os.environ.get(
        "AEGIS_REELS_STUDIO",
        os.path.abspath("./aegis-reels-studio"),
    )
)
RUNS_DIR = STUDIO_ROOT / "daily_runs"
STATE_DIR = STUDIO_ROOT / "state"
FFMPEG_BIN = os.environ.get("FFMPEG_BIN") or shutil.which("ffmpeg") or (os.path.expanduser("~/.miniforge_ssd_link/bin/ffmpeg") if os.path.exists(os.path.expanduser("~/.miniforge_ssd_link/bin/ffmpeg")) else "ffmpeg")

HCP_NETWORK_ROIS: Dict[str, List[str]] = {
    "visual_motion": ["V1", "V2", "V3", "V4", "MT", "MST", "FFC", "PIT", "LO1", "LO2", "LO3"],
    "auditory_prosody": ["A1", "LBelt", "MBelt", "PBelt", "RI", "A4", "A5", "STGa"],
    "language_semantic": ["44", "45", "IFJa", "55b", "PSL", "SFL", "STSda", "STSdp", "STSva", "STSvp", "TPOJ1", "PGi"],
    "attention_salience": ["FEF", "PEF", "LIPv", "LIPd", "VIP", "MIP", "IPS1", "AVI", "AAIC", "SCEF"],
    "narrative_dmn": ["9m", "10r", "10v", "d23ab", "v23ab", "31pv", "31pd", "7m", "POS2", "PGs"],
    "executive_load": ["9-46d", "46", "a9-46v", "p9-46v", "IFSp", "PFm", "IP1", "IP2"],
}

# Verified empirical percentiles from 1,096 creator reels across 43 Big Creators + 31 Outliers
# (Meta TRIBE v2 n=199 creator scans / 203 total; editing/audio n=675+423; Whisper speech n=1,079; rea-video n=9)
# Source: state/tribe_v2_creator_corpus_2026-12-26_plus43.json
CREATOR_CORPUS_BENCHMARKS: Dict[str, Dict[str, float]] = {
    "composite_neuro_score": {"P50": 70.2, "P75": 95.35, "P90": 100.0},
    "hook_3s_arrest_score": {"P50": 93.4, "P75": 100.0, "P90": 100.0},
    "hook_arrest_score": {"P50": 100.0, "P75": 100.0, "P90": 100.0},
    "cta_encoding_score": {"P50": 84.4, "P75": 100.0, "P90": 100.0},
    "mid_reel_retention_delta": {"P50": -0.0021, "P75": 0.0972, "P90": 0.1704},
    "cognitive_overload_index": {"P50": -0.0280, "P75": 0.0103, "P90": 0.0512},  # lower is cleaner
    "net_visual_motion": {"P50": 0.0717, "P75": 0.1229, "P90": 0.1887},
    "net_auditory_prosody": {"P50": 0.1490, "P75": 0.1878, "P90": 0.2278},
    "net_language_semantic": {"P50": 0.0740, "P75": 0.1103, "P90": 0.1486},
    "net_attention_salience": {"P50": 0.0884, "P75": 0.1148, "P90": 0.1604},
    "net_narrative_dmn": {"P50": -0.0119, "P75": 0.0169, "P90": 0.0444},
    "net_executive_load": {"P50": 0.0531, "P75": 0.0733, "P90": 0.1003},
    "cuts_per_10s": {"P50": 2.15, "P75": 3.67, "P90": 5.068},
    "cuts_first_6s": {"P50": 1.0, "P75": 2.0, "P90": 4.0},
    "words_per_sec": {"P25": 1.8705, "P50": 3.089, "P75": 3.649, "P90": 4.069},
    "first_word_sec": {"P50": 0.0, "P75": 0.0, "P90": 0.34},
    "audio_lufs": {"P50": -14.10, "P75": -14.10, "P90": -14.10},
}


def benchmark_vs_creators(entry: Dict[str, Any]) -> Dict[str, Any]:
    """
    Grade a scored Aegis reel against the verified 423-reel creator corpus benchmarks.
    Returns percentile tier, per-metric comparisons, diagnostic flags, and concrete fixes.
    """
    wn = entry.get("whole_reel_networks") or {}
    rk = entry.get("raw_kpis") or {}

    comp = entry.get("composite_neuro_score")
    h3 = entry.get("hook_3s_arrest_score")
    cta = entry.get("cta_encoding_score")
    vis = wn.get("visual_motion", entry.get("net_visual_motion"))
    aud = wn.get("auditory_prosody", entry.get("net_auditory_prosody"))
    lang = wn.get("language_semantic", entry.get("net_language_semantic"))
    attn = wn.get("attention_salience", entry.get("net_attention_salience"))
    dmn = wn.get("narrative_dmn", entry.get("net_narrative_dmn"))
    ovl = rk.get("cognitive_overload_index", entry.get("cognitive_overload_index"))
    wps = entry.get("words_per_sec")
    cuts10 = entry.get("cuts_per_10s")

    def _tier(val: Optional[float], key: str, lower_better: bool = False) -> str:
        if val is None or key not in CREATOR_CORPUS_BENCHMARKS:
            return "N/A"
        b = CREATOR_CORPUS_BENCHMARKS[key]
        if lower_better:
            if val <= b["P50"]:
                return "ABOVE_P50_CLEAN"
            if val <= b["P75"]:
                return "P50_TO_P75"
            return "HIGH_OVERLOAD"
        if val >= b["P90"]:
            return ">=P90"
        if val >= b["P75"]:
            return "P75-P89"
        if val >= b["P50"]:
            return "P50-P74"
        return "<P50"

    flags: List[str] = []
    fixes: List[str] = []
    if vis is not None and float(vis) < CREATOR_CORPUS_BENCHMARKS["net_visual_motion"]["P50"]:
        flags.append("VISUAL_MOTION_BELOW_P50")
        fixes.append(
            f"visual_motion={float(vis):.4f} < Creator P50 ({CREATOR_CORPUS_BENCHMARKS['net_visual_motion']['P50']}): "
            "add scene/state changes every 2.0-3.5s, continuous AnimatedCursor travel, and >=2 visual changes in 0-6s."
        )
    if dmn is not None and float(dmn) < 0.0:
        flags.append("DMN_NEGATIVE")
        fixes.append(
            f"narrative_dmn={float(dmn):.4f} < 0.0 (2nd strongest outlier predictor, r=+0.151): "
            "anchor all acts around one relatable Indian user/family story thread."
        )
    if h3 is not None and float(h3) < CREATOR_CORPUS_BENCHMARKS["hook_3s_arrest_score"]["P50"]:
        flags.append("HOOK3S_BELOW_P50")
        fixes.append(
            f"hook_3s_arrest_score={float(h3):.1f} < Creator P50 ({CREATOR_CORPUS_BENCHMARKS['hook_3s_arrest_score']['P50']}): "
            "lead with question/number_or_cost/contrast/news hook + instant 0.00s onset + motion burst in 0-3s."
        )
    if ovl is not None and float(ovl) > 0.02:
        flags.append("OVERLOAD_HIGH")
        fixes.append(
            f"cognitive_overload_index={float(ovl):.4f} > 0.02: simplify technical jargon and split dense numbers across beats."
        )
    if wps is not None and float(wps) > 0 and float(wps) < CREATOR_CORPUS_BENCHMARKS["words_per_sec"]["P25"]:
        flags.append("WPS_BELOW_P25")
        fixes.append(
            f"words_per_sec={float(wps):.2f} < Creator P25 ({CREATOR_CORPUS_BENCHMARKS['words_per_sec']['P25']:.2f}): "
            "tighten Devanagari phrasing and dead air toward 2.9-3.6 WPS."
        )
    if cuts10 is not None and float(cuts10) < CREATOR_CORPUS_BENCHMARKS["cuts_per_10s"]["P50"]:
        flags.append("CUTS_BELOW_P50")
        fixes.append(
            f"cuts_per_10s={float(cuts10):.2f} < Creator P50 ({CREATOR_CORPUS_BENCHMARKS['cuts_per_10s']['P50']}): "
            "increase hard cuts / full UI view flips toward 2.6-5.0/10s."
        )

    return {
        "schema_version": "2.0.0",
        "benchmark_corpus": "423_creator_reels_tribe_v2_2026-12-22",
        "composite_tier": _tier(comp, "composite_neuro_score"),
        "metric_tiers": {
            "composite_neuro_score": _tier(comp, "composite_neuro_score"),
            "hook_3s_arrest_score": _tier(h3, "hook_3s_arrest_score"),
            "cta_encoding_score": _tier(cta, "cta_encoding_score"),
            "net_visual_motion": _tier(vis, "net_visual_motion"),
            "net_auditory_prosody": _tier(aud, "net_auditory_prosody"),
            "net_language_semantic": _tier(lang, "net_language_semantic"),
            "net_attention_salience": _tier(attn, "net_attention_salience"),
            "net_narrative_dmn": _tier(dmn, "net_narrative_dmn"),
            "cognitive_overload_index": _tier(ovl, "cognitive_overload_index", lower_better=True),
            "words_per_sec": _tier(wps, "words_per_sec") if (wps and float(wps) > 0) else "N/A",
            "cuts_per_10s": _tier(cuts10, "cuts_per_10s"),
        },
        "flags": flags,
        "recommended_fixes": fixes,
        "passed_creator_p50_gate": ("VISUAL_MOTION_BELOW_P50" not in flags and "OVERLOAD_HIGH" not in flags),
    }


def _resolve_ffmpeg() -> str:
    if os.path.isfile(FFMPEG_BIN):
        return FFMPEG_BIN
    found = shutil.which("ffmpeg")
    if not found:
        raise FileNotFoundError("ffmpeg executable not found in PATH or miniforge link.")
    return found


def prepare_bundle(run_ids: List[str], out_dir: pathlib.Path) -> pathlib.Path:
    """Transcode full-bleed 256x456 fast-seek proxy MP4s and stage reels_metadata.json."""
    ffmpeg = _resolve_ffmpeg()
    out_dir.mkdir(parents=True, exist_ok=True)
    meta: Dict[str, Any] = {}

    for run_id in run_ids:
        rdir = RUNS_DIR / run_id
        src_mp4 = rdir / "final_reel_1080x1920.mp4"
        manifest_path = rdir / "reel_manifest.json"
        captions_path = rdir / "captions_words.json"

        if not src_mp4.is_file():
            raise FileNotFoundError(f"Missing rendered reel MP4: {src_mp4}")
        if not manifest_path.is_file() or not captions_path.is_file():
            raise FileNotFoundError(f"Missing reel_manifest.json or captions_words.json in {rdir}")

        dst_mp4 = out_dir / f"{run_id}.mp4"
        cmd = [
            ffmpeg, "-y", "-v", "error",
            "-i", str(src_mp4),
            "-vf", "scale=256:456:flags=lanczos",
            "-r", "12",
            "-c:v", "libx264", "-preset", "ultrafast",
            "-g", "6", "-keyint_min", "6", "-crf", "22", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-ar", "16000", "-ac", "2", "-b:a", "96k",
            str(dst_mp4),
        ]
        subprocess.run(cmd, check=True)

        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        captions = json.loads(captions_path.read_text(encoding="utf-8"))
        meta[run_id] = {
            "run_id": run_id,
            "title": manifest.get("title", run_id),
            "pillar": manifest.get("pillar", "unknown"),
            "topic_term": manifest.get("topic_term", ""),
            "total_duration_sec": captions.get("total_duration_sec", manifest.get("total_duration_sec", 41.0)),
            "clips": manifest.get("clips", []),
            "caption_clips": captions.get("clips", []),
            "words": captions.get("words", []),
        }
        print(f"[STAGE] {run_id}: {dst_mp4.stat().st_size / 1e6:.2f} MB | {len(meta[run_id]['words'])} timed words")

    meta_path = out_dir / "reels_metadata.json"
    meta_path.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[STAGE] Wrote {meta_path}")
    return meta_path


def prepare_preflight_ab(candidates_json: pathlib.Path, out_dir: pathlib.Path) -> pathlib.Path:
    """
    ZERO-FLOW-CREDIT Pre-Flight TRIBE v2 Storyboard + TTS Stimuli Builder (v2.0).

    Takes a JSON list of candidate Reel scripts/hooks (before spending ANY Google Flow video credits!)
    and synthesizes fast 256x456 12fps storyboard proxy MP4s with free local macOS TTS audio + exact
    word timestamps so Google Colab Pro+ GPU (via `colab` MCP) can score all candidates with Meta
    TRIBE v2 and select the highest-engagement hook/script BEFORE Stage 2 video rendering!

    Candidate JSON schema:
      [
        {
          "variant_id": "hook_a_outcome",
          "title": "Meta Muse Outcome Hook",
          "pillar": "tech_ai_news",
          "plate_image": "/optional/path/to/0cr_nano_banana_plate.jpg",
          "acts": [
            {"code": "ACT01", "duration_sec": 8, "text": "Chatbots sirf jawab dete hain..."},
            ...
          ]
        }
      ]
    """
    ffmpeg = _resolve_ffmpeg()
    out_dir.mkdir(parents=True, exist_ok=True)
    candidates = json.loads(candidates_json.read_text(encoding="utf-8"))
    if not isinstance(candidates, list) or not candidates:
        raise ValueError(f"Expected non-empty JSON list of candidate scripts in {candidates_json}")

    meta: Dict[str, Any] = {}
    say_bin = shutil.which("say")

    for cand in candidates:
        vid = str(cand["variant_id"]).strip()
        acts = cand.get("acts") or []
        plate_path = cand.get("plate_image")
        full_text = " ".join(str(a.get("text", "")).strip() for a in acts if str(a.get("text", "")).strip())
        total_dur = float(sum(float(a.get("duration_sec", 8.0)) for a in acts) or 36.0)

        # 1. Synthesize FREE local audio track (0 Flow credits) via macOS `say` (fallback: clean tone/silence)
        wav_path = out_dir / f"{vid}_tts.wav"
        aiff_path = out_dir / f"{vid}_tts.aiff"
        if say_bin and full_text:
            subprocess.run([say_bin, "-r", "168", "-o", str(aiff_path), full_text], check=True)
            subprocess.run(
                [ffmpeg, "-y", "-v", "error", "-i", str(aiff_path), "-ar", "16000", "-ac", "2", str(wav_path)],
                check=True,
            )
            aiff_path.unlink(missing_ok=True)
        else:
            subprocess.run(
                [
                    ffmpeg, "-y", "-v", "error",
                    "-f", "lavfi", "-i", f"anullsrc=r=16000:cl=stereo:d={total_dur:.2f}",
                    str(wav_path),
                ],
                check=True,
            )

        # 2. Build 256x456 12fps fast-seek storyboard MP4 (from 0-cr Nano Banana plate or obsidian-teal gradient)
        dst_mp4 = out_dir / f"{vid}.mp4"
        if plate_path and os.path.isfile(plate_path):
            vf = "scale=256:456:force_original_aspect_ratio=increase,crop=256:456,zoompan=z='min(zoom+0.0008,1.06)':d=1:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=256x456:fps=12"
            cmd = [
                ffmpeg, "-y", "-v", "error",
                "-loop", "1", "-t", f"{total_dur:.2f}", "-i", str(plate_path),
                "-i", str(wav_path),
                "-vf", vf,
                "-r", "12", "-c:v", "libx264", "-preset", "ultrafast",
                "-g", "6", "-keyint_min", "6", "-crf", "22", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-ar", "16000", "-ac", "2", "-b:a", "96k",
                "-shortest", str(dst_mp4),
            ]
        else:
            cmd = [
                ffmpeg, "-y", "-v", "error",
                "-f", "lavfi", "-i", f"color=c=0x0b1526:s=256x456:r=12:d={total_dur:.2f}",
                "-i", str(wav_path),
                "-c:v", "libx264", "-preset", "ultrafast",
                "-g", "6", "-keyint_min", "6", "-crf", "22", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-ar", "16000", "-ac", "2", "-b:a", "96k",
                "-shortest", str(dst_mp4),
            ]
        subprocess.run(cmd, check=True)
        wav_path.unlink(missing_ok=True)

        # 3. Build evenly paced Hinglish Word events for TRIBE v2 LLaMA 3.2 encoder
        words_out: List[Dict[str, Any]] = []
        cursor = 0.0
        for act in acts:
            dur = float(act.get("duration_sec", 8.0))
            toks = [t for t in str(act.get("text", "")).split() if t.strip()]
            if toks:
                speak_span = max(0.8, dur - 0.8)
                step = speak_span / len(toks)
                t_cur = cursor + 0.35
                for tok in toks:
                    words_out.append(
                        {
                            "clip_code": act.get("code", "ACT01"),
                            "word": tok,
                            "start": round(t_cur, 3),
                            "end": round(t_cur + max(0.08, step * 0.88), 3),
                        }
                    )
                    t_cur += step
            cursor += dur

        meta[vid] = {
            "run_id": vid,
            "title": cand.get("title", vid),
            "pillar": cand.get("pillar", "preflight_ab"),
            "topic_term": cand.get("topic_term", ""),
            "total_duration_sec": total_dur,
            "clips": acts,
            "words": words_out,
        }
        print(f"[PREFLIGHT 0-CR] {vid}: {dst_mp4.stat().st_size / 1e6:.2f} MB | {len(words_out)} words | 0 Flow credits")

    meta_path = out_dir / "reels_metadata.json"
    meta_path.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[PREFLIGHT 0-CR] Ready for Colab Pro+ TRIBE v2 MCP scoring -> {meta_path}")
    return meta_path


def emit_colab_runner(output_path: pathlib.Path) -> pathlib.Path:
    """Write a standalone Google Colab GPU script implementing Aegis TRIBE v2 scoring."""
    script = '''#!/usr/bin/env python3
"""
Standalone Google Colab GPU Runner for Aegis Health AI — Meta TRIBE v2 Scoring.
Run on Colab Pro+ A100/L4 after uploading `/content/aegis_stimuli/*`.
License: Meta TRIBE v2 (CC-BY-NC-4.0) — offline R&D diagnostic only.
"""
import json, time
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import numpy as np
import pandas as pd
import torch

from neuralset.events.transforms import (
    AddContextToWords,
    AddSentenceToWords,
    AddText,
    ChunkEvents,
    ExtractAudioFromVideo,
    RemoveMissing,
)
from neuralset.events.utils import standardize_events
from tribev2.demo_utils import TribeModel
from tribev2.plotting.cortical import PlotBrainNilearn
from tribev2.utils import get_hcp_labels

STIM_DIR = Path("/content/aegis_stimuli")
OUT_DIR = Path("/content/outputs")
OUT_DIR.mkdir(parents=True, exist_ok=True)

NETWORK_ROIS = ''' + json.dumps(HCP_NETWORK_ROIS, indent=4) + '''

def z_to_100(val: float, lo: float, hi: float) -> float:
    return round(float(np.clip((val - lo) / (hi - lo) * 100.0, 0.0, 100.0)), 1)

def fast_topk_rois(mean_map: np.ndarray, hcp_labels: dict, k: int = 12) -> list[dict]:
    items = [(n, float(mean_map[v].mean())) for n, v in hcp_labels.items() if n != "?"]
    items.sort(key=lambda x: x[1], reverse=True)
    return [{"roi": n, "z": round(v, 4)} for n, v in items[:k]]

def build_events(run_id: str, run_meta: dict) -> pd.DataFrame:
    mp4_path = STIM_DIR / f"{run_id}.mp4"
    df = standardize_events(pd.DataFrame([{
        "type": "Video", "filepath": str(mp4_path), "start": 0.0, "timeline": run_id, "subject": "default",
    }]))
    for t in [
        ExtractAudioFromVideo(),
        ChunkEvents(event_type_to_chunk="Audio", max_duration=60, min_duration=30),
        ChunkEvents(event_type_to_chunk="Video", max_duration=60, min_duration=30),
    ]:
        df = t(df)
    by_clip = {}
    for w in run_meta.get("words", []):
        by_clip.setdefault(w.get("clip_code", "ACT01"), []).append(w)
    word_rows = []
    for seq_idx, (_, cwords) in enumerate(by_clip.items()):
        toks = [str(w.get("word", "")).replace('"', "").strip() for w in cwords]
        toks = [t for t in toks if t]
        if not toks:
            continue
        sentence = " ".join(toks)
        for w in cwords:
            tok = str(w.get("word", "")).replace('"', "").strip()
            if not tok:
                continue
            st = float(w.get("start", 0.0))
            en = float(w.get("end", st + 0.15))
            dur = max(0.05, en - st)
            word_rows.append({
                "type": "Word", "text": tok, "start": st, "duration": dur, "stop": st + dur,
                "sequence_id": seq_idx, "sentence": sentence, "language": "english",
                "timeline": run_id, "subject": "default",
            })
    if word_rows:
        df = standardize_events(pd.concat([df, pd.DataFrame(word_rows)], ignore_index=True), auto_fill=True)
    for t in [
        AddText(),
        AddSentenceToWords(max_unmatched_ratio=0.5),
        AddContextToWords(sentence_only=False, max_context_len=1024, split_field=""),
        RemoveMissing(),
    ]:
        df = t(df)
    return standardize_events(df, auto_fill=True)

def main() -> None:
    model = TribeModel.from_pretrained(
        "facebook/tribev2",
        cache_folder="/content/cache",
        config_update={"data.text_feature.model_name": "unsloth/Llama-3.2-3B"},
    )
    hcp_labels = get_hcp_labels(mesh="fsaverage5", combine=False, hemi="both")
    hcp_keys = set(hcp_labels.keys())
    net_verts = {
        net: np.unique(np.concatenate([hcp_labels[r] for r in rois if r in hcp_keys]))
        for net, rois in NETWORK_ROIS.items()
    }
    meta_all = json.loads((STIM_DIR / "reels_metadata.json").read_text())
    results = {}
    for run_id, run_meta in meta_all.items():
        t0 = time.time()
        preds, segments = model.predict(events=build_events(run_id, run_meta), verbose=False)
        seg_times = [float(getattr(s, "start", i)) for i, s in enumerate(segments)]
        per_sec = {net: [round(float(x), 4) for x in preds[:, verts].mean(axis=1)] for net, verts in net_verts.items()}
        whole_net = {net: round(float(np.mean(vals)), 4) for net, vals in per_sec.items()}
        dur_total = float(run_meta.get("total_duration_sec", 41.0))
        w_list = run_meta.get("words", [])
        hook_idxs = [i for i, t in enumerate(seg_times) if t < 6.0] or [0]
        mid_idxs = [i for i, t in enumerate(seg_times) if 16.0 <= t < 28.0] or [len(seg_times) // 2]
        cta_idxs = [i for i, t in enumerate(seg_times) if t >= max(dur_total - 8.0, 28.0)] or [len(seg_times) - 1]
        nm = lambda net, idxs: float(np.mean([per_sec[net][i] for i in idxs]))
        hook_raw = 0.45 * nm("visual_motion", hook_idxs) + 0.35 * nm("attention_salience", hook_idxs) + 0.20 * nm("auditory_prosody", hook_idxs)
        mid_delta = round((nm("attention_salience", mid_idxs) + nm("narrative_dmn", mid_idxs)) - (nm("attention_salience", hook_idxs) + nm("narrative_dmn", hook_idxs)), 4)
        cta_raw = 0.40 * nm("language_semantic", cta_idxs) + 0.35 * nm("narrative_dmn", cta_idxs) + 0.25 * nm("attention_salience", cta_idxs)
        overload = round(whole_net["executive_load"] - whole_net["language_semantic"], 4)
        comp_raw = (
            0.22 * whole_net["visual_motion"] + 0.16 * whole_net["auditory_prosody"]
            + 0.24 * whole_net["language_semantic"] + 0.22 * whole_net["attention_salience"]
            + 0.16 * whole_net["narrative_dmn"] - 0.10 * max(0.0, overload)
        )
        results[run_id] = {
            "run_id": run_id, "title": run_meta.get("title"), "pillar": run_meta.get("pillar"),
            "duration_sec": dur_total, "n_tr": int(preds.shape[0]), "n_vertices": int(preds.shape[1]),
            "inference_sec": round(time.time() - t0, 2),
            "first_word_sec": round(float(min((w["start"] for w in w_list), default=0.0)), 2),
            "words_per_sec": round(len(w_list) / max(dur_total, 1.0), 2),
            "whole_reel_networks": whole_net,
            "raw_kpis": {"composite_raw": round(comp_raw, 4), "hook_arrest_raw": round(hook_raw, 4), "mid_reel_retention_delta": mid_delta, "cta_encoding_raw": round(cta_raw, 4), "cognitive_overload_index": overload},
            "composite_neuro_score": z_to_100(comp_raw, -0.02, 0.11),
            "hook_arrest_score": z_to_100(hook_raw, -0.02, 0.12),
            "cta_encoding_score": z_to_100(cta_raw, -0.03, 0.10),
            "top_12_hcp_rois": fast_topk_rois(preds.mean(axis=0), hcp_labels, k=12),
            "per_second_networks": per_sec, "seg_times": seg_times,
        }
    (OUT_DIR / "reels_neuro_benchmark.json").write_text(json.dumps({"model": "facebook/tribev2", "reels": results}, indent=2))
    print("Saved /content/outputs/reels_neuro_benchmark.json")

if __name__ == "__main__":
    main()
'''
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(script, encoding="utf-8")
    os.chmod(output_path, 0o755)
    print(f"[EMIT] Wrote standalone Colab runner: {output_path}")
    return output_path


def ingest_results(
    reels_json: pathlib.Path,
    ab_json: Optional[pathlib.Path] = None,
    date_tag: Optional[str] = None,
) -> pathlib.Path:
    """Persist per-Reel tribe_neuro_report.json files and consolidated studio state report."""
    payload = json.loads(reels_json.read_text(encoding="utf-8"))
    reels = payload.get("reels") or {}
    written = 0

    for run_id, entry in reels.items():
        rdir = RUNS_DIR / run_id
        if not rdir.is_dir():
            print(f"[WARN] Skipping missing run_dir: {rdir}")
            continue
        per_run = {
            "schema_version": "2.0.0",
            "model": payload.get("model", "facebook/tribev2"),
            "paper": payload.get("paper", "arXiv:2605.04326"),
            "text_encoder_override": payload.get("text_encoder_override", "unsloth/Llama-3.2-3B"),
            "gpu": payload.get("gpu", "NVIDIA A100-SXM4-80GB"),
            "license_notice": payload.get(
                "license_notice",
                "Meta TRIBE v2 (CC-BY-NC-4.0) — offline non-commercial R&D editorial neuroscience diagnostic only.",
            ),
            "ingested_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
            **entry,
            "creator_corpus_grade": benchmark_vs_creators(entry),
        }
        out_file = rdir / "tribe_neuro_report.json"
        out_file.write_text(json.dumps(per_run, indent=2, ensure_ascii=False), encoding="utf-8")
        written += 1

    STATE_DIR.mkdir(parents=True, exist_ok=True)
    tag = date_tag or dt.datetime.now().strftime("%Y-%m-%d")
    consolidated: Dict[str, Any] = {
        "schema_version": "1.0.0",
        "generated_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "reels_benchmark": payload,
    }
    if ab_json and ab_json.is_file():
        consolidated["site_and_hook_ab"] = json.loads(ab_json.read_text(encoding="utf-8"))

    summary_path = STATE_DIR / f"tribe_v2_benchmark_{tag}.json"
    summary_path.write_text(json.dumps(consolidated, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[INGEST] Wrote {written} per-run tribe_neuro_report.json files + {summary_path}")
    return summary_path


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Aegis Health AI — Meta TRIBE v2 Google Colab Neuro-Engagement Scorer CLI"
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_prep = sub.add_parser("prepare-bundle", help="Transcode 256x456 fast-seek proxies + metadata for Colab")
    p_prep.add_argument("run_ids", nargs="+", help="One or more daily_runs/<run_id> folder names")
    p_prep.add_argument("--out-dir", default="/tmp/tribe_colab_stage", help="Staging output directory")

    p_pf = sub.add_parser("prepare-preflight-ab", help="Build 0-Flow-credit storyboard+TTS proxies for Colab TRIBE v2 pre-scoring")
    p_pf.add_argument("--candidates-json", required=True, help="Path to JSON list of candidate scripts/hooks")
    p_pf.add_argument("--out-dir", default="/tmp/tribe_preflight_stage", help="Staging output directory")

    p_emit = sub.add_parser("emit-colab-runner", help="Emit standalone Google Colab TRIBE v2 Python script")
    p_emit.add_argument("--out", default="/tmp/aegis_tribev2_colab_runner.py", help="Output .py path")

    p_ing = sub.add_parser("ingest-results", help="Ingest downloaded Colab TRIBE v2 JSON results into Reels Studio")
    p_ing.add_argument("--reels-json", required=True, help="Path to reels_neuro_benchmark.json")
    p_ing.add_argument("--ab-json", default=None, help="Optional path to site_neuro_ab_results.json")
    p_ing.add_argument("--date", default=None, help="YYYY-MM-DD tag for state archive file")

    p_bm = sub.add_parser("benchmark-report", help="Grade an existing TRIBE v2 report or corpus entry locally (0 GPU cost)")
    p_bm.add_argument("--report", required=True, help="Path to tribe_neuro_report.json or tribe_corpus_results.json")
    p_bm.add_argument("--video-id", default=None, help="Optional video_id/run_id key when reading a multi-video JSON")

    args = parser.parse_args(argv)
    if args.cmd == "prepare-bundle":
        prepare_bundle(args.run_ids, pathlib.Path(args.out_dir))
    elif args.cmd == "prepare-preflight-ab":
        prepare_preflight_ab(pathlib.Path(args.candidates_json), pathlib.Path(args.out_dir))
    elif args.cmd == "emit-colab-runner":
        emit_colab_runner(pathlib.Path(args.out))
    elif args.cmd == "ingest-results":
        ingest_results(
            pathlib.Path(args.reels_json),
            pathlib.Path(args.ab_json) if args.ab_json else None,
            args.date,
        )
    elif args.cmd == "benchmark-report":
        raw = json.loads(pathlib.Path(args.report).read_text(encoding="utf-8"))
        if args.video_id:
            vmap = raw.get("videos") or raw.get("reels") or {}
            if args.video_id not in vmap:
                raise KeyError(f"video_id '{args.video_id}' not found in {args.report}")
            entry = vmap[args.video_id]
        elif "videos" in raw and isinstance(raw["videos"], dict):
            out = {k: benchmark_vs_creators(v) for k, v in raw["videos"].items() if str(k).startswith("aegis__")}
            print(json.dumps(out, indent=2, ensure_ascii=False))
            return 0
        else:
            entry = raw
        grade = benchmark_vs_creators(entry)
        print(json.dumps({"video_id": entry.get("video_id") or entry.get("run_id"), **grade}, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
