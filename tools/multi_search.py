#!/usr/bin/env python3
"""
tools/multi_search.py
Antigravity Autonomous Workstation — First-Class Multi-Engine Web Search & Gate 0b Fact-Checker (v4.3).

Unifies five live verification engines with zero-dependency HTTPS fallbacks:
  1. Exa API (`exa-py` or HTTPS `api.exa.ai/search`) — canonical `build-with-exa` v0.3.0
     (`type="auto"`, `contents={"highlights": True}`, `objective`, optional bounded `start_published_date`)
  2. Tavily API (`tavily-python` or HTTPS `api.tavily.com/search` & `/extract`) — `search_depth="advanced"`
  3. Serper Google News & Search (`https://google.serper.dev/news` & `/search`)
  4. Perplexity Sonar (`https://api.perplexity.ai/chat/completions`, optional when `PERPLEXITY_API_KEY` is set)
  5. GitHub REST API (`https://api.github.com/repos/<owner>/<repo>`) — live repo star/license/activity verification

Security:
  - Loads credentials exclusively from `os.environ`, local git-ignored workstation `.env`,
    `~/.config/aegis-reels/secrets.env` (`0600`), and `~/.tavily/config.json`.
  - Never prints, logs, or returns raw API keys.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import datetime as dt
import hashlib
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional

TOOLS_DIR = Path(__file__).resolve().parent
REPO_ROOT = TOOLS_DIR.parent
AEGIS_SECRETS_ENV = Path.home() / ".config" / "aegis-reels" / "secrets.env"
TAVILY_CLI_CONFIG = Path.home() / ".tavily" / "config.json"

SEARCH_KEY_NAMES = (
    "EXA_API_KEY",
    "TAVILY_API_KEY",
    "SERPER_API_KEY",
    "PERPLEXITY_API_KEY",
)

EXA_OFFICIAL_SOURCE_PREFIX = "Prefer a specific primary or official answer page. "
EXA_LLM_SYSTEM_PROMPT_RULE = (
    "Call web_search before answering unless you're certain the answer can't have changed since your training cutoff."
)
EXA_OBJECTIVE_PARAM_DESCRIPTION = (
    "Goal for this search turn; say which documents should rank first, which should be excluded, "
    "and what specific facts or figures to pull from them."
)


def _load_key_file(path: Path, allowed_keys: tuple[str, ...], override: bool = False) -> None:
    if not path.is_file():
        return
    try:
        for raw_line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("export "):
                line = line[len("export "):].strip()
            if "=" not in line:
                continue
            k, v = line.split("=", 1)
            k = k.strip()
            v = v.strip().strip('"').strip("'")
            if k in allowed_keys and v:
                if override or not os.environ.get(k):
                    os.environ[k] = v
    except OSError:
        return


def load_search_credentials(force_reload: bool = False) -> Dict[str, bool]:
    """Loads search engine credentials from workstation .env, ~/.config/aegis-reels/secrets.env, and ~/.tavily/config.json."""
    candidate_env_files = [
        Path.home() / ".agent-workstation" / "repo" / ".env",
        REPO_ROOT / ".env",
        Path.cwd() / ".env",
        AEGIS_SECRETS_ENV,
    ]
    seen: set[str] = set()
    for env_path in candidate_env_files:
        try:
            key = str(env_path.resolve())
        except OSError:
            key = str(env_path)
        if key in seen:
            continue
        seen.add(key)
        _load_key_file(env_path, SEARCH_KEY_NAMES, override=force_reload and env_path != AEGIS_SECRETS_ENV)

    if not os.environ.get("TAVILY_API_KEY") and TAVILY_CLI_CONFIG.is_file():
        try:
            cfg = json.loads(TAVILY_CLI_CONFIG.read_text(encoding="utf-8", errors="replace"))
            api_key = cfg.get("apiKey") or cfg.get("api_key") or ""
            if isinstance(api_key, str) and api_key.strip():
                os.environ["TAVILY_API_KEY"] = api_key.strip()
        except (OSError, json.JSONDecodeError):
            pass

    return {
        "exa": bool(os.environ.get("EXA_API_KEY", "").strip()),
        "tavily": bool(os.environ.get("TAVILY_API_KEY", "").strip()),
        "serper": bool(os.environ.get("SERPER_API_KEY", "").strip()),
        "perplexity": bool(os.environ.get("PERPLEXITY_API_KEY", "").strip()),
    }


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


def _domain_of(url: str) -> str:
    return urllib.parse.urlsplit(url).netloc.lower().removeprefix("www.")


_HTTP_SESSION: Any = None
_HTTP_SESSION_LOCK = __import__("threading").Lock()


def _get_http_session() -> Any:
    """Returns a lazily initialized pooled requests.Session for HTTP Keep-Alive socket reuse."""
    global _HTTP_SESSION
    if _HTTP_SESSION is not None:
        return _HTTP_SESSION
    with _HTTP_SESSION_LOCK:
        if _HTTP_SESSION is None:
            try:
                import requests
                from requests.adapters import HTTPAdapter

                sess = requests.Session()
                adapter = HTTPAdapter(pool_connections=16, pool_maxsize=32)
                sess.mount("https://", adapter)
                sess.mount("http://", adapter)
                _HTTP_SESSION = sess
            except ImportError:
                _HTTP_SESSION = False
    return _HTTP_SESSION


def _http_post_json(url: str, payload: Dict[str, Any], headers: Dict[str, str], timeout: int = 20) -> Dict[str, Any]:
    req_headers = {"Content-Type": "application/json", "User-Agent": "Antigravity-Workstation/4.4"}
    req_headers.update(headers)
    sess = _get_http_session()
    if sess:
        resp = sess.post(url, json=payload, headers=req_headers, timeout=timeout)
        resp.raise_for_status()
        return resp.json()
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers=req_headers,
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", errors="replace"))


def exa_search(
    query: str,
    objective: str = "",
    days_window: Optional[int] = None,
    official_source_preferred: bool = False,
    num_results: int = 10,
) -> List[Dict[str, Any]]:
    """
    Canonical `build-with-exa` v0.3.0 search:
      - `type="auto"`, `contents={"highlights": True}`
      - `objective` passed when provided
      - `start_published_date` only when a bounded `days_window` (> 0) is requested
      - Prepends official-source hint only when `official_source_preferred=True`
    Uses `exa_py` when installed with automatic HTTPS REST fallback (`api.exa.ai/search`).
    """
    load_search_credentials()
    api_key = os.environ.get("EXA_API_KEY", "").strip()
    if not api_key:
        return []

    final_query = f"{EXA_OFFICIAL_SOURCE_PREFIX}{query}" if official_source_preferred else query
    cutoff: Optional[str] = None
    if days_window is not None and days_window > 0:
        cutoff = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days_window)).strftime(
            "%Y-%m-%dT00:00:00.000Z"
        )

    raw_results: List[Dict[str, Any]] = []
    try:
        from exa_py import Exa

        exa = Exa(api_key=api_key)
        kwargs: Dict[str, Any] = {
            "type": "auto",
            "contents": {"highlights": True},
            "num_results": num_results,
        }
        if objective.strip():
            kwargs["objective"] = objective.strip()
        if cutoff:
            kwargs["start_published_date"] = cutoff

        resp = exa.search(final_query, **kwargs)
        for r in getattr(resp, "results", []) or []:
            highlights = getattr(r, "highlights", None) or []
            raw_results.append({
                "url": getattr(r, "url", "") or "",
                "title": (getattr(r, "title", "") or "").strip(),
                "summary": " ".join(str(h).strip() for h in highlights if h)[:480],
                "published": str(getattr(r, "published_date", "") or "")[:10],
            })
    except ImportError:
        payload: Dict[str, Any] = {
            "query": final_query,
            "type": "auto",
            "numResults": num_results,
            "contents": {"highlights": True},
        }
        if objective.strip():
            payload["objective"] = objective.strip()
        if cutoff:
            payload["startPublishedDate"] = cutoff
        data = _http_post_json("https://api.exa.ai/search", payload, {"x-api-key": api_key}, timeout=25)
        for r in data.get("results", []) or []:
            highlights = r.get("highlights") or []
            raw_results.append({
                "url": (r.get("url") or "").strip(),
                "title": (r.get("title") or "").strip(),
                "summary": " ".join(str(h).strip() for h in highlights if h)[:480],
                "published": str(r.get("publishedDate") or r.get("published_date") or "")[:10],
            })

    items: List[Dict[str, Any]] = []
    for r in raw_results:
        link = r["url"]
        if r["title"] and link.startswith("http"):
            items.append({
                "engine": "exa",
                "source": f"Exa ({_domain_of(link)})",
                "title": r["title"],
                "summary": r["summary"],
                "url": link,
                "published": r["published"],
                "hash": url_hash(link),
            })
    return items


def tavily_search(
    query: str,
    topic: str = "news",
    days_window: Optional[int] = 7,
    max_results: int = 10,
) -> List[Dict[str, Any]]:
    """
    Canonical `tavily-search` (`search_depth="advanced"`).
    Uses `tavily-python` when installed with automatic HTTPS REST fallback (`api.tavily.com/search`).
    """
    load_search_credentials()
    api_key = os.environ.get("TAVILY_API_KEY", "").strip()
    if not api_key:
        return []

    time_range: Optional[str] = None
    if days_window is not None and days_window > 0:
        if days_window <= 1:
            time_range = "day"
        elif days_window <= 7:
            time_range = "week"
        elif days_window <= 31:
            time_range = "month"

    raw_list: List[Dict[str, Any]] = []
    try:
        from tavily import TavilyClient

        client = TavilyClient(api_key=api_key)
        kwargs: Dict[str, Any] = {
            "query": query,
            "search_depth": "advanced",
            "topic": topic,
            "max_results": max_results,
        }
        if time_range:
            kwargs["time_range"] = time_range
        resp = client.search(**kwargs, timeout=25)
        raw_list = resp.get("results", []) or []
    except ImportError:
        payload: Dict[str, Any] = {
            "query": query,
            "search_depth": "advanced",
            "topic": topic,
            "max_results": max_results,
        }
        if time_range:
            payload["time_range"] = time_range
        data = _http_post_json(
            "https://api.tavily.com/search",
            payload,
            {"Authorization": f"Bearer {api_key}"},
            timeout=25,
        )
        raw_list = data.get("results", []) or []

    items: List[Dict[str, Any]] = []
    for r in raw_list:
        link = (r.get("url") or "").strip()
        title = (r.get("title") or "").strip()
        summary = (r.get("content") or "").strip()[:480]
        pub = str(r.get("published_date") or "")[:10]
        if title and link.startswith("http"):
            items.append({
                "engine": "tavily",
                "source": f"Tavily ({_domain_of(link)})",
                "title": title,
                "summary": summary,
                "url": link,
                "published": pub,
                "hash": url_hash(link),
            })
    return items


def tavily_extract(urls: List[str]) -> List[Dict[str, Any]]:
    """Extracts clean markdown text for up to 20 URLs via Tavily Extract (SDK or HTTPS fallback)."""
    load_search_credentials()
    api_key = os.environ.get("TAVILY_API_KEY", "").strip()
    clean_urls = [u.strip() for u in urls if u.strip().startswith("http")][:20]
    if not api_key or not clean_urls:
        return []

    try:
        from tavily import TavilyClient

        client = TavilyClient(api_key=api_key)
        resp = client.extract(urls=clean_urls)
        return resp.get("results", []) or []
    except ImportError:
        data = _http_post_json(
            "https://api.tavily.com/extract",
            {"urls": clean_urls},
            {"Authorization": f"Bearer {api_key}"},
            timeout=25,
        )
        return data.get("results", []) or []


def serper_search(
    query: str,
    mode: str = "news",
    days_window: Optional[int] = 7,
    gl: str = "in",
    num: int = 10,
) -> List[Dict[str, Any]]:
    """Real-time Google News or Google Web Search via Serper (`google.serper.dev`)."""
    load_search_credentials()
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

    data = _http_post_json(endpoint, payload, {"X-API-KEY": api_key}, timeout=15)
    raw_list = data.get("news", []) if mode == "news" else data.get("organic", [])
    items: List[Dict[str, Any]] = []
    for r in raw_list or []:
        link = (r.get("link") or "").strip()
        title = (r.get("title") or "").strip()
        snippet = (r.get("snippet") or "").strip()[:480]
        pub = str(r.get("date") or "")
        src = (r.get("source") or _domain_of(link)).strip()
        if title and link.startswith("http"):
            items.append({
                "engine": "serper",
                "source": f"Serper ({src})",
                "title": title,
                "summary": snippet,
                "url": link,
                "published": pub,
                "hash": url_hash(link),
            })
    return items


def perplexity_verify(query: str) -> Dict[str, Any]:
    """Optional live Perplexity Sonar citation check when `PERPLEXITY_API_KEY` is configured."""
    load_search_credentials()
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
    data = _http_post_json(
        "https://api.perplexity.ai/chat/completions",
        payload,
        {"Authorization": f"Bearer {api_key}"},
        timeout=25,
    )
    answer = ((data.get("choices") or [{}])[0].get("message") or {}).get("content", "")
    citations = data.get("citations") or []
    return {"enabled": True, "answer": answer, "citations": citations}


def verify_github_repo(owner_repo: str) -> Dict[str, Any]:
    """Verifies live GitHub star count, forks, license, language, and push timestamp directly via GitHub REST API."""
    cleaned = owner_repo.strip().removeprefix("https://github.com/").removeprefix("http://github.com/").strip("/")
    parts = cleaned.split("/")
    if len(parts) < 2:
        return {"ok": False, "error": f"Invalid GitHub repository identifier: {owner_repo}"}
    slug = f"{parts[0]}/{parts[1]}"
    headers = {"User-Agent": "Antigravity-Workstation/4.3", "Accept": "application/vnd.github+json"}
    gh_token = os.environ.get("GITHUB_TOKEN", "").strip()
    if gh_token:
        headers["Authorization"] = f"Bearer {gh_token}"

    try:
        sess = _get_http_session()
        if sess:
            resp = sess.get(f"https://api.github.com/repos/{slug}", headers=headers, timeout=12)
            resp.raise_for_status()
            d = resp.json()
        else:
            req = urllib.request.Request(f"https://api.github.com/repos/{slug}", headers=headers)
            with urllib.request.urlopen(req, timeout=12) as resp:
                d = json.loads(resp.read().decode("utf-8", errors="replace"))
        return {
            "ok": True,
            "full_name": d.get("full_name", slug),
            "html_url": d.get("html_url", f"https://github.com/{slug}"),
            "stars": d.get("stargazers_count", 0),
            "forks": d.get("forks_count", 0),
            "license": (d.get("license") or {}).get("spdx_id") or "UNSPECIFIED",
            "language": d.get("language") or "Unknown",
            "created_at": str(d.get("created_at") or "")[:10],
            "pushed_at": str(d.get("pushed_at") or "")[:10],
            "description": (d.get("description") or "")[:240],
        }
    except Exception as exc:
        return {"ok": False, "full_name": slug, "error": str(exc)[:180]}


def multi_search_consensus(
    query: str,
    objective: str = "",
    days_window: Optional[int] = 7,
    mode: str = "news",
    official_source_preferred: bool = False,
    max_items: int = 15,
) -> Dict[str, Any]:
    """
    Executes Exa + Tavily + Serper in parallel, deduplicates by normalized URL,
    and elevates results corroborated across multiple independent engines.
    """
    configured = load_search_credentials()
    engine_results: Dict[str, List[Dict[str, Any]]] = {}
    engine_errors: Dict[str, str] = {}
    tavily_topic = "general" if (mode != "news" or official_source_preferred) else "news"
    serper_mode = "search" if (mode != "news" or official_source_preferred) else "news"

    tasks: Dict[str, concurrent.futures.Future[List[Dict[str, Any]]]] = {}
    pool = concurrent.futures.ThreadPoolExecutor(max_workers=4)
    try:
        if configured["exa"]:
            tasks["exa"] = pool.submit(
                exa_search,
                query,
                objective,
                days_window,
                official_source_preferred,
                10,
            )
        if configured["tavily"]:
            tasks["tavily"] = pool.submit(
                tavily_search,
                query,
                tavily_topic,
                days_window,
                10,
            )
        if configured["serper"]:
            tasks["serper"] = pool.submit(
                serper_search,
                query,
                serper_mode,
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
        m["multi_engine_consensus"] = len(m["corroborating_engines"]) >= 2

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
        "items": merged[:max_items],
    }


def fact_check_claim(claim: str, days_window: Optional[int] = None) -> Dict[str, Any]:
    """
    Gate 0b multi-engine fact-checker: verifies a technical, clinical, or news claim across
    Exa (official-source preferred) + Tavily (advanced) + Serper + optional Perplexity Sonar
    and auto-verifies any referenced GitHub repository via GitHub REST API.
    """
    objective = (
        f"Verify the exact accuracy, dates, figures, and primary official sources for this claim: {claim}. "
        "Prioritize official documentation, peer-reviewed papers, FDA/WHO/ICMR notices, and primary GitHub/company announcements; "
        "flag contradictions."
    )
    consensus = multi_search_consensus(
        query=claim,
        objective=objective,
        days_window=days_window,
        mode="general",
        official_source_preferred=True,
        max_items=10,
    )

    pplx: Dict[str, Any] = {"enabled": False}
    try:
        pplx = perplexity_verify(claim)
    except Exception as exc:
        pplx = {"enabled": True, "error": str(exc)[:160]}

    gh_verifications: List[Dict[str, Any]] = []
    for m in re.findall(r"github\.com/([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)", claim):
        slug = m.rstrip(".,;:)")
        gh_verifications.append(verify_github_repo(slug))

    evidence = [
        {
            "title": it["title"],
            "url": it["url"],
            "domain": it["domain"],
            "published": it["published"],
            "engines": it["corroborating_engines"],
            "multi_engine_consensus": it["multi_engine_consensus"],
            "excerpt": it["summary"][:320],
        }
        for it in consensus["items"][:8]
    ]
    independent_domains = {e["domain"] for e in evidence if e.get("domain")}

    return {
        "claim": claim,
        "verified_on_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "configured_engines": consensus["configured_engines"],
        "independent_source_domains": len(independent_domains),
        "meets_two_source_rule": len(independent_domains) >= 2,
        "engine_counts": consensus["engine_counts"],
        "engine_errors": consensus["engine_errors"],
        "perplexity_realtime": pplx if pplx.get("enabled") else {"enabled": False},
        "github_verification": gh_verifications,
        "top_evidence": evidence,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Antigravity Workstation — Exa + Tavily + Serper Multi-Engine Search & Fact-Checker (v4.3)"
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("status", help="Show configured search engines (never prints secret values)")

    p_search = sub.add_parser("search", help="Run parallel consensus search across Exa + Tavily + Serper")
    p_search.add_argument("--query", "-q", required=True, help="Search query")
    p_search.add_argument("--objective", default="", help="Optional Exa objective description")
    p_search.add_argument("--days", type=int, default=7, help="Published window in days (0 = unbounded)")
    p_search.add_argument("--mode", default="news", choices=["news", "general"], help="Search mode")
    p_search.add_argument("--official", action="store_true", help="Prefer primary/official answer pages")
    p_search.add_argument("--limit", type=int, default=12, help="Maximum merged items")
    p_search.add_argument("--out", default="", help="Optional JSON output file path")

    p_verify = sub.add_parser("verify", help="Gate 0b multi-engine fact-check across >= 2 primary domains")
    p_verify.add_argument("--claim", required=True, help="Claim to verify")
    p_verify.add_argument("--days", type=int, default=0, help="Optional recency window in days (0 = unbounded)")
    p_verify.add_argument("--out", default="", help="Optional JSON output file path")

    p_extract = sub.add_parser("extract", help="Extract clean markdown content from URLs via Tavily Extract")
    p_extract.add_argument("--urls", nargs="+", required=True, help="One or more URLs to extract")

    p_gh = sub.add_parser("github", help="Verify live GitHub repository stars, forks, license & last push")
    p_gh.add_argument("--repo", required=True, help="owner/repo or https://github.com/owner/repo")

    args = parser.parse_args()

    if args.cmd == "status":
        engines = load_search_credentials()
        print(json.dumps({
            "configured_engines": engines,
            "llm_tool_guidance": {
                "system_prompt_rule": EXA_LLM_SYSTEM_PROMPT_RULE,
                "objective_description": EXA_OBJECTIVE_PARAM_DESCRIPTION,
            },
        }, indent=2))
        return 0

    if args.cmd == "search":
        days = args.days if args.days > 0 else None
        report = multi_search_consensus(
            query=args.query,
            objective=args.objective,
            days_window=days,
            mode=args.mode,
            official_source_preferred=args.official,
            max_items=args.limit,
        )
        text = json.dumps(report, indent=2, ensure_ascii=False)
        if args.out:
            Path(args.out).write_text(text, encoding="utf-8")
            print(f"[OK] Saved search report -> {args.out}")
        else:
            print(text)
        return 0

    if args.cmd == "verify":
        days = args.days if args.days > 0 else None
        report = fact_check_claim(args.claim, days_window=days)
        text = json.dumps(report, indent=2, ensure_ascii=False)
        if args.out:
            Path(args.out).write_text(text, encoding="utf-8")
            print(f"[OK] Saved fact-check report -> {args.out}")
        else:
            print(text)
        return 0

    if args.cmd == "extract":
        results = tavily_extract(args.urls)
        print(json.dumps({"count": len(results), "results": results}, indent=2, ensure_ascii=False))
        return 0

    if args.cmd == "github":
        info = verify_github_repo(args.repo)
        print(json.dumps(info, indent=2, ensure_ascii=False))
        return 0 if info.get("ok") else 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
