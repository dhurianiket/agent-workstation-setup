<div align="center">

# ⚡ Antigravity Autonomous AI Developer Workstation (`v4.0`)

### **Cloud-First, Low-Overhead, Self-Routing Multi-Agent Engineering OS for Windows, macOS & Linux**

*Wraps **Google Antigravity, Claude Code, Cursor, Aider, Codex, and OpenCode** inside a fast 5-tier AI gateway with live Mac/system telemetry, an interactive Control Center (`dashboard_ui.html`), a Tree-sitter AST knowledge graph, and a precision 47-repository skill router.*

<p align="center">
  <a href="http://127.0.0.1:8000/dashboard"><img src="https://img.shields.io/badge/Gateway_v4.0-Port_8000_Online-10b981?style=for-the-badge&logo=fastapi&logoColor=white" alt="Gateway v4.0" /></a>
  <a href="#-5-tier-smart-auto-routing--credit-guard"><img src="https://img.shields.io/badge/Credit_Guard-97.8%25_Cost_Saved-f59e0b?style=for-the-badge&logo=lightning&logoColor=white" alt="Credit Guard" /></a>
  <a href="#-1-click-graphify-ast-knowledge-graph-graphify"><img src="https://img.shields.io/badge/Graphify_AST-2%2C606_Nodes_%7C_3%2C106_Edges-8b5cf6?style=for-the-badge&logo=graphql&logoColor=white" alt="Graphify AST" /></a>
  <a href="#-zero-name-47-repo--749-skill-auto-router"><img src="https://img.shields.io/badge/Auto--Router-47_Repos_%7C_749_Skills-ec4899?style=for-the-badge&logo=sparkles&logoColor=white" alt="Skill Router" /></a>
</p>
<p align="center">
  <a href="#-hardware-adaptive-installer--api-key-wizard"><img src="https://img.shields.io/badge/Low_RAM_Safe-Ollama_Kill--Switch_%2B_%240_Cloud-06b6d4?style=for-the-badge&logo=nvidia&logoColor=white" alt="Low RAM Safe" /></a>
  <a href="#-model-context-protocol-mcp-server"><img src="https://img.shields.io/badge/Protocol-FastMCP_9_Tools-0ea5e9?style=for-the-badge&logo=anthropic&logoColor=white" alt="MCP Server" /></a>
  <a href="#-deterministic-verification--gitguardian-shield"><img src="https://img.shields.io/badge/Security-GitGuardian_ggshield-22c55e?style=for-the-badge&logo=gitguardian&logoColor=white" alt="Security Shield" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-64748b?style=for-the-badge" alt="MIT License" /></a>
</p>

<p align="center">
  <a href="#-whats-new-in-v40"><b>🆕 What's New in v4.0</b></a> •
  <a href="#-1-command-universal-installers"><b>⚡ 1-Command Install</b></a> •
  <a href="#-how-it-works--how-it-functions"><b>🔄 How It Works</b></a> •
  <a href="#-hardware-adaptive-installer--api-key-wizard"><b>💻 Hardware & Ollama Toggle</b></a> •
  <a href="#-zero-name-47-repo--749-skill-auto-router"><b>✨ 47-Repo Auto-Router</b></a> •
  <a href="#-5-tier-smart-auto-routing--credit-guard"><b>🎛️ 5-Tier Router</b></a> •
  <a href="#-interactive-command-center-dashboard"><b>🌐 Control Center</b></a> •
  <a href="#-1-click-graphify-ast-knowledge-graph-graphify"><b>🧠 Graphify AST</b></a>
</p>

</div>

---

## 🆕 What's New in `v4.0`

- **Mac & Antigravity Performance Overhaul**:
  - **Per-Prompt Hash-Locked `PreInvocation` Deduplication** (`tools/pre_invocation_hook.py`): Fires **once per unique user prompt** per conversation (subsequent tool-loop turns return in `~33ms` with zero duplicate context injection) and removes hot-path workspace writes and hourly background 47-repo `git fetch` thrashing.
  - **Single Canonical Skill Registration** (`tools/manage_tools.py`, `tools/setup_wizard.py`): Registers workstation skills cleanly into one canonical APFS plugin folder (`~/.gemini/config/plugins/antigravity-workstation/skills`) instead of copying duplicates into 4–7 folders, keeping Antigravity `language_server` fast and within context budgets.
  - **Word-Boundary Precision Skill Router** (`tools/skill_router.py`): Eliminates false-positive substring matches and raises relevance thresholds so unrelated runbooks never hijack prompts.
- **Cloud-First Tier 1 & 1-Click Ollama Kill-Switch (`OLLAMA_ENABLED=false`)**:
  - Disables local Ollama by default on ≤ 8 GB RAM machines so local model weights never starve macOS or Antigravity RAM.
  - Requests targeting `local` / Tier 1 seamlessly route to **NVIDIA NIM `nemotron-bolt` (`$0.00` cloud, 0 MB local RAM)**, with a 1-click **Enable / Stop & Disable Ollama** control (`POST /v1/system/ollama`) in the web app.
- **Provider Circuit Breaker & Live Diagnostics**:
  - Automatic 5-minute cooldown on `401`/`402`/`403` provider errors (eliminating wasted fallback latency on depleted/unbilled keys) plus concurrent **Ping All Providers** diagnostics (`POST /v1/providers/test`).
- **Modular `v4.0` Command Center (`dashboard_ui.html`)**:
  - Extracted out of `laptop_api_server.py` (mtime-cached, zero external CDN fonts, 15s visibility-aware polling) into a 5-tab daily workbench: **Multi-Turn AI Chat Workbench**, **Registered Workspaces & Safe Ops Runner**, **Skills Browser & Full `SKILL.md` Runbook Reader**, **Live UI Sandbox & OpenDots**, and **Mac Memory/CPU, Provider Health & Spend Diagnostics**.

---

## 🚀 At a Glance: The 4 Core Pillars

<table>
  <tr>
    <td width="50%" valign="top">
      <h3>🎛️ 1. 5-Tier Smart Credit Guard (97.8% Saved)</h3>
      <p>Automatically classifies every prompt and routes across <b>Local GPU (<code>$0.00</code>) &rarr; Llama 4 Scout / Gemini 3.8 Flash &rarr; Llama 3.3 70B &rarr; DeepSeek R1 &rarr; Claude Sonnet 4.6 / Gemini 4 Carbon &amp; Argon / Claude Opus 4.6</b>. If any cloud provider hits a rate limit or quota ceiling, it cascades down to local hardware with zero downtime.</p>
    </td>
    <td width="50%" valign="top">
      <h3>✨ 2. Zero-Name 47-Repo Auto-Router</h3>
      <p>Intercepts every chat prompt via <code>tools/pre_invocation_hook.py</code> and matches task intent against <b>47 installed GitHub repositories (749 indexed <code>SKILL.md</code> runbooks)</b> in <code>&lt;5ms</code> across Antigravity, Claude Code, Codex, and <code>.agents</code>. You never have to type a repository or skill name in any project.</p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>💻 3. Hardware-Adaptive Setup &amp; Low-RAM Protection</h3>
      <p>On install, <code>tools/setup_wizard.py</code> detects OS, CPU, RAM, and GPU (<b>Apple Metal</b>, <b>NVIDIA CUDA</b>, or <b>AMD Vulkan</b>). On <code>&le; 8 GB</code> systems it disables local Ollama by default (<code>OLLAMA_ENABLED=false</code>) and routes Tier 1 to <b><code>$0.00</code> NVIDIA NIM cloud</b>; on <code>16 GB+</code> machines you can enable local Ollama with 1 click.</p>
    </td>
    <td width="50%" valign="top">
      <h3>🧠 4. 1-Click Graphify AST &amp; Strict Repo Isolation</h3>
      <p>Tapping the <b>Graphify AST Graph</b> link on <code>/dashboard</code> opens the interactive 2,606-node visualization (<code>/graphify</code> &rarr; <code>graph.html</code>). Strict isolation ensures the workstation <b>never</b> writes <code>graphify-out/</code> or tool files into your personal or private repositories.</p>
    </td>
  </tr>
</table>

---

## ⚡ 1-Command Universal Installers

### 🪟 Windows (PowerShell 7+ / Windows Terminal)
```powershell
irm https://raw.githubusercontent.com/dhurianiket/agent-workstation-setup/main/install.ps1 | iex
```

### 🍎 macOS (Apple Silicon M1/M2/M3/M4 & Intel) & 🐧 Linux
```bash
curl -fsSL https://raw.githubusercontent.com/dhurianiket/agent-workstation-setup/main/install.sh | bash
```

### 🔄 Already Cloned or Opened in Antigravity / Cursor / Claude Code?
1. **Zero-Touch Auto-Bootstrap & Universal Multi-Project Activation**:
   - Opening this cloned repository inside **Google Antigravity** (or any agent harness reading `.agents/hooks.json` / `AGENTS.md`) runs cross-platform `SessionStart` + `PreInvocation` lifecycle hooks via a zero-space launcher (`~/.agent_workstation/run_hook.sh` on macOS/Linux, `~/.agent_workstation/run_hook.cmd` on Windows) and auto-activates registered projects across the machine.
   - Automatically creates `.venv`, mirrors the runtime to `~/.agent-workstation/repo` (so even external exFAT SSDs work seamlessly with macOS `launchd`), clones & parallel-fetches all **47 repositories (`6` workers)**, builds the Graphify AST graph, registers **`55` curated sub-skills + `21` native sub-skills** globally (`~/.gemini/config/skills`, `~/.gemini/config/plugins/antigravity-workstation/skills`, `~/.claude/skills`, `~/.codex/skills`, `~/.agents/skills`, plus `~/lemo-opuscar`), wires both **`agent_workstation_mcp`** and **`context7`** (`@upstash/context7-mcp`) MCP servers, and launches the background gateway daemon on `http://127.0.0.1:8000`.
2. **Interactive Personal API Key & AWS Setup (CLI or 1-Click Web UI)**:
   ```bash
   # Option A: Run the interactive terminal wizard (prompts for your personal NVIDIA / AWS / OpenRouter / Gemini keys):
   python3 tools/setup_wizard.py

   # Option B: Open the live web dashboard and click "🔑 API Keys & Cloud" in the top-right header:
   open http://127.0.0.1:8000/dashboard
   ```
   - **Google Cloud & Gemini Carbon / Argon Integration**: Enter your `GEMINI_API_KEY` and optional `GCP_PROJECT` in `.env` or on the dashboard to access **Gemini 4 Carbon** (`gemini-4-carbon`), **Gemini 4 Argon** (`gemini-4-argon`), **Gemini 4 Ultra**, and **Gemini 3.8 Flash** with automatic credit deduction from your active Google Cloud credits.
   - **Automatic AWS Bedrock Detection**: If you are logged into AWS CLI (`aws sts get-caller-identity`), the wizard & web dashboard can automatically detect your AWS session and create a dedicated `[antigravity-workstation]` IAM profile with `AmazonBedrockFullAccess` in 1 click (supporting **Claude Opus 4.6** and **Claude Sonnet 4.6**).
   - **Zero Secret Leakage**: All personal keys are stored strictly in your local git-ignored `.env` (`0600` permissions) and protected by GitGuardian `ggshield`.

> [!TIP]
> **Automatic `git pull` Onboarding**: The setup wizard installs a `.git/hooks/post-merge` hook so every time you run `git pull`, the terminal automatically displays the **"How It Works & Quick Guide"** banner.

---

## 🔄 How It Works & How It Functions

When you type a prompt in **Antigravity chat, Claude Code, Cursor, or `orchestrate.py`** from **any project folder on your machine**, the workstation executes a closed-loop 4-stage pipeline automatically:

```mermaid
sequenceDiagram
    autonumber
    actor Dev as 👨‍💻 Developer (Any Project)
    participant Hook as ⚡ PreInvocation Hook<br/>(pre_invocation_hook.py)
    participant Skills as ✨ 47-Repo Skill Router<br/>(skill_router.py)
    participant Graph as 🧠 Graphify AST<br/>(graph.json / graph.html)
    participant GW as 🎛️ 5-Tier AI Gateway<br/>(127.0.0.1:8000/v1)
    participant Gate as 🛡️ Verification Gate<br/>(AST + R1 Critic + ggshield)

    Dev->>Hook: Submits natural-language prompt (no repo names needed)
    Hook->>Skills: Matches prompt intent across 47 repos & 749 SKILL.md files (<5ms)
    Skills-->>Hook: Returns top domain runbooks (Modern Web, Apple HIG, Supabase, Vercel, Lemo-Opuscar, Strix...)
    Hook->>Graph: Checks if workspace has graphify-out/graph.json (Isolated)
    Graph-->>Hook: Injects BFS depth=2 symbol & line locations
    Hook->>GW: Routes via model="auto" (Local GPU $0 -> Scout -> Coder -> R1 -> Carbon/Argon/Claude)
    GW-->>Dev: Streams response starting with "> ⚡ Auto-Router" telemetry banner
    Dev->>Gate: Post-edit check (py_compile + AST Constitution + DeepSeek R1 + ggshield)
    Gate-->>Dev: Verified 0 placeholders, 0 syntax errors, 0 leaked secrets
```

### 🔒 Strict Personal & Private Repository Isolation
- **Centralized Tooling (`tools/`)**: All 47 curated GitHub repositories are cloned exclusively inside the workstation's `tools/` directory (`~/.agent-workstation/repo/tools/`), with native & curated skill discovery synced globally across `~/.gemini/config/skills`, `~/.gemini/config/plugins/antigravity-workstation/skills`, `~/.claude/skills`, `~/.codex/skills`, `~/.agents/skills`, and `~/lemo-opuscar`.
- **Zero Pollution of Your Private Repos**: `orchestrate.py` and the global plugin **never** clone tools or create `graphify-out/` folders inside your personal or client repositories unless you explicitly initialize Graphify in that repository.
- **Zero Personal Identifiers**: All configuration files, manifests, and scripts use dynamic `$HOME` / `Path(__file__)` resolution and environment variables (`.env`).

---

## 💻 Hardware-Adaptive Installer & API Key Wizard

When [`tools/setup_wizard.py`](tools/setup_wizard.py) runs on any PC or Mac, it inspects your hardware (`detect_hardware_profile`) and automatically installs **Ollama** plus the optimal local coding LLM for your machine's memory and GPU:

| Detected Computer Profile | GPU Acceleration Engine | RAM Tier | Auto-Installed Local Ollama Models | Local Cost |
| :--- | :--- | :---: | :--- | :---: |
| **Lightweight Laptop / 8 GB Mac** | Cloud-First (`OLLAMA_ENABLED=false`) | $\le 8\text{ GB}$ | **Ollama disabled** (0 MB RAM) → NVIDIA NIM `nemotron-bolt` | **`$0.00`** |
| **Gaming / Creator Laptop (Windows/Linux)** | **AMD Radeon Vulkan** / **NVIDIA CUDA** | $16\text{ GB}$ | `llama3.2:1b` (Instant) + `qwen2.5-coder:7b` | **`$0.00`** |
| **Apple Silicon MacBook Air / Pro** | **Apple Metal Unified GPU** | $16\text{ GB}$ | `llama3.2:1b` + `qwen2.5-coder:7b` | **`$0.00`** |
| **RTX Workstation / MacBook Pro M-Pro/Max** | **NVIDIA RTX CUDA** / **Apple Metal** | $32\text{ GB}$ | `llama3.2:1b` + `qwen2.5-coder:14b` | **`$0.00`** |
| **Mac Studio / High-VRAM Server** | **Apple Metal Ultra** / **Multi-GPU** | $64\text{ GB}+$ | `llama3.2:1b` + `qwen2.5-coder:32b` | **`$0.00`** |

### Interactive API Key Prompt (`.env` Auto-Configuration)
During installation (or whenever you run `python tools/setup_wizard.py`), the wizard interactively prompts for optional cloud API keys—press **`Enter` to skip** any provider you don't use:

```text
========================================================================
  STEP 1: HARDWARE DETECTION & LOCAL GPU PROFILE
========================================================================
  • Operating System : Windows (AMD64)
  • Processor Cores  : 12 Logical Cores
  • System Memory    : 15.4 GB RAM
  • GPU Acceleration : AMD Radeon(TM) Graphics | Radeon RX 5500M [amd_vulkan]
  • Selected Profile : Discrete GPU Laptop -> Llama 3.2 1B (Instant) + Qwen 2.5 Coder 7B

========================================================================
  STEP 3: INTERACTIVE API KEY & CLOUD PROVIDER SETUP (.env)
========================================================================
  • OpenRouter API Key (OPENROUTER_API_KEY) [Enter to skip]: sk-or-v1-****
  • NVIDIA NIM API Key (NVIDIA_API_KEY)     [Enter to skip]: nvapi-****
  • DeepSeek API Key   (DEEPSEEK_API_KEY)   [Enter to skip]: 
  • Groq API Key       (GROQ_API_KEY)       [Enter to skip]: 
  • OpenAI API Key     (OPENAI_API_KEY)     [Enter to skip]: 
  • AWS CLI Profile    (AWS_PROFILE)        [Enter to skip]: 
  [OK] Saved configuration to .env (protected by .gitignore & ggshield)
```

---

## 📊 Why This Workstation? (Measured Live Benchmarks)

Measured across real multi-agent engineering sessions (`94,122` tokens processed across `22` orchestrated requests):

| Capability Pillar | Standard IDE Agent (Cursor / Windsurf) | Standalone CLI (Aider / Claude Code) | ⚡ Antigravity Workstation (`v3.4`) | Measured Advantage |
| :--- | :--- | :--- | :--- | :--- |
| **Token Cost & Credit Guard** | Fixed frontier billing on every turn | 1–2 static models per session | **5-Tier Smart Auto-Router** (`model="auto"`) | **`$0.0410` actual** vs `$1.9232` Opus Equiv (**97.8% saved**) |
| **Provider Resilience** | Single-vendor cloud lock-in | Fails on rate-limit or outage | **7-Provider BYOK + Fallback Cascade** | Auto-fails over to **Local GPU (`148.5ms`, `$0.00`)** |
| **Codebase Navigation** | Ephemeral grep / vector RAG | Per-session ctags repo-map | **1-Click Graphify AST Graph** (`/graphify`) | **2,510 nodes / 2,819 edges** synced in `<2s` (zero LLM cost) |
| **Domain Specialization** | Manual `@skill` or prompt pasting | Manual config per project | **Zero-Name `PreInvocation` Auto-Router** | Auto-injects **47 repos / 749 `SKILL.md` files** in `<5ms` |
| **Pre-Commit Safety Gate** | IDE lint warnings only | Optional test command | **AST Constitution + DeepSeek R1 Critic + `ggshield`** | **0 secret leaks**, 0 bare `except:`, 0 `# rest unchanged` |
| **Cross-Device Portability** | Manual setup per machine | Manual model & key config | **Hardware-Adaptive `setup_wizard.py`** | Auto-detects PC/Mac GPU, pulls right Ollama LLM & clones 47 repos |

---

## ✨ Zero-Name 47-Repo & 749-Skill Auto-Router

> [!IMPORTANT]
> **You never need to call out repository or skill names—even when working in a separate project directory.**

Every prompt is analyzed by [`tools/pre_invocation_hook.py`](tools/pre_invocation_hook.py) and [`tools/skill_router.py`](tools/skill_router.py). It matches your natural-language request against **19 weighted engineering domains**, selects the top matching `SKILL.md` runbooks round-robin across domains, and displays a 1-line verification banner at the top of every chat response:

```markdown
> ⚡ **Auto-Router**: Tier = `coder` (`Llama 3.3 70B`) | Auto Skill = `dickwu-apple-design-skill` | Activated Repos = `dickwu-apple-design-skill, emilkowalski-skills, ui-ux-pro-max-skill` | Graphify AST = `Synced`
```

### Live Auto-Routing Examples

| What You Prompt (In Any Project Folder) | Repositories Automatically Activated | Injected `SKILL.md` Runbooks |
| :--- | :--- | :--- |
| *"Audit Core Web Vitals, light-dismiss dialog accessibility, and modern CSS Baseline"* | `modern-web-guidance`, `vercel-agent-skills`, `ui-ux-pro-max-skill` | `modern-web-guidance/skills/modern-web-guidance/SKILL.md`<br/>`web-design-guidelines/SKILL.md` |
| *"Create a local programmatic studio film or React video render without cloud video costs"* | `lemo-opuscar`, `remotion-skills`, `LongCat-Video` | `lemo-opuscar/plugin/skills/lemo-opuscar/SKILL.md`<br/>`remotion-best-practices/SKILL.md` |
| *"Design a Supabase Postgres RLS policy, SQL index, and Edge Function migration"* | `supabase-agent-skills`, `agent-skills`, `context7` | `supabase-postgres-best-practices/SKILL.md` |
| *"Build a responsive macOS dashboard card with spring animations"* | `dickwu-apple-design-skill`, `emilkowalski-skills`, `ui-ux-pro-max-skill`, `hairline`, `reimagine-it` | `dickwu-apple-design-skill/SKILL.md`<br/>`emil-design-eng/SKILL.md`<br/>`ui-ux-pro-max/SKILL.md` |
| *"Search 21st.dev for a glassmorphism pricing card and get React 19 documentation"* | `magic-mcp`, `context7`, `ui-ux-pro-max-skill` | `magic-mcp/README.md`<br/>`context7/README.md`<br/>`ui-ux-pro-max/SKILL.md` |
| *"Run an interactive quiz on my AI engineering level and recommend lessons"* | `ai-engineering-from-scratch` | `skills/find-your-level/SKILL.md`<br/>`skills/learn/SKILL.md`<br/>`/find-your-level` |
| *"Perform a defensive source-first security audit and test staging against Cloudflare Turnstile"* | `cloudflare-security-audit-skill`, `scrapling`, `strix` | `skills/security-audit/SKILL.md`<br/>`skills/security-audit/ATTACK-CLASSES.md`<br/>`scrapling/agent-skill/Scrapling-Skill/SKILL.md` |
| *"Generate a quantitative market research report with Bull vs Bear debate loops"* | `TradingAgents` | `TradingAgents/README.md`<br/>`tradingagents/default_config.yaml` |
| *"Write a Golang HTTP API server and check for XSS vulnerabilities"* | `go-modern-guidelines`, `strix` | `use-modern-go/SKILL.md`<br/>`fix-security-vulnerabilities-with-strix/SKILL.md` |
| *"Audit our landing page SEO and remove AI slop from the copy"* | `open-seo` | `deslop/SKILL.md`<br/>`ai-visibility-audit/SKILL.md`<br/>`competitor-analysis/SKILL.md` |
| *"Simplify our module boundaries and generate an architecture diagram"* | `archify`, `graphify`, `rea` | `archify/SKILL.md`<br/>`simplify-codebase/SKILL.md`<br/>`graphify/skill.md` |
| *"Produce a 1080p multi-cam two-host Marathi documentary episode on Google Flow"* | `cinematic-marathi-podcast-production`, `open-higgsfield`, `LongCat-Video` | `cinematic-marathi-podcast-production/SKILL.md`<br/>`flow_1080p_2shot_production_engine.py` |

<details open>
<summary><b>📂 Click to inspect all 47 Installed Repositories + Bundled Skills by Domain (<code>47 / 47 READY</code>)</b></summary>

| Domain | Installed Repositories & Bundled Skills (`tools/` & `skills/`) | Role | Primary Capability |
| :--- | :--- | :---: | :--- |
| **Modern Web, React/Next.js, Apple HIG & Motion** | `modern-web-guidance`, `vercel-agent-skills`, `dickwu-apple-design-skill`, `emilkowalski-skills`, `ui-ux-pro-max-skill`, `reimagine-it`, `hairline`, `open-design`, `pretext`, `OpenDots`, `magic-mcp`, `context7` | UI / Web | Baseline browser APIs, CWV/INP/LCP, Vercel React patterns, Apple HIG, WWDC springs, 10,000+ 21st.dev components |
| **Supabase, Architecture & Spec Reviews** | `supabase-agent-skills`, `elephant-goldfish-model`, `graphify`, `archify`, `rea` | Data / AST | Postgres RLS & query optimization, zero-context Goldfish RFC reviews, Tree-sitter AST graphs, refactoring |
| **Agent Swarms, Curriculum, Docs & Lifecycle** | `ruflo`, `radiant`, `9router`, `agent-reach`, `openclaude`, `jcode`, `ai-engineering-from-scratch`, `agent-skills`, `anthropic-skills`, `TradingAgents` | Core / Docs | Multi-agent swarms, Playwright `webapp-testing`, `mcp-builder`, PDF/DOCX/XLSX/PPTX skills, 542-lesson AI course, 25 SDLC skills |
| **Memory & Retrospectives** | `agentmemory`, `hindsight` | Memory | Cross-session episodic recall, commit context, and automated error post-mortems |
| **Security, WAF Defense, Stealth & SEO** | `strix`, `cloudflare-security-audit-skill`, `scrapling`, `open-seo` | Security | Source-first security audits across 13 domains, autonomous OWASP pentests, Cloudflare Turnstile stealth testing, technical SEO |
| **Science, Time-Series & Go** | `scientific-agent-skills`, `timesfm`, `OpenMAIC`, `go-modern-guidelines`, `MiroFish` | Science / Go | 177+ bioinformatics/research skills, Google TimesFM forecasting, JetBrains Modern Go, digital world swarm simulation |
| **Code Cinema, Video, Podcast & Spatial** | `lemo-opuscar`, `remotion-skills`, `cinematic-marathi-podcast-production`, `open-higgsfield`, `higgsfield-video`, `LongCat-Video`, `bible-strong-avatar-lab`, `RuView`, `gods-eye-view`, `minimind` | Media / 3D | 99-style code-driven cinema (`~/lemo-opuscar`), Remotion React video, 1080p multi-cam documentary engine, spatial telemetry |

</details>

---

## 🎬 Featured Bundled Skill: `/cinematic-marathi-podcast-production` (`v4.0` Multi-Cam Engine)

Bundled directly in [`skills/cinematic-marathi-podcast-production/`](skills/cinematic-marathi-podcast-production/SKILL.md) (and automatically installed into `~/.gemini/config/skills/` on setup), this production skill + automation engine ([`flow_1080p_2shot_production_engine.py`](skills/cinematic-marathi-podcast-production/scripts/flow_1080p_2shot_production_engine.py)) automates broadcast-grade **`1080p` two-host investigative documentaries and podcasts** on **Google Flow (`Gemini Omni 1.1 Flash`)**:

- **🎥 3-Camera + B-Roll Documentary Switching**: Automatically alternates every 10-second beat across **Camera 1 (`wide_2shot`)**, **Camera 2 (`cam_a_chate_closeup` — Lead Host 85mm close-up)**, **Camera 3 (`cam_b_roohi_closeup` — Co-Host 85mm close-up)**, and **Camera 4 (`broll` — 1080p historical/scientific cutaways)**.
- **🔒 Single-Paste Base64 Plate Lock & 2-Card Top-Row Batching**: Eliminates Google Flow Masonry Row-2 DOM order swaps and duplicate-ingredient upload races.
- **✨ Broadcast Optical Detail Restoration (`CRF 16`)**: Automatically downloads **`1080p Upscaled`** clips with `CONSUMED_SIZES` anti-duplicate protection and runs FFmpeg Contrast Adaptive Sharpening (`cas=0.55,unsharp=5:5:0.75:3:3:0.35` at `-crf 16`).
- **🛡️ 4-Gate Automated QA Audit**:
  1. **Gate 1**: `1920x1080` stream & MD5 deduplication check.
  2. **Gate 2**: `1s..10s` Multi-Frame Camera-Lock Drift Audit (`MAD <= 15.0` against studio reference plates).
  3. **Gate 3**: `faster-whisper` Speech & Script Adherence Audit (catches any garbled or mismatched audio).
  4. **Gate 4**: Drift-free `1080p` Master MP4 concatenation (`aresample=async=1:first_pts=0`).

### 🛠️ Customize for Your Own Channel, Hosts, Wardrobe & Language
Anyone can customize the hosts, outfits, language (Marathi, Hindi, English, etc.), and episode directory via environment variables without modifying the engine code:

```bash
export EPISODE_DIR="./episodes/episode-01"
export PODCAST_LANGUAGE="Marathi"   # Or Hindi, English, Tamil, etc.
export WHISPER_LANG="mr"            # ISO code for faster-whisper Gate 3 QA
export HOST_A_DESC="the mature Indian man with glasses and mustache"
export HOST_B_DESC="the young Indian woman with glasses"
export CHATE_OUTFIT="a tailored midnight-indigo pinstripe blazer, pale lavender shirt, and silver-grey tie"
export ROOHI_OUTFIT="a tailored deep plum-violet structured blazer over a soft cream silk blouse"

# 1. Auto-create Google Flow project & lock duration from 8s -> 10s:
python3 skills/cinematic-marathi-podcast-production/scripts/flow_1080p_2shot_production_engine.py init_new_project

# 2. Run 3-Camera + B-Roll batch generation, 1080p optical restoration, 4-Gate QA, and Master assembly:
python3 skills/cinematic-marathi-podcast-production/scripts/flow_1080p_2shot_production_engine.py all
```

---

## 🎛️ 5-Tier Smart Auto-Routing & Credit Guard

Both `POST /v1/chat/completions` and `orchestrate.py` support `model="auto"`, routing each request to the lowest-cost tier capable of handling the task:

```mermaid
flowchart LR
    P["Incoming Prompt<br/>(model='auto')"] --> R{"Complexity<br/>Classifier"}
    R -->|"Typos / Format / Docstrings"| L["🟢 Tier 1: Local GPU<br/>Ollama ($0.00 • ~148ms)"]
    R -->|"Tests / Config / HTML / Git"| S["🔵 Tier 2: Fast Scout<br/>Llama 4 Scout ($0.08/M)"]
    R -->|"CRUD / Components / APIs"| C["🟣 Tier 3: Workhorse<br/>Llama 3.3 70B ($0.72/M)"]
    R -->|"Race Conditions / Root Cause"| D["🟠 Tier 4: Reasoner<br/>DeepSeek R1 ($1.35/M)"]
    R -->|"System Design / Security / Auth"| F["🔴 Tier 5: Frontier<br/>Carbon / Argon / Claude"]
```

### Zero-Downtime Multi-Cloud Fallback Cascade
If any cloud model encounters a rate limit, credit ceiling, or network timeout, [`invoke_model_with_fallback`](laptop_api_server.py) automatically cascades down the multi-provider chain without interrupting your coding session:

$$\text{Claude Opus 4.6} \longrightarrow \text{Gemini 4 Carbon} \longrightarrow \text{Gemini 4 Argon} \longrightarrow \text{Gemini 3.8 Flash} \longrightarrow \text{Nemotron Ultra 550B} \longrightarrow \text{Claude Sonnet 4.6} \longrightarrow \text{DeepSeek R1} \longrightarrow \text{Nemotron Lightning 30B} \longrightarrow \text{Nemotron Bolt 4B} \longrightarrow \text{Local GPU (\$0.00)}$$

| Tier | Alias | Primary Engine & Provider | Measured Latency | Cost / 1M Tokens | Ideal Workload |
| :--- | :--- | :--- | :---: | :---: | :--- |
| **Tier 1: Local Free** | `local` | `llama3.2:1b` / `qwen2.5-coder` (Local GPU) | **`148ms`** | **`$0.00`** | Docstrings, formatting, commit messages, offline mode |
| **Tier 2: Fast Scout** | `fast`, `gemini-flash`, `nemotron-bolt` | `Gemini 3.8 Flash` / `Nemotron Bolt 4B` | `~190ms` | **`$0.00`** (NVIDIA NIM) / `$0.15` (GCP) | Unit tests, config files, boilerplate, CSS tweaks |
| **Tier 3: Workhorse** | `coder`, `nemotron-lightning` | `Llama 3.3 70B` / `Nemotron Lightning 30B` | `~300ms` | **`$0.00`** (NVIDIA NIM) / `$0.72` (Bedrock) | Full-stack features, React/TS components, REST APIs |
| **Tier 4: Reasoner** | `reasoner`, `nemotron-reasoning` | `DeepSeek R1` / `Nemotron Reasoning 30B` | `~1.1s` | **`$0.00`** (NVIDIA NIM) / `$1.35` (Bedrock) | Complex debugging, concurrency, Frontier Critic review |
| **Tier 5: Frontier** | `claude`, `carbon`, `argon` | `Claude Sonnet 4.6` / `Gemini 4 Carbon` / `Gemini 4 Argon` | `~1.8s` | `$2.00 in / $8.00 out` (Carbon/Argon) | High-stakes architecture, cryptography, auth flows |
| **Tier 5+: Flagship** | `opus`, `nemotron-ultra`, `mistral-1t` | `Claude Opus 4.6` / `Nemotron 3 Ultra 550B` / `Mistral 1T` | `~2.5s` | **`$0.00`** (NVIDIA NIM) / `$15.00` (Bedrock) | Multi-repo system design, deep security audits, and complex refactors |

---

## 🌐 Interactive Command Center (`/dashboard`)

Open **`http://127.0.0.1:8000/dashboard`** (served from modular mtime-cached [`dashboard_ui.html`](dashboard_ui.html)) to monitor your machine, chat across cloud models, run safe workspace ops, read any indexed `SKILL.md` runbook, and verify live provider health:

```text
 ┌──────────────────────────────────────────────────────────────────────────────────────────────────────────┐
 │ ⚡ Antigravity Workstation v4.0     [NVIDIA $0] [Bedrock] [Ollama: OFF] [Test Providers] [API Keys]      │
 ├─────────────────────────┬─────────────────────────┬─────────────────────────┬────────────────────────────┤
 │ Mac Memory & Antigravity│ Local Ollama Shield     │ Spend & Savings         │ AST Graph & Skill Router   │
 │ 5.5 / 8.0 GB • Swap 0MB │ DISABLED (0 MB RAM)     │ $0.0410 (98% saved)     │ 749 Skills • 2,606 Nodes   │
 │ Antigravity RAM & Load  │ [Enable] [Clean Cache]  │ Reqs & Token Throughput │ Live PreInvocation Route   │
 ├─────────────────────────┴─────────────────────────┴─────────────────────────┴────────────────────────────┤
 │ [💬 AI Workbench]  [📁 Workspaces & Ops]  [🧭 Skills & Runbooks]  [🎨 UI Sandbox]  [🩺 Mac & Providers]  │
 ├───────────────────────────────┬──────────────────────────────────────────────────────────────────────────┤
 │ Persistent Chat Threads       │ Multi-Turn Cloud-First AI Chat (NVIDIA $0 / Bedrock / Auto 5-Tier)       │
 │ Model Selector & Role Presets │ Markdown Code Blocks with 1-Click [Copy] & [Preview Live] in Sandbox     │
 │ [x] Auto-Inject SKILL.md      │ Per-message model, provider, latency, token count & routed skill badges  │
 └───────────────────────────────┴──────────────────────────────────────────────────────────────────────────┘
```

#### Command Center Capabilities (`v4.0`)
- **💬 Multi-Turn AI Workbench**: Persistent `localStorage` threads, `.md` export, role presets (Coder, Debugger, Architect, UI Builder), optional automatic `SKILL.md` injection (`inject_skills: true`), 1-click code copy, and instant live HTML preview.
- **📁 Workspaces & Safe Ops Runner**: Auto-discovers registered Antigravity projects (`GET /v1/workspaces`) with git branch/dirty counts and 1-click **Git Status**, **Verify AST**, **Scan Secrets (`ggshield`)**, and **Sync Graphify** (`POST /v1/ops/run`).
- **🧭 Skills Router & Runbook Reader**: Live prompt-routing tester + searchable browser across all indexed skills (`GET /v1/skills/index`) with a full in-app `SKILL.md` viewer (`GET /v1/skills/read`, traversal-guarded).
- **🩺 Live Mac, Provider & Spend Diagnostics**: Real-time RAM/swap/CPU/Antigravity/Ollama process table (`GET /v1/system/metrics`), 1-click **Ollama Kill-Switch** (`POST /v1/system/ollama`), **AppleDouble `._*` Cache Cleanup** (`POST /v1/system/cleanup`), **Concurrent Provider Ping & Circuit Breakers** (`POST /v1/providers/test`), and model spend ledger.

### Gateway REST & Visualization Endpoints
| Endpoint | Method | Description |
| :--- | :---: | :--- |
| **`/dashboard`** | `GET` | Modular `v4.0` Workstation Command Center (`dashboard_ui.html`, mtime-cached, 15s visibility-aware polling) |
| **`/v1/telemetry/snapshot`** | `GET` | Unified gzip-compressed snapshot combining health, Mac metrics, spend, AST stats, hardware, live route, post-mortems, and repo catalog |
| **`/v1/system/metrics`** | `GET` | Live Mac/OS RAM, swap, CPU load, Antigravity memory footprint, Ollama status, and top 8 memory-consuming processes (3s cached) |
| **`/v1/system/ollama`** | `POST` | 1-click toggle (`{"enabled": false}`) that persists `OLLAMA_ENABLED`, stops Ollama processes, and disables macOS autostart |
| **`/v1/system/cleanup`** | `POST` | Removes stale macOS AppleDouble `._*` junk files from the APFS runtime mirror and clears hook/gateway caches |
| **`/v1/providers/test`** | `POST` | Concurrently probes all configured cloud providers, reports latency/billing errors (`402`/`401`), and updates 5-min circuit breakers |
| **`/v1/workspaces`** | `GET` | Lists registered Antigravity workspaces with git branch, dirty count, and Graphify AST availability |
| **`/v1/ops/run`** | `POST` | Runs safe allowlisted operations (`git_status`, `verify_ast`, `scan_secrets`, `sync_graph`) on a registered workspace |
| **`/v1/skills/index`** | `GET` | Searchable index of all installed `SKILL.md` runbooks across all curated repositories (`?q=<query>&limit=80`) |
| **`/v1/skills/read`** | `GET` | Safely reads a `SKILL.md` runbook (`?path=<rel_path>`) with strict path-traversal protection |
| **`/v1/skills/route`** | `GET` | Tests the Zero-Name 47-Repo Skill Router (`?q=<task>`) and returns tier telemetry, matched repos, and `SKILL.md` paths |
| **`/graphify`** | `GET` | **1-Click Graphify File Viewer**: Serves the interactive AST visualization (`graphify-out/graph.html`) |
| **`/graphify/report`** | `GET` | Renders the architectural God-node & community report (`graphify-out/GRAPH_REPORT.md`) |
| **`/v1/graphify/query`** | `GET` | Live AST symbol & relationship search (`?q=<symbol>`) |
| **`/v1/chat/completions`**| `POST` | OpenAI-compatible chat & SSE streaming endpoint supporting `model="auto"`, `inject_skills`, circuit breakers, and cloud-first fallback |
| **`/v1/usage`** / **`/v1/usage/reset`** | `GET` / `POST` | Persistent token & USD cost ledger (`~/.agent_workstation/usage_stats.json`) with reset endpoint |
| **`/health`** | `GET` | Live status across `bedrock`, `nvidia`, `gemini`, `openrouter`, `deepseek`, `groq`, `openai`, `ollama`, and active cooldowns |

---

## 🧠 1-Click Graphify AST Knowledge Graph (`/graphify`)

Instead of wasting tokens on blind directory greps, the workstation maintains a structural **Tree-sitter AST Knowledge Graph** (`2,510 nodes`, `2,819 edges`, `183 Leiden communities`):

1. **Tap on Graphify on `/dashboard`**: Clicking the **Graphify AST Graph** link on `http://127.0.0.1:8000/dashboard` opens `http://127.0.0.1:8000/graphify` (`graphify-out/graph.html`) directly in your browser—or click **`Report ↗`** to open `/graphify/report` (`GRAPH_REPORT.md`).
2. **Pre-Action Symbol Injection**: When `graphify-out/graph.json` is present in the workspace, `orchestrate.py` queries the AST graph (`BFS depth=2`) before running any agent so exact file paths and line numbers are injected up front.
3. **Zero-Cost Incremental Sync**: Updating the graph (`python -m graphify update .`) uses pure local AST extraction (`<2s`, `$0.00` API cost).

---

## 🔌 Model Context Protocol (MCP) Server

[`agent_workstation_mcp.py`](agent_workstation_mcp.py) exposes **9 native tools** to **Google Antigravity, Claude Code, Cursor, and Windsurf** via FastMCP:

| MCP Tool | Arguments | Purpose |
| :--- | :--- | :--- |
| **`workstation_health`** | *None* | Checks gateway health, active cloud/GPU providers, and response latency. |
| **`workstation_spend`** | *None* | Returns total requests, per-model token usage, actual spend, and USD saved vs Opus. |
| **`workstation_orchestrate`** | `task`, `model="auto"`, `agent="aider"`, `judge=False` | Runs full closed-loop orchestration (Skill Router + Graphify + Agent + AST Gate + `ggshield`). |
| **`workstation_auto_route_skills`**| `prompt` | Matches any natural-language task against the 47 repos and 749 indexed `SKILL.md` runbooks. |
| **`workstation_judge`** | *None* | Runs read-only `--judge-only` verification (AST Constitution + DeepSeek R1 Critic + `ggshield`). |
| **`workstation_scan_secrets`** | `files` *(optional)* | Scans modified working-tree files with GitGuardian (`ggshield`) to block secret leaks. |
| **`workstation_sync_graph`** | *None* | Executes `python -m graphify update .` to refresh the codebase AST knowledge graph. |
| **`workstation_query_graph`** | `query` | Traverses `graphify-out/graph.json` to locate symbols, callers, and architectural paths. |
| **`workstation_list_tools`** | *None* | Audits all 47 curated repositories in `tools/`. |

---

## 🛡️ Deterministic Verification & GitGuardian Shield

Every task executed via [`orchestrate.py`](orchestrate.py) must pass four deterministic gates before completion:

1. **Bytecode & Syntax Compilation**: Compiles modified `.py` (`py_compile`), `.json`, and `.js`/`.mjs` (`node --check`) files.
2. **Python AST Code Constitution (`inspect_python_code_constitution`)**: Parses the abstract syntax tree of modified Python files to block:
   - Bare `except:` blocks (must specify explicit `Exception` classes)
   - Mutable default arguments (`def fn(items=[]):`)
   - Lazy truncation comments (`# rest unchanged`, `// rest unchanged`, `# TODO: implement`)
3. **Frontier Critic Review (`--judge` / `--judge-only`)**: Sends the `git diff` to **DeepSeek R1** (`reasoner`) for an independent Principal Engineer verdict (`APPROVED` or `REJECTED`).
4. **GitGuardian Secret Shield (`ggshield`)**: Scans all modified files before `git commit`. Any leaked API key, AWS credential, or token immediately aborts the workflow.

---

## 🖥️ CLI Quick Reference

```bash
# 1. Interactive Hardware Detector + Ollama Model Installer + API Key Wizard + 47-Repo Sync
python3 tools/setup_wizard.py

# 2. Display "How It Works & How It Functions" Architectural Guide
python3 orchestrate.py --guide

# 3. Default Autonomous Execution (Auto-routes model tier + injects 47-Repo Skills)
python3 orchestrate.py -t "Add rate-limiting middleware with Redis fallback"

# 4. Test Zero-Name 47-Repo Skill Router on any prompt
python3 tools/skill_router.py "Design a macOS dashboard card with spring animations"

# 5. Run Read-Only Verification Gate (AST Constitution + DeepSeek R1 Critic + ggshield)
python3 orchestrate.py --judge-only

# 6. Inspect Live Token Spend & Smart-Tier Savings
python3 orchestrate.py --usage

# 7. Parallel auto-fetch updates for all 47 curated repositories
python3 tools/manage_tools.py fetch

# 8. Re-register all 47 repo skills + 21 native + 55 curated sub-skills globally
python3 tools/manage_tools.py register-skills
```

---

## 📄 License

Released under the [MIT License](LICENSE). Built for high-velocity, zero-leakage, cost-protected autonomous software engineering across Windows, macOS, and Linux.
