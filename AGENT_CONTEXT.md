# Agent Architecture Context & Operating Manual (AGENT_CONTEXT.md)

This document provides the foundational, high-fidelity context for any AI coding agent (Antigravity, Cursor, Claude Code, Aider, Codex, OpenCode) operating in this developer workspace.

---

## 1. System Architecture & Gateway (`v4.2`)

* **Unified Local AI API Gateway**: `http://127.0.0.1:8000/v1`
  * OpenAI-compatible `/v1/chat/completions` (with `model="auto"`, SSE streaming, optional `inject_skills`, and 5-minute provider circuit breakers) & `/v1/models`.
  * **Interactive Control Center (`dashboard_ui.html`)**: `http://127.0.0.1:8000/dashboard` (5-tab workbench: AI Chat, Registered Workspaces & Ops Runner, Bundled & Repo Skills Browser + 1-click Local Skill Sync, UI Sandbox, and Mac/Provider/Spend Diagnostics).
  * **Interactive Graphify AST Viewer**: `http://127.0.0.1:8000/graphify` & `/graphify/report`.
  * **Cloud-First Tier 1 & Opt-In Ollama**: `OLLAMA_ENABLED=false` by default on ≤ 8 GB RAM machines (`0 MB` local RAM, routing Tier 1 to `$0.00` NVIDIA NIM cloud); optional hardware-adaptive Ollama (`http://127.0.0.1:11434`) toggleable in 1 click via `/v1/system/ollama` or `INSTALL_OLLAMA=1`.
  * **Bring Your Own Keys (BYOK) & AWS Bedrock**: Native 5-tier fallback across NVIDIA NIM, AWS Bedrock (`$AWS_PROFILE`), Google Gemini, OpenRouter, DeepSeek, Groq, and OpenAI.
  * **FastMCP Server (`agent_workstation_mcp.py`)**: Exposes **11 MCP tools** (including `workstation_read_skill` and `workstation_sync_local_skills`) plus **`skill://{skill_name}` MCP resources** for native skill access from any MCP client.

---

## 2. Knowledge Graph Context (Graphify)

* **Location**: `graphify-out/` (`graph.json`, `graph.html`, `GRAPH_REPORT.md`).
* **Scale**: 2,351+ nodes, 4,358+ edges, 141 detected communities across the workstation repository.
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

## 5. Master Curated Tools & Bundled Skills Index (47 Repos + 77 Bundled Skills = 764 Runbooks)

All **47 curated repositories** in `tools/` and **77 portable bundled skills** in `skills/` are automatically synced, registered (zero-duplication mode), and indexed by `python3 tools/setup_wizard.py` and `python3 tools/manage_tools.py`:
* **Custom & Production Bundled Skills (`skills/`)**: `aegis-health-ai-reels-engine` (`v3.1`), `cinematic-marathi-podcast-production` (`v6.2`), `build-with-exa` (`v0.3.0`), `tavily-search`, `tavily-research`, `tavily-monitor`, `cpp-presentation-generator`, 6 Indian Legal/Forensics skills (`indian-*`), `prp-context-engineering`, `vibe-workflow-5-stage`, `android-cli`, plus 61 core SDLC/UI/security skills.
* **Harnesses & Spec Workflows (`tools/`)**: `9router`, `ruflo`, `openclaude`, `jcode`, `agent-reach`, `agentmemory`, `hindsight`, `OpenDots`, `radiant`, `agent-skills`, `anthropic-skills`, `elephant-goldfish-model`, `context7`, `ai-engineering-from-scratch`, `TradingAgents`.
* **Media, Video & Code Cinema (`tools/`)**: `lemo-opuscar`, `remotion-skills`, `open-higgsfield`, `higgsfield-video`, `LongCat-Video`, `bible-strong-avatar-lab`.
* **Modern Web, UI/UX, Data & AST (`tools/`)**: `modern-web-guidance`, `vercel-agent-skills`, `supabase-agent-skills`, `magic-mcp`, `graphify`, `archify`, `ui-ux-pro-max-skill`, `emilkowalski-skills`, `dickwu-apple-design-skill`, `open-design`, `pretext`, `reimagine-it`, `hairline`.
* **Security, Research, Science & Go (`tools/`)**: `strix`, `cloudflare-security-audit-skill`, `scrapling`, `open-seo`, `rea`, `timesfm`, `scientific-agent-skills`, `OpenMAIC`, `minimind`, `RuView`, `gods-eye-view`, `go-modern-guidelines`, `MiroFish`.

Tool verification, cross-PC local skill harvesting, and zero-name skill router commands:
```bash
python3 tools/manage_tools.py audit
python3 tools/manage_tools.py sync-local-skills
python3 tools/skill_router.py "<any task description>"
```
