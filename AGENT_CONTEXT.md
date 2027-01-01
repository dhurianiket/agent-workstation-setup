# Agent Architecture Context & Operating Manual (AGENT_CONTEXT.md)

This document provides the foundational, high-fidelity context for any AI coding agent (Antigravity, Cursor, Claude Code, Aider, Codex, OpenCode) operating in this developer workspace.

---

## 1. System Architecture & Gateway (`v4.8.3`)

* **Unified Local AI API Gateway**: `http://127.0.0.1:8000/v1`
  * OpenAI-compatible `/v1/chat/completions` (with `model="auto"`, SSE streaming, **pooled HTTP Keep-Alive**, optional `inject_skills`, Gemini 4 Helium/Hydrogen/Neon, Gemma 4, `$0` NVIDIA NIM `qwen4-35b`/`kimi-k3.1-pro`/`glm-5.3-flash`/`pplx-decider`, OpenRouter `claude-opus-5.6`/`claude-sonnet-5.6`/`mistral-5-flash`/`muse-glimmer-30b`, and 5-minute provider circuit breakers) & `/v1/models`.
  * **Native Hermes Agent CLI & Hermes Desktop Bridge**: `auto_configurator.configure_hermes()` + `manage_tools.sync_hermes_skills()` wire `mcp_servers.agent-workstation`, `providers.antigravity-workstation`, and zero-duplication `antigravity-skills/` across all Hermes homes and profiles.
  * **Workstation Security Auditor (`tools/security_auditor.py`)**: Audits `CVE-2026-70094` (AI IDE JS Debugger pre-trust RCE + safe User `settings.json` hardening + third-party `.vscode` quarantine), Node `CVE-2026-143945`, `zotero-mcp-server` IOCs, skill exfiltration/Unicode smuggling, and Vite/Next/PgBouncer versions (`/v1/security/audit`, `/v1/security/harden`).
  * **High-Efficiency Caching & Telemetry**: 60s-cached `/health` search engine check (`<5ms`), concurrent 5s-cached macOS telemetry, clean `Ollama.app` quit on disable, compact JSON skill index, and `@functools.lru_cache` router regexes.
  * **First-Class Multi-Engine Web Search & Gate 0b Fact-Checking (`tools/multi_search.py`)**: Unifies **Exa + Tavily + Serper + optional Perplexity Sonar + live GitHub REST API** with pooled Keep-Alive sockets via CLI, Gateway (`/v1/search/status`, `/v1/search/multi`, `/v1/search/verify`), and FastMCP (`workstation_web_search`, `workstation_fact_check`).
  * **Interactive Control Center (`dashboard_ui.html`)**: `http://127.0.0.1:8000/dashboard` (5-tab workbench: AI Chat, Registered Workspaces & Ops Runner, Multi-Engine Live Search + Bundled/Repo Skills Browser + 1-click Local Skill Sync + Repo Update buttons, UI Sandbox, and Mac/Provider/Spend + Security Audit & Hermes Sync Diagnostics).
  * **Interactive Graphify AST Viewer**: `http://127.0.0.1:8000/graphify` & `/graphify/report`.
  * **Cloud-First Tier 1 & Opt-In Ollama**: `OLLAMA_ENABLED=false` by default on ≤ 8 GB RAM machines (`0 MB` local RAM, routing Tier 1 to `$0.00` NVIDIA NIM cloud); optional hardware-adaptive Ollama (`http://127.0.0.1:11434`) toggleable in 1 click via `/v1/system/ollama` or `INSTALL_OLLAMA=1`.
  * **Bring Your Own Keys (BYOK) & AWS Bedrock**: Native 5-tier fallback across NVIDIA NIM, AWS Bedrock (`$AWS_PROFILE`), Google Gemini, OpenRouter, DeepSeek, Groq, and OpenAI.
  * **FastMCP Server (`agent_workstation_mcp.py`)**: Exposes **16 MCP tools** (proxy-bypass safe on localhost, including `workstation_security_audit`, `workstation_update_repos`, `workstation_web_search`, `workstation_fact_check`, `workstation_read_skill`, and `workstation_sync_local_skills`) plus **`skill://{skill_name}` MCP resources**.

---

## 2. Knowledge Graph Context (Graphify)

* **Location**: `graphify-out/` (`graph.json`, `graph.html`, `GRAPH_REPORT.md`).
* **Scale**: 5,072 nodes, 8,341 edges, 324 detected communities across the workstation repository.
* **Isolation Policy**: `graphify-out/` is only queried or updated in workspaces where `graphify-out/graph.json` already exists. The workstation never auto-creates `graphify-out/` inside external personal or private repositories.
* **Operating Protocol**:
  1. **Query Before Searching**: Before executing broad file greps or exploratory directory scans, always run:
     ```bash
     python -m graphify query "<your question or symbol>"
     ```
  2. **Trace Paths**: For understanding dependencies between modules:
     ```bash
     python -m graphify path "<SourceModule>" "<TargetModule>"
     ```
  3. **Auto-Synchronization**: After creating or refactoring code files in a Graphify-enabled workspace, run:
     ```bash
     python -m graphify update .
     ```

---

## 3. Agent Lifecycle & Task Context (`eko`)

When orchestrating multi-step workflows or autonomous browser/desktop actions, leverage the core `AgentContext` and `TaskContext` models (`eko/packages/eko-core/src/agent/agent-context.ts`):

* **`TaskContext`**:
  * Tracks `chatId`, `taskId`, and `EkoConfig`.
  * Provides `checkAborted()` handling cancellation signals and pause/resume states (`pauseStatus`).
  * Manages `currentStepControllers` ensuring clean step interruptions.
* **`AgentContext`**:
  * Maintains per-agent variables, tool execution contexts, and multi-agent chains (`AgentChain`).
* **Persistent Memory**:
  * Cross-session learnings and bug prevention patterns are stored in `~/.agent_workstation/postmortems.json` and mirrored via `agentmemory`.

---

## 4. GitGuardian (`ggshield`) Zero-Leakage Policy

* **CRITICAL**: Never expose or commit private API keys, AWS credentials, NVIDIA tokens, personal repository names, or passwords to git, logs, or external models.
* All modified files must be verified with `ggshield secret scan path --yes <files>` before git commit.
* Sensitive files (`.env`, `secrets.*`, `*.pem`, `*.key`) are permanently ignored in `.gitignore`.

---

## 5. Master Curated Tools & Bundled Skills Index (107 Repos + 88 Bundled Skills = 1,046 Unique Runbooks, 10 Categories)

All **107 curated repositories** in `tools/` and **88 portable bundled skills** in `skills/` are automatically synced, updated (`manage_tools.py update`), deduplicated across multi-harness `SKILL.md` mirrors (`skill_router.py`), categorized across 10 canonical domains (`ui-design-motion`, `video-3d-cinema`, `sdlc-engineering`, `ai-agents-orchestration`, `security-audit`, `web-research`, `data-science-finance`, `indian-legal`, `aie-curriculum`, `cloud-platform`), registered across Antigravity + Hermes Agent/Desktop + Claude + Codex (zero-duplication mode with symlinked path-sensitive sub-skills), and indexed by `python3 tools/setup_wizard.py` and `python3 tools/manage_tools.py`:
* **Jan 02 2027 Anti-AI-Slop Design Audit, 3D Web Effects & Claude Design Prompts Suite (`tools/`, 5 CC-BY-4.0/Apache-2.0/MIT repos + `ui-ux-pro-max-skill` update)**: `unslop` (`CC-BY-4.0`, symlinked native `skills/unslop`), `impeccable` (`Apache-2.0`, canonical symlinked `plugin/skills/impeccable`), `atropos` (`MIT`, `atroposjs.com` 3D tilt cards), `vanta` (`MIT`, `vantajs.com` 3D WebGL backgrounds), `awesome-claude-design` (`MIT`, `DESIGN.md` prompt packs), plus upstream refresh of `ui-ux-pro-max-skill` (`c5bf3c9 -> 662ee36`).
* **Workspace-Priority & Custom Bundled Skills (`skills/` & `.agents/skills/`)**: `aegis-health-ai-reels-engine` (`v18.2`, 32 files incl. `ig_comment_dm_dispatcher.py`), `aegis-motion-3d-director` (`v18.2`), `aegis-script-writer` (`v9.0`), `cinematic-film` (+`reel_cutaway_9x16.py`), `motion-video`, `stage-type-motion`, `story-reel`, `rea-video`, `explainer-video`, `find-skills` (`vercel-labs/skills`, MIT), `aegis-blog-autopublisher` (`v2.0`, 3 files), `exa-tavily-serper-search` (`v4.4`), `cinematic-marathi-podcast-production` (`v6.2`), `build-with-exa` (`v0.3.0`), `tavily-search`, `tavily-research`, `tavily-monitor`, `cpp-presentation-generator`, 6 Indian Legal/Forensics skills (`indian-*`), `prp-context-engineering`, `vibe-workflow-5-stage`, `android-cli`, plus 61 core SDLC/UI/security skills.
* **Jan 01 2027 Shaders, AI Motion UI & Animated Component Suite (`tools/`, 3 Apache-2.0/MIT repos)**: `paper-shaders` (`@paper-design/shaders-react`), `orbui` (26 free client-safe components), `originkit` (`originkit.dev` / `mcp.originkit.dev`).
* **Jan 01 2027 Late Edition — Vector Explainer, Particles & Lottie Web (`tools/`, 3 MIT repos)**: `motion-canvas`, `proton`, `lottie-web`.
* **Jan 01 2027 Free MIT / Commercial-Use UI, Motion & Charts Suite (`tools/`, 8 new repos — paid HorizonX/Kobra excluded; Studio Top 3 = `transitions-dev`, `arc-ui`, `beui`)**: `affectui`, `libraries-dev`, `bencho`, `boardui`, `beui` (`skills/beui` only; `beui-pro` excluded), `transitions-dev` (`transitions-dev`, `transitions-ds`, `transitions-agent` symlinked only; non-redistributable), `arc-ui`, `evilcharts`.
* **Dec 30–31 2026 3D/PBR/Cinema/Motion Suite (`tools/`, 25 repos)**: `jolteon`, `hullyeah`, `bonedry`, `make-the-film`, `blendrelay-mcp`, `cinetic`, `3d-animator-lite` (local-use-only, never harvested into `skills/`), `cinematic-skill`, `claude-animation-skills`, `blender-skills`, `img2threejs`, `FreeVideo`, `anidoodle`, `papercraft`, `mg-styles-15`, `motion-design-skill`, `motion-skills`, `hallmark`, `hyperframes`, `ffmpeg-skill`, `huashu-motion`, `manimgx`, `motion-video-kit`, `motionmaxxing`, `openfilm`.
* **Dec 23–29 2026 Additions (`tools/`)**: `rea-video` (`JuneYaooo/rea-video`).
* **Dec 17–22 2026 Breakout Tools (`tools/`)**: `deskdive`, `bob`, `opentv`, `chicane`, `blender-anything`, `sleepytoken`, `spannercg`.
* **Dec 15–16 2026 Breakout Tools (`tools/`)**: `freefall`, `0security`, `explainer-video`, `sculta`, `zword`, `awesome-free-ai-apis`, `fastsh`, `pixelcore`.
* **Harnesses & Spec Workflows (`tools/`)**: `9router`, `ruflo`, `openclaude`, `jcode`, `agent-reach`, `agentmemory`, `hindsight`, `OpenDots`, `radiant`, `agent-skills`, `anthropic-skills`, `elephant-goldfish-model`, `context7`, `ai-engineering-from-scratch`, `TradingAgents`.
* **Media, Video & Code Cinema (`tools/`)**: `lemo-opuscar`, `remotion-skills`, `open-higgsfield`, `higgsfield-video`, `LongCat-Video`, `bible-strong-avatar-lab`.
* **Modern Web, UI/UX, Data & AST (`tools/`)**: `modern-web-guidance`, `vercel-agent-skills`, `supabase-agent-skills`, `magic-mcp`, `graphify`, `archify`, `ui-ux-pro-max-skill`, `emilkowalski-skills`, `dickwu-apple-design-skill`, `open-design`, `pretext`, `reimagine-it`, `hairline`.
* **Security, Research, Science & Go (`tools/`)**: `strix`, `cloudflare-security-audit-skill`, `scrapling`, `open-seo`, `rea`, `timesfm`, `scientific-agent-skills`, `OpenMAIC`, `minimind`, `RuView`, `gods-eye-view`, `go-modern-guidelines`, `MiroFish`.

Tool verification, multi-engine search, cross-PC local skill harvesting, and zero-name skill router commands:
```bash
python3 tools/manage_tools.py audit
python3 tools/manage_tools.py check-updates
python3 tools/manage_tools.py update
python3 tools/manage_tools.py sync-local-skills
python3 tools/multi_search.py status
python3 tools/skill_router.py "<any task description>"
```
