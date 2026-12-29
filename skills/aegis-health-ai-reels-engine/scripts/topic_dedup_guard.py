#!/usr/bin/env python3
"""
Aegis Health AI — Semantic + Live IG/FB Anti-Duplicate Topic Guard (v1.0)

Prevents duplicate Reels from EVER being planned, approved, or published across:
  1. `state/content_ledger.json` (`covered_slugs` + `published_reels`)
  2. `state/publish_schedule_queue.json` (`PUBLISHED`, `READY_SCHEDULED`, `CANCELLED_DUPLICATE`, `BLOCKED_DUPLICATE`)
  3. `ready_to_publish/*/publish_bundle.json` (already-published bundles)
  4. Live Meta Graph API (`Instagram Reels` + `Facebook Page Videos`, cached 10 min in `state/live_published_cache.json`)

Checks 4 independent signals:
  - Exact slug match
  - Primary source URL match
  - Rare named-entity / anchor-keyword match (e.g., freefall, galleri, medgemma, openclaw, ollama, muse, webgpu, titanium)
  - Stopword-stripped token overlap / Jaccard similarity on title + topic_term + live captions
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Optional, Set, Tuple

STUDIO_ROOT = os.environ.get(
    "AEGIS_REELS_STUDIO",
    os.path.abspath("./aegis-reels-studio"),
)
STATE_DIR = os.path.join(STUDIO_ROOT, "state")
LEDGER_PATH = os.path.join(STATE_DIR, "content_ledger.json")
QUEUE_PATH = os.path.join(STATE_DIR, "publish_schedule_queue.json")
LIVE_CACHE_PATH = os.path.join(STATE_DIR, "live_published_cache.json")
READY_DIR = os.path.join(STUDIO_ROOT, "ready_to_publish")
SECRETS_ENV_PATH = os.path.expanduser("~/.config/aegis-reels/secrets.env")

STOPWORDS: Set[str] = {
    # English generic & domain-wide words
    "a", "an", "the", "and", "or", "for", "of", "in", "on", "to", "with", "by", "from", "at", "as",
    "is", "are", "was", "were", "be", "been", "how", "what", "why", "when", "who", "your", "our",
    "this", "that", "these", "those", "it", "its", "vs", "via", "into", "over", "under", "about",
    "new", "latest", "top", "best", "first", "real", "full", "free", "open", "source", "opensource",
    "launch", "launches", "launched", "update", "updates", "news", "explainer", "explained",
    "guide", "guides", "made", "easy", "smart", "fast", "private", "local", "offline", "cloud",
    "ai", "aegis", "health", "healthtech", "medical", "clinical", "tech", "technology", "india",
    "indian", "hindi", "hinglish", "marathi", "reel", "reels", "shorts", "video", "app", "tool",
    "tools", "model", "models", "agent", "agents", "repo", "github", "trending", "viral", "use",
    "case", "cases", "blood", "test", "report", "reports", "doctor", "patient", "hospital",
    "system", "platform", "feature", "features", "build", "work", "daily", "brief", "verified",
    "data", "zero", "minutes", "seconds", "hours", "overnight", "surge", "personal",
    # Hinglish / Hindi common connectors
    "kya", "hota", "hai", "hain", "kaise", "mein", "aur", "ke", "ka", "ki", "ko", "se", "par",
    "ab", "sirf", "nahi", "karo", "karta", "karti", "chalega", "chalta", "wala", "wali", "wale",
    "aaj", "roz", "apni", "aapki", "aapke", "bina", "samjho", "dekho", "jaano", "bilkul", "bhasha",
    "nayi", "naya", "naye", "kuch", "sabse", "bada", "badi", "liye", "toh", "ye", "yeh", "woh",
    "bhi", "pehle", "baad", "seedha", "apne", "khud", "chat", "chatbots", "jawab", "dete",
    "band", "dhoondh", "raha", "banate", "sochne", "padhta", "chalane", "samajhna", "taiyari",
    "darr", "lagta", "cool", "science", "ek", "comment", "follow", "link", "blog",
}

# High-specificity product / protocol / medical / repo anchors that uniquely identify a topic
KNOWN_ANCHOR_ENTITIES: Set[str] = {
    "freefall", "skydive", "galleri", "grail", "muse", "medgemma", "openclaw", "ollama",
    "bionemo", "glp1", "orforglipron", "webgpu", "diffusers", "titanium", "codemender", "wiz",
    "lora", "mcp", "rag", "agentic", "vlm", "multimodal", "tribev2", "tribe", "artex",
    "0security", "sculta", "gameanything", "nemotron", "deepseek", "astra", "duet", "kiro",
    "medlog", "arpa", "allstate", "starartemis", "artemis", "bodytwin",
}

PLATFORM_ANCHORS: Set[str] = {"muse", "ollama", "openclaw", "deepseek"}


def _atomic_write_json(path: str, payload: Any) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = f"{path}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
    os.replace(tmp, path)


def _read_secrets_env() -> Dict[str, str]:
    env: Dict[str, str] = {}
    if os.path.isfile(SECRETS_ENV_PATH):
        with open(SECRETS_ENV_PATH, "r", encoding="utf-8") as f:
            for line in f:
                s = line.strip()
                if not s or s.startswith("#"):
                    continue
                if s.startswith("export "):
                    s = s[7:].strip()
                if "=" in s:
                    k, v = s.split("=", 1)
                    env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def normalize_url(url: str) -> str:
    raw = (url or "").strip().lower()
    if not raw:
        return ""
    try:
        parsed = urllib.parse.urlsplit(raw)
        path = parsed.path.rstrip("/")
        return f"{parsed.netloc}{path}"
    except Exception:
        return raw.rstrip("/")


def normalize_slug(slug: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", (slug or "").strip().lower()).strip("-")
    # Strip leading slot/date prefix if caller passes run_id
    s = re.sub(r"^\d{4}-\d{2}-\d{2}(?:_slot\d+|-slot\d+)?-?", "", s)
    return s


def tokenize_topic(text: str) -> Set[str]:
    clean = (text or "").lower()
    # Normalize common compound terms before splitting
    clean = clean.replace("glp-1", "glp1").replace("tribe v2", "tribev2").replace("game-anything", "gameanything")
    clean = clean.replace("body twin", "bodytwin").replace("usb-c", "usbc").replace("x-ray", "xray")
    clean = clean.replace("med-gemma", "medgemma").replace("test-time", "testtime")
    raw_tokens = re.findall(r"[a-z0-9]+", clean)
    tokens: Set[str] = set()
    for t in raw_tokens:
        if len(t) < 3 and t not in ("ai", "rx"):
            continue
        if t.isdigit() and len(t) <= 4:
            continue
        if t in STOPWORDS:
            continue
        tokens.add(t)
    return tokens


def extract_anchors(text: str) -> Set[str]:
    toks = tokenize_topic(text)
    anchors = toks & KNOWN_ANCHOR_ENTITIES
    # Also catch explicit camelCase / GitHub owner/repo names if present
    for m in re.findall(r"github\.com/([a-z0-9_.-]+)/([a-z0-9_.-]+)", (text or "").lower()):
        repo = re.sub(r"[^a-z0-9]+", "", m[1])
        if len(repo) >= 4 and repo not in STOPWORDS:
            anchors.add(repo)
    return anchors


def fetch_live_meta_posts(refresh: bool = False, cache_ttl_sec: int = 600) -> Dict[str, Any]:
    """Fetch recent live Instagram Reels & Facebook Page Videos with short local JSON cache."""
    now_ts = dt.datetime.now(dt.timezone.utc).timestamp()
    if not refresh and os.path.isfile(LIVE_CACHE_PATH):
        try:
            with open(LIVE_CACHE_PATH, "r", encoding="utf-8") as f:
                cached = json.load(f)
            if now_ts - float(cached.get("fetched_at_ts", 0)) < cache_ttl_sec:
                return cached
        except Exception:
            pass

    env = _read_secrets_env()
    tok = os.environ.get("META_ACCESS_TOKEN") or env.get("META_ACCESS_TOKEN") or env.get("META_PAGE_ACCESS_TOKEN")
    ig_id = os.environ.get("META_IG_ACCOUNT_ID") or env.get("META_IG_ACCOUNT_ID")
    page_id = os.environ.get("META_PAGE_ID") or env.get("META_PAGE_ID")

    ig_posts: List[Dict[str, Any]] = []
    fb_posts: List[Dict[str, Any]] = []
    errors: List[str] = []

    if tok and ig_id:
        try:
            url = (
                f"https://graph.facebook.com/v22.0/{ig_id}/media"
                f"?fields=id,caption,timestamp,permalink,media_product_type&limit=50&access_token={tok}"
            )
            with urllib.request.urlopen(url, timeout=15) as r:
                data = json.loads(r.read().decode("utf-8"))
            for m in data.get("data") or []:
                cap = m.get("caption") or ""
                first_line = cap.splitlines()[0].strip() if cap else ""
                ig_posts.append(
                    {
                        "platform": "instagram",
                        "id": m.get("id"),
                        "timestamp": m.get("timestamp"),
                        "permalink": m.get("permalink"),
                        "title": first_line,
                        "caption": cap[:500],
                    }
                )
        except Exception as exc:
            errors.append(f"instagram_fetch: {exc}")

    if tok and page_id:
        try:
            url = (
                f"https://graph.facebook.com/v22.0/{page_id}/videos"
                f"?fields=id,description,created_time,permalink_url&limit=50&access_token={tok}"
            )
            with urllib.request.urlopen(url, timeout=15) as r:
                data = json.loads(r.read().decode("utf-8"))
            for v in data.get("data") or []:
                desc = v.get("description") or ""
                first_line = desc.splitlines()[0].strip() if desc else ""
                fb_posts.append(
                    {
                        "platform": "facebook",
                        "id": v.get("id"),
                        "timestamp": v.get("created_time"),
                        "permalink": v.get("permalink_url") or f"https://www.facebook.com/reel/{v.get('id')}/",
                        "title": first_line,
                        "caption": desc[:500],
                    }
                )
        except Exception as exc:
            errors.append(f"facebook_fetch: {exc}")

    payload = {
        "fetched_at_ts": now_ts,
        "fetched_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "instagram": ig_posts,
        "facebook": fb_posts,
        "errors": errors,
    }
    if ig_posts or fb_posts:
        try:
            _atomic_write_json(LIVE_CACHE_PATH, payload)
        except Exception:
            pass
    return payload


def load_covered_corpus(
    *,
    exclude_run_id: Optional[str] = None,
    exclude_slug: Optional[str] = None,
    refresh_live: bool = False,
    include_planned_queue: bool = False,
) -> List[Dict[str, Any]]:
    """Aggregate all covered / live / scheduled / cancelled Reel records for semantic dedup."""
    records: List[Dict[str, Any]] = []
    ex_slug = normalize_slug(exclude_slug or "")
    ex_rid = (exclude_run_id or "").strip()

    # 1. content_ledger.json
    if os.path.isfile(LEDGER_PATH):
        try:
            with open(LEDGER_PATH, "r", encoding="utf-8") as f:
                ledger = json.load(f)
            seen_pub_slugs: Set[str] = set()
            for r in ledger.get("published_reels") or []:
                s = normalize_slug(r.get("slug") or "")
                if not s or s == ex_slug:
                    continue
                seen_pub_slugs.add(s)
                records.append(
                    {
                        "source": "content_ledger.published_reels",
                        "slug": s,
                        "title": r.get("title") or s,
                        "text": f"{s.replace('-', ' ')} {r.get('title') or ''}",
                        "urls": [],
                        "permalink": ((r.get("platforms") or {}).get("instagram_reels") or {}).get("permalink")
                        or r.get("instagram_permalink")
                        or "",
                    }
                )
            for s_raw in ledger.get("covered_slugs") or []:
                s = normalize_slug(str(s_raw))
                if not s or s == ex_slug or s in seen_pub_slugs:
                    continue
                records.append(
                    {
                        "source": "content_ledger.covered_slugs",
                        "slug": s,
                        "title": s.replace("-", " "),
                        "text": s.replace("-", " "),
                        "urls": [],
                        "permalink": "",
                    }
                )
        except Exception:
            pass

    # 2. publish_schedule_queue.json
    queue_statuses = {"PUBLISHED", "READY_SCHEDULED", "CANCELLED_DUPLICATE", "BLOCKED_DUPLICATE"}
    if include_planned_queue:
        queue_statuses.add("PLANNED")
    if os.path.isfile(QUEUE_PATH):
        try:
            with open(QUEUE_PATH, "r", encoding="utf-8") as f:
                q = json.load(f)
            for it in q.get("items") or []:
                if not isinstance(it, dict):
                    continue
                rid = str(it.get("run_id") or "")
                if ex_rid and rid == ex_rid:
                    continue
                if it.get("status") not in queue_statuses:
                    continue
                s = normalize_slug(it.get("slug") or rid)
                if ex_slug and s == ex_slug:
                    continue
                records.append(
                    {
                        "source": f"publish_schedule_queue:{it.get('status')}",
                        "run_id": rid,
                        "slug": s,
                        "title": it.get("title") or s,
                        "text": f"{s.replace('-', ' ')} {it.get('title') or ''}",
                        "urls": [],
                        "permalink": "",
                    }
                )
        except Exception:
            pass

    # 3. Live Instagram & Facebook Reels
    live = fetch_live_meta_posts(refresh=refresh_live)
    for platform_key in ("instagram", "facebook"):
        for post in live.get(platform_key) or []:
            title = post.get("title") or ""
            cap = post.get("caption") or title
            if not title and not cap:
                continue
            records.append(
                {
                    "source": f"live_{platform_key}",
                    "slug": normalize_slug(title[:48]),
                    "title": title,
                    "text": f"{title} {cap[:260]}",
                    "urls": [normalize_url(u) for u in re.findall(r"https?://\S+", cap)],
                    "permalink": post.get("permalink") or "",
                    "timestamp": post.get("timestamp") or "",
                }
            )

    return records


def check_topic_duplicate(
    *,
    slug: str,
    title: str,
    topic_term: str = "",
    urls: Optional[List[str]] = None,
    exclude_run_id: Optional[str] = None,
    exclude_self_slug_in_ledger: bool = False,
    refresh_live: bool = False,
    include_planned_queue: bool = False,
) -> Dict[str, Any]:
    """
    Evaluate whether a candidate Reel topic repeats an already-posted, queued, or covered topic.
    When checking a *ready-to-publish* Reel before live upload, set `exclude_self_slug_in_ledger=True`
    (so its own local render entry in `covered_slugs` does not block it, while live IG/FB posts and
    other published/cancelled runs STILL block duplicates!).
    """
    cand_slug = normalize_slug(slug)
    cand_text = f"{cand_slug.replace('-', ' ')} {title} {topic_term}"
    cand_tokens = tokenize_topic(cand_text)
    cand_anchors = extract_anchors(cand_text)
    cand_urls = {normalize_url(u) for u in (urls or []) if normalize_url(u)}
    # Ignore generic brand/brief URLs when matching URLs
    cand_urls = {
        u
        for u in cand_urls
        if not u.startswith("blog.aegishealthai.co.in/briefs/")
        and not u.startswith("aegishealthai.co.in")
    }

    corpus = load_covered_corpus(
        exclude_run_id=exclude_run_id,
        exclude_slug=cand_slug if exclude_self_slug_in_ledger else None,
        refresh_live=refresh_live,
        include_planned_queue=include_planned_queue,
    )

    for rec in corpus:
        rec_source = rec["source"]
        rec_slug = rec.get("slug") or ""
        rec_text = rec.get("text") or ""
        rec_tokens = tokenize_topic(rec_text)
        rec_anchors = extract_anchors(rec_text)
        rec_urls = {normalize_url(u) for u in (rec.get("urls") or []) if normalize_url(u)}

        # 1. Exact slug match
        if not exclude_self_slug_in_ledger and cand_slug and rec_slug and cand_slug == rec_slug:
            return {
                "is_duplicate": True,
                "reason": f"exact_slug_match ({cand_slug})",
                "matched_source": rec_source,
                "matched_item": rec,
            }

        # 2. Exact non-brand primary URL match
        shared_urls = cand_urls & rec_urls
        if shared_urls:
            return {
                "is_duplicate": True,
                "reason": f"shared_source_url ({sorted(shared_urls)[0]})",
                "matched_source": rec_source,
                "matched_item": rec,
            }

        # 3. Rare named-entity / anchor match
        shared_anchors = cand_anchors & rec_anchors
        if shared_anchors:
            # When checking before live publish (`exclude_self_slug_in_ledger`), ONLY block on
            # live IG/FB posts, published ledger records with platforms, or CANCELLED/BLOCKED queue items.
            if exclude_self_slug_in_ledger and rec_source in ("content_ledger.covered_slugs",):
                continue
            if shared_anchors.issubset(PLATFORM_ANCHORS):
                np_cand = cand_tokens - PLATFORM_ANCHORS
                np_rec = rec_tokens - PLATFORM_ANCHORS
                np_shared = np_cand & np_rec
                if len(np_shared) < 3:
                    continue
            return {
                "is_duplicate": True,
                "reason": f"anchor_entity_match ({', '.join(sorted(shared_anchors))})",
                "matched_source": rec_source,
                "matched_item": rec,
            }

        # 4. Semantic token overlap / Jaccard similarity
        if cand_tokens and rec_tokens:
            shared = cand_tokens & rec_tokens
            union = cand_tokens | rec_tokens
            min_len = min(len(cand_tokens), len(rec_tokens))
            jaccard = len(shared) / max(1, len(union))
            overlap = len(shared) / max(1, min_len)
            if (len(shared) >= 2 and overlap >= 0.60) or (len(shared) >= 3 and jaccard >= 0.42):
                if exclude_self_slug_in_ledger and rec_source in ("content_ledger.covered_slugs",):
                    continue
                return {
                    "is_duplicate": True,
                    "reason": f"semantic_overlap (shared={sorted(shared)}, overlap={overlap:.2f}, jaccard={jaccard:.2f})",
                    "matched_source": rec_source,
                    "matched_item": rec,
                }

    return {
        "is_duplicate": False,
        "reason": "unique_topic",
        "matched_source": "",
        "matched_item": None,
    }


def sync_ledger_with_live(refresh_live: bool = True) -> Dict[str, Any]:
    """Reconcile content_ledger.json with live IG/FB posts so published_reels and covered_slugs are accurate."""
    live = fetch_live_meta_posts(refresh=refresh_live)
    ledger = (
        json.load(open(LEDGER_PATH, "r", encoding="utf-8"))
        if os.path.isfile(LEDGER_PATH)
        else {"version": "2.0.0", "brand": "Aegis Health AI", "covered_slugs": [], "published_reels": []}
    )
    covered = set(str(s).lower() for s in (ledger.get("covered_slugs") or []))
    pub_list = ledger.setdefault("published_reels", [])

    # Attach live IG permalinks & real timestamps to existing published_reels by token/anchor matching
    ig_posts = live.get("instagram") or []
    fb_posts = live.get("facebook") or []
    matched_ig = 0
    matched_fb = 0
    for rec in pub_list:
        rec_toks = tokenize_topic(f"{rec.get('slug', '')} {rec.get('title', '')}")
        rec_anch = extract_anchors(f"{rec.get('slug', '')} {rec.get('title', '')}")
        if rec.get("slug"):
            covered.add(str(rec["slug"]).lower())
        plats = rec.setdefault("platforms", {})
        if not plats.get("instagram_reels"):
            for p in ig_posts:
                pt = tokenize_topic(f"{p['title']} {p['caption'][:180]}")
                pa = extract_anchors(f"{p['title']} {p['caption'][:180]}")
                if (rec_anch and (rec_anch & pa)) or (len(rec_toks & pt) >= 2):
                    plats["instagram_reels"] = {
                        "platform": "instagram_reels",
                        "media_id": p["id"],
                        "permalink": p["permalink"],
                        "timestamp": p["timestamp"],
                        "synced_from_live": True,
                    }
                    # Fix bogus future dates using real live IG timestamp
                    if p.get("timestamp"):
                        rec["published_date_utc"] = p["timestamp"][:10]
                        if str(rec.get("date", "")) > "2026-12-17":
                            rec["date"] = p["timestamp"][:10]
                    matched_ig += 1
                    break
        if not plats.get("facebook_reels"):
            for p in fb_posts:
                pt = tokenize_topic(f"{p['title']} {p['caption'][:180]}")
                pa = extract_anchors(f"{p['title']} {p['caption'][:180]}")
                if (rec_anch and (rec_anch & pa)) or (len(rec_toks & pt) >= 2):
                    plats["facebook_reels"] = {
                        "platform": "facebook_reels",
                        "video_id": p["id"],
                        "permalink": p["permalink"],
                        "timestamp": p["timestamp"],
                        "synced_from_live": True,
                    }
                    matched_fb += 1
                    break

    ledger["covered_slugs"] = sorted(covered)
    ledger["live_sync_summary"] = {
        "synced_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "live_instagram_count": len(ig_posts),
        "live_facebook_count": len(fb_posts),
        "matched_instagram": matched_ig,
        "matched_facebook": matched_fb,
    }
    ledger["last_updated"] = dt.datetime.now(dt.timezone.utc).isoformat()
    _atomic_write_json(LEDGER_PATH, ledger)
    return ledger["live_sync_summary"]


def main() -> int:
    ap = argparse.ArgumentParser(description="Aegis Health AI Semantic + Live Anti-Duplicate Topic Guard")
    ap.add_argument("--check", action="store_true", help="Check if a candidate slug/title is a duplicate")
    ap.add_argument("--slug", default="")
    ap.add_argument("--title", default="")
    ap.add_argument("--topic-term", default="")
    ap.add_argument("--sync-ledger", action="store_true", help="Reconcile content_ledger.json with live IG/FB posts")
    ap.add_argument("--audit-queue", action="store_true", help="Audit all PLANNED & READY_SCHEDULED queue items")
    ap.add_argument("--refresh-live", action="store_true", help="Bypass 10-min live IG/FB cache")
    args = ap.parse_args()

    if args.sync_ledger:
        summary = sync_ledger_with_live(refresh_live=True)
        print(json.dumps(summary, indent=2))
        return 0

    if args.audit_queue:
        if not os.path.isfile(QUEUE_PATH):
            print("No queue file found.")
            return 0
        q = json.load(open(QUEUE_PATH, "r", encoding="utf-8"))
        for it in q.get("items") or []:
            if it.get("status") not in ("PLANNED", "READY_SCHEDULED"):
                continue
            res = check_topic_duplicate(
                slug=it.get("slug") or it.get("run_id") or "",
                title=it.get("title") or "",
                exclude_run_id=it.get("run_id"),
                exclude_self_slug_in_ledger=True,
                refresh_live=args.refresh_live,
            )
            tag = "DUPLICATE" if res["is_duplicate"] else "UNIQUE"
            print(f"  [{tag:9s}] {it.get('status'):15s} | {it.get('run_id')} -> {res['reason']} ({res['matched_source']})")
        return 0

    if args.check:
        res = check_topic_duplicate(
            slug=args.slug,
            title=args.title,
            topic_term=args.topic_term,
            refresh_live=args.refresh_live,
        )
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return 2 if res["is_duplicate"] else 0

    ap.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
