# Curated Tool Repositories & Bundled Skills Manifest (88 Repos + 88 Bundled Skills)

A unified catalog of all **88 curated GitHub repositories** and **88 bundled first-party portable skills** powering full-stack development, AI agent workflows (Antigravity, Hermes Agent CLI & Desktop, Claude Code, Cursor, Codex, Aider), live Exa + Tavily + Serper multi-search & Gate 0b fact-checking, 23-Engine Hybrid 9:16 Reels & 16:9 documentary production, headless Rust/Metal 3D CAD/rigging/PBR rendering, motion graphics, video reverse-engineering, source-audited blog auto-publishing, AI deception proxy & container-verified security auditing, Indian legal forensics, UI/UX engineering, and modern web compliance across your machines. Automatically cloned, updated, registered (with symlinked path-sensitive sub-skills), and indexed into **1,074 compact indexed `SKILL.md` runbooks** by `python3 tools/setup_wizard.py` and `python3 tools/manage_tools.py`.

```bash
# Audit installation status across all 88 repos & bundled skills:
python3 tools/manage_tools.py audit

# Fast parallel check for upstream updates across all 88 repos:
python3 tools/manage_tools.py check-updates

# Repair missing .git dirs, fast-forward all clean outdated repos & rebuild index:
python3 tools/manage_tools.py update

# Harvest & sanitize newly created/updated local skills (~/.gemini/config/skills -> skills/):
python3 tools/manage_tools.py sync-local-skills

# Clone or update all 88 repositories in parallel & sync global skill symlinks (incl. Hermes):
python3 tools/manage_tools.py sync

# Re-register all 88 repo skills + 88 bundled first-party skills globally (zero-duplication):
python3 tools/manage_tools.py register-skills
```

All 88 repositories reside exclusively inside `tools/` (isolated from your personal projects) and have been scanned cleanly with `ggshield` and `security_auditor.py`.

| # | Repository | Purpose | Status |
| :---: | :--- | :--- | :---: |
| 1 | [**`decolua/9router`**](https://github.com/decolua/9router) | Multi-provider AI router, web fetch, embeddings, STT/TTS, image/video generation, and 40+ LLM fallback routing. | Installed (`tools/9router`) |
| 2 | [**`ruvnet/ruflo`**](https://github.com/ruvnet/ruflo) | Enterprise multi-agent swarm orchestration, Claude Flow workflows, browser automation, and distributed agent teams. | Installed (`tools/ruflo`) |
| 3 | [**`Gitlawb/openclaude`**](https://github.com/Gitlawb/openclaude) | Open-source Claude Code CLI harness patterns, tool-use loops, and terminal agent workflows. | Installed (`tools/openclaude`) |
| 4 | [**`1jehuang/jcode`**](https://github.com/1jehuang/jcode) | High-speed Python/Rust coding agent optimization, context compression, and fast repository editing workflows. | Installed (`tools/jcode`) |
| 5 | [**`Panniantong/agent-reach`**](https://github.com/Panniantong/agent-reach) | Live internet, GitHub, X/Twitter, Reddit, YouTube, and web search/scraping capability without paid APIs. | Installed (`tools/agent-reach`) |
| 6 | [**`rohitg00/agentmemory`**](https://github.com/rohitg00/agentmemory) | Persistent cross-session episodic memory, recall, recap, and memory discipline hooks for coding agents. | Installed (`tools/agentmemory`) |
| 7 | [**`EfficientStreet/hindsight`**](https://github.com/EfficientStreet/hindsight) | Automated error post-mortem analysis, retrospective learning, and anti-regression guardrails from git commits and failures. | Installed (`tools/hindsight`) |
| 8 | [**`CopilotKit/OpenDots`**](https://github.com/CopilotKit/OpenDots) | Interactive CopilotKit generative UI canvas, visual state dots, and agentic frontend co-pilot patterns. | Installed (`tools/OpenDots`) |
| 9 | [**`templetongroup/radiant`**](https://github.com/templetongroup/radiant) | 550+ specialized domain skills covering frontend design direction, brand voice, benchmarking, inference optimization, and full-stack product engineering. | Installed (`tools/radiant`) |
| 10 | [**`wide-trace/open-higgsfield`**](https://github.com/wide-trace/open-higgsfield) | Open-source AI studio for multi-model image and video generation across 38+ generative models. | Installed (`tools/open-higgsfield`) |
| 11 | [**`navi3582/higgsfield-video`**](https://github.com/navi3582/higgsfield-video) | Automated Higgsfield AI cinematic camera motion, character consistency, and video generation scripts. | Installed (`tools/higgsfield-video`) |
| 12 | [**`meituan-longcat/LongCat-Video`**](https://github.com/meituan-longcat/LongCat-Video) | Long-context, temporally consistent AI video generation and multi-scene video continuation engine. | Installed (`tools/LongCat-Video`) |
| 13 | [**`smontlouis/bible-strong-avatar-lab`**](https://github.com/smontlouis/bible-strong-avatar-lab) | Expressive talking-head avatar synthesis, lip-sync alignment, and multi-character dialogue video production. | Installed (`tools/bible-strong-avatar-lab`) |
| 14 | [**`Graphify-Labs/graphify`**](https://github.com/Graphify-Labs/graphify) | Tree-sitter AST knowledge graph builder and query engine (`graphify query/path/explain/update`). | Installed (`tools/graphify`) |
| 15 | [**`tt-a1i/archify`**](https://github.com/tt-a1i/archify) | Software architecture simplification, module boundary auditing, test-value analysis, and clean architecture refactoring. | Installed (`tools/archify`) |
| 16 | [**`nextlevelbuilder/ui-ux-pro-max-skill`**](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) | 79+ UI style systems, color palettes, typography scales, banner design, and component polish rules for web and mobile apps. | Installed (`tools/ui-ux-pro-max-skill`) |
| 17 | [**`emilkowalski/skills`**](https://github.com/emilkowalski/skills) | Emil Kowalski's design engineering runbooks for fluid spring animations, micro-interactions, Swift/iOS polish, and animation performance. | Installed (`tools/emilkowalski-skills`) |
| 18 | [**`dickwu/apple-design-skill`**](https://github.com/dickwu/apple-design-skill) | Apple Human Interface Guidelines (HIG), macOS/iOS glassmorphism, optical typography, spring physics, and Cupertino UI patterns. | Installed (`tools/dickwu-apple-design-skill`) |
| 19 | [**`nexu-io/open-design`**](https://github.com/nexu-io/open-design) | Comprehensive creative design templates, PDF/slide layout systems, full-page visual audits, and Swiss grid typography. | Installed (`tools/open-design`) |
| 20 | [**`chenglou/pretext`**](https://github.com/chenglou/pretext) | DOM-less high-performance canvas/WebGL text layout, multiline measurement, and sub-pixel typography rendering. | Installed (`tools/pretext`) |
| 21 | [**`Kayforkind/reimagine-it`**](https://github.com/Kayforkind/reimagine-it) | Website & UI redesign engine, visual variations generator, and infographic synthesis from existing pages or wireframes. | Installed (`tools/reimagine-it`) |
| 22 | [**`lucasmarkes/hairline`**](https://github.com/lucasmarkes/hairline) | Sub-pixel 1px border, divider, and ultra-crisp layout precision patterns (`hairline-create`, `hairline-adopt`). | Installed (`tools/hairline`) |
| 23 | [**`usestrix/strix`**](https://github.com/usestrix/strix) | Autonomous OWASP Top 10 security auditing, penetration testing, vulnerability scanning, and code patch verification. | Installed (`tools/strix`) |
| 24 | [**`every-app/open-seo`**](https://github.com/every-app/open-seo) | 78+ technical SEO, AI visibility audit (`ai-visibility-audit`), keyword research, competitor analysis, and prose anti-slop (`deslop`) skills. | Installed (`tools/open-seo`) |
| 25 | [**`morluto/rea`**](https://github.com/morluto/rea) | Reverse-engineering analysis (`reverse-engineer-anything`), CI test auditing, and codebase optimization runbooks. | Installed (`tools/rea`) |
| 26 | [**`google-research/timesfm`**](https://github.com/google-research/timesfm) | Google Research TimesFM zero-shot time-series forecasting, anomaly detection, and quantitative trend prediction. | Installed (`tools/timesfm`) |
| 27 | [**`K-Dense-AI/scientific-agent-skills`**](https://github.com/K-Dense-AI/scientific-agent-skills) | 350+ scientific research, bioinformatics, genomics, cheminformatics, clinical trials, and literature analysis skills. | Installed (`tools/scientific-agent-skills`) |
| 28 | [**`THU-MAIC/OpenMAIC`**](https://github.com/THU-MAIC/OpenMAIC) | Multi-agent interactive classroom, slide-craft, pedagogical persona cloning, and educational presentation synthesis. | Installed (`tools/OpenMAIC`) |
| 29 | [**`jingyaogong/minimind`**](https://github.com/jingyaogong/minimind) | Lightweight LLM pretraining, LoRA fine-tuning, RLHF/DPO alignment, and compact PyTorch transformer architecture reference. | Installed (`tools/minimind`) |
| 30 | [**`ruvnet/RuView`**](https://github.com/ruvnet/RuView) | WiFi DensePose spatial sensing, RF pose estimation, and cognitive spatial telemetry (`cognitum-spaces`). | Installed (`tools/RuView`) |
| 31 | [**`bilawalsidhu/gods-eye-view`**](https://github.com/bilawalsidhu/gods-eye-view) | 3D geospatial telemetry, aerial scene reconstruction, and spatial visualization dashboards. | Installed (`tools/gods-eye-view`) |
| 32 | [**`JetBrains/go-modern-guidelines`**](https://github.com/JetBrains/go-modern-guidelines) | JetBrains Modern Go (`use-modern-go`) idioms, Go 1.22+ standard library routing, concurrency patterns, and zero-allocation Go engineering. | Installed (`tools/go-modern-guidelines`) |
| 33 | [**`666ghj/MiroFish`**](https://github.com/666ghj/MiroFish) | High-fidelity parallel digital world social simulation and swarm intelligence prediction engine. | Installed (`tools/MiroFish`) |
| 34 | [**`rohitg00/ai-engineering-from-scratch`**](https://github.com/rohitg00/ai-engineering-from-scratch) | 542-lesson AI engineering curriculum from raw math to mini-GPT, including interactive Claude tutor skills (`/find-your-level`, `/learn`, `/learn-mcp`). | Installed (`tools/ai-engineering-from-scratch`) |
| 35 | [**`upstash/context7`**](https://github.com/upstash/context7) | Context7 up-to-date documentation engine and MCP server for AI coding agents. Feeds live version-specific library docs. | Installed (`tools/context7`) |
| 36 | [**`21st-dev/magic-mcp`**](https://github.com/21st-dev/magic-mcp) | 21st Magic MCP server: instant access to 10,000+ production-ready React and Tailwind UI components. | Installed (`tools/magic-mcp`) |
| 37 | [**`TauricResearch/TradingAgents`**](https://github.com/TauricResearch/TradingAgents) | Multi-agent LLM financial trading and quantitative market research framework with Bull vs. Bear debate loops and risk management. | Installed (`tools/TradingAgents`) |
| 38 | [**`addyosmani/agent-skills`**](https://github.com/addyosmani/agent-skills) | Addy Osmani's 25 production-grade software lifecycle skills (`/spec`, `/plan`, `/build`, `/test`, `/constraints`, `/review`, `/webperf`, `/code-simplify`, `/ship`). | Installed (`tools/agent-skills`) |
| 39 | [**`D4Vinci/Scrapling`**](https://github.com/D4Vinci/Scrapling) | Adaptive web scraping, Cloudflare stealth engine (`StealthyFetcher`), anti-bot bypass, self-healing DOM tracking, and HTML parsing MCP server. | Installed (`tools/scrapling`) |
| 40 | [**`cloudflare/security-audit-skill`**](https://github.com/cloudflare/security-audit-skill) | Cloudflare's defensive security audit skill for source-first vulnerability review, trust boundary verification, and safe reproduction. | Installed (`tools/cloudflare-security-audit-skill`) |
| 41 | [**`google/elephant-goldfish-model`**](https://github.com/google/elephant-goldfish-model) | Google's Elephant-Goldfish Model (EGM) for spec-driven software design, brainstorm RFCs, and zero-context subagent reviews (`invoke_subagent`). | Installed (`tools/elephant-goldfish-model`) |
| 42 | [**`GoogleChrome/modern-web-guidance`**](https://github.com/GoogleChrome/modern-web-guidance) | Google Chrome, Edge, Firefox & MDN Modern Web Guidance CLI & skill suite covering Baseline web APIs, native `<dialog>`/Popover, CWV, `content-visibility`, and WCAG accessibility. | Installed (`tools/modern-web-guidance`) |
| 43 | [**`lemomo-ai/lemo-opuscar`**](https://github.com/lemomo-ai/lemo-opuscar) | Lemo-Opuscar local programmatic film studio with 99 ready-to-use visual styles rendered entirely in code (HTML5 Canvas/WebGL, Python audio, FFmpeg). Also linked at `~/lemo-opuscar`. | Installed (`tools/lemo-opuscar`) |
| 44 | [**`vercel-labs/agent-skills`**](https://github.com/vercel-labs/agent-skills) | Vercel Labs official Next.js and React engineering skills (`vercel-react-best-practices`, `vercel-composition-patterns`, `vercel-react-view-transitions`, `web-design-guidelines`). | Installed (`tools/vercel-agent-skills`) |
| 45 | [**`supabase/agent-skills`**](https://github.com/supabase/agent-skills) | Supabase official agent skills for PostgreSQL schema design, Row Level Security (RLS), query/index optimization, Auth, and Edge Functions. | Installed (`tools/supabase-agent-skills`) |
| 46 | [**`anthropics/skills`**](https://github.com/anthropics/skills) | Anthropic official agent skills suite covering Playwright `webapp-testing`, `mcp-builder`, `skill-creator`, `frontend-design`, `algorithmic-art`, and document skills (`pdf`, `docx`, `xlsx`, `pptx`). | Installed (`tools/anthropic-skills`) |
| 47 | [**`remotion-dev/skills`**](https://github.com/remotion-dev/skills) | Remotion official programmatic React video engineering skills (`remotion-best-practices`, `remotion-captions`, `remotion-render`). | Installed (`tools/remotion-skills`) |
| 48 | [**`walidboulanouar/freefall`**](https://github.com/walidboulanouar/freefall) | Open-source macOS voice + screen computer-use agent alternative to OpenAI Skydive working with any model and MCP server. | Installed (`tools/freefall`) |
| 49 | [**`0sec-labs/0security`**](https://github.com/0sec-labs/0security) | Open-source container-verified AI security agents auditing code, SBOMs, dependencies, LLMs, and MCP servers. | Installed (`tools/0security`) |
| 50 | [**`doorlessai/explainer-video`**](https://github.com/doorlessai/explainer-video) | Three.js & Canvas agent skill + MCP server recreating 100+ viral 3D/animation explainer styles (Vox, Kurzgesagt, 3Blue1Brown, Fern) at `$0` video cost. | Installed (`tools/explainer-video`) |
| 51 | [**`wrong-nebula/sculta`**](https://github.com/wrong-nebula/sculta) | 1.2 MB pure-Rust 3D B-rep CAD modeling engine & MCP server built for AI agents — lightweight alternative to headless Blender. | Installed (`tools/sculta`) |
| 52 | [**`sai2fast/zword`**](https://github.com/sai2fast/zword) | Rust binary reverse-engineering engine built for AI agents — decompiles binaries in seconds with byte-backed answers. | Installed (`tools/zword`) |
| 53 | [**`RitOnchain/awesome-free-ai-apis`**](https://github.com/RitOnchain/awesome-free-ai-apis) | Verified catalog of 89 free AI API providers, 458 free models, and up to 200K free requests/month for `$0` Cloud Credit Guard. | Installed (`tools/awesome-free-ai-apis`) |
| 54 | [**`QwinkleTee/fastsh`**](https://github.com/QwinkleTee/fastsh) | Standalone Rust native Windows 10/11 command runner, smart web distiller, and MCP server `.exe` for cross-PC Windows installs. | Installed (`tools/fastsh`) |
| 55 | [**`xikhar/pixelcore`**](https://github.com/xikhar/pixelcore) | Dedicated Agent Skill for building 2D pixel art games, palettes, and sprite animations. | Installed (`tools/pixelcore`) |
| 56 | [**`lymvista/DeskDive`**](https://github.com/lymvista/DeskDive) | Cross-platform ~10–14 MB Rust computer-use agent alternative to OpenAI Skydive (macOS/Win/Linux) with `<6 ms` capture, Gemini Live/DeepSeek support & stdio MCP. | Installed (`tools/deskdive`) |
| 57 | [**`Bndrwe/bob`**](https://github.com/Bndrwe/bob) | Single 1.22 MB dependency-free headless 3D modeler, animator & path tracer for AI agents with MCP & `sculta` integration (`189x` faster than Blender). | Installed (`tools/bob`) |
| 58 | [**`nexu-io/opentv`**](https://github.com/nexu-io/opentv) | Open-source Higgsfield & LibTV rival with 200+ viral short-drama & motion-comic templates, 19 video director skills & MCP server. | Installed (`tools/opentv`) |
| 59 | [**`Manifold-Security/chicane`**](https://github.com/Manifold-Security/chicane) | Zero-dependency Go deception reverse proxy (`0.1 ms` latency) that traps AI scanners & automated exploits in decoy records and fake credentials. | Installed (`tools/chicane`) |
| 60 | [**`TiElixir/blender-anything`**](https://github.com/TiElixir/blender-anything) | Agent skill reconstructing phone videos/photos into true-scale Blender scenes with matched camera path, lighting & exposure. | Installed (`tools/blender-anything`) |
| 61 | [**`erkamyaman/sleepytoken`**](https://github.com/erkamyaman/sleepytoken) | Native Rust overnight builder that spends leftover AI token quota turning notes and ideas into working code projects. | Installed (`tools/sleepytoken`) |
| 62 | [**`cloudspannerecosystem/spannercg`**](https://github.com/cloudspannerecosystem/spannercg) | Google Cloud compiler-verified code-graph indexer & MCP server replacing grep loops with call paths and blast-radius traversals. | Installed (`tools/spannercg`) |
| 63 | [**`JuneYaooo/rea-video`**](https://github.com/JuneYaooo/rea-video) | Shot-by-shot video reverse-engineering skill identifying live-action, AI video, 3D, 2D, stop-motion, templates, overlays, audio/SFX cues & remake plans. | Installed (`tools/rea-video`) |
| 64 | [**`wrong-nebula/jolteon`**](https://github.com/wrong-nebula/jolteon) | 1.1 MB pure-Rust/Apple Metal 3 headless 3D PBR renderer & MCP server (OpenPBR v1.1.2, AgX, OIDN3, 9-invariant `--strict` oracle). | Installed (`tools/jolteon`) |
| 65 | [**`wrong-nebula/hullyeah`**](https://github.com/wrong-nebula/hullyeah) | 1.5 MB pure-Rust/Metal headless 3D mesh conditioner, quad retopology, UV atlas packer, Normal/ORM baker & convex collision hull CLI/MCP. | Installed (`tools/hullyeah`) |
| 66 | [**`wrong-nebula/bonedry`**](https://github.com/wrong-nebula/bonedry) | 1.5 MB pure-Rust headless 3D + 2D SVG rigging, IK, XPBD cloth/hair physics, locomotion & glTF/USD/Spine/Godot animation CLI/MCP. | Installed (`tools/bonedry`) |
| 67 | [**`JamesDimachkie/make-the-film`**](https://github.com/JamesDimachkie/make-the-film) | Open-brief autonomous short-film direction skill: causal story spine, proof-first test, workprint pacing & dual QA verification. | Installed (`tools/make-the-film`) |
| 68 | [**`shefq/blendrelay-mcp`**](https://github.com/shefq/blendrelay-mcp) | Interactive Blender 4.5+ AI add-on & MCP bridge for prompt-driven modeling, mesh ops, lookdev & `.blend` checkpoints. | Installed (`tools/blendrelay-mcp`) |
| 69 | [**`Leonxlnx/cinetic`**](https://github.com/Leonxlnx/cinetic) | Cinetic Studio 3.1 programmatic motion design, kinetic typography, launch films, HarfBuzz shaping & sound-first film editing. | Installed (`tools/cinetic`) |
| 70 | [**`codesiddhant/3d-animator-lite`**](https://github.com/codesiddhant/3d-animator-lite) | Single-file Three.js + GLSL atmospheric 3D cinema shot engine (seamless 1080p30 loops; local-use-only, never harvested into `skills/`). | Installed (`tools/3d-animator-lite`) |
| 71 | [**`Moh4696/cinematic-skill`**](https://github.com/Moh4696/cinematic-skill) | Python + Skia continuous-camera documentary & vertical 9:16 Reel engine with projected GeoJSON maps, stamps & Foley. | Installed (`tools/cinematic-skill`) |
| 72 | [**`artemnovitckii/claude-animation-skills`**](https://github.com/artemnovitckii/claude-animation-skills) | 16 viral creator-style vertical 9:16 animation skills (`dan-koe`, `zach-d-films`, `vox`, `kurzgesagt`, `map-route`, `anthropic`, etc.). | Installed (`tools/claude-animation-skills`) |
| 73 | [**`arjun988/blender-skills`**](https://github.com/arjun988/blender-skills) | 95+ specialized Blender MCP production & art-direction skills (modeling, rigging, lookdev, physics, export, QA). | Installed (`tools/blender-skills`) |
| 74 | [**`img2threejs/img2threejs`**](https://github.com/img2threejs/img2threejs) | State-gated single-image procedural Three.js reconstruction & textured GLB generation with Blender cleanup & QA. | Installed (`tools/img2threejs`) |
| 75 | [**`FlashML-org/FreeVideo`**](https://github.com/FlashML-org/FreeVideo) | Open-source MiniMax H3 & CosyVoice3 AI video studio with MCP server, CLI, Python `Client` & Colab/remote GPU support. | Installed (`tools/FreeVideo`) |
| 76 | [**`alexgreensh/anidoodle`**](https://github.com/alexgreensh/anidoodle) | Code-drawn 2D & 3D illustrations, self-drawing diagrams & loops in 32 organic styles with deterministic hashing & QA. | Installed (`tools/anidoodle`) |
| 77 | [**`xikhar/papercraft`**](https://github.com/xikhar/papercraft) | Handcrafted 3D pop-up book cardstock diorama engine (9:16 Reel native) with physical creases, shadows & paper foley. | Installed (`tools/papercraft`) |
| 78 | [**`Vincentwei1021/mg-styles-15`**](https://github.com/Vincentwei1021/mg-styles-15) | 15 runnable motion-graphics (MG) visual styles with complete source code, audio helpers & prompts. | Installed (`tools/mg-styles-15`) |
| 79 | [**`LottieFiles/motion-design-skill`**](https://github.com/LottieFiles/motion-design-skill) | LottieFiles universal motion-director skill: 8-step choreography, 3-layer hierarchy, easing tables & Disney 12 principles. | Installed (`tools/motion-design-skill`) |
| 80 | [**`iart-ai/motion-skills`**](https://github.com/iart-ai/motion-skills) | iArt 10-skill motion graphics & script-matched B-roll pack (`talking-head-b-roll`, `animated-infographic`, `chart-animation`, etc.). | Installed (`tools/motion-skills`) |
| 81 | [**`Nutlope/hallmark`**](https://github.com/Nutlope/hallmark) | Together AI's anti-AI-slop design skill (MIT) with 50 curated editorial themes, typography, dark-mode & data-viz bars. | Installed (`tools/hallmark`) |
| 82 | [**`heygen-com/hyperframes`**](https://github.com/heygen-com/hyperframes) | HeyGen HTML-to-MP4 programmatic video studio with 30 motion/editing skills (`seam-craft`, `cut-the-curve`, `oversized-cursor`). | Installed (`tools/hyperframes`) |
| 83 | [**`kajisho5/ffmpeg-skill`**](https://github.com/kajisho5/ffmpeg-skill) | Self-verifying one-command FFmpeg audio/video editing skill (cut, join, face-tracked 9:16 crop, captions, loudness, noise removal). | Installed (`tools/ffmpeg-skill`) |
| 84 | [**`alchaincyf/huashu-motion`**](https://github.com/alchaincyf/huashu-motion) | Editable code-driven motion graphics, launch videos & explainers where you refine individual frames directly. | Installed (`tools/huashu-motion`) |
| 85 | [**`academa-labs/manimgx`**](https://github.com/academa-labs/manimgx) | Python mathematical & 3D animation skill with ManimGX covering scene authoring, layout inspection & video export. | Installed (`tools/manimgx`) |
| 86 | [**`echris6/motion-video-kit`**](https://github.com/echris6/motion-video-kit) | Commercial launch-film production kit (`business-motion-film`) using AI footage, HTML/GSAP motion, Three.js & critic-loop QA. | Installed (`tools/motion-video-kit`) |
| 87 | [**`Tejashmakwana/motionmaxxing`**](https://github.com/Tejashmakwana/motionmaxxing) | Senior-grade motion-graphics director with seek-safe GSAP runtime, brand capture, voice/score cuts & `look.py`/`lint.mjs` QA. | Installed (`tools/motionmaxxing`) |
| 88 | [**`openfilm/openfilm`**](https://github.com/openfilm/openfilm) | OpenFilm web-page-as-video studio (`film.html`) for motion graphics, launch films, explainers & timeline/editor integrations. | Installed (`tools/openfilm`) |

---

## Bundled First-Party & Custom Workstation Skills (`skills/` — 88 Portable Skills)

All 88 skills stored in `skills/` are automatically sanitized for cross-PC portability (zero hardcoded machine paths or credentials) and auto-registered on any fresh Windows/macOS/Linux machine into `~/.gemini/config/plugins/antigravity-workstation/skills/` (plus `~/.claude/skills`, `~/.codex/skills`, and `~/.hermes/antigravity-skills/`, skipping duplicates if a local override exists in `~/.gemini/config/skills/`).

### Featured Custom & Newly Bundled Skills (`v4.7`, `v4.6`, `v4.5`, `v4.4`, `v4.3` & `v4.2`)

| Skill | Version / Scope | Purpose | Location |
| :--- | :---: | :--- | :--- |
| **`cinematic-film`** | 33 files (Skia Python + 9:16) | Narrated cinematic documentaries & explainers in pure code plus new `scripts/reel_cutaway_9x16.py` vertical 9:16 cutaway renderer (maps, PaperDoc swipes, verdict stamps). | `skills/cinematic-film/` |
| **`motion-video`** | 17 files (HTML/Python) | Reference-matched frame-exact motion graphics engine that measures reference video timing frame-by-frame, renders MP4, and runs visual QA comparison. | `skills/motion-video/` |
| **`stage-type-motion`** | 17 files (OFL fonts) | Stage-set kinetic typography engine turning any script into lit stage worlds with sliced slab keywords, hero props, whip/glitch cuts & synced SFX. | `skills/stage-type-motion/` |
| **`story-reel`** | 6 files (1440×2560 JS) | Vertical 9:16 warm-paper Instagram reel kit (60 fps plain JS, zero GPU) with word-synced typography and real Snell's-law optical glass refraction. | `skills/story-reel/` |
| **`rea-video`** | 15 files (`JuneYaooo/rea-video`) | Shot-by-shot video reverse-engineering runbook classifying footage/AI/3D/2D/templates, overlays, SFX cues, and executable remake blueprints. | `skills/rea-video/` |
| **`explainer-video`** | 11 files (`doorlessai/explainer-video`) | Portable standalone skill copy of the 133-template Three.js/Canvas explainer studio (`16:9` & `9:16`, thumbnails, Foley, `-14 LUFS`, dual-aspect QA). | `skills/explainer-video/` |
| **`find-skills`** | `vercel-labs/skills` (MIT, refreshed) | Discovers and installs vetted agent skills from `skills.sh` and the open agent skills ecosystem via `npx skills`. Promoted in `.agents/skills/`. | `skills/find-skills/` |
| **`aegis-motion-3d-director`** | `v18.2` (23-Engine Hybrid) | 23-Engine Zero-Drift `ProTransitionCraft` & Script-Matched B-Roll 3D Director: Veo 3.1 Lite × 9:16 `cinematic-film` × Manim/`anidoodle`/`papercraft`/`jolteon` PBR × live-handle VFX × `Lyria 4`. Promoted in `.agents/skills/`. | `skills/aegis-motion-3d-director/` |
| **`aegis-script-writer`** | `v9.0` (14-Engine Blueprint) | High-retention Hindi/Hinglish Reel script writer (`v9.0`) enforcing per-beat `visual_engine` blueprinting (`10–14` beats, `55–89s`), 3-hook competition, `2.9–3.7 WPS`, and 6-check audit. Promoted in `.agents/skills/`. | `skills/aegis-script-writer/` |
| **`aegis-blog-autopublisher`** | `v2.0` (3 files) | Research, Gate-0/Gate-1 audit, Nano Banana 3 visual upgrade, and deploy source-audited Medical AI, AI & Tech, AI Concepts, India Health & Daily Briefs to `blog.aegishealthai.co.in`. Promoted in `.agents/skills/`. | `skills/aegis-blog-autopublisher/` |
| **`exa-tavily-serper-search`** | `v4.4` (CLI + MCP + API) | First-class multi-engine live web search (pooled HTTP Keep-Alive), Tavily URL extraction, live GitHub repo verifier, and Gate 0b fact-checker (`tools/multi_search.py`, `workstation_web_search`, `workstation_fact_check`, `/v1/search/*`). Promoted in `.agents/skills/`. | `skills/exa-tavily-serper-search/` |
| **`aegis-health-ai-reels-engine`** | `v18.2` (31 files) | Autonomous 5-Reels/Day 23-Engine Zero-Drift Hybrid Studio adding `aegis_reel_forensic_qa.py`, `aegis_sfx_peak_engine.py`, `manim_rembg_broll_studio.py`, `v181_protransition_hybrid_engine.py`, and `v182_23engine_hybrid_studio.py`. Promoted in `.agents/skills/`. | `skills/aegis-health-ai-reels-engine/` |
| **`cinematic-marathi-podcast-production`** | `v6.2` (2 files) | Natural-skin 1080p Marathi documentary & two-host podcast automation engine on Google Flow with Nano Banana 3 character sheets, Credit-Optimal Hybrid `10s / 15s` duration switching, 3-camera + B-Roll switching, and 4-gate QA. | `skills/cinematic-marathi-podcast-production/` |
| **`build-with-exa`** | `v0.3.0` (14 files) | Canonical Exa neural web search, contents/highlights extraction, agentic search patterns, and `exa-cli` integration. | `skills/build-with-exa/` |
| **`tavily-search`** / **`tavily-research`** / **`tavily-monitor`** | Suite (8 files) | Tavily real-time web search, primary-source URL extraction, deep multi-step research synthesis, and continuous web monitoring. | `skills/tavily-*/` |
| **`cpp-presentation-generator`** | Full Suite (16 files) | Academic and technical `.pptx` slide-deck generator with layout rules, diagrams, and clean typography. | `skills/cpp-presentation-generator/` |
| **`indian-legal-case-analyzer`** + 5 Legal Skills | 6-Skill Suite | Indian High Court/Supreme Court case analysis, Arbitration Act 1996 strategy, Copyright/Trademark IP litigation, BSA 2023 Sec 63 / Sec 65B digital forensics, red-team forensics, and CPC/Limitation procedural checks. | `skills/indian-*/` |
| **`prp-context-engineering`** | 6 files | Product Requirement Prompt (PRP) framework for one-pass, high-accuracy AI implementation. | `skills/prp-context-engineering/` |
| **`vibe-workflow-5-stage`** | 6 files | Structured 5-stage PRD → Architecture → Tech Design → Implementation → Verification MVP engineering workflow. | `skills/vibe-workflow-5-stage/` |
| **`android-cli`** | 3 files | Android SDK, `sdkmanager`, `avdmanager`, emulator automation, and `adb` / `logcat` CLI workflows. | `skills/android-cli/` |

In addition, `skills/` bundles 61 core engineering, SDLC, security, UI/UX, architecture, and curriculum skills (including `agent-orchestrator`, `workstation-auto-router`, `frontend-design`, `apple-design`, `supabase-postgres-best-practices`, `vercel-react-best-practices`, `cloudflare-security-audit`, `egm-*`, `remotion-*`, and `aie-*`) so every new installation is immediately productive out of the box.
