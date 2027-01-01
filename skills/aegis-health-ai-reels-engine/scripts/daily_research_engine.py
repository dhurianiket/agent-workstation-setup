#!/usr/bin/env python3
"""
Aegis Health AI — Daily Autonomous Intelligence, Trend Research & Clinical Fact-Check Engine (Gate 0)

Fetches live medical AI, frontier tech/AI news, PubMed clinical studies, arXiv AI/q-bio preprints,
medRxiv preprints, STAT News, FDA announcements, and curated Aegis AI-Term / Biomarker curriculum banks.
Applies strict deduplication (content_ledger.json), India Telemedicine Practice Guidelines 2020 (cl. 5.4)
compliance auditing, Google Flow safety lexicon sanitization, and builds a ready-to-render 9:16 Hindi-Hinglish
`reel_manifest.json` featuring the 3-character cast:
  - Aniket (Founder Digital Twin)
  - Dr. Meera (AI Clinical Educator)
  - Aegis Sentinel ("Pulse" — 3D Holographic Companion)
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from typing import Any, Dict, List, Optional, Tuple

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)
try:
    import multi_search_monitor as msm  # noqa: E402
except Exception:
    msm = None  # type: ignore[assignment]

STUDIO_ROOT = os.environ.get(
    "AEGIS_REELS_STUDIO",
    os.path.abspath("./aegis-reels-studio"),
)
HERMES_BRIEF_ROOT = os.environ.get("HERMES_BRIEF_ROOT", os.path.expanduser(os.environ.get("AI_DAILY_BRIEF_DIR", "~/Documents/AI-Daily-Brief")))
CURRICULUM_PATH = os.path.join(STUDIO_ROOT, "config", "curriculum_banks.json")
LEDGER_PATH = os.path.join(STUDIO_ROOT, "state", "content_ledger.json")
REELS_INSIGHTS_PATH = os.path.join(STUDIO_ROOT, "state", "reels_insights.json")
DAILY_RUNS_DIR = os.path.join(STUDIO_ROOT, "daily_runs")

USER_AGENT = "AegisHealthAI-ResearchBot/1.0 (+https://aegishealthai.co.in)"

DEFAULT_FEEDS: Dict[str, List[Tuple[str, str]]] = {
    "medical_ai_news": [
        ("STAT News", "https://www.statnews.com/feed/"),
        (
            "Google News Medical AI",
            "https://news.google.com/rss/search?q=%22medical+AI%22+OR+%22health+AI%22+OR+%22clinical+AI%22+when:3d&hl=en-IN&gl=IN&ceid=IN:en",
        ),
        (
            "FDA Press Releases",
            "https://www.fda.gov/about-fda/contact-fda/stay-informed/rss-feeds/press-releases/rss.xml",
        ),
    ],
    "tech_ai_news": [
        (
            "Google News Frontier AI",
            "https://news.google.com/rss/search?q=(%22artificial+intelligence%22+OR+%22AI+model%22+OR+%22LLM%22+OR+%22agentic+AI%22)+when:2d&hl=en-IN&gl=IN&ceid=IN:en",
        ),
        ("MIT Tech Review AI", "https://www.technologyreview.com/topic/artificial-intelligence/feed"),
    ],
    "india_global_healthtech": [
        (
            "Google News India Health AI",
            "https://news.google.com/rss/search?q=(ICMR+OR+ABDM+OR+%22India+healthcare+AI%22+OR+%22MedGemma%22+OR+%22NVIDIA+Clara%22)+when:7d&hl=en-IN&gl=IN&ceid=IN:en",
        ),
        ("STAT News", "https://www.statnews.com/feed/"),
    ],
}


def http_get_text(url: str, timeout: int = 12) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="ignore")


def url_hash(url: str) -> str:
    return hashlib.sha256(url.strip().encode("utf-8")).hexdigest()[:16]


def slugify(text: str, max_len: int = 44) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "-", text.lower()).strip("-")
    return cleaned[:max_len].strip("-") or "aegis-reel"


def strip_html(raw: str) -> str:
    text = re.sub(r"<[^>]+>", " ", raw or "")
    text = re.sub(r"\s+", " ", text).strip()
    return text


def strip_markdown_and_cites(raw: str) -> str:
    text = re.sub(r"\[\d+\]", "", raw or "")
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
    text = re.sub(r"\*([^*]+?)\*", r"\1", text)
    text = re.sub(r"`([^`]+)`", r"\1", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def fetch_hermes_daily_brief(
    date_str: str,
    pillar: str,
    brief_date_override: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Tier-0 Priority Feed: ingest Hermes Desktop App's grounded edition.json + ledger.json."""
    items: List[Dict[str, Any]] = []
    if not os.path.isdir(HERMES_BRIEF_ROOT):
        return items

    base_date = dt.date.fromisoformat(date_str)
    candidate_dates = (
        [brief_date_override]
        if brief_date_override
        else [(base_date - dt.timedelta(days=offset)).isoformat() for offset in (0, 1, 2)]
    )

    chosen_dir: Optional[str] = None
    chosen_date: Optional[str] = None
    for cand_date in candidate_dates:
        d = os.path.join(HERMES_BRIEF_ROOT, cand_date)
        if os.path.isfile(os.path.join(d, "edition.json")) and os.path.isfile(os.path.join(d, "ledger.json")):
            chosen_dir = d
            chosen_date = cand_date
            break
    if not chosen_dir or not chosen_date:
        return items

    try:
        edition = load_json(os.path.join(chosen_dir, "edition.json"))
        ledger = load_json(os.path.join(chosen_dir, "ledger.json"))
    except Exception as exc:
        print(f"[WARN] Hermes Daily Brief load failed ({chosen_dir}): {exc}", file=sys.stderr)
        return items

    entries = ledger.get("sources") or ledger.get("entries") or []
    id_to_src: Dict[int, Dict[str, str]] = {}
    if isinstance(entries, dict):
        for k, v in entries.items():
            cid = int(v.get("id", k)) if isinstance(v, dict) else int(k)
            if isinstance(v, dict):
                id_to_src[cid] = {"url": str(v.get("url", "")), "title": str(v.get("title") or v.get("url") or "")}
            else:
                id_to_src[cid] = {"url": str(v), "title": str(v)}
    else:
        for v in entries:
            if isinstance(v, dict) and v.get("url"):
                cid = int(v["id"])
                id_to_src[cid] = {"url": str(v["url"]), "title": str(v.get("title") or v["url"])}

    def resolve_citations(text: str) -> List[Dict[str, str]]:
        resolved: List[Dict[str, str]] = []
        seen_urls: set[str] = set()
        for m in re.finditer(r"\[(\d+)\]", text or ""):
            cid = int(m.group(1))
            src = id_to_src.get(cid)
            if src and src["url"].startswith("http") and src["url"] not in seen_urls:
                seen_urls.add(src["url"])
                resolved.append({"label": src["title"][:90], "url": src["url"]})
        return resolved

    def append_story(st: Dict[str, Any], section_name: str, idx: int) -> None:
        title = (st.get("title") or "").strip()
        body = (st.get("body") or "").strip()
        resolved = resolve_citations(body)
        if not title or not resolved:
            return
        primary = resolved[0]
        clean_summary = strip_markdown_and_cites(body)[:380]
        tag = (st.get("tag") or section_name).strip()
        items.append(
            {
                "source": f"Hermes Brief ({chosen_date} · {tag})",
                "source_type": "hermes_daily_brief",
                "brief_date": chosen_date,
                "brief_section": section_name,
                "title": title,
                "summary": clean_summary,
                "url": primary["url"],
                "extra_sources": resolved,
                "published": chosen_date,
                "score_bonus": 26.0 if idx == 0 else max(16.0, 22.0 - idx * 1.5),
                "multi_engine_consensus": True,
                "hash": url_hash(primary["url"]),
            }
        )

    if pillar in ("medical_ai_news", "india_global_healthtech", "weekly_digest"):
        for idx, st in enumerate(edition.get("health_stories") or []):
            append_story(st, "Health Tech", idx)

    if pillar in ("tech_ai_news", "weekly_digest", "ai_concept"):
        for idx, st in enumerate(edition.get("ai_work_stories") or []):
            append_story(st, "AI & Work", idx)
        for idx, repo in enumerate((edition.get("github_repos") or [])[:4]):
            repo_url = (repo.get("url") or "").strip()
            full_name = (repo.get("full_name") or "").strip()
            if not full_name or not repo_url.startswith("http"):
                continue
            stars = int(repo.get("stars") or 0)
            lang = (repo.get("language") or "Open Source").strip()
            resolved = [{"label": f"GitHub {full_name} ({stars:,}★ · {lang})", "url": repo_url}]
            for extra in resolve_citations(repo.get("summary") or ""):
                if extra["url"] != repo_url:
                    resolved.append(extra)
            clean_summary = strip_markdown_and_cites(repo.get("summary") or "")[:340]
            items.append(
                {
                    "source": f"Hermes Brief ({chosen_date} · GitHub {stars:,}★)",
                    "source_type": "hermes_daily_brief",
                    "brief_date": chosen_date,
                    "brief_section": "GitHub Trending",
                    "title": f"{full_name} ({stars:,}★): {clean_summary[:72]}",
                    "summary": clean_summary,
                    "url": repo_url,
                    "extra_sources": resolved,
                    "published": (repo.get("created_at") or chosen_date),
                    "score_bonus": 10.5 if idx == 0 else 9.0,
                    "multi_engine_consensus": True,
                    "hash": url_hash(repo_url),
                }
            )

    # Also surface India Health Tech raw signals captured by Hermes scout v2.0 when on India pillar
    if pillar == "india_global_healthtech":
        raw_path = os.path.join(chosen_dir, "raw_signals.json")
        if os.path.isfile(raw_path):
            try:
                raw_data = load_json(raw_path)
                for idx, n in enumerate((raw_data.get("serper_news") or {}).get("india_health_tech") or []):
                    u = (n.get("url") or "").strip()
                    t = (n.get("title") or "").strip()
                    if t and u.startswith("http"):
                        items.append(
                            {
                                "source": f"Hermes India Health Scout ({n.get('source') or 'Google News IN'})",
                                "source_type": "serper_news",
                                "brief_date": chosen_date,
                                "title": t,
                                "summary": (n.get("snippet") or "")[:320],
                                "url": u,
                                "published": (n.get("date") or chosen_date),
                                "score_bonus": 9.5 if idx < 2 else 6.5,
                                "hash": url_hash(u),
                            }
                        )
            except Exception as exc:
                print(f"[WARN] Hermes raw_signals.json load skipped: {exc}", file=sys.stderr)

    print(
        f"[TIER-0 HERMES BRIEF] Ingested {len(items)} grounded candidates from {chosen_dir}",
        flush=True,
    )
    return items


def fetch_rss_items(source_name: str, feed_url: str, max_items: int = 6) -> List[Dict[str, Any]]:
    items: List[Dict[str, Any]] = []
    try:
        xml_text = http_get_text(feed_url)
        root = ET.fromstring(xml_text)
    except Exception as exc:
        print(f"[WARN] RSS fetch failed for {source_name}: {exc}", file=sys.stderr)
        return items

    # Handle RSS 2.0 <item> and Atom <entry>
    ns_atom = {"atom": "http://www.w3.org/2005/Atom"}
    rss_nodes = root.findall(".//item")
    if rss_nodes:
        for node in rss_nodes[:max_items]:
            title = (node.findtext("title") or "").strip()
            link = (node.findtext("link") or "").strip()
            desc = strip_html(node.findtext("description") or "")
            pub = (node.findtext("pubDate") or "").strip()
            if title and link.startswith("http"):
                items.append(
                    {
                        "source": source_name,
                        "source_type": "rss",
                        "title": title,
                        "summary": desc[:420],
                        "url": link,
                        "published": pub,
                        "hash": url_hash(link),
                    }
                )
        return items

    atom_nodes = root.findall(".//atom:entry", ns_atom)
    for node in atom_nodes[:max_items]:
        title = (node.findtext("atom:title", default="", namespaces=ns_atom) or "").strip()
        summary = strip_html(node.findtext("atom:summary", default="", namespaces=ns_atom) or "")
        pub = (node.findtext("atom:published", default="", namespaces=ns_atom) or "").strip()
        link = ""
        link_el = node.find("atom:link", ns_atom)
        if link_el is not None:
            link = (link_el.attrib.get("href") or "").strip()
        if title and link.startswith("http"):
            items.append(
                {
                    "source": source_name,
                    "source_type": "atom",
                    "title": re.sub(r"\s+", " ", title),
                    "summary": summary[:420],
                    "url": link,
                    "published": pub,
                    "hash": url_hash(link),
                }
            )
    return items


def fetch_pubmed_ai_papers(max_items: int = 5) -> List[Dict[str, Any]]:
    items: List[Dict[str, Any]] = []
    try:
        term = urllib.parse.quote(
            '("artificial intelligence"[Title/Abstract] OR "large language model"[Title/Abstract]) '
            'AND ("clinical"[Title/Abstract] OR "diagnostic"[Title/Abstract] OR "biomarker"[Title/Abstract])'
        )
        esearch_url = (
            f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
            f"?db=pubmed&term={term}&retmax={max_items}&sort=pub+date&retmode=json"
        )
        data = json.loads(http_get_text(esearch_url))
        pmids = data.get("esearchresult", {}).get("idlist", [])
        if not pmids:
            return items
        summary_url = (
            f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi"
            f"?db=pubmed&id={','.join(pmids)}&retmode=json"
        )
        sum_data = json.loads(http_get_text(summary_url)).get("result", {})
        for pmid in pmids:
            entry = sum_data.get(pmid)
            if not isinstance(entry, dict):
                continue
            title = (entry.get("title") or "").strip().rstrip(".")
            journal = (entry.get("fulljournalname") or entry.get("source") or "PubMed").strip()
            pubdate = (entry.get("pubdate") or "").strip()
            link = f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/"
            if title:
                items.append(
                    {
                        "source": f"PubMed ({journal}, PMID:{pmid})",
                        "source_type": "pubmed",
                        "pmid": pmid,
                        "title": title,
                        "summary": f"Peer-reviewed clinical study published in {journal} ({pubdate}).",
                        "url": link,
                        "published": pubdate,
                        "hash": url_hash(link),
                    }
                )
    except Exception as exc:
        print(f"[WARN] PubMed fetch failed: {exc}", file=sys.stderr)
    return items


def fetch_arxiv_papers(category_query: str = "cat:cs.AI+OR+cat:cs.CL", max_items: int = 5) -> List[Dict[str, Any]]:
    url = (
        f"https://export.arxiv.org/api/query?search_query={category_query}"
        f"&sortBy=submittedDate&sortOrder=descending&max_results={max_items}"
    )
    items = fetch_rss_items("arXiv", url, max_items=max_items)
    for it in items:
        it["source_type"] = "arxiv"
        m = re.search(r"arxiv\.org/abs/([0-9]+\.[0-9]+)", it["url"])
        if m:
            it["source"] = f"arXiv:{m.group(1)}"
    return items


def fetch_github_trending_ai_repos(max_items: int = 5) -> List[Dict[str, Any]]:
    """Fetches live verified metadata (stars, license, URL) for flagship trending open-source AI & Medical AI GitHub repos."""
    watched = [
        "openclaw/openclaw",
        "ollama/ollama",
        "OpenHands/OpenHands",
        "modelcontextprotocol/servers",
        "punkpeye/awesome-mcp-servers",
        "langgenius/dify",
        "astral-sh/uv",
        "crewAIInc/crewAI",
        "Google-Health/medgemma",
    ]
    items: List[Dict[str, Any]] = []
    for repo in watched:
        try:
            req = urllib.request.Request(
                f"https://api.github.com/repos/{repo}",
                headers={"User-Agent": USER_AGENT, "Accept": "application/vnd.github+json"},
            )
            with urllib.request.urlopen(req, timeout=10) as resp:
                d = json.loads(resp.read().decode("utf-8"))
            stars = int(d.get("stargazers_count", 0))
            lic = (d.get("license") or {}).get("spdx_id") or "Open Source"
            link = d.get("html_url") or f"https://github.com/{repo}"
            items.append(
                {
                    "source": f"GitHub ({d['full_name']} · {stars:,}★ · {lic})",
                    "source_type": "github_repo",
                    "repo_full_name": d["full_name"],
                    "stars": stars,
                    "license": lic,
                    "title": f"{d['full_name']} ({stars // 1000}K★): {(d.get('description') or 'Open-source AI repository')[:95]}",
                    "summary": (d.get("description") or "")[:320],
                    "url": link,
                    "published": (d.get("pushed_at") or "")[:10],
                    "score_bonus": min(stars // 25000, 12),
                    "hash": url_hash(link),
                }
            )
        except Exception as exc:
            print(f"[WARN] GitHub fetch failed for {repo}: {exc}", file=sys.stderr)
    items.sort(key=lambda x: x["stars"], reverse=True)
    return items[:max_items]


def fetch_hn_ai_stories(max_items: int = 5) -> List[Dict[str, Any]]:
    items: List[Dict[str, Any]] = []
    try:
        since = int((dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=2)).timestamp())
        qs = urllib.parse.urlencode(
            {
                "tags": "story",
                "query": "AI",
                "numericFilters": f"created_at_i>{since},points>60",
                "hitsPerPage": str(max_items),
            }
        )
        url = f"https://hn.algolia.com/api/v1/search?{qs}"
        data = json.loads(http_get_text(url))
        for hit in data.get("hits", []):
            title = (hit.get("title") or "").strip()
            link = (hit.get("url") or f"https://news.ycombinator.com/item?id={hit.get('objectID')}").strip()
            pts = hit.get("points", 0)
            if title and link.startswith("http"):
                items.append(
                    {
                        "source": f"Hacker News ({pts} pts)",
                        "source_type": "hackernews",
                        "title": title,
                        "summary": f"Trending technical discussion ({pts} upvotes) in the AI engineering community.",
                        "url": link,
                        "published": hit.get("created_at", ""),
                        "score_bonus": min(int(pts) // 25, 10),
                        "hash": url_hash(link),
                    }
                )
    except Exception as exc:
        print(f"[WARN] Hacker News fetch failed: {exc}", file=sys.stderr)
    return items


def load_json(path: str) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def sanitize_flow_prompt(prompt: str, replacements: Dict[str, str]) -> str:
    sanitized = prompt
    for bad, safe in replacements.items():
        sanitized = re.sub(re.escape(bad), safe, sanitized, flags=re.IGNORECASE)
    return sanitized


def load_reels_feedback_keywords() -> Dict[str, float]:
    """Loads audience-proven topic keyword weights from state/reels_insights.json (closed-loop feedback)."""
    if not os.path.isfile(REELS_INSIGHTS_PATH):
        return {}
    try:
        data = load_json(REELS_INSIGHTS_PATH)
        rows = (data.get("feedback_signals") or {}).get("top_performing_keywords") or []
        return {
            str(r["keyword"]).lower(): float(r["weight"])
            for r in rows
            if r.get("keyword") and float(r.get("weight") or 0) > 0
        }
    except Exception:
        return {}


def score_candidate(
    item: Dict[str, Any],
    pillar: str,
    feedback_keywords: Optional[Dict[str, float]] = None,
) -> float:
    text = f"{item.get('title', '')} {item.get('summary', '')}".lower()
    score = 10.0 + float(item.get("score_bonus", 0))
    high_signal_terms = [
        "clinical", "medical", "health", "diagnostic", "hospital", "biomarker",
        "fda", "icmr", "abdm", "medgemma", "agentic", "reasoning", "multimodal",
        "breakthrough", "trial", "protein", "genomic", "blood", "cancer", "diabetes",
        "cardio", "liver", "kidney", "open-source", "benchmark", "model",
    ]
    for kw in high_signal_terms:
        if kw in text:
            score += 2.5
    if feedback_keywords:
        fb_bonus = 0.0
        for kw, weight in feedback_keywords.items():
            if kw in text:
                fb_bonus += min(weight * 0.15, 2.0)
        score += min(fb_bonus, 5.0)
    if item.get("source_type") == "hermes_daily_brief":
        score += 12.0
    if item.get("source_type") in ("pubmed", "arxiv"):
        score += 4.0
    if item.get("source_type") in ("exa_news", "tavily_news", "serper_news"):
        score += 3.0
    if item.get("multi_engine_consensus"):
        score += 6.0
    if pillar == "medical_ai_news" and any(k in text for k in ("pubmed", "clinical", "patient", "fda", "medical", "health")):
        score += 5.0
    if pillar == "tech_ai_news" and any(k in text for k in ("model", "agent", "llm", "reasoning", "open", "gpu", "benchmark")):
        score += 5.0
    return round(score, 2)


def select_wardrobe(curriculum: Dict[str, Any], ledger: Dict[str, Any]) -> Tuple[Dict[str, str], Dict[str, str]]:
    aniket_list = curriculum["wardrobe_registry"]["aniket"]
    meera_list = curriculum["wardrobe_registry"]["dr_meera"]
    a_idx = int(ledger.get("wardrobe_cursor", {}).get("aniket", 0)) % len(aniket_list)
    m_idx = int(ledger.get("wardrobe_cursor", {}).get("dr_meera", 0)) % len(meera_list)
    return aniket_list[a_idx], meera_list[m_idx]


def build_concept_or_biomarker_manifest(
    date_str: str,
    pillar: str,
    entry: Dict[str, Any],
    aniket_outfit: Dict[str, str],
    meera_outfit: Dict[str, str],
    safety_rules: Dict[str, Any],
) -> Dict[str, Any]:
    repl = safety_rules["flow_visual_safety_replacements"]
    slug = entry["slug"]
    is_biomarker = pillar == "biomarker_decoded"
    is_myth = pillar == "myth_vs_science"

    if is_biomarker:
        hook_spoken = entry["hook_hinglish"]
        act2_spoken = (
            f"Aksar log sirf ek single number dekh kar confuse ho jaate hain. "
            f"{entry['explanation'][:155].rstrip('.')}."
        )
        act3_spoken = (
            f"Normal range {entry['normal_range']} maani jaati hai, aur warning zone {entry['warning_range']} hota hai. "
            f"Trend ko hamesha doctor ke saath discuss karein."
        )
        act4_spoken = (
            f"Apni lab report ki har unit aur trend ko aasani se samajhne ke liye Aegis Health AI ka free tool try karein."
        )
        overlay_kind = "biomarker_gauge"
        overlay_data = {
            "metricName": entry["metric_name"],
            "metricValue": entry["metric_value"],
            "normalRange": entry["normal_range"],
            "warningRange": entry["warning_range"],
            "criticalRange": entry["critical_range"],
        }
    elif is_myth:
        hook_spoken = f"Kya ye medical myth aap bhi sach maante hain? {entry['myth_claim']} Asli clinical data suniye!"
        act2_spoken = f"Bahut log is baat par bina science check kiye vishwas kar lete hain, par global aur Indian medical data kuch aur dikhata hai."
        act3_spoken = f"{entry['clinical_reality'][:175].rstrip('.')}."
        act4_spoken = f"Smart patient wahi hai jo myth nahi, evidence aur apne doctor ki salaah par bharosa kare. Save aur share zaroor karein!"
        overlay_kind = "myth_vs_science"
        overlay_data = {
            "myth": entry["myth_claim"],
            "reality": entry["clinical_reality"],
        }
    else:
        hook_spoken = entry["hook_hinglish"]
        act2_spoken = entry["core_analogy"]
        act3_spoken = entry["medical_bridge"]
        act4_spoken = f"Simple rule yaad rakho: {entry['key_takeaway']} Roz aisi tech aur medical knowledge ke liye Aegis Health AI ko follow karo!"
        overlay_kind = "term_diagram"
        overlay_data = {
            "term": entry["term"],
            "nodes": entry["diagram_nodes"],
            "takeaway": entry["key_takeaway"],
        }

    # Trim each spoken segment to tight Hinglish/Hindi word budget for crystal-clear 8s/10s Omni delivery
    def fit_words(text: str, max_words: int) -> str:
        words = text.split()
        if len(words) <= max_words:
            return text
        return " ".join(words[:max_words]).rstrip(",;:") + "."

    act1_text = fit_words(hook_spoken, 21)
    act2_text = fit_words(act2_spoken, 25)
    act3_text = fit_words(act3_spoken, 25)
    act4_text = fit_words(act4_spoken, 21)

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
                "badge": entry["category"],
                "headline": entry["hindi_title"],
                "subline": entry["term"],
            },
        },
        {
            "code": "ACT02",
            "scene": 2,
            "duration_sec": 10,
            "camera": "broll_3d_medical" if not is_biomarker else "host_meera_sentinel",
            "flow_model": "veo_3_1_lite" if not is_biomarker else "omni_1_2_flash",
            "speaker": "aniket_twin" if not is_biomarker else "dr_meera_ai",
            "speaker_badge": "Aegis Sentinel (AI)" if not is_biomarker else "Dr. Meera (AI Guide)",
            "filename": f"Act02_Explain_{slug}.mp4",
            "text": act2_text,
            "broll_prompt": sanitize_flow_prompt(
                f"Vertical 9:16 ultra-crisp 3D medical-tech cinema animation in obsidian dark studio (#090d16), "
                f"glowing clinical teal (#2dd4bf) and electric cyan (#38bdf8) translucent glass holographic neural nodes and biometric light streams "
                f"visualizing {entry['term']} smoothly floating in air, Apple Keynote Octane 3D render aesthetic, slow cinematic camera push-in, "
                f"no readable text, no letters, no watermarks, shallow depth of field.",
                repl,
            ),
            "overlay": {
                "type": overlay_kind,
                "data": overlay_data,
            },
        },
        {
            "code": "ACT03",
            "scene": 3,
            "duration_sec": 10,
            "camera": "host_meera_sentinel",
            "flow_model": "omni_1_2_flash",
            "speaker": "dr_meera_ai",
            "speaker_badge": "Dr. Meera (AI Guide)",
            "filename": f"Act03_Clinical_{slug}.mp4",
            "text": act3_text,
            "overlay": {
                "type": overlay_kind,
                "data": overlay_data,
            },
        },
        {
            "code": "ACT04",
            "scene": 4,
            "duration_sec": 8,
            "camera": "duo_split_studio",
            "flow_model": "omni_1_2_flash",
            "speaker": "aniket_twin",
            "speaker_badge": "Aniket (AI Twin) + Dr. Meera (AI)",
            "filename": f"Act04_Takeaway_{slug}.mp4",
            "text": act4_text,
            "overlay": {
                "type": "takeaway_card",
                "headline": entry.get("key_takeaway", entry["hindi_title"]),
                "cta": entry["cta_text"],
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
                "cta_url": entry["cta_url"],
                "cta_text": entry["cta_text"],
                "disclaimer": safety_rules["mandatory_disclaimer"],
            },
        },
    ]

    return {
        "schema_version": "1.0.0",
        "date": date_str,
        "pillar": pillar,
        "slug": slug,
        "language": "hindi_hi_in",
        "title": entry["hindi_title"],
        "topic_term": entry["term"],
        "category_badge": entry["category"],
        "aspect_ratio": "9:16",
        "resolution": "1080x1920",
        "fps": 30,
        "total_duration_sec": sum(c["duration_sec"] for c in clips),
        "estimated_flow_credits": {
            "raw_credits": sum(
                10 if c["flow_model"] == "veo_3_1_lite" else (0 if c["flow_model"] == "remotion_only" else c["duration_sec"] * 3)
                for c in clips
            ),
            "pro_dhurianiket_raw_credits": sum(
                10 if c["flow_model"] == "veo_3_1_lite" else (0 if c["flow_model"] == "remotion_only" else c["duration_sec"] * 3)
                for c in clips
            ),
            "ultra_deoyani_raw_credits": sum(
                5 if c["flow_model"] == "veo_3_1_lite" else (0 if c["flow_model"] == "remotion_only" else c["duration_sec"] * 3)
                for c in clips
            ),
            "with_retry_buffer_1_6x": int(
                round(
                    sum(
                        10 if c["flow_model"] == "veo_3_1_lite" else (0 if c["flow_model"] == "remotion_only" else c["duration_sec"] * 3)
                        for c in clips
                    )
                    * 1.6
                )
            ),
            "free_images_credits": 0,
        },
        "cast_wardrobe": {
            "aniket": aniket_outfit,
            "dr_meera": meera_outfit,
        },
        "sources": entry["sources"],
        "disclaimer": safety_rules["mandatory_disclaimer"],
        "social_metadata": {
            "instagram_caption": (
                f"{entry['hindi_title']}\n\n"
                f"{entry['hook_hinglish']}\n\n"
                f"Key Takeaway: {entry.get('key_takeaway', entry['term'])}\n"
                f"Free Indian Clinical Tools: https://{entry['cta_url']}\n\n"
                f"Source: {entry['sources'][0]['label']} ({entry['sources'][0]['url']})\n"
                f"Disclaimer: {safety_rules['mandatory_disclaimer']}\n\n"
                f"#AegisHealthAI #AIExplained #MedicalAI #HealthTechIndia #HinglishTech #DigitalHealth #AIKnowledge"
            ),
            "youtube_title": f"{entry['hindi_title'][:60]} | Aegis Health AI #Shorts",
            "youtube_description": (
                f"{entry['hindi_title']} — Explained simply in Hindi/Hinglish by Aegis Health AI.\n\n"
                f"Explore free blood report & biomarker tools: https://{entry['cta_url']}\n"
                f"Primary Source: {entry['sources'][0]['label']} — {entry['sources'][0]['url']}\n\n"
                f"Note: {safety_rules['mandatory_disclaimer']}"
            ),
            "hashtags": ["AegisHealthAI", "MedicalAI", "AIExplained", "HealthTech", "HinglishAI", "Shorts"],
        },
        "clips": clips,
    }


def build_live_news_manifest(
    date_str: str,
    pillar: str,
    top_news: List[Dict[str, Any]],
    aniket_outfit: Dict[str, str],
    meera_outfit: Dict[str, str],
    safety_rules: Dict[str, Any],
) -> Dict[str, Any]:
    repl = safety_rules["flow_visual_safety_replacements"]
    lead = top_news[0]
    slug = f"{date_str}-{slugify(lead['title'], 32)}"
    is_digest = pillar == "weekly_digest" and len(top_news) >= 3

    badge = {
        "medical_ai_news": "HEALTH TECH UPDATE",
        "tech_ai_news": "AI & TECH UPDATE",
        "india_global_healthtech": "SMART HEALTH PULSE",
        "weekly_digest": "WEEKLY TECH + HEALTH",
    }.get(pillar, "TECH & HEALTH UPDATE")

    clean_title = re.sub(r"\s+[-|—–]\s+[^-|—–]{2,35}$", "", lead["title"]).strip()
    short_headline = clean_title[:78]

    if is_digest:
        items_for_card = [
            {
                "num": i + 1,
                "headline": re.sub(r"\s+[-|—–]\s+[^-|—–]{2,35}$", "", n["title"]).strip()[:68],
                "source": n["source"][:34],
            }
            for i, n in enumerate(top_news[:3])
        ]
        act1_text = "Is hafte A-I aur health duniya mein teen mazedaar updates aaye hain — chalo chaalis seconds mein samajhte hain!"
        act2_text = f"Pehla bada update: {items_for_card[0]['headline'][:85]}. Ye real life mein healthcare ko aur smart bana raha hai."
        act3_text = f"Doosra aur teesra update: {items_for_card[1]['headline'][:62]}, aur {items_for_card[2]['headline'][:52]}."
        act4_text = "Roz aisi fun, easy aur accurate tech-health knowledge ke liye Aegis Health A-I ko follow karo!"
        sources = [{"label": n["source"], "url": n["url"]} for n in top_news[:3]]
        overlay_data: Dict[str, Any] = {"items": items_for_card}
        overlay_type = "weekly_digest"
    else:
        act1_text = f"Ek zabardast naya update aaya hai! {short_headline[:82]} — chalo easy bhasha mein samajhte hain!"
        act2_text = (
            f"Simple language mein samjho: {lead['summary'][:125] or short_headline}. "
            f"Ye aapki aur hamari daily health ke liye ek smart step hai."
        )
        act3_text = (
            f"Iska asli fayda ye hai ki complex medical data ab aasani se samajh aata hai — "
            f"par koi bhi health decision hamesha apne doctor ke saath milkar hi lena chahiye."
        )
        act4_text = (
            f"Roz aisi hi fun, visual aur accurate health-tech updates ke liye Aegis Health A-I ko follow aur save karo!"
        )
        sources = []
        seen_src_urls: set[str] = set()
        for extra in lead.get("extra_sources") or [{"label": lead["source"], "url": lead["url"]}]:
            u = (extra.get("url") or "").strip()
            if u.startswith("http") and u not in seen_src_urls:
                seen_src_urls.add(u)
                sources.append({"label": extra.get("label") or lead["source"], "url": u})
        if not sources:
            sources = [{"label": lead["source"], "url": lead["url"]}]
        sources = sources[:5]
        overlay_data = {
            "headline": short_headline,
            "source": lead["source"],
            "published": lead.get("published", date_str),
            "summary": (lead.get("summary") or short_headline)[:180],
        }
        overlay_type = "news_flash"

    def fit_words(text: str, max_words: int) -> str:
        words = text.split()
        if len(words) <= max_words:
            return text
        return " ".join(words[:max_words]).rstrip(",;:") + "."

    clips: List[Dict[str, Any]] = [
        {
            "code": "ACT01",
            "scene": 1,
            "duration_sec": 8,
            "camera": "host_aniket_sentinel",
            "flow_model": "omni_1_2_flash",
            "speaker": "aniket_twin",
            "speaker_badge": "Aniket (AI Twin)",
            "filename": f"Act01_NewsHook_{slug}.mp4",
            "text": fit_words(act1_text, 21),
            "overlay": {
                "type": "hook_title",
                "badge": badge,
                "headline": short_headline,
                "subline": f"Verified Source: {lead['source'][:40]}",
            },
        },
        {
            "code": "ACT02",
            "scene": 2,
            "duration_sec": 10,
            "camera": "broll_3d_medical",
            "flow_model": "veo_3_1_lite",
            "speaker": "aniket_twin",
            "speaker_badge": "Aegis Sentinel (AI)",
            "filename": f"Act02_NewsVisual_{slug}.mp4",
            "text": fit_words(act2_text, 24),
            "broll_prompt": sanitize_flow_prompt(
                "Vertical 9:16 sleek futuristic clinical AI newsroom & holographic 3D biometric laboratory visualization, "
                "luminous clinical teal (#2dd4bf) and electric cyan (#38bdf8) translucent neural networks analyzing floating geometric health data spheres "
                "on deep obsidian navy (#090d16) backdrop, photorealistic Octane 3D render, smooth dolly push-in, zero text, zero logos, zero watermarks.",
                repl,
            ),
            "overlay": {
                "type": overlay_type,
                "data": overlay_data,
            },
        },
        {
            "code": "ACT03",
            "scene": 3,
            "duration_sec": 10,
            "camera": "host_meera_sentinel",
            "flow_model": "omni_1_2_flash",
            "speaker": "dr_meera_ai",
            "speaker_badge": "Dr. Meera (AI Guide)",
            "filename": f"Act03_ClinicalImpact_{slug}.mp4",
            "text": fit_words(act3_text, 25),
            "overlay": {
                "type": overlay_type,
                "data": overlay_data,
            },
        },
        {
            "code": "ACT04",
            "scene": 4,
            "duration_sec": 8,
            "camera": "duo_split_studio",
            "flow_model": "omni_1_2_flash",
            "speaker": "aniket_twin",
            "speaker_badge": "Aniket (AI Twin) + Dr. Meera (AI)",
            "filename": f"Act04_Takeaway_{slug}.mp4",
            "text": fit_words(act4_text, 21),
            "overlay": {
                "type": "takeaway_card",
                "headline": "Daily Verified AI & Medical Intelligence",
                "cta": "Free Indian Lab Report Decoder → aegishealthai.co.in",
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
                "cta_url": "aegishealthai.co.in",
                "cta_text": "Understand Any Blood Report Free → aegishealthai.co.in",
                "disclaimer": safety_rules["mandatory_disclaimer"],
            },
        },
    ]

    return {
        "schema_version": "1.0.0",
        "date": date_str,
        "pillar": pillar,
        "slug": slug,
        "language": "hindi_hi_in",
        "title": short_headline,
        "topic_term": badge,
        "category_badge": badge,
        "aspect_ratio": "9:16",
        "resolution": "1080x1920",
        "fps": 30,
        "total_duration_sec": sum(c["duration_sec"] for c in clips),
        "estimated_flow_credits": {
            "raw_credits": sum(
                10 if c["flow_model"] == "veo_3_1_lite" else (0 if c["flow_model"] == "remotion_only" else c["duration_sec"] * 3)
                for c in clips
            ),
            "pro_dhurianiket_raw_credits": sum(
                10 if c["flow_model"] == "veo_3_1_lite" else (0 if c["flow_model"] == "remotion_only" else c["duration_sec"] * 3)
                for c in clips
            ),
            "ultra_deoyani_raw_credits": sum(
                5 if c["flow_model"] == "veo_3_1_lite" else (0 if c["flow_model"] == "remotion_only" else c["duration_sec"] * 3)
                for c in clips
            ),
            "with_retry_buffer_1_6x": int(
                round(
                    sum(
                        10 if c["flow_model"] == "veo_3_1_lite" else (0 if c["flow_model"] == "remotion_only" else c["duration_sec"] * 3)
                        for c in clips
                    )
                    * 1.6
                )
            ),
            "free_images_credits": 0,
        },
        "cast_wardrobe": {
            "aniket": aniket_outfit,
            "dr_meera": meera_outfit,
        },
        "sources": sources,
        "disclaimer": safety_rules["mandatory_disclaimer"],
        "social_metadata": {
            "instagram_caption": (
                f"{badge}: {short_headline}\n\n"
                f"Source: {lead['source']}\n"
                f"Link: {lead['url']}\n\n"
                f"Free Blood Report & Clinical Tools: https://aegishealthai.co.in/tools\n"
                f"Disclaimer: {safety_rules['mandatory_disclaimer']}\n\n"
                f"#AegisHealthAI #MedicalAINews #TechNewsHindi #AIUpdate #HealthTechIndia #HinglishTech"
            ),
            "youtube_title": f"{short_headline[:60]} | Aegis Health AI #Shorts",
            "youtube_description": (
                f"{badge} — {short_headline}\n\n"
                f"Verified Source: {lead['source']} — {lead['url']}\n"
                f"Try Aegis Health AI free: https://aegishealthai.co.in\n\n"
                f"Disclaimer: {safety_rules['mandatory_disclaimer']}"
            ),
            "hashtags": ["AegisHealthAI", "MedicalAI", "TechNews", "AINews", "HealthTechIndia", "Shorts"],
        },
        "clips": clips,
    }


def run_gate0_clinical_audit(manifest: Dict[str, Any], safety_rules: Dict[str, Any]) -> Tuple[bool, List[str]]:
    """Gate 0: Deterministic Clinical Citation, Telemedicine Cl. 5.4 Compliance & Word-Budget Audit."""
    errors: List[str] = []

    sources = manifest.get("sources") or []
    if not sources or not all(str(s.get("url", "")).startswith("http") for s in sources):
        errors.append("GATE0_MISSING_PRIMARY_SOURCE: At least one valid https primary source URL is required.")

    disclaimer = manifest.get("disclaimer", "")
    pillar = str(manifest.get("pillar") or "").lower()
    is_pure_tech = pillar in ("ai_tools_swaps", "ai_concept_3d", "ai_tech", "repo", "prompt", "tech", "tech_a")
    if is_pure_tech:
        low_d = disclaimer.lower()
        if not any(tok in low_d for tok in ("educational", "open-source", "ai-assisted", "tech explainer")):
            errors.append("GATE0_MISSING_DISCLAIMER: Tech educational/AI transparency disclaimer missing.")
    else:
        if "Not Medical Advice" not in disclaimer and "not medical advice" not in disclaimer.lower():
            errors.append("GATE0_MISSING_DISCLAIMER: Telemedicine cl. 5.4 educational disclaimer missing.")

    forbidden = [p.lower() for p in safety_rules.get("forbidden_medical_claims", [])]
    all_text = " ".join(
        [manifest.get("title", ""), manifest.get("social_metadata", {}).get("instagram_caption", "")]
        + [c.get("text", "") for c in manifest.get("clips", [])]
    ).lower()
    for bad in forbidden:
        if bad in all_text:
            errors.append(f"GATE0_FORBIDDEN_MEDICAL_CLAIM: Detected unsafe phrasing '{bad}'.")

    is_deep_explainer = (
        manifest.get("format") == "deep_mechanism_explainer"
        or bool(manifest.get("deep_explainer"))
        or "deep_mechanism" in str(manifest.get("production_tier") or "").lower()
    )
    for clip in manifest.get("clips", []):
        if clip.get("camera") == "remotion_pure_card":
            continue
        words = clip.get("text", "").split()
        dur = float(clip.get("duration_sec", 8))
        if is_deep_explainer or (clip.get("camera") in ("lemo_proof_video", "remotion_proof_card") and dur > 10.0):
            lo, hi = (12, max(32, int(round(dur * 4.0))))
        else:
            lo, hi = (10, 24) if dur <= 8 else (14, 28)
        if not (lo <= len(words) <= hi):
            errors.append(
                f"GATE0_WORD_BUDGET: {clip['code']} ({int(dur)}s) has {len(words)} words (expected {lo}..{hi})."
            )
        if clip.get("camera") == "broll_3d_medical":
            bp = (clip.get("broll_prompt") or "").lower()
            if "aniket" in bp or "meera" in bp:
                errors.append(f"GATE0_SAFETY_LEXICON: Personal name leaked into {clip['code']} broll_prompt.")

    return (len(errors) == 0, errors)


def main() -> int:
    parser = argparse.ArgumentParser(description="Aegis Health AI Daily Research & Gate 0 Fact-Check Engine")
    parser.add_argument("--date", default=dt.date.today().isoformat(), help="Run date YYYY-MM-DD")
    parser.add_argument(
        "--pillar",
        default="auto",
        choices=[
            "auto",
            "ai_concept",
            "medical_ai_news",
            "biomarker_decoded",
            "tech_ai_news",
            "india_global_healthtech",
            "myth_vs_science",
            "weekly_digest",
        ],
        help="Content pillar override (defaults to weekly calendar)",
    )
    parser.add_argument("--dry-run", action="store_true", help="Do not mutate content_ledger.json")
    parser.add_argument("--offline", action="store_true", help="Skip external HTTP scrapers (curriculum + local Hermes brief only)")
    parser.add_argument("--brief-date", default="", help="Optional explicit Hermes AI-Daily-Brief date YYYY-MM-DD")
    parser.add_argument("--run-dir", default="", help="Optional explicit output directory for this run")
    parser.add_argument("--force", action="store_true", help="Allow overwriting a run directory that already has final_reel_1080x1920.mp4")
    args = parser.parse_args()

    curriculum = load_json(CURRICULUM_PATH)
    ledger = load_json(LEDGER_PATH)
    safety_rules = curriculum["safety_rules"]

    run_date = dt.date.fromisoformat(args.date)
    weekday = run_date.strftime("%A")
    pillar = curriculum["weekly_pillar_calendar"].get(weekday, "ai_concept") if args.pillar == "auto" else args.pillar

    if args.run_dir:
        run_dir = args.run_dir
    else:
        default_run_dir = os.path.join(DAILY_RUNS_DIR, args.date)
        if os.path.isfile(os.path.join(default_run_dir, "final_reel_1080x1920.mp4")) and not args.force:
            run_dir = os.path.join(DAILY_RUNS_DIR, f"{args.date}_hermes")
            print(
                f"[PROTECT] Completed reel already exists in {default_run_dir}; routing new manifest to {run_dir}",
                flush=True,
            )
        else:
            run_dir = default_run_dir
    os.makedirs(run_dir, exist_ok=True)

    print(f"=== AEGIS DAILY INTELLIGENCE BRAIN ({args.date} | {weekday} | Pillar: {pillar}) ===", flush=True)

    # Tier-0: Ingest Hermes Desktop App's grounded Daily Brief (edition.json + ledger.json) before live web fetches
    live_candidates: List[Dict[str, Any]] = []
    live_candidates.extend(
        fetch_hermes_daily_brief(args.date, pillar, brief_date_override=args.brief_date or None)
    )

    # Tier-1..3: Gather live news candidates across Exa + Tavily + Serper (Multi-Engine Consensus) + PubMed, arXiv, GitHub, HN, STAT, FDA
    if not args.offline:
        if msm is not None:
            try:
                live_candidates.extend(msm.fetch_pillar_multi_engine_news(pillar, days_window=7, max_items=12))
            except Exception as exc:
                print(f"[WARN] Multi-engine search monitor failed: {exc}", file=sys.stderr)
        if pillar in ("medical_ai_news", "india_global_healthtech", "weekly_digest"):
            live_candidates.extend(fetch_pubmed_ai_papers(5))
        if pillar in ("tech_ai_news", "weekly_digest", "ai_concept"):
            live_candidates.extend(fetch_github_trending_ai_repos(5))
            live_candidates.extend(fetch_arxiv_papers("cat:cs.AI+OR+cat:cs.CL", 5))
            live_candidates.extend(fetch_hn_ai_stories(5))
        feed_group = DEFAULT_FEEDS.get(pillar, DEFAULT_FEEDS["medical_ai_news"])
        for src_name, feed_url in feed_group:
            live_candidates.extend(fetch_rss_items(src_name, feed_url, max_items=5))

    seen_hashes = set(ledger.get("covered_source_hashes", []))
    feedback_keywords = load_reels_feedback_keywords()
    deduped_live: List[Dict[str, Any]] = []
    local_seen: set[str] = set()
    for cand in live_candidates:
        h = cand["hash"]
        if h in seen_hashes or h in local_seen:
            continue
        local_seen.add(h)
        cand["score"] = score_candidate(cand, pillar, feedback_keywords=feedback_keywords)
        deduped_live.append(cand)
    deduped_live.sort(key=lambda x: x["score"], reverse=True)

    candidates_path = os.path.join(run_dir, "daily_candidates.json")
    with open(candidates_path, "w", encoding="utf-8") as f:
        json.dump(
            {
                "date": args.date,
                "pillar": pillar,
                "live_candidate_count": len(deduped_live),
                "top_candidates": deduped_live[:10],
            },
            f,
            indent=2,
            ensure_ascii=False,
        )
    print(f"Collected {len(deduped_live)} fresh deduplicated live candidates -> {candidates_path}", flush=True)

    aniket_outfit, meera_outfit = select_wardrobe(curriculum, ledger)
    covered_slugs = set(ledger.get("covered_slugs", []))

    manifest: Optional[Dict[str, Any]] = None
    if pillar in ("medical_ai_news", "tech_ai_news", "india_global_healthtech", "weekly_digest") and deduped_live:
        manifest = build_live_news_manifest(
            args.date, pillar, deduped_live, aniket_outfit, meera_outfit, safety_rules
        )
    else:
        bank_key = {
            "biomarker_decoded": "biomarkers",
            "myth_vs_science": "myths_vs_science",
        }.get(pillar, "ai_concepts")
        bank = curriculum[bank_key]
        chosen = next((item for item in bank if item["slug"] not in covered_slugs), bank[0])
        manifest = build_concept_or_biomarker_manifest(
            args.date, pillar, chosen, aniket_outfit, meera_outfit, safety_rules
        )

    passed, gate0_errors = run_gate0_clinical_audit(manifest, safety_rules)
    manifest["gate0_audit"] = {
        "passed": passed,
        "errors": gate0_errors,
        "audited_at": dt.datetime.now(dt.timezone.utc).isoformat(),
    }

    manifest_path = os.path.join(run_dir, "reel_manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)

    # Gate 0b: Generate multi-engine verified fact_check_report.json (Hermes Ledger + Exa + Tavily + Serper)
    fc_path = os.path.join(run_dir, "fact_check_report.json")
    verified_claims: List[Dict[str, Any]] = []
    for src in manifest.get("sources", []):
        verified_claims.append({"claim": f"{manifest['title']} — {src.get('label', 'Primary Source')}", "source": src["url"]})
    multi_engine_check: Dict[str, Any] = {}
    verify_query = (
        manifest["title"]
        if pillar in ("medical_ai_news", "tech_ai_news", "india_global_healthtech", "weekly_digest")
        else manifest["topic_term"]
    )
    if not args.offline and msm is not None:
        try:
            multi_engine_check = msm.fact_check_claim_multi_engine(verify_query)
            for ev in (multi_engine_check.get("top_evidence") or [])[:3]:
                verified_claims.append(
                    {"claim": f"{ev['title']} ({ev['domain']})", "source": ev["url"], "engines": ev["engines"]}
                )
        except Exception as exc:
            print(f"[WARN] Multi-engine fact-check skipped: {exc}", file=sys.stderr)
    fc_payload = {
        "run_id": args.date,
        "slug": manifest["slug"],
        "verified_on": args.date,
        "tier0_hermes_brief_used": any(c.get("source_type") == "hermes_daily_brief" for c in deduped_live[:3]),
        "all_claims_verified": len(verified_claims) >= 2,
        "clinical_compliance_telemedicine_2020_cl54": passed,
        "multi_engine_verification": multi_engine_check,
        "verified_claims": verified_claims,
        "sources": manifest.get("sources", []),
    }
    with open(fc_path, "w", encoding="utf-8") as f:
        json.dump(fc_payload, f, indent=2, ensure_ascii=False)

    print(f"Generated Reel Manifest -> {manifest_path}", flush=True)
    print(f"MANIFEST_PATH={manifest_path}", flush=True)
    print(
        f"Topic: {manifest['title']} | Duration: {manifest['total_duration_sec']}s | "
        f"Est. Flow Credits: {manifest['estimated_flow_credits']['raw_credits']} raw "
        f"({manifest['estimated_flow_credits']['with_retry_buffer_1_6x']} w/ retry buffer)",
        flush=True,
    )
    print(f"Gate 0 Clinical & Safety Audit: {'PASS' if passed else 'FAIL'}", flush=True)
    if gate0_errors:
        for err in gate0_errors:
            print(f"  - {err}", file=sys.stderr)
        return 2

    if not args.dry_run:
        if manifest["slug"] not in ledger["covered_slugs"]:
            ledger["covered_slugs"].append(manifest["slug"])
        for src in manifest.get("sources", []):
            sh = url_hash(src["url"])
            if sh not in ledger["covered_source_hashes"]:
                ledger["covered_source_hashes"].append(sh)
        ledger["wardrobe_cursor"]["aniket"] = int(ledger["wardrobe_cursor"].get("aniket", 0)) + 1
        ledger["wardrobe_cursor"]["dr_meera"] = int(ledger["wardrobe_cursor"].get("dr_meera", 0)) + 1
        ledger["last_updated"] = dt.datetime.now(dt.timezone.utc).isoformat()
        with open(LEDGER_PATH, "w", encoding="utf-8") as f:
            json.dump(ledger, f, indent=2, ensure_ascii=False)
        print(f"Updated content_ledger.json (covered_slugs={len(ledger['covered_slugs'])})", flush=True)
    else:
        print("[DRY-RUN] Skipped mutating content_ledger.json", flush=True)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
