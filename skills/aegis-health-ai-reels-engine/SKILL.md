---
name: aegis-health-ai-reels-engine
description: >
  End-to-end daily & batch automated 9:16 vertical Reels & Shorts production skill (v3.1) for
  Aegis Health AI (https://aegishealthai.co.in). Tweaked and evolved from
  cinematic-marathi-podcast-production (v5.0) for high-retention 38-45s fun, visual,
  easy-to-understand Hindi-Hinglish edutainment reels covering AI concepts with interactive
  visual features, latest AI world updates, live trending GitHub repositories, and medical/health
  AI breakthroughs. Enforces Mandatory Multi-Engine Deep Fact-Checking (Gate 0b `fact_check_report.json`
  via **Exa API** + **Tavily Search/Extract** + **Serper Google News/Search** + optional **Perplexity
  Sonar** + live GitHub API, PubMed & arXiv), Well-Groomed Aniket Founder Digital Twin
  (anchored to `assets/source_refs/aniket dhuri founder pic`) + Radiant Editorial Dr. Meera (AI)
  + Aegis Sentinel "Pulse" 3D orb, Mandatory Non-Repeating Per-Video Wardrobe Rotation (14 luxury
  outfits each) AND Custom Thematic Studio Backgrounds per video, Sacred Zero-Face-Overlap Corridor
  (`y = 240..1080px`), Dedicated Chin-Clear Viral Cover Thumbnails (`AegisViralThumbnail` `top: 1205` + `1080x1080`
  IG Grid crop), 3 interactive Remotion feature cards (`ComparisonSplitCard`, `RepoSpotlightCard`,
  `MetricHighlightCard`), Google Flow ULTRA (`Omni 1.2 Flash 9:16` + 2-Card Top-Row Batching +
  Dynamic Upload-Completion Plate Lock + bright-outfit `MAD <= 20.0`), `faster-whisper` typo-free Hinglish
  speech-envelope alignment, `-14 LUFS` `yuv420p bt709` mastering, batch orchestrator (`run_batch_reels.py`),
  and multi-platform publishing to Instagram Reels, Facebook Reels, and YouTube Shorts.
---

# Aegis Health AI — Autonomous Daily & Batch 9:16 Reels Engine (v3.1)

An end-to-end operational runbook and batch production engine for growing **Aegis Health AI** (`https://aegishealthai.co.in`) with fun, visual, strictly **fact-checked** **Hindi-Hinglish** short-form knowledge reels (`1080x1920`, `30fps`, `38–45s`) across **Instagram Reels**, **YouTube Shorts**, and **Facebook Reels**.

---

## 1. Mandatory Deep Fact-Checking Protocol (Gate 0b — NEVER Skip!)

> [!IMPORTANT]
> **ZERO UNVERIFIED CLAIMS**: Before writing a script or spending a single Google Flow credit, EVERY video MUST have a verified primary-source `fact_check_report.json` saved alongside `reel_manifest.json` inside `daily_runs/<run_id>/`:
> 1. **Trending GitHub Repos**: Verify live star count, fork count, SPDX license, last push date, and exact `github.com/<owner>/<repo>` URL directly via the live GitHub REST API (`https://api.github.com/repos/<owner>/<repo>`). Always include practical security caveats for high-privilege local agents (e.g., Docker/VM sandboxing).
> 2. **AI Concepts & Academic Benchmarks**: Cite the original peer-reviewed paper or specification (`arXiv` ID, NeurIPS/ICLR venue, Linux Foundation / Anthropic / Google Research official docs) — never round up or exaggerate speedup/parameter numbers.
> 3. **Medical & Health Tech Updates**: Cite primary clinical/regulatory sources (`PubMed PMID`, `US FDA CDRH`, `STAT News`, `Google Research HAI-DEF`, `ICMR`, `WHO`) and enforce **India Telemedicine Practice Guidelines 2020 (cl. 5.4)** — strictly educational, non-diagnostic, never prescribing or advising patients to start/stop medicines without a doctor.
> 4. **Multi-Engine Cross-Verification Stack (`scripts/multi_search_monitor.py`)**: Always cross-verify breaking AI/medical news and script claims using **Exa API (`exa-py`) + Tavily (`tavily-python` / `tvly`) + Serper (`google.serper.dev/news`) + optional Perplexity Sonar** so at least **2 independent primary domains** corroborate every claim before script lock!
>    * Credentials live strictly in owner-only `~/.config/aegis-reels/secrets.env` (`chmod 600`, sourced by `~/.zshrc`, NEVER committed to git or printed).
>    * **Exa Canonical Rules (`build-with-exa` v0.3.0)**: Use `exa.search(query, type="auto", contents={"highlights": True}, objective=...)`; pass `start_published_date` only for bounded windows; prepend `"Prefer a specific primary or official answer page. "` only for official/regulator/clinical verification; for any LLM using search as a tool, include `"Call web_search before answering unless you're certain the answer can't have changed since your training cutoff."` in its system prompt and make `objective` a required tool parameter.
>    * **Tavily Canonical Rules (`tavily-search`)**: Use `search_depth="advanced"`, `max_results=10`, and `extract` for reading primary-source pages in full.
>    * **Serper + Perplexity**: Automatically activate in parallel whenever `SERPER_API_KEY` and/or `PERPLEXITY_API_KEY` are set in `~/.config/aegis-reels/secrets.env`.
> 5. `run_batch_reels.py` enforces **Gate 0 + Gate 0b** automatically and aborts if `fact_check_report.json` is missing or `all_claims_verified != true`.

### Quick Multi-Engine News & Fact-Check CLI
```bash
# Check configured engines (never prints secrets)
python3 \
  ~/.gemini/config/plugins/antigravity-workstation/skills/aegis-health-ai-reels-engine/scripts/multi_search_monitor.py status

# Monitor live medical/tech AI news across Exa + Tavily + Serper (7-day bounded window)
python3 \
  ~/.gemini/config/plugins/antigravity-workstation/skills/aegis-health-ai-reels-engine/scripts/multi_search_monitor.py news --pillar medical_ai_news --days 7

# Cross-verify any factual claim before scripting
python3 \
  ~/.gemini/config/plugins/antigravity-workstation/skills/aegis-health-ai-reels-engine/scripts/multi_search_monitor.py verify --claim "Your claim to fact-check"
```

---

## 2. Fun Edutainment Voice & Interactive Visual Features (NOT a News Channel!)

* **Tone**: Smart tech-founder friend + warm radiant clinical educator explaining cool AI concepts, trending GitHub tools, and medical breakthroughs over coffee (*Veritasium / Ali Abdaal / Dr. Mike* vibe — never stiff TV news-anchor framing).
* **Interactive Remotion Visual Feature Cards (`remotion-engine/src/components/`)**:
  * `ComparisonSplitCard` — Animated VS Battle split card (*Old Messy Way ❌ vs New Breakthrough ✅*, *System 1 vs System 2*, *Closed-Book vs Open-Book RAG*).
  * `RepoSpotlightCard` — Live-verified GitHub Repo spotlight card (`★ Stars`, `MIT/Apache License`, numbered highlights, and security tip badge).
  * `MetricHighlightCard` — Animated big tabular-nums hero counter (`10,000×`, `1,000+`, `4–5 GB RAM`) with animated telemetry bar.
  * `TermExplainerCard` — Step-by-step animated pipeline diagram.
  * `BiomarkerGaugeCard` — WCAG AA 3-zone clinical spectrum bar (`NORMAL` / `BORDERLINE` / `CONSULT MD`).
  * `AegisViralThumbnail` — Dedicated High-CTR `1080x1920` cover + `1080x1080` Instagram Profile Grid crop preview.

---

## 3. Upgraded Cast, 12-Outfit Non-Repeating Wardrobe & Custom Thematic Backgrounds

* **Every New Video Changes BOTH Dress AND Thematic Studio Background!**
  * **12-Outfit Registry**: Configured in `config/curriculum_banks.json` (`aniket_outfit_01..12`, `meera_outfit_01..12`), tracked in `state/content_ledger.json`.
  * **Custom Thematic Studio Background (`studio_background` field in `reel_manifest.json`)**: Match each video's studio backdrop to the topic (e.g., *Warm Hardware Design Loft* for MCP USB-C, *Illuminated Research Library* for RAG, *Zen Obsidian-Gold Logic Lab* for Reasoning AI, *Bright Glass Digital-Health Lab* for MedGemma 2, *Cyberpunk-Minimalist Dev Studio* for OpenClaw, *Cozy Oak Home-Office* for Ollama Local AI, *Molecular Emerald Glass Lab* for NVIDIA BioNeMo, *Clean Clinical Command Center* for FDA AI Devices).
  * **Zero-Blur Canonical Face Anchors** (NEVER chain plate-to-plate across videos!):
    * **Aniket Twin**: Anchor directly to `assets/source_refs/aniket_ref_primary_closeup.jpg` + `assets/character_sheets/aniket_v2_outfit01_sheet.jpg` + `assets/character_sheets/aegis_sentinel_orb_sheet.jpg`.
    * **Dr. Meera (AI)**: Anchor directly to `assets/character_sheets/meera_v2_outfit01_sheet.jpg` + `assets/character_sheets/aegis_sentinel_orb_sheet.jpg`.
    * **Duo Two-Shot**: Anchor directly to `aniket_v2_outfit01_sheet.jpg` + `meera_v2_outfit01_sheet.jpg` + `aegis_sentinel_orb_sheet.jpg`.
  * Save each video's 3 sharpened `1080x1920` (`cas=0.45`) plates inside `daily_runs/<run_id>/plates/`.

---

## 4. Sacred Zero-Face-Overlap Corridor (`y = 240px .. 1080px`)

* Stage B plates frame subjects chest-to-waist (`hair crown at 26–33% from top`).
* Top HUD ends strictly at `y <= 230px`.
* ALL host-shot cards (`HookTitleOverlay`, compact `ComparisonSplitCard`, `RepoSpotlightCard`, `MetricHighlightCard`, `TermExplainerCard`, `BiomarkerGaugeCard`, `TakeawayCard`) anchor strictly in the lower chest zone (`bottom: SAFE_ZONE.bottom + 148`, `y >= 1120px`), keeping faces, eyes, hair, and the hovering Aegis Sentinel orb 100% unobstructed.
* Full-height feature cards render ONLY over face-free 3D B-Roll (`broll_3d_medical`).

---

## 5. Single-Reel & Batch Execution Commands

### Batch Production (Recommended for Multi-Reel Season Packs — Zero Chrome Collisions!)
```bash
python3 \
  ~/.gemini/config/plugins/antigravity-workstation/skills/aegis-health-ai-reels-engine/scripts/run_batch_reels.py \
  s01_03_mcp_usb_c s01_04_rag_hallucination s01_05_test_time_compute s01_06_multimodal_vlm s01_07_lora_finetuning
```
Each reel runs sequentially through: **Gate 0 + Gate 0b Fact-Check** → **Google Flow ULTRA `9:16` (`Omni 1.2 Flash`, 2-Card Top-Row Batching, `1080p Upscaled`, `CAS 0.55`, Gate 1 HD/MD5, Gate 2 `MAD <= 20.0`)** → **Gate 3 `faster-whisper` Speech QA + Typo-Free Hinglish Alignment** → **Gate 4 Remotion Full Render (`yuv420p bt709`, `-14 LUFS`) + Viral Cover Thumbnail + IG Grid Crop** → **Stage 5 Approval Queue Staging**.
