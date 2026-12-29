#!/usr/bin/env python3
"""
Aegis Health AI — Live Instagram & Facebook Reels Insights Engine (v1.0)

Fetches live organic performance metrics for published Reels across Instagram (`@aegishealthai.co.in`)
and Facebook (`aegishealthai.co.in`) using official Meta Graph API v21.0:
  - Instagram Reels: views, reach, saved, shares, likes, comments, total_interactions
  - Facebook Page Reels: plays/views, reach, avg watch time, likes, comments
Matches live metrics against `state/content_ledger.json` & `ready_to_publish/*/publish_bundle.json`,
computes a save/share-weighted Viral Retention Score, extracts top-performing keywords & pillars,
and writes `state/reels_insights.json` for closed-loop daily topic selection in `daily_research_engine.py`.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
from typing import Any, Dict, List, Optional

import requests

STUDIO_ROOT = os.environ.get(
    "AEGIS_REELS_STUDIO",
    os.path.abspath("./aegis-reels-studio"),
)
AEGIS_REPO = os.environ.get(
    "AEGIS_HEALTH_REPO",
    os.path.abspath("./aegis-health-ai"),
)
LEDGER_PATH = os.path.join(STUDIO_ROOT, "state", "content_ledger.json")
INSIGHTS_OUT_PATH = os.path.join(STUDIO_ROOT, "state", "reels_insights.json")
READY_DIR = os.path.join(STUDIO_ROOT, "ready_to_publish")

GRAPH_API_VERSION = "v21.0"
GRAPH_BASE_URL = f"https://graph.facebook.com/{GRAPH_API_VERSION}"

IG_REELS_METRICS = "views,reach,saved,shares,likes,comments,total_interactions,ig_reels_avg_watch_time"
IG_REELS_METRICS_FALLBACK = "views,reach,saved,shares,likes,comments,total_interactions"
FB_REELS_METRICS = "fb_reels_total_plays,blue_reels_play_count"

TOPIC_STOPWORDS = {
    "aegis", "health", "ai", "the", "and", "for", "with", "from", "hai", "kya", "kaise",
    "mein", "par", "nahi", "bina", "aapki", "aur", "ke", "ki", "ka", "ko", "se", "ye",
    "ab", "ek", "fun", "guide", "samjho", "wala", "free", "new", "update", "india",
    "indian", "hindi", "hinglish", "reel", "reels", "shorts", "video",
}


def get_env_var(key: str, default: str = "") -> str:
    val = os.environ.get(key, "").strip()
    if val:
        return val
    for env_path in (
        os.path.expanduser("~/.config/aegis-reels/secrets.env"),
        os.path.join(STUDIO_ROOT, ".env"),
        os.path.join(AEGIS_REPO, ".env"),
        os.path.join(AEGIS_REPO, ".env.local"),
    ):
        if os.path.isfile(env_path):
            try:
                with open(env_path, "r", encoding="utf-8") as f:
                    for raw_line in f:
                        line = raw_line.strip()
                        if not line or line.startswith("#"):
                            continue
                        if line.startswith("export "):
                            line = line[len("export ") :].strip()
                        if line.startswith(f"{key}="):
                            cleaned = line.split("=", 1)[1].strip().strip('"').strip("'")
                            if cleaned:
                                return cleaned
            except OSError:
                pass
    return default


def _graph_get(endpoint: str, token: str, params: Optional[Dict[str, Any]] = None, timeout: int = 25) -> Dict[str, Any]:
    url = endpoint if endpoint.startswith("http") else f"{GRAPH_BASE_URL}/{endpoint}"
    resp = requests.get(
        url,
        headers={"Authorization": f"Bearer {token}"},
        params=params or {},
        timeout=timeout,
    )
    data = resp.json()
    if resp.status_code >= 400 or (isinstance(data, dict) and data.get("error")):
        raise RuntimeError(f"Meta GET {endpoint} HTTP {resp.status_code}: {data.get('error', data)}")
    return data if isinstance(data, dict) else {"data": data}


def _load_local_bundle_index() -> Dict[str, Dict[str, Any]]:
    """Index local staged bundles by IG media_id and FB video_id for pillar/slug attribution."""
    by_id: Dict[str, Dict[str, Any]] = {}
    if not os.path.isdir(READY_DIR):
        return by_id
    for name in sorted(os.listdir(READY_DIR)):
        if name.startswith((".", "_")):
            continue
        bj = os.path.join(READY_DIR, name, "publish_bundle.json")
        if not os.path.isfile(bj):
            continue
        try:
            with open(bj, "r", encoding="utf-8") as f:
                b = json.load(f)
            meta = {
                "run_id": name,
                "slug": b.get("slug", name),
                "pillar": b.get("pillar", "unknown"),
                "title": b.get("title", ""),
            }
            pp = b.get("published_platforms") or {}
            ig_id = (pp.get("instagram_reels") or {}).get("media_id")
            fb_id = (pp.get("facebook_reels") or {}).get("video_id")
            if ig_id:
                by_id[f"ig:{ig_id}"] = meta
            if fb_id:
                by_id[f"fb:{fb_id}"] = meta
        except Exception:
            continue
    return by_id


def compute_viral_score(metrics: Dict[str, Any]) -> float:
    """Save & share weighted engagement score (aligned with IG/FB Reels distribution signals)."""
    saves = float(metrics.get("saved") or 0)
    shares = float(metrics.get("shares") or 0)
    comments = float(metrics.get("comments") or 0)
    likes = float(metrics.get("likes") or 0)
    views = float(metrics.get("views") or metrics.get("plays") or 0)
    return round(saves * 5.0 + shares * 4.0 + comments * 3.0 + likes * 1.0 + views * 0.05, 2)


def fetch_instagram_reels_insights(limit: int = 20) -> List[Dict[str, Any]]:
    token = get_env_var("META_ACCESS_TOKEN")
    ig_id = get_env_var("META_IG_ACCOUNT_ID")
    if not token or not ig_id:
        raise ValueError("Missing META_ACCESS_TOKEN or META_IG_ACCOUNT_ID in ~/.config/aegis-reels/secrets.env")

    local_idx = _load_local_bundle_index()
    media_res = _graph_get(
        f"{ig_id}/media",
        token,
        {
            "fields": "id,caption,media_type,media_product_type,permalink,timestamp,like_count,comments_count",
            "limit": min(max(limit, 1), 50),
        },
    )
    items: List[Dict[str, Any]] = []
    for m in media_res.get("data", []):
        if m.get("media_product_type") not in ("REELS", "FEED", None) and m.get("media_type") != "VIDEO":
            continue
        mid = str(m["id"])
        metrics: Dict[str, Any] = {
            "views": 0,
            "reach": 0,
            "saved": 0,
            "shares": 0,
            "likes": int(m.get("like_count") or 0),
            "comments": int(m.get("comments_count") or 0),
            "total_interactions": 0,
            "ig_reels_avg_watch_time_ms": 0,
        }
        insights_note: Optional[str] = None
        try:
            try:
                ins = _graph_get(f"{mid}/insights", token, {"metric": IG_REELS_METRICS})
            except Exception:
                ins = _graph_get(f"{mid}/insights", token, {"metric": IG_REELS_METRICS_FALLBACK})
            for row in ins.get("data", []):
                name = row.get("name")
                vals = row.get("values") or []
                if name and vals:
                    if name == "ig_reels_avg_watch_time":
                        metrics["ig_reels_avg_watch_time_ms"] = int(vals[0].get("value") or 0)
                    else:
                        metrics[name] = vals[0].get("value", 0)
        except Exception as exc:
            insights_note = str(exc)[:180]

        if not metrics["total_interactions"]:
            metrics["total_interactions"] = (
                int(metrics["likes"]) + int(metrics["comments"]) + int(metrics["saved"]) + int(metrics["shares"])
            )

        reach_val = max(int(metrics.get("reach") or 0), int(metrics.get("views") or 0))
        saves_pct = round((int(metrics.get("saved") or 0) / reach_val) * 100.0, 2) if reach_val > 0 else 0.0
        shares_pct = round((int(metrics.get("shares") or 0) / reach_val) * 100.0, 2) if reach_val > 0 else 0.0
        avg_watch_sec = round(int(metrics.get("ig_reels_avg_watch_time_ms") or 0) / 1000.0, 2)
        if reach_val < 15:
            kpi_verdict = "EARLY_SAMPLE"
        elif (saves_pct >= 1.0 or shares_pct >= 1.0) and avg_watch_sec >= 8.0:
            kpi_verdict = "DOUBLE_DOWN"
        elif saves_pct >= 1.0 or shares_pct >= 1.0:
            kpi_verdict = "REMAKE_HOOK"
        else:
            kpi_verdict = "TEST_OR_PIVOT"

        metrics["avg_watch_sec"] = avg_watch_sec
        metrics["saves_per_reach_pct"] = saves_pct
        metrics["shares_per_reach_pct"] = shares_pct
        metrics["kpi_verdict"] = kpi_verdict

        local_meta = local_idx.get(f"ig:{mid}", {})
        caption_first_line = ((m.get("caption") or "").strip().splitlines() or [""])[0][:110]
        items.append(
            {
                "platform": "instagram_reels",
                "media_id": mid,
                "slug": local_meta.get("slug"),
                "pillar": local_meta.get("pillar", "unknown"),
                "title": local_meta.get("title") or caption_first_line,
                "permalink": m.get("permalink"),
                "timestamp": m.get("timestamp"),
                "metrics": metrics,
                "viral_score": compute_viral_score(metrics),
                "insights_note": insights_note,
            }
        )
    items.sort(key=lambda x: (x["viral_score"], x["metrics"].get("views", 0)), reverse=True)
    return items


def fetch_facebook_reels_insights(limit: int = 20) -> List[Dict[str, Any]]:
    token = get_env_var("META_ACCESS_TOKEN")
    page_id = get_env_var("META_PAGE_ID", "1434703356392770")
    if not token:
        raise ValueError("Missing META_ACCESS_TOKEN")

    ptok_res = _graph_get(page_id, token, {"fields": "access_token"})
    page_token = str(ptok_res.get("access_token") or "")
    if not page_token:
        raise RuntimeError(f"Could not obtain Page Access Token for page {page_id}")

    local_idx = _load_local_bundle_index()
    reels_res = _graph_get(
        f"{page_id}/video_reels",
        page_token,
        {
            "fields": "id,description,created_time,permalink_url,views,likes.summary(true),comments.summary(true)",
            "limit": min(max(limit, 1), 50),
        },
    )
    items: List[Dict[str, Any]] = []
    for r in reels_res.get("data", []):
        vid = str(r["id"])
        metrics: Dict[str, Any] = {
            "plays": int(r.get("views") or 0),
            "reach": 0,
            "avg_watch_time_ms": 0,
            "likes": int(((r.get("likes") or {}).get("summary") or {}).get("total_count") or 0),
            "comments": int(((r.get("comments") or {}).get("summary") or {}).get("total_count") or 0),
        }
        insights_note: Optional[str] = None
        try:
            ins = _graph_get(f"{vid}/video_insights", page_token, {"metric": FB_REELS_METRICS})
            for row in ins.get("data", []):
                name = row.get("name")
                vals = row.get("values") or []
                if not vals:
                    continue
                val = vals[0].get("value", 0)
                if name in ("fb_reels_total_plays", "blue_reels_play_count"):
                    metrics["plays"] = max(metrics["plays"], int(val or 0))
                elif name == "post_impressions_unique":
                    metrics["reach"] = int(val or 0)
                elif name == "post_video_avg_time_watched":
                    metrics["avg_watch_time_ms"] = int(val or 0)
        except Exception as exc:
            insights_note = str(exc)[:180]

        local_meta = local_idx.get(f"fb:{vid}", {})
        desc_first_line = ((r.get("description") or "").strip().splitlines() or [""])[0][:110]
        raw_link = r.get("permalink_url") or f"/reel/{vid}/"
        permalink = f"https://www.facebook.com{raw_link}" if str(raw_link).startswith("/") else str(raw_link)
        items.append(
            {
                "platform": "facebook_reels",
                "video_id": vid,
                "slug": local_meta.get("slug"),
                "pillar": local_meta.get("pillar", "unknown"),
                "title": local_meta.get("title") or desc_first_line,
                "permalink": permalink,
                "timestamp": r.get("created_time"),
                "metrics": metrics,
                "viral_score": compute_viral_score(metrics),
                "insights_note": insights_note,
            }
        )
    items.sort(key=lambda x: (x["viral_score"], x["metrics"].get("plays", 0)), reverse=True)
    return items


def collect_combined_insights(limit: int = 20, save_snapshot: bool = True) -> Dict[str, Any]:
    ig_items: List[Dict[str, Any]] = []
    fb_items: List[Dict[str, Any]] = []
    errors: List[str] = []

    try:
        ig_items = fetch_instagram_reels_insights(limit=limit)
    except Exception as exc:
        errors.append(f"instagram: {exc}")

    try:
        fb_items = fetch_facebook_reels_insights(limit=limit)
    except Exception as exc:
        errors.append(f"facebook: {exc}")

    # Compute pillar & topic-keyword performance feedback for daily_research_engine.py
    pillar_scores: Dict[str, List[float]] = {}
    keyword_weights: Dict[str, float] = {}
    for entry in ig_items + fb_items:
        score = float(entry.get("viral_score") or 0.0)
        pillar = entry.get("pillar") or "unknown"
        if pillar != "unknown":
            pillar_scores.setdefault(pillar, []).append(score)
        if score > 0:
            for tok in re.findall(r"[a-z0-9]{3,}", (entry.get("title") or "").lower()):
                if tok not in TOPIC_STOPWORDS:
                    keyword_weights[tok] = round(keyword_weights.get(tok, 0.0) + score, 2)

    top_keywords = [
        {"keyword": k, "weight": w}
        for k, w in sorted(keyword_weights.items(), key=lambda kv: kv[1], reverse=True)[:15]
    ]
    pillar_summary = {
        p: {
            "count": len(vals),
            "avg_viral_score": round(sum(vals) / len(vals), 2),
            "max_viral_score": round(max(vals), 2),
        }
        for p, vals in pillar_scores.items()
    }

    double_down_count = sum(1 for i in ig_items if (i.get("metrics") or {}).get("kpi_verdict") == "DOUBLE_DOWN")
    cadence_rec = "5_distinct_topic_reels_per_day"

    payload: Dict[str, Any] = {
        "schema_version": "2.1.0",
        "fetched_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "kpi_gate_decision": {
            "double_down_reels_count": double_down_count,
            "recommended_daily_cadence": cadence_rec,
            "milestone_target": "200_followers_to_unlock_trial_reels",
            "rule": "5 strictly distinct topic-bucket Reels/day (07:30 Lab Report Cinema, 13:30 ₹0 AI Tool/Prompt Swap, 17:00 Aniket+Meera Health/AI Mythbuster Duo, 19:45 Body/Organ/Nutrition 3D Cinema, 21:30 Visual AI Science 3D) w/ 55-89s depth, 48h cross-day theme cooldown, live Comment-to-DM keyword, and ZERO B2B CVE/esoteric paper flops.",
        },
        "summary": {
            "instagram_reels_tracked": len(ig_items),
            "facebook_reels_tracked": len(fb_items),
            "instagram_total_views": sum(int(i["metrics"].get("views") or 0) for i in ig_items),
            "instagram_total_reach": sum(int(i["metrics"].get("reach") or 0) for i in ig_items),
            "instagram_total_saves": sum(int(i["metrics"].get("saved") or 0) for i in ig_items),
            "instagram_total_shares": sum(int(i["metrics"].get("shares") or 0) for i in ig_items),
            "instagram_total_likes": sum(int(i["metrics"].get("likes") or 0) for i in ig_items),
            "facebook_total_plays": sum(int(i["metrics"].get("plays") or 0) for i in fb_items),
            "facebook_total_reach": sum(int(i["metrics"].get("reach") or 0) for i in fb_items),
            "facebook_total_likes": sum(int(i["metrics"].get("likes") or 0) for i in fb_items),
        },
        "feedback_signals": {
            "pillar_performance": pillar_summary,
            "top_performing_keywords": top_keywords,
        },
        "instagram_reels": ig_items,
        "facebook_reels": fb_items,
        "errors": errors,
    }

    if save_snapshot and os.path.isdir(os.path.dirname(INSIGHTS_OUT_PATH)):
        with open(INSIGHTS_OUT_PATH, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2, ensure_ascii=False)

    return payload


def main() -> int:
    parser = argparse.ArgumentParser(description="Fetch live Instagram & Facebook Reels Insights for Aegis Health AI")
    parser.add_argument("--limit", type=int, default=20, help="Max recent Reels per platform (default 20)")
    parser.add_argument("--no-save", action="store_true", help="Do not write state/reels_insights.json")
    parser.add_argument("--json", action="store_true", help="Print full JSON report")
    args = parser.parse_args()

    report = collect_combined_insights(limit=args.limit, save_snapshot=not args.no_save)
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        s = report["summary"]
        print(
            f"=== AEGIS REELS INSIGHTS ({report['fetched_at_utc'][:19]}Z) ===\n"
            f"Instagram ({s['instagram_reels_tracked']} reels): views={s['instagram_total_views']} "
            f"reach={s['instagram_total_reach']} saves={s['instagram_total_saves']} "
            f"shares={s['instagram_total_shares']} likes={s['instagram_total_likes']}\n"
            f"Facebook  ({s['facebook_reels_tracked']} reels): plays={s['facebook_total_plays']} "
            f"reach={s['facebook_total_reach']} likes={s['facebook_total_likes']}"
        )
        for idx, item in enumerate(report["instagram_reels"][:5], 1):
            m = item["metrics"]
            print(
                f"  IG #{idx}: {item['title'][:58]} | views={m['views']} reach={m['reach']} "
                f"saves={m['saved']} shares={m['shares']} likes={m['likes']} | {item.get('permalink')}"
            )
        if report["errors"]:
            print("Errors:", report["errors"], file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
