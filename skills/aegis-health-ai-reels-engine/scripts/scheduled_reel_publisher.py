#!/usr/bin/env python3
"""
Aegis Health AI — Staggered Optimal-Reach IST Reels Scheduler & Publisher (v1.0)

Polls `aegis-reels-studio/state/publish_schedule_queue.json` (driven every 15 min by LaunchAgent
`ai.aegis.reels.scheduler.plist`), enforces:
  1. External SSD mount safety (exits 0 non-fatally if SSD is unplugged)
  2. Optimal India Reels spacing (minimum 90-minute gap between consecutive live posts)
  3. Staleness guard (ignores overdue entries older than 18 hours so wake-from-sleep never causes a burst)
  4. Mandatory Gate 5 Pre-Publish Edit & Fact QA (`verify_reel_edit_qa.verify_reel`) right before publishing
  5. Safe idempotent Instagram Reels + Facebook Reels local binary upload via `publish_reel_multiplatform.py`

CLI Modes:
  --check-due         Check queue and publish at most 1 due READY_SCHEDULED reel (default)
  --list              Print current schedule queue table in IST
  --approve <ids...>  Promote rendered, Gate-5-verified run_id(s) to READY_SCHEDULED
  --dry-run           Simulate due checks without calling Meta APIs
"""
from __future__ import annotations

import argparse
import datetime as dt
import fcntl
import json
import os
import sys
from typing import Any, Dict, List, Optional
from zoneinfo import ZoneInfo

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

STUDIO_ROOT = os.environ.get(
    "AEGIS_REELS_STUDIO",
    os.path.abspath("./aegis-reels-studio"),
)
QUEUE_PATH = os.path.join(STUDIO_ROOT, "state", "publish_schedule_queue.json")
LOCK_PATH = os.path.join(STUDIO_ROOT, "state", ".publish_schedule_queue.lock")
READY_DIR = os.path.join(STUDIO_ROOT, "ready_to_publish")
IST_TZ = ZoneInfo("Asia/Kolkata")
STALE_HOURS = 18.0


def _atomic_write_json(path: str, data: Any) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = f"{path}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    os.replace(tmp, path)


def _load_queue() -> Dict[str, Any]:
    if not os.path.isfile(QUEUE_PATH):
        return {
            "version": "1.0.0",
            "timezone": "Asia/Kolkata",
            "min_gap_minutes": 90,
            "last_published_at_ist": None,
            "items": [],
        }
    with open(QUEUE_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def _parse_iso_ist(val: Optional[str]) -> Optional[dt.datetime]:
    if not val:
        return None
    try:
        parsed = dt.datetime.fromisoformat(val)
        return parsed.astimezone(IST_TZ) if parsed.tzinfo else parsed.replace(tzinfo=IST_TZ)
    except Exception:
        return None


def print_queue_list(queue: Dict[str, Any]) -> None:
    items = queue.get("items") or []
    print(
        f"=== AEGIS STAGGERED PUBLISH QUEUE ({len(items)} items | min_gap={queue.get('min_gap_minutes', 90)}m | "
        f"last_published={queue.get('last_published_at_ist')}) ===",
        flush=True,
    )
    for it in items:
        sched = it.get("scheduled_ist", "?")
        status = it.get("status", "?")
        mtype = it.get("media_type") or "REEL"
        qa = "QA:PASS" if it.get("qa_passed") else "QA:PENDING"
        print(f"  [{status:22s}] {sched} | {mtype:8s} | {it.get('run_id')} | {it.get('pillar')} | {qa} | {it.get('title', '')[:44]}", flush=True)


def schedule_carousel(queue: Dict[str, Any], bundle_path: str, at_ist: str, dry_run: bool) -> int:
    abs_bp = os.path.abspath(bundle_path)
    if not os.path.isfile(abs_bp):
        print(f"[ERR] Carousel bundle not found: {abs_bp}", file=sys.stderr)
        return 1
    sched_dt = _parse_iso_ist(at_ist)
    if sched_dt is None:
        print(f"[ERR] Invalid --at ISO IST timestamp: {at_ist}", file=sys.stderr)
        return 1
    with open(abs_bp, "r", encoding="utf-8") as f:
        bundle = json.load(f)
    if bundle.get("status") == "PUBLISHED":
        print(f"[SKIP] Carousel already PUBLISHED: {bundle.get('slug')}", flush=True)
        return 0
    slide_paths = bundle.get("slide_paths") or []
    if len(slide_paths) < 2 or not all(os.path.isfile(sp) for sp in slide_paths):
        print(f"[ERR] Carousel missing slides in {abs_bp}", file=sys.stderr)
        return 1
    hashtags = bundle.get("hashtags") or []
    if not (3 <= len(hashtags) <= 5):
        print(f"[ERR] Carousel requires 3..5 hashtags, got {len(hashtags)}", file=sys.stderr)
        return 1

    slug = str(bundle.get("slug") or os.path.basename(os.path.dirname(abs_bp)))
    run_id = f"carousel_{slug}"
    title_line = str(bundle.get("caption") or slug).splitlines()[0][:120]
    entry: Dict[str, Any] = {
        "run_id": run_id,
        "slug": slug,
        "media_type": "CAROUSEL",
        "bundle_path": abs_bp,
        "run_dir": os.path.dirname(abs_bp),
        "title": title_line,
        "pillar": str(bundle.get("pillar") or "lab_literacy"),
        "scheduled_ist": sched_dt.isoformat(),
        "qa_passed": True,
        "status": "READY_SCHEDULED",
        "updated_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
    }
    items = queue.setdefault("items", [])
    existing_idx = next((i for i, it in enumerate(items) if it.get("run_id") == run_id), None)
    if existing_idx is not None:
        items[existing_idx] = entry
    else:
        items.append(entry)
    items.sort(key=lambda x: str(x.get("scheduled_ist") or ""))
    if not dry_run:
        queue["updated_at_utc"] = dt.datetime.now(dt.timezone.utc).isoformat()
        _atomic_write_json(QUEUE_PATH, queue)
    print(f"[CAROUSEL SCHEDULED] {run_id} -> {sched_dt.isoformat()} ({len(slide_paths)} slides)", flush=True)
    return 0


def prune_stale_planned(queue: Dict[str, Any], dry_run: bool) -> int:
    now_ist = dt.datetime.now(IST_TZ)
    kept: List[Dict[str, Any]] = []
    pruned: List[str] = []
    for it in queue.get("items") or []:
        if it.get("status") == "PLANNED":
            sched_dt = _parse_iso_ist(it.get("scheduled_ist"))
            rdir = str(it.get("run_dir") or "")
            has_video = bool(rdir and os.path.isfile(os.path.join(rdir, "final_reel_1080x1920.mp4")))
            is_old = sched_dt is None or (now_ist - sched_dt).total_seconds() > (STALE_HOURS * 3600.0) or (
                not has_video and sched_dt <= now_ist
            )
            if is_old:
                pruned.append(str(it.get("run_id") or "?"))
                continue
        kept.append(it)
    print(f"[PRUNE STALE PLANNED] Removed {len(pruned)} unrendered/stale PLANNED rows: {pruned}", flush=True)
    if not dry_run and pruned:
        queue["items"] = kept
        queue["updated_at_utc"] = dt.datetime.now(dt.timezone.utc).isoformat()
        _atomic_write_json(QUEUE_PATH, queue)
    return 0


def cancel_runs(queue: Dict[str, Any], run_ids: List[str], reason: str, dry_run: bool) -> int:
    by_id = {it["run_id"]: it for it in (queue.get("items") or []) if isinstance(it, dict) and it.get("run_id")}
    errors = 0
    for rid in run_ids:
        entry = by_id.get(rid)
        if not entry:
            print(f"[ERR] run_id not found in publish_schedule_queue.json: {rid}", file=sys.stderr)
            errors += 1
            continue
        entry["status"] = "CANCELLED_DUPLICATE"
        entry["cancel_reason"] = reason
        entry["updated_at_utc"] = dt.datetime.now(dt.timezone.utc).isoformat()
        print(f"[CANCELLED_DUPLICATE] {rid} ({reason})", flush=True)
    if not dry_run:
        queue["updated_at_utc"] = dt.datetime.now(dt.timezone.utc).isoformat()
        _atomic_write_json(QUEUE_PATH, queue)
    return 1 if errors else 0


def approve_runs(queue: Dict[str, Any], run_ids: List[str], dry_run: bool) -> int:
    import topic_dedup_guard as dedup  # noqa: E402
    import verify_reel_edit_qa  # noqa: E402

    by_id = {it["run_id"]: it for it in (queue.get("items") or []) if isinstance(it, dict) and it.get("run_id")}
    errors = 0
    for rid in run_ids:
        entry = by_id.get(rid)
        if not entry:
            print(f"[ERR] run_id not found in publish_schedule_queue.json: {rid}", file=sys.stderr)
            errors += 1
            continue
        run_dir = entry["run_dir"]
        manifest_path = os.path.join(run_dir, "reel_manifest.json")
        m_urls: List[str] = []
        topic_term = ""
        if os.path.isfile(manifest_path):
            try:
                m = json.load(open(manifest_path, "r", encoding="utf-8"))
                m_urls = [str(s.get("url") or "") for s in (m.get("sources") or []) if s.get("url")]
                topic_term = str(m.get("topic_term") or "")
            except Exception:
                pass
        dup = dedup.check_topic_duplicate(
            slug=entry.get("slug") or rid,
            title=entry.get("title") or "",
            topic_term=topic_term,
            urls=m_urls,
            exclude_run_id=rid,
            exclude_self_slug_in_ledger=True,
            refresh_live=True,
        )
        if dup.get("is_duplicate"):
            entry["status"] = "BLOCKED_DUPLICATE"
            entry["duplicate_reason"] = f"{dup['reason']} via {dup['matched_source']}"
            print(f"[DUPLICATE BLOCKED] Cannot approve {rid}: {entry['duplicate_reason']}", file=sys.stderr)
            errors += 1
            continue
        qa = verify_reel_edit_qa.verify_reel(run_dir, write_grid=True)
        if not qa.get("passed"):
            entry["status"] = "QA_FAILED"
            entry["qa_passed"] = False
            entry["qa_errors"] = qa.get("errors", [])
            print(f"[GATE 5 FAIL] Cannot approve {rid}: {qa.get('errors')}", file=sys.stderr)
            errors += 1
            continue
        entry["qa_passed"] = True
        entry.pop("qa_errors", None)
        entry["status"] = "READY_SCHEDULED"
        entry["approved_at_ist"] = dt.datetime.now(IST_TZ).isoformat()
        print(f"[APPROVED -> READY_SCHEDULED] {rid} @ {entry.get('scheduled_ist')}", flush=True)
        sched_slot = entry.get("scheduled_ist")
        if sched_slot:
            for other in (queue.get("items") or []):
                if not isinstance(other, dict) or other.get("run_id") == rid:
                    continue
                if (
                    other.get("status") == "PLANNED"
                    and not other.get("qa_passed")
                    and other.get("scheduled_ist") == sched_slot
                ):
                    other_rdir = str(other.get("run_dir") or "")
                    has_mp4 = bool(other_rdir and os.path.isfile(os.path.join(other_rdir, "final_reel_1080x1920.mp4")))
                    if not has_mp4:
                        other["status"] = "CANCELLED_DUPLICATE"
                        other["cancel_reason"] = f"Auto-cancelled colliding unrendered PLANNED slot upon approval of {rid}"
                        other["updated_at_utc"] = dt.datetime.now(dt.timezone.utc).isoformat()
                        print(f"[AUTO-CANCELLED COLLISION] {other.get('run_id')} @ {sched_slot}", flush=True)

    if not dry_run:
        queue["updated_at_utc"] = dt.datetime.now(dt.timezone.utc).isoformat()
        _atomic_write_json(QUEUE_PATH, queue)
    return 1 if errors else 0


def check_and_publish_due(queue: Dict[str, Any], platforms: List[str], dry_run: bool) -> int:
    import publish_reel_multiplatform as pub  # noqa: E402
    import topic_dedup_guard as dedup  # noqa: E402
    import verify_reel_edit_qa  # noqa: E402

    now_ist = dt.datetime.now(IST_TZ)
    min_gap = float(queue.get("min_gap_minutes", 90))
    last_pub = _parse_iso_ist(queue.get("last_published_at_ist"))
    if last_pub is not None:
        elapsed_min = (now_ist - last_pub).total_seconds() / 60.0
        if elapsed_min < min_gap:
            print(
                f"[SPACING GUARD] Last Reel published {elapsed_min:.1f}m ago (< {min_gap:.0f}m min gap). Waiting.",
                flush=True,
            )
            return 0

    due_candidate: Optional[Dict[str, Any]] = None
    for entry in queue.get("items") or []:
        if entry.get("status") != "READY_SCHEDULED":
            continue
        sched_dt = _parse_iso_ist(entry.get("scheduled_ist"))
        if sched_dt is None:
            continue
        age_hours = (now_ist - sched_dt).total_seconds() / 3600.0
        if age_hours < 0:
            continue
        if age_hours > STALE_HOURS:
            print(f"[SKIP STALE] {entry['run_id']} scheduled {age_hours:.1f}h ago (> {STALE_HOURS:.0f}h window).", flush=True)
            continue
        due_candidate = entry
        break

    if not due_candidate:
        print(f"[IDLE] No READY_SCHEDULED Reels due at {now_ist.strftime('%Y-%m-%d %H:%M IST')}.", flush=True)
        return 0

    rid = due_candidate["run_id"]
    if due_candidate.get("media_type") == "CAROUSEL":
        from pathlib import Path
        import carousel_studio  # noqa: E402

        c_bundle = str(due_candidate.get("bundle_path") or "")
        if not c_bundle or not os.path.isfile(c_bundle):
            print(f"[SKIP MISSING CAROUSEL] {rid} missing bundle_path={c_bundle}", flush=True)
            return 0
        with open(c_bundle, "r", encoding="utf-8") as cf:
            c_obj = json.load(cf)
        c_slides = c_obj.get("slide_paths") or []
        if len(c_slides) < 2 or not all(os.path.isfile(sp) for sp in c_slides):
            print(f"[SKIP MISSING SLIDES] {rid} has missing slide file(s)", flush=True)
            return 0
        if dry_run:
            print(
                f"[DRY-RUN DUE CAROUSEL] Would publish {rid} (scheduled {due_candidate['scheduled_ist']}) to {platforms}",
                flush=True,
            )
            return 0
        c_res = carousel_studio.publish_carousel_multiplatform(Path(c_bundle), platforms=platforms)
        due_candidate["last_publish_result"] = c_res
        due_candidate["updated_at_utc"] = dt.datetime.now(dt.timezone.utc).isoformat()
        c_errs = c_res.get("errors") or []
        if c_res.get("status") in ("PUBLISHED", "ALREADY_PUBLISHED") and not c_errs:
            due_candidate["status"] = "PUBLISHED"
            due_candidate["published_at_ist"] = now_ist.isoformat()
            due_candidate.pop("retry_count", None)
            queue["last_published_at_ist"] = now_ist.isoformat()
            print(f"[PUBLISHED CAROUSEL] {rid} @ {now_ist.strftime('%H:%M IST')} -> {c_res.get('published')}", flush=True)
        else:
            err_blob = " ".join(str(e) for e in c_errs)
            is_transient = any(
                tok in err_blob
                for tok in (
                    "NameResolutionError",
                    "Failed to resolve",
                    "TimeoutError",
                    "ReadTimeout",
                    "ConnectTimeout",
                    "Connection aborted",
                    "ConnectionError",
                    "RemoteDisconnected",
                    "HTTP 502",
                    "HTTP 503",
                    "HTTP 504",
                )
            )
            retries = int(due_candidate.get("retry_count") or 0)
            if is_transient and retries < 6:
                due_candidate["retry_count"] = retries + 1
                due_candidate["status"] = "READY_SCHEDULED"
                print(f"[TRANSIENT RETRY {retries + 1}/6] {rid} kept READY_SCHEDULED: {c_errs}", file=sys.stderr, flush=True)
            else:
                due_candidate["status"] = "PUBLISH_ERROR"
                print(f"[PUBLISH CAROUSEL ERR] {rid}: {c_errs}", file=sys.stderr, flush=True)
        queue["updated_at_utc"] = dt.datetime.now(dt.timezone.utc).isoformat()
        _atomic_write_json(QUEUE_PATH, queue)
        return 0 if not c_errs else 1

    run_dir = due_candidate["run_dir"]
    video_path = os.path.join(run_dir, "final_reel_1080x1920.mp4")
    manifest_path = os.path.join(run_dir, "reel_manifest.json")
    cover_path = os.path.join(run_dir, "cover_thumbnail_1080x1920.jpg")

    if not os.path.isfile(video_path) or not os.path.isfile(manifest_path):
        print(f"[SKIP UNRENDERED] {rid} missing final_reel_1080x1920.mp4 or reel_manifest.json", flush=True)
        return 0

    # Mandatory live IG/FB + semantic anti-duplicate gate right before publishing
    m_urls: List[str] = []
    topic_term = ""
    try:
        m_obj = json.load(open(manifest_path, "r", encoding="utf-8"))
        m_urls = [str(s.get("url") or "") for s in (m_obj.get("sources") or []) if s.get("url")]
        topic_term = str(m_obj.get("topic_term") or "")
    except Exception:
        pass
    dup = dedup.check_topic_duplicate(
        slug=due_candidate.get("slug") or rid,
        title=due_candidate.get("title") or "",
        topic_term=topic_term,
        urls=m_urls,
        exclude_run_id=rid,
        exclude_self_slug_in_ledger=True,
        refresh_live=True,
    )
    if dup.get("is_duplicate"):
        due_candidate["status"] = "BLOCKED_DUPLICATE"
        due_candidate["duplicate_reason"] = f"{dup['reason']} via {dup['matched_source']}"
        due_candidate["updated_at_utc"] = dt.datetime.now(dt.timezone.utc).isoformat()
        if not dry_run:
            _atomic_write_json(QUEUE_PATH, queue)
        print(
            f"[DUPLICATE BLOCKED] Refusing to publish {rid}: {due_candidate['duplicate_reason']}",
            file=sys.stderr,
            flush=True,
        )
        return 0

    qa = verify_reel_edit_qa.verify_reel(run_dir, write_grid=True)
    if not qa.get("passed"):
        due_candidate["status"] = "QA_FAILED"
        due_candidate["qa_passed"] = False
        due_candidate["qa_errors"] = qa.get("errors", [])
        due_candidate["updated_at_utc"] = dt.datetime.now(dt.timezone.utc).isoformat()
        if not dry_run:
            _atomic_write_json(QUEUE_PATH, queue)
        print(f"[GATE 5 BLOCKED] {rid} failed pre-publish QA: {qa.get('errors')}", file=sys.stderr, flush=True)
        return 1

    due_candidate["qa_passed"] = True
    if dry_run:
        print(
            f"[DRY-RUN DUE] Would publish {rid} (scheduled {due_candidate['scheduled_ist']}) to {platforms} [GATE 5 PASS]",
            flush=True,
        )
        return 0

    bundle_path = os.path.join(READY_DIR, rid, "publish_bundle.json")
    needs_refresh = not os.path.isfile(bundle_path)
    if not needs_refresh:
        b_mtime = os.path.getmtime(bundle_path)
        if os.path.getmtime(manifest_path) > b_mtime or (
            os.path.isfile(cover_path) and os.path.getmtime(cover_path) > b_mtime
        ):
            needs_refresh = True
    if needs_refresh:
        with open(manifest_path, "r", encoding="utf-8") as f:
            manifest = json.load(f)
        bundle_path = pub.write_approval_bundle(
            manifest,
            video_path,
            cover_path if os.path.isfile(cover_path) else None,
            run_folder_name=rid,
        )

    res = pub.publish_single_bundle(bundle_path, platforms=platforms, force=False, skip_qa=True)
    due_candidate["last_publish_result"] = res
    due_candidate["updated_at_utc"] = dt.datetime.now(dt.timezone.utc).isoformat()
    errs = res.get("errors") or []
    if res.get("status") == "PUBLISHED" and not errs:
        due_candidate["status"] = "PUBLISHED"
        due_candidate["published_at_ist"] = now_ist.isoformat()
        due_candidate.pop("retry_count", None)
        queue["last_published_at_ist"] = now_ist.isoformat()
        print(f"[PUBLISHED] {rid} @ {now_ist.strftime('%H:%M IST')} -> {res.get('published')}", flush=True)
    else:
        err_blob = " ".join(str(e) for e in errs)
        is_transient = any(
            tok in err_blob
            for tok in (
                "NameResolutionError",
                "Failed to resolve",
                "TimeoutError",
                "ReadTimeout",
                "ConnectTimeout",
                "Connection aborted",
                "ConnectionError",
                "RemoteDisconnected",
                "HTTP 502",
                "HTTP 503",
                "HTTP 504",
            )
        )
        retries = int(due_candidate.get("retry_count") or 0)
        if is_transient and retries < 6:
            due_candidate["retry_count"] = retries + 1
            due_candidate["status"] = "READY_SCHEDULED"
            print(
                f"[TRANSIENT RETRY {retries + 1}/6] {rid} kept READY_SCHEDULED for next tick: {errs}",
                file=sys.stderr,
                flush=True,
            )
        else:
            due_candidate["status"] = "PUBLISH_ERROR"
            print(f"[PUBLISH ERR] {rid}: {errs}", file=sys.stderr, flush=True)

    queue["updated_at_utc"] = dt.datetime.now(dt.timezone.utc).isoformat()
    _atomic_write_json(QUEUE_PATH, queue)
    return 0 if not errs else 1


def main() -> int:
    parser = argparse.ArgumentParser(description="Aegis Health AI Staggered IST Reels Publisher")
    parser.add_argument("--check-due", action="store_true", help="Check queue and publish at most 1 due reel")
    parser.add_argument("--list", action="store_true", help="List scheduled queue items")
    parser.add_argument("--approve", nargs="+", default=[], help="Verify Gate 5 + Anti-Duplicate and approve run_id(s) -> READY_SCHEDULED")
    parser.add_argument("--cancel", nargs="+", default=[], help="Mark run_id(s) as CANCELLED_DUPLICATE so scheduler never publishes them")
    parser.add_argument("--cancel-reason", default="Cancelled duplicate/already-covered topic", help="Reason recorded with --cancel")
    parser.add_argument("--schedule-carousel", help="Path to rendered carousel_bundle.json to schedule in READY_SCHEDULED")
    parser.add_argument("--at", help="Scheduled ISO IST timestamp (e.g. 2026-12-24T11:00:00+05:30) for --schedule-carousel")
    parser.add_argument("--prune-stale-planned", action="store_true", help="Remove stale/unrendered past PLANNED rows from queue")
    parser.add_argument("--dry-run", action="store_true", help="Dry run without live publishing or writing")
    parser.add_argument("--platforms", default="instagram,facebook", help="Comma-separated platforms (default instagram,facebook)")
    args = parser.parse_args()

    # Non-fatal exit 0 if external SSD is unmounted (safe for LaunchAgent background polling)
    if not os.path.isdir(STUDIO_ROOT):
        print(f"[SKIP] External SSD not mounted ({STUDIO_ROOT}); exiting cleanly.", flush=True)
        return 0

    os.makedirs(os.path.dirname(LOCK_PATH), exist_ok=True)
    with open(LOCK_PATH, "w", encoding="utf-8") as lock_f:
        try:
            fcntl.flock(lock_f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print("[SKIP] Another scheduled_reel_publisher instance is already running.", flush=True)
            return 0

        queue = _load_queue()
        if args.list:
            print_queue_list(queue)
            return 0
        if args.prune_stale_planned:
            return prune_stale_planned(queue, dry_run=args.dry_run)
        if args.schedule_carousel:
            if not args.at:
                parser.error("--at YYYY-MM-DDTHH:MM:SS+05:30 is required with --schedule-carousel")
            return schedule_carousel(queue, args.schedule_carousel, args.at, dry_run=args.dry_run)
        if args.cancel:
            return cancel_runs(queue, args.cancel, reason=args.cancel_reason, dry_run=args.dry_run)
        if args.approve:
            return approve_runs(queue, args.approve, dry_run=args.dry_run)

        platforms = [p.strip().lower() for p in args.platforms.split(",") if p.strip()]
        return check_and_publish_due(queue, platforms=platforms, dry_run=args.dry_run)


if __name__ == "__main__":
    raise SystemExit(main())
