#!/usr/bin/env python3
"""
tools/manage_tools.py
Automated Manager, Skill Registrar & Auditor for Master AI Developer Tools.
1. Clones, verifies, and audits all 32 curated tools in parallel with automatic retry.
2. Automatically registers every single one of the 32 repositories as a native Antigravity
   Skill (`SKILL.md`) in `~/.gemini/config/skills/`, `~/.gemini/config/plugins/antigravity-workstation/skills/`,
   and `.agents/skills/` so Antigravity IDE natively discovers and activates all 32 repos.
"""

import json
import os
import re
import sys
import subprocess
import shutil
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Dict, List, Tuple, Optional, Any

TOOLS_DIR = Path(__file__).parent.resolve()
REPO_ROOT = TOOLS_DIR.parent

CURATED_REPOS: List[Tuple[str, str]] = [
    # Agent Harnesses & Memory
    ("9router", "https://github.com/decolua/9router"),
    ("ruflo", "https://github.com/ruvnet/ruflo"),
    ("openclaude", "https://github.com/Gitlawb/openclaude"),
    ("jcode", "https://github.com/1jehuang/jcode"),
    ("agent-reach", "https://github.com/Panniantong/agent-reach"),
    ("agentmemory", "https://github.com/rohitg00/agentmemory"),
    ("hindsight", "https://github.com/EfficientStreet/hindsight"),
    ("OpenDots", "https://github.com/CopilotKit/OpenDots"),
    ("radiant", "https://github.com/templetongroup/radiant"),

    # Media & Video
    ("open-higgsfield", "https://github.com/wide-trace/open-higgsfield"),
    ("higgsfield-video", "https://github.com/navi3582/higgsfield-video"),
    ("LongCat-Video", "https://github.com/meituan-longcat/LongCat-Video"),
    ("bible-strong-avatar-lab", "https://github.com/smontlouis/bible-strong-avatar-lab"),

    # UI/UX & Design Architecture
    ("graphify", "https://github.com/Graphify-Labs/graphify"),
    ("archify", "https://github.com/tt-a1i/archify"),
    ("ui-ux-pro-max-skill", "https://github.com/nextlevelbuilder/ui-ux-pro-max-skill"),
    ("emilkowalski-skills", "https://github.com/emilkowalski/skills"),
    ("dickwu-apple-design-skill", "https://github.com/dickwu/apple-design-skill"),
    ("open-design", "https://github.com/nexu-io/open-design"),
    ("pretext", "https://github.com/chenglou/pretext"),
    ("reimagine-it", "https://github.com/Kayforkind/reimagine-it"),
    ("hairline", "https://github.com/lucasmarkes/hairline"),

    # Security, Research & Domain Specialization
    ("strix", "https://github.com/usestrix/strix"),
    ("open-seo", "https://github.com/every-app/open-seo"),
    ("rea", "https://github.com/morluto/rea"),
    ("timesfm", "https://github.com/google-research/timesfm"),
    ("scientific-agent-skills", "https://github.com/K-Dense-AI/scientific-agent-skills"),
    ("OpenMAIC", "https://github.com/THU-MAIC/OpenMAIC"),
    ("minimind", "https://github.com/jingyaogong/minimind"),
    ("RuView", "https://github.com/ruvnet/RuView"),
    ("gods-eye-view", "https://github.com/bilawalsidhu/gods-eye-view"),
    ("go-modern-guidelines", "https://github.com/JetBrains/go-modern-guidelines"),
    ("MiroFish", "https://github.com/666ghj/MiroFish"),
    ("ai-engineering-from-scratch", "https://github.com/rohitg00/ai-engineering-from-scratch"),
    ("context7", "https://github.com/upstash/context7"),
    ("magic-mcp", "https://github.com/21st-dev/magic-mcp"),
    ("TradingAgents", "https://github.com/TauricResearch/TradingAgents"),
    ("agent-skills", "https://github.com/addyosmani/agent-skills"),
    ("scrapling", "https://github.com/D4Vinci/Scrapling"),
    ("cloudflare-security-audit-skill", "https://github.com/cloudflare/security-audit-skill"),
    ("elephant-goldfish-model", "https://github.com/google/elephant-goldfish-model"),

    # Modern Web, Programmatic Cinema & Official Ecosystem Skills
    ("modern-web-guidance", "https://github.com/GoogleChrome/modern-web-guidance"),
    ("lemo-opuscar", "https://github.com/lemomo-ai/lemo-opuscar"),
    ("vercel-agent-skills", "https://github.com/vercel-labs/agent-skills"),
    ("supabase-agent-skills", "https://github.com/supabase/agent-skills"),
    ("anthropic-skills", "https://github.com/anthropics/skills"),
    ("remotion-skills", "https://github.com/remotion-dev/skills"),

    # Dec 2026 AI Daily Brief Breakout Tools (Computer-Use, Container Security, 3D/Explainer Skills & Free APIs)
    ("freefall", "https://github.com/walidboulanouar/freefall"),
    ("0security", "https://github.com/0sec-labs/0security"),
    ("explainer-video", "https://github.com/doorlessai/explainer-video"),
    ("sculta", "https://github.com/wrong-nebula/sculta"),
    ("zword", "https://github.com/sai2fast/zword"),
    ("awesome-free-ai-apis", "https://github.com/RitOnchain/awesome-free-ai-apis"),
    ("fastsh", "https://github.com/QwinkleTee/fastsh"),
    ("pixelcore", "https://github.com/xikhar/pixelcore"),

    # Dec 17-22 2026 AI Daily Brief Breakout Tools (Cross-Platform Computer-Use, 3D/Video, AI Deception Proxy & Code Graph)
    ("deskdive", "https://github.com/lymvista/DeskDive"),
    ("bob", "https://github.com/Bndrwe/bob"),
    ("opentv", "https://github.com/nexu-io/opentv"),
    ("chicane", "https://github.com/Manifold-Security/chicane"),
    ("blender-anything", "https://github.com/TiElixir/blender-anything"),
    ("sleepytoken", "https://github.com/erkamyaman/sleepytoken"),
    ("spannercg", "https://github.com/cloudspannerecosystem/spannercg"),
    ("rea-video", "https://github.com/JuneYaooo/rea-video"),

    # Dec 30 2026 Multi-Engine 3D, Headless PBR, Cinema & Animation Studio Suite (All 14 Global Engines)
    ("jolteon", "https://github.com/wrong-nebula/jolteon"),
    ("hullyeah", "https://github.com/wrong-nebula/hullyeah"),
    ("bonedry", "https://github.com/wrong-nebula/bonedry"),
    ("make-the-film", "https://github.com/JamesDimachkie/make-the-film"),
    ("blendrelay-mcp", "https://github.com/shefq/blendrelay-mcp"),
    ("cinetic", "https://github.com/Leonxlnx/cinetic"),
    ("3d-animator-lite", "https://github.com/codesiddhant/3d-animator-lite"),
    ("cinematic-skill", "https://github.com/Moh4696/cinematic-skill"),
    ("claude-animation-skills", "https://github.com/artemnovitckii/claude-animation-skills"),
    ("blender-skills", "https://github.com/arjun988/blender-skills"),
    ("img2threejs", "https://github.com/img2threejs/img2threejs"),
    ("FreeVideo", "https://github.com/FlashML-org/FreeVideo"),

    # Dec 30 2026 Late Edition — Motion Graphics, Script-Matched B-Roll, Pop-Up Papercraft, Anidoodle & Anti-Slop Suite
    ("anidoodle", "https://github.com/alexgreensh/anidoodle"),
    ("papercraft", "https://github.com/xikhar/papercraft"),
    ("mg-styles-15", "https://github.com/Vincentwei1021/mg-styles-15"),
    ("motion-design-skill", "https://github.com/LottieFiles/motion-design-skill"),
    ("motion-skills", "https://github.com/iart-ai/motion-skills"),
    ("hallmark", "https://github.com/Nutlope/hallmark"),
    ("hyperframes", "https://github.com/heygen-com/hyperframes"),

    # Dec 31 2026 Motion, Video Engineering, ManimGX & OpenFilm Suite
    ("ffmpeg-skill", "https://github.com/kajisho5/ffmpeg-skill"),
    ("huashu-motion", "https://github.com/alchaincyf/huashu-motion"),
    ("manimgx", "https://github.com/academa-labs/manimgx"),
    ("motion-video-kit", "https://github.com/echris6/motion-video-kit"),
    ("motionmaxxing", "https://github.com/Tejashmakwana/motionmaxxing"),
    ("openfilm", "https://github.com/openfilm/openfilm"),

    # Jan 01 2027 Free MIT / Commercial-Use UI, Motion, Agent Apps & Charts Suite (Studio Top 3: transitions-dev, arc-ui, beui)
    ("affectui", "https://github.com/flohoeller/affectui"),
    ("libraries-dev", "https://github.com/Jakubantalik/Libraries.dev"),
    ("bencho", "https://github.com/cabralorenzo/bencho"),
    ("boardui", "https://github.com/BoardUI/boardui"),
    ("beui", "https://github.com/starc007/ui-components"),
    ("transitions-dev", "https://github.com/Jakubantalik/transitions.dev"),
    ("arc-ui", "https://github.com/kuratlielia/arc-library"),
    ("evilcharts", "https://github.com/legions-developer/evilcharts"),

    # Jan 01 2027 Late Edition — Vector Explainer, Particle Effects & Lightweight Lottie Web Suite
    ("motion-canvas", "https://github.com/motion-canvas/motion-canvas"),
    ("proton", "https://github.com/drawcall/Proton"),
    ("lottie-web", "https://github.com/airbnb/lottie-web"),

    # Jan 01 2027 Shaders, AI Motion UI & Animated Component Suite (Free / Apache-2.0 / MIT Tiers)
    ("paper-shaders", "https://github.com/paper-design/shaders"),
    ("orbui", "https://github.com/designeraashish/orbui"),
    ("originkit", "https://github.com/vellum-ai/originkit"),

    # Jan 02 2027 Anti-AI-Slop Design Audit, 3D Web Effects & Claude Design Prompts Suite
    ("unslop", "https://github.com/heydamir/unslop"),
    ("impeccable", "https://github.com/pbakaus/impeccable"),
    ("atropos", "https://github.com/nolimits4web/atropos"),
    ("vanta", "https://github.com/tengbao/vanta"),
    ("awesome-claude-design", "https://github.com/rohitg00/awesome-claude-design"),
]

REPO_SKILL_DESCRIPTIONS: Dict[str, str] = {
    "9router": "Multi-provider AI router, web fetch, embeddings, STT/TTS, image/video generation, and 40+ LLM fallback routing. Activate when configuring model routers, API gateways, or multi-provider LLM fallbacks.",
    "ruflo": "Enterprise multi-agent swarm orchestration, Claude Flow workflows, browser automation, and distributed agent teams. Activate when coordinating multi-agent swarms or parallel agent pipelines.",
    "openclaude": "Open-source Claude Code CLI harness patterns, tool-use loops, and terminal agent workflows. Activate when building or debugging CLI coding agents.",
    "jcode": "High-speed Python/Rust coding agent optimization, context compression, and fast repository editing workflows. Activate when optimizing agent execution speed or token efficiency.",
    "agent-reach": "Live internet, GitHub, X/Twitter, Reddit, YouTube, and web search/scraping capability for AI agents without paid APIs. Activate when searching external web sources, social media, or GitHub repos.",
    "agentmemory": "Persistent cross-session episodic memory, recall, recap, and memory discipline hooks for coding agents. Activate when storing or recalling project decisions, user preferences, or session history.",
    "hindsight": "Automated error post-mortem analysis, retrospective learning, and anti-regression guardrails from git commits and failures. Activate after debugging errors or conducting retrospectives.",
    "OpenDots": "Interactive CopilotKit generative UI canvas, visual state dots, and agentic frontend co-pilot patterns. Activate when building interactive agent UIs or CopilotKit integrations.",
    "radiant": "550+ specialized domain skills covering frontend design direction, brand voice, benchmarking, inference optimization, and full-stack product engineering. Activate for product engineering and benchmarking.",
    "open-higgsfield": "Open-source AI studio for multi-model image and video generation across 38+ generative models. Activate when building or running image-to-video and text-to-video pipelines.",
    "higgsfield-video": "Automated Higgsfield AI cinematic camera motion, character consistency, and video generation scripts. Activate for cinematic AI video synthesis.",
    "LongCat-Video": "Long-context, temporally consistent AI video generation and multi-scene video continuation engine. Activate when generating long-form AI video sequences.",
    "bible-strong-avatar-lab": "Expressive talking-head avatar synthesis, lip-sync alignment, and multi-character dialogue video production. Activate for avatar lip-sync or two-host video generation.",
    "graphify": "Tree-sitter AST knowledge graph builder and query engine (`graphify query/path/explain/update`). Activate for codebase architecture navigation, dependency analysis, and AST symbol lookup.",
    "archify": "Software architecture simplification, module boundary auditing, test-value analysis, and clean architecture refactoring (`simplify-codebase`). Activate when refactoring or simplifying architecture.",
    "ui-ux-pro-max-skill": "79+ UI style systems, color palettes, typography scales, banner design, and component polish rules for web and mobile apps. Activate on any UI/UX design, dashboard, or styling task.",
    "emilkowalski-skills": "Emil Kowalski's design engineering runbooks for fluid spring animations, micro-interactions, Swift/iOS polish, and animation performance. Activate when building animations, transitions, or polished UI.",
    "dickwu-apple-design-skill": "Apple Human Interface Guidelines (HIG), macOS/iOS glassmorphism, optical typography, spring physics, and Cupertino UI patterns. Activate when designing Apple-style macOS, iOS, or web interfaces.",
    "open-design": "Comprehensive creative design templates, PDF/slide layout systems, full-page visual audits, and Swiss grid typography. Activate for creative layouts, presentations, and visual design.",
    "pretext": "DOM-less high-performance canvas/WebGL text layout, multiline measurement, and sub-pixel typography rendering. Activate when optimizing text rendering or canvas layouts.",
    "reimagine-it": "Website & UI redesign engine, visual variations generator, and infographic synthesis from existing pages or wireframes. Activate when redesigning existing screens, landing pages, or infographics.",
    "hairline": "Sub-pixel 1px border, divider, and ultra-crisp layout precision patterns (`hairline-create`, `hairline-adopt`). Activate when polishing borders, grids, and high-DPI UI alignment.",
    "strix": "Autonomous OWASP Top 10 security auditing, penetration testing, vulnerability scanning, and code patch verification (`owasp-top-10-testing`, `find-security-vulnerabilities-in-code`). Activate on any security, auth, or vulnerability task.",
    "open-seo": "78+ technical SEO, AI visibility audit (`ai-visibility-audit`), keyword research, competitor analysis, and prose anti-slop (`deslop`) skills. Activate on SEO, copywriting, landing pages, or content polish.",
    "rea": "Reverse-engineering analysis (`reverse-engineer-anything`), CI test auditing, and codebase optimization runbooks. Activate when auditing unfamiliar repositories, binaries, or CI pipelines.",
    "timesfm": "Google Research TimesFM zero-shot time-series forecasting, anomaly detection, and quantitative trend prediction. Activate for forecasting, metrics prediction, or time-series analysis.",
    "scientific-agent-skills": "350+ scientific research, bioinformatics, genomics, cheminformatics, clinical trials, and literature analysis skills. Activate for scientific computing, biology, chemistry, or academic research.",
    "OpenMAIC": "Multi-agent interactive classroom, slide-craft, pedagogical persona cloning, and educational presentation synthesis. Activate when building educational content, slides, or tutoring agents.",
    "minimind": "Lightweight LLM pretraining, LoRA fine-tuning, RLHF/DPO alignment, and compact PyTorch transformer architecture reference. Activate for LLM training, fine-tuning, or PyTorch model code.",
    "RuView": "WiFi DensePose spatial sensing, RF pose estimation, and cognitive spatial telemetry (`cognitum-spaces`). Activate for spatial sensing, signal processing, or hardware telemetry tasks.",
    "gods-eye-view": "3D geospatial telemetry, aerial scene reconstruction, and spatial visualization dashboards. Activate for 3D mapping, WebGL/Three.js spatial views, or geospatial visualization.",
    "go-modern-guidelines": "JetBrains Modern Go (`use-modern-go`) idioms, Go 1.22+ standard library routing, concurrency patterns, and zero-allocation Go engineering. Activate whenever writing or reviewing Go (Golang) code.",
    "MiroFish": "High-fidelity parallel digital world social simulation and swarm intelligence prediction engine. Simulates public opinion dynamics, policy outcomes, and counterfactual events via multi-agent OASIS environment.",
    "ai-engineering-from-scratch": "542-lesson AI engineering curriculum from raw math to mini-GPT, including interactive Claude tutor skills (/find-your-level, /learn, /learn-mcp). Activate for AI engineering education, model pretraining guides, or placement assessment.",
    "context7": "Context7 up-to-date documentation engine and MCP server for AI coding agents. Feeds real-time, version-specific library docs (React, Next.js, Cloudflare, Supabase) to prevent hallucinated or deprecated APIs.",
    "magic-mcp": "21st Magic MCP server: instant access to 10,000+ production-ready React and Tailwind UI components with AI component generation directly in your coding agent.",
    "TradingAgents": "Multi-agent LLM financial trading and quantitative market research framework. Parallel analyst teams (fundamentals, sentiment, technicals) with Bull vs. Bear debate loops and risk management.",
    "agent-skills": "Addy Osmani's 25 production-grade software lifecycle skills for AI coding agents: /spec, /plan, /build, /test, /constraints, /review, /webperf, /code-simplify, and /ship.",
    "scrapling": "Adaptive web scraping, Cloudflare stealth engine (StealthyFetcher), anti-bot bypass, self-healing DOM tracking, and high-speed HTML parsing MCP server. Activate for web scraping, anti-bot handling, or WAF defense testing.",
    "cloudflare-security-audit-skill": "Cloudflare's defensive security audit skill for source-first vulnerability review, trust boundary verification, attack surface mapping, and safe reproduction across APIs, web apps, and daemons. Activate for security audits, pen tests, or vulnerability research.",
    "elephant-goldfish-model": "Google's Elephant-Goldfish Model (EGM) for spec-driven software design, brainstorm RFCs, and zero-context subagent reviews. Spawns fresh Goldfish reviewers via invoke_subagent to expose blind spots, missing assumptions, and architectural drift.",
    "modern-web-guidance": "Google Chrome, Edge, Firefox & MDN Modern Web Guidance CLI & skill suite covering Baseline web APIs, native <dialog>/Popover, Core Web Vitals (INP/LCP/CLS), content-visibility, container queries, View Transitions, and WCAG accessibility.",
    "lemo-opuscar": "Lemo-Opuscar local programmatic film studio with 99 ready-to-use visual styles rendered entirely in code (HTML5 Canvas/WebGL, Python audio, FFmpeg) without cloud video models.",
    "vercel-agent-skills": "Vercel Labs official Next.js and React engineering skills including react-best-practices, composition-patterns, react-view-transitions, web-design-guidelines, and vercel-optimize.",
    "supabase-agent-skills": "Supabase official agent skills for PostgreSQL schema design, Row Level Security (RLS), query/index optimization, Auth, Edge Functions, and vector search.",
    "anthropic-skills": "Anthropic official agent skills suite covering Playwright webapp-testing, mcp-builder, skill-creator, frontend-design, algorithmic-art, and document generation (pdf, docx, xlsx, pptx).",
    "remotion-skills": "Remotion official programmatic React video engineering skills including remotion-best-practices, remotion-captions, and remotion-render.",
    "freefall": "Open-source macOS voice + screen computer-use agent alternative to OpenAI Skydive working with any model and MCP server. Activate for hands-free voice computer control or macOS UI automation.",
    "0security": "Open-source container-verified AI security agents auditing code, SBOMs, dependencies, LLMs, and MCP servers. Activate for security verification, CVE hunting, or MCP red-teaming.",
    "explainer-video": "Three.js and Canvas agent skill + MCP server recreating 100+ viral YouTube 3D and animation explainer styles (Vox, Kurzgesagt, 3Blue1Brown, Fern) at $0 video cost. Activate for 3D B-Roll or explainer video synthesis.",
    "sculta": "1.2 MB pure-Rust 3D B-rep CAD modeling engine and MCP server built for AI agents — lightweight alternative to headless Blender with minimal RAM usage.",
    "zword": "Rust binary reverse-engineering engine built for AI agents that decompiles whole binaries in seconds with byte-backed answers.",
    "awesome-free-ai-apis": "Curated, verified directory of 89 free AI API providers, 458 free models, and up to 200K free requests/month supporting $0 Cloud Credit Guard.",
    "fastsh": "Standalone Rust native Windows 10/11 command runner, smart web distiller, and MCP server executable for fast cross-PC Windows workflows.",
    "pixelcore": "Dedicated Agent Skill for building 2D pixel art games, palettes, and sprite animations.",
    "deskdive": "Cross-platform ~10-14 MB Rust computer-use agent alternative to OpenAI Skydive (macOS/Win/Linux) with <6 ms capture, Gemini Live/DeepSeek support, and stdio MCP server.",
    "bob": "Single 1.22 MB dependency-free headless 3D modeling, animation, and photoreal path tracer for AI agents with MCP server and native sculta integration (189x faster than Blender).",
    "opentv": "Open-source Higgsfield & LibTV rival with 200+ viral short-drama and motion-comic templates, 19 video director skills, and MCP server for coding agents.",
    "chicane": "Zero-dependency Go reverse deception proxy (0.1 ms latency, no LLM on hot path) that traps AI scanners and automated exploits in decoy records and fake credentials.",
    "blender-anything": "Agent skill that reconstructs phone videos or overlapping photos into true-scale Blender scenes with matched camera path, lighting, and exposure.",
    "sleepytoken": "Native Rust overnight builder that spends leftover AI token quota turning notes and ideas into working code projects.",
    "spannercg": "Google Cloud compiler-verified code-graph indexer and MCP server replacing repetitive grep loops with exact call paths and blast-radius traversals.",
    "rea-video": "Shot-by-shot video reverse-engineering skill identifying live-action, AI video, 3D, 2D, stop-motion, templates, overlays, audio/SFX cues, and remake plans.",
    "jolteon": "1.1 MB pure-Rust/Apple Metal 3 headless 3D PBR renderer & MCP server (`jolteon` / `jolteon-mcp`) with realtime, fast (EEVEE-Lite), and pt (Cycles-Lite) engines, OpenPBR v1.1.2, AgX tone mapping, OIDN3 denoising, and a 9-invariant `--strict` render oracle.",
    "hullyeah": "1.5 MB pure-Rust/Metal headless 3D scan & CAD mesh conditioner, pure-quad retopology, QEM decimation, UV atlas packer, Normal/ORM baker, LOD & convex collision hull (`UCX_*`) CLI and MCP server (`hullyeah` / `hullyeah-mcp`).",
    "bonedry": "1.5 MB pure-Rust headless 3D + 2D SVG rigging, IK kinematics, XPBD cloth/hair physics, procedural locomotion, swept CCD collision linter, and glTF/USD/MJCF/URDF/Spine/Godot animation CLI & MCP server (`bonedry` / `bonedry mcp`).",
    "make-the-film": "Open-brief autonomous short-film direction skill (`make-the-film` + `TOOLING.md`): 2-sentence causal story spine, proof-biggest-doubt-first test, workprint-first pacing, sound-locked cuts, and dual measurement+visual delivery verification.",
    "blendrelay-mcp": "Interactive Blender 4.5+ AI add-on and MCP bridge (`blendrelay-mcp`) for prompt-driven 3D scene modeling, Edit Mode mesh operations, viewport sketches, reference-image lookdev, and automatic `.blend` checkpoints.",
    "cinetic": "Cinetic Studio 3.1 programmatic motion design, kinetic typography, launch film, graphic comparison, HarfBuzz letter shaping, and sound-first film editing skill suite (`cinetic-studio` + `cinetic`).",
    "3d-animator-lite": "Single-file Three.js + GLSL atmospheric 3D cinema shot engine (`shot.js` -> seamless 6-10s 1080p30 loop with procedural sky, haze, ocean water, weather, motion blur, and DoF at $0 video credits; local-use license).",
    "cinematic-skill": "Python + Skia continuous-camera documentary & vertical 9:16 Reel engine (`cinematic-film`): endless cork/slate/paper/charcoal world, projected GeoJSON maps & routes, archival prints, word-timed highlighter swipes, rubber stamps, 49-cue procedural Foley, and single-pass §19 karaoke captions.",
    "claude-animation-skills": "16 viral creator-style vertical 9:16 Reel animation skills (`dan-koe`, `zach-d-films`, `zach-3d-films`, `anthropic`, `vox`, `kurzgesagt`, `map-route`, `graph`, `breakdown`, `minimalistic-graphics`, `stick-figure`, `low-poly`, `ps2`, `sims`, `roblox`, `minecraft`) powered by Three.js, GSAP, Playwright, and HyperFrames.",
    "blender-skills": "75+ specialized Blender MCP production & art-direction skills covering modeling, sculpting, retopology, UVs, PBR materials, rigging, animation, lighting, lookdev, physics/cloth sim, qa-review, and Unreal/Unity/Godot GLB/FBX export.",
    "img2threejs": "State-gated single-image procedural Three.js reconstruction and textured GLB generation skill with Blender cleanup and visual likeness QA.",
    "FreeVideo": "Open-source MiniMax H3 & CosyVoice3 AI video studio (`v0.7.5`) with built-in Agent MCP server, CLI, and Python stdlib `Client` supporting 9:16 vertical shot generation, frame chaining, and Colab/remote GPU execution.",
    "anidoodle": "Code-drawn 2D & 3D illustrations, self-drawing diagrams, loops, and short films in 32 organic artistic styles (`Apache-2.0`) with deterministic frame hashing, motion blur (`--blur auto`), 9:16 safe-zone `framecheck.mjs`, and `ship.mjs` QA.",
    "papercraft": "Handcrafted 3D pop-up book cardstock diorama engine (`MIT`, `9:16` Reel native): fibrous die-cut paper cards folding open on physical creases with coloured world shadows, macro tilt-shift focus band, and soft paper foley.",
    "mg-styles-15": "15 runnable motion-graphics (MG) visual styles (`MIT`) with full source code and prompts: flat-vector, line-art, isometric, 3d-render, cel-boil, collage, liquid, morph, bauhaus, synthwave, aurora-glass, paperclip, pixel, and diagnostic HUD.",
    "motion-design-skill": "LottieFiles universal motion-director skill (`MIT`): 8-step choreography checklist, 3-layer motion hierarchy (primary/secondary/ambient), timing & easing duration tables, and Disney 12-principles adapted for UI & Reels.",
    "motion-skills": "iArt 10-skill motion graphics & script-matched B-roll pack (`MIT`): `talking-head-b-roll` (A/B/C speaker-overlay-cover rhythm + 6-frame visual lead + ProRes/VP9 alpha B-roll), `animated-infographic`, `chart-animation`, `motion-art-direction`, `lower-thirds`, and `repo-launch-video`.",
    "hallmark": "Together AI's anti-AI-slop design skill (`MIT`, zero attribution required) with 50 curated editorial themes, typography, dark-mode, and data-visualization craft bars.",
    "hyperframes": "HeyGen open-source HTML-to-MP4 programmatic video studio (`Apache-2.0`, 116k+ stars) with 30 motion & editing skills including `seam-craft` (white-flash-free transition seams), `cut-the-curve`, `motion-doctrine`, `style-sampling`, and `oversized-cursor`.",
    "ffmpeg-skill": "Self-verifying one-command FFmpeg audio/video editing skill (cut, join, crossfade, face-tracked 9:16 crop, captions, loudness, noise removal, GIF/thumbnails).",
    "huashu-motion": "Editable code-driven motion graphics, launch videos, and explainers where a director picks the motion language and you refine individual frames.",
    "manimgx": "Python mathematical and 3D animation skill with ManimGX covering scene authoring, layout inspection, and video export.",
    "motion-video-kit": "Commercial launch-film production kit (`business-motion-film`) using AI footage, HTML/GSAP motion, selective Three.js, and critic-loop QA.",
    "motionmaxxing": "Senior-grade motion-graphics film director with seek-safe GSAP runtime, brand capture, voice/score cutting, and scripted `look.py`/`lint.mjs` QA gates.",
    "openfilm": "OpenFilm web-page-as-video studio (`film.html`) for motion graphics, launch films, explainers, music videos, and timeline/editor integrations.",
    "affectui": "UI components for AI agent apps (75 free MIT items — agent trees, tool calls, traces, handoffs, approvals & chat rails). Pro tier excluded; retain MIT LICENSE notice.",
    "libraries-dev": "Next-gen UI visual effect libraries (9 free MIT npm packages — thinking orbs, liquid metal, border beams & shaders). Pro tier excluded; retain MIT LICENSE notice.",
    "bencho": "Playful interactive React micro-interactions and synthesized UI sounds (44 free blocks + 30 sounds in free tier; MIT). Pro tier excluded; retain LICENSE notice.",
    "boardui": "React design system for agentic dashboards and charts (62 free MIT items). Pro tier excluded; retain MIT LICENSE notice.",
    "beui": "Studio Top 3 (#3) — Free animated components for React, Next.js & React Native via shadcn CLI (`@beui` registry, MIT). Free `skills/beui` only (`beui-pro` excluded); retain MIT LICENSE notice.",
    "transitions-dev": "Studio Top 3 (#1) — Copy-paste production CSS transitions & motion tokens + agent skills (`transitions-dev`, `transitions-ds`, `transitions-agent`; 51 free transitions, commercial use allowed, no library redistribution).",
    "arc-ui": "Studio Top 3 (#2) — Calm animated React components & data blocks (124 free components + 15 blocks, MIT). Pro tier excluded; retain MIT LICENSE notice.",
    "evilcharts": "Open-source dashboard charts built on shadcn/ui & Recharts (all charts free, MIT). Retain MIT LICENSE notice.",
    "motion-canvas": "TypeScript generator-driven vector explainer & procedural animation studio (`MIT`) for synchronized code-built vector explainer scenes and audio-timed motion graphics.",
    "proton": "Lightweight JavaScript particle animation engine (`MIT`, Canvas/WebGL/DOM/Three.js/Pixi renderers) for ambient particle effects, sparkles, trails, and interactive character/UI auras.",
    "lottie-web": "Airbnb's lightweight Lottie/Bodymovin player (`MIT`) rendering After Effects JSON vector animations natively across Web (SVG/Canvas/HTML) and mobile apps.",
    "paper-shaders": "Ultra-fast zero-dependency WebGL/GLSL & React shader library (`Apache-2.0`, `@paper-design/shaders-react`, `shaders.paper.design`) for mesh gradients, dot orbits, color panels, grain, and animated canvas backgrounds.",
    "orbui": "Animated React + Tailwind v4 + Motion AI interface library (`MIT` free tier — 26 components + motion tokens at `orbui.dev`: voice orbs, agent state orbs, streaming text, thinking spheres & cards; allowed for client work, Pro/Studio excluded).",
    "originkit": "Free animated React/Next.js/Vite/Framer UI component library & MCP bridge (`originkit.dev` / `mcp.originkit.dev`, `MIT` plugin) for interactive elements, text effects, galleries, and background animations.",
    "unslop": "Anti-AI-slop UI detector & fixer (`CC-BY-4.0`, `heydamir/unslop`) identifying generic AI visual tells (gradients, emoji icons, 3-box grids, stale cards) and replacing them with intentional design craft.",
    "impeccable": "Comprehensive frontend design audit, scoring rubric, critique, polish, responsive & typography craft skill (`Apache-2.0`, `pbakaus/impeccable`) eliminating AI slop across web & native apps.",
    "atropos": "Free touch-friendly 3D parallax hover & tilt card library (`MIT`, `atroposjs.com`, `nolimits4web/atropos`) with zero dependencies for React, Vue, Svelte & vanilla JS.",
    "vanta": "Free animated 3D WebGL/Three.js website backgrounds (`MIT`, `vantajs.com`, `tengbao/vanta`) — fog, waves, birds, net, globe, topology & cells.",
    "awesome-claude-design": "Curated `DESIGN.md` prompt packs, aesthetic families & remix recipes (`MIT`, `rohitg00/awesome-claude-design`; complements `futurepedia.io/resources/claude-website-library`, `godly.website` & `awwwards.com`).",
}

STANDALONE_SUBSKILL_SOURCES: List[Tuple[str, str]] = [
    ("modern-web-guidance", "skills/modern-web-guidance"),
    ("chrome-extensions", "skills/chrome-extensions"),
    ("lemo-opuscar", "plugin/skills/lemo-opuscar"),
    ("react-best-practices", "skills/react-best-practices"),
    ("react-view-transitions", "skills/react-view-transitions"),
    ("composition-patterns", "skills/composition-patterns"),
    ("web-design-guidelines", "skills/web-design-guidelines"),
    ("vercel-optimize", "skills/vercel-optimize"),
    ("supabase", "skills/supabase"),
    ("supabase-postgres-best-practices", "skills/supabase-postgres-best-practices"),
    ("webapp-testing", "skills/webapp-testing"),
    ("mcp-builder", "skills/mcp-builder"),
    ("skill-creator", "skills/skill-creator"),
    ("frontend-design", "skills/frontend-design"),
    ("pdf", "skills/pdf"),
    ("docx", "skills/docx"),
    ("xlsx", "skills/xlsx"),
    ("pptx", "skills/pptx"),
    ("remotion-best-practices", "skills/remotion-best-practices"),
    ("remotion-captions", "skills/remotion-captions"),
    ("remotion-render", "skills/remotion-render"),
    ("explainer-video", "skills/explainer-video"),
    ("pixelcore", "skills/pixelcore"),
    ("deskdive", "skills/deskdive"),
    ("bob", "skills/bob"),
    ("blender-anything", "skills/blender-anything"),
    ("rea-video", "skills/rea-video"),
]

# Path-sensitive native sub-skills whose scripts resolve relative paths back into their repo checkout
# (e.g., `../../kit` in claude-animation-skills or local `node_modules` / `LICENSE` in 3d-animator-lite).
# Registered via symlinks into the canonical plugin skill directory for zero duplication & unbroken relative imports.
SYMLINK_SUBSKILL_SOURCES: List[Tuple[str, str, str]] = [
    ("make-the-film", "make-the-film", "skills/make-the-film"),
    ("cinetic-studio", "cinetic", "skills/cinetic-studio"),
    ("3d-animator-lite", "3d-animator-lite", "skills/3d-animator-lite"),
    ("cas-anthropic", "claude-animation-skills", "skills/anthropic"),
    ("cas-breakdown", "claude-animation-skills", "skills/breakdown"),
    ("cas-dan-koe", "claude-animation-skills", "skills/dan-koe"),
    ("cas-graph", "claude-animation-skills", "skills/graph"),
    ("cas-kurzgesagt", "claude-animation-skills", "skills/kurzgesagt"),
    ("cas-low-poly", "claude-animation-skills", "skills/low-poly"),
    ("cas-map-route", "claude-animation-skills", "skills/map-route"),
    ("cas-minecraft", "claude-animation-skills", "skills/minecraft"),
    ("cas-minimalistic-graphics", "claude-animation-skills", "skills/minimalistic-graphics"),
    ("cas-ps2", "claude-animation-skills", "skills/ps2"),
    ("cas-roblox", "claude-animation-skills", "skills/roblox"),
    ("cas-sims", "claude-animation-skills", "skills/sims"),
    ("cas-stick-figure", "claude-animation-skills", "skills/stick-figure"),
    ("cas-vox", "claude-animation-skills", "skills/vox"),
    ("cas-zach-d-films", "claude-animation-skills", "skills/zach-d-films"),
    ("anidoodle", "anidoodle", "skills/anidoodle"),
    ("papercraft", "papercraft", "skills/papercraft"),
    ("mg-styles-15", "mg-styles-15", "."),
    ("lottie-motion-design", "motion-design-skill", "skills/motion-design"),
    ("talking-head-b-roll", "motion-skills", "skills/talking-head-b-roll"),
    ("animated-infographic", "motion-skills", "skills/animated-infographic"),
    ("motion-art-direction", "motion-skills", "skills/motion-art-direction"),
    ("chart-animation", "motion-skills", "skills/chart-animation"),
    ("repo-launch-video", "motion-skills", "skills/repo-launch-video"),
    ("lower-thirds", "motion-skills", "skills/lower-thirds"),
    ("animation-principles", "motion-skills", "skills/animation-principles"),
    ("javascript-animation", "motion-skills", "skills/javascript-animation"),
    ("hallmark", "hallmark", "skills/hallmark"),
    ("hyperframes", "hyperframes", "skills/hyperframes"),
    ("seam-craft", "hyperframes", ".agents/skills/seam-craft"),
    ("cut-the-curve", "hyperframes", ".agents/skills/cut-the-curve"),
    ("motion-doctrine", "hyperframes", ".agents/skills/motion-doctrine"),
    ("style-sampling", "hyperframes", "skills/style-sampling"),
    ("oversized-cursor", "hyperframes", ".agents/skills/oversized-cursor"),
    ("img2threejs", "img2threejs", "."),
    ("ffmpeg-skill", "ffmpeg-skill", "skills/ffmpeg-skill"),
    ("huashu-motion", "huashu-motion", "skills/huashu-motion"),
    ("manimgx", "manimgx", "skills/manimgx"),
    ("business-motion-film", "motion-video-kit", "business-motion-film"),
    ("motionmaxxing", "motionmaxxing", "."),
    ("openfilm", "openfilm", "skills/openfilm"),
    ("affectui", "affectui", "skills/affectui"),
    ("libraries-dev", "libraries-dev", "skills/libraries-dev"),
    ("boardui", "boardui", "plugins/boardui/skills/boardui"),
    ("beui", "beui", "skills/beui"),
    ("transitions-dev", "transitions-dev", "skills/transitions-dev"),
    ("transitions-ds", "transitions-dev", "skills/transitions-ds"),
    ("transitions-agent", "transitions-dev", "agent/skill"),
    ("originkit", "originkit", "skills/originkit"),
    ("unslop", "unslop", "skills/unslop"),
    ("impeccable", "impeccable", "plugin/skills/impeccable"),
]

# Local-use-only / no-redistribution skills that must NEVER be harvested into git-tracked `<REPO_ROOT>/skills/`.
NON_REDISTRIBUTABLE_SKILLS = {
    "3d-animator-lite",
    "transitions-dev",
    "transitions-ds",
    "transitions-agent",
}

# Third-party repo-managed skills distributed via CURATED_REPOS + symlinks (never copied into `<REPO_ROOT>/skills/`).
REPO_MANAGED_SKILLS = {
    "img2threejs",
    "motionmaxxing",
    "blender-skills",
    "ffmpeg-skill",
    "huashu-motion",
    "manimgx",
    "motion-video-kit",
    "business-motion-film",
    "openfilm",
    "affectui",
    "libraries-dev",
    "bencho",
    "boardui",
    "beui",
    "beui-pro",
    "transitions-dev",
    "transitions-ds",
    "transitions-agent",
    "arc-ui",
    "evilcharts",
    "motion-canvas",
    "proton",
    "lottie-web",
    "paper-shaders",
    "orbui",
    "originkit",
    "unslop",
    "impeccable",
    "atropos",
    "vanta",
    "awesome-claude-design",
}

REPO_SUBSKILL_REPO_MAP: Dict[str, str] = {
    "modern-web-guidance": "modern-web-guidance",
    "chrome-extensions": "modern-web-guidance",
    "lemo-opuscar": "lemo-opuscar",
    "react-best-practices": "vercel-agent-skills",
    "react-view-transitions": "vercel-agent-skills",
    "composition-patterns": "vercel-agent-skills",
    "web-design-guidelines": "vercel-agent-skills",
    "vercel-optimize": "vercel-agent-skills",
    "supabase": "supabase-agent-skills",
    "supabase-postgres-best-practices": "supabase-agent-skills",
    "webapp-testing": "anthropic-skills",
    "mcp-builder": "anthropic-skills",
    "skill-creator": "anthropic-skills",
    "frontend-design": "anthropic-skills",
    "pdf": "anthropic-skills",
    "docx": "anthropic-skills",
    "xlsx": "anthropic-skills",
    "pptx": "anthropic-skills",
    "remotion-best-practices": "remotion-skills",
    "remotion-captions": "remotion-skills",
    "remotion-render": "remotion-skills",
    "explainer-video": "explainer-video",
    "pixelcore": "pixelcore",
    "deskdive": "deskdive",
    "bob": "bob",
    "blender-anything": "blender-anything",
    "rea-video": "rea-video",
}


def _clone_single_repo(name: str, url: str) -> Tuple[str, str, str]:
    """Clones a single repository with shallow blob-filtered clone and automatic retry."""
    target_path = TOOLS_DIR / name
    if target_path.exists() and any(target_path.iterdir()):
        return (name, "present", "already installed")

    env = os.environ.copy()
    env["GIT_TERMINAL_PROMPT"] = "0"
    for _ in (1, 2):
        if target_path.exists():
            shutil.rmtree(target_path, ignore_errors=True)
        try:
            res = subprocess.run(
                [
                    "git", "clone", "--depth", "1", "--single-branch",
                    "--no-tags", "--filter=blob:none", url, str(target_path)
                ],
                capture_output=True,
                text=True,
                timeout=180,
                check=False,
                env=env,
            )
            if res.returncode == 0 and target_path.exists():
                return (name, "cloned", "cloned successfully")
            err_msg = (res.stderr or res.stdout or f"exit {res.returncode}").strip()[:120]
        except Exception as exc:
            err_msg = str(exc)[:120]
            if target_path.exists():
                shutil.rmtree(target_path, ignore_errors=True)
    return (name, "failed", err_msg)


def _strip_frontmatter(md_text: str) -> str:
    if md_text.startswith("---"):
        parts = md_text.split("---", 2)
        if len(parts) >= 3:
            return parts[2].strip()
    return md_text.strip()


def _sync_standalone_native_skills(target_roots: List[Path]) -> set:
    """
    Copies native upstream skill folders (including scripts/, guides/, references/) into all
    global and workspace skill discovery directories so skills like modern-web-guidance and
    lemo-opuscar preserve their full runnable runtime scripts.
    Returns the set of folder names whose native SKILL.md must not be overwritten.
    """
    preserved_names = set()
    ignore_fn = shutil.ignore_patterns("._*", "__pycache__", ".DS_Store")
    home = Path.home()
    plugin_skills_dir = (home / ".gemini" / "config" / "plugins" / "antigravity-workstation" / "skills").resolve()
    global_skills_dir = home / ".gemini" / "config" / "skills"

    for skill_name, rel_subpath in STANDALONE_SUBSKILL_SOURCES:
        repo_name = REPO_SUBSKILL_REPO_MAP[skill_name]
        src_dir = TOOLS_DIR / repo_name / rel_subpath
        if not src_dir.exists() or not (src_dir / "SKILL.md").exists():
            continue
        global_entry = global_skills_dir / skill_name
        has_real_global = (
            (global_entry / "SKILL.md").exists()
            and not (global_entry.is_symlink() and not global_entry.exists())
        )
        for root in target_roots:
            dest_dir = root / skill_name
            if root.resolve() == plugin_skills_dir and has_real_global:
                if dest_dir.exists() or dest_dir.is_symlink():
                    shutil.rmtree(dest_dir, ignore_errors=True)
                continue
            try:
                shutil.copytree(src_dir, dest_dir, dirs_exist_ok=True, ignore=ignore_fn)
            except Exception as exc:
                print(f"  [WARN] Could not copy sub-skill {skill_name} -> {dest_dir}: {exc}")
        preserved_names.add(skill_name)

    # Also propagate elephant-goldfish-model/skills/* across global harnesses
    egm_skills_dir = TOOLS_DIR / "elephant-goldfish-model" / "skills"
    if egm_skills_dir.exists():
        for sub_dir in egm_skills_dir.iterdir():
            if sub_dir.is_dir() and (sub_dir / "SKILL.md").exists():
                for root in target_roots:
                    dest_dir = root / sub_dir.name
                    try:
                        shutil.copytree(sub_dir, dest_dir, dirs_exist_ok=True, ignore=ignore_fn)
                    except Exception:
                        pass

    # Link path-sensitive native skills (preserving ../../kit, node_modules, and local-only licenses)
    for skill_name, repo_name, rel_subpath in SYMLINK_SUBSKILL_SOURCES:
        src_dir = (TOOLS_DIR / repo_name / rel_subpath).resolve()
        if not src_dir.exists() or not (src_dir / "SKILL.md").exists():
            continue
        global_entry = global_skills_dir / skill_name
        has_real_global = (
            (global_entry / "SKILL.md").exists()
            and not (global_entry.is_symlink() and not global_entry.exists())
        )
        for root in target_roots:
            dest_dir = root / skill_name
            if root.resolve() == plugin_skills_dir and has_real_global:
                if dest_dir.is_symlink():
                    dest_dir.unlink()
                elif dest_dir.exists():
                    shutil.rmtree(dest_dir, ignore_errors=True)
                continue
            try:
                if dest_dir.is_symlink():
                    if dest_dir.resolve() != src_dir:
                        dest_dir.unlink()
                        dest_dir.symlink_to(src_dir)
                elif dest_dir.exists():
                    shutil.rmtree(dest_dir, ignore_errors=True)
                    dest_dir.symlink_to(src_dir)
                else:
                    dest_dir.symlink_to(src_dir)
            except Exception as exc:
                print(f"  [WARN] Could not symlink sub-skill {skill_name} -> {dest_dir}: {exc}")
        preserved_names.add(skill_name)

    # Dynamically symlink blender-skills sub-skills (avoiding duplication with real global entries)
    blender_skills_dir = TOOLS_DIR / "blender-skills" / ".claude" / "skills"
    if blender_skills_dir.exists() and blender_skills_dir.is_dir():
        for sub_dir in sorted(blender_skills_dir.iterdir()):
            if not sub_dir.is_dir() or sub_dir.name.startswith((".", "_")):
                continue
            if not (sub_dir / "SKILL.md").exists():
                continue
            src_dir = sub_dir.resolve()
            skill_name = sub_dir.name
            global_entry = global_skills_dir / skill_name
            has_real_global = (
                (global_entry / "SKILL.md").exists()
                and not (global_entry.is_symlink() and not global_entry.exists())
            )
            for root in target_roots:
                dest_dir = root / skill_name
                if root.resolve() == plugin_skills_dir and has_real_global:
                    if dest_dir.is_symlink():
                        dest_dir.unlink()
                    elif dest_dir.exists():
                        shutil.rmtree(dest_dir, ignore_errors=True)
                    continue
                try:
                    if dest_dir.is_symlink():
                        if dest_dir.resolve() != src_dir:
                            dest_dir.unlink()
                            dest_dir.symlink_to(src_dir)
                    elif dest_dir.exists():
                        shutil.rmtree(dest_dir, ignore_errors=True)
                        dest_dir.symlink_to(src_dir)
                    else:
                        dest_dir.symlink_to(src_dir)
                except Exception as exc:
                    print(f"  [WARN] Could not symlink blender sub-skill {skill_name} -> {dest_dir}: {exc}")
            preserved_names.add(skill_name)

    return preserved_names


def _sync_central_runtime_and_symlinks() -> None:
    """
    Mirrors newly added tool repositories into ~/.agent-workstation/repo/tools/ and
    links ~/lemo-opuscar so programmatic film tools work from any project directory without re-cloning.
    """
    home = Path.home()
    central_repo = home / ".agent-workstation" / "repo"
    central_tools = central_repo / "tools"
    if central_tools.exists() and central_tools.resolve() != TOOLS_DIR.resolve():
        for repo_name, _ in CURATED_REPOS:
            src_repo = TOOLS_DIR / repo_name
            dst_repo = central_tools / repo_name
            if src_repo.exists() and any(src_repo.iterdir()) and not dst_repo.exists():
                try:
                    ignore_patterns = ["__pycache__", "._*", ".DS_Store"]
                    if repo_name != "lemo-opuscar":
                        ignore_patterns.append(".git")
                    shutil.copytree(
                        src_repo,
                        dst_repo,
                        symlinks=True,
                        ignore=shutil.ignore_patterns(*ignore_patterns),
                    )
                    print(f"  [SYNC] Mirrored {repo_name} -> {dst_repo}")
                except Exception as exc:
                    print(f"  [WARN] Failed mirroring {repo_name}: {exc}")

    # Create ~/lemo-opuscar symlink pointing to central runtime (or workspace tools/lemo-opuscar)
    lemo_target = central_tools / "lemo-opuscar" if (central_tools / "lemo-opuscar").exists() else (TOOLS_DIR / "lemo-opuscar")
    lemo_link = home / "lemo-opuscar"
    if lemo_target.exists():
        if lemo_link.is_symlink():
            if not lemo_link.exists() or lemo_link.resolve() != lemo_target.resolve():
                lemo_link.unlink()
                lemo_link.symlink_to(lemo_target)
        elif not lemo_link.exists():
            try:
                lemo_link.symlink_to(lemo_target)
                print(f"  [LINK] Created ~/lemo-opuscar -> {lemo_target}")
            except Exception as exc:
                print(f"  [WARN] Could not create ~/lemo-opuscar symlink: {exc}")


def register_all_32_repo_skills(extra_skill_roots: List[Path] = None) -> int:
    """
    Automatically registers every curated repository and standalone native sub-skill in `tools/`
    across all global AI agent harnesses (Antigravity, Claude Code, Codex, Open Agent Skills)
    so every project on the machine sees and uses them seamlessly.
    """
    home = Path.home()
    # Keep ONE canonical Antigravity skill location (plugin skills on fast internal APFS)
    # to avoid 4x duplicate skill scanning in Antigravity language_server on 8 GB Macs.
    target_roots = [
        home / ".gemini" / "config" / "plugins" / "antigravity-workstation" / "skills",
    ]
    for optional_root in (home / ".claude" / "skills", home / ".codex" / "skills"):
        if optional_root.parent.exists():
            target_roots.append(optional_root)

    if extra_skill_roots:
        for r in extra_skill_roots:
            if r not in target_roots:
                target_roots.append(r)

    for r in target_roots:
        r.mkdir(parents=True, exist_ok=True)

    _sync_central_runtime_and_symlinks()
    preserved_native = _sync_standalone_native_skills(target_roots)
    preserved_lower = {n.lower() for n in preserved_native}

    registered = 0
    for repo_name, repo_url in CURATED_REPOS:
        repo_dir = TOOLS_DIR / repo_name
        if not repo_dir.exists() or not any(repo_dir.iterdir()):
            continue

        if repo_name.lower() in preserved_lower:
            # Native upstream skill directory (with scripts/, guides/, etc.) already synced intact
            registered += 1
            continue

        desc = REPO_SKILL_DESCRIPTIONS.get(
            repo_name,
            f"Curated workstation skill and runbook collection from {repo_name} ({repo_url}).",
        )

        # Find all SKILL.md files inside this repo
        raw_skills = list(repo_dir.rglob("SKILL.md")) + list(repo_dir.rglob("skill.md"))
        seen = set()
        sub_skills: List[Path] = []
        for sf in raw_skills:
            if sf.name.startswith("._") or any(p.startswith("._") for p in sf.parts):
                continue
            resolved_key = str(sf.resolve()).lower()
            if resolved_key not in seen:
                seen.add(resolved_key)
                sub_skills.append(sf)

        # Pick primary instructional body
        primary_body = ""
        primary_source = ""
        if sub_skills:
            # Prefer root SKILL.md or shortest path SKILL.md
            sub_skills.sort(key=lambda p: len(p.parts))
            best_sf = sub_skills[0]
            primary_source = str(best_sf.resolve())
            try:
                primary_body = _strip_frontmatter(best_sf.read_text(encoding="utf-8", errors="replace"))[:4500]
            except Exception:
                primary_body = ""
        else:
            readme = repo_dir / "README.md"
            if readme.exists():
                primary_source = str(readme.resolve())
                try:
                    primary_body = _strip_frontmatter(readme.read_text(encoding="utf-8", errors="replace"))[:4000]
                except Exception:
                    primary_body = ""

        sub_list_lines = []
        for sf in sub_skills[:35]:
            rel = sf.relative_to(repo_dir)
            sub_list_lines.append(f"- [`{rel}`](file://{sf.resolve()})")
        if len(sub_skills) > 35:
            sub_list_lines.append(f"- *...plus {len(sub_skills) - 35} additional `SKILL.md` runbooks in `{repo_dir.resolve()}`*")

        sub_section = (
            "## Indexed Sub-Skill Runbooks in This Repository\n"
            "Read any of these specialized `SKILL.md` files directly when deeper domain rules are needed:\n"
            + "\n".join(sub_list_lines)
            + "\n\n---\n\n"
            if sub_list_lines
            else ""
        )

        skill_md_content = (
            f"---\n"
            f"name: {repo_name}\n"
            f"description: >-\n"
            f"  {desc}\n"
            f"---\n\n"
            f"# {repo_name} — Autonomous Workstation Skill\n\n"
            f"- **Installed Repository Path**: `{repo_dir.resolve()}`\n"
            f"- **Primary Source**: `{primary_source}`\n"
            f"- **Total Bundled `SKILL.md` Runbooks**: `{len(sub_skills)}`\n\n"
            f"{sub_section}"
            f"## Core Runbook & Guidelines\n\n"
            f"{primary_body}\n"
        )

        plugin_root_resolved = (Path.home() / ".gemini" / "config" / "plugins" / "antigravity-workstation" / "skills").resolve()
        global_user_dir = Path.home() / ".gemini" / "config" / "skills"
        has_real_global_repo = (
            (global_user_dir / repo_name / "SKILL.md").exists()
            and not ((global_user_dir / repo_name).is_symlink() and not (global_user_dir / repo_name).exists())
        )
        for root in target_roots:
            dest_dir = root / repo_name
            if root.resolve() == plugin_root_resolved and has_real_global_repo:
                if dest_dir.exists() or dest_dir.is_symlink():
                    shutil.rmtree(dest_dir, ignore_errors=True)
                continue
            dest_dir.mkdir(parents=True, exist_ok=True)
            (dest_dir / "SKILL.md").write_text(skill_md_content, encoding="utf-8")

        registered += 1

    print(f"  [OK] Registered {registered}/{len(CURATED_REPOS)} repository skills + {len(preserved_native)} native sub-skills globally (Antigravity, Claude, Codex, .agents).")
    sync_hermes_skills()
    return registered


register_all_repo_skills = register_all_32_repo_skills


CURATED_SUBSKILL_SOURCES: List[Tuple[str, str, Optional[str]]] = [
    # (repo_name, subpath_glob, prefix_or_none)
    ("agent-skills", "skills/*", None),
    ("elephant-goldfish-model", "skills/*", None),
    ("ai-engineering-from-scratch", "skills/*", "aie-"),
    ("context7", "skills/*", None),
    ("magic-mcp", "skills/*", None),
    ("scrapling", "agent-skill/Scrapling-Skill", "scrapling-"),
    ("cloudflare-security-audit-skill", "skills/*", "cloudflare-"),
    ("opentv", "skills/*", None),
]


def register_curated_subskills(extra_skill_roots: List[Path] = None) -> int:
    """
    Registers specialized granular sub-skills from curated repos (e.g. Addy Osmani's agent-skills,
    Google's EGM, Context7, 21st UI, Scrapling, Cloudflare Security) into Antigravity, Claude,
    Codex, and .agents global & workspace discovery directories so they are natively available in `<skills>`.
    """
    home = Path.home()
    # Register into ONE canonical Antigravity plugin skill root (plus optional Claude/Codex)
    target_roots = [
        home / ".gemini" / "config" / "plugins" / "antigravity-workstation" / "skills",
    ]
    for optional_root in (home / ".claude" / "skills", home / ".codex" / "skills"):
        if optional_root.parent.exists():
            target_roots.append(optional_root)
    if extra_skill_roots:
        for r in extra_skill_roots:
            if r not in target_roots:
                target_roots.append(r)

    for r in target_roots:
        r.mkdir(parents=True, exist_ok=True)

    registered = 0
    for repo_name, pattern, prefix in CURATED_SUBSKILL_SOURCES:
        repo_dir = TOOLS_DIR / repo_name
        if not repo_dir.exists():
            continue

        matches = list(repo_dir.glob(pattern))
        for skill_dir in sorted(matches):
            if not skill_dir.is_dir():
                continue
            skill_file = skill_dir / "SKILL.md"
            if not skill_file.exists():
                skill_file = skill_dir / "skill.md"
            if not skill_file.exists():
                continue

            content = skill_file.read_text(encoding="utf-8", errors="replace")
            m_name = re.search(r"^name:\s*(.+)$", content, re.MULTILINE)
            raw_name = m_name.group(1).strip().strip("'\"") if m_name else skill_dir.name
            target_name = f"{prefix}{raw_name}" if prefix and not raw_name.startswith(prefix) else raw_name
            target_name = re.sub(r"[^a-zA-Z0-9_\-\.]", "-", target_name).lower()

            m_desc = re.search(r"^description:\s*(?:>-\s*\n)?(.+?)(?:\n\w+:|\n---\Z|\n\n|\Z)", content, re.MULTILINE | re.DOTALL)
            desc = m_desc.group(1).strip() if m_desc else f"Specialized skill runbook for {target_name} from {repo_name}."
            desc = " ".join(desc.split())[:300]

            if content.startswith("---"):
                parts = content.split("---", 2)
                body = parts[2].strip() if len(parts) >= 3 else content
            else:
                body = content

            formatted_skill_md = (
                f"---\n"
                f"name: {target_name}\n"
                f"description: >-\n"
                f"  {desc}\n"
                f"---\n\n"
                f"{body}\n"
            )

            for root in target_roots:
                dest = root / target_name
                dest.mkdir(parents=True, exist_ok=True)
                (dest / "SKILL.md").write_text(formatted_skill_md, encoding="utf-8")
                for subdir_name in ["scripts", "resources", "references"]:
                    sub_src = skill_dir / subdir_name
                    if sub_src.exists() and sub_src.is_dir():
                        sub_dst = dest / subdir_name
                        if sub_dst.exists():
                            shutil.rmtree(sub_dst, ignore_errors=True)
                        shutil.copytree(sub_src, sub_dst)
            registered += 1

    print(f"  [OK] Registered {registered} curated sub-skills across global & workspace skill directories.")
    sync_hermes_skills()
    return registered


def _load_extra_repos_from_env() -> List[Tuple[str, str, Path]]:
    """Optional opt-in extra repos via WORKSTATION_EXTRA_REPOS JSON env var (never hardcoded in git)."""
    raw = os.environ.get("WORKSTATION_EXTRA_REPOS", "").strip()
    if not raw:
        return []
    out: List[Tuple[str, str, Path]] = []
    try:
        items = json.loads(raw)
        if isinstance(items, list):
            for entry in items:
                if isinstance(entry, dict) and entry.get("name") and entry.get("url") and entry.get("path"):
                    out.append((str(entry["name"]), str(entry["url"]), Path(os.path.expanduser(str(entry["path"])))))
    except Exception:
        pass
    return out


def sanitize_skill_text_for_portability(text: str, is_python: bool = False) -> str:
    """
    Rewrites machine-specific absolute paths and personal email literals into portable
    cross-platform environment/Path expressions so bundled skills work on any Windows,
    macOS, or Linux PC and never leak personal paths to public git repositories.
    """
    out = text
    if is_python:
        needs_shutil = False

        if re.search(r'FFMPEG_BIN\s*=\s*["\']/[^"\']+/ffmpeg["\']', out):
            out = re.sub(
                r'FFMPEG_BIN\s*=\s*["\']/[^"\']+/ffmpeg["\']',
                'FFMPEG_BIN = os.environ.get("FFMPEG_BIN") or shutil.which("ffmpeg") or (os.path.expanduser("~/.miniforge_ssd_link/bin/ffmpeg") if os.path.exists(os.path.expanduser("~/.miniforge_ssd_link/bin/ffmpeg")) else "ffmpeg")',
                out,
            )
            needs_shutil = True

        if re.search(r'FFPROBE_BIN\s*=\s*["\']/[^"\']+/ffprobe["\']', out):
            out = re.sub(
                r'FFPROBE_BIN\s*=\s*["\']/[^"\']+/ffprobe["\']',
                'FFPROBE_BIN = os.environ.get("FFPROBE_BIN") or shutil.which("ffprobe") or (os.path.expanduser("~/.miniforge_ssd_link/bin/ffprobe") if os.path.exists(os.path.expanduser("~/.miniforge_ssd_link/bin/ffprobe")) else "ffprobe")',
                out,
            )
            needs_shutil = True

        if re.search(r'NODE_BIN\s*=\s*["\']/Volumes/[^"\']+["\']', out):
            out = re.sub(
                r'NODE_BIN\s*=\s*["\']/Volumes/[^"\']+["\']',
                'NODE_BIN = os.environ.get("NODE_BIN") or shutil.which("node") or "node"',
                out,
            )
            needs_shutil = True

        out = re.sub(
            r'V15_ENGINE_DIR\s*=\s*["\']/Volumes/[^"\']+["\']',
            'V15_ENGINE_DIR = os.path.join(os.environ.get("AEGIS_REELS_STUDIO", os.path.abspath("./aegis-reels-studio")), "engines", "aegis_premium_stage_v15")',
            out,
        )
        out = re.sub(
            r'STM_SKILL_DIR\s*=\s*["\']/Users/[^"\']+["\']',
            'STM_SKILL_DIR = os.path.expanduser("~/.gemini/config/skills/stage-type-motion")',
            out,
        )
        out = re.sub(
            r'STM_SKILL_DIR\s*=\s*["\']/Volumes/[^"\']+["\']',
            'STM_SKILL_DIR = os.path.abspath("./.agents/skills/stage-type-motion")',
            out,
        )
        out = re.sub(
            r'["\']/Users/[^/]+/\.agent-workstation/repo/tools/explainer-video["\']',
            'os.path.expanduser("~/.agent-workstation/repo/tools/explainer-video")',
            out,
        )

        if re.search(r'PY_BIN\s*=\s*["\']/[^"\']+/python3?["\']', out):
            out = re.sub(
                r'PY_BIN\s*=\s*["\']/[^"\']+/python3?["\']',
                'PY_BIN = os.environ.get("PYTHON_BIN") or (os.path.expanduser("~/.miniforge_ssd_link/bin/python3") if os.path.exists(os.path.expanduser("~/.miniforge_ssd_link/bin/python3")) else sys.executable)',
                out,
            )
            if not re.search(r'^\s*import sys\b', out, re.MULTILINE):
                if re.search(r'^\s*import os\b', out, re.MULTILINE):
                    out = re.sub(r'^(\s*import os\b[^\n]*\n)', r'\1import sys\n', out, count=1, flags=re.MULTILINE)
                else:
                    out = "import sys\n" + out

        out = re.sub(
            r'SKILL_SCRIPTS\s*=\s*["\']/[^"\']+/scripts["\']',
            'SKILL_SCRIPTS = os.path.dirname(os.path.abspath(__file__))',
            out,
        )
        out = re.sub(
            r'STUDIO_ROOT\s*=\s*["\']/Volumes/[^"\']+["\']',
            'STUDIO_ROOT = os.environ.get("AEGIS_REELS_STUDIO", os.path.abspath("./aegis-reels-studio"))',
            out,
        )
        out = re.sub(
            r'["\']/Volumes/[^"\']*aegishealthai-blog["\']',
            'os.environ.get("AEGIS_BLOG_ROOT", os.path.abspath("./workers/aegishealthai-blog"))',
            out,
        )
        out = re.sub(
            r'["\']/Volumes/[^"\']*aegis-reels-studio["\']',
            'os.path.abspath("./aegis-reels-studio")',
            out,
        )
        out = re.sub(
            r'["\']/Volumes/[^"\']*Aegis-health-ai-?["\']',
            'os.path.abspath("./aegis-health-ai")',
            out,
        )
        out = re.sub(
            r'["\']/Volumes/[^"\']*script-\d+["\']',
            'os.path.abspath("./episode-output")',
            out,
        )
        out = re.sub(
            r'["\']/Users/[^/]+/Documents/AI-Daily-Brief["\']',
            'os.path.expanduser(os.environ.get("AI_DAILY_BRIEF_DIR", "~/Documents/AI-Daily-Brief"))',
            out,
        )
        if re.search(r'["\']/Users/[^/]+/google-cloud-sdk/bin/gcloud["\']', out):
            out = re.sub(
                r'["\']/Users/[^/]+/google-cloud-sdk/bin/gcloud["\']',
                '(shutil.which("gcloud") or os.path.expanduser("~/google-cloud-sdk/bin/gcloud"))',
                out,
            )
            needs_shutil = True
        out = re.sub(
            r'glob\.glob\(["\']/Users/[^/]+/Downloads/\*\.mp4["\']\)',
            'glob.glob(os.path.join(os.path.expanduser(os.environ.get("DOWNLOADS_DIR", "~/Downloads")), "*.mp4"))',
            out,
        )
        out = re.sub(
            r"f'/Users/[^']+/python3 '\s*\n\s*f'/Users/[^']+/publish_reel_multiplatform\.py '",
            'f\'{sys.executable} "{os.path.abspath(__file__)}" \'',
            out,
        )
        out = re.sub(
            r'EXPECTED_FLOW_EMAIL\s*=\s*os\.environ\.get\("AEGIS_FLOW_EMAIL",\s*"[^"]+@gmail\.com"\)',
            'EXPECTED_FLOW_EMAIL = os.environ.get("AEGIS_FLOW_EMAIL", os.environ.get("FLOW_ACCOUNT_EMAIL", ""))',
            out,
        )
        out = re.sub(r'[A-Za-z0-9._%+-]+@gmail\.com', '<your-google-account>', out)
        out = re.sub(r'/Users/[A-Za-z0-9._-]+/', '~/', out)
        out = re.sub(r'/Volumes/[^/"\'\s`]+(?:\\ SSD|%20SSD|\s+SSD)?', '$STUDIO_VOLUME', out)

        if needs_shutil and not re.search(r'^\s*import shutil\b', out, re.MULTILINE):
            if re.search(r'^\s*import os\b', out, re.MULTILINE):
                out = re.sub(r'^(\s*import os\b[^\n]*\n)', r'\1import shutil\n', out, count=1, flags=re.MULTILINE)
            else:
                out = "import shutil\n" + out
        return out

    # Markdown / JSON / Shell portability cleanup
    out = re.sub(r'/Users/[^/\s`"]+/\.miniforge_ssd_link/bin/python3?', 'python3', out)
    out = re.sub(r'/Applications/Hermes\\ Agent\.app/[^\s`"]+/python3?', 'python3', out)
    out = re.sub(r'/Users/[^/\s`"]+/\.gemini/config/skills/', '~/.gemini/config/plugins/antigravity-workstation/skills/', out)
    out = re.sub(r'/Users/[^/\s`"]+/\.agent-workstation/', '~/.agent-workstation/', out)
    out = re.sub(r'/Users/[^/\s`"]+/Downloads/', '~/Downloads/', out)
    out = re.sub(r'/Users/[^/\s`"]+/', '~/', out)
    out = re.sub(
        r'/Volumes/[^`\n)]+/flow_1080p_2shot_production_engine\.py',
        'skills/cinematic-marathi-podcast-production/scripts/flow_1080p_2shot_production_engine.py',
        out,
    )
    out = re.sub(r'/Volumes/[^`\n)]+/script-X/', '$EPISODE_DIR/', out)
    out = re.sub(r'/Volumes/[^`\n)]+/male host pic\s*', '$HOST_REF_DIR', out)
    out = re.sub(r'/Volumes/[^/\n`"\')]+(?:\\ SSD|%20SSD|\s+SSD)', '$STUDIO_VOLUME', out)
    out = re.sub(r'/Volumes/[^/\s`"\')]+', '$STUDIO_VOLUME', out)
    out = re.sub(r'[A-Za-z0-9._%+-]+@gmail\.com', '<your-google-account>', out)
    return out


def harvest_local_skills_to_repo(source_dirs: Optional[List[Path]] = None) -> Dict[str, Any]:
    """
    Syncs newly created or updated local skills from ~/.gemini/config/skills/ into
    <REPO_ROOT>/skills/ with cross-PC portability sanitization, excludes caches/AppleDouble
    junk, and mirrors into ~/.agent-workstation/repo/skills/ so every skill travels with Git.
    """
    home = Path.home()
    if source_dirs is None:
        source_dirs = [home / ".gemini" / "config" / "skills"]

    repo_skills_dir = REPO_ROOT / "skills"
    repo_skills_dir.mkdir(parents=True, exist_ok=True)
    ignore_fn = shutil.ignore_patterns("._*", "__pycache__", ".pytest_cache", ".DS_Store", "*.pyc", "*.pyo")
    text_exts = {".py", ".md", ".json", ".sh", ".txt", ".yml", ".yaml", ".toml"}

    added: List[str] = []
    updated: List[str] = []
    skipped: List[str] = []

    for src_root in source_dirs:
        if not src_root.exists() or not src_root.is_dir():
            continue
        for skill_dir in sorted(src_root.iterdir()):
            if not skill_dir.is_dir() or skill_dir.name.startswith((".", "_")):
                continue
            if skill_dir.is_symlink():
                skipped.append(skill_dir.name)
                continue
            if skill_dir.name in (NON_REDISTRIBUTABLE_SKILLS | REPO_MANAGED_SKILLS):
                skipped.append(skill_dir.name)
                continue
            if not (skill_dir / "SKILL.md").exists():
                continue

            dest_dir = repo_skills_dir / skill_dir.name
            existed = dest_dir.exists()
            if existed:
                # Clear stale caches inside destination before syncing fresh files
                for cache_d in list(dest_dir.rglob("__pycache__")) + list(dest_dir.rglob(".pytest_cache")):
                    if cache_d.is_dir():
                        shutil.rmtree(cache_d, ignore_errors=True)

            shutil.copytree(skill_dir, dest_dir, dirs_exist_ok=True, ignore=ignore_fn)

            # Sanitize all copied text files inside REPO_ROOT/skills/<skill_name> (never modifies source)
            for fpath in dest_dir.rglob("*"):
                if not fpath.is_file() or fpath.name.startswith("._"):
                    continue
                if fpath.suffix.lower() in text_exts:
                    try:
                        raw = fpath.read_text(encoding="utf-8", errors="replace")
                        cleaned = sanitize_skill_text_for_portability(raw, is_python=(fpath.suffix.lower() == ".py"))
                        if cleaned != raw:
                            fpath.write_text(cleaned, encoding="utf-8")
                    except Exception:
                        continue

            if existed:
                updated.append(skill_dir.name)
            else:
                added.append(skill_dir.name)

    # Mirror REPO_ROOT/skills -> ~/.agent-workstation/repo/skills when running from another path
    central_skills = home / ".agent-workstation" / "repo" / "skills"
    if (home / ".agent-workstation" / "repo").exists() and central_skills.resolve() != repo_skills_dir.resolve():
        shutil.copytree(repo_skills_dir, central_skills, dirs_exist_ok=True, ignore=ignore_fn)

    total_bundled = sum(
        1 for d in repo_skills_dir.iterdir()
        if d.is_dir() and not d.name.startswith((".", "_")) and (d / "SKILL.md").exists()
    )
    print(
        f"  [OK] Harvested local skills -> {repo_skills_dir}: "
        f"{len(added)} added, {len(updated)} updated, {total_bundled} total bundled skills."
    )
    return {
        "added": added,
        "updated": updated,
        "skipped": skipped,
        "total_bundled": total_bundled,
    }


def register_bundled_first_party_skills() -> int:
    """
    Installs all bundled first-party skills from <REPO_ROOT>/skills/ into the canonical
    Antigravity plugin skill directory (and Claude/Codex if present) so fresh PC installs
    automatically list every custom skill created here.
    Skips plugin-dir copy when ~/.gemini/config/skills/<name>/SKILL.md already exists on
    the authoring machine so Antigravity never shows duplicate entries.
    """
    home = Path.home()
    repo_skills_dir = REPO_ROOT / "skills"
    if not repo_skills_dir.exists():
        return 0

    plugin_skills_dir = home / ".gemini" / "config" / "plugins" / "antigravity-workstation" / "skills"
    global_skills_dir = home / ".gemini" / "config" / "skills"
    home_agents_skills_dir = home / ".agents" / "skills"
    plugin_skills_dir.mkdir(parents=True, exist_ok=True)
    # Exclude ~/.agents/skills because Antigravity natively scans it alongside plugin & global user skills
    # (copying there created 79 duplicate entries consuming <skills> context budget).
    optional_roots = [
        r for r in (home / ".claude" / "skills", home / ".codex" / "skills")
        if r.parent.exists()
    ]
    for r in optional_roots:
        r.mkdir(parents=True, exist_ok=True)

    ignore_fn = shutil.ignore_patterns("._*", "__pycache__", ".pytest_cache", ".DS_Store", "*.pyc", "*.pyo")
    ws_agents_skills = REPO_ROOT / ".agents" / "skills"
    ws_agents_skills.mkdir(parents=True, exist_ok=True)
    ws_priority_skills = {
        "aegis-health-ai-reels-engine",
        "aegis-motion-3d-director",
        "aegis-script-writer",
        "aegis-blog-autopublisher",
        "exa-tavily-serper-search",
        "find-skills",
    }
    registered = 0
    deduped_home_agents = 0

    for sdir in sorted(repo_skills_dir.iterdir()):
        if not sdir.is_dir() or sdir.name.startswith((".", "_")):
            continue
        if not (sdir / "SKILL.md").exists():
            continue

        # Unlink stale/broken global symlinks pointing into ~/.agents/skills so canonical plugin copy takes over cleanly
        global_entry = global_skills_dir / sdir.name
        if global_entry.is_symlink():
            if not global_entry.exists() or ".agents" in str(global_entry.readlink()):
                global_entry.unlink()

        # Only copy into plugin skills if the host doesn't already have an authoring copy in ~/.gemini/config/skills
        has_global_copy = (global_skills_dir / sdir.name / "SKILL.md").exists()
        if not has_global_copy:
            shutil.copytree(sdir, plugin_skills_dir / sdir.name, dirs_exist_ok=True, ignore=ignore_fn)
        has_plugin_copy = (plugin_skills_dir / sdir.name / "SKILL.md").exists()

        # Remove ONLY workstation-owned duplicate directories/symlinks from ~/.agents/skills (never touch 3rd-party skills)
        if has_global_copy or has_plugin_copy:
            dup_in_home_agents = home_agents_skills_dir / sdir.name
            if dup_in_home_agents.is_symlink():
                dup_in_home_agents.unlink()
                deduped_home_agents += 1
            elif dup_in_home_agents.exists() and dup_in_home_agents.is_dir():
                shutil.rmtree(dup_in_home_agents, ignore_errors=True)
                deduped_home_agents += 1

        if sdir.name in ws_priority_skills:
            shutil.copytree(sdir, ws_agents_skills / sdir.name, dirs_exist_ok=True, ignore=ignore_fn)
        for opt_root in optional_roots:
            opt_dst = opt_root / sdir.name
            if opt_dst.is_symlink():
                if not opt_dst.exists() or ".agents" in str(opt_dst.readlink()):
                    opt_dst.unlink()
                else:
                    continue
            shutil.copytree(sdir, opt_dst, dirs_exist_ok=True, ignore=ignore_fn)
        registered += 1

    # Also sweep ~/.agents/skills for any repo/plugin-owned duplicate entries (preserves 3rd-party skills like Cloudflare)
    if home_agents_skills_dir.exists():
        owned_names = {
            p.name for p in plugin_skills_dir.iterdir()
            if p.is_dir() and not p.name.startswith((".", "_"))
        } | {
            p.name for p in global_skills_dir.iterdir()
            if p.is_dir() and not p.name.startswith((".", "_"))
        }
        for ha_entry in list(home_agents_skills_dir.iterdir()):
            if ha_entry.name.startswith((".", "_")):
                continue
            if ha_entry.name in owned_names:
                if ha_entry.is_symlink():
                    ha_entry.unlink()
                    deduped_home_agents += 1
                elif ha_entry.is_dir():
                    shutil.rmtree(ha_entry, ignore_errors=True)
                    deduped_home_agents += 1

    dedup_note = f", removed {deduped_home_agents} duplicate(s) from ~/.agents/skills" if deduped_home_agents else ""
    print(f"  [OK] Registered {registered} bundled first-party workstation skills (zero-duplication mode{dedup_note}).")
    sync_hermes_skills()
    return registered


def _hermes_skill_category(skill_name: str) -> str:
    """Maps a skill name to its canonical sorted Hermes antigravity-skills category."""
    low = skill_name.lower()
    if low in {
        "aegis-health-ai-reels-engine",
        "aegis-motion-3d-director",
        "aegis-script-writer",
        "aegis-blog-autopublisher",
        "cinematic-marathi-podcast-production",
        "cinematic-film",
        "motion-video",
        "stage-type-motion",
        "story-reel",
        "rea-video",
        "explainer-video",
        "android-cli",
        "cpp-presentation-generator",
        "prp-context-engineering",
        "vibe-workflow-5-stage",
    } or low.startswith("aegis-"):
        return "custom-workflows"
    if low in {
        "affectui", "libraries-dev", "bencho", "boardui", "beui",
        "transitions-dev", "transitions-ds", "transitions-agent",
        "arc-ui", "evilcharts", "proton", "lottie-web", "paper-shaders", "orbui", "originkit",
        "unslop", "impeccable", "atropos", "vanta", "awesome-claude-design",
        "ui-ux-pro-max", "ui-ux-pro-max-skill", "emilkowalski-skills", "animate",
        "dickwu-apple-design-skill", "apple-design", "open-design", "pretext",
        "reimagine-it", "hairline", "opendots", "magic-mcp", "21st-ui",
        "modern-web-guidance", "chrome-extensions", "composition-patterns",
        "web-design-guidelines", "frontend-design", "frontend-ui-engineering",
        "hallmark", "pixelcore",
    } or low.startswith(("21st", "vercel-", "react-")):
        return "ui-design-motion"
    if low in {
        "jolteon", "sculta", "hullyeah", "bonedry", "bob", "blendrelay-mcp",
        "img2threejs", "3d-animator-lite", "cinetic", "cinetic-studio",
        "make-the-film", "cinematic-skill", "claude-animation-skills",
        "freevideo", "anidoodle", "papercraft", "mg-styles-15",
        "motion-design-skill", "lottie-motion-design", "motion-skills",
        "talking-head-b-roll", "animated-infographic", "motion-art-direction",
        "chart-animation", "repo-launch-video", "lower-thirds",
        "animation-principles", "javascript-animation", "hyperframes",
        "seam-craft", "cut-the-curve", "motion-doctrine", "style-sampling",
        "oversized-cursor", "ffmpeg-skill", "huashu-motion", "manimgx",
        "motion-video-kit", "business-motion-film", "motionmaxxing", "openfilm", "motion-canvas",
        "lemo-opuscar", "open-higgsfield", "higgsfield-video", "longcat-video",
        "bible-strong-avatar-lab", "sculpting", "retopology", "rigging",
        "animation", "lighting", "lookdev", "materials", "rendering",
        "compositing", "uv-workflow", "texture-workflow", "geometry-nodes",
        "procedural-modeling", "physics-sim", "cloth-sim", "hair-groom",
        "lod-pipeline", "collision-proxy", "asset-optimization", "scene-assembly",
        "set-dressing", "archviz", "camera-cinematography", "qa-review",
        "vfx-fx", "hard-surface", "meshy-3d", "visual-console-eras",
        "analog-found-footage-horror", "cosmic-eldritch-horror",
        "indie-horror-aesthetics", "mascot-puppet-horror",
    } or low.startswith(("blender-", "cas-", "remotion-", "opentv", "genre-")) or low.endswith(("-style", "-mood", "-worlds", "-artist", "-export")):
        return "video-3d-cinema"
    if low in {
        "agent-skills", "api-and-interface-design", "browser-testing-with-devtools",
        "ci-cd-and-automation", "code-review-and-quality", "code-simplification",
        "constraint-driven-development", "context-engineering",
        "debugging-and-error-recovery", "deprecation-and-migration",
        "documentation-and-adrs", "doubt-driven-development",
        "git-workflow-and-versioning", "idea-refine", "incremental-implementation",
        "interview-me", "observability-and-instrumentation",
        "performance-optimization", "planning-and-task-breakdown",
        "security-and-hardening", "shipping-and-launch",
        "source-driven-development", "spec-driven-development",
        "test-driven-development", "using-agent-skills", "graphify", "archify",
        "spannercg", "find-docs", "go-modern-guidelines", "anthropic-skills",
        "webapp-testing", "mcp-builder", "skill-creator", "pdf", "docx", "xlsx",
        "pptx", "openmaic",
    } or low.startswith(("supabase", "context7")):
        return "sdlc-engineering"
    if low in {"strix", "0security", "chicane", "zword", "rea"} or low.startswith("cloudflare-security-audit"):
        return "security-audit"
    if low in {
        "exa-tavily-serper-search",
        "build-with-exa",
        "agent-reach",
        "scrapling",
        "scrapling-official",
        "open-seo",
    } or low.startswith("tavily-"):
        return "web-research"
    if low in {"scientific-agent-skills", "timesfm", "tradingagents", "ruview", "gods-eye-view"}:
        return "data-science-finance"
    if low.startswith("indian-"):
        return "indian-legal"
    if low.startswith("aie-") or low == "ai-engineering-from-scratch":
        return "aie-curriculum"
    if low.startswith("egm-") or low == "elephant-goldfish-model":
        return "egm"
    if low.startswith("cloudflare") or low in {"agents-sdk", "durable-objects", "nextjs-on-cloudflare", "sandbox-migrate-to-next", "sandbox-next", "sandbox-stable", "turnstile-spin", "web-perf", "workers-best-practices"}:
        return "cloudflare"
    if low.startswith("firebase") or low in {"firestore-rules-creation", "extension-to-functions-codebase", "xcode-project-setup"}:
        return "firebase"
    return "antigravity-workstation"


def sync_hermes_skills() -> Dict[str, Any]:
    """
    Syncs canonical Antigravity plugin skills and bundled first-party skills into the fast
    Hermes external skills directory (~/.hermes/antigravity-skills/) with zero duplicates.
    No-ops cleanly when Hermes Agent CLI/Desktop is not installed.
    """
    home = Path.home()
    hermes_home_env = os.environ.get("HERMES_HOME", "").strip()
    hermes_present = (
        (home / ".hermes").exists()
        or bool(hermes_home_env and Path(hermes_home_env).expanduser().exists())
        or bool(shutil.which("hermes"))
        or Path("/Applications/Hermes Agent.app").exists()
    )
    if not hermes_present:
        return {"synced_bundled": 0, "synced_plugin": 0, "skipped_not_installed": True}

    if (home / ".hermes").exists() or sys.platform == "darwin":
        hermes_skills_root = home / ".hermes" / "antigravity-skills"
    else:
        hermes_skills_root = Path(hermes_home_env).expanduser() / "antigravity-skills"

    hermes_skills_root.mkdir(parents=True, exist_ok=True)
    ignore_fn = shutil.ignore_patterns(
        "._*", "__pycache__", ".pytest_cache", ".DS_Store", "*.pyc", "*.pyo",
        "node_modules", ".venv", "models", "target", ".git"
    )

    dedicated_categories = (
        "custom-workflows",
        "ui-design-motion",
        "video-3d-cinema",
        "sdlc-engineering",
        "security-audit",
        "web-research",
        "data-science-finance",
        "indian-legal",
        "cloudflare",
        "firebase",
        "egm",
        "aie-curriculum",
    )
    dedicated_names: set = set()
    # Prune any stale cross-category duplicates inside Hermes first so category moves stay clean
    for cat in dedicated_categories:
        cat_dir = hermes_skills_root / cat
        cat_dir.mkdir(parents=True, exist_ok=True)
        for item in list(cat_dir.iterdir()):
            if item.name.startswith((".", "_")):
                continue
            expected_cat = _hermes_skill_category(item.name)
            if expected_cat != cat:
                if item.is_symlink():
                    item.unlink()
                elif item.is_dir():
                    shutil.rmtree(item, ignore_errors=True)
                continue
            if item.is_dir():
                dedicated_names.add(item.name.lower())
    ws_pre = hermes_skills_root / "antigravity-workstation"
    if ws_pre.exists():
        for item in list(ws_pre.iterdir()):
            if item.name.startswith((".", "_")):
                continue
            if _hermes_skill_category(item.name) != "antigravity-workstation":
                if item.is_symlink():
                    item.unlink()
                elif item.is_dir():
                    shutil.rmtree(item, ignore_errors=True)

    synced_bundled = 0
    synced_plugin = 0
    repo_skills_dir = REPO_ROOT / "skills"
    if repo_skills_dir.exists():
        for sdir in sorted(repo_skills_dir.iterdir()):
            if not sdir.is_dir() or sdir.name.startswith((".", "_")):
                continue
            if not (sdir / "SKILL.md").exists():
                continue
            cat = _hermes_skill_category(sdir.name)
            dest = hermes_skills_root / cat / sdir.name
            try:
                shutil.copytree(sdir, dest, dirs_exist_ok=True, ignore=ignore_fn)
                synced_bundled += 1
                if cat != "antigravity-workstation":
                    dedicated_names.add(sdir.name.lower())
                    dup_dir = hermes_skills_root / "antigravity-workstation" / sdir.name
                    if dup_dir.is_symlink():
                        dup_dir.unlink()
                    elif dup_dir.exists() and dup_dir.is_dir():
                        shutil.rmtree(dup_dir, ignore_errors=True)
            except Exception as exc:
                print(f"  [WARN] Could not sync Hermes bundled skill {sdir.name}: {exc}")

    plugin_skills_dir = home / ".gemini" / "config" / "plugins" / "antigravity-workstation" / "skills"
    ws_bucket = hermes_skills_root / "antigravity-workstation"
    ws_bucket.mkdir(parents=True, exist_ok=True)
    if plugin_skills_dir.exists():
        for sdir in sorted(plugin_skills_dir.iterdir()):
            if not sdir.is_dir() or sdir.name.startswith((".", "_")):
                continue
            if sdir.name.lower() == "beui-pro":
                continue
            if not (sdir / "SKILL.md").exists():
                continue
            if sdir.name.lower() in dedicated_names:
                continue
            cat = _hermes_skill_category(sdir.name)
            if cat != "antigravity-workstation":
                dedicated_names.add(sdir.name.lower())
                dup_dir = ws_bucket / sdir.name
                if dup_dir.is_symlink():
                    dup_dir.unlink()
                elif dup_dir.exists() and dup_dir.is_dir():
                    shutil.rmtree(dup_dir, ignore_errors=True)
            dest = hermes_skills_root / cat / sdir.name
            try:
                if sdir.is_symlink():
                    target_real = sdir.resolve()
                    if dest.is_symlink():
                        if dest.resolve() != target_real:
                            dest.unlink()
                            dest.symlink_to(target_real)
                    elif dest.exists():
                        shutil.rmtree(dest, ignore_errors=True)
                        dest.symlink_to(target_real)
                    else:
                        dest.symlink_to(target_real)
                else:
                    if dest.is_symlink():
                        dest.unlink()
                    shutil.copytree(sdir, dest, dirs_exist_ok=True, ignore=ignore_fn)
                synced_plugin += 1
            except Exception as exc:
                print(f"  [WARN] Could not sync Hermes plugin skill {sdir.name}: {exc}")

    print(
        f"  [OK] Synced Hermes skills -> {hermes_skills_root}: "
        f"{synced_bundled} bundled + {synced_plugin} plugin/repo skills (zero-duplication)."
    )
    allowed_top_level = set(dedicated_categories) | {"antigravity-workstation"}
    removed_stray = 0
    for entry in list(hermes_skills_root.iterdir()):
        if entry.name.startswith("."):
            continue
        if entry.name not in allowed_top_level:
            try:
                if entry.is_symlink():
                    entry.unlink()
                elif entry.is_dir():
                    shutil.rmtree(entry, ignore_errors=True)
                else:
                    entry.unlink()
                removed_stray += 1
            except Exception as exc:
                print(f"  [WARN] Could not remove stray Hermes top-level entry {entry.name}: {exc}")
    if removed_stray:
        print(f"  [CLEAN] Removed {removed_stray} stray top-level Hermes entry/entries.")
    return {"synced_bundled": synced_bundled, "synced_plugin": synced_plugin, "root": str(hermes_skills_root)}


def _run_vscode_quarantine_guard() -> int:
    """Quarantines risky .vscode auto-exec files inside cloned third-party tools/* repos."""
    try:
        if str(TOOLS_DIR) not in sys.path:
            sys.path.insert(0, str(TOOLS_DIR))
        import security_auditor
        res = security_auditor.scan_vscode_autoexec_vectors(quarantine=True)
        q_count = len(res.get("quarantined", []))
        if q_count:
            print(f"  [SECURITY] Quarantined {q_count} risky third-party .vscode config(s) against CVE-2026-70094.")
        return q_count
    except Exception:
        return 0


def _fetch_or_clone_single_repo(
    name: str,
    url: str,
    target_path: Optional[Path] = None,
    apply_updates: bool = True,
) -> Tuple[str, str, str]:
    """
    Clones missing repositories, repairs directories missing `.git` via atomic shallow re-clone,
    fetches upstream HEAD, and (when apply_updates=True & working tree is clean) fast-forwards
    to FETCH_HEAD via `git reset --hard FETCH_HEAD`.
    """
    if target_path is None:
        target_path = TOOLS_DIR / name

    if not target_path.exists() or not any(target_path.iterdir()):
        return _clone_single_repo(name, url)

    env = os.environ.copy()
    env["GIT_TERMINAL_PROMPT"] = "0"

    git_dir = target_path / ".git"
    if not git_dir.exists():
        tmp_dir = target_path.parent / f".{name}.reclone_tmp"
        if tmp_dir.exists():
            shutil.rmtree(tmp_dir, ignore_errors=True)
        try:
            res = subprocess.run(
                [
                    "git", "clone", "--depth", "1", "--single-branch",
                    "--no-tags", "--filter=blob:none", url, str(tmp_dir)
                ],
                capture_output=True,
                text=True,
                timeout=120,
                check=False,
                env=env,
            )
            if res.returncode == 0 and (tmp_dir / ".git").exists():
                new_sha = subprocess.run(
                    ["git", "-C", str(tmp_dir), "rev-parse", "--short", "HEAD"],
                    capture_output=True, text=True, timeout=5, check=False, env=env
                ).stdout.strip() or "ok"
                shutil.rmtree(target_path, ignore_errors=True)
                tmp_dir.rename(target_path)
                return (name, "recloned", new_sha)
            err = (res.stderr or res.stdout or f"exit {res.returncode}").strip()[:80]
            shutil.rmtree(tmp_dir, ignore_errors=True)
            return (name, "reclone_failed", err)
        except Exception as exc:
            shutil.rmtree(tmp_dir, ignore_errors=True)
            return (name, "reclone_error", str(exc)[:80])

    try:
        old_sha = subprocess.run(
            ["git", "-C", str(target_path), "rev-parse", "--short", "HEAD"],
            capture_output=True, text=True, timeout=5, check=False, env=env
        ).stdout.strip()

        res = subprocess.run(
            ["git", "-C", str(target_path), "fetch", "--depth=1", "origin"],
            capture_output=True,
            text=True,
            timeout=25,
            check=False,
            env=env,
        )
        if res.returncode != 0:
            err = (res.stderr or res.stdout or f"exit {res.returncode}").strip()[:80]
            return (name, "fetch_failed", err)

        new_sha = subprocess.run(
            ["git", "-C", str(target_path), "rev-parse", "--short", "FETCH_HEAD"],
            capture_output=True, text=True, timeout=5, check=False, env=env
        ).stdout.strip()

        if old_sha and new_sha and old_sha == new_sha:
            return (name, "up_to_date", old_sha)

        if not apply_updates:
            return (name, "fetched", f"{old_sha} -> {new_sha}")

        dirty_mods = subprocess.run(
            ["git", "-C", str(target_path), "-c", "core.fileMode=false", "diff", "--diff-filter=M", "--name-only"],
            capture_output=True, text=True, timeout=10, check=False, env=env
        ).stdout.strip()
        if dirty_mods:
            return (name, "skipped_dirty", f"local edits; remote={new_sha}")

        # Normalize exFAT fileMode noise & flattened symlink directories so upstream fast-forward succeeds
        subprocess.run(
            ["git", "-C", str(target_path), "config", "core.fileMode", "false"],
            capture_output=True, text=True, timeout=5, check=False, env=env
        )
        deleted_modes = subprocess.run(
            ["git", "-C", str(target_path), "-c", "core.fileMode=false", "diff", "--summary"],
            capture_output=True, text=True, timeout=10, check=False, env=env
        ).stdout.splitlines()
        for line in deleted_modes:
            if line.strip().startswith("delete mode 120000 "):
                rel_sym = line.strip().split("delete mode 120000 ", 1)[1].strip()
                sym_path = target_path / rel_sym
                if sym_path.is_dir() and not sym_path.is_symlink():
                    shutil.rmtree(sym_path, ignore_errors=True)

        rst = subprocess.run(
            ["git", "-C", str(target_path), "reset", "--hard", "FETCH_HEAD"],
            capture_output=True, text=True, timeout=20, check=False, env=env
        )
        if rst.returncode == 0:
            return (name, "updated", f"{old_sha} -> {new_sha}")
        err = (rst.stderr or rst.stdout or f"exit {rst.returncode}").strip()[:80]
        return (name, "reset_failed", err)
    except Exception as exc:
        return (name, "fetch_error", str(exc)[:80])


def check_updates_all_repositories(parallel_workers: int = 10) -> Dict[str, Any]:
    """Fast parallel upstream check via `git ls-remote origin HEAD` (~3-5s for all 55 repos)."""
    env = os.environ.copy()
    env["GIT_TERMINAL_PROMPT"] = "0"

    def _probe(name: str, url: str) -> Dict[str, str]:
        d = TOOLS_DIR / name
        if not d.exists() or not any(d.iterdir()):
            return {"name": name, "status": "missing", "local_sha": "", "remote_sha": "", "local_date": ""}
        if not (d / ".git").exists():
            return {"name": name, "status": "missing_git", "local_sha": "", "remote_sha": "", "local_date": ""}
        try:
            local_sha = subprocess.run(
                ["git", "-C", str(d), "rev-parse", "HEAD"],
                capture_output=True, text=True, timeout=5, check=False, env=env
            ).stdout.strip()
            local_date = subprocess.run(
                ["git", "-C", str(d), "log", "-1", "--format=%cs"],
                capture_output=True, text=True, timeout=5, check=False, env=env
            ).stdout.strip()
            ls_r = subprocess.run(
                ["git", "-C", str(d), "ls-remote", "origin", "HEAD"],
                capture_output=True, text=True, timeout=12, check=False, env=env
            )
            remote_sha = ls_r.stdout.strip().split()[0] if (ls_r.returncode == 0 and ls_r.stdout.strip()) else ""
            if not remote_sha:
                return {"name": name, "status": "error", "local_sha": local_sha[:7], "remote_sha": "", "local_date": local_date}
            status = "update_available" if remote_sha != local_sha else "up_to_date"
            return {"name": name, "status": status, "local_sha": local_sha[:7], "remote_sha": remote_sha[:7], "local_date": local_date}
        except Exception:
            return {"name": name, "status": "error", "local_sha": "", "remote_sha": "", "local_date": ""}

    rows: List[Dict[str, str]] = []
    with ThreadPoolExecutor(max_workers=parallel_workers) as pool:
        futs = [pool.submit(_probe, n, u) for n, u in CURATED_REPOS]
        for fut in as_completed(futs):
            rows.append(fut.result())
    rows.sort(key=lambda r: r["name"].lower())

    outdated = [r for r in rows if r["status"] in ("update_available", "missing_git", "missing")]
    up_to_date = sum(1 for r in rows if r["status"] == "up_to_date")
    errors = sum(1 for r in rows if r["status"] == "error")
    return {
        "total": len(rows),
        "updates_available": len(outdated),
        "up_to_date": up_to_date,
        "errors": errors,
        "outdated_repos": outdated,
        "repos": rows,
    }


def fetch_all_repositories(
    repo_names: Optional[List[str]] = None,
    parallel_workers: int = 6,
    apply_updates: bool = True,
) -> Dict[str, Any]:
    """
    Fetches, repairs missing `.git` dirs, and fast-forwards all curated repositories (cloning any
    missing ones) plus optional WORKSTATION_EXTRA_REPOS in parallel, then re-registers skills and
    rebuilds the compact skill router index.
    """
    all_targets = [(name, url, TOOLS_DIR / name) for name, url in CURATED_REPOS]
    for name, url, p in _load_extra_repos_from_env():
        if p.exists():
            all_targets.append((name, url, p))

    if repo_names:
        filter_set = set(r.strip().lower() for r in repo_names if r.strip())
        all_targets = [t for t in all_targets if t[0].lower() in filter_set]

    print("=" * 68, flush=True)
    print(f"  [TOOLS MANAGER] Updating {len(all_targets)} Repositories (Parallel, apply={apply_updates})", flush=True)
    print("=" * 68, flush=True)

    updated = 0
    recloned = 0
    cloned = 0
    up_to_date = 0
    errors = 0
    details: List[Dict[str, str]] = []

    with ThreadPoolExecutor(max_workers=parallel_workers) as pool:
        futures = {
            pool.submit(_fetch_or_clone_single_repo, n, u, p, apply_updates): n
            for n, u, p in all_targets
        }
        for fut in as_completed(futures):
            name, status, detail = fut.result()
            details.append({"name": name, "status": status, "detail": detail})
            if status == "updated":
                updated += 1
                print(f"  [UPDATED]   {name:<30} -> {detail}", flush=True)
            elif status == "recloned":
                recloned += 1
                print(f"  [RECLONED]  {name:<30} -> {detail}", flush=True)
            elif status == "cloned":
                cloned += 1
                print(f"  [CLONED]    {name:<30} -> {detail}", flush=True)
            elif status in ("up_to_date", "fetched", "present"):
                up_to_date += 1
                print(f"  [OK]        {name:<30} -> {status} ({detail})", flush=True)
            else:
                errors += 1
                print(f"  [NOTE]      {name:<30} -> {status}: {detail}", flush=True)

    print("-" * 68, flush=True)
    print(
        f"Summary: {updated} updated, {recloned} recloned, {cloned} cloned, "
        f"{up_to_date} up-to-date, {errors} failed/noted across {len(all_targets)} repos.",
        flush=True,
    )
    print("-" * 68, flush=True)

    register_all_32_repo_skills()
    register_curated_subskills()
    register_bundled_first_party_skills()
    _run_vscode_quarantine_guard()
    indexed_count = 0
    try:
        if str(TOOLS_DIR) not in sys.path:
            sys.path.insert(0, str(TOOLS_DIR))
        import skill_router
        indexed_count = len(skill_router.build_or_load_skill_index(force_rebuild=True))
        print(f"  [OK] Rebuilt compact workstation skill index: {indexed_count} indexed skills.")
    except Exception as exc:
        print(f"  [WARN] Could not rebuild skill index: {exc}")

    return {
        "total": len(all_targets),
        "updated": updated,
        "recloned": recloned,
        "cloned": cloned,
        "up_to_date": up_to_date,
        "errors": errors,
        "indexed_skills": indexed_count,
        "details": sorted(details, key=lambda d: d["name"].lower()),
    }


def clone_missing_tools() -> None:
    print("=" * 65)
    print(f"  [TOOLS MANAGER] Verifying & Syncing All {len(CURATED_REPOS)} Curated Repositories")
    print("=" * 65)

    installed_count = 0
    cloned_count = 0
    failed_count = 0

    missing = []
    for name, url in CURATED_REPOS:
        target_path = TOOLS_DIR / name
        if target_path.exists() and any(target_path.iterdir()):
            print(f"  [OK]      {name:<26} (already present)")
            installed_count += 1
        else:
            missing.append((name, url))

    if missing:
        print(f"  [*] Cloning {len(missing)} repository(ies) in parallel (6 workers)...")
        with ThreadPoolExecutor(max_workers=6) as pool:
            futures = {pool.submit(_clone_single_repo, n, u): n for n, u in missing}
            for fut in as_completed(futures):
                name, status, detail = fut.result()
                if status in ("present", "cloned"):
                    print(f"  [CLONED]  {name:<26} -> DONE")
                    installed_count += 1
                    if status == "cloned":
                        cloned_count += 1
                else:
                    print(f"  [FAILED]  {name:<26} -> {detail}")
                    failed_count += 1

    print("\n" + "-" * 65)
    print(f"Summary: {installed_count}/{len(CURATED_REPOS)} available ({cloned_count} newly cloned, {failed_count} failed)")
    print("-" * 65)
    register_all_32_repo_skills()
    register_curated_subskills()
    register_bundled_first_party_skills()
    _run_vscode_quarantine_guard()


def audit_tools() -> None:
    print("\n" + "=" * 65)
    print(f"  {'TOOL NAME':<26} | {'STATUS':<12} | {'TYPE':<20}")
    print("=" * 65)

    for name, _ in CURATED_REPOS:
        target_path = TOOLS_DIR / name
        if not target_path.exists() or not any(target_path.iterdir()):
            status = "MISSING"
            tool_type = "Uncloned"
        else:
            status = "READY"
            has_py = any(target_path.glob("*.py")) or (target_path / "pyproject.toml").exists()
            has_js = (target_path / "package.json").exists()
            has_skill = (target_path / "SKILL.md").exists() or any(
                p for p in target_path.glob("**/SKILL.md") if not p.name.startswith("._")
            )

            types = []
            if has_py:
                types.append("Python")
            if has_js:
                types.append("Node/JS")
            if has_skill:
                types.append("Skill/Rule")
            tool_type = ", ".join(types) if types else "Repo/Docs"

        print(f"  {name:<26} | {status:<12} | {tool_type:<20}")
    print("=" * 65)


if __name__ == "__main__":
    action = sys.argv[1] if len(sys.argv) > 1 else "sync"
    if action == "audit":
        audit_tools()
    elif action == "register-skills":
        register_all_32_repo_skills()
        register_curated_subskills()
        register_bundled_first_party_skills()
    elif action in ("sync-local-skills", "harvest"):
        harvest_local_skills_to_repo()
        register_bundled_first_party_skills()
        try:
            if str(TOOLS_DIR) not in sys.path:
                sys.path.insert(0, str(TOOLS_DIR))
            import skill_router
            idx = skill_router.build_or_load_skill_index(force_rebuild=True)
            print(f"  [OK] Rebuilt workstation skill index: {len(idx)} total indexed skills.")
        except Exception as exc:
            print(f"  [WARN] Could not rebuild skill index: {exc}")
    elif action in ("check-updates", "outdated"):
        summary = check_updates_all_repositories()
        print(json.dumps({
            "total": summary["total"],
            "updates_available": summary["updates_available"],
            "up_to_date": summary["up_to_date"],
            "errors": summary["errors"],
            "outdated_repos": summary["outdated_repos"],
        }, indent=2))
    elif action in ("fetch", "auto-fetch", "pull", "update", "upgrade"):
        repo_filter = sys.argv[2:] if len(sys.argv) > 2 else None
        fetch_all_repositories(repo_names=repo_filter, apply_updates=True)
        audit_tools()
    elif action in ("sync-hermes", "hermes"):
        res = sync_hermes_skills()
        print(json.dumps(res, indent=2))
    elif action in ("security-audit", "security"):
        if str(TOOLS_DIR) not in sys.path:
            sys.path.insert(0, str(TOOLS_DIR))
        import security_auditor
        harden = "--harden" in sys.argv[2:]
        report = security_auditor.apply_safe_hardening() if harden else security_auditor.run_full_security_audit()
        print(json.dumps(report, indent=2))
    else:
        clone_missing_tools()
        audit_tools()
