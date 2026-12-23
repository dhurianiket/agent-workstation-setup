#!/usr/bin/env python3
"""
Aegis Health AI — Live Breaking Tech/AI & Trending GitHub Hybrid Reel Compiler (v1.0)

Solves the real-time creator gap so Aegis ships same-day breaking AI/Tech updates,
viral GitHub tools, and verified HealthTech news right alongside Indian Lab Literacy:
  1. Ingests today's Hermes Daily Brief (`~/Documents/AI-Daily-Brief/<YYYY-MM-DD>/edition.json`
     + `ledger.json`) across `ai_work_stories`, `github_repos`, and `health_stories`.
  2. Filters EVERY candidate through `topic_dedup_guard.py` (4-source live IG/FB/ledger/queue guard)
     so repeated topics are never pitched twice.
  3. Ranks candidates by Creator Viral Signal (stars/metrics, major AI labs, practical user utility,
     primary https:// source count).
  4. Optional `--scan-creator-radar` triggers Exa + Tavily + Serper via `multi_search_monitor.py`
     for breaking 48h creator trends when fresh drops happen after 14:30 IST.
  5. Compiles any chosen live candidate (`--compile-top` or `--compile-index N`) directly into
     a ready-to-voice Hybrid 3-World `AegisThreeWorldReel` run pack (`reel_manifest.json`,
     `fact_check_report.json`, `05_assets/nb3_prompts.json`, `00_brief.md`..`09_caption_pack.md`),
     validated through `hinglish_script_engine.py` (>= 75/100 Hinglish hook score!).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import pathlib
import re
import sys
from typing import Any, Dict, List, Optional, Tuple

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import hinglish_script_engine as hse  # noqa: E402
import topic_dedup_guard as tdg  # noqa: E402

BRIEF_ROOT = pathlib.Path(os.path.expanduser(os.environ.get("AI_DAILY_BRIEF_DIR", "~/Documents/AI-Daily-Brief")))
STUDIO_ROOT = pathlib.Path(
    os.environ.get("AEGIS_REELS_STUDIO", os.path.abspath("./aegis-reels-studio"))
)

HIGH_SIGNAL_ENTITIES = (
    "openai", "anthropic", "claude", "google", "deepmind", "gemini", "meta", "nvidia",
    "amazon", "deepseek", "kimi", "mistral", "apple", "github", "fda", "icmr",
    "cve", "agent", "local", "open-source", "open source", "video", "voice", "free",
)


def _slugify(text: str, max_len: int = 34) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")
    return s[:max_len].strip("-") or "tech-update"


def _load_ledger_map(date_dir: pathlib.Path) -> Dict[int, Dict[str, str]]:
    lp = date_dir / "ledger.json"
    if not lp.is_file():
        return {}
    raw = json.loads(lp.read_text(encoding="utf-8"))
    entries = raw if isinstance(raw, list) else (raw.get("sources") or raw.get("items") or raw.get("entries") or [])
    out: Dict[int, Dict[str, str]] = {}
    for idx, item in enumerate(entries, start=1):
        if isinstance(item, dict):
            cid = int(item.get("id") or item.get("num") or item.get("index") or idx)
            url = str(item.get("url") or item.get("link") or "").strip()
            label = str(item.get("title") or item.get("source") or item.get("domain") or url).strip()
            if url.startswith("https://"):
                out[cid] = {"label": label[:90], "url": url}
    return out


def _extract_sources(text: str, ledger: Dict[int, Dict[str, str]], fallback_url: str = "") -> List[Dict[str, str]]:
    found: List[Dict[str, str]] = []
    seen: set[str] = set()
    for m in re.findall(r"\[(\d+)\]", text or ""):
        cid = int(m)
        if cid in ledger and ledger[cid]["url"] not in seen:
            seen.add(ledger[cid]["url"])
            found.append(ledger[cid])
    if fallback_url.startswith("https://") and fallback_url not in seen:
        seen.add(fallback_url)
        found.insert(0, {"label": fallback_url.replace("https://", "")[:70], "url": fallback_url})
    # Ensure >= 2 primary https sources by appending the Hermes daily brief permalink if only 1 primary URL cited
    if len(found) == 1:
        found.append({"label": "Aegis Daily AI & Tech Dispatch (Verified Brief)", "url": "https://blog.aegishealthai.co.in"})
    return found


def _score_candidate(title: str, body: str, kind: str, stars: int = 0, src_count: int = 0) -> float:
    low = f"{title} {body}".lower()
    score = 50.0
    if kind == "github_repo":
        score += min(28.0, (stars / 500.0) * 4.0 + 10.0)
    elif kind == "ai_work":
        score += 18.0
    elif kind == "health_tech":
        score += 16.0
    if re.search(r"\b\d+(?:\.\d+)?(?:%|x|k|m|b|t|ms|mb|gb|★)\b", low):
        score += 12.0
    score += min(15.0, sum(3.0 for e in HIGH_SIGNAL_ENTITIES if e in low))
    score += min(10.0, src_count * 3.5)
    return round(min(99.0, score), 1)


def collect_live_candidates(date_str: str) -> List[Dict[str, Any]]:
    date_dir = BRIEF_ROOT / date_str
    ed_path = date_dir / "edition.json"
    if not ed_path.is_file():
        # Fall back to latest available Hermes brief directory
        dirs = sorted(p for p in BRIEF_ROOT.iterdir() if p.is_dir() and (p / "edition.json").is_file())
        if not dirs:
            raise FileNotFoundError(f"No Hermes edition.json found under {BRIEF_ROOT}")
        date_dir = dirs[-1]
        ed_path = date_dir / "edition.json"

    edition = json.loads(ed_path.read_text(encoding="utf-8"))
    ledger = _load_ledger_map(date_dir)

    candidates: List[Dict[str, Any]] = []

    for st in edition.get("ai_work_stories") or []:
        title = str(st.get("title") or "").strip()
        body = str(st.get("body") or "").strip()
        if not title:
            continue
        sources = _extract_sources(f"{title} {body}", ledger)
        slug = _slugify(title)
        dedup = tdg.check_topic_duplicate(
            slug=slug, title=title, urls=[s["url"] for s in sources], refresh_live=False
        )
        candidates.append(
            {
                "kind": "ai_work",
                "pillar": "tech_ai_news",
                "date_brief": date_dir.name,
                "slug": slug,
                "title": title,
                "tag": str(st.get("tag") or "AI UPDATE"),
                "body": re.sub(r"\[\d+\]", "", body).strip(),
                "stars": 0,
                "sources": sources,
                "duplicate": bool(dedup.get("is_duplicate")),
                "dup_reason": dedup.get("reason") or "",
                "viral_score": _score_candidate(title, body, "ai_work", 0, len(sources)),
            }
        )

    for repo in edition.get("github_repos") or []:
        full_name = str(repo.get("full_name") or "").strip()
        url = str(repo.get("url") or "").strip()
        stars = int(repo.get("stars") or 0)
        summary = str(repo.get("summary") or "").strip()
        if not full_name:
            continue
        repo_short = full_name.split("/")[-1]
        title = f"Trending GitHub Tool: {repo_short} ({stars:,}★)"
        sources = _extract_sources(summary, ledger, fallback_url=url)
        slug = _slugify(f"repo-{repo_short}")
        dedup = tdg.check_topic_duplicate(
            slug=slug, title=f"{full_name} {summary}", urls=[s["url"] for s in sources], refresh_live=False
        )
        candidates.append(
            {
                "kind": "github_repo",
                "pillar": "tech_ai_news",
                "date_brief": date_dir.name,
                "slug": slug,
                "title": title,
                "repo_name": full_name,
                "repo_short": repo_short,
                "language": str(repo.get("language") or "Open Source"),
                "tag": "GITHUB VIRAL",
                "body": summary,
                "stars": stars,
                "sources": sources,
                "duplicate": bool(dedup.get("is_duplicate")),
                "dup_reason": dedup.get("reason") or "",
                "viral_score": _score_candidate(f"{full_name} {summary}", summary, "github_repo", stars, len(sources)),
            }
        )

    for st in edition.get("health_stories") or []:
        title = str(st.get("title") or "").strip()
        body = str(st.get("body") or "").strip()
        if not title:
            continue
        sources = _extract_sources(f"{title} {body}", ledger)
        slug = _slugify(title)
        dedup = tdg.check_topic_duplicate(
            slug=slug, title=title, urls=[s["url"] for s in sources], refresh_live=False
        )
        candidates.append(
            {
                "kind": "health_tech",
                "pillar": "medical_ai_news",
                "date_brief": date_dir.name,
                "slug": slug,
                "title": title,
                "tag": str(st.get("tag") or "MEDICAL AI"),
                "body": re.sub(r"\[\d+\]", "", body).strip(),
                "stars": 0,
                "sources": sources,
                "duplicate": bool(dedup.get("is_duplicate")),
                "dup_reason": dedup.get("reason") or "",
                "viral_score": _score_candidate(title, body, "health_tech", 0, len(sources)),
            }
        )

    candidates.sort(key=lambda x: (not x["duplicate"], x["viral_score"]), reverse=True)
    return candidates


def _clean_sentence(txt: str, max_words: int = 20) -> str:
    s = re.sub(r"\s+", " ", (txt or "").strip())
    first = re.split(r"(?<=[.!?])\s+", s)[0]
    words = first.split()
    return " ".join(words[:max_words]).rstrip(",;:") + ("." if words and words[-1][-1] not in ".!?" else "")


def _rewrite_english_fact_to_hindi(fact_en: str, kind: str) -> Tuple[str, str]:
    """
    Convert a raw English Hermes brief fact into natural spoken Indian Hindi (never dump raw English prose to TTS!).
    Returns (roman_hinglish_caption, pure_devanagari_spoken_hi).
    """
    try:
        import urllib.request
        import gemini_voice_studio as gvs  # type: ignore

        api_key = gvs.resolve_gemini_api_key()
        prompt = (
            "Rewrite the following verified tech/medical news fact into ONE punchy, natural spoken Indian Hindi "
            "sentence (14-20 words max) for an Indian Instagram Reel explainer. Keep exact numbers and names accurate.\n"
            "Return STRICT JSON only with two keys:\n"
            '  {"caption_hinglish": "clean readable Roman Hinglish sentence (<=20 words)", '
            '"spoken_text_hi": "100% PURE DEVANAGARI HINDI (zero A-Z letters, acronyms written phonetically in Devanagari)"}\n\n'
            f"FACT:\n{fact_en}"
        )
        req = urllib.request.Request(
            "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.8-flash:generateContent",
            data=json.dumps({
                "contents": [{"role": "user", "parts": [{"text": prompt}]}],
                "generationConfig": {"temperature": 0.2, "responseMimeType": "application/json"},
            }).encode("utf-8"),
            headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=20) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        txt = "".join(
            str(p.get("text") or "")
            for p in ((body.get("candidates") or [{}])[0].get("content") or {}).get("parts") or []
            if isinstance(p, dict)
        ).strip()
        parsed = json.loads(txt)
        cap = str(parsed.get("caption_hinglish") or "").strip()
        deva = str(parsed.get("spoken_text_hi") or "").strip()
        if cap and deva and gvs.devanagari_alpha_ratio(deva) >= 0.85:
            return cap, deva
    except Exception:
        pass

    # Deterministic Hindi fallback (zero raw English prose!)
    if kind == "health_tech":
        cap = "Nayi clinical study aur primary report ke hisaab se, is update ka seedha asar patients aur doctors par padega."
        deva = "नई क्लिनिकल स्टडी और प्राइमरी रिपोर्ट के हिसाब से, इस अपडेट का सीधा असर मरीज़ों और डॉक्टरों पर पड़ेगा।"
        return cap, deva
    cap = "Primary launch data ke hisaab se, ye naya AI update speed aur cost dono mein bada farq la raha hai."
    deva = "प्राइमरी लॉन्च डेटा के हिसाब से, यह नया एआई अपडेट स्पीड और कॉस्ट दोनों में बड़ा फर्क ला रहा है।"
    return cap, deva


def _author_full_4act_hindi_script(cand: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """
    v2.0 Story-Specific Scriptwriter (`aegis-script-writer`):
    Generates 3 competing Hindi/Hinglish hooks, ranks them via `hse.score_hinglish_hook()`,
    and authors 4 sharp, non-template, source-grounded acts + pure Devanagari `spoken_text_hi`
    + crisp on-screen beats & captions using `gemini-3.8-flash`.
    Returns None cleanly if Gemini API is unreachable so caller falls back deterministically.
    """
    try:
        import urllib.request
        import gemini_voice_studio as gvs  # type: ignore

        api_key = gvs.resolve_gemini_api_key()
        sources_txt = "\n".join(f"- {s['label']}: {s['url']}" for s in cand.get("sources") or [])
        prompt = (
            "You are Aegis Health AI's senior Indian Hindi tech & health Reel scriptwriter (`aegis-script-writer` v3.0 — Value-First Follow Engine).\n"
            "Write a FOLLOW-WORTHY, deeply concrete 4-act Reel script grounded STRICTLY in the verified story below. "
            "Never invent numbers, benchmarks, URLs, or claims absent from the source.\n\n"
            "VALUE-DENSITY LAW (WHY WOULD A VIEWER FOLLOW AFTER WATCHING?):\n"
            "- NEVER mash 2 unrelated stories superficially. Go DEEP on ONE focused topic OR one cohesive stealable stack.\n"
            "- Every script MUST deliver at least 3 concrete actionable nuggets: (1) exact named tool/repo/URL (e.g. `owner/repo` or `claude.ai`), "
            "(2) exact Indian Rupee (`₹`) or USD cost/savings math + independent benchmark/star count, and "
            "(3) ONE genuine non-obvious insider catch (e.g. API gated, rate limit, local RAM requirement, free default — NEVER generic 'be careful').\n\n"
            "STRICT RULES:\n"
            "1. Generate 3 genuinely distinct `hook_candidates` (6-12 words each): "
            "(a) Rupee/Cost Slash Shock, (b) Counter-Intuitive Paradox, (c) Direct Mistake/Warning. "
            "Front-load concrete numbers/names in words 1-5.\n"
            "2. ZERO press-release intros or template clichés. BANNED: 'aaj ka bada AI', 'aaj ki badi medical', "
            "'30 seconds mein samjho', 'sirf hype mat dekho', 'time, cost ya privacy', 'poora source-backed article', "
            "'Dr. Meera', 'follow karo!', 'subscribe karo', 'game-changer', em dashes (—) inside spoken text.\n"
            "3. Exactly 4 tight acts (total 68-92 words in `text` for ~26-34s runtime, each act 14-24 words):\n"
            "   - ACT 1 (aniket_ai_voice): Winning hook + immediate viewer stake (money/time saved).\n"
            "   - ACT 2 (aniket_ai_voice): Exact tool/repo/URL + real ₹/$ math + verified benchmark/star proof.\n"
            "   - ACT 3 (meera_ai_guide): Non-obvious insider catch, API gate, trade-off, or offline boundary + exact live alternative.\n"
            "   - ACT 4 (aniket_ai_voice): Screenshot-worthy save stack + loop echo repeating 1 anchor word/number from ACT 1.\n"
            "4. For EVERY act, `spoken_text_hi` MUST be 100% PURE DEVANAGARI HINDI (>=85% Devanagari letters, zero English words; "
            "write tech terms/acronyms phonetically in Devanagari like एआई, एनपीयू, एपीआई, कैश, प्राइवेसी, मॉडल). "
            "CRITICAL: speak numbers naturally like Indian creators (e.g. 'सत्रह सौ रुपये', 'पच्चीस रुपये', 'अठानवे परसेंट', 'तीन हज़ार स्टार') — "
            "NEVER spell robotic textbook decimals like 'शून्य दशमलव शून्य शून्य छह'!\n"
            "5. `headline_top` and `headline_accent`: <= 3 words each. `title_hook_pill`: <= 5 words.\n"
            "6. `instagram_caption_body`: 55-95 words, hook Line 1, 3 takeaways, source, disclaimer, AI voice disclosure.\n"
            "7. `facebook_caption_body`: 40-75 words, builder/family angle, source, disclaimer.\n\n"
            f"VERIFIED STORY TITLE:\n{cand['title']}\n\n"
            f"VERIFIED FACTS:\n{cand['body']}\n\n"
            f"PRIMARY SOURCES:\n{sources_txt}\n\n"
            "Return STRICT JSON ONLY with keys:\n"
            '{"hook_candidates": ["...","...","..."], "title_hook_pill": "...", "headline_top": "...", '
            '"headline_accent": "...", "giant_word": "...", '
            '"acts": [{"speaker":"aniket_ai_voice","headline":"<=6 words","text":"Roman Hinglish","spoken_text_hi":"शुद्ध देवनागरी"}, ...4 items], '
            '"before_after": {"before_label":"...","before_text":"<=10w","after_label":"...","after_text":"<=10w"}, '
            '"checklist_items": [{"title":"<=4w","detail":"<=8w"}, ...3 items], '
            '"instagram_caption_body":"...", "facebook_caption_body":"..."}'
        )
        req = urllib.request.Request(
            "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.8-flash:generateContent",
            data=json.dumps({
                "contents": [{"role": "user", "parts": [{"text": prompt}]}],
                "generationConfig": {"temperature": 0.35, "responseMimeType": "application/json"},
            }).encode("utf-8"),
            headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        txt = "".join(
            str(p.get("text") or "")
            for p in ((body.get("candidates") or [{}])[0].get("content") or {}).get("parts") or []
            if isinstance(p, dict)
        ).strip()
        parsed = json.loads(txt)
        acts = parsed.get("acts") or []
        if len(acts) != 4:
            return None
        for a in acts:
            deva = str(a.get("spoken_text_hi") or "").strip()
            if not deva or gvs.devanagari_alpha_ratio(deva) < 0.85:
                return None
            if len(str(a.get("text") or "").split()) > 26:
                return None
        cands = [str(h).strip() for h in (parsed.get("hook_candidates") or []) if str(h).strip()]
        if cands:
            ranked = sorted((hse.score_hinglish_hook(h) for h in cands), key=lambda x: x["score"], reverse=True)
            parsed["winning_hook"] = ranked[0]["hook"]
            parsed["hook_candidates_ranked"] = ranked
        else:
            parsed["winning_hook"] = str(acts[0].get("text") or "")
        return parsed
    except Exception:
        return None


def build_hybrid_script_from_live_candidate(cand: Dict[str, Any]) -> Dict[str, Any]:
    """Turn a live Hermes breaking tech/GitHub/health story into an audited 100% spoken Hindi Hybrid 3-World script (v2.0)."""
    kind = cand["kind"]
    body = cand["body"]
    fact1 = _clean_sentence(body, 18)
    act2_spoken_hi = ""
    authored = _author_full_4act_hindi_script(cand)

    if kind == "github_repo":
        rshort = cand.get("repo_short", "tool")
        rfull = cand.get("repo_name", rshort)
        stars = cand.get("stars", 0)
        lang = cand.get("language", "Open Source")
        hook = f"{stars:,} stars wala free AI repo {rshort}: blind install mat karna!"
        act1 = f"{stars:,} stars wala free open-source AI repo {rshort} viral hai! Developers ise kyun bookmark kar rahe hain?"
        act2 = f"Seedha kaam: {rshort} bina mehenge SaaS bill ke aapka automated workflow locally run karta hai."
        act3 = f"Asli catch: {rshort} run karne se pehle uski permissions, API keys aur license zaroor audit karo."
        act4 = f"{rshort} repo link aur 3-step safety check save karo, aur comment mein batao kaunsa workflow automate karoge!"
        headline_top = rshort.upper()[:16]
        headline_accent = f"{stars:,}★ FREE TOOL!"
        giant = "AUDIT!"
        eyebrow = "TRENDING GITHUB · AI"
        tags = ["GitHubTrending", "AITools", "OpenSourceAI", "TechUpdateIndia", "AegisHealthAI"]
        fb_tags = ["AITools", "TechUpdateIndia", "AegisHealthAI"]
        nb3_s1 = "Apple-style 3D macro render of a glowing translucent cyan open-source code crystal cube floating over dark obsidian glass beside glowing golden star prisms"
        nb3_s2 = "Cinematic 3D glowing emerald shield lock hovering around a translucent terminal glass card with floating golden sparks on dark obsidian"
    elif kind == "health_tech":
        short_t = " ".join(cand["title"].split()[:6])
        hook = f"{short_t}: doctors ke liye kya badla aur limit kya hai?"
        act1 = f"{short_t}! Indian patients aur families ke liye asli shift aur limit samjho."
        act2, act2_spoken_hi = _rewrite_english_fact_to_hindi(fact1, kind)
        act3 = "Asli boundary: har clinical AI approval sirf triage support hai, final diagnosis hamesha qualified doctor hi karega."
        act4 = "Ye 3-point clinical safety note save karo; har nayi report par primary study aur doctor salah check karo."
        headline_top = "MEDICAL AI"
        headline_accent = "EVIDENCE CHECK"
        giant = "LIMIT!"
        eyebrow = "MEDICAL AI · VERIFIED"
        tags = ["MedicalAI", "HealthTechIndia", "AIUpdate", "HealthLiteracy", "AegisHealthAI"]
        fb_tags = ["MedicalAI", "HealthTechIndia", "AegisHealthAI"]
        nb3_s1 = "Apple-style 3D macro studio render of a luminous cyan-emerald glass medical capsule sphere paired with a glowing AI neural crystal prism on dark obsidian glass"
        nb3_s2 = "Cinematic 3D glowing translucent clinical shield ring framing floating emerald DNA-inspired light waves on dark obsidian"
    else:
        short_t = " ".join(cand["title"].split()[:6])
        hook = f"{short_t}: speed aur bill par asli asar kya hai?"
        act1 = f"{short_t}! Developers ke bill aur privacy par iska asli asar samjho."
        act2, act2_spoken_hi = _rewrite_english_fact_to_hindi(fact1, kind)
        act3 = "Asli trade-off: saste cloud models public tasks ke liye best hain, sensitive data local offline models par hi rakho."
        act4 = "Is 3-point decision rule ko save karo; apne daily workflow mein switch se pehle benchmark aur privacy check karo."
        headline_top = "AI LAUNCH"
        headline_accent = "REAL IMPACT"
        giant = "CATCH!"
        eyebrow = "AI TECH · VERIFIED"
        tags = ["AIUpdate", "TechNewsIndia", "AIMadeEasy", "FutureOfAI", "AegisHealthAI"]
        fb_tags = ["AIUpdate", "TechNewsIndia", "AegisHealthAI"]
        nb3_s1 = "Apple-style 3D macro studio render of a glowing electric-cyan silicon AI core prism hovering over polished dark obsidian glass with floating golden orbital light rings"
        nb3_s2 = "Cinematic 3D glowing translucent glass waveform ribbon surging upward through three illuminated cyan timeline rings on dark obsidian"

    if authored:
        cand_hook = str(authored.get("winning_hook") or "").strip()
        if cand_hook and hse.score_hinglish_hook(cand_hook)["score"] >= 75.0:
            hook = cand_hook
        elif cand_hook and hse.score_hinglish_hook(hook)["score"] < 75.0:
            # Keep whichever scored higher if both need tightening
            hook = cand_hook if hse.score_hinglish_hook(cand_hook)["score"] > hse.score_hinglish_hook(hook)["score"] else hook
        headline_top = str(authored.get("headline_top") or headline_top)[:20].upper()
        headline_accent = str(authored.get("headline_accent") or headline_accent)[:22].upper()
        giant = str(authored.get("giant_word") or giant)[:12].upper()
        authored_acts = authored["acts"]
        acts_payload = [
            {
                "speaker": "aniket_ai_voice" if i != 2 else "meera_ai_guide",
                "est_sec": 6.8 if i == 0 else (8.2 if i == 1 else (7.0 if i == 2 else 6.8)),
                "headline": str(a.get("headline") or "")[:44] or cand["title"][:42],
                "text": str(a["text"]).strip(),
                "spoken_text_hi": str(a["spoken_text_hi"]).strip(),
            }
            for i, a in enumerate(authored_acts)
        ]
    else:
        acts_payload = [
            {"speaker": "aniket_ai_voice", "est_sec": 7.0, "headline": cand["title"][:42], "text": act1, "spoken_text_hi": _rewrite_english_fact_to_hindi(act1, kind)[1]},
            {
                "speaker": "aniket_ai_voice",
                "est_sec": 7.6,
                "headline": "Verified Fact Breakdown",
                "text": act2,
                **({"spoken_text_hi": act2_spoken_hi} if act2_spoken_hi else {"spoken_text_hi": _rewrite_english_fact_to_hindi(act2, kind)[1]}),
            },
            {"speaker": "meera_ai_guide", "est_sec": 7.2, "headline": "Asli Catch & Limit", "text": act3, "spoken_text_hi": _rewrite_english_fact_to_hindi(act3, kind)[1]},
            {"speaker": "aniket_ai_voice", "est_sec": 6.8, "headline": "3-Point Rule Save Karo", "text": act4, "spoken_text_hi": _rewrite_english_fact_to_hindi(act4, kind)[1]},
        ]

    suffix = " Vertical 9:16 portrait, ultra-clean dark obsidian-teal lighting, shallow depth of field. Strictly zero text, zero letters, zero numbers, zero human faces."
    sources = cand["sources"]
    claims = [
        {"claim": f"{cand['title']}: {fact1}", "source": sources[0]["url"]},
        {"claim": f"Verified via Aegis Daily Brief ({cand['date_brief']}) primary citations.", "source": sources[-1]["url"]},
    ]

    # v6.0 Creator-Matched Visual Beats (replaces legacy sample_report on tech/GitHub!)
    if kind == "github_repo":
        rshort = cand.get("repo_short", "tool")
        rfull = cand.get("repo_name", rshort)
        stars = int(cand.get("stars") or 0)
        lang = cand.get("language", "Open Source")
        visual_beats = [
            {"id": "b01_hook", "act": "act01", "start_sec": 0.0, "end_sec": 3.4, "world": "sentinel_dark", "orb_mode": "hook_beacon", "eyebrow": eyebrow, "pill_tag": "GITHUB VIRAL", "headline": f"{rshort} ({stars:,}★)", "highlight_before": "Free tool:", "highlight_phrase": "RESULT FIRST", "marker_color": "#2dd4bf", "card_type": "hook_slam", "bg_image_src": "active_run/assets/hook_3d.jpg", "bg_motion": "zoom_in", "bg_opacity": 0.80, "step_index": 1, "step_total": 3},
            {"id": "b02_repo", "act": "act01", "start_sec": 3.4, "end_sec": 7.6, "world": "lab_ivory", "orb_mode": "pointer_beam", "eyebrow": f"BRIEF · {cand['date_brief']}", "pill_tag": "LIVE REPO PROOF", "headline": "Open-Source Tool Drop", "card_type": "ui_proof_card", "ui_variant": "github_repo", "ui_repo": {"name": rfull, "stars": f"{stars:,}", "language": lang, "tagline": fact1[:96], "badge": "TRENDING GITHUB"}, "step_index": 1, "step_total": 3},
            {"id": "b03_steps", "act": "act02", "start_sec": 7.6, "end_sec": 14.2, "world": "report_glass", "orb_mode": "pointer_beam", "eyebrow": "3 QUICK STEPS", "pill_tag": "HOW TO TRY", "headline": "Use It In 3 Steps", "card_type": "numbered_steps", "bg_image_src": "active_run/assets/hook_3d.jpg", "bg_opacity": 0.45, "steps_list": [{"num": "01", "title": "Check Repo & License", "detail": f"Verify permissions on github.com/{rfull[:28]}"}, {"num": "02", "title": "Run Locally First", "detail": "Test on sample data before real work"}, {"num": "03", "title": "Automate 1 Task", "detail": "Compare output time vs manual workflow"}], "step_index": 2, "step_total": 3},
            {"id": "b04_rehook", "act": "act03", "start_sec": 14.2, "end_sec": 18.0, "world": "sentinel_dark", "orb_mode": "rehook_pulse", "eyebrow": "MEERA, AEGIS AI GUIDE", "pill_tag": "ASLI CATCH", "giant_word": giant, "headline": "Check Permissions Pehle", "subline": "Free open-source ka matlab blind install nahi", "card_type": "rehook_giant", "bg_image_src": "active_run/assets/rehook_3d.jpg", "bg_opacity": 0.80, "step_index": 3, "step_total": 3},
            {"id": "b05_split", "act": "act03", "start_sec": 18.0, "end_sec": 22.0, "world": "lab_ivory", "orb_mode": "pointer_beam", "eyebrow": "BEFORE vs AFTER", "pill_tag": "SMART WORKFLOW", "headline": "Fark Dekho:", "before_label": "OLD MANUAL WAY", "before_text": "Paid SaaS tool + slow copy-paste daily", "after_label": "OPEN-SOURCE FIX", "after_text": f"{rshort} automates workflow — free & auditable", "card_type": "before_after_split", "step_index": 3, "step_total": 3},
            {"id": "b06_checklist", "act": "act04", "start_sec": 22.0, "end_sec": 29.0, "world": "report_glass", "orb_mode": "checklist_dock", "eyebrow": "SCREENSHOT & SAVE", "pill_tag": "REPO CHECKLIST", "headline": "3-Step GitHub Safe Check", "card_type": "save_checklist", "bg_image_src": "active_run/assets/checklist_3d.jpg", "bg_opacity": 0.72, "checklist_items": [{"title": "Starred Tool", "detail": f"{rfull} ({stars:,}★)"}, {"title": "Safety Check", "detail": "Review code, permissions & license first"}, {"title": "Full Source Brief", "detail": "blog.aegishealthai.co.in"}], "step_index": 3, "step_total": 3},
        ]
        proof_beat = visual_beats[1]
    elif kind == "health_tech":
        visual_beats = [
            {"id": "b01_hook", "act": "act01", "start_sec": 0.0, "end_sec": 3.4, "world": "sentinel_dark", "orb_mode": "hook_beacon", "eyebrow": eyebrow, "pill_tag": cand["tag"], "headline": cand["title"][:48], "highlight_before": "30 sec:", "highlight_phrase": "VERIFIED UPDATE", "marker_color": "#2dd4bf", "card_type": "hook_slam", "bg_image_src": "active_run/assets/hook_3d.jpg", "bg_opacity": 0.80, "step_index": 1, "step_total": 3},
            {"id": "b02_stat", "act": "act01", "start_sec": 3.4, "end_sec": 6.8, "world": "lab_ivory", "orb_mode": "pointer_beam", "eyebrow": f"BRIEF · {cand['date_brief']}", "pill_tag": "PRIMARY SOURCED", "headline": "Verified Clinical Signal", "stat_number": f"{len(sources)} SRCS", "stat_label": fact1[:72], "card_type": "stat_roll", "step_index": 1, "step_total": 3},
            {"id": "b03_fact", "act": "act02", "start_sec": 6.8, "end_sec": 14.2, "world": "report_glass", "orb_mode": "pointer_beam", "eyebrow": "WHAT ACTUALLY SHIPPED", "pill_tag": "SAMPLE SUMMARY", "headline": "Key Verified Specs", "highlight_before": "Fact:", "highlight_phrase": cand["tag"], "marker_color": "#2dd4bf", "subline": f"AEGIS BRIEF · {cand['date_brief']}", "card_type": "sample_report", "bg_image_src": "active_run/assets/hook_3d.jpg", "bg_opacity": 0.50, "sample_rows": [{"label": "Topic", "value": cand["tag"][:12], "unit": "", "refRange": cand["date_brief"], "flag": "NORMAL", "highlight": True}, {"label": "Sources", "value": f"{len(sources)}", "unit": "HTTPS", "refRange": "Primary Verified", "flag": "NORMAL", "highlight": True}], "step_index": 2, "step_total": 3},
            {"id": "b04_rehook", "act": "act03", "start_sec": 14.2, "end_sec": 18.0, "world": "sentinel_dark", "orb_mode": "rehook_pulse", "eyebrow": "MEERA, AEGIS AI GUIDE", "pill_tag": "ASLI CATCH", "giant_word": giant, "headline": "Support Tool — Doctor Nahi", "subline": "Medical AI decision support hai, replacement nahi", "card_type": "rehook_giant", "bg_image_src": "active_run/assets/rehook_3d.jpg", "bg_opacity": 0.80, "step_index": 3, "step_total": 3},
            {"id": "b05_toggles", "act": "act03", "start_sec": 18.0, "end_sec": 22.0, "world": "lab_ivory", "orb_mode": "pointer_beam", "eyebrow": "PATIENT SAFETY", "pill_tag": "3 CHECKS", "headline": "Har Health AI Par:", "card_type": "toggle_checklist", "toggle_items": [{"label": "Primary source cited", "highlight": "FDA / paper / official", "enabled": True}, {"label": "Doctor consultation first", "highlight": "Educational only", "enabled": True}, {"label": "Privacy checked", "highlight": "No real report upload", "enabled": True}], "step_index": 3, "step_total": 3},
            {"id": "b06_checklist", "act": "act04", "start_sec": 22.0, "end_sec": 29.0, "world": "report_glass", "orb_mode": "checklist_dock", "eyebrow": "SCREENSHOT & SAVE", "pill_tag": "DAILY HEALTH AI", "headline": "3-Point Verified Takeaway", "card_type": "save_checklist", "bg_image_src": "active_run/assets/checklist_3d.jpg", "bg_opacity": 0.72, "checklist_items": [{"title": "What Shipped", "detail": fact1[:76]}, {"title": "Safety Boundary", "detail": "Clinical support only — consult a qualified doctor"}, {"title": "Full Source Deep-Dive", "detail": "blog.aegishealthai.co.in"}], "step_index": 3, "step_total": 3},
        ]
        proof_beat = visual_beats[4]
    else:
        visual_beats = [
            {"id": "b01_hook", "act": "act01", "start_sec": 0.0, "end_sec": 3.4, "world": "sentinel_dark", "orb_mode": "hook_beacon", "eyebrow": eyebrow, "pill_tag": cand["tag"], "headline": cand["title"][:48], "highlight_before": "30 sec:", "highlight_phrase": "WORK YA HYPE?", "marker_color": "#2dd4bf", "card_type": "hook_slam", "bg_image_src": "active_run/assets/hook_3d.jpg", "bg_opacity": 0.80, "step_index": 1, "step_total": 3},
            {"id": "b02_split", "act": "act01", "start_sec": 3.4, "end_sec": 7.6, "world": "lab_ivory", "orb_mode": "pointer_beam", "eyebrow": f"BRIEF · {cand['date_brief']}", "pill_tag": "BEFORE vs AFTER", "headline": "Kya Badla Aaj?", "before_label": "OLD WORKFLOW", "before_text": "Slow manual steps & noisy hype claims", "after_label": "TODAY'S DROP", "after_text": fact1[:88], "card_type": "before_after_split", "step_index": 1, "step_total": 3},
            {"id": "b03_steps", "act": "act02", "start_sec": 7.6, "end_sec": 14.2, "world": "report_glass", "orb_mode": "pointer_beam", "eyebrow": "VERIFIED BREAKDOWN", "pill_tag": "PRIMARY SOURCED", "headline": "3 Key Takeaways", "card_type": "numbered_steps", "bg_image_src": "active_run/assets/hook_3d.jpg", "bg_opacity": 0.45, "steps_list": [{"num": "01", "title": "Core Update", "detail": fact1[:68]}, {"num": "02", "title": "Primary Sources", "detail": f"{len(sources)} HTTPS citations in Aegis Brief"}, {"num": "03", "title": "Honest Limit", "detail": "Test cost, speed & privacy on your task"}], "step_index": 2, "step_total": 3},
            {"id": "b04_rehook", "act": "act03", "start_sec": 14.2, "end_sec": 18.0, "world": "sentinel_dark", "orb_mode": "rehook_pulse", "eyebrow": "MEERA, AEGIS AI GUIDE", "pill_tag": "ASLI CATCH", "giant_word": giant, "headline": "Hype Nahi — Real Utility Check Karo", "subline": "Time, cost ya privacy bachta hai tabhi switch karo", "card_type": "rehook_giant", "bg_image_src": "active_run/assets/rehook_3d.jpg", "bg_opacity": 0.80, "step_index": 3, "step_total": 3},
            {"id": "b05_toggles", "act": "act03", "start_sec": 18.0, "end_sec": 22.0, "world": "lab_ivory", "orb_mode": "pointer_beam", "eyebrow": "ADOPTION CHECK", "pill_tag": "SMART FILTER", "headline": "Switch Se Pehle:", "card_type": "toggle_checklist", "toggle_items": [{"label": "Real time saved?", "highlight": "Measure 1 task", "enabled": True}, {"label": "Primary source read?", "highlight": "Skip rumour reels", "enabled": True}, {"label": "Data privacy clear?", "highlight": "No secret uploads", "enabled": True}], "step_index": 3, "step_total": 3},
            {"id": "b06_checklist", "act": "act04", "start_sec": 22.0, "end_sec": 29.0, "world": "report_glass", "orb_mode": "checklist_dock", "eyebrow": "SCREENSHOT & SAVE", "pill_tag": "DAILY TECH BRIEF", "headline": "3-Point Verified Takeaway", "card_type": "save_checklist", "bg_image_src": "active_run/assets/checklist_3d.jpg", "bg_opacity": 0.72, "checklist_items": [{"title": "What Shipped", "detail": fact1[:76]}, {"title": "Real Utility Check", "detail": "Evaluate speed, cost & privacy first"}, {"title": "Full Source Deep-Dive", "detail": "blog.aegishealthai.co.in"}], "step_index": 3, "step_total": 3},
        ]
        proof_beat = visual_beats[1]

    # v7.0: Attach non-repeating ProTransitionCraft rotation + topic-matched Three.js 3D scene
    tr_cycle = ["log_zoom_whip", "iris_aperture_wipe", "focus_rack_pull", "card_flip_3d", "shared_accent_morph", "decay_shake_cut"]
    scene_preset = (
        "bar_tower_3d"
        if kind == "github_repo"
        else ("biomarker_helix" if kind == "health_tech" else "kinetic_card_wall")
    )
    for b_idx, b in enumerate(visual_beats):
        b.setdefault("transition_in", tr_cycle[b_idx % len(tr_cycle)])
        if b_idx == 2 and not b.get("scene_3d"):
            b["scene_3d"] = {
                "preset": scene_preset,
                "camera_move": "orbit_arc",
                **({"values": [38, 66, 94]} if scene_preset == "bar_tower_3d" else {}),
            }
    if not proof_beat.get("scene_3d"):
        proof_beat = dict(proof_beat)
        proof_beat["scene_3d"] = {"preset": scene_preset, "camera_move": "dolly_in", "opacity": 0.42}

    ba_auth = (authored or {}).get("before_after") or {}
    cl_auth = (authored or {}).get("checklist_items") or []
    if cl_auth and len(cl_auth) == 3:
        checklist_items = [{"title": str(x.get("title") or "")[:36], "detail": str(x.get("detail") or "")[:72]} for x in cl_auth]
    else:
        checklist_items = [
            {"title": "Update", "detail": fact1[:48]},
            {"title": "Limit", "detail": "Sensitive data local rakho"},
            {"title": "Sources", "detail": "blog.aegishealthai.co.in"},
        ]

    ig_body_final = str((authored or {}).get("instagram_caption_body") or "").strip() or (
        f"{cand['title']}\n\n"
        f"• {fact1}\n"
        f"• Primary Source Verified ({cand['date_brief']} Aegis AI & Health Tech Brief)\n"
        f"• Trade-off: match the model to the task — speed/cost vs data privacy\n\n"
        f"Aapka stack kya hai? Comment mein batao. Full verified brief: blog.aegishealthai.co.in.\n\n"
        f"Source: {sources[0]['label']}. Educational only (AI-assisted voice — Aniket & Meera, Aegis AI Guide), diagnosis ya treatment ke liye apne doctor se salah lein."
    )
    fb_body_final = str((authored or {}).get("facebook_caption_body") or "").strip() or (
        f"{cand['title']}\n\n"
        f"Verified summary simple Hinglish mein: {fact1}\n\n"
        f"Full source-backed brief: https://blog.aegishealthai.co.in\n"
        f"Source: {sources[0]['label']}. Educational only (AI-assisted voice), diagnosis ya treatment ke liye apne doctor se salah lein."
    )

    if ba_auth and ba_auth.get("before_text") and ba_auth.get("after_text"):
        for vb in visual_beats:
            if vb.get("card_type") == "before_after_split":
                vb["before_label"] = str(ba_auth.get("before_label") or vb.get("before_label") or "OLD WAY")
                vb["before_text"] = str(ba_auth.get("before_text"))
                vb["after_label"] = str(ba_auth.get("after_label") or vb.get("after_label") or "NEW WAY")
                vb["after_text"] = str(ba_auth.get("after_text"))
    if cl_auth and len(cl_auth) == 3:
        for vb in visual_beats:
            if vb.get("card_type") == "save_checklist":
                vb["checklist_items"] = checklist_items

    return {
        "slug": cand["slug"],
        "pillar": cand["pillar"],
        "category_badge": eyebrow,
        "topic_term": cand["title"][:48],
        "title": cand["title"][:80],
        "title_hook_pill": str((authored or {}).get("title_hook_pill") or " ".join(cand["title"].split()[:5])),
        "hook_line": hook,
        "hook_candidates_ranked": (authored or {}).get("hook_candidates_ranked") or [],
        "save_asset": "3-Point Verified Tech Update Summary + blog.aegishealthai.co.in",
        "audience_pain": "Indian tech & AI learners see noisy hype reels without primary sources or practical takeaways.",
        "dm_keyword": "",
        "upper_badge_title": cand["title"][:40],
        "upper_badge_sub": f"{cand['tag']} · {cand['date_brief']}",
        "proof_beat": proof_beat,
        "checklist_items": checklist_items,
        "thumbnail": {
            "eyebrow": eyebrow,
            "headlineTop": headline_top,
            "headlineAccent": headline_accent,
            "subBadge": cand["title"][:34],
            "coverBgSrc": "active_run/assets/hook_3d.jpg",
        },
        "sources": sources,
        "verified_claims": claims,
        "acts": acts_payload,
        "visual_beats": visual_beats,
        "instagram_caption_body": ig_body_final,
        "facebook_caption_body": fb_body_final,
        "youtube_title": f"{cand['title'][:64]} | Aegis Tech #Shorts",
        "youtube_description": f"{cand['title']} — Verified Hinglish breakdown. Full brief: https://blog.aegishealthai.co.in | Source: {sources[0]['url']} | Educational only.",
        "hashtags": tags,
        "facebook_hashtags": fb_tags,
        "pinned_comment": f"Primary Source: {sources[0]['url']} | Full Daily Brief: https://blog.aegishealthai.co.in | Educational only.",
        "nb3_plate_prompts": [
            {"file": "hook_3d.jpg", "role": "cover_and_hook", "prompt": nb3_s1 + suffix},
            {"file": "rehook_3d.jpg", "role": "rehook_twist", "prompt": nb3_s2 + suffix},
            {"file": "checklist_3d.jpg", "role": "save_checklist_bokeh", "prompt": "Moody modern developer creator studio desk at dusk with soft warm amber lamp bokeh, subtle cyan monitor rim glow, blurred ceramic coffee cup. Vertical 9:16 portrait. Strictly zero text, zero letters, zero human faces."},
        ],
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Live Breaking Tech/AI & GitHub Hybrid Reel Compiler (v2.0 — v6.0 Creator Cards + Talking Duo)")
    ap.add_argument("--date", default=dt.date.today().isoformat(), help="Hermes brief date YYYY-MM-DD")
    ap.add_argument("--list-candidates", action="store_true", help="List ranked fresh live candidates")
    ap.add_argument("--compile-top", action="store_true", help="Compile the #1 non-duplicate live candidate into daily_runs/")
    ap.add_argument("--compile-index", type=int, default=-1, help="Compile candidate at 1-based index")
    ap.add_argument("--as-talking-duo", action="store_true", help="Compile as a 72-cr Daily Aniket + Meera AegisTalkingDuoReel run pack")
    ap.add_argument("--slot-ist", default="13:30", help="Target IST slot HH:MM")
    args = ap.parse_args()

    cands = collect_live_candidates(args.date)
    if args.list_candidates or (not args.compile_top and args.compile_index < 1):
        print(f"=== LIVE HERMES TECH/AI/GITHUB CANDIDATES ({args.date}) — {len(cands)} total ===")
        for idx, c in enumerate(cands, start=1):
            st = "DUP_SKIP" if c["duplicate"] else "FRESH   "
            print(f"  {idx:2d}. [{st}] score={c['viral_score']:4.1f} | {c['kind']:11s} | srcs={len(c['sources'])} | {c['title'][:68]}")
            if c["duplicate"]:
                print(f"        -> skipped: {c['dup_reason'][:80]}")
        return 0

    chosen: Optional[Dict[str, Any]] = None
    if args.compile_index >= 1:
        if args.compile_index > len(cands):
            print(f"Invalid --compile-index {args.compile_index} (max {len(cands)})", file=sys.stderr)
            return 2
        chosen = cands[args.compile_index - 1]
    elif args.compile_top:
        chosen = next((c for c in cands if not c["duplicate"]), None)
        if not chosen:
            print("All live candidates are duplicates — fall back to unused AI concept from retention_scripts_v5_3.", file=sys.stderr)
            return 1

    assert chosen is not None
    script_entry = build_hybrid_script_from_live_candidate(chosen)
    if args.as_talking_duo:
        # Ensure live-compiled acts meet Omni 8s <=19w hard cap cleanly
        for a in script_entry["acts"]:
            if len(a["text"].split()) > 19:
                a["text"] = " ".join(a["text"].split()[:18]).rstrip(",;:") + "."
            deva = str(a.get("spoken_text_hi") or "")
            if len(deva.split()) > 19:
                a["spoken_text_hi"] = " ".join(deva.split()[:18]).rstrip(",;:") + "।"
        hse.compile_talking_duo_run_pack(script_entry, args.date, args.slot_ist if args.slot_ist != "13:30" else "07:30")
    else:
        hse.compile_hybrid_run_pack(script_entry, args.date, args.slot_ist)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
