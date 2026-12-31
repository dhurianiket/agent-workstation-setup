#!/usr/bin/env python3
"""
Aegis Health AI — Idempotent Multi-Reel Batch Production Orchestrator (v3.0)

Runs a sequence of fact-checked reel manifests end-to-end sequentially with ZERO Chrome collisions:
  1. Gate 0 Clinical + Factual Citation Verification (requires verified `fact_check_report.json`)
  2. Stage 2 Google Flow ULTRA 9:16 Generation (`Omni 1.2 Flash`) + Gate 1 HD/MD5 + Gate 2 MAD <= 20.0
  3. Stage 3 Gate 3 `faster-whisper` Speech QA + Typo-Free Hinglish Envelope Alignment
  4. Stage 4 Gate 4 Remotion Full 41s Master (`1080x1920`, `yuv420p bt709`, `-14 LUFS`) + Viral Cover Thumbnail + IG Grid Crop
  5. Stage 5 Approval-Queue Staging (`ready_to_publish/<run_id>/`) & Content Ledger Update

Idempotent: skips any reel whose `ready_to_publish/<run_id>/publish_bundle.json` and `final_reel_1080x1920.mp4` already exist.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import subprocess
import sys
from typing import List

PY_BIN = os.environ.get("PYTHON_BIN") or (os.path.expanduser("~/.miniforge_ssd_link/bin/python3") if os.path.exists(os.path.expanduser("~/.miniforge_ssd_link/bin/python3")) else sys.executable)
SKILL_SCRIPTS = os.path.dirname(os.path.abspath(__file__))
STUDIO_ROOT = os.environ.get("AEGIS_REELS_STUDIO", os.path.abspath("./aegis-reels-studio"))
RENDER_SCRIPT = os.path.join(STUDIO_ROOT, "remotion-engine", "scripts", "render_composite.py")
LEDGER_PATH = os.path.join(STUDIO_ROOT, "state", "content_ledger.json")

sys.path.insert(0, SKILL_SCRIPTS)
import daily_research_engine as dre  # noqa: E402


def run_step(cmd: List[str], label: str) -> None:
    print(f"\n>>> [{label}] {' '.join(cmd)}", flush=True)
    subprocess.run(cmd, check=True)


def verify_fact_check_dossier(run_dir: str, manifest: dict) -> None:
    fc_path = os.path.join(run_dir, "fact_check_report.json")
    if not os.path.isfile(fc_path):
        raise RuntimeError(f"GATE0B_MISSING_FACT_CHECK: {fc_path} not found. Every reel MUST be fact-checked first.")
    with open(fc_path, "r", encoding="utf-8") as f:
        fc = json.load(f)
    claims = fc.get("verified_claims") or []
    if len(claims) < 2 or not fc.get("all_claims_verified"):
        raise RuntimeError(f"GATE0B_UNVERIFIED_CLAIMS: {fc_path} failed claim verification.")
    rules = dre.load_json(os.path.join(STUDIO_ROOT, "config", "curriculum_banks.json"))["safety_rules"]
    ok, errs = dre.run_gate0_clinical_audit(manifest, rules)
    if not ok:
        raise RuntimeError(f"GATE0_AUDIT_FAILED: {errs}")
    print(f"[GATE 0 + 0B PASS] {manifest['slug']} | {len(claims)} verified primary claims", flush=True)


def process_single_reel(
    run_id: str,
    force: bool = False,
    flow_account: str = "ultra",
    publish_mode: str = "approval_queue",
    regenerate_plates: bool = False,
) -> None:
    run_dir = os.path.join(STUDIO_ROOT, "daily_runs", run_id)
    manifest_path = os.path.join(run_dir, "reel_manifest.json")
    if not os.path.isfile(manifest_path):
        raise FileNotFoundError(f"Missing manifest: {manifest_path}")

    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    final_mp4 = os.path.join(run_dir, "final_reel_1080x1920.mp4")
    ready_bundle = os.path.join(STUDIO_ROOT, "ready_to_publish", run_id, "publish_bundle.json")
    if not force and os.path.isfile(final_mp4) and os.path.getsize(final_mp4) > 5_000_000 and os.path.isfile(ready_bundle):
        print(f"[SKIP DONE] {run_id} already rendered & staged -> {final_mp4}", flush=True)
        return

    print(f"\n==================================================================", flush=True)
    print(f"PRODUCING REEL: {run_id} | {manifest['title']}", flush=True)
    print(f"==================================================================", flush=True)

    verify_fact_check_dossier(run_dir, manifest)

    comp_name = str(manifest.get("composition") or "")
    prod_tier = str(manifest.get("production_tier") or "")
    is_talking_duo = comp_name == "AegisTalkingDuoReel"
    is_pure_3d = comp_name == "AegisPure3DCinemaReel"
    is_v181_hybrid = comp_name in ("AegisV180MultiEngineCinemaReel", "AegisV181MultiEngineCinemaReel") or prod_tier.startswith("tier_v18")

    if is_v181_hybrid:
        veo_jobs_path = os.path.join(run_dir, "veo_jobs.json")
        if os.path.isfile(veo_jobs_path):
            run_step(
                [
                    PY_BIN,
                    os.path.join(SKILL_SCRIPTS, "flow_9x16_reel_engine.py"),
                    "--flow-account",
                    flow_account,
                    "--strict-account",
                    "--max-reel-credits",
                    "65",
                    "--animate-plates-json",
                    veo_jobs_path,
                ],
                f"{run_id} | Stage 2 Flow ULTRA Veo 3.1 Lite 9:16 B-Rolls",
            )
        voices_dir = os.path.join(run_dir, "lemo_film", "voices")
        if force or not os.path.isfile(os.path.join(voices_dir, "B01.wav")):
            run_step(
                [
                    PY_BIN,
                    os.path.join(SKILL_SCRIPTS, "gemini_voice_studio.py"),
                    "--run-dir",
                    run_dir,
                    "--model",
                    "gemini-3.8-flash-tts",
                    "--lead-in",
                    "0.0",
                    "--gap",
                    "0.06",
                    "--outro-tail",
                    "0.25",
                ],
                f"{run_id} | Stage 2.5 Regional hi-IN Dual-Voice TTS",
            )
        run_step(
            [PY_BIN, os.path.join(SKILL_SCRIPTS, "v181_protransition_hybrid_engine.py"), "--run-dir", run_dir],
            f"{run_id} | Stage 4 v18.1 Zero-Drift ProTransitionCraft 14-Engine Master",
        )
        run_step(
            [PY_BIN, os.path.join(SKILL_SCRIPTS, "verify_reel_edit_qa.py"), "--run-dir", run_dir],
            f"{run_id} | Gate 5 v5.7 Pre-Publish QA",
        )
        run_step(
            [
                PY_BIN,
                os.path.join(SKILL_SCRIPTS, "publish_reel_multiplatform.py"),
                "--manifest",
                manifest_path,
                "--mode",
                publish_mode,
            ],
            f"{run_id} | Stage 5 Staging ({publish_mode})",
        )
        if os.path.isfile(LEDGER_PATH):
            with open(LEDGER_PATH, "r", encoding="utf-8") as f:
                ledger = json.load(f)
            if manifest["slug"] not in ledger["covered_slugs"]:
                ledger["covered_slugs"].append(manifest["slug"])
            ledger["last_updated"] = dt.datetime.now(dt.timezone.utc).isoformat()
            with open(LEDGER_PATH, "w", encoding="utf-8") as f:
                json.dump(ledger, f, indent=2, ensure_ascii=False)
        print(f"=== COMPLETED V18.1 HYBRID REEL: {run_id} -> {final_mp4} ===", flush=True)
        return

    if is_pure_3d:
        # Stage 2A (v13.0 doorlessai/explainer-video Unified Hybrid Bridge — $0 Flow cr Three.js/Canvas 9:16):
        assets_dir = os.path.join(run_dir, "05_assets")
        explainer_html = os.path.join(assets_dir, "explainer_scene.html")
        ev_cfg = manifest.get("explainer_video") or {}
        if os.path.isfile(explainer_html):
            ev_cmd = [
                PY_BIN,
                os.path.join(SKILL_SCRIPTS, "explainer_video_bridge.py"),
                "--run-dir",
                run_dir,
                "--target",
                explainer_html,
            ]
            if ev_cfg.get("poster_sec") is not None:
                ev_cmd.extend(["--poster-sec", str(ev_cfg["poster_sec"])])
            else:
                ev_cmd.append("--auto-poster")
            if ev_cfg.get("keep_aegis_labels"):
                ev_cmd.append("--keep-aegis-labels")
            run_step(
                ev_cmd,
                f"{run_id} | Stage 2A doorlessai/explainer-video 9:16 Three.js Master ($0 cr)",
            )
        # Stage 2B (v12.0 Pure 3D Cinema): Generate living 8s Veo 3.1 - Lite 3D scenes (5 cr/shot) if spec JSON present
        for job_fname in ("veo_pure3d_jobs.json", "veo_3d_jobs.json"):
            job_json = os.path.join(assets_dir, job_fname)
            if os.path.isfile(job_json):
                run_step(
                    [
                        PY_BIN,
                        os.path.join(SKILL_SCRIPTS, "flow_9x16_reel_engine.py"),
                        "--flow-account",
                        flow_account,
                        "--strict-account",
                        "--max-reel-credits",
                        "80",
                        "--animate-plates-json",
                        job_json,
                    ],
                    f"{run_id} | Stage 2 Pure 3D Veo 3.1 Lite ({job_fname})",
                )
        # Synthesize Regional hi-IN voiceover if captions_words.json missing or --force
        if force or not os.path.isfile(os.path.join(run_dir, "captions_words.json")):
            run_step(
                [
                    PY_BIN,
                    os.path.join(SKILL_SCRIPTS, "gemini_voice_studio.py"),
                    "--run-dir",
                    run_dir,
                    "--lead-in",
                    "0.0",
                    "--gap",
                    "0.06",
                    "--outro-tail",
                    "0.25",
                ],
                f"{run_id} | Stage 2.5 Gemini 3.8 Regional hi-IN TTS",
            )

    if is_talking_duo:
        # Verify all 3 custom studio plates exist; auto-generate via Google Flow ULTRA Nano Banana 3 (0 credits) if missing
        plates_dir = os.path.join(run_dir, "plates")
        required_plates = (
            "plate_aniket_sentinel_1080x1920.jpg",
            "plate_meera_sentinel_1080x1920.jpg",
            "plate_duo_sentinel_1080x1920.jpg",
        )
        missing_plates = [p for p in required_plates if not os.path.isfile(os.path.join(plates_dir, p))]
        if regenerate_plates or missing_plates:
            plate_cmd = [
                PY_BIN,
                os.path.join(SKILL_SCRIPTS, "flow_9x16_reel_engine.py"),
                "--flow-account",
                flow_account,
                "--generate-plates-for-manifest",
                manifest_path,
            ]
            if regenerate_plates:
                plate_cmd.append("--force-plates")
            run_step(plate_cmd, f"{run_id} | Stage 1.5 Flow Nano Banana 3 Plates (0 cr)")
        for pname in required_plates:
            pp = os.path.join(plates_dir, pname)
            if not os.path.isfile(pp):
                raise FileNotFoundError(f"Missing per-video studio plate after Nano Banana 3 generation: {pp}")

        # Stage 2: Google Flow ULTRA 9:16 Generation (only init new project if clips dir is empty)
        clips_dir = os.path.join(run_dir, "clips")
        existing_clips = (
            [f for f in os.listdir(clips_dir) if not f.startswith(".") and f.endswith(".mp4")]
            if os.path.isdir(clips_dir)
            else []
        )
        flow_cmd = [
            PY_BIN,
            os.path.join(SKILL_SCRIPTS, "flow_9x16_reel_engine.py"),
            "--flow-account",
            flow_account,
            "--strict-account",
            "--manifest",
            manifest_path,
        ]
        if len(existing_clips) < 4:
            flow_cmd.append("--init-project")
        run_step(flow_cmd, f"{run_id} | Stage 2 Flow ({flow_account.upper()})")

        # Stage 2C (v13.0): Optional $0 doorlessai/explainer-video Three.js 3D proof clip for ACT02
        duo_proof_html = os.path.join(run_dir, "05_assets", "explainer_duo_proof.html")
        if os.path.isfile(duo_proof_html):
            run_step(
                [
                    PY_BIN,
                    os.path.join(SKILL_SCRIPTS, "explainer_video_bridge.py"),
                    "--run-dir",
                    run_dir,
                    "--target",
                    duo_proof_html,
                    "--duo-proof-clip",
                ],
                f"{run_id} | Stage 2C doorlessai/explainer-video ACT02 3D Proof ($0 cr)",
            )

    # Stage 2.9: Gate 2.9 Dead-Air Auto-Trimmer + 48kHz Stereo Micro-SFX Studio (idempotent, backs up raw_untrimmed/)
    run_step(
        [PY_BIN, os.path.join(SKILL_SCRIPTS, "trim_and_sfx_studio.py"), "--run-dir", run_dir, "--language", "hi"],
        f"{run_id} | Gate 2.9 Trim & SFX",
    )

    # Stage 3: Gate 3 faster-whisper Speech QA + Clean Hinglish Envelope Alignment
    run_step(
        [PY_BIN, os.path.join(SKILL_SCRIPTS, "whisper_sync_qa.py"), "--manifest", manifest_path, "--language", "hi"],
        f"{run_id} | Gate 3 Whisper Sync",
    )

    # Stage 3.5: Speech-Safe Beat-Sync Director v8.0 (never slices inside spoken words!)
    run_step(
        [PY_BIN, os.path.join(SKILL_SCRIPTS, "beat_sync_director.py"), "--run-dir", run_dir, "--snap-manifest"],
        f"{run_id} | Stage 3.5 Speech-Safe Beat Sync",
    )

    # Stage 4: Gate 4 Remotion Full 41s Master + Viral Cover Thumbnail + IG Grid Preview
    run_step([PY_BIN, RENDER_SCRIPT, "--manifest", manifest_path], f"{run_id} | Gate 4 Remotion Master")

    # Stage 4.5: Gate 5 Pre-Publish Edit, Technical & Fact-Check QA (blocks staging/publishing on failure)
    run_step(
        [PY_BIN, os.path.join(SKILL_SCRIPTS, "verify_reel_edit_qa.py"), "--run-dir", run_dir],
        f"{run_id} | Gate 5 Edit & Fact QA",
    )

    # Stage 5: Approval-Queue Staging (or configured publish_mode)
    run_step(
        [
            PY_BIN,
            os.path.join(SKILL_SCRIPTS, "publish_reel_multiplatform.py"),
            "--manifest",
            manifest_path,
            "--mode",
            publish_mode,
        ],
        f"{run_id} | Stage 5 Staging ({publish_mode})",
    )

    # Update ledger idempotently
    if os.path.isfile(LEDGER_PATH):
        with open(LEDGER_PATH, "r", encoding="utf-8") as f:
            ledger = json.load(f)
        if manifest["slug"] not in ledger["covered_slugs"]:
            ledger["covered_slugs"].append(manifest["slug"])
        ledger["last_updated"] = dt.datetime.now(dt.timezone.utc).isoformat()
        with open(LEDGER_PATH, "w", encoding="utf-8") as f:
            json.dump(ledger, f, indent=2, ensure_ascii=False)

    print(f"=== COMPLETED REEL: {run_id} -> {final_mp4} ===", flush=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="Aegis Health AI Batch Reels Production Orchestrator (v3.4)")
    parser.add_argument("run_ids", nargs="*", help="Run folder names under daily_runs/ (e.g. s01_03_mcp_usb_c ...)")
    parser.add_argument("--only", nargs="+", default=[], help="Optional explicit run folder names under daily_runs/")
    parser.add_argument("--force", action="store_true", help="Re-render even if final MP4 already exists")
    parser.add_argument("--regenerate-plates", action="store_true", help="Force regenerate studio plates via Google Flow Nano Banana 3 (0 credits)")
    parser.add_argument(
        "--flow-account",
        "--flow-profile",
        dest="flow_account",
        choices=("pro", "ultra", "auto"),
        default=os.environ.get("AEGIS_FLOW_ACCOUNT", "ultra"),
        help="Google Flow account profile: 'ultra' (<your-google-account>, PRIMARY 10,050 cr, Watermark OFF) or 'pro' (<your-google-account> backup)",
    )
    parser.add_argument(
        "--publish-mode",
        choices=("approval_queue", "autopublish", "dry_run"),
        default="approval_queue",
        help="Stage 5 publishing mode (default: approval_queue)",
    )
    args = parser.parse_args()

    target_ids = list(args.only) if args.only else list(args.run_ids)
    if not target_ids:
        parser.error("Provide positional run_ids or --only <run_id ...>")

    completed = []
    failed = []
    for rid in target_ids:
        try:
            process_single_reel(
                rid,
                force=args.force,
                flow_account=args.flow_account,
                publish_mode=args.publish_mode,
                regenerate_plates=args.regenerate_plates,
            )
            completed.append(rid)
        except Exception as exc:
            print(f"[ERROR] Failed {rid}: {exc}", file=sys.stderr, flush=True)
            failed.append((rid, str(exc)))

    print(f"\n=== BATCH SUMMARY: Completed={len(completed)}/{len(target_ids)} | Failed={failed} ===", flush=True)
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
