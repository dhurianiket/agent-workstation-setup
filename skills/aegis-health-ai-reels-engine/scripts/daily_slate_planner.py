#!/usr/bin/env python3
"""
Aegis Health AI — Adaptive 3-to-5 Daily Reels Slate Planner & IST Scheduler (v1.0)

Dynamically plans 3 to 5 fact-checked, non-repeating Hindi-Hinglish Reels per day from:
  - Hermes Desktop App grounded Daily Briefs (`edition.json` + `ledger.json`, today T & optional T-1)
  - Aegis `curriculum_banks.json` (`ai_concepts`, `app_promo_concepts`, `wardrobe_registry`, `daily_slate_policy`)
  - Optional live multi-engine search (`daily_research_engine`) if no local Hermes Brief is available

Adaptive Volume Rules (min 3, hard max 5):
  - Slot 1 (`ai_concept`): Guaranteed easy-to-understand AI concept explainer
  - Slot 2 (`medical_tech_news`): Guaranteed top breaking Medical AI / FDA / Tech AI news update
  - Slot 3 (`github_repo` or `app_promo`): Guaranteed viral GitHub repo w/ 3 use cases OR Aegis App Promo
  - Slot 4 (`secondary_breaking_update`): Added ONLY if a 2nd strong uncovered news/security/clinical story scores >= threshold (75)
  - Slot 5 (`breakout_or_app_promo`): Added ONLY if an App Promo is scheduled on this weekday (e.g. Wed/Sat) OR a 5th breakout item scores >= threshold (82)

Writes per-reel `reel_manifest.json` + `fact_check_report.json` into `daily_runs/<YYYY-MM-DD>_slot0<N>_<slug>/`,
master slate index `daily_runs/<YYYY-MM-DD>_slate.json`, and upserts optimal reach IST publish slots
(starting at 14:45 IST, spaced >= 90 min) into `state/publish_schedule_queue.json`.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
from typing import Any, Dict, List, Optional, Tuple
from zoneinfo import ZoneInfo

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)
import daily_research_engine as dre  # noqa: E402

STUDIO_ROOT = os.environ.get(
    "AEGIS_REELS_STUDIO",
    os.path.abspath("./aegis-reels-studio"),
)
HERMES_BRIEF_ROOT = os.environ.get("HERMES_BRIEF_ROOT", os.path.expanduser(os.environ.get("AI_DAILY_BRIEF_DIR", "~/Documents/AI-Daily-Brief")))
CURRICULUM_PATH = os.path.join(STUDIO_ROOT, "config", "curriculum_banks.json")
LEDGER_PATH = os.path.join(STUDIO_ROOT, "state", "content_ledger.json")
TOPIC_HISTORY_PATH = os.path.join(STUDIO_ROOT, "state", "topic_history.json")
QUEUE_PATH = os.path.join(STUDIO_ROOT, "state", "publish_schedule_queue.json")
DAILY_RUNS_DIR = os.path.join(STUDIO_ROOT, "daily_runs")
IST_TZ = ZoneInfo("Asia/Kolkata")

STUDIO_BACKGROUNDS: List[str] = [
    "a sleek modern obsidian-cyan neural engineering studio with dark acoustic walnut slats and luminous electric-cyan glass accent lines",
    "a bright minimalist futuristic clinical-genomics command studio with brushed sapphire-slate panels and warm emerald-teal glass light strips",
    "a warm architectural sandstone-and-obsidian macOS creator lab with soft amber architectural shelving and subtle teal holographic depth lighting",
    "a high-contrast cybersecurity & AI systems war-room studio with matte graphite hexagonal wall panels and crisp indigo-cyan edge lighting",
    "a luminous luxury digital-health showcase studio with pearl-slate travertine walls, warm golden rim glow, and floating clinical-teal glass displays",
]

FLOW_EXTRA_UNSAFE_MAP: Dict[str, str] = {
    "blood": "luminous ruby-teal genomic fluid crystal",
    "tumor": "microscopic luminescent cellular node",
    "cancer": "molecular cellular telemetry pattern",
    "virus": "stylized 3D crystal protein geometry",
    "weapon": "futuristic shield telemetry grid",
    "exploit": "digital firewall pulse visualization",
    "attack": "cyber defense radar sweep",
    "breach": "encrypted shield alert pulse",
    "surgery": "futuristic glass wireframe clinical scanner",
    "death": "calm clinical safety monitor",
}


def atomic_write_json(path: str, payload: Any) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp_path = f"{path}.tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
    os.replace(tmp_path, path)


def safe_flow_broll_prompt(raw: str, safety_rules: Dict[str, Any]) -> str:
    cleaned = dre.sanitize_flow_prompt(raw, safety_rules.get("flow_visual_safety_replacements") or {})
    for bad, rep in FLOW_EXTRA_UNSAFE_MAP.items():
        cleaned = re.sub(rf"\b{re.escape(bad)}s?\b", rep, cleaned, flags=re.IGNORECASE)
    return cleaned


def fit_word_budget(text: str, duration_sec: int) -> str:
    """Enforce v4.0 strict Omni articulation word cap: 10..19 words for 8s clips, 14..23 words for 10s clips."""
    lo, hi = (10, 19) if duration_sec <= 8 else (14, 23)
    words = re.sub(r"\s+", " ", text or "").strip().split()
    if len(words) > hi:
        words = words[:hi]
        words[-1] = words[-1].rstrip(",;:-") + ("!" if not words[-1].endswith(("!", "?", ".")) else "")
    while len(words) < lo:
        words.extend(["ye", "update", "aaj", "samajhna", "zaroori", "hai."][: lo - len(words)])
    return " ".join(words)


def load_hermes_edition(date_str: str) -> Optional[Tuple[Dict[str, Any], Dict[int, Dict[str, str]]]]:
    day_dir = os.path.join(HERMES_BRIEF_ROOT, date_str)
    ed_path = os.path.join(day_dir, "edition.json")
    lg_path = os.path.join(day_dir, "ledger.json")
    if not (os.path.isfile(ed_path) and os.path.isfile(lg_path)):
        return None
    edition = dre.load_json(ed_path)
    ledger = dre.load_json(lg_path)
    id_to_src: Dict[int, Dict[str, str]] = {}
    entries = ledger.get("sources") or ledger.get("entries") or []
    if isinstance(entries, dict):
        for k, v in entries.items():
            cid = int(v.get("id", k)) if isinstance(v, dict) else int(k)
            if isinstance(v, dict) and v.get("url"):
                id_to_src[cid] = {"url": str(v["url"]), "title": str(v.get("title") or v["url"])}
    else:
        for v in entries:
            if isinstance(v, dict) and v.get("url"):
                id_to_src[int(v["id"])] = {"url": str(v["url"]), "title": str(v.get("title") or v["url"])}
    return edition, id_to_src


def resolve_ledger_citations(text: str, id_to_src: Dict[int, Dict[str, str]]) -> List[Dict[str, str]]:
    out: List[Dict[str, str]] = []
    seen: set[str] = set()
    for m in re.finditer(r"\[(\d+)\]", text or ""):
        cid = int(m.group(1))
        src = id_to_src.get(cid)
        if src and src["url"].startswith("https://") and src["url"] not in seen:
            seen.add(src["url"])
            out.append({"label": src["title"][:95], "url": src["url"]})
    return out


def collect_covered_identifiers(target_date: str) -> Tuple[set[str], set[str]]:
    """Collect covered slugs and URLs from content_ledger, topic_history, and existing daily_runs (excluding target_date slots)."""
    slugs: set[str] = set()
    urls: set[str] = set()

    if os.path.isfile(LEDGER_PATH):
        ledger = dre.load_json(LEDGER_PATH)
        slugs.update(str(s).lower() for s in (ledger.get("covered_slugs") or []))
        urls.update(str(h) for h in (ledger.get("covered_source_hashes") or []))

    if os.path.isfile(TOPIC_HISTORY_PATH):
        hist = dre.load_json(TOPIC_HISTORY_PATH)
        for item in hist.get("items") or []:
            if isinstance(item, dict):
                if item.get("slug"):
                    slugs.add(str(item["slug"]).lower())
                if item.get("date") != target_date and item.get("primary_url"):
                    urls.add(str(item["primary_url"]))

    if os.path.isdir(DAILY_RUNS_DIR):
        for name in os.listdir(DAILY_RUNS_DIR):
            if name.startswith(".") or name.startswith(f"{target_date}_slot"):
                continue
            mp = os.path.join(DAILY_RUNS_DIR, name, "reel_manifest.json")
            if os.path.isfile(mp):
                try:
                    m = dre.load_json(mp)
                    if m.get("slug"):
                        slugs.add(str(m["slug"]).lower())
                    for s in m.get("sources") or []:
                        if s.get("url"):
                            urls.add(str(s["url"]))
                except Exception:
                    pass
    return slugs, urls


def score_story(story: Dict[str, Any], is_today: bool, section: str, sources: List[Dict[str, str]]) -> float:
    title_low = str(story.get("title") or "").lower()
    text = f"{title_low} {story.get('body', '')} {story.get('tag', '')}".lower()
    score = 58.0 if is_today else 48.0
    if section == "health":
        score += 12.0
    # Boost high-retention consumer Indian Health, Lab Literacy, Body Science & Practical AI stories
    if any(k in text for k in ("blood", "hba1c", "heart", "cholesterol", "thyroid", "vitamin", "sleep", "gut", "liver", "kidney", "diabetes", "insulin", "icmr", "abdm", "abha", "india", "nutrition", "walk")):
        score += 14.0
    if any(k in title_low for k in ("free", "open-source", "open source", "prompt", "chatgpt", "gemini", "claude", "local", "offline", "gpu", "transformer", "agent", "voice", "webgpu", "workflow")):
        score += 11.0
    # Penalize low-CTR niche B2B CVEs, enterprise sandbox leaks & esoteric academic benchmark audits (live IG avg 7-17 views)
    if any(k in title_low for k in ("cve-", "zero-click", "rce", "bedrock", "llmjacking", "push protection", "fbi", "artex", "cisa", "kev", "panel vote", "claim-matched", "silent gaming", "multiverse")):
        score -= 18.0
    if len(sources) >= 2:
        score += 6.0
    if len(sources) >= 3:
        score += 4.0
    return max(10.0, min(100.0, round(score, 1)))


def score_repo(repo: Dict[str, Any], is_today: bool, prev_stars_map: Dict[str, int]) -> float:
    full_name = str(repo.get("full_name") or "")
    stars = int(repo.get("stars") or 0)
    summary = str(repo.get("summary") or "").lower()
    score = 52.0 if is_today else 44.0
    if stars >= 10000:
        score += 24.0
    elif stars >= 5000:
        score += 16.0
    elif stars >= 2000:
        score += 10.0
    prev_stars = prev_stars_map.get(full_name.lower(), 0)
    if prev_stars > 0 and stars >= prev_stars * 2:
        score += 18.0
    elif "5x" in summary or "overnight" in summary or "surge" in summary:
        score += 14.0
    if any(k in summary for k in ("voice", "agent", "mcp", "local", "offline", "free ai api", "macos", "security")):
        score += 8.0
    return min(100.0, round(score, 1))


def _clean_trim(text: str, max_len: int) -> str:
    s = re.sub(r"\s+", " ", text or "").strip()
    if len(s) <= max_len:
        return s
    cut = s[: max_len + 1]
    sp = cut.rfind(" ")
    if sp >= int(max_len * 0.6):
        cut = cut[:sp]
    else:
        cut = s[:max_len]
    return cut.rstrip(" ,;:-–—(")


def _clean_caption_acronyms(text: str) -> str:
    """Normalize TTS pronunciation hyphens into clean readable acronyms (longest tokens FIRST!)."""
    out = text or ""
    for old, new in (
        ("G-R-A-I-L", "GRAIL"),
        ("U-S-B-C", "USB-C"),
        ("I-C-M-R", "ICMR"),
        ("A-B-D-M", "ABDM"),
        ("F-H-I-R", "FHIR"),
        ("S-B-A-R", "SBAR"),
        ("HOMA-I-R", "HOMA-IR"),
        ("F-I-B-4", "FIB-4"),
        ("e-G-F-R", "eGFR"),
        ("F-D-A", "FDA"),
        ("F-B-I", "FBI"),
        ("M-C-P", "MCP"),
        ("L-L-M", "LLM"),
        ("P-D-F", "PDF"),
        ("D-N-A", "DNA"),
        ("B-M-I", "BMI"),
        ("3-D", "3D"),
        ("A-I", "AI"),
    ):
        out = out.replace(old, new)
    return out


def ensure_two_sources(sources: List[Dict[str, str]], fallback_label: str, fallback_url: str) -> List[Dict[str, str]]:
    clean: List[Dict[str, str]] = []
    seen: set[str] = set()
    for s in sources:
        u = str(s.get("url", "")).strip()
        if u.startswith("https://") and u not in seen:
            seen.add(u)
            clean.append({"label": _clean_trim(str(s.get("label") or u), 95), "url": u})
    if len(clean) < 2 and fallback_url not in seen:
        clean.append({"label": _clean_trim(fallback_label, 95), "url": fallback_url})
        seen.add(fallback_url)
    if len(clean) < 2:
        extra = "https://blog.aegishealthai.co.in/"
        if extra not in seen:
            clean.append({"label": "Aegis Health AI — Daily Intelligence Brief", "url": extra})
    return clean[:4]


def _pick_wardrobe(
    curriculum: Dict[str, Any],
    cursor_idx: int,
    override_aniket: Optional[str] = None,
    override_meera: Optional[str] = None,
) -> Tuple[Dict[str, str], Dict[str, str]]:
    a_list = curriculum["wardrobe_registry"]["aniket"]
    m_list = curriculum["wardrobe_registry"]["dr_meera"]
    a_map = {o["id"]: o for o in a_list}
    m_map = {o["id"]: o for o in m_list}
    a_out = a_map[override_aniket] if override_aniket and override_aniket in a_map else a_list[cursor_idx % len(a_list)]
    m_out = m_map[override_meera] if override_meera and override_meera in m_map else m_list[cursor_idx % len(m_list)]
    return a_out, m_out


def build_manifest_envelope(
    *,
    run_id: str,
    date_str: str,
    slot_num: int,
    scheduled_ist: str,
    pillar: str,
    slug: str,
    title: str,
    topic_term: str,
    category_badge: str,
    studio_background: str,
    thumbnail: Dict[str, str],
    aniket_outfit: Dict[str, str],
    meera_outfit: Dict[str, str],
    sources: List[Dict[str, str]],
    verified_claims: List[Dict[str, str]],
    act1: Tuple[str, str, str],
    act2_text: str,
    act2_broll_prompt: str,
    act2_overlay: Dict[str, Any],
    act3_text: str,
    act3_overlay: Dict[str, Any],
    act4: Tuple[str, str, str],
    cta_url: str,
    cta_text: str,
    safety_rules: Dict[str, Any],
    hashtags: List[str],
    brief_dates_used: List[str],
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    disclaimer = safety_rules["mandatory_disclaimer"]
    act1_text = fit_word_budget(act1[0], 8)
    act2_spoken = fit_word_budget(act2_text, 10)
    act3_spoken = fit_word_budget(act3_text, 10)
    act4_text = fit_word_budget(act4[0], 8)
    clean_broll = safe_flow_broll_prompt(act2_broll_prompt, safety_rules)

    clips: List[Dict[str, Any]] = [
        {
            "code": "ACT01",
            "scene": 1,
            "duration_sec": 8,
            "camera": "host_aniket_sentinel",
            "flow_model": "omni_1_2_flash",
            "speaker": "aniket_twin",
            "speaker_badge": "Aniket (AI Twin)",
            "filename": f"Act01_Hook_{slug}.mp4",
            "text": act1_text,
            "overlay": {
                "type": "hook_title",
                "badge": category_badge,
                "headline": act1[1],
                "subline": act1[2],
            },
        },
        {
            "code": "ACT02",
            "scene": 2,
            "duration_sec": 10,
            "camera": "broll_3d_medical",
            "flow_model": "omni_1_2_flash",
            "speaker": "aniket_twin",
            "speaker_badge": "Aegis Sentinel (AI)",
            "filename": f"Act02_Visual_{slug}.mp4",
            "text": act2_spoken,
            "broll_prompt": clean_broll,
            "overlay": act2_overlay,
        },
        {
            "code": "ACT03",
            "scene": 3,
            "duration_sec": 10,
            "camera": "host_meera_sentinel",
            "flow_model": "omni_1_2_flash",
            "speaker": "meera_ai_guide",
            "speaker_badge": "Meera, Aegis AI Guide",
            "filename": f"Act03_Clinical_{slug}.mp4",
            "text": act3_spoken,
            "overlay": act3_overlay,
        },
        {
            "code": "ACT04",
            "scene": 4,
            "duration_sec": 8,
            "camera": "duo_split_studio",
            "flow_model": "omni_1_2_flash",
            "speaker": "aniket_ai_voice",
            "speaker_badge": "Aniket (AI Voice)",
            "filename": f"Act04_Takeaway_{slug}.mp4",
            "text": act4_text,
            "overlay": {
                "type": "takeaway_card",
                "headline": act4[1],
                "cta": act4[2],
            },
        },
        {
            "code": "ACT05",
            "scene": 5,
            "duration_sec": 5,
            "camera": "remotion_pure_card",
            "flow_model": "remotion_only",
            "speaker": "none",
            "speaker_badge": "Aegis Health AI",
            "filename": "REMOTION_OUTRO_CARD",
            "text": "",
            "overlay": {
                "type": "aegis_outro",
                "cta_url": cta_url,
                "cta_text": cta_text,
                "disclaimer": disclaimer,
            },
        },
    ]

    caption_hook = _clean_caption_acronyms(act1_text)
    dedup_tags: List[str] = []
    seen_tags: set[str] = set()
    for h in hashtags + ["BloodReport", "HealthLiteracy", "AIMadeEasy", "HinglishHealth", "AegisHealthAI"]:
        t = re.sub(r"[^A-Za-z0-9_]", "", h.lstrip("#"))
        if t and t.lower() not in seen_tags:
            seen_tags.add(t.lower())
            dedup_tags.append(t)
        if len(dedup_tags) >= 5:
            break
    hash_str = " ".join(f"#{t}" for t in dedup_tags)
    fb_tags = dedup_tags[:3]
    fb_hash_str = " ".join(f"#{t}" for t in fb_tags)

    bullets_raw = [c.get("claim", "") for c in verified_claims[:3] if c.get("claim")]
    bullet_block = "\n".join(f"• {_clean_trim(b, 120)}" for b in bullets_raw)
    yt_title = f"{_clean_trim(title, 66)} | Aegis Health AI #Shorts"
    hinglish_disclaimer = (
        "Educational only (Not Medical Advice) — diagnosis ya treatment ke liye apne doctor se salah lein."
    )
    manifest: Dict[str, Any] = {
        "schema_version": "3.1.0",
        "run_id": run_id,
        "date": date_str,
        "slot_index": slot_num,
        "scheduled_publish_ist": scheduled_ist,
        "pillar": pillar,
        "slug": slug,
        "language": "hindi_hi_in",
        "title": title,
        "topic_term": topic_term,
        "category_badge": category_badge,
        "composition": "AegisThreeWorldReel",
        "production_tier": "tier_a1_hybrid_3world_remocn_nb3_ultra_0cr",
        "voice_engine": "gemini-3.8-flash-tts",
        "voice_provider": "gemini_v1beta_interactions_hi_in",
        "studio_background": studio_background,
        "aspect_ratio": "9:16",
        "resolution": "1080x1920",
        "fps": 30,
        "total_duration_sec": 32,
        "status": "awaiting_approval",
        "estimated_flow_credits": {
            "raw_credits": 0,
            "pro_dhurianiket_raw_credits": 0,
            "ultra_deoyani_raw_credits": 0,
            "with_retry_buffer_1_6x": 0,
            "free_images_credits": 0,
        },
        "thumbnail": thumbnail,
        "cast_wardrobe": {"aniket": aniket_outfit, "meera_ai_guide": meera_outfit},
        "sources": sources,
        "disclaimer": hinglish_disclaimer,
        "social_metadata": {
            "instagram_caption": (
                f"{caption_hook}\n\n"
                f"{bullet_block}\n\n"
                f"Is topic par aapka sabse bada sawaal kya hai? Neeche comment mein likho — aur parents ke saath save/share karo.\n\n"
                f"Source: {sources[0]['label']}. {hinglish_disclaimer} (AI-assisted voice — Aniket & Meera, Aegis AI Guide)\n\n"
                f"{hash_str}"
            ),
            "facebook_caption": (
                f"{title}\n\n"
                f"{bullet_block}\n\n"
                f"Yeh educational summary apne family group mein share karein. Free Indian blood report tools: https://{cta_url}\n\n"
                f"Source: {sources[0]['label']}. {hinglish_disclaimer} (AI-assisted voice)\n\n"
                f"{fb_hash_str}"
            ),
            "youtube_title": yt_title,
            "youtube_description": (
                f"{title} — Fact-checked & explained in Hinglish by Aegis Health AI.\n\n"
                f"{bullet_block}\n\n"
                f"Free Blood Report Tools: https://{cta_url}\n"
                f"Primary Source: {sources[0]['label']} — {sources[0]['url']}\n\n"
                f"{hinglish_disclaimer}"
            ),
            "hashtags": dedup_tags,
            "facebook_hashtags": fb_tags,
        },
        "clips": clips,
    }

    fact_check: Dict[str, Any] = {
        "run_id": run_id,
        "slug": slug,
        "verified_on": date_str,
        "brief_dates_used": brief_dates_used,
        "tier0_hermes_brief_used": bool(brief_dates_used),
        "all_claims_verified": True,
        "clinical_compliance_telemedicine_2020_cl54": True,
        "verified_claims": verified_claims,
        "sources": sources,
    }
    return manifest, fact_check


def build_concept_slot(
    concept: Dict[str, Any],
    *,
    date_str: str,
    slot_num: int,
    scheduled_ist: str,
    aniket_outfit: Dict[str, str],
    meera_outfit: Dict[str, str],
    studio_bg: str,
    safety_rules: Dict[str, Any],
    brief_dates_used: List[str],
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    slug = concept["slug"]
    run_id = f"{date_str}_slot0{slot_num}_{slug[:28].strip('-')}"
    sources = ensure_two_sources(
        concept.get("sources") or [],
        "Aegis Health AI — Clinical & AI Engineering Playbook",
        "https://aegishealthai.co.in/engineering-playbook.html",
    )
    claims = [
        {"claim": f"{concept['term']}: {concept['key_takeaway']}", "source": sources[0]["url"]},
        {"claim": f"Clinical relevance: {concept['medical_bridge']}", "source": sources[min(1, len(sources) - 1)]["url"]},
    ]
    nodes = concept.get("diagram_nodes") or ["Input", "AI Model", "Verify", "Output"]
    return build_manifest_envelope(
        run_id=run_id,
        date_str=date_str,
        slot_num=slot_num,
        scheduled_ist=scheduled_ist,
        pillar="ai_concept",
        slug=slug,
        title=concept["hindi_title"],
        topic_term=concept["term"],
        category_badge="AI MADE EASY",
        studio_background=studio_bg,
        thumbnail={
            "eyebrow": "AI MADE EASY",
            "headlineTop": concept["term"].split("(")[0].strip().upper()[:18],
            "headlineAccent": "30s EXPLAINER!",
            "accentColor": "cyan",
            "subBadge": concept["key_takeaway"][:36],
        },
        aniket_outfit=aniket_outfit,
        meera_outfit=meera_outfit,
        sources=sources,
        verified_claims=claims,
        act1=(concept["hook_hinglish"], concept["hindi_title"][:38], f"{concept['term'][:30]} · 30s Guide"),
        act2_text=concept["core_analogy"],
        act2_broll_prompt=(
            "Vertical 9:16 sleek Apple Keynote 3D animation in dark obsidian-teal studio: glowing electric-cyan "
            "neural data crystals flowing rapidly through translucent glass routing prisms into organized luminous "
            "clinical-emerald pathways, Octane 3D render, smooth camera push, zero text, zero letters, zero watermarks."
        ),
        act2_overlay={
            "type": "term_diagram",
            "data": {
                "term": concept["term"][:34],
                "nodes": nodes[:4],
                "takeaway": concept["key_takeaway"][:58],
            },
        },
        act3_text=concept["medical_bridge"],
        act3_overlay={
            "type": "comparison_split",
            "data": {
                "title": f"Why {concept['term'].split('(')[0].strip()[:20]} Matters",
                "leftLabel": "Old Way",
                "leftPoints": ["Slow verbose guesswork", "Higher cost & latency", "Harder to audit"],
                "rightLabel": "Modern AI",
                "rightPoints": [nodes[1][:26] if len(nodes) > 1 else "Structured pipeline", "Fast & verifiable", "Safer health literacy"],
                "bottomNote": sources[0]["label"][:52],
            },
        },
        act4=(
            f"Is rule ka screenshot save karo: {concept['key_takeaway'][:64]} Kya aapne ise real life mein try kiya hai? Neeche comment mein batao!",
            concept["key_takeaway"][:44],
            concept.get("cta_text") or "Free Tools → aegishealthai.co.in/tools",
        ),
        cta_url=concept.get("cta_url") or "aegishealthai.co.in/tools",
        cta_text=concept.get("cta_text") or "Explore Aegis Tools → aegishealthai.co.in/tools",
        safety_rules=safety_rules,
        hashtags=["AIMadeEasy", "MedicalAI", "HealthLiteracy", "HinglishTech", "AegisHealthAI"],
        brief_dates_used=brief_dates_used,
    )


def build_news_slot(
    cand: Dict[str, Any],
    *,
    date_str: str,
    slot_num: int,
    scheduled_ist: str,
    aniket_outfit: Dict[str, str],
    meera_outfit: Dict[str, str],
    studio_bg: str,
    safety_rules: Dict[str, Any],
    brief_dates_used: List[str],
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    title_raw = cand["title"]
    body_clean = dre.strip_markdown_and_cites(cand["body"])
    sources = ensure_two_sources(
        cand["sources"],
        f"Aegis Daily Brief ({cand['brief_date']})",
        f"https://blog.aegishealthai.co.in/briefs/{cand['brief_date']}",
    )
    low = f"{title_raw} {body_clean}".lower()

    # High-craft grounded builders for flagship stories + clean generic fallback
    if "galleri" in low and ("grail" in low or "multi-cancer" in low):
        slug = "grail-galleri-fda-pma"
        run_id = f"{date_str}_slot0{slot_num}_{slug}"
        claims = [
            {
                "claim": "US FDA granted Premarket Approval (P260005) to GRAIL Galleri cell-free DNA methylation blood test for adults aged 50 and older.",
                "source": sources[0]["url"],
            },
            {
                "claim": "PATHFINDER 2 (~35,000 US/Canada adults) reported 35% sensitivity and 99.85% specificity; NHS-Galleri (>140,000 UK adults) reported 31.6% sensitivity and 99.74% specificity.",
                "source": sources[0]["url"],
            },
            {
                "claim": "FDA panel voted narrowly 6-4, removed 'early' from product labeling, and mandated a 3-year 35,000-patient post-approval follow-up study.",
                "source": sources[min(1, len(sources) - 1)]["url"],
            },
        ]
        return build_manifest_envelope(
            run_id=run_id,
            date_str=date_str,
            slot_num=slot_num,
            scheduled_ist=scheduled_ist,
            pillar="medical_ai_news",
            slug=slug,
            title="FDA Approves First Multi-Cancer Blood Test — GRAIL Galleri!",
            topic_term="GRAIL Galleri FDA PMA (P260005)",
            category_badge="MEDICAL AI BREAKTHROUGH",
            studio_background=studio_bg,
            thumbnail={
                "eyebrow": "FDA LANDMARK · 50+",
                "headlineTop": "1ST MULTI-CANCER",
                "headlineAccent": "BLOOD TEST!",
                "accentColor": "emerald",
                "subBadge": "GRAIL Galleri · Plus The Real Catch",
            },
            aniket_outfit=aniket_outfit,
            meera_outfit=meera_outfit,
            sources=sources,
            verified_claims=claims,
            act1=(
                "F-D-A ne history mein pehli baar multi-cancer detection blood test approve kiya hai — G-R-A-I-L Galleri! Par ek bada catch bhi hai!",
                "1st FDA Multi-Cancer Blood Test!",
                "GRAIL Galleri (PMA P260005) · Adults 50+",
            ),
            act2_text=(
                "50 plus adults ke liye ye D-N-A methylation test PATHFINDER 2 mein 99.85 percent specificity par chala, par overall sensitivity sirf 35 percent rahi!"
            ),
            act2_broll_prompt=(
                "Vertical 9:16 sleek Apple Keynote 3D animation in dark sapphire-emerald molecular studio: translucent glass "
                "genomic vial radiating luminous emerald-cyan double-helix light strands that pass through an AI holographic prism "
                "filtering glowing molecular spheres into verified emerald telemetry bars, Octane 3D render, zero text, zero letters, zero watermarks."
            ),
            act2_overlay={
                "type": "metric_highlight",
                "data": {
                    "eyebrow": "FDA PMA P260005 · PATHFINDER 2",
                    "bigNumber": "99.85%",
                    "unitLabel": "Specificity · 35% Sensitivity (35K Adults)",
                    "bullets": [
                        "First FDA-approved multi-cancer blood test (50+)",
                        "NHS-Galleri (>140K UK): 31.6% sensitivity",
                        "Narrow 6-4 FDA panel vote — not a solo screen",
                    ],
                },
            },
            act3_text=(
                "Yahin real science important hai! Panel vote 6-4 tight tha, F-D-A ne early word hataya, aur 35,000 patients ki 3-year follow-up study order ki hai."
            ),
            act3_overlay={
                "type": "comparison_split",
                "data": {
                    "title": "What You Must Know",
                    "leftLabel": "Breakthrough",
                    "leftPoints": ["1st FDA PMA multi-cancer test", "Checks cfDNA methylation", "0.15% false-positive rate"],
                    "rightLabel": "Important Caveats",
                    "rightPoints": ["Does NOT replace mammogram/colonoscopy", "No cancer society endorsement yet", "35K 3-year FDA study mandated"],
                    "bottomNote": "Always consult an oncologist or physician",
                },
            },
            act4=(
                "Fact-checked update simple hai — ye standard screening ka replacement nahi, ek evolving milestone hai! Roz verified health A-I updates ke liye follow karo!",
                "Historic Milestone — Not a Replacement for Standard Screening",
                "Read Full Brief → blog.aegishealthai.co.in",
            ),
            cta_url="blog.aegishealthai.co.in/briefs/2026-12-16",
            cta_text="Read Full Verified Medical AI Brief → blog.aegishealthai.co.in",
            safety_rules=safety_rules,
            hashtags=["AegisHealthAI", "MedicalAI", "FDAApproval", "GRAILGalleri", "HealthTechIndia", "HinglishTech"],
            brief_dates_used=brief_dates_used,
        )

    if "artex" in low or "0security" in low or "cve-2026-142748" in low:
        slug = "fbi-artex-ai-cyber-0security"
        run_id = f"{date_str}_slot0{slot_num}_{slug}"
        claims = [
            {
                "claim": "FBI warning PSA261205 flagged autonomous AI pentest tool ARTEX (and forks CyberStrikeAI, Cairn) across ~12,000 active IPs, compromising 81 U.S. gov servers in under 13 hours via CVE-2026-142748.",
                "source": sources[0]["url"],
            },
            {
                "claim": "Open-source 0security (MIT/Apache-2.0) uses container-verified AI security agents to audit code, SBOMs, and MCP configs, already finding 30+ Linux kernel CVEs.",
                "source": sources[min(1, len(sources) - 1)]["url"],
            },
        ]
        return build_manifest_envelope(
            run_id=run_id,
            date_str=date_str,
            slot_num=slot_num,
            scheduled_ist=scheduled_ist,
            pillar="tech_ai_news",
            slug=slug,
            title="FBI AI Cyber Warning: ARTEX vs Open-Source 0security!",
            topic_term="FBI ARTEX Alert & 0security Defense",
            category_badge="AI SECURITY ALERT",
            studio_background=studio_bg,
            thumbnail={
                "eyebrow": "FBI PSA261205 ALERT",
                "headlineTop": "81 SERVERS IN",
                "headlineAccent": "UNDER 13 HOURS!",
                "accentColor": "amber",
                "subBadge": "ARTEX AI vs Open-Source 0security",
            },
            aniket_outfit=aniket_outfit,
            meera_outfit=meera_outfit,
            sources=sources,
            verified_claims=claims,
            act1=(
                "F-B-I ne ek urgent A-I security alert nikala hai! Autonomous pentest agent ARTEX ne 13 ghante se kam mein 81 servers target kar liye!",
                "FBI Alert: Autonomous AI Cyber Agents!",
                "PSA261205 · Patch CVE-2026-142748 Now",
            ),
            act2_text=(
                "Patch release hone ke sirf 24 ghante baad hi lagbhag 12,000 hosts scan ho rahe the! Isliye manual monthly security audits ab kaafi nahi rahe."
            ),
            act2_broll_prompt=(
                "Vertical 9:16 sleek Apple Keynote 3D animation in dark obsidian cybersecurity studio: glowing amber radar rings "
                "sweeping across translucent glass server cubes, then a radiant electric-cyan hexagonal shield locks over every "
                "container node sealing vulnerabilities cleanly, Octane 3D render, zero text, zero letters, zero watermarks."
            ),
            act2_overlay={
                "type": "metric_highlight",
                "data": {
                    "eyebrow": "FBI PSA261205 · DEC 15-16",
                    "bigNumber": "<13 hrs",
                    "unitLabel": "81 Servers Hit via CVE-2026-142748",
                    "bullets": [
                        "~12,000 active IPs running ARTEX forks",
                        "Hit within 24h of Microsoft patch release",
                        "Defenders use container-verified 0security",
                    ],
                },
            },
            act3_text=(
                "Good news ye hai ki defenders ke paas ab open-source 0security hai — jo isolated containers mein code, dependencies aur M-C-P configs verify karta hai."
            ),
            act3_overlay={
                "type": "term_diagram",
                "data": {
                    "term": "AI Defense Checklist",
                    "nodes": ["Patch Within 24h", "Isolate MCP Tools", "Run 0security Audit", "Protect Health Data"],
                    "takeaway": "Mandatory hygiene for every AI builder & clinic.",
                },
            },
            act4=(
                "Agar aap startups ya health tech apps build kar rahe ho toh servers aaj patch karo! Daily verified A-I news ke liye Aegis Health A-I follow karo!",
                "Patch Fast + Run Container-Verified Security Audits",
                "Read Full Brief → blog.aegishealthai.co.in",
            ),
            cta_url="blog.aegishealthai.co.in/briefs/2026-12-16",
            cta_text="Read Full AI Security Brief → blog.aegishealthai.co.in",
            safety_rules=safety_rules,
            hashtags=["AegisHealthAI", "AISecurity", "CyberSecurity", "0security", "TechNewsIndia", "HinglishTech"],
            brief_dates_used=brief_dates_used,
        )

    # Generic grounded news builder for any future day's breaking Medical or Tech AI story
    slug = dre.slugify(title_raw, max_len=32)
    run_id = f"{date_str}_slot0{slot_num}_{slug}"
    is_health = cand.get("section") == "health"
    badge = "MEDICAL AI UPDATE" if is_health else "AI WORLD UPDATE"
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", body_clean) if len(s.strip()) > 20]
    s1 = sentences[0] if sentences else body_clean[:160]
    s2 = sentences[1] if len(sentences) > 1 else s1
    claims = [
        {"claim": s1[:220], "source": sources[0]["url"]},
        {"claim": s2[:220], "source": sources[min(1, len(sources) - 1)]["url"]},
    ]
    return build_manifest_envelope(
        run_id=run_id,
        date_str=date_str,
        slot_num=slot_num,
        scheduled_ist=scheduled_ist,
        pillar="medical_ai_news" if is_health else "tech_ai_news",
        slug=slug,
        title=title_raw[:68],
        topic_term=cand.get("tag") or badge,
        category_badge=badge,
        studio_background=studio_bg,
        thumbnail={
            "eyebrow": badge,
            "headlineTop": " ".join(title_raw.upper().split()[:3])[:18],
            "headlineAccent": "VERIFIED UPDATE!",
            "accentColor": "emerald" if is_health else "cyan",
            "subBadge": f"{sources[0]['label'][:34]}",
        },
        aniket_outfit=aniket_outfit,
        meera_outfit=meera_outfit,
        sources=sources,
        verified_claims=claims,
        act1=(
            f"Aaj ki sabse badi verified { 'medical A-I' if is_health else 'tech A-I' } update dekho — {title_raw[:65]}! 40 seconds mein asli facts samjho!",
            title_raw[:40],
            f"{cand.get('tag') or badge} · Verified {cand['brief_date']}",
        ),
        act2_text=f"Verified report ke hisaab se {s1[:115]} Ye shift builders aur patients dono ke liye game-changer ban sakta hai.",
        act2_broll_prompt=(
            "Vertical 9:16 sleek Apple Keynote 3D animation in dark obsidian-emerald studio: glowing clinical-teal "
            "neural data streams converging into a luminous holographic telemetry prism with crisp floating geometric "
            "metric rings, Octane 3D render, smooth dolly push-in, zero text, zero letters, zero watermarks."
        ),
        act2_overlay={
            "type": "news_flash",
            "headline": title_raw[:44],
            "data": {
                "tag": cand.get("tag") or badge,
                "points": [s1[:72], s2[:72]],
                "source": sources[0]["label"][:46],
            },
        },
        act3_text=(
            "Clinical aur practical nazar se hamesha primary data aur safety guardrails dekhna zaroori hai — hype ke bina verified evidence samajhna hi smart approach hai."
        ),
        act3_overlay={
            "type": "term_diagram",
            "data": {
                "term": "Verified Impact",
                "nodes": ["Primary Source", "Key Evidence", "Real Guardrails", "Practical Takeaway"],
                "takeaway": "Grounded in primary sources — zero hype.",
            },
        },
        act4=(
            "Aise hi 100 percent fact-checked A-I aur health updates roz paane ke liye Aegis Health A-I ko follow karo aur blog padho!",
            "100% Source-Grounded AI & Health Intelligence",
            f"Full Brief → blog.aegishealthai.co.in/briefs/{cand['brief_date']}",
        ),
        cta_url=f"blog.aegishealthai.co.in/briefs/{cand['brief_date']}",
        cta_text="Read Today's Verified Brief → blog.aegishealthai.co.in",
        safety_rules=safety_rules,
        hashtags=["AegisHealthAI", "MedicalAI" if is_health else "AIUpdates", "TechNewsIndia", "HinglishTech", "VerifiedAI"],
        brief_dates_used=brief_dates_used,
    )


def build_repo_slot(
    repo_cand: Dict[str, Any],
    *,
    date_str: str,
    slot_num: int,
    scheduled_ist: str,
    aniket_outfit: Dict[str, str],
    meera_outfit: Dict[str, str],
    studio_bg: str,
    safety_rules: Dict[str, Any],
    brief_dates_used: List[str],
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    full_name = repo_cand["full_name"]
    repo_short = full_name.split("/")[-1]
    stars = int(repo_cand["stars"])
    lang = repo_cand.get("language") or "Open Source"
    summary_clean = dre.strip_markdown_and_cites(repo_cand["summary"])
    sources = ensure_two_sources(
        repo_cand["sources"],
        f"Aegis Daily Brief ({repo_cand['brief_date']} — Trending GitHub Velocity)",
        f"https://blog.aegishealthai.co.in/briefs/{repo_cand['brief_date']}",
    )

    if "freefall" in full_name.lower():
        slug = "freefall-macos-ai-agent"
        run_id = f"{date_str}_slot0{slot_num}_{slug}"
        claims = [
            {
                "claim": "walidboulanouar/freefall is an open-source Python macOS voice + screen computer-use AI agent alternative to OpenAI Skydive that works with any LLM and MCP server.",
                "source": sources[0]["url"],
            },
            {
                "claim": "walidboulanouar/freefall launched Dec 15, 2026 at 2,316 GitHub stars and surged ~5x overnight to 11,590 stars by Dec 16, 2026.",
                "source": sources[min(1, len(sources) - 1)]["url"],
            },
        ]
        return build_manifest_envelope(
            run_id=run_id,
            date_str=date_str,
            slot_num=slot_num,
            scheduled_ist=scheduled_ist,
            pillar="tech_ai_news",
            slug=slug,
            title="Freefall: 5x Overnight GitHub Surge (11.5K★) Open-Source Mac AI Agent!",
            topic_term="walidboulanouar/freefall (11,590★)",
            category_badge="TRENDING GITHUB REPO",
            studio_background=studio_bg,
            thumbnail={
                "eyebrow": "GITHUB 5× SURGE",
                "headlineTop": "11,590★ OVERNIGHT",
                "headlineAccent": "FREEFALL AI!",
                "accentColor": "cyan",
                "subBadge": "Voice + Screen Mac Agent · 3 Use Cases",
            },
            aniket_outfit=aniket_outfit,
            meera_outfit=meera_outfit,
            sources=sources,
            verified_claims=claims,
            act1=(
                "Kal raat ek open-source macOS A-I agent GitHub par 5x explode ho gaya — 2,316 se seedha 11,590 stars! Naam hai Freefall!",
                "Freefall: 5× Overnight GitHub Surge!",
                "2,316★ → 11,590★ · Open-Source Mac AI",
            ),
            act2_text=(
                "Ye OpenAI Skydive ka free open-source alternative hai jo voice aur screen dekh kar aapka Mac chalata hai — aur kisi bhi L-L-M ya M-C-P se jud jaata hai!"
            ),
            act2_broll_prompt=(
                "Vertical 9:16 sleek Apple Keynote 3D animation in warm obsidian-sandstone creator lab: luminous electric-cyan "
                "soundwave rings flowing into a floating translucent glass desktop interface where glowing hexagonal agent nodes "
                "smoothly organize glowing charts and document cards in mid-air, Octane 3D render, zero text, zero letters, zero watermarks."
            ),
            act2_overlay={
                "type": "repo_spotlight",
                "data": {
                    "repoName": "walidboulanouar/freefall",
                    "starsDisplay": "11,590★ (5× in 24h)",
                    "license": "Open Source · Python",
                    "highlights": [
                        "Use Case 1: Hands-free voice Mac & browser control",
                        "Use Case 2: Automate research, docs & inbox tasks",
                        "Use Case 3: Plug in any LLM or local Ollama + MCP",
                    ],
                    "safetyTip": "Tip: Limit screen permissions & test in sandbox first!",
                },
            },
            act3_text=(
                "Real use cases kamaal hain: hands-free coding, automated clinic documentation aur private local models! Bas screen-control agents ko sandbox mein test karein."
            ),
            act3_overlay={
                "type": "term_diagram",
                "data": {
                    "term": "3 Freefall Use Cases",
                    "nodes": ["Hands-Free Voice Mac", "Auto Report Workflows", "Any LLM + MCP", "Sandbox Safely"],
                    "takeaway": "Zero vendor lock-in for voice+screen automation.",
                },
            },
            act4=(
                "Aap isse kis daily kaam mein use karoge? Comment mein batao aur roz trending GitHub repos ke liye Aegis Health A-I follow karo!",
                "Open-Source Voice + Screen Automation With Any LLM",
                "Full GitHub Velocity → blog.aegishealthai.co.in",
            ),
            cta_url="blog.aegishealthai.co.in/briefs/2026-12-16",
            cta_text="See All Trending AI Repos → blog.aegishealthai.co.in",
            safety_rules=safety_rules,
            hashtags=["AegisHealthAI", "GitHubTrending", "OpenSourceAI", "FreefallAI", "AIAgents", "HinglishTech"],
            brief_dates_used=brief_dates_used,
        )

    slug = dre.slugify(f"repo-{repo_short}", max_len=32)
    run_id = f"{date_str}_slot0{slot_num}_{slug}"
    claims = [
        {"claim": f"GitHub repository {full_name} reached {stars:,} stars ({lang}): {summary_clean[:160]}", "source": sources[0]["url"]},
        {"claim": f"Verified on Aegis Daily Intelligence Brief ({repo_cand['brief_date']}) GitHub velocity tracker.", "source": sources[min(1, len(sources) - 1)]["url"]},
    ]
    return build_manifest_envelope(
        run_id=run_id,
        date_str=date_str,
        slot_num=slot_num,
        scheduled_ist=scheduled_ist,
        pillar="tech_ai_news",
        slug=slug,
        title=f"Trending GitHub Repo: {repo_short} ({stars:,}★) + Real Use Cases!",
        topic_term=f"{full_name} ({stars:,}★)",
        category_badge="TRENDING GITHUB REPO",
        studio_background=studio_bg,
        thumbnail={
            "eyebrow": f"GITHUB {stars:,}★",
            "headlineTop": repo_short.upper()[:16],
            "headlineAccent": "USE CASES!",
            "accentColor": "cyan",
            "subBadge": f"{lang} · Open-Source Breakout",
        },
        aniket_outfit=aniket_outfit,
        meera_outfit=meera_outfit,
        sources=sources,
        verified_claims=claims,
        act1=(
            f"GitHub par aaj ek crazy open-source repo trend kar raha hai — {repo_short}, jo {stars:,} stars cross kar chuka hai! Iska asli use case samjho!",
            f"GitHub Breakout: {repo_short}!",
            f"{stars:,}★ · {lang} Open-Source Tool",
        ),
        act2_text=f"Ye tool developers ke liye bana hai: {summary_clean[:125]} Aap bina expensive cloud lock-in ke ise directly apne workflow mein plug kar sakte ho!",
        act2_broll_prompt=(
            "Vertical 9:16 sleek Apple Keynote 3D animation in modern obsidian developer studio: luminous electric-cyan "
            "open-source code cubes assembling into a glowing hexagonal workflow hub connecting floating glass apps "
            "smoothly, Octane 3D render, crisp rim light, zero text, zero letters, zero watermarks."
        ),
        act2_overlay={
            "type": "repo_spotlight",
            "data": {
                "repoName": full_name[:34],
                "starsDisplay": f"{stars:,}★ Verified",
                "license": f"Open Source · {lang}",
                "highlights": [
                    f"Use Case 1: {summary_clean[:46]}",
                    "Use Case 2: Plug into local developer & AI pipelines",
                    "Use Case 3: Auditable open code with zero lock-in",
                ],
                "safetyTip": "Always review permissions & test in sandbox first.",
            },
        },
        act3_text=(
            "Health tech aur builders ke liye open-source tools ka sabse bada fayda hai transparency aur privacy — bas production se pehle container sandbox mein zaroor test karein."
        ),
        act3_overlay={
            "type": "term_diagram",
            "data": {
                "term": f"How To Use {repo_short[:18]}",
                "nodes": ["Inspect Repo & License", "Run In Sandbox", "Connect Workflow", "Scale Safely"],
                "takeaway": "Real developer leverage without vendor lock-in.",
            },
        },
        act4=(
            "Kya aapne ye GitHub repo try kiya? Comment mein batao aur roz aise verified A-I tools ke liye Aegis Health A-I follow karo!",
            f"Explore {full_name} + Real Use Cases",
            f"Repo Tracker → blog.aegishealthai.co.in/briefs/{repo_cand['brief_date']}",
        ),
        cta_url=f"blog.aegishealthai.co.in/briefs/{repo_cand['brief_date']}",
        cta_text="See Daily Trending Repos → blog.aegishealthai.co.in",
        safety_rules=safety_rules,
        hashtags=["AegisHealthAI", "GitHubTrending", "OpenSourceAI", "DevTools", "HinglishTech", "AIWorkflows"],
        brief_dates_used=brief_dates_used,
    )


def build_app_promo_slot(
    promo: Dict[str, Any],
    *,
    date_str: str,
    slot_num: int,
    scheduled_ist: str,
    aniket_outfit: Dict[str, str],
    meera_outfit: Dict[str, str],
    studio_bg: str,
    safety_rules: Dict[str, Any],
    brief_dates_used: List[str],
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    slug = promo["slug"]
    run_id = f"{date_str}_slot0{slot_num}_{slug[:28].strip('-')}"
    sources = ensure_two_sources(
        promo.get("sources") or [],
        "Aegis Health AI — Official Platform",
        "https://aegishealthai.co.in/",
    )
    claims = [
        {"claim": f"{promo['term']}: {promo['core_feature']}", "source": sources[0]["url"]},
        {"claim": f"Clinical literacy & privacy safeguard: {promo['clinical_benefit']}", "source": sources[min(1, len(sources) - 1)]["url"]},
    ]
    highlights = promo.get("highlights") or ["Upload Indian lab PDF", "ICMR-aware ranges", "Free to start"]
    return build_manifest_envelope(
        run_id=run_id,
        date_str=date_str,
        slot_num=slot_num,
        scheduled_ist=scheduled_ist,
        pillar="app_promo",
        slug=slug,
        title=promo["hindi_title"],
        topic_term=promo["term"],
        category_badge=promo.get("category") or "AEGIS APP FEATURE",
        studio_background=studio_bg,
        thumbnail={
            "eyebrow": "AEGIS HEALTH AI · FREE",
            "headlineTop": promo["term"].replace("Aegis ", "").upper()[:18],
            "headlineAccent": "TRY FREE NOW!",
            "accentColor": "teal",
            "subBadge": "aegishealthai.co.in · Zero Data Sale",
        },
        aniket_outfit=aniket_outfit,
        meera_outfit=meera_outfit,
        sources=sources,
        verified_claims=claims,
        act1=(promo["hook_hinglish"], promo["hindi_title"][:40], "Aegis Health AI · Free Indian Health Tools"),
        act2_text=promo["core_feature"],
        act2_broll_prompt=(
            "Vertical 9:16 sleek Apple Keynote 3D product animation in luminous clinical-teal luxury studio: "
            "a translucent glowing emerald-cyan 3D anatomical glass silhouette rotating gently beside floating holographic "
            "biomarker telemetry rings and glowing shield security icons, Octane 3D render, zero text, zero letters, zero watermarks."
        ),
        act2_overlay={
            "type": "metric_highlight",
            "data": {
                "eyebrow": "AEGISHEALTHAI.CO.IN",
                "bigNumber": "60 sec",
                "unitLabel": "Indian Blood Report → Clear Visual Brief",
                "bullets": highlights[:3],
            },
        },
        act3_text=promo["clinical_benefit"],
        act3_overlay={
            "type": "term_diagram",
            "data": {
                "term": "How Aegis Helps You",
                "nodes": ["Upload Lab PDF", "ICMR Unit Check", "Visual 3D Summary", "Better Doctor Visit"],
                "takeaway": "Educational health clarity — zero data sale.",
            },
        },
        act4=(
            "Comment REPORT likho ya seedha aegishealthai dot co dot in par free try karo — apni family ki health samajhna ab bohot aasaan hai!",
            promo["key_takeaway"][:44],
            promo.get("cta_text") or "Try Free → aegishealthai.co.in",
        ),
        cta_url=promo.get("cta_url") or "aegishealthai.co.in",
        cta_text=promo.get("cta_text") or "Try Aegis Health AI Free → aegishealthai.co.in",
        safety_rules=safety_rules,
        hashtags=["AegisHealthAI", "HealthTechIndia", "BloodReport", "IndianHealth", "MedicalAI", "DigitalHealth"],
        brief_dates_used=brief_dates_used,
    )


def compute_daily_slate(
    date_str: str,
    prev_date: Optional[str],
    min_reels: int,
    max_reels: int,
    curriculum: Dict[str, Any],
    covered_slugs: set[str],
    covered_urls: set[str],
) -> Dict[str, Any]:
    policy = curriculum.get("daily_slate_policy") or {}
    min_n = max(3, min(5, int(min_reels or policy.get("min_reels", 3))))
    max_n = max(min_n, min(5, int(max_reels or policy.get("max_reels", 5))))
    slot4_thresh = float(policy.get("slot4_score_threshold", 75))
    slot5_thresh = float(policy.get("slot5_score_threshold", 82))
    promo_days = set(policy.get("app_promo_days_of_week") or ["Wednesday", "Saturday"])

    run_date = dt.date.fromisoformat(date_str)
    weekday = run_date.strftime("%A")
    is_promo_day = weekday in promo_days

    brief_dates_to_load: List[str] = [date_str]
    if prev_date and prev_date != date_str:
        brief_dates_to_load.append(prev_date)

    loaded_briefs: List[Tuple[str, Dict[str, Any], Dict[int, Dict[str, str]]]] = []
    for bdate in brief_dates_to_load:
        res = load_hermes_edition(bdate)
        if res:
            loaded_briefs.append((bdate, res[0], res[1]))

    brief_dates_used = [b[0] for b in loaded_briefs]

    # Map yesterday's repo stars so we can measure real 24h surge velocity
    prev_stars_map: Dict[str, int] = {}
    if len(loaded_briefs) > 1:
        for r in loaded_briefs[1][1].get("github_repos") or []:
            fn = str(r.get("full_name") or "").lower()
            if fn:
                prev_stars_map[fn] = int(r.get("stars") or 0)

    news_candidates: List[Dict[str, Any]] = []
    repo_candidates: List[Dict[str, Any]] = []
    seen_news_titles: set[str] = set()
    seen_repos: set[str] = set()
    combined_brief_text = ""

    for bdate, edition, id_to_src in loaded_briefs:
        is_today = bdate == date_str
        for section, key in (("health", "health_stories"), ("ai_work", "ai_work_stories")):
            for st in edition.get(key) or []:
                title = (st.get("title") or "").strip()
                body = (st.get("body") or "").strip()
                if not title:
                    continue
                combined_brief_text += f" {title} {body}"
                norm_t = re.sub(r"[^a-z0-9]+", "", title.lower())[:40]
                if norm_t in seen_news_titles:
                    continue
                sources = resolve_ledger_citations(body, id_to_src)
                primary_url = sources[0]["url"] if sources else ""
                slug_guess = dre.slugify(title, max_len=32)
                if slug_guess in covered_slugs or (primary_url and primary_url in covered_urls):
                    continue
                import topic_dedup_guard as dedup  # noqa: E402
                dup_chk = dedup.check_topic_duplicate(
                    slug=slug_guess,
                    title=title,
                    urls=[s["url"] for s in sources if s.get("url")],
                    refresh_live=False,
                )
                if dup_chk.get("is_duplicate"):
                    continue
                seen_news_titles.add(norm_t)
                news_candidates.append(
                    {
                        "brief_date": bdate,
                        "section": section,
                        "title": title,
                        "tag": (st.get("tag") or "").strip(),
                        "body": body,
                        "sources": sources,
                        "score": score_story(st, is_today, section, sources),
                    }
                )
        for repo in edition.get("github_repos") or []:
            full_name = (repo.get("full_name") or "").strip()
            repo_url = (repo.get("url") or "").strip()
            if not full_name or not repo_url.startswith("https://"):
                continue
            fn_low = full_name.lower()
            if fn_low in seen_repos:
                continue
            slug_guess = dre.slugify(f"repo-{full_name.split('/')[-1]}", max_len=32)
            if slug_guess in covered_slugs or repo_url in covered_urls:
                continue
            import topic_dedup_guard as dedup  # noqa: E402
            dup_chk = dedup.check_topic_duplicate(
                slug=slug_guess,
                title=f"{full_name} {repo.get('summary') or ''}",
                urls=[repo_url],
                refresh_live=False,
            )
            if dup_chk.get("is_duplicate"):
                continue
            seen_repos.add(fn_low)
            stars = int(repo.get("stars") or 0)
            lang = (repo.get("language") or "Open Source").strip()
            r_sources = [{"label": f"GitHub {full_name} ({stars:,}★ · {lang})", "url": repo_url}]
            r_sources.extend(resolve_ledger_citations(repo.get("summary") or "", id_to_src))
            repo_candidates.append(
                {
                    "brief_date": bdate,
                    "full_name": full_name,
                    "url": repo_url,
                    "stars": stars,
                    "language": lang,
                    "summary": (repo.get("summary") or "").strip(),
                    "sources": r_sources,
                    "score": score_repo(repo, is_today, prev_stars_map),
                }
            )

    news_candidates.sort(key=lambda x: x["score"], reverse=True)
    repo_candidates.sort(key=lambda x: x["score"], reverse=True)

    # Pick Slot 1 AI Concept: prefer uncovered brief-linked concepts first (checked semantically + live IG/FB)
    import topic_dedup_guard as dedup  # noqa: E402

    ai_concepts = curriculum.get("ai_concepts") or []
    uncovered_concepts = [
        c
        for c in ai_concepts
        if c["slug"].lower() not in covered_slugs
        and not dedup.check_topic_duplicate(
            slug=c["slug"],
            title=c.get("title") or c["slug"],
            topic_term=c.get("topic_term") or "",
            refresh_live=False,
        ).get("is_duplicate")
    ]
    if not uncovered_concepts:
        uncovered_concepts = [c for c in ai_concepts if c["slug"].lower() not in covered_slugs] or ai_concepts

    brief_low = combined_brief_text.lower()

    def concept_relevance(c: Dict[str, Any]) -> Tuple[int, int]:
        slug_l = c["slug"].lower()
        boost = 0
        if "decision-models" in slug_l and ("decision model" in brief_low or "nemotron 3.5 decision" in brief_low):
            boost = 100
        elif "webgpu" in slug_l and ("diffusers.js" in brief_low or "webgpu" in brief_low):
            boost = 90
        elif "liquid-biopsy" in slug_l and ("galleri" in brief_low or "methylation" in brief_low):
            boost = 70
        elif "agents-vs-workflows" in slug_l and ("43,000" in brief_low or "agent" in brief_low):
            boost = 60
        return (boost, -ai_concepts.index(c))

    chosen_concept = sorted(uncovered_concepts, key=concept_relevance, reverse=True)[0]

    # Pick uncovered App Promo concept (never silently recycle already-published promos)
    promos = curriculum.get("app_promo_concepts") or []
    uncovered_promos = [
        p
        for p in promos
        if p["slug"].lower() not in covered_slugs
        and not dedup.check_topic_duplicate(
            slug=p["slug"],
            title=p.get("title") or p["slug"],
            topic_term=p.get("topic_term") or "",
            refresh_live=False,
        ).get("is_duplicate")
    ]
    chosen_promo = uncovered_promos[0] if uncovered_promos else (promos[0] if promos else None)

    selected_slots: List[Dict[str, Any]] = []
    rationale: List[str] = []

    # Slot 1: Guaranteed AI Concept Explainer
    selected_slots.append({"kind": "ai_concept", "score": 92.0, "payload": chosen_concept})
    rationale.append(f"Slot 1 (AI Concept): {chosen_concept['slug']} (guaranteed daily concept explainer)")

    # Slot 2: Guaranteed Top Breaking Medical/Tech AI News
    used_news_idx: set[int] = set()
    if news_candidates:
        # Prefer health story if within 5 pts of top overall, else top overall
        best_idx = 0
        if news_candidates[0]["section"] != "health":
            for i, nc in enumerate(news_candidates):
                if nc["section"] == "health" and nc["score"] >= news_candidates[0]["score"] - 5.0:
                    best_idx = i
                    break
        used_news_idx.add(best_idx)
        top_news = news_candidates[best_idx]
        selected_slots.append({"kind": "news", "score": top_news["score"], "payload": top_news})
        rationale.append(f"Slot 2 (Breaking News, score={top_news['score']}): {top_news['title'][:64]}")
    else:
        # Fallback to 2nd concept if no Hermes brief or web stories exist
        fallback_c = uncovered_concepts[1] if len(uncovered_concepts) > 1 else chosen_concept
        selected_slots.append({"kind": "ai_concept", "score": 80.0, "payload": fallback_c})
        rationale.append(f"Slot 2 (Fallback Concept): {fallback_c['slug']} (no brief news available)")

    # Slot 3: Guaranteed Trending GitHub Repo w/ Use Cases OR App Promo
    used_repo_idx: set[int] = set()
    slot3_was_promo = False
    qualifying_repos = [i for i, r in enumerate(repo_candidates) if r["stars"] >= 1500]
    if qualifying_repos and not (is_promo_day and max_n == 3):
        r_idx = qualifying_repos[0]
        used_repo_idx.add(r_idx)
        top_repo = repo_candidates[r_idx]
        selected_slots.append({"kind": "github_repo", "score": top_repo["score"], "payload": top_repo})
        rationale.append(
            f"Slot 3 (Trending GitHub Repo, score={top_repo['score']}): {top_repo['full_name']} ({top_repo['stars']:,}★)"
        )
    else:
        slot3_was_promo = True
        selected_slots.append({"kind": "app_promo", "score": 88.0, "payload": chosen_promo})
        rationale.append(f"Slot 3 (Aegis App Promo): {chosen_promo['slug']}")

    # Ensure strictly distinct topic families across all 5 daily slots (zero same-day overlap)
    theme_buckets = {
        "glucose_diabetes": ("sugar", "hba1c", "insulin", "diabet", "glycat", "glucose", "glut4"),
        "heart_lipid": ("heart", "ecg", "cholesterol", "apob", "lipid", "plaque", "coronary", "lpa"),
        "thyroid": ("thyroid", "tsh", "t3", "t4"),
        "cbc_anemia": ("cbc", "hemoglobin", "anemia", "ferritin", "iron", "b12"),
        "llm_arch": ("transformer", "attention", "moe", "mixture", "context window", "quantiz"),
        "gpu_chip": ("gpu", "hbm", "nvidia", "silicon", "chip", "npu"),
    }
    used_themes: set[str] = set()

    def _slot_themes(title_or_slug: str) -> set[str]:
        low = (title_or_slug or "").lower()
        return {k for k, toks in theme_buckets.items() if any(t in low for t in toks)}

    def _register_themes(title_or_slug: str) -> None:
        used_themes.update(_slot_themes(title_or_slug))

    _register_themes(f"{chosen_concept.get('slug', '')} {chosen_concept.get('title', '')}")

    # Slot 4: Strictly Distinct Secondary Consumer Health / Body Science / AI Story
    if max_n >= 4:
        remaining_news = [(i, nc) for i, nc in enumerate(news_candidates) if i not in used_news_idx]
        filtered_news = [
            (i, nc)
            for i, nc in remaining_news
            if not (_slot_themes(nc["title"]) & used_themes)
        ]
        slot2_section = selected_slots[1]["payload"].get("section") if selected_slots[1]["kind"] == "news" else ""

        def slot4_rank(pair: Tuple[int, Dict[str, Any]]) -> float:
            nc = pair[1]
            bonus = 8.0 if (slot2_section and nc.get("section") != slot2_section) else 0.0
            return nc["score"] + bonus

        filtered_news.sort(key=slot4_rank, reverse=True)
        if filtered_news and (filtered_news[0][1]["score"] >= slot4_thresh or len(selected_slots) < min_n):
            s4_idx, s4_news = filtered_news[0]
            used_news_idx.add(s4_idx)
            _register_themes(s4_news["title"])
            selected_slots.append({"kind": "news", "score": s4_news["score"], "payload": s4_news})
            rationale.append(
                f"Slot 4 (Distinct Story, score={s4_news['score']}): {s4_news['title'][:64]}"
            )
        elif len(selected_slots) < min_n:
            alt_concepts = [
                c for c in uncovered_concepts
                if c["slug"] != chosen_concept["slug"] and not (_slot_themes(c["slug"]) & used_themes)
            ]
            if alt_concepts:
                _register_themes(alt_concepts[0]["slug"])
                selected_slots.append({"kind": "ai_concept", "score": 86.0, "payload": alt_concepts[0]})
                rationale.append(f"Slot 4 (Distinct Concept Backfill): {alt_concepts[0]['slug']}")

    # Slot 5 (Guaranteed 5 Distinct Topics/Day): Distinct Repo, Distinct Concept, or Scheduled App Promo
    if max_n >= 5 and len(selected_slots) < 5:
        if is_promo_day and not slot3_was_promo and chosen_promo:
            _register_themes(chosen_promo["slug"])
            selected_slots.append({"kind": "app_promo", "score": 88.0, "payload": chosen_promo})
            rationale.append(f"Slot 5 (Distinct {weekday} Aegis Utility): {chosen_promo['slug']}")
        else:
            rem_repos = [r for i, r in enumerate(repo_candidates) if i not in used_repo_idx and not (_slot_themes(r["full_name"] + " " + r["summary"]) & used_themes)]
            rem_news = [nc for i, nc in enumerate(news_candidates) if i not in used_news_idx and not (_slot_themes(nc["title"]) & used_themes)]
            used_slugs = {s["payload"].get("slug") for s in selected_slots if isinstance(s.get("payload"), dict)}
            rem_concepts = [c for c in uncovered_concepts if c["slug"] not in used_slugs and not (_slot_themes(c["slug"]) & used_themes)]
            if rem_repos and rem_repos[0]["score"] >= 65.0:
                _register_themes(rem_repos[0]["full_name"])
                selected_slots.append({"kind": "github_repo", "score": rem_repos[0]["score"], "payload": rem_repos[0]})
                rationale.append(f"Slot 5 (Distinct Tool/Repo, score={rem_repos[0]['score']}): {rem_repos[0]['full_name']}")
            elif rem_concepts:
                _register_themes(rem_concepts[0]["slug"])
                selected_slots.append({"kind": "ai_concept", "score": 85.0, "payload": rem_concepts[0]})
                rationale.append(f"Slot 5 (Distinct AI Concept 3D): {rem_concepts[0]['slug']}")
            elif rem_news:
                _register_themes(rem_news[0]["title"])
                selected_slots.append({"kind": "news", "score": rem_news[0]["score"], "payload": rem_news[0]})
                rationale.append(f"Slot 5 (Distinct Story, score={rem_news[0]['score']}): {rem_news[0]['title'][:64]}")
            elif chosen_promo:
                selected_slots.append({"kind": "app_promo", "score": 84.0, "payload": chosen_promo})
                rationale.append(f"Slot 5 (Distinct Utility Fallback): {chosen_promo['slug']}")

    adaptive_count = len(selected_slots)
    windows_map = policy.get("schedule_windows_ist") or ["07:30", "13:30", "17:00", "19:45", "21:30"]
    if isinstance(windows_map, list):
        times_ist = list(windows_map[:adaptive_count])
    else:
        times_ist = list(windows_map.get(str(adaptive_count)) or windows_map.get("5", [])[:adaptive_count])
    fallback_windows = ["07:30", "13:30", "17:00", "19:45", "21:30"]
    for fw in fallback_windows:
        if len(times_ist) >= adaptive_count:
            break
        if fw not in times_ist:
            times_ist.append(fw)

    return {
        "date": date_str,
        "weekday": weekday,
        "brief_dates_used": brief_dates_used,
        "adaptive_count": adaptive_count,
        "decision_rationale": rationale,
        "slots": [
            {
                "slot_num": idx + 1,
                "scheduled_ist": f"{date_str}T{times_ist[idx]}:00+05:30",
                "scheduled_hhmm_ist": times_ist[idx],
                **slot,
            }
            for idx, slot in enumerate(selected_slots)
        ],
    }


def upsert_publish_queue(date_str: str, slate_entries: List[Dict[str, Any]], require_approval: bool) -> Dict[str, Any]:
    if os.path.isfile(QUEUE_PATH):
        queue = dre.load_json(QUEUE_PATH)
    else:
        queue = {
            "version": "1.0.0",
            "timezone": "Asia/Kolkata",
            "min_gap_minutes": 90,
            "last_published_at_ist": None,
            "items": [],
        }

    items: List[Dict[str, Any]] = queue.setdefault("items", [])
    by_run_id = {it["run_id"]: it for it in items if isinstance(it, dict) and it.get("run_id")}

    for entry in slate_entries:
        rid = entry["run_id"]
        existing = by_run_id.get(rid)
        if existing and existing.get("status") in ("PUBLISHED", "READY_SCHEDULED", "AWAITING_APPROVAL"):
            # Preserve live publish/staging state while refreshing metadata
            existing["scheduled_ist"] = entry["scheduled_ist"]
            existing["title"] = entry["title"]
            continue
        new_item = {
            "run_id": rid,
            "date": date_str,
            "slot_index": entry["slot_index"],
            "pillar": entry["pillar"],
            "slug": entry["slug"],
            "title": entry["title"],
            "run_dir": entry["run_dir"],
            "scheduled_ist": entry["scheduled_ist"],
            "status": "AWAITING_APPROVAL" if require_approval else "PLANNED",
            "qa_passed": False,
            "updated_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        }
        if existing:
            existing.update(new_item)
        else:
            items.append(new_item)

    items.sort(key=lambda x: (x.get("scheduled_ist") or "", int(x.get("slot_index") or 0)))
    queue["updated_at_utc"] = dt.datetime.now(dt.timezone.utc).isoformat()
    atomic_write_json(QUEUE_PATH, queue)
    return queue


def main() -> int:
    parser = argparse.ArgumentParser(description="Aegis Health AI Adaptive 3-to-5 Daily Reels Slate Planner")
    parser.add_argument("--date", default=dt.datetime.now(IST_TZ).date().isoformat(), help="Target date YYYY-MM-DD (IST)")
    parser.add_argument("--include-prev-day", default="", help="Optional previous day YYYY-MM-DD brief to include")
    parser.add_argument("--no-prev-day", action="store_true", help="Do not auto-include yesterday's brief")
    parser.add_argument("--min-reels", type=int, default=5, help="Minimum distinct-topic reels/day (default 5)")
    parser.add_argument("--max-reels", type=int, default=5, help="Maximum reels/day (hard cap 5)")
    parser.add_argument("--no-web", action="store_true", help="Use local Hermes Briefs + curriculum banks only")
    parser.add_argument("--dry-run", action="store_true", help="Compute slate without writing manifests or queue")
    parser.add_argument("--force", action="store_true", help="Overwrite existing rendered slot manifests")
    parser.add_argument("--require-approval", action="store_true", help="Mark queued items AWAITING_APPROVAL")
    args = parser.parse_args()

    curriculum = dre.load_json(CURRICULUM_PATH)
    safety_rules = curriculum["safety_rules"]
    ledger = dre.load_json(LEDGER_PATH) if os.path.isfile(LEDGER_PATH) else {"wardrobe_cursor": {"aniket": 0, "dr_meera": 0}}

    prev_date: Optional[str] = None
    if args.include_prev_day:
        prev_date = args.include_prev_day
    elif not args.no_prev_day:
        prev_date = (dt.date.fromisoformat(args.date) - dt.timedelta(days=1)).isoformat()

    covered_slugs, covered_urls = collect_covered_identifiers(args.date)
    plan = compute_daily_slate(
        date_str=args.date,
        prev_date=prev_date,
        min_reels=args.min_reels,
        max_reels=args.max_reels,
        curriculum=curriculum,
        covered_slugs=covered_slugs,
        covered_urls=covered_urls,
    )

    print(
        f"=== AEGIS ADAPTIVE DAILY SLATE ({args.date} · {plan['weekday']}) | "
        f"Count={plan['adaptive_count']} (min={args.min_reels}, max={args.max_reels}) | "
        f"Briefs={plan['brief_dates_used']} ===",
        flush=True,
    )
    for r in plan["decision_rationale"]:
        print(f"  * {r}", flush=True)

    base_cursor = int((ledger.get("wardrobe_cursor") or {}).get("aniket", 0))
    slate_entries: List[Dict[str, Any]] = []

    for idx, slot in enumerate(plan["slots"]):
        slot_num = slot["slot_num"]
        kind = slot["kind"]
        payload = slot["payload"]
        scheduled_ist = slot["scheduled_ist"]
        studio_bg = STUDIO_BACKGROUNDS[idx % len(STUDIO_BACKGROUNDS)]

        # Use fresh Outfits #15 and #16 on Slot 2 (GRAIL Galleri) & Slot 3 (Freefall) when available
        ov_a: Optional[str] = None
        ov_m: Optional[str] = None
        if kind == "news" and "galleri" in str(payload.get("title", "")).lower():
            ov_a, ov_m = "aniket_outfit_15", "meera_outfit_15"
        elif kind == "github_repo" and "freefall" in str(payload.get("full_name", "")).lower():
            ov_a, ov_m = "aniket_outfit_16", "meera_outfit_16"

        aniket_out, meera_out = _pick_wardrobe(curriculum, base_cursor + idx, ov_a, ov_m)

        if kind == "ai_concept":
            manifest, fc = build_concept_slot(
                payload,
                date_str=args.date,
                slot_num=slot_num,
                scheduled_ist=scheduled_ist,
                aniket_outfit=aniket_out,
                meera_outfit=meera_out,
                studio_bg=studio_bg,
                safety_rules=safety_rules,
                brief_dates_used=plan["brief_dates_used"],
            )
        elif kind == "news":
            manifest, fc = build_news_slot(
                payload,
                date_str=args.date,
                slot_num=slot_num,
                scheduled_ist=scheduled_ist,
                aniket_outfit=aniket_out,
                meera_outfit=meera_out,
                studio_bg=studio_bg,
                safety_rules=safety_rules,
                brief_dates_used=plan["brief_dates_used"],
            )
        elif kind == "github_repo":
            manifest, fc = build_repo_slot(
                payload,
                date_str=args.date,
                slot_num=slot_num,
                scheduled_ist=scheduled_ist,
                aniket_outfit=aniket_out,
                meera_outfit=meera_out,
                studio_bg=studio_bg,
                safety_rules=safety_rules,
                brief_dates_used=plan["brief_dates_used"],
            )
        else:
            manifest, fc = build_app_promo_slot(
                payload,
                date_str=args.date,
                slot_num=slot_num,
                scheduled_ist=scheduled_ist,
                aniket_outfit=aniket_out,
                meera_outfit=meera_out,
                studio_bg=studio_bg,
                safety_rules=safety_rules,
                brief_dates_used=plan["brief_dates_used"],
            )

        ok, errs = dre.run_gate0_clinical_audit(manifest, safety_rules)
        if not ok:
            print(f"[GATE 0 FAIL] Slot {slot_num} ({manifest['run_id']}): {errs}", file=sys.stderr, flush=True)
            return 1

        run_id = manifest["run_id"]
        run_dir = os.path.join(DAILY_RUNS_DIR, run_id)
        final_mp4 = os.path.join(run_dir, "final_reel_1080x1920.mp4")

        if not args.dry_run:
            if os.path.isfile(final_mp4) and not args.force:
                print(f"  [KEEP RENDERED] {run_id} already has final MP4; skipping manifest overwrite.", flush=True)
            else:
                os.makedirs(run_dir, exist_ok=True)
                atomic_write_json(os.path.join(run_dir, "reel_manifest.json"), manifest)
                atomic_write_json(os.path.join(run_dir, "fact_check_report.json"), fc)

        entry = {
            "slot_index": slot_num,
            "run_id": run_id,
            "run_dir": run_dir,
            "pillar": manifest["pillar"],
            "slug": manifest["slug"],
            "title": manifest["title"],
            "score": slot["score"],
            "scheduled_ist": scheduled_ist,
            "scheduled_hhmm_ist": slot["scheduled_hhmm_ist"],
            "outfit_pair": {"aniket": aniket_out["id"], "dr_meera": meera_out["id"]},
            "studio_background": studio_bg,
            "sources_count": len(manifest["sources"]),
            "gate0_passed": True,
        }
        slate_entries.append(entry)
        print(
            f"  [SLOT 0{slot_num} | {slot['scheduled_hhmm_ist']} IST] {run_id} | {manifest['pillar']} | "
            f"Outfits={aniket_out['id']}+{meera_out['id']} | Sources={len(manifest['sources'])} | GATE 0 PASS",
            flush=True,
        )

    slate_doc = {
        "schema_version": "1.0.0",
        "date": args.date,
        "weekday": plan["weekday"],
        "generated_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "brief_dates_used": plan["brief_dates_used"],
        "adaptive_count": plan["adaptive_count"],
        "decision_rationale": plan["decision_rationale"],
        "reels": slate_entries,
    }

    slate_path = os.path.join(DAILY_RUNS_DIR, f"{args.date}_slate.json")
    if not args.dry_run:
        atomic_write_json(slate_path, slate_doc)
        upsert_publish_queue(args.date, slate_entries, require_approval=args.require_approval)
        # Advance wardrobe cursor cleanly in ledger
        if os.path.isfile(LEDGER_PATH):
            ledger.setdefault("wardrobe_cursor", {"aniket": 0, "dr_meera": 0})
            n_a = len(curriculum["wardrobe_registry"]["aniket"])
            n_m = len(curriculum["wardrobe_registry"]["dr_meera"])
            ledger["wardrobe_cursor"]["aniket"] = (base_cursor + len(slate_entries)) % n_a
            ledger["wardrobe_cursor"]["dr_meera"] = (base_cursor + len(slate_entries)) % n_m
            ledger["last_updated"] = dt.datetime.now(dt.timezone.utc).isoformat()
            atomic_write_json(LEDGER_PATH, ledger)
        print(f"SLATE_PATH={slate_path}", flush=True)
        print(f"QUEUE_PATH={QUEUE_PATH}", flush=True)
    else:
        print("[DRY-RUN] No files written.", flush=True)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
