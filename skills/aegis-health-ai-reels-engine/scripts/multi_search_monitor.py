#!/usr/bin/env python3
"""
Aegis Health AI — Multi-Engine Real-Time News Monitor & Fact-Verification Stack (v3.1)

Combines:
  1. Exa API (`exa-py`) — Canonical semantic news monitoring, primary-source search, structured output & Monitors API
     (strictly following `build-with-exa` v0.3.0 skill guidance).
  2. Tavily API (`tavily-python`) — Real-time advanced search & full-page URL extraction
     (strictly following `tavily-search` & `tavily.com/agent-setup/SKILL.md`).
  3. Serper API (`google.serper.dev/news` & `/search`) — Real-time Google News & Google Search indexing
     (activates automatically when `SERPER_API_KEY` is configured).
  4. Perplexity Real-Time API (`api.perplexity.ai/chat/completions`) — Live cited Sonar cross-check
     (activates automatically when `PERPLEXITY_API_KEY` is configured).

Security:
  - Reads credentials strictly from environment variables or owner-only `~/.config/aegis-reels/secrets.env` (`0600`).
  - Never prints, logs, or serializes raw API keys.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import datetime as dt
import hashlib
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Optional, Tuple

SECRETS_ENV_PATH = os.path.expanduser("~/.config/aegis-reels/secrets.env")
TAVILY_CLI_CONFIG_PATH = os.path.expanduser("~/.tavily/config.json")

# Canonical Exa `build-with-exa` LLM Tool-Calling Guidance (verbatim per skill specification)
EXA_LLM_SYSTEM_PROMPT_RULE = (
    "Call web_search before answering unless you're certain the answer can't have changed since your training cutoff."
)
EXA_OBJECTIVE_PARAM_DESCRIPTION = (
    "Goal for this search turn; say which documents should rank first, which should be excluded, "
    "and what specific facts or figures to pull from them."
)
EXA_OFFICIAL_SOURCE_PREFIX = "Prefer a specific primary or official answer page. "

PILLAR_NEWS_QUERIES: Dict[str, Tuple[str, str]] = {
    "medical_ai_news": (
        "latest breakthroughs in medical AI, clinical trials, digital health, and FDA-authorized AI tools",
        "Find the most important verified recent medical AI and clinical technology news stories for healthcare literacy reels; prioritize primary announcements, clinical journals, FDA/WHO/ICMR updates, and major medical research labs.",
    ),
    "tech_ai_news": (
        "latest frontier AI model releases, open-source AI agents, and trending developer tools",
        "Find the most noteworthy recent AI model launches, agentic frameworks, and viral open-source AI engineering releases; prioritize official lab blogs, GitHub releases, and reputable technical reporting with exact release dates and specs.",
    ),
    "india_global_healthtech": (
        "latest India digital health, ABDM, ICMR clinical guidelines, and global healthcare AI news",
        "Find verified recent Indian and global digital health policy, ICMR, ABDM, and healthcare AI updates; prioritize official government portals, medical societies, and verified health-tech news.",
    ),
    "ai_concept": (
        "latest practical developments and research explanations in agentic AI, reasoning models, and multimodal AI",
        "Find authoritative primary technical posts, papers, and documentation explaining modern AI architecture concepts clearly with verifiable benchmarks.",
    ),
    "weekly_digest": (
        "top AI and medical technology breakthroughs and open-source launches this week",
        "Surface the highest-signal verified AI and medical technology breakthroughs from the past week across official labs, clinical journals, and major tech reporting.",
    ),
}


def load_local_secrets_env() -> None:
    """Loads workstation .env and owner-only ~/.config/aegis-reels/secrets.env into os.environ without overwriting existing env vars."""
    candidate_paths = [
        os.path.expanduser("~/.agent-workstation/repo/.env"),
        os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".env")),
        SECRETS_ENV_PATH,
    ]
    for env_file in candidate_paths:
        if not os.path.isfile(env_file):
            continue
        try:
            with open(env_file, "r", encoding="utf-8") as fp:
                for raw_line in fp:
                    line = raw_line.strip()
                    if not line or line.startswith("#"):
                        continue
                    if line.startswith("export "):
                        line = line[len("export ") :].strip()
                    if "=" not in line:
                        continue
                    key, val = line.split("=", 1)
                    key = key.strip()
                    val = val.strip().strip('"').strip("'")
                    if key and val and not os.environ.get(key):
                        os.environ[key] = val
        except OSError:
            pass

    # Reuse authenticated Tavily CLI credential if TAVILY_API_KEY env var is unset
    if not os.environ.get("TAVILY_API_KEY") and os.path.isfile(TAVILY_CLI_CONFIG_PATH):
        try:
            with open(TAVILY_CLI_CONFIG_PATH, "r", encoding="utf-8") as fp:
                cfg = json.load(fp)
            k = cfg.get("apiKey") or cfg.get("api_key") or ""
            if isinstance(k, str) and k.strip():
                os.environ["TAVILY_API_KEY"] = k.strip()
        except (OSError, json.JSONDecodeError):
            pass


def normalize_url(url: str) -> str:
    cleaned = (url or "").strip()
    if not cleaned:
        return ""
    parsed = urllib.parse.urlsplit(cleaned)
    query_pairs = [
        (k, v)
        for k, v in urllib.parse.parse_qsl(parsed.query)
        if not k.lower().startswith(("utm_", "ref", "fbclid", "gclid"))
    ]
    clean_path = parsed.path.rstrip("/") or "/"
    return urllib.parse.urlunsplit(
        (parsed.scheme.lower(), parsed.netloc.lower(), clean_path, urllib.parse.urlencode(query_pairs), "")
    )


def url_hash(url: str) -> str:
    return hashlib.sha256(normalize_url(url).encode("utf-8")).hexdigest()[:16]


def get_configured_engines() -> Dict[str, bool]:
    load_local_secrets_env()
    return {
        "exa": bool(os.environ.get("EXA_API_KEY")),
        "tavily": bool(os.environ.get("TAVILY_API_KEY")),
        "serper": bool(os.environ.get("SERPER_API_KEY")),
        "perplexity": bool(os.environ.get("PERPLEXITY_API_KEY")),
    }


def get_exa_llm_tool_config() -> Dict[str, Any]:
    """
    Returns canonical Exa LLM web-search tool configuration & system prompt rule
    per `build-with-exa` v0.3.0 (`Search as an LLM Tool` & `Tell the model when to search`).
    """
    return {
        "system_prompt_instruction": EXA_LLM_SYSTEM_PROMPT_RULE,
        "tool_name": "web_search",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Natural-language web search query capturing retrieval intent.",
                },
                "objective": {
                    "type": "string",
                    "description": EXA_OBJECTIVE_PARAM_DESCRIPTION,
                },
            },
            "required": ["query", "objective"],
        },
    }


# =============================================================================
# 1. EXA API (Canonical `exa-py` Integration per `build-with-exa` v0.3.0)
# =============================================================================
def exa_search_news(
    query: str,
    objective: str,
    days_window: Optional[int] = None,
    official_source_preferred: bool = False,
) -> List[Dict[str, Any]]:
    """
    Runs Exa `/search` using canonical `build-with-exa` request shape:
      - `type="auto"`
      - `contents={"highlights": True}` (bare highlights, never stacked with text/summary)
      - `objective` included because this is one step of a multi-step news/fact-check pipeline
      - `start_published_date` ONLY set when a bounded window (`days_window`) is explicitly requested
      - Prepends `Prefer a specific primary or official answer page.` ONLY for primary/official verification queries
    """
    load_local_secrets_env()
    api_key = os.environ.get("EXA_API_KEY", "").strip()
    if not api_key:
        return []

    from exa_py import Exa  # local import so offline runs without SDK still succeed

    exa = Exa(api_key=api_key)
    final_query = f"{EXA_OFFICIAL_SOURCE_PREFIX}{query}" if official_source_preferred else query

    kwargs: Dict[str, Any] = {
        "type": "auto",
        "contents": {"highlights": True},
        "objective": objective,
    }
    if days_window is not None and days_window > 0:
        cutoff = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days_window)).strftime("%Y-%m-%dT00:00:00.000Z")
        kwargs["start_published_date"] = cutoff

    resp = exa.search(final_query, **kwargs)
    items: List[Dict[str, Any]] = []
    for r in getattr(resp, "results", []) or []:
        link = getattr(r, "url", "") or ""
        title = (getattr(r, "title", "") or "").strip()
        highlights = getattr(r, "highlights", None) or []
        summary = " ".join(str(h).strip() for h in highlights if h)[:480]
        pub = str(getattr(r, "published_date", "") or "")
        if title and link.startswith("http"):
            items.append(
                {
                    "engine": "exa",
                    "source": f"Exa ({urllib.parse.urlsplit(link).netloc})",
                    "source_type": "exa_news",
                    "title": title,
                    "summary": summary,
                    "url": link,
                    "published": pub[:10] if pub else "",
                    "hash": url_hash(link),
                }
            )
    return items


def exa_structured_news_extract(
    query: str,
    objective: str,
    days_window: Optional[int] = None,
) -> Dict[str, Any]:
    """
    Canonical Exa structured extraction for news monitoring using separate `query`,
    `system_prompt` (keep/drop verification rules), compact `output_schema`, and `contents={"highlights": True}`.
    """
    load_local_secrets_env()
    api_key = os.environ.get("EXA_API_KEY", "").strip()
    if not api_key:
        return {"stories": [], "grounding": []}

    from exa_py import Exa

    exa = Exa(api_key=api_key)
    kwargs: Dict[str, Any] = {
        "type": "auto",
        "contents": {"highlights": True},
        "objective": objective,
        "system_prompt": (
            "Include only concrete, verifiable news developments with a clear source URL and factual summary. "
            "Omit undated speculation or unverified rumors; never guess metrics or release dates."
        ),
        "output_schema": {
            "type": "object",
            "properties": {
                "stories": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "headline": {"type": "string"},
                            "url": {"type": "string"},
                            "verified_fact": {"type": "string"},
                            "published_date": {"type": "string"},
                        },
                        "required": ["headline", "url", "verified_fact"],
                    },
                }
            },
            "required": ["stories"],
        },
    }
    if days_window is not None and days_window > 0:
        cutoff = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days_window)).strftime("%Y-%m-%dT00:00:00.000Z")
        kwargs["start_published_date"] = cutoff

    resp = exa.search(query, **kwargs)
    output_obj = getattr(resp, "output", None)
    content = getattr(output_obj, "content", None) if output_obj else None
    grounding = getattr(output_obj, "grounding", None) if output_obj else None
    if isinstance(content, str):
        try:
            content = json.loads(content)
        except json.JSONDecodeError:
            content = {"raw": content}
    return {
        "content": content or {"stories": []},
        "grounding": grounding or [],
        "result_count": len(getattr(resp, "results", []) or []),
    }


def exa_create_news_monitor(
    name: str,
    query: str,
    webhook_url: str,
    period: str = "1d",
) -> Dict[str, Any]:
    """
    Creates a recurring Exa Monitor via `exa.monitors.create(params=...)` (camelCase payload per `references/monitors.md`).
    IMPORTANT: Persist `webhook_secret` immediately — Exa returns it only once on creation.
    """
    load_local_secrets_env()
    api_key = os.environ.get("EXA_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("EXA_API_KEY is not configured.")
    from exa_py import Exa

    exa = Exa(api_key=api_key)
    monitor = exa.monitors.create(
        params={
            "name": name,
            "search": {"query": query},
            "trigger": {"type": "interval", "period": period},
            "webhook": {"url": webhook_url},
        }
    )
    return {
        "id": getattr(monitor, "id", None),
        "status": getattr(monitor, "status", None),
        "webhook_secret_received": bool(getattr(monitor, "webhook_secret", None)),
    }


# =============================================================================
# 2. TAVILY API (Canonical `tavily-python` per `tavily-search` Skill)
# =============================================================================
def tavily_search_news(
    query: str,
    topic: str = "news",
    days_window: Optional[int] = 7,
    max_results: int = 10,
) -> List[Dict[str, Any]]:
    """
    Runs Tavily `search` with `search_depth="advanced"` and `max_results=10`
    per `tavily-search` SKILL.md best practices.
    """
    load_local_secrets_env()
    api_key = os.environ.get("TAVILY_API_KEY", "").strip()
    if not api_key:
        return []

    from tavily import TavilyClient

    client = TavilyClient(api_key=api_key)
    kwargs: Dict[str, Any] = {
        "query": query,
        "search_depth": "advanced",
        "topic": topic,
        "max_results": max_results,
    }
    if days_window is not None and days_window > 0:
        if days_window <= 1:
            kwargs["time_range"] = "day"
        elif days_window <= 7:
            kwargs["time_range"] = "week"
        elif days_window <= 31:
            kwargs["time_range"] = "month"

    resp = client.search(**kwargs, timeout=25)
    items: List[Dict[str, Any]] = []
    for r in resp.get("results", []) or []:
        link = (r.get("url") or "").strip()
        title = (r.get("title") or "").strip()
        summary = (r.get("content") or "").strip()[:480]
        pub = str(r.get("published_date") or "")
        if title and link.startswith("http"):
            items.append(
                {
                    "engine": "tavily",
                    "source": f"Tavily ({urllib.parse.urlsplit(link).netloc})",
                    "source_type": "tavily_news",
                    "title": title,
                    "summary": summary,
                    "url": link,
                    "published": pub[:10] if pub else "",
                    "hash": url_hash(link),
                }
            )
    return items


def tavily_extract_urls(urls: List[str]) -> List[Dict[str, Any]]:
    """Extracts full markdown page text for up to 20 URLs via Tavily Extract."""
    load_local_secrets_env()
    api_key = os.environ.get("TAVILY_API_KEY", "").strip()
    if not api_key or not urls:
        return []

    from tavily import TavilyClient

    client = TavilyClient(api_key=api_key)
    resp = client.extract(urls=urls[:20])
    return resp.get("results", []) or []


# =============================================================================
# 3. SERPER GOOGLE NEWS & SEARCH API (`google.serper.dev`)
# =============================================================================
def serper_search_news(
    query: str,
    mode: str = "news",
    days_window: Optional[int] = 7,
    gl: str = "in",
    num: int = 10,
) -> List[Dict[str, Any]]:
    """
    Real-time Google News / Google Search via Serper (`https://google.serper.dev/news` or `/search`).
    Gracefully returns [] if `SERPER_API_KEY` is not yet configured.
    """
    load_local_secrets_env()
    api_key = os.environ.get("SERPER_API_KEY", "").strip()
    if not api_key:
        return []

    endpoint = "https://google.serper.dev/news" if mode == "news" else "https://google.serper.dev/search"
    payload: Dict[str, Any] = {"q": query, "gl": gl, "num": num}
    if days_window is not None and days_window > 0:
        if days_window <= 1:
            payload["tbs"] = "qdr:d"
        elif days_window <= 7:
            payload["tbs"] = "qdr:w"
        elif days_window <= 31:
            payload["tbs"] = "qdr:m"

    req = urllib.request.Request(
        endpoint,
        data=json.dumps(payload).encode("utf-8"),
        headers={"X-API-KEY": api_key, "Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    raw_list = data.get("news", []) if mode == "news" else data.get("organic", [])
    items: List[Dict[str, Any]] = []
    for r in raw_list or []:
        link = (r.get("link") or "").strip()
        title = (r.get("title") or "").strip()
        snippet = (r.get("snippet") or "").strip()[:480]
        pub = str(r.get("date") or "")
        src = (r.get("source") or urllib.parse.urlsplit(link).netloc).strip()
        if title and link.startswith("http"):
            items.append(
                {
                    "engine": "serper",
                    "source": f"Serper ({src})",
                    "source_type": "serper_news",
                    "title": title,
                    "summary": snippet,
                    "url": link,
                    "published": pub,
                    "hash": url_hash(link),
                }
            )
    return items


# =============================================================================
# 4. PERPLEXITY REAL-TIME SONAR VERIFICATION (`api.perplexity.ai`)
# =============================================================================
def perplexity_realtime_verify(query: str) -> Dict[str, Any]:
    """
    Optional live Perplexity Sonar citation check when `PERPLEXITY_API_KEY` is configured.
    Returns synthesized answer + primary citation URLs.
    """
    load_local_secrets_env()
    api_key = os.environ.get("PERPLEXITY_API_KEY", "").strip()
    if not api_key:
        return {"enabled": False, "answer": "", "citations": []}

    payload = {
        "model": "sonar",
        "messages": [
            {
                "role": "system",
                "content": "Return concise, strictly fact-checked bullet points with exact dates, numbers, and official primary sources.",
            },
            {"role": "user", "content": query},
        ],
    }
    req = urllib.request.Request(
        "https://api.perplexity.ai/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=25) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    answer = ((data.get("choices") or [{}])[0].get("message") or {}).get("content", "")
    citations = data.get("citations") or []
    return {"enabled": True, "answer": answer, "citations": citations}


# =============================================================================
# 5. UNIFIED MULTI-ENGINE CONSENSUS MONITOR & GATE 0B FACT-CHECKER
# =============================================================================
def _domain_of(url: str) -> str:
    return urllib.parse.urlsplit(url).netloc.lower().removeprefix("www.")


def monitor_news_consensus(
    query: str,
    objective: str,
    days_window: Optional[int] = 7,
    official_source_preferred: bool = False,
) -> Dict[str, Any]:
    """
    Runs Exa + Tavily + Serper in parallel, deduplicates by normalized URL,
    and flags stories corroborated across multiple independent search engines or domains.
    """
    configured = get_configured_engines()
    engine_results: Dict[str, List[Dict[str, Any]]] = {}
    engine_errors: Dict[str, str] = {}

    tasks: Dict[str, Any] = {}
    pool = concurrent.futures.ThreadPoolExecutor(max_workers=4)
    try:
        if configured["exa"]:
            tasks["exa"] = pool.submit(
                exa_search_news, query, objective, days_window, official_source_preferred
            )
        if configured["tavily"]:
            tasks["tavily"] = pool.submit(
                tavily_search_news,
                query,
                "general" if official_source_preferred else "news",
                days_window,
                10,
            )
        if configured["serper"]:
            tasks["serper"] = pool.submit(
                serper_search_news,
                query,
                "search" if official_source_preferred else "news",
                days_window,
                "in",
                10,
            )

        for name, fut in tasks.items():
            try:
                engine_results[name] = fut.result(timeout=25)
            except Exception as exc:
                engine_errors[name] = f"{type(exc).__name__}: {exc}"
                engine_results[name] = []
    finally:
        pool.shutdown(wait=False, cancel_futures=True)

    merged_by_hash: Dict[str, Dict[str, Any]] = {}
    for eng_name, items in engine_results.items():
        for it in items:
            h = it["hash"]
            if h not in merged_by_hash:
                entry = dict(it)
                entry["corroborating_engines"] = [eng_name]
                entry["domain"] = _domain_of(it["url"])
                merged_by_hash[h] = entry
            else:
                existing = merged_by_hash[h]
                if eng_name not in existing["corroborating_engines"]:
                    existing["corroborating_engines"].append(eng_name)
                if len(it.get("summary", "")) > len(existing.get("summary", "")):
                    existing["summary"] = it["summary"]

    merged = list(merged_by_hash.values())
    for m in merged:
        eng_count = len(m["corroborating_engines"])
        m["multi_engine_consensus"] = eng_count >= 2
        m["score_bonus"] = (eng_count * 4) + (3 if m["published"] else 0)

    merged.sort(key=lambda x: (len(x["corroborating_engines"]), len(x.get("summary", ""))), reverse=True)
    unique_domains = sorted({m["domain"] for m in merged if m.get("domain")})

    return {
        "query": query,
        "checked_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "configured_engines": configured,
        "engine_counts": {k: len(v) for k, v in engine_results.items()},
        "engine_errors": engine_errors,
        "unique_domains_count": len(unique_domains),
        "merged_count": len(merged),
        "items": merged,
    }


def fact_check_claim_multi_engine(claim: str, days_window: Optional[int] = None) -> Dict[str, Any]:
    """
    Verifies a factual/clinical/tech claim across Exa (official-source preferred) + Tavily (advanced)
    + Serper (+ Perplexity Sonar when configured), enforcing the `>= 2 independent sources` rule.
    """
    objective = (
        f"Verify the exact accuracy, dates, numbers, and official primary sources for this claim: {claim}. "
        "Prioritize official documentation, peer-reviewed studies, regulator pages, and primary GitHub/company releases; "
        "flag any contradictions."
    )
    consensus = monitor_news_consensus(
        query=claim,
        objective=objective,
        days_window=days_window,
        official_source_preferred=True,
    )
    pplx = perplexity_realtime_verify(claim)
    evidence = [
        {
            "title": it["title"],
            "url": it["url"],
            "domain": it["domain"],
            "published": it["published"],
            "engines": it["corroborating_engines"],
            "excerpt": it["summary"][:300],
        }
        for it in consensus["items"][:8]
    ]
    independent_domains = {e["domain"] for e in evidence}
    return {
        "claim": claim,
        "verified_on_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "independent_source_domains": len(independent_domains),
        "meets_two_source_rule": len(independent_domains) >= 2,
        "engine_counts": consensus["engine_counts"],
        "engine_errors": consensus["engine_errors"],
        "perplexity_realtime": pplx if pplx.get("enabled") else {"enabled": False},
        "top_evidence": evidence,
    }


def fetch_pillar_multi_engine_news(pillar: str, days_window: int = 7, max_items: int = 12) -> List[Dict[str, Any]]:
    """Helper called directly by `daily_research_engine.py` to inject live Exa+Tavily+Serper stories."""
    query, objective = PILLAR_NEWS_QUERIES.get(pillar, PILLAR_NEWS_QUERIES["medical_ai_news"])
    report = monitor_news_consensus(
        query=query,
        objective=objective,
        days_window=days_window,
        official_source_preferred=(pillar == "india_global_healthtech"),
    )
    return report["items"][:max_items]


def main() -> int:
    parser = argparse.ArgumentParser(description="Aegis Health AI Multi-Engine News Monitor & Fact-Checker (v3.1)")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("status", help="Show configured search engines (never prints secret values)")

    p_news = sub.add_parser("news", help="Run multi-engine news monitoring across Exa + Tavily + Serper")
    p_news.add_argument("--pillar", default="medical_ai_news", choices=list(PILLAR_NEWS_QUERIES.keys()))
    p_news.add_argument("--query", default="", help="Optional custom query override")
    p_news.add_argument("--days", type=int, default=7, help="Bounded published-date window in days (0 = unbounded)")
    p_news.add_argument("--structured", action="store_true", help="Also run Exa structured schema extraction")
    p_news.add_argument("--out", default="", help="Optional JSON output file path")

    p_verify = sub.add_parser("verify", help="Cross-verify a claim across Exa + Tavily + Serper + Perplexity")
    p_verify.add_argument("--claim", required=True, help="Factual claim to verify")
    p_verify.add_argument("--out", default="", help="Optional JSON output file path")

    args = parser.parse_args()

    if args.cmd == "status":
        status = {
            "configured_engines": get_configured_engines(),
            "secrets_file": SECRETS_ENV_PATH,
            "secrets_file_exists": os.path.isfile(SECRETS_ENV_PATH),
            "llm_tool_config": get_exa_llm_tool_config(),
        }
        print(json.dumps(status, indent=2))
        return 0

    if args.cmd == "news":
        default_q, default_obj = PILLAR_NEWS_QUERIES[args.pillar]
        q = args.query.strip() or default_q
        days = args.days if args.days > 0 else None
        report = monitor_news_consensus(query=q, objective=default_obj, days_window=days)
        if args.structured and report["configured_engines"].get("exa"):
            report["exa_structured"] = exa_structured_news_extract(q, default_obj, days_window=days)
        if args.out:
            with open(args.out, "w", encoding="utf-8") as fp:
                json.dump(report, fp, indent=2, ensure_ascii=False)
            print(f"Saved multi-engine news report -> {args.out}")
        else:
            print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0

    if args.cmd == "verify":
        report = fact_check_claim_multi_engine(args.claim)
        if args.out:
            with open(args.out, "w", encoding="utf-8") as fp:
                json.dump(report, fp, indent=2, ensure_ascii=False)
            print(f"Saved fact-check report -> {args.out}")
        else:
            print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
