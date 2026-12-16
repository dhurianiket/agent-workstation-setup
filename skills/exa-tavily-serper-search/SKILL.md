---
name: exa-tavily-serper-search
description: >-
  First-class workstation multi-engine live web search, URL extraction, GitHub repository
  verification, and Gate 0b fact-checking combining Exa API (`exa-py` / `build-with-exa` v0.3.0),
  Tavily (`tavily-python` advanced search & extract), Serper Google News/Search, optional
  Perplexity Sonar, and live GitHub REST API. Activate whenever verifying current facts,
  breaking AI/health news, GitHub repo stats, or cross-checking claims across >= 2 independent sources.
---

# Exa + Tavily + Serper — Multi-Engine Live Search & Gate 0b Fact-Checker

Use the workstation's unified multi-engine search stack (`tools/multi_search.py`, FastMCP tools, and Gateway REST API) whenever you need current online facts, breaking news, deep research, URL extraction, or strict `>= 2 independent primary domains` fact-checking.

## 1. Engine Rules & Security

- **Credential Discovery (Zero Secrets in Git)**: Automatically loads `EXA_API_KEY`, `TAVILY_API_KEY`, `SERPER_API_KEY`, and optional `PERPLEXITY_API_KEY` from `os.environ`, local git-ignored `.env`, `~/.config/aegis-reels/secrets.env` (`0600`), or `~/.tavily/config.json`. Never print or commit raw keys.
- **Exa Canonical Rules (`build-with-exa` v0.3.0)**:
  - Always use `type="auto"` and `contents={"highlights": True}` (never stack `text` + `summary` + `highlights`).
  - Include `objective` on multi-step retrieval/fact-check pipelines.
  - Set `start_published_date` (`--days`) only when a bounded recency window is explicitly needed.
  - Prepend `"Prefer a specific primary or official answer page. "` only when verifying official docs, clinical/FDA pages, or primary releases (`--official` / `fact_check_claim`).
- **Tavily Canonical Rules (`tavily-search`)**: Uses `search_depth="advanced"` for web/news queries and `/extract` for full primary-source page extraction.
- **Serper Google News/Search**: Runs in parallel against `google.serper.dev/news` or `/search` to provide live Google index corroboration.
- **Zero-Dependency Fallback**: Uses `exa-py` and `tavily-python` when installed in `.venv` and transparently falls back to direct HTTPS `urllib` calls on fresh machines.

## 2. Quick CLI Usage (`tools/multi_search.py`)

```bash
# 1. Check active search engines (never prints API keys)
python3 tools/multi_search.py status

# 2. Run parallel consensus search across Exa + Tavily + Serper
python3 tools/multi_search.py search \
  --query "FDA multi-cancer detection blood test GRAIL Galleri PMA" \
  --objective "Find primary FDA press announcements and clinical trial sensitivity/specificity numbers" \
  --days 7 --mode news

# 3. Gate 0b Fact-Check (>= 2 independent primary domains + auto GitHub repo verification)
python3 tools/multi_search.py verify \
  --claim "NVIDIA Nemotron 3.5 Decision 8B delivers 18ms latency for agent routing"

# 4. Extract clean markdown text from primary URLs via Tavily Extract
python3 tools/multi_search.py extract --urls https://example.com/article

# 5. Live GitHub repo verification (exact stars, forks, license, pushed_at)
python3 tools/multi_search.py github --repo doorlessai/explainer-video
```

## 3. Native MCP Tools & Gateway REST API

- **FastMCP Tools (`agent_workstation_mcp.py`)**:
  - `workstation_web_search(query, objective="", days=7, mode="news")`
  - `workstation_fact_check(claim, days=0)`
- **Local Gateway REST Endpoints (`http://127.0.0.1:8000`)**:
  - `GET /v1/search/status` — configured engine flags (no secrets)
  - `POST /v1/search/multi` — `{"query": "...", "objective": "", "days": 7, "mode": "news", "official_only": false}`
  - `POST /v1/search/verify` — `{"claim": "...", "days": null}`
- **Web Dashboard**: Open `http://127.0.0.1:8000/dashboard` → **Skills & Runbooks** tab to run live Exa + Tavily + Serper consensus searches and Gate 0b fact-checks directly from the browser.
