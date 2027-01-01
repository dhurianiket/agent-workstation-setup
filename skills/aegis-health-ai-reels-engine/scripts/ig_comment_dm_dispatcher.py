#!/usr/bin/env python3
"""
Aegis Health AI — Automated Instagram Keyword-to-DM Playbook Dispatcher (v1.0)

Polls recent Instagram Reels comments via Meta Graph API (driven every 5 min by LaunchAgent
`ai.aegis.ig.dm.dispatcher.plist`), matches comment keywords (`AEGIS`, `RAG`, `MUSE`) cleanly,
sends the official Meta 1-shot Private Reply DM containing the live Playbook PDF URL, and posts
a concise public confirmation reply (with safe fallback if a comment's Private Reply window or
permission declines).

Safety & Idempotency:
  1. External SSD mount guard (exits 0 non-fatally if SSD is unplugged).
  2. File-locked idempotent ledger (`state/ig_dm_dispatched.json`) — never double-replies to a comment_id.
  3. Skips own account comments (`@aegishealthai.co.in`) and comments already replied to by us.
  4. Never prints or logs access tokens.
"""
from __future__ import annotations

import argparse
import datetime as dt
import fcntl
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from zoneinfo import ZoneInfo

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import meta_reels_insights as mri

STUDIO_ROOT = Path(
    os.environ.get(
        "AEGIS_REELS_STUDIO",
        os.path.abspath("./aegis-reels-studio"),
    )
)
STATE_PATH = STUDIO_ROOT / "state" / "ig_dm_dispatched.json"
LOCK_PATH = STUDIO_ROOT / "state" / ".ig_dm_dispatched.lock"
IST_TZ = ZoneInfo("Asia/Kolkata")
OWN_USERNAMES = {"aegishealthai.co.in", "aegishealthai"}

PLAYBOOK_RULES: List[Dict[str, Any]] = [
    {
        "id": "hny2027_habit_playbook",
        "keywords": [r"\baegis\b", r"\bhabit\b", r"\b66\b", r"\bplaybook\b", r"\b2027\b"],
        "caption_match": ["happy new year 2027", "66-day", "fresh start effect", "dopamine"],
        "private_dm": (
            "Happy New Year 2027! Here is your free 6-Page Printable 66-Day Brain-Wired Habit & Health Reset Playbook PDF "
            "(Wharton Dopamine Cliff, UCL 66-Day Tracker, Stockholm 58.9% Approach Rewrites & 10 Indian If-Then Stacks):\n\n"
            "PDF Download: https://aegishealthai.co.in/playbooks/Aegis_66_Day_Habit_Health_Reset_Playbook_2027.pdf\n\n"
            "Free Indian Blood-Report Tools: https://aegishealthai.co.in/tools\n"
            "Daily AI & Health Briefs: https://blog.aegishealthai.co.in"
        ),
        "public_reply_dm_ok": (
            "Happy New Year 2027! Sent the 6-page 66-Day Habit Reset Playbook PDF to your DMs "
            "(check Message Requests if not following yet) — also available at aegishealthai.co.in/playbooks/Aegis_66_Day_Habit_Health_Reset_Playbook_2027.pdf"
        ),
        "public_reply_dm_fallback": (
            "Happy New Year 2027! Grab your free 6-page 66-Day Habit Playbook PDF directly here: "
            "aegishealthai.co.in/playbooks/Aegis_66_Day_Habit_Health_Reset_Playbook_2027.pdf"
        ),
    },
    {
        "id": "rag_engineering_playbook",
        "keywords": [r"\brag\b", r"\bhnsw\b", r"\bvector\b", r"\bplaybook\b"],
        "caption_match": ["vector embeddings", "hnsw", "10 crore docs", "retrieval-augmented", "rag"],
        "private_dm": (
            "Here is your free 7-Page Production RAG Engineering Playbook PDF (10 Crore Docs in 10ms — 1,536-D Embeddings, "
            "HNSW Tuning M/efConstruction/efSearch, Hybrid BM25 + RRF + Cross-Encoder Python Blueprint & 50-Query Eval Harness):\n\n"
            "PDF Download: https://aegishealthai.co.in/playbooks/Aegis_Production_RAG_Engineering_Playbook_2027.pdf\n\n"
            "Interactive Web Playbook: https://aegishealthai.co.in/engineering-playbook\n"
            "Free Open-Source AI Workstation Repo (MIT): https://github.com/dhurianiket/agent-workstation-setup"
        ),
        "public_reply_dm_ok": (
            "Sent the 7-page Production RAG Engineering Playbook PDF to your DMs "
            "(check Message Requests if not following yet) — direct link: aegishealthai.co.in/playbooks/Aegis_Production_RAG_Engineering_Playbook_2027.pdf"
        ),
        "public_reply_dm_fallback": (
            "Here is the direct link to the free 7-page Production RAG Engineering Playbook PDF: "
            "aegishealthai.co.in/playbooks/Aegis_Production_RAG_Engineering_Playbook_2027.pdf"
        ),
    },
    {
        "id": "uric_acid_crystal_science_guide",
        "keywords": [r"\breport\b", r"\buric\b", r"\bgout\b", r"\bguide\b", r"\bchecklist\b", r"\bpdf\b"],
        "caption_match": ["uric acid", "dal-palak", "fructose", "6.8 mg/dl", "monosodium urate", "big-toe"],
        "private_dm": (
            "Namaste! Here is your free 4-Page Uric Acid 6.8 mg/dL Crystal Science & Printable OPD Guide PDF "
            "(37°C vs 32°C Crystal Physics, NEJM 2004 Dal-Palak vs BMJ 2008 Fructose ATP Trap, 70% Kidney Clearance & 3 ACR 2020 Doctor Questions):\n\n"
            "PDF Download: https://aegishealthai.co.in/playbooks/Aegis_Uric_Acid_Crystal_Science_Guide_2027.pdf\n\n"
            "Free 10-Language Blood Report Analyzer: https://aegishealthai.co.in/tools\n"
            "Educational only — diagnosis ya treatment ke liye apne doctor se salah lein."
        ),
        "public_reply_dm_ok": (
            "DM check karein! Free 4-page Uric Acid 6.8+ Crystal Science & 3-Doctor-Questions Guide PDF bhej diya hai "
            "(check Message Requests if not following) — direct link: aegishealthai.co.in/playbooks/Aegis_Uric_Acid_Crystal_Science_Guide_2027.pdf"
        ),
        "public_reply_dm_fallback": (
            "Grab your free 4-page Uric Acid 6.8+ Crystal Science & 3-Doctor-Questions Guide PDF directly here: "
            "aegishealthai.co.in/playbooks/Aegis_Uric_Acid_Crystal_Science_Guide_2027.pdf"
        ),
    },
    {
        "id": "late_dinner_melatonin_insulin_guide",
        "keywords": [r"\breport\b", r"\bdinner\b", r"\bmelatonin\b", r"\bguide\b", r"\bchecklist\b", r"\bpdf\b"],
        "caption_match": ["late dinner", "melatonin", "raat 9 baje", "10 pm", "mtnr1b", "sleep gap"],
        "private_dm": (
            "Namaste! Here is your free 4-Page Late Dinner, Melatonin-Insulin Clash & 3-Step Evening Checklist PDF "
            "(JCEM 2020 +18% Glucose Spike, Cell Metabolism 2022 2x Hunger Odds, Diabetes Care MTNR1B, Indian Late-Shift Swaps & ICMR-NIN 2024 Protocol):\n\n"
            "PDF Download: https://aegishealthai.co.in/playbooks/Aegis_Late_Dinner_Melatonin_Insulin_Guide_2027.pdf\n\n"
            "Free 10-Language Blood Report Analyzer: https://aegishealthai.co.in/tools\n"
            "Educational only — diagnosis ya treatment ke liye apne doctor se salah lein."
        ),
        "public_reply_dm_ok": (
            "DM check karein! Free 4-page Late Dinner Melatonin-Insulin & 3-Step Evening Checklist PDF bhej diya hai "
            "(check Message Requests if not following) — direct link: aegishealthai.co.in/playbooks/Aegis_Late_Dinner_Melatonin_Insulin_Guide_2027.pdf"
        ),
        "public_reply_dm_fallback": (
            "Grab your free 4-page Late Dinner & 3-Step Evening Checklist PDF directly here: "
            "aegishealthai.co.in/playbooks/Aegis_Late_Dinner_Melatonin_Insulin_Guide_2027.pdf"
        ),
    },
    {
        "id": "jan1_ai_billcut_oss_tools_playbook",
        "keywords": [r"\brepo\b", r"\bcache\b", r"\bbanyan\b", r"\btools\b", r"\bplaybook\b", r"\blink\b", r"\bpdf\b"],
        "caption_match": ["river-1-base", "banyan", "blood-browser", "yetone/alma", "90% caching", "api bill"],
        "private_dm": (
            "Here is your free 4-Page Jan 1 AI API Bill-Cut (-90% Caching / -50% Batch) & 4 Free Open-Source Tools Playbook PDF "
            "(River-1-Base 2.66T + License Catch, HF Banyan ARD 1.0 MCP JSON, blood-browser & yetone/alma quickstart):\n\n"
            "PDF Download: https://aegishealthai.co.in/playbooks/Aegis_Jan1_AI_Bill_Cut_OSS_Tools_Playbook_2027.pdf\n\n"
            "Direct Links: river.ai/river-1-base · github.com/context-dot-dev/blood-browser · github.com/yetone/alma\n"
            "Daily Tech Briefs: https://blog.aegishealthai.co.in"
        ),
        "public_reply_dm_ok": (
            "Sent the free 4-page Jan 1 AI Bill-Cut (-90% Caching) & 4 Free Open-Source Tools Playbook PDF to your DMs! "
            "Direct link: aegishealthai.co.in/playbooks/Aegis_Jan1_AI_Bill_Cut_OSS_Tools_Playbook_2027.pdf"
        ),
        "public_reply_dm_fallback": (
            "Grab your free 4-page Jan 1 AI Bill-Cut & 4 Free Open-Source Tools Playbook PDF directly here: "
            "aegishealthai.co.in/playbooks/Aegis_Jan1_AI_Bill_Cut_OSS_Tools_Playbook_2027.pdf"
        ),
    },
    {
        "id": "muse_workstation_guide",
        "keywords": [r"\bmuse\b", r"\bsetup\b", r"\brepo\b"],
        "caption_match": ["muse", "jolly", "90 auto-select skills"],
        "private_dm": (
            "Here is the complete Free AI Agent Workstation + Meta Muse setup pack:\n\n"
            "1. Meta Muse (Redeem code M0JD2V within 48h for 1B free tokens): https://muse.ai/join\n"
            "2. Open-Source Agent Workstation (MIT, 1-command install): https://github.com/dhurianiket/agent-workstation-setup\n"
            "3. 5 Free API Portals: aistudio.google.com/apikey · build.nvidia.com · serper.dev · exa.ai · tavily.com"
        ),
        "public_reply_dm_ok": (
            "Sent the Muse code (M0JD2V), GitHub repo & 5 official API links to your DMs! Check Message Requests if not following yet."
        ),
        "public_reply_dm_fallback": (
            "Grab the open-source repo at github.com/dhurianiket/agent-workstation-setup and join Meta Muse at muse.ai/join with code M0JD2V (1B free tokens within 48h)!"
        ),
    },
]


def _load_meta_creds() -> Tuple[str, str]:
    token = mri.get_env_var("META_PAGE_ACCESS_TOKEN") or mri.get_env_var("META_ACCESS_TOKEN")
    ig_id = (
        mri.get_env_var("META_IG_ACCOUNT_ID")
        or mri.get_env_var("INSTAGRAM_ACCOUNT_ID")
        or mri.get_env_var("META_INSTAGRAM_BUSINESS_ACCOUNT_ID")
        or mri.get_env_var("IG_BUSINESS_ACCOUNT_ID")
    )
    if not token:
        raise RuntimeError("Missing META_PAGE_ACCESS_TOKEN in ~/.config/aegis-reels/secrets.env")
    if not ig_id:
        url = f"https://graph.facebook.com/v21.0/me/accounts?fields=id,name,instagram_business_account&access_token={urllib.parse.quote(token)}"
        with urllib.request.urlopen(url, timeout=20) as r:
            accts = json.loads(r.read().decode("utf-8"))
        for a in accts.get("data", []):
            iba = a.get("instagram_business_account")
            if iba and iba.get("id"):
                ig_id = str(iba["id"])
                break
    if not ig_id:
        raise RuntimeError("Could not resolve Instagram Business Account ID.")
    return token, ig_id


def _graph_get(path: str, token: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    q = dict(params or {})
    q["access_token"] = token
    url = f"https://graph.facebook.com/v21.0/{path}?{urllib.parse.urlencode(q)}"
    with urllib.request.urlopen(url, timeout=25) as r:
        return json.loads(r.read().decode("utf-8"))


def _graph_post(path: str, token: str, payload: Dict[str, Any]) -> Tuple[bool, Dict[str, Any]]:
    url = f"https://graph.facebook.com/v21.0/{path}?access_token={urllib.parse.quote(token)}"
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            return True, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="ignore")
        try:
            err_obj = json.loads(body)
        except Exception:
            err_obj = {"raw": body[:300]}
        return False, {"http_status": exc.code, "error": err_obj}


def _match_rule(comment_text: str, post_caption: str) -> Optional[Dict[str, Any]]:
    ct = (comment_text or "").strip().lower()
    pc = (post_caption or "").lower()
    if not ct:
        return None
    # Prefer rule where BOTH post caption and keyword match
    for rule in PLAYBOOK_RULES:
        if any(cm in pc for cm in rule["caption_match"]):
            if any(re.search(pat, ct) for pat in rule["keywords"]):
                return rule
    # Secondary exact keyword fallback (e.g., someone comments "RAG", "URIC", "DINNER", or "AEGIS" on any recent reel)
    if re.search(r"\buric\b|\bgout\b", ct):
        return next(r for r in PLAYBOOK_RULES if r["id"] == "uric_acid_crystal_science_guide")
    if re.search(r"\bdinner\b|\bmelatonin\b", ct):
        return next(r for r in PLAYBOOK_RULES if r["id"] == "late_dinner_melatonin_insulin_guide")
    if re.search(r"\bbanyan\b|\bblood-browser\b", ct):
        return next(r for r in PLAYBOOK_RULES if r["id"] == "jan1_ai_billcut_oss_tools_playbook")
    if re.search(r"\brag\b", ct):
        return next(r for r in PLAYBOOK_RULES if r["id"] == "rag_engineering_playbook")
    if re.search(r"\baegis\b", ct):
        return next(r for r in PLAYBOOK_RULES if r["id"] == "hny2027_habit_playbook")
    if re.search(r"\bmuse\b", ct):
        return next(r for r in PLAYBOOK_RULES if r["id"] == "muse_workstation_guide")
    return None


def _load_state() -> Dict[str, Any]:
    if STATE_PATH.is_file():
        try:
            return json.loads(STATE_PATH.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"version": "1.0", "dispatched": {}}


def _save_state(state: Dict[str, Any]) -> None:
    STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = STATE_PATH.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(STATE_PATH)


def main() -> int:
    ap = argparse.ArgumentParser(description="Aegis Instagram Keyword-to-DM Playbook Dispatcher")
    ap.add_argument("--dry-run", action="store_true", help="Inspect comments & matches without sending DMs/replies")
    ap.add_argument("--limit-posts", type=int, default=20, help="Number of recent IG posts to scan")
    ap.add_argument("--max-send", type=int, default=15, help="Max comments to dispatch per poll run")
    args = ap.parse_args()

    if not STUDIO_ROOT.is_dir():
        print(f"[SKIP] External SSD not mounted: {STUDIO_ROOT}")
        return 0

    LOCK_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(LOCK_PATH, "w", encoding="utf-8") as lf:
        try:
            fcntl.flock(lf.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print("[SKIP] Another dispatcher instance is running.")
            return 0

        token, ig_id = _load_meta_creds()
        state = _load_state()
        dispatched: Dict[str, Any] = state.setdefault("dispatched", {})

        media = _graph_get(f"{ig_id}/media", token, {
            "fields": "id,caption,timestamp,permalink,comments_count",
            "limit": args.limit_posts,
        })
        sent_cnt = 0
        for post in media.get("data", []):
            if int(post.get("comments_count") or 0) <= 0:
                continue
            cap = str(post.get("caption") or "")
            coms = _graph_get(f"{post['id']}/comments", token, {
                "fields": "id,username,text,timestamp,replies{id,username,text,timestamp}",
                "limit": 50,
            })
            for c in coms.get("data", []):
                cid = str(c.get("id") or "")
                uname = str(c.get("username") or "").lower()
                ctext = str(c.get("text") or "")
                if not cid or uname in OWN_USERNAMES or cid in dispatched:
                    continue
                replies = (c.get("replies") or {}).get("data") or []
                already_replied_by_us = any(str(rp.get("username") or "").lower() in OWN_USERNAMES for rp in replies)
                if already_replied_by_us:
                    # Record historical replies so we never double-reply on old comments
                    dispatched[cid] = {
                        "status": "PRE_EXISTING_REPLY",
                        "username": uname,
                        "text": ctext,
                        "post_id": post["id"],
                        "recorded_at_ist": dt.datetime.now(IST_TZ).isoformat(),
                    }
                    continue

                rule = _match_rule(ctext, cap)
                if not rule:
                    continue

                if args.dry_run:
                    print(f"[DRY-RUN MATCH] rule={rule['id']} | @{uname} ({cid}) on {post.get('permalink')}: {ctext!r}")
                    continue

                if sent_cnt >= args.max_send:
                    break

                # 1. Attempt official 1-shot Private Reply DM
                dm_ok, dm_res = _graph_post(f"{ig_id}/messages", token, {
                    "recipient": {"comment_id": cid},
                    "message": {"text": rule["private_dm"]},
                })
                # 2. Post concise public confirmation reply (includes direct link either way so nobody misses it!)
                pub_msg = rule["public_reply_dm_ok"] if dm_ok else rule["public_reply_dm_fallback"]
                pub_ok, pub_res = _graph_post(f"{cid}/replies", token, {"message": pub_msg})

                dispatched[cid] = {
                    "status": "DISPATCHED" if (dm_ok or pub_ok) else "FAILED",
                    "rule_id": rule["id"],
                    "username": uname,
                    "text": ctext,
                    "post_id": post["id"],
                    "permalink": post.get("permalink"),
                    "private_dm_ok": dm_ok,
                    "private_dm_result": dm_res,
                    "public_reply_ok": pub_ok,
                    "public_reply_result": pub_res,
                    "dispatched_at_ist": dt.datetime.now(IST_TZ).isoformat(),
                }
                sent_cnt += 1
                print(f"[DISPATCHED] rule={rule['id']} | @{uname} ({cid}) | dm_ok={dm_ok} | pub_ok={pub_ok}")

        state["last_poll_ist"] = dt.datetime.now(IST_TZ).isoformat()
        if not args.dry_run:
            _save_state(state)
        print(f"[POLL COMPLETE] dispatched={sent_cnt} | total_tracked={len(dispatched)}")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
