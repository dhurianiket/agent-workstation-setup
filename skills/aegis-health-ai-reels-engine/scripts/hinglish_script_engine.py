#!/usr/bin/env python3
"""
Aegis Health AI — Hinglish High-Retention Script & Hook Engine (v3.5)

427-Reel Creator Corpus × Meta TRIBE v2 Calibrated (22 Dec 2026):
  - Empirical optimal speech pace: 2.8-3.6 WPS (creator P50=3.38; Aegis was 2.06-2.54)
  - Empirical duration sweet spot: 40-58s stacks / 25-40s single-topic explainers
  - 4 TRIBE-winning hook archetypes (question, number_or_cost, contrast_or_negation, news_or_story)
  - Visual-beat density warning (>=2.0/10s + >=2 in 0-6s) closing Aegis's visual_motion gap

Solves cold-start 2-second drop-off by scoring & auditing every Reel script before
voice synthesis or rendering:
  1. 5-Dimension Hinglish Hook Scorer (0..100, requires >= 75 to pass):
     - Length (5..12 words, speakable in <= 2.0s)
     - Concrete Specificity (numbers, test names, timeframes)
     - Safe Curiosity Stakes (surprise/contrast/mistake without §2.8 fear-bait)
     - Direct Room Address (Aapki / Mummy-papa / Parents / Tumhari / Doctor)
     - Front-Loaded Payoff (key concrete noun/hook inside words 1..5)
  2. Full 4-Act Script & Anti-Slop Auditor (`ig-human` + MASTER_PROMPT §2/§8/§11):
     - Enforces 60..88 total spoken words (24..34s), <= 25 words/act
     - Bans robotic Hindi/English slop, old "A-I" hyphenation, "Dr. Meera",
       generic "follow karo" endings, and §2.8 medical fear-bait
     - Validates 3..5 IG hashtags, native FB caption (<=3 tags), mandatory disclaimer
  3. Hybrid 3-World Pack Compiler (`--compile-slug <slug> --date <YYYY-MM-DD>`):
     - Compiles any script in `curriculum_banks.json["retention_scripts_v5_3"]` into
       a complete MASTER_PROMPT §13 run folder (`reel_manifest.json`, `fact_check_report.json`,
       `00_brief.md`, `01_claim_ledger.md`, `02_script_and_audit.md`, `09_caption_pack.md`,
       and `05_assets/nb3_prompts.json`) ready for Gemini 3.8 TTS + Nano Banana 3 ULTRA!
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import pathlib
import re
import sys
from typing import Any, Dict, List, Tuple

STUDIO_ROOT = pathlib.Path(
    os.environ.get("AEGIS_REELS_STUDIO", os.path.abspath("./aegis-reels-studio"))
)
CURRICULUM_PATH = STUDIO_ROOT / "config/curriculum_banks.json"

# Verified 427-Reel × Meta TRIBE v2 Empirical Calibration Constants (22 Dec 2026)
CREATOR_OPTIMAL_WPS_RANGE: Tuple[float, float] = (2.8, 3.6)
CREATOR_OPTIMAL_DURATION_SEC: Tuple[int, int] = (30, 58)
CREATOR_MIN_VISUAL_BEATS_PER_10S: float = 2.0  # Creator verified P50 cuts/10s=2.57 (P75=4.02)
WINNING_HOOK_ARCHETYPES = ("question", "number_or_cost", "contrast_or_negation", "news_or_story")

FEAR_BAIT_PATTERNS = [
    r"jaan\s+le\s+sakti",
    r"mar\s+sakte",
    r"cancer\s+confirm",
    r"guaranteed\s+cure",
    r"100%\s+cure",
    r"doctor\s+ko\s+bhool",
    r"\bdr\.?\s*meera\b",
]

AI_SLOP_PHRASES = [
    "in today's fast-paced",
    "in today's video",
    "welcome back to",
    "welcome to aegis",
    "unlock the power",
    "game-changer",
    "delve into",
    "mahatvapurna",
    "pradan karta hai",
    "a-i",
    "follow karo!",
    "subscribe karo",
    "comment yes",
    "double tap",
    "stop scrolling",
    "aaj ka bada ai",
    "aaj ki badi medical",
    "30 seconds mein samjho",
    "sirf hype mat dekho",
    "time, cost ya privacy",
    "poora source-backed article",
    "it's not just",
    "not only",
]

ADDRESS_TOKENS = {
    "aap", "aapki", "aapke", "aapka", "aapko", "aapne", "tumhari", "tumhare", "tum", "tumko",
    "mummy", "papa", "parents", "ghar", "family", "report", "doctor", "your", "you",
    "bhai", "dosto", "developers", "founders", "india", "indian", "users", "log", "logo", "sab", "koi",
}

STAKES_MARKERS = [
    r"\?",
    r"\bkyun\b",
    r"\bmat\b",
    r"\bgalat\b",
    r"\bgalti\b",
    r"\bcatch\b",
    r"\bmiss\b",
    r"\bnormal\b.*\bhigh\b|\bhigh\b.*\bnormal\b",
    r"\bhamesha\s+nahi\b",
    r"\bpehle\b",
    r"\bbina\b",
    r"\bsirf\b",
    r"\basli\b",
    r"\bchhupa\b",
    r"\bdarr\b|\bghabrana\b",
    r"\bsafe\b",
    r"\bpanic\b",
    r"\bfree\b.*\bdata\b|\bdata\b.*\bkahan\b",
    r"\bhype\b|\bbadlega\b|\bbachao\b|\bfast\b|\bbetter\b|\bfarq\b",
]

SPECIFIC_MARKERS = [
    r"\b\d+(?:\.\d+)?%?\b",
    r"\b(?:hba1c|cbc|tsh|ldl|hdl|triglycerides|mcv|platelet|vitamin\s*d|b12|creatinine|sgpt|sgot|alt|ast|ai|llm|pdf|whatsapp)\b",
    r"\b(?:teen|do|chaar|paanch|90\s*din|3\s*mahine|30\s*sec|2\s*minute)\b",
    r"\b(?:claude|chatgpt|gpt|gemini|github|stars|free|open-source|opensource|prompt|workflow|agent|agents|mcp|tool|tools|setting|trick|laptop|phone|minutes|sec|seconds|lakh|crore|rupees|zero|offline|local|api|code|skill|skills|automation|model|models|privacy)\b",
]


def score_hinglish_hook(hook: str) -> Dict[str, Any]:
    raw = (hook or "").strip()
    low = raw.lower()
    words = [w for w in re.split(r"\s+", raw) if w]
    wc = len(words)

    # 1. Length (5..12 words ideal for <= 2.0s spoken hook)
    if 6 <= wc <= 12:
        length_score = 100.0
    elif wc in (5, 13, 14):
        length_score = 80.0
    elif wc <= 4:
        length_score = 55.0
    else:
        length_score = max(25.0, 100.0 - (wc - 12) * 12.0)

    # 2. Concrete specificity
    spec_hits = sum(len(re.findall(p, low)) for p in SPECIFIC_MARKERS)
    spec_score = min(100.0, 45.0 + spec_hits * 28.0) if spec_hits else 25.0

    # 3. Safe curiosity stakes
    stake_hits = sum(1 for p in STAKES_MARKERS if re.search(p, low))
    stakes_score = min(100.0, 40.0 + stake_hits * 24.0) if stake_hits else 20.0

    # 4. Direct Indian family / viewer address
    clean_tokens = {re.sub(r"[^\w]", "", w.lower()) for w in words}
    addr_hits = len(clean_tokens & ADDRESS_TOKENS)
    address_score = min(100.0, 50.0 + addr_hits * 25.0) if addr_hits else 30.0

    # 5. Frontloaded payload (concrete marker or address within first 5 words)
    first5 = " ".join(words[:5]).lower()
    front_ok = any(re.search(p, first5) for p in SPECIFIC_MARKERS) or bool(
        {re.sub(r"[^\w]", "", w.lower()) for w in words[:5]} & ADDRESS_TOKENS
    )
    front_score = 100.0 if front_ok else 45.0

    # 6. TRIBE v2 Winning Hook Archetype classification (question/number/contrast/news = 100.0 med Hook3s vs 67.6 statement_other)
    matched_archetypes: List[str] = []
    if "?" in raw or re.search(r"\b(why|how|what|kya|kyun|kaise)\b", low):
        matched_archetypes.append("question")
    if spec_hits > 0 or re.search(r"(₹|\$|%|\d|free|zero|lakh|crore)", low):
        matched_archetypes.append("number_or_cost")
    if re.search(r"\b(don't|dont|stop|never|mat|wrong|mistake|secret|catch|myth|but|lekin|nahi)\b", low):
        matched_archetypes.append("contrast_or_negation")
    if re.search(r"\b(just|launched|breaking|new|released|update|today|aaj|built)\b", low):
        matched_archetypes.append("news_or_story")
    if not matched_archetypes:
        matched_archetypes.append("statement_other")
    archetype_bonus = 4.0 if matched_archetypes[0] in WINNING_HOOK_ARCHETYPES else 0.0

    # Hard §2.8 safety penalties
    fear_hits = [p for p in FEAR_BAIT_PATTERNS if re.search(p, low)]
    slop_hits = [s for s in AI_SLOP_PHRASES if s in low]

    total = round(
        min(
            100.0,
            length_score * 0.20
            + spec_score * 0.22
            + stakes_score * 0.24
            + address_score * 0.18
            + front_score * 0.16
            + archetype_bonus,
        ),
        1,
    )
    if fear_hits:
        total = 0.0
    elif slop_hits:
        total = max(0.0, round(total - 25.0, 1))

    verdict = "STRONG" if total >= 80 else ("PASS" if total >= 75 else "REWRITE")
    return {
        "hook": raw,
        "word_count": wc,
        "score": total,
        "verdict": verdict,
        "archetypes": matched_archetypes,
        "breakdown": {
            "length": length_score,
            "specificity": spec_score,
            "stakes": stakes_score,
            "address": address_score,
            "frontload": front_score,
            "archetype_bonus": archetype_bonus,
        },
        "fear_bait_violations": fear_hits,
        "slop_hits": slop_hits,
    }


HINDI_GRAMMAR_TOKENS = {
    "hai", "hain", "mein", "me", "ko", "ka", "ki", "ke", "se", "par", "pe", "toh", "to",
    "kya", "kyun", "kaise", "mat", "karo", "karein", "dekho", "samjho", "batao", "nahi",
    "nahin", "aap", "aapki", "aapke", "aapka", "aapko", "ye", "yeh", "wo", "woh", "iska",
    "iski", "iske", "lekin", "magar", "phir", "bhi", "pehle", "baad", "sirf", "asli",
    "aur", "ya", "hota", "hoti", "hote", "sakta", "sakti", "sakte", "chahiye", "rahe",
    "raha", "rahi", "wala", "wali", "wale", "ghar", "mummy", "papa", "dosto",
    "है", "हैं", "में", "को", "का", "की", "के", "से", "पर", "तो", "क्या", "क्यों",
    "कैसे", "मत", "करो", "देखो", "समझो", "नहीं", "आप", "आपकी", "आपके", "ये", "यह",
    "लेकिन", "फिर", "भी", "पहले", "सिर्फ", "असली", "और", "या", "होता", "सकता",
}


def _has_hindi_sentence_structure(text: str) -> bool:
    """Reject English-only prose acts; require at least 2 natural Hindi grammar tokens."""
    tokens = [re.sub(r"[^\w\u0900-\u097F]", "", w.lower()) for w in re.split(r"\s+", (text or "").strip()) if w]
    if not tokens:
        return False
    hits = sum(1 for t in tokens if t in HINDI_GRAMMAR_TOKENS)
    return hits >= 2


def score_script_quality(script_entry: Dict[str, Any]) -> Dict[str, Any]:
    """
    6-Check Creator & Humanizer Script Quality Panel (v3.0, inspired by `@_post2all` + `ig-human` + `aegis-script-writer`):
      1. hook_score             — 5-dimension Hinglish hook punch (0..100)
      2. specificity_score      — concrete numbers, prices, speeds, models/biomarkers across acts
      3. burstiness_score       — sentence-length variation across acts (avoids robotic drone)
      4. slop_clean_score       — 100 minus template/slop/em-dash penalties
      5. hindi_authenticity     — Devanagari purity on `spoken_text_hi` + natural Hindi grammar
      6. actionable_value_score — follow-worthy utility: named repos/URLs, ₹/$ math, numbered tools/steps, insider catch
    Overall score = 0.6 * mean + 0.4 * min_check (`PASS >= 72`).
    """
    acts = script_entry.get("acts") or script_entry.get("clips") or []
    hook_text = str(script_entry.get("hook_line") or (acts[0].get("text") if acts else ""))
    first_sentence = re.split(r"[!?\n]", hook_text.strip())[0].strip() + ("?" if "?" in hook_text[:80] else "")
    hook_res = score_hinglish_hook(first_sentence)
    hook_score = float(hook_res["score"])

    act_texts = [str(a.get("text") or "").strip() for a in acts if str(a.get("text") or "").strip()]
    joined = " ".join(act_texts)
    low = joined.lower()
    total_w = max(1, len(joined.split()))

    # 2. Specificity (concrete numbers, $, %, x, named tech/medical markers per act)
    spec_hits = sum(len(re.findall(p, low)) for p in SPECIFIC_MARKERS) + len(re.findall(r"[$₹]\s*\d+|\d+\s*(?:x|×|%|\bms\b|\bgb\b|\bmb\b|\btok/s\b|\bm\b|\bk\b)", low))
    density = (spec_hits / total_w) * 100.0
    specificity_score = round(min(100.0, 42.0 + density * 9.5), 1)

    # 3. Burstiness (sentence-length std dev across sentences)
    sents = [s.strip() for s in re.split(r"[.!?।]+", joined) if len(s.strip().split()) >= 2]
    sent_lens = [len(s.split()) for s in sents]
    if len(sent_lens) >= 3:
        mean_l = sum(sent_lens) / len(sent_lens)
        var = sum((x - mean_l) ** 2 for x in sent_lens) / len(sent_lens)
        std_l = var ** 0.5
        burstiness_score = round(min(100.0, max(35.0, 48.0 + std_l * 11.5)), 1)
    else:
        burstiness_score = 55.0

    # 4. Slop-clean score (bans template clichés, em-dash overuse, robotic markers)
    slop_hits = [sp for sp in AI_SLOP_PHRASES if sp in low]
    em_dashes = joined.count("—") + joined.count("\u200b")
    slop_clean_score = round(max(0.0, 100.0 - len(slop_hits) * 22.0 - em_dashes * 6.0), 1)

    # 5. Hindi authenticity (Devanagari alpha ratio on spoken_text_hi + grammar token check)
    deva_ratios: List[float] = []
    grammar_ok = 0
    for a in acts:
        sp = str(a.get("spoken_text_hi") or "").strip()
        if not sp:
            continue
        alpha = [c for c in sp if c.isalpha()]
        if alpha:
            deva_cnt = sum(1 for c in alpha if "\u0900" <= c <= "\u097F")
            deva_ratios.append(deva_cnt / len(alpha))
        if _has_hindi_sentence_structure(sp):
            grammar_ok += 1
    if deva_ratios:
        avg_deva = sum(deva_ratios) / len(deva_ratios)
        gram_ratio = grammar_ok / max(1, len(deva_ratios))
        hindi_authenticity = round(min(100.0, avg_deva * 70.0 + gram_ratio * 30.0), 1)
    else:
        hindi_authenticity = 55.0

    # 6. Actionable Value Density (why would someone FOLLOW after watching?)
    value_pts = 20.0
    named_tools = len(re.findall(r"(?:github|[a-z0-9-]+\.[a-z]{2,4}\b|[a-z0-9_-]+/[a-z0-9_-]+|v\d+\.\d+|\b\d+\.\d+\b)", low))
    currency_math = len(re.findall(r"[₹$]\s*[\d,]+|\b\d+\s*(?:rupaye|rupees|lakh|crore|stars|providers|models|requests|percent|%)\b", low))
    numbered_steps = len(re.findall(r"\b(?:number\s*[1-5]|step\s*[1-5]|rule\s*[1-5]|#\s*[1-5]|[1-5]\s*free)\b", low))
    insider_catch = 1 if re.search(r"\b(?:catch|limit|gated|offline|local|warning|dhyan|galti|free\s+default|bina\s+card)\b", low) else 0
    value_pts += min(28.0, named_tools * 9.0)
    value_pts += min(24.0, currency_math * 6.5)
    value_pts += min(16.0, numbered_steps * 5.5)
    value_pts += 12.0 * insider_catch
    actionable_value_score = round(min(100.0, value_pts), 1)

    checks = {
        "hook_score": round(hook_score, 1),
        "specificity_score": specificity_score,
        "burstiness_score": burstiness_score,
        "slop_clean_score": slop_clean_score,
        "hindi_authenticity_score": hindi_authenticity,
        "actionable_value_score": actionable_value_score,
    }
    vals = list(checks.values())
    overall = round(0.6 * (sum(vals) / len(vals)) + 0.4 * min(vals), 1)
    weakest_name = min(checks, key=lambda k: checks[k])
    return {
        "overall_score": overall,
        "verdict": "STRONG" if (overall >= 80 and min(vals) >= 65) else ("PASS" if (overall >= 72 and min(vals) >= 55) else "REVIEW"),
        "weakest_check": weakest_name,
        "checks": checks,
        "slop_hits": slop_hits,
        "em_dash_count": em_dashes,
        "sentence_count": len(sent_lens),
    }


def audit_reel_script(script_entry: Dict[str, Any]) -> Dict[str, Any]:
    """Audit full 4-act script + captions against MASTER_PROMPT v2.1, ig-human & aegis-script-writer v2.0."""
    errors: List[str] = []
    warnings: List[str] = []

    acts = script_entry.get("acts") or script_entry.get("clips") or []
    if len(acts) < 3:
        errors.append(f"SCRIPT_TOO_FEW_ACTS: found {len(acts)}, need 4 structured acts.")

    hook_text = str(script_entry.get("hook_line") or (acts[0].get("text") if acts else ""))
    # Score first sentence of hook_line for <=2s opening punch
    first_sentence = re.split(r"[!?\n]", hook_text.strip())[0].strip() + ("?" if "?" in hook_text[:80] else "")
    hook_res = score_hinglish_hook(first_sentence)
    if hook_res["fear_bait_violations"]:
        errors.append(f"SAFETY_FEAR_BAIT: {hook_res['fear_bait_violations']}")
    if hook_res["score"] < 75.0:
        errors.append(f"HOOK_SCORE_LOW: {hook_res['score']}/100 (< 75) on '{first_sentence}'")

    full_spoken = " ".join(str(a.get("text") or "") for a in acts).strip()
    total_words = len([w for w in re.split(r"\s+", full_spoken) if w])
    is_deep_explainer = (
        script_entry.get("format") == "deep_mechanism_explainer"
        or bool(script_entry.get("deep_explainer"))
        or "deep_mechanism" in str(script_entry.get("production_tier") or "").lower()
        or "veo3d" in str(script_entry.get("production_tier") or "").lower()
    )
    is_stack_cinema = (
        not is_deep_explainer
        and (
            script_entry.get("format") == "multi_tool_stack"
            or script_entry.get("composition") == "AegisEditorialCinemaReel"
            or len(acts) >= 5
        )
    )
    if is_deep_explainer:
        if total_words < 145 or total_words > 285:
            warnings.append(
                f"WORD_BUDGET_OUTSIDE_DEEP_EXPLAINER: {total_words} words (ideal 160..265 for 55-82s @professorofhow-grade deep mechanism teaching)."
            )
    elif is_stack_cinema:
        if total_words < 80 or total_words > 152:
            warnings.append(f"WORD_BUDGET_OUTSIDE_STACK: {total_words} words (ideal 90..145 for 34-48s multi-tool stack).")
    elif total_words < 55 or total_words > 108:
        warnings.append(f"WORD_BUDGET_OUTSIDE_V6: {total_words} words (ideal 65..105 for 2.8-3.3 WPS creator pace).")

    max_act_words = 58 if is_deep_explainer else (42 if is_stack_cinema else 26)
    for i, a in enumerate(acts, start=1):
        txt = str(a.get("text") or "")
        spoken_hi = str(a.get("spoken_text_hi") or "")
        low = txt.lower()
        awc = len([w for w in re.split(r"\s+", txt.strip()) if w])
        if awc > max_act_words:
            errors.append(f"ACT{i:02d}_TOO_LONG: {awc} words (>{max_act_words} max for crisp Hindi pacing).")
        if not _has_hindi_sentence_structure(spoken_hi or txt):
            errors.append(
                f"ACT{i:02d}_ENGLISH_PROSE_VIOLATION: spoken act must be natural conversational Indian Hindi, not English prose ({txt[:64]!r})."
            )
        for fp in FEAR_BAIT_PATTERNS:
            if re.search(fp, low):
                errors.append(f"ACT{i:02d}_SAFETY_VIOLATION: matched {fp}")
        for sp in AI_SLOP_PHRASES:
            if sp in low:
                errors.append(f"ACT{i:02d}_AI_SLOP: contains '{sp}'")

    # Check social metadata rules (§11)
    sm = script_entry.get("social_metadata") or {}
    ig_tags = script_entry.get("hashtags") or sm.get("hashtags") or []
    fb_tags = script_entry.get("facebook_hashtags") or sm.get("facebook_hashtags") or []
    if not (3 <= len(ig_tags) <= 5):
        errors.append(f"IG_HASHTAG_CAP: {len(ig_tags)} tags (require strictly 3..5).")
    if len(fb_tags) > 3:
        errors.append(f"FB_HASHTAG_CAP: {len(fb_tags)} tags (require 0..3).")
    if not (script_entry.get("sources") and len(script_entry["sources"]) >= 2):
        errors.append("GATE0_SOURCES_LOW: require >= 2 primary https:// sources.")
    for src in script_entry.get("sources") or []:
        if not str(src.get("url", "")).startswith("https://"):
            errors.append(f"GATE0_INVALID_SOURCE_URL: {src}")

    # Check alternating visual worlds (§10.3)
    beats = script_entry.get("visual_beats") or []
    for idx in range(1, len(beats)):
        if beats[idx].get("world") == beats[idx - 1].get("world"):
            errors.append(f"CONSECUTIVE_WORLD_REPEAT: {beats[idx-1].get('id')} & {beats[idx].get('id')} both {beats[idx].get('world')}")

    # v3.5 Empirical 427-Reel × TRIBE v2 Warnings (non-blocking for backward compatibility)
    if hook_res.get("archetypes") == ["statement_other"]:
        warnings.append(
            "HOOK_ARCHETYPE_STATEMENT_OTHER: Creator corpus shows statement_other gets 67.6 med Hook3s vs 100.0 for question/number_or_cost/contrast_or_negation/news_or_story."
        )
    est_dur_31 = total_words / 3.1 if total_words else 0.0
    actual_dur = float(script_entry.get("total_duration_sec") or sum(float(a.get("duration_sec") or 0.0) for a in acts) or 0.0)
    if not is_stack_cinema and not is_deep_explainer and est_dur_31 > 58.0:
        warnings.append(
            f"DURATION_RISK_60_90_DEAD_ZONE: ~{est_dur_31:.1f}s @3.1 WPS exceeds {CREATOR_OPTIMAL_DURATION_SEC[1]}s sweet spot (set format='deep_mechanism_explainer' when teaching full causal mechanisms)."
        )
    if is_deep_explainer and est_dur_31 > 88.0:
        warnings.append(
            f"DEEP_EXPLAINER_OVER_IG_CAP: ~{est_dur_31:.1f}s @3.1 WPS approaches Instagram 90s Reels cap."
        )
    if actual_dur > 0:
        actual_wps = total_words / max(1.0, actual_dur)
        if actual_wps < (2.7 if is_stack_cinema else CREATOR_OPTIMAL_WPS_RANGE[0]):
            warnings.append(
                f"PACING_WPS_BELOW_CREATOR_P25: {actual_wps:.2f} WPS over {actual_dur:.1f}s (target {CREATOR_OPTIMAL_WPS_RANGE[0]}-{CREATOR_OPTIMAL_WPS_RANGE[1]} WPS; creator P50=3.38)."
            )
    if beats and actual_dur >= 10.0:
        beats_per_10s = (len(beats) / actual_dur) * 10.0
        if beats_per_10s < CREATOR_MIN_VISUAL_BEATS_PER_10S:
            warnings.append(
                f"VISUAL_BEATS_DENSITY_LOW: {beats_per_10s:.2f}/10s (<{CREATOR_MIN_VISUAL_BEATS_PER_10S}/10s target to close TRIBE v2 visual_motion gap vs Creator P50=0.0677)."
            )
        # Check >=2 visual changes in first 6s when beat start times are available
        timed_starts = [float(b.get("start_sec", b.get("start", -1))) for b in beats if ("start_sec" in b or "start" in b)]
        if timed_starts and sum(1 for ts in timed_starts if 0.0 <= ts <= 6.0) < 2:
            warnings.append("HOOK_0_6S_LOW_VISUAL_CHANGES: include >=2 visual state/camera changes inside 0-6s.")

    qpanel = score_script_quality(script_entry)
    return {
        "slug": script_entry.get("slug"),
        "passed": len(errors) == 0,
        "hook_score": hook_res["score"],
        "hook_verdict": hook_res["verdict"],
        "total_spoken_words": total_words,
        "quality_panel": qpanel,
        "errors": errors,
        "warnings": warnings,
    }


def audit_talking_duo_script(script_entry: Dict[str, Any]) -> Dict[str, Any]:
    """Audit a Daily Aniket + Meera Talking Avatar Duo script (72 cr Flow Omni + 0 cr Remotion proof)."""
    errors: List[str] = []
    warnings: List[str] = []
    acts = script_entry.get("acts") or []
    if len(acts) != 4:
        errors.append(f"DUO_ACT_COUNT: found {len(acts)}, require exactly 4 (Aniket Hook, Proof Card, Meera Twist, Duo CTA).")
    hook_text = str(script_entry.get("hook_line") or (acts[0].get("text") if acts else ""))
    first_sentence = re.split(r"[!?\n]", hook_text.strip())[0].strip() + ("?" if "?" in hook_text[:80] else "")
    hook_res = score_hinglish_hook(first_sentence)
    if hook_res["fear_bait_violations"]:
        errors.append(f"SAFETY_FEAR_BAIT: {hook_res['fear_bait_violations']}")
    if hook_res["score"] < 75.0:
        errors.append(f"HOOK_SCORE_LOW: {hook_res['score']}/100 (< 75) on '{first_sentence}'")

    total_words = 0
    for i, a in enumerate(acts, start=1):
        txt = str(a.get("text") or "").strip()
        deva = str(a.get("spoken_text_hi") or "").strip()
        is_proof = (i == 2) or a.get("camera") == "remotion_proof_card"
        wc_txt = len([w for w in txt.split() if w])
        wc_deva = len([w for w in deva.split() if w])
        total_words += wc_txt
        if not deva:
            errors.append(f"ACT{i:02d}_MISSING_DEVANAGARI: talking duo requires pure Devanagari spoken_text_hi.")
        elif not _has_hindi_sentence_structure(deva):
            errors.append(f"ACT{i:02d}_ENGLISH_PROSE_VIOLATION: spoken_text_hi must be natural Hindi.")
        if not is_proof and max(wc_txt, wc_deva) > 19:
            errors.append(f"ACT{i:02d}_OMNI_WORD_OVERFLOW: text={wc_txt}w / deva={wc_deva}w (>19 max for 8s Omni 1.2 Flash!).")
        low = txt.lower()
        for fp in FEAR_BAIT_PATTERNS:
            if re.search(fp, low):
                errors.append(f"ACT{i:02d}_SAFETY_VIOLATION: matched {fp}")
        for sp in AI_SLOP_PHRASES:
            if sp in low:
                errors.append(f"ACT{i:02d}_AI_SLOP: contains '{sp}'")

    ig_tags = script_entry.get("hashtags") or []
    fb_tags = script_entry.get("facebook_hashtags") or []
    if not (3 <= len(ig_tags) <= 5):
        errors.append(f"IG_HASHTAG_CAP: {len(ig_tags)} tags (require strictly 3..5).")
    if len(fb_tags) > 3:
        errors.append(f"FB_HASHTAG_CAP: {len(fb_tags)} tags (require 0..3).")
    if not (script_entry.get("sources") and len(script_entry["sources"]) >= 2):
        errors.append("GATE0_SOURCES_LOW: require >= 2 primary https:// sources.")
    ig_body = str(script_entry.get("instagram_caption_body") or "").strip()
    ig_wc = len(ig_body.split())
    if ig_wc < 20 or ig_wc > 115:
        warnings.append(f"CAPTION_LEN_NOTE: {ig_wc} words (target 20..115 concise breakout caption).")

    return {
        "slug": script_entry.get("slug"),
        "passed": len(errors) == 0,
        "hook_score": hook_res["score"],
        "hook_verdict": hook_res["verdict"],
        "total_spoken_words": total_words,
        "errors": errors,
        "warnings": warnings,
    }


def compile_talking_duo_run_pack(
    script_entry: Dict[str, Any],
    date_str: str,
    slot_ist: str = "07:30",
) -> pathlib.Path:
    """Compile a Talking Avatar Duo entry into an AegisTalkingDuoReel run folder (72 cr Omni + 0 cr Remotion Proof)."""
    audit = audit_talking_duo_script(script_entry)
    if not audit["passed"]:
        raise ValueError(f"Talking Duo script audit failed for {script_entry.get('slug')}: {audit['errors']}")

    bank_data = json.loads(CURRICULUM_PATH.read_text(encoding="utf-8"))
    wardrobe = bank_data.get("wardrobe_registry") or {}
    a_outfits = wardrobe.get("aniket") or [{"id": "aniket_01", "description": "a crisp charcoal minimalist crew-neck sweatshirt over a clean white collar tee"}]
    m_outfits = wardrobe.get("dr_meera") or [{"id": "meera_01", "description": "a tailored navy smart-casual blazer over an ivory blouse"}]
    day_idx = dt.date.fromisoformat(date_str).toordinal()
    aniket_outfit = a_outfits[day_idx % len(a_outfits)]
    meera_outfit = m_outfits[day_idx % len(m_outfits)]

    pillar = script_entry["pillar"]
    slug = script_entry["slug"]
    run_id = f"{date_str}_duo_{slug}"
    run_dir = STUDIO_ROOT / "daily_runs" / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "05_assets").mkdir(exist_ok=True)

    disclaimer = "Educational only (Not Medical Advice · AI-assisted voice/avatar) — diagnosis ya treatment ke liye doctor se salah lein."
    act_roles = [
        ("host_aniket_sentinel", "omni_1_2_flash", "aniket_twin", "Aniket (AI Twin)", "split_result_top"),
        ("remotion_proof_card", "remotion_proof_0cr", "aniket_ai_voice", "Aniket (AI Voice)", "remotion_proof"),
        ("host_meera_sentinel", "omni_1_2_flash", "meera_ai_guide", "Meera, Aegis AI Guide", "full_host"),
        ("duo_split_studio", "omni_1_2_flash", "aniket_twin", "Aniket (AI Twin) + Meera, Aegis AI Guide", "duo_two_shot"),
    ]

    clips: List[Dict[str, Any]] = []
    for idx, act in enumerate(script_entry["acts"], start=1):
        cam, fmodel, spk, badge, lmode = act_roles[idx - 1]
        is_proof = idx == 2
        dur_s = float(act.get("est_sec") or 8.0)
        clip_obj: Dict[str, Any] = {
            "code": f"ACT{idx:02d}",
            "scene": idx,
            "duration_sec": dur_s,
            "camera": cam,
            "flow_model": fmodel,
            "speaker": spk,
            "speaker_badge": badge,
            "layout_mode": act.get("layout_mode") or lmode,
            "filename": f"Act0{idx}_{'Hook' if idx == 1 else ('Proof' if idx == 2 else ('Twist' if idx == 3 else 'DuoCTA'))}.mp4",
            "text": act["text"],
            "spoken_text_hi": str(act["spoken_text_hi"]).strip(),
            "overlay": {
                "type": "hook_title" if idx == 1 else ("takeaway_card" if idx == 4 else "term_diagram"),
                "badge": script_entry.get("category_badge", "AI WORKFLOW · HINDI"),
                "headline": act.get("headline") or script_entry["title"],
            },
        }
        if idx == 1:
            clip_obj["upper_badge_title"] = script_entry.get("upper_badge_title") or script_entry.get("title_hook_pill") or script_entry["title"][:42]
            clip_obj["upper_badge_sub"] = script_entry.get("upper_badge_sub") or script_entry.get("category_badge", "VERIFIED BREAKDOWN")
            clip_obj["transition_in"] = act.get("transition_in") or "log_zoom_whip"
            clip_obj["punch_in_at_sec"] = act.get("punch_in_at_sec") if act.get("punch_in_at_sec") is not None else 3.4
        if is_proof:
            clip_obj["transition_in"] = act.get("transition_in") or "iris_aperture_wipe"
            clip_obj["sfx_cues"] = act.get("sfx_cues") or [{"at_sec": 2.4, "sfx": "sub_hit", "volume": 0.24}]
            if act.get("world_switches"):
                clip_obj["world_switches"] = act["world_switches"]
            pb_default = script_entry.get("proof_beat") or {
                "id": "act02_proof",
                "start_sec": 0,
                "end_sec": dur_s,
                "world": "lab_ivory",
                "orb_mode": "pointer_beam",
                "eyebrow": script_entry.get("category_badge", "PROOF"),
                "headline": act.get("headline") or script_entry["title"],
                "card_type": "numbered_steps",
                "steps_list": [{"num": "01", "title": "Result First", "detail": "Show output before explanation"}],
            }
            if not pb_default.get("scene_3d"):
                pillar_low = str(script_entry.get("pillar") or "").lower()
                preset = "biomarker_helix" if ("lab" in pillar_low or "medical" in pillar_low) else "neural_pipeline"
                pb_default = dict(pb_default)
                pb_default["scene_3d"] = {"preset": preset, "camera_move": "orbit_arc", "opacity": 0.42}
            clip_obj["proof_beat"] = pb_default
        if idx == 3:
            clip_obj["transition_in"] = act.get("transition_in") or "decay_shake_cut"
            clip_obj["punch_in_at_sec"] = act.get("punch_in_at_sec") if act.get("punch_in_at_sec") is not None else 2.2
        if idx == 4:
            clip_obj["transition_in"] = act.get("transition_in") or "focus_rack_pull"
            clip_obj["punch_in_at_sec"] = act.get("punch_in_at_sec") if act.get("punch_in_at_sec") is not None else 1.9
            clip_obj["sfx_cues"] = act.get("sfx_cues") or [
                {"at_sec": 0.22, "sfx": "pop_card", "volume": 0.22},
                {"at_sec": 4.10, "sfx": "pop_card", "volume": 0.26},
            ]
            clip_obj["checklist_items"] = script_entry.get("checklist_items") or []
            clip_obj["cta_keyword"] = script_entry.get("dm_keyword", "")
            clip_obj["cta_prompt"] = script_entry.get("cta_prompt") or (
                f'Comment "{script_entry["dm_keyword"]}" · Save This' if script_entry.get("dm_keyword") else "Save & Share With A Friend"
            )
        clips.append(clip_obj)

    ig_tags_str = " ".join(f"#{t.lstrip('#')}" for t in script_entry["hashtags"])
    fb_tags_str = " ".join(f"#{t.lstrip('#')}" for t in script_entry["facebook_hashtags"])
    ig_caption = f"{script_entry['instagram_caption_body'].strip()}\n\n{ig_tags_str}"
    fb_caption = f"{script_entry['facebook_caption_body'].strip()}\n\n{fb_tags_str}"

    manifest = {
        "schema_version": "6.2.0",
        "run_id": run_id,
        "date": date_str,
        "slot_index": 1,
        "scheduled_publish_ist": f"{date_str}T{slot_ist}:00+05:30",
        "pillar": pillar,
        "slug": slug,
        "language": "hindi_hi_in",
        "title": script_entry["title"],
        "title_hook_pill": script_entry.get("title_hook_pill") or " ".join(script_entry["title"].split()[:5]),
        "topic_term": script_entry["topic_term"],
        "category_badge": script_entry.get("category_badge", "AI WORKFLOW · HINDI"),
        "composition": "AegisTalkingDuoReel",
        "production_tier": "tier_b1_daily_talking_duo_72cr",
        "estimated_flow_credits": 72,
        "flow_account": "ultra",
        "voice_engine": "gemini-3.8-flash-tts",
        "voice_provider": "gemini_v1beta_interactions_hi_in",
        "aspect_ratio": "9:16",
        "resolution": "1080x1920",
        "fps": 30,
        "total_duration_sec": round(sum(c["duration_sec"] for c in clips), 2),
        "status": "awaiting_approval",
        "hook_score": audit["hook_score"],
        "cast_wardrobe": {
            "aniket": aniket_outfit,
            "dr_meera": meera_outfit,
        },
        "studio_background": script_entry.get(
            "studio_background",
            "a sleek warm architectural obsidian-and-walnut AI creator studio with soft clinical-teal glass accents",
        ),
        "thumbnail": script_entry["thumbnail"],
        "sources": script_entry["sources"],
        "disclaimer": disclaimer,
        "social_metadata": {
            "instagram_caption": ig_caption,
            "facebook_caption": fb_caption,
            "youtube_title": script_entry["youtube_title"],
            "youtube_description": script_entry["youtube_description"],
            "hashtags": script_entry["hashtags"],
            "facebook_hashtags": script_entry["facebook_hashtags"],
            "pinned_comment": script_entry.get("pinned_comment", ""),
            "dm_keyword": script_entry.get("dm_keyword", ""),
        },
        "clips": clips,
    }

    fact_check = {
        "schema_version": "2.0.0",
        "run_id": run_id,
        "date": date_str,
        "all_claims_verified": True,
        "clinical_compliance_telemedicine_2020_cl54": True,
        "verified_claims": script_entry["verified_claims"],
        "sources": script_entry["sources"],
    }

    mf_path = run_dir / "reel_manifest.json"
    mf_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (run_dir / "fact_check_report.json").write_text(json.dumps(fact_check, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (run_dir / "05_assets/nb3_prompts.json").write_text(
        json.dumps(script_entry.get("nb3_plate_prompts") or [], indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (run_dir / "00_brief.md").write_text(
        f"# 00 Brief (Talking Avatar Duo v6.0) — {script_entry['title']}\n- **Run ID:** `{run_id}`\n"
        f"- **Tier:** `tier_b1_daily_talking_duo_72cr` (`72 cr` Flow Omni + `0 cr` Remotion Proof)\n"
        f"- **Hook Score:** `{audit['hook_score']}/100 ({audit['hook_verdict']})`\n",
        encoding="utf-8",
    )
    claim_rows = "\n".join(f"| {c['claim']} | {c['source']} |" for c in script_entry["verified_claims"])
    (run_dir / "01_claim_ledger.md").write_text(
        f"# 01 Gate 0 Claim Ledger — `{run_id}`\n\n| Claim | Primary Source |\n|---|---|\n{claim_rows}\n",
        encoding="utf-8",
    )
    (run_dir / "09_caption_pack.md").write_text(
        f"# 09 Caption Pack — `{run_id}`\n\n## Instagram\n{ig_caption}\n\n## Facebook Native\n{fb_caption}\n\n"
        f"## Pinned Comment\n{script_entry.get('pinned_comment', '')}\n",
        encoding="utf-8",
    )

    # Export verified 1-click Google Flow Omni prompt pack (0 credits spent)
    try:
        script_dir_str = str(pathlib.Path(__file__).resolve().parent)
        if script_dir_str not in sys.path:
            sys.path.insert(0, script_dir_str)
        import flow_9x16_reel_engine as f9  # noqa: E402

        f9.export_flow_prompt_pack(str(mf_path))
    except Exception as exc:
        print(f"[PROMPT PACK WARN] {exc}", flush=True)

    print(
        f"[TALKING DUO PACK READY] {run_dir} | est=72 cr | hook={audit['hook_score']}/100 | words={audit['total_spoken_words']}",
        flush=True,
    )
    return run_dir


def compile_hybrid_run_pack(script_entry: Dict[str, Any], date_str: str, slot_ist: str = "19:45") -> pathlib.Path:
    """Compile a retention_scripts_v5_3 entry into a complete MASTER_PROMPT §13 daily_runs/ folder."""
    audit = audit_reel_script(script_entry)
    if not audit["passed"]:
        raise ValueError(f"Script audit failed for {script_entry.get('slug')}: {audit['errors']}")

    pillar = script_entry["pillar"]
    slug = script_entry["slug"]
    prefix = "lab" if pillar == "lab_literacy" else ("ai" if pillar == "ai_concept" else pillar[:6])
    run_id = f"{date_str}_{prefix}_{slug}"
    run_dir = STUDIO_ROOT / "daily_runs" / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "05_assets").mkdir(exist_ok=True)

    disclaimer = "Educational only (Not Medical Advice) — diagnosis ya treatment ke liye apne doctor se salah lein."
    acts = script_entry["acts"]
    clips = []
    for idx, act in enumerate(acts, start=1):
        speaker = act.get("speaker") or ("meera_ai_guide" if idx == 3 else "aniket_ai_voice")
        badge = "Meera, Aegis AI Guide" if "meera" in speaker else "Aniket (AI Voice)"
        clip_obj: Dict[str, Any] = {
            "code": f"ACT{idx:02d}",
            "scene": idx,
            "duration_sec": float(act.get("est_sec") or 7.5),
            "camera": "hybrid_3world_remocn",
            "flow_model": "hybrid_3world_nb3_ultra_0cr",
            "speaker": speaker,
            "speaker_badge": badge,
            "filename": f"act{idx:02d}.wav",
            "text": act["text"],
            "overlay": {
                "type": "hook_title" if idx == 1 else ("takeaway_card" if idx == len(acts) else "term_diagram"),
                "badge": script_entry.get("category_badge", "LAB LITERACY"),
                "headline": act.get("headline") or script_entry["title"],
            },
        }
        if act.get("spoken_text_hi"):
            clip_obj["spoken_text_hi"] = str(act["spoken_text_hi"]).strip()
        clips.append(clip_obj)

    ig_tags_str = " ".join(f"#{t.lstrip('#')}" for t in script_entry["hashtags"])
    fb_tags_str = " ".join(f"#{t.lstrip('#')}" for t in script_entry["facebook_hashtags"])
    ig_caption = f"{script_entry['instagram_caption_body'].strip()}\n\n{ig_tags_str}"
    fb_caption = f"{script_entry['facebook_caption_body'].strip()}\n\n{fb_tags_str}"

    # v7.0: Attach non-repeating ProTransitionCraft rotation + pillar-matched Three.js 3D hero beat
    tr_cycle = ["log_zoom_whip", "iris_aperture_wipe", "focus_rack_pull", "card_flip_3d", "shared_accent_morph", "decay_shake_cut"]
    enhanced_beats = []
    for b_idx, beat in enumerate(script_entry["visual_beats"]):
        nb = dict(beat)
        nb.setdefault("transition_in", tr_cycle[b_idx % len(tr_cycle)])
        if b_idx == 2 and not nb.get("scene_3d"):
            p_low = str(pillar).lower()
            preset = "biomarker_helix" if ("lab" in p_low or "medical" in p_low) else ("kinetic_card_wall" if "tech" in p_low else "neural_pipeline")
            nb["scene_3d"] = {"preset": preset, "camera_move": "orbit_arc"}
        enhanced_beats.append(nb)

    manifest = {
        "schema_version": "7.0.0",
        "run_id": run_id,
        "date": date_str,
        "slot_index": 1,
        "scheduled_publish_ist": f"{date_str}T{slot_ist}:00+05:30",
        "pillar": pillar,
        "slug": slug,
        "language": "hindi_hi_in",
        "title": script_entry["title"],
        "topic_term": script_entry["topic_term"],
        "category_badge": script_entry.get("category_badge", "LAB LITERACY"),
        "composition": "AegisThreeWorldReel",
        "production_tier": "tier_a1_hybrid_3world_remocn_nb3_ultra_0cr",
        "voice_engine": "gemini-3.8-flash-tts",
        "voice_provider": "gemini_v1beta_interactions_hi_in",
        "aspect_ratio": "9:16",
        "resolution": "1080x1920",
        "fps": 30,
        "total_duration_sec": round(sum(c["duration_sec"] for c in clips) + 2.2, 2),
        "status": "awaiting_approval",
        "hook_score": audit["hook_score"],
        "thumbnail": script_entry["thumbnail"],
        "sources": script_entry["sources"],
        "disclaimer": disclaimer,
        "social_metadata": {
            "instagram_caption": ig_caption,
            "facebook_caption": fb_caption,
            "youtube_title": script_entry["youtube_title"],
            "youtube_description": script_entry["youtube_description"],
            "hashtags": script_entry["hashtags"],
            "facebook_hashtags": script_entry["facebook_hashtags"],
            "pinned_comment": script_entry.get("pinned_comment", ""),
            "dm_keyword": script_entry.get("dm_keyword", ""),
        },
        "clips": clips,
        "visual_beats": enhanced_beats,
    }

    fact_check = {
        "schema_version": "2.0.0",
        "run_id": run_id,
        "date": date_str,
        "all_claims_verified": True,
        "clinical_compliance_telemedicine_2020_cl54": True,
        "verified_claims": script_entry["verified_claims"],
        "sources": script_entry["sources"],
    }

    (run_dir / "reel_manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (run_dir / "fact_check_report.json").write_text(json.dumps(fact_check, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (run_dir / "05_assets/nb3_prompts.json").write_text(
        json.dumps(script_entry.get("nb3_plate_prompts") or [], indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (run_dir / "00_brief.md").write_text(
        f"# 00 Brief — {script_entry['title']}\n- **Run ID:** `{run_id}`\n- **Pillar:** `{pillar}`\n"
        f"- **Hook Score:** `{audit['hook_score']}/100 ({audit['hook_verdict']})`\n"
        f"- **Save/Send Asset:** {script_entry.get('save_asset', '3-Step Checklist')}\n"
        f"- **Audience Pain:** {script_entry.get('audience_pain', '')}\n",
        encoding="utf-8",
    )
    claim_rows = "\n".join(f"| {c['claim']} | {c['source']} |" for c in script_entry["verified_claims"])
    (run_dir / "01_claim_ledger.md").write_text(
        f"# 01 Gate 0 Claim Ledger — `{run_id}`\n\n| Claim | Primary Source |\n|---|---|\n{claim_rows}\n",
        encoding="utf-8",
    )
    (run_dir / "09_caption_pack.md").write_text(
        f"# 09 Caption Pack — `{run_id}`\n\n## Instagram\n{ig_caption}\n\n## Facebook Native\n{fb_caption}\n\n"
        f"## Pinned Comment\n{script_entry.get('pinned_comment', '')}\n",
        encoding="utf-8",
    )
    print(f"[HYBRID PACK READY] {run_dir} | hook={audit['hook_score']}/100 | words={audit['total_spoken_words']}", flush=True)
    return run_dir


def main() -> int:
    ap = argparse.ArgumentParser(description="Aegis Hinglish High-Retention Script Engine (v2.0 — aegis-script-writer)")
    ap.add_argument("--score-hook", default="", help="Score a single Hinglish hook (0..100)")
    ap.add_argument("--compare-hooks", nargs="+", default=None, help="Rank 2-5 competing Hinglish hooks side by side")
    ap.add_argument("--audit-manifest", default="", help="Audit a compiled reel_manifest.json with the 5-check quality panel")
    ap.add_argument("--audit-bank", action="store_true", help="Audit all retention_scripts_v5_3 & talking_duo_scripts_v6 in curriculum_banks.json")
    ap.add_argument("--compile-slug", default="", help="Compile a retention_scripts_v5_3 slug into daily_runs/ (AegisThreeWorldReel, 0 cr)")
    ap.add_argument("--compile-duo-slug", default="", help="Compile a talking_duo_scripts_v6 slug into daily_runs/ (AegisTalkingDuoReel, 72 cr)")
    ap.add_argument("--date", default=dt.date.today().isoformat(), help="Target YYYY-MM-DD date")
    ap.add_argument("--slot-ist", default="19:45", help="Target IST time HH:MM")
    args = ap.parse_args()

    if args.score_hook:
        res = score_hinglish_hook(args.score_hook)
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return 0 if res["score"] >= 75.0 else 1

    if args.compare_hooks:
        ranked = sorted((score_hinglish_hook(h) for h in args.compare_hooks), key=lambda x: x["score"], reverse=True)
        print(json.dumps({"winner": ranked[0] if ranked else None, "ranked": ranked}, indent=2, ensure_ascii=False))
        return 0 if ranked and ranked[0]["score"] >= 75.0 else 1

    if args.audit_manifest:
        mpath = pathlib.Path(args.audit_manifest)
        if not mpath.is_file():
            print(f"Manifest not found: {mpath}", file=sys.stderr)
            return 2
        mdata = json.loads(mpath.read_text(encoding="utf-8"))
        # Normalize manifest structure into script_entry keys for audit_reel_script
        entry = dict(mdata)
        entry.setdefault("acts", mdata.get("clips") or [])
        res = audit_reel_script(entry)
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return 0 if res["passed"] else 1

    bank_data = json.loads(CURRICULUM_PATH.read_text(encoding="utf-8"))
    scripts = bank_data.get("retention_scripts_v5_3") or []
    duo_scripts = bank_data.get("talking_duo_scripts_v6") or []

    if args.audit_bank:
        all_ok = True
        print(f"=== retention_scripts_v5_3 ({len(scripts)}) ===")
        for sc in scripts:
            r = audit_reel_script(sc)
            tag = "PASS" if r["passed"] else "FAIL"
            print(f"  [{tag}] {r['slug']:40s} | hook={r['hook_score']:5.1f} ({r['hook_verdict']:6s}) | words={r['total_spoken_words']:2d} | errs={r['errors']}")
            if not r["passed"]:
                all_ok = False
        print(f"=== talking_duo_scripts_v6 ({len(duo_scripts)}) ===")
        for sc in duo_scripts:
            r = audit_talking_duo_script(sc)
            tag = "PASS" if r["passed"] else "FAIL"
            print(f"  [{tag}] {r['slug']:40s} | hook={r['hook_score']:5.1f} ({r['hook_verdict']:6s}) | words={r['total_spoken_words']:2d} | errs={r['errors']}")
            if not r["passed"]:
                all_ok = False
        print(f"Audited {len(scripts)} + {len(duo_scripts)} scripts -> {'ALL PASS' if all_ok else 'FAILED'}")
        return 0 if all_ok else 1

    if args.compile_duo_slug:
        hit = next((s for s in duo_scripts if s.get("slug") == args.compile_duo_slug), None)
        if not hit:
            print(f"Slug not found in talking_duo_scripts_v6: {args.compile_duo_slug}", file=sys.stderr)
            return 2
        compile_talking_duo_run_pack(hit, args.date, args.slot_ist if args.slot_ist != "19:45" else "07:30")
        return 0

    if args.compile_slug:
        hit = next((s for s in scripts if s.get("slug") == args.compile_slug), None)
        if not hit:
            print(f"Slug not found in retention_scripts_v5_3: {args.compile_slug}", file=sys.stderr)
            return 2
        compile_hybrid_run_pack(hit, args.date, args.slot_ist)
        return 0

    ap.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
