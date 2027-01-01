#!/usr/bin/env python3
"""
tools/skill_router.py
Zero-Name Automatic Repository & Skill Router for the Antigravity Workstation.

Automatically maps ANY natural-language user prompt (from ANY project directory on the laptop)
to the 107 installed tool repositories, 88 bundled first-party skills, and 1,000+ SKILL.md runbooks
sorted across 10 canonical categories without requiring the user to mention repository or skill names.
"""

import functools
import json
import os
import re
import sys
import time
from pathlib import Path
from typing import Dict, List, Any

_LOCAL_TOOLS_DIR = Path(__file__).resolve().parent
_CENTRAL_TOOLS_DIR = Path.home() / ".agent-workstation" / "repo" / "tools"
TOOLS_DIR = _CENTRAL_TOOLS_DIR if (_CENTRAL_TOOLS_DIR / "9router").exists() and not (_LOCAL_TOOLS_DIR / "9router").exists() else _LOCAL_TOOLS_DIR
WORKSPACE_ROOT = TOOLS_DIR.parent
CACHE_DIR = Path.home() / ".agent_workstation"
CACHE_DIR.mkdir(parents=True, exist_ok=True)
SKILL_INDEX_CACHE = CACHE_DIR / "skills_index_v1.json"
_MEM_INDEX_CACHE: Dict[str, Any] = {"mtime": 0.0, "repo_count": 0, "entries": None}

CANONICAL_CATEGORIES: List[Dict[str, str]] = [
    {"id": "ui-design-motion", "label": "UI, Motion & Charts", "description": "React/Next.js/RN components, transitions, agent UI, dashboards, charts, Apple HIG & design systems."},
    {"id": "video-3d-cinema", "label": "Video, 3D & Cinema", "description": "Reels engines, documentaries, programmatic films, motion graphics, Blender/CAD/PBR & avatars."},
    {"id": "sdlc-engineering", "label": "SDLC & Full-Stack", "description": "Planning, specs, TDD, debugging, CI/CD, Supabase, Context7 docs, Go, Android & Office artifacts."},
    {"id": "ai-agents-orchestration", "label": "Agents & Routing", "description": "Multi-agent swarms, LLM routers, memory, computer-use, overnight builders & social simulation."},
    {"id": "security-audit", "label": "Security & RE", "description": "Pentesting, OWASP, container/MCP auditing, deception proxy & binary reverse-engineering."},
    {"id": "web-research", "label": "Search, Scrape & SEO", "description": "Exa, Tavily, Serper fact-checking, stealth scraping, SEO & anti-slop copywriting."},
    {"id": "data-science-finance", "label": "Data, Science & Quant", "description": "Scientific research, bioinformatics, TimesFM forecasting, trading agents & spatial telemetry."},
    {"id": "indian-legal", "label": "Indian Legal", "description": "Case analysis, arbitration, IP litigation, BSA 2023 / Sec 65B forensics & limitation checks."},
    {"id": "aie-curriculum", "label": "AI Curriculum", "description": "542-lesson AI engineering from scratch, certifications, interactive tutor & visual explainers."},
    {"id": "cloud-platform", "label": "Cloud & Platforms", "description": "Cloudflare Workers/Zero Trust/Durable Objects, Firebase, Auth & edge deployments."},
]


def classify_skill_category(name: str, repo: str = "", rel_path: str = "", description: str = "") -> str:
    """Assigns every indexed skill or repo deterministically to one of the 10 CANONICAL_CATEGORIES."""
    n = (name or "").lower()
    r = (repo or "").lower()
    p = (rel_path or "").lower()
    if n.startswith("indian-") or r.startswith("indian-"):
        return "indian-legal"
    if n.startswith("aie-") or r.startswith("aie-") or r == "ai-engineering-from-scratch":
        return "aie-curriculum"
    if (
        n.startswith(("cloudflare", "firebase", "firestore-", "sandbox-", "workers-", "turnstile-", "gateway-"))
        or n in {"agents-sdk", "durable-objects", "nextjs-on-cloudflare", "web-perf", "wrangler", "k2", "xcode-project-setup", "extension-to-functions-codebase"}
    ) and "security-audit" not in n and "security-audit" not in r:
        return "cloud-platform"
    if r in {"strix", "0security", "chicane", "zword", "rea", "cloudflare-security-audit-skill", "cloudflare-security-audit"} or n in {
        "security-audit", "cloudflare-security-audit", "0security", "strix", "chicane", "zword", "rea",
    }:
        return "security-audit"
    if r in {"exa-tavily-serper-search", "build-with-exa", "tavily-search", "tavily-research", "tavily-monitor", "agent-reach", "scrapling", "scrapling-official", "open-seo"} or n.startswith("tavily-"):
        return "web-research"
    if r in {"scientific-agent-skills", "timesfm", "tradingagents", "ruview", "gods-eye-view"}:
        return "data-science-finance"
    if r in {
        "affectui", "libraries-dev", "bencho", "boardui", "beui", "transitions-dev", "arc-ui", "evilcharts",
        "proton", "lottie-web", "paper-shaders", "orbui", "originkit",
        "unslop", "impeccable", "atropos", "vanta", "awesome-claude-design",
        "ui-ux-pro-max-skill", "ui-ux-pro-max", "emilkowalski-skills", "animate", "dickwu-apple-design-skill", "apple-design",
        "open-design", "pretext", "reimagine-it", "hairline", "opendots", "magic-mcp", "21st-ui",
        "modern-web-guidance", "vercel-agent-skills", "hallmark", "pixelcore", "frontend-ui-engineering",
    } or n in {
        "transitions-dev", "transitions-ds", "transitions-agent", "beui", "affectui", "libraries-dev", "boardui", "arc-ui", "bencho", "evilcharts", "paper-shaders", "orbui", "originkit",
        "unslop", "impeccable", "atropos", "vanta", "awesome-claude-design",
        "frontend-design", "frontend-ui-engineering", "web-design-guidelines", "react-best-practices", "react-view-transitions", "composition-patterns",
    }:
        return "ui-design-motion"
    if r in {
        "aegis-health-ai-reels-engine", "aegis-motion-3d-director", "aegis-script-writer",
        "cinematic-marathi-podcast-production", "cinematic-film", "cinematic-skill", "motion-video",
        "stage-type-motion", "story-reel", "rea-video", "explainer-video", "cinetic", "make-the-film",
        "claude-animation-skills", "3d-animator-lite", "lemo-opuscar", "remotion-skills",
        "open-higgsfield", "higgsfield-video", "longcat-video", "bible-strong-avatar-lab",
        "opentv", "bob", "blender-anything", "blender-skills", "blendrelay-mcp", "sculta",
        "jolteon", "hullyeah", "bonedry", "img2threejs", "freevideo", "anidoodle", "papercraft",
        "mg-styles-15", "motion-design-skill", "motion-skills", "hyperframes", "ffmpeg-skill",
        "huashu-motion", "manimgx", "motion-video-kit", "motionmaxxing", "openfilm", "motion-canvas",
    } or n.startswith(("cas-", "remotion-", "blender-", "opentv")):
        return "video-3d-cinema"
    if r in {
        "agent-orchestrator", "workstation-auto-router", "find-skills", "9router", "ruflo",
        "openclaude", "jcode", "radiant", "agentmemory", "hindsight", "freefall", "deskdive",
        "sleepytoken", "fastsh", "awesome-free-ai-apis", "mirofish", "minimind",
        "aegis-blog-autopublisher",
    }:
        return "ai-agents-orchestration"
    if r in {
        "agent-skills", "elephant-goldfish-model", "supabase-agent-skills", "context7", "context7-cli", "context7-mcp",
        "find-docs", "anthropic-skills", "graphify", "archify", "spannercg", "go-modern-guidelines",
        "openmaic", "cpp-presentation-generator", "prp-context-engineering", "vibe-workflow-5-stage",
        "android-cli",
    } or r.startswith("egm-") or n.startswith("egm-") or "/agent-skills/" in p or n in {
        "api-and-interface-design", "browser-testing-with-devtools", "ci-cd-and-automation",
        "code-review-and-quality", "code-simplification", "constraint-driven-development",
        "context-engineering", "debugging-and-error-recovery", "deprecation-and-migration",
        "documentation-and-adrs", "doubt-driven-development", "git-workflow-and-versioning",
        "idea-refine", "incremental-implementation", "interview-me", "observability-and-instrumentation",
        "performance-optimization", "planning-and-task-breakdown", "security-and-hardening",
        "shipping-and-launch", "source-driven-development", "spec-driven-development",
        "test-driven-development", "using-agent-skills",
    }:
        return "sdlc-engineering"
    return "ai-agents-orchestration"


# Deterministic Domain-to-Repo Intent Matrix covering all 107 Curated Repos & 88 Bundled Skills (10 Categories)
DOMAIN_INTENT_MATRIX: List[Dict[str, Any]] = [
    {
        "domain": "Workstation Orchestration, Performance, Gateway & Model Routing",
        "category": "ai-agents-orchestration",
        "repos": ["agent-orchestrator", "workstation-auto-router", "find-skills", "9router"],
        "keywords": [
            "banner", "auto-router", "auto router", "skill router", "auto skill", "auto model",
            "auto ai model", "ai model", "model routing", "model tier", "telemetry", "pre_invocation",
            "preinvocation", "hook", "orchestrate", "orchestrator", "workstation", "workstaion",
            "smart model", "model selection", "routing status", "gateway routing", "5-tier",
            "fastmcp", "nemotron", "argon", "carbon", "gemini-4-argon", "gemini-4-carbon",
            "gemini-3.8-flash", "manage_tools", "setup_wizard", "ollama", "antigravity",
            "laptop_api_server", "dashboard", "gateway", "disable ollama", "slowing", "ram usage",
            "find-skills", "find skills", "find a skill", "skills.sh", "npx skills", "install skill", "discover skill"
        ],
        "priority_files": [
            "workstation-auto-router/SKILL.md",
            "agent-orchestrator/SKILL.md",
            "../skills/find-skills/SKILL.md",
            "9router/skills/9router/SKILL.md"
        ]
    },
    {
        "domain": "Modern Web Platform, CWV, Accessibility & Browser APIs",
        "category": "ui-design-motion",
        "repos": ["modern-web-guidance", "vercel-agent-skills", "ui-ux-pro-max-skill", "frontend-ui-engineering"],
        "keywords": [
            "modern web", "modern-web-guidance", "core web vitals", "cwv", "inp", "lcp", "cls",
            "popover", "dialog", "view transition", "container query", "content-visibility",
            "wcag", "a11y", "accessible", "chrome extension", "manifest v3", "react performance",
            "next.js", "field-sizing", "anchor positioning", "web guidance"
        ],
        "priority_files": [
            "modern-web-guidance/skills/modern-web-guidance/SKILL.md",
            "vercel-agent-skills/skills/react-best-practices/SKILL.md",
            "vercel-agent-skills/skills/web-design-guidelines/SKILL.md"
        ]
    },
    {
        "domain": "Programmatic Film Studio, Code-Driven Cinema & Remotion",
        "category": "video-3d-cinema",
        "repos": ["cinetic", "make-the-film", "cinematic-skill", "anidoodle", "papercraft", "mg-styles-15", "motion-skills", "motion-design-skill", "hyperframes", "hallmark", "claude-animation-skills", "3d-animator-lite", "explainer-video", "lemo-opuscar", "remotion-skills", "LongCat-Video", "FreeVideo", "ffmpeg-skill", "huashu-motion", "manimgx", "motion-video-kit", "motionmaxxing", "openfilm", "motion-canvas"],
        "keywords": [
            "opuscar", "lemo-opuscar", "limo opuscar", "lemo", "film style", "short film",
            "code film", "remotion", "programmatic video", "explainer video", "promo video",
            "motion graphics", "watercolor film", "impasto", "ukiyo-e",
            "cinetic", "cinetic-studio", "cinetic studio", "launch film", "kinetic type",
            "make-the-film", "make the film", "workprint", "cinematic-skill", "cinematic-film",
            "cinematic video", "evidence board", "claude-animation-skills", "dan-koe", "dan koe",
            "zach-d-films", "zach d films", "zach-3d-films", "stick-figure", "map-route",
            "anthropic launch", "hyperframes", "3d-animator-lite", "freevideo", "minimax h3",
            "anidoodle", "hand-drawn doodle", "papercraft", "pop-up paper", "paper diorama",
            "mg-styles-15", "motion design skill", "lottiefiles", "talking-head-b-roll",
            "b-roll", "broll", "matching broll", "animated-infographic", "chart-animation",
            "lower-thirds", "seam-craft", "cut-the-curve", "hallmark", "anti-slop", "manim", "rembg",
            "ffmpeg-skill", "huashu-motion", "manimgx", "motion-video-kit", "business-motion-film",
            "motionmaxxing", "openfilm", "motion-canvas", "motion canvas", "vector explainer",
            "procedural animation", "generator animation"
        ],
        "priority_files": [
            "cinetic/skills/cinetic-studio/SKILL.md",
            "motion-canvas/README.md",
            "make-the-film/skills/make-the-film/SKILL.md",
            "../skills/cinematic-film/SKILL.md",
            "anidoodle/skills/anidoodle/SKILL.md",
            "papercraft/skills/papercraft/SKILL.md",
            "mg-styles-15/SKILL.md",
            "motion-skills/skills/talking-head-b-roll/SKILL.md",
            "motion-design-skill/skills/motion-design/SKILL.md",
            "hyperframes/.agents/skills/seam-craft/SKILL.md",
            "hallmark/skills/hallmark/SKILL.md",
            "ffmpeg-skill/skills/ffmpeg-skill/SKILL.md",
            "huashu-motion/skills/huashu-motion/SKILL.md",
            "manimgx/skills/manimgx/SKILL.md",
            "motion-video-kit/business-motion-film/SKILL.md",
            "motionmaxxing/SKILL.md",
            "openfilm/skills/openfilm/SKILL.md",
            "claude-animation-skills/README.md",
            "3d-animator-lite/skills/3d-animator-lite/SKILL.md",
            "explainer-video/skills/explainer-video/SKILL.md",
            "lemo-opuscar/plugin/skills/lemo-opuscar/SKILL.md",
            "remotion-skills/skills/remotion-best-practices/SKILL.md",
            "FreeVideo/SKILL.md"
        ]
    },
    {
        "domain": "Headless 3D CAD, Mesh Conditioning, Rigging, PBR Rendering & Blender MCP",
        "category": "video-3d-cinema",
        "repos": ["jolteon", "sculta", "hullyeah", "bonedry", "blendrelay-mcp", "blender-skills", "img2threejs", "3d-animator-lite", "bob", "blender-anything"],
        "keywords": [
            "sculta", "forma", "hullyeah", "hullyeah-3d", "bonedry", "bonedry-3d",
            "jolteon", "jolteon-mcp", "blendrelay", "blendrelay-mcp", "blender mcp",
            "blender-skills", "blender skill", "img2threejs", "image to threejs",
            "single image to 3d", "3d-animator-lite", "3d animator", "3d loop",
            "mesh conditioning", "retopology", "quad retopo", "uv pack", "convex hull",
            "ucx_", "rigging", "ik solver", "cloth sim", "xpbd", "skinning", "openpbr",
            "agx", "oidn3", "metal 3 render", "turntable render", "contact sheet 3d",
            "glb render", "3d cad", "b-rep", "headless 3d", "pbr render", "path tracer"
        ],
        "priority_files": [
            "jolteon/SKILL.md",
            "sculta/README.md",
            "hullyeah/SKILL.md",
            "bonedry/SKILL.md",
            "img2threejs/SKILL.md",
            "3d-animator-lite/skills/3d-animator-lite/SKILL.md",
            "blendrelay-mcp/README.md",
            "blender-skills/SKILLS_GUIDE.md",
            "bob/skills/bob/SKILL.md"
        ]
    },
    {
        "domain": "Studio Motion, Copy-Paste Transitions & Animated React Components (Top 3: Transitions.dev, Arc UI, beUI)",
        "category": "ui-design-motion",
        "repos": ["transitions-dev", "arc-ui", "beui", "libraries-dev", "bencho", "proton", "lottie-web", "paper-shaders", "orbui", "originkit", "atropos", "vanta", "emilkowalski-skills", "animate", "ui-ux-pro-max-skill", "hallmark"],
        "keywords": [
            "transitions.dev", "transitions-dev", "transitions-ds", "transitions-agent",
            "arc ui", "arc-ui", "arc-library", "uiarc", "beui", "beui.dev",
            "libraries.dev", "libraries-dev", "thinking orb", "thinking orbs",
            "liquid metal", "border beam", "bencho", "bencho.dev",
            "playful micro-interaction", "ui sound", "interface sound", "copy-paste transition",
            "css transition", "motion token", "studio site", "studio website", "calm animated",
            "react native animated", "shadcn animated", "bottom sheet", "sliding tabs",
            "shimmer text", "staggered reveal", "drawer animation",
            "paper shaders", "paper-shaders", "@paper-design/shaders", "@paper-design/shaders-react",
            "shaders.paper.design", "meshgradient", "dotorbit", "color panels",
            "webgl shader background", "glsl react shader",
            "originkit", "originkit.dev", "mcp.originkit.dev", "framer components",
            "smoky text", "pixel reveal", "coverflow carousel",
            "atropos", "atroposjs", "atropos.js", "3d tilt", "tilt card", "tilt cards", "parallax hover",
            "vanta", "vantajs", "vanta.js", "3d background", "3d backgrounds", "webgl background"
        ],
        "priority_files": [
            "transitions-dev/skills/transitions-dev/SKILL.md",
            "transitions-dev/skills/transitions-ds/SKILL.md",
            "transitions-dev/agent/skill/SKILL.md",
            "arc-ui/README.md",
            "beui/skills/beui/SKILL.md",
            "libraries-dev/skills/libraries-dev/SKILL.md",
            "paper-shaders/README.md",
            "originkit/skills/originkit/SKILL.md",
            "atropos/README.md",
            "vanta/README.md",
            "bencho/README.md"
        ]
    },
    {
        "domain": "AI Agent UI Components, Dashboards & Open-Source Charts (affectUI, BoardUI & Evil Charts)",
        "category": "ui-design-motion",
        "repos": ["affectui", "boardui", "evilcharts", "orbui", "OpenDots", "magic-mcp", "21st-ui", "ui-ux-pro-max", "frontend-ui-engineering"],
        "keywords": [
            "affectui", "agent ui", "agent tree", "tool call ui", "trace viewer",
            "agent handoff ui", "approval ui", "agent chat ui", "boardui", "boardui.com",
            "agentic interface", "evilcharts", "evil charts", "recharts", "shadcn chart",
            "dashboard chart", "dashboard charts", "data block", "data blocks",
            "analytics chart", "kpi dashboard", "chart ui",
            "orbui", "orb-ui", "orbui.dev", "voice orb", "agent state orb",
            "thinking sphere", "thought morph", "liquid glass background", "ai interface components"
        ],
        "priority_files": [
            "affectui/skills/affectui/SKILL.md",
            "boardui/plugins/boardui/skills/boardui/SKILL.md",
            "orbui/README.md",
            "evilcharts/README.md",
            "../skills/21st-ui/SKILL.md",
            "../skills/frontend-ui-engineering/SKILL.md"
        ]
    },
    {
        "domain": "Supabase, Postgres RLS, Migrations & Edge Functions",
        "category": "sdlc-engineering",
        "repos": ["supabase-agent-skills", "context7"],
        "keywords": [
            "supabase", "postgres", "postgresql", "rls", "row level security", "pgvector",
            "edge function", "sql migration", "query optimization"
        ],
        "priority_files": [
            "supabase-agent-skills/skills/supabase/SKILL.md",
            "supabase-agent-skills/skills/supabase-postgres-best-practices/SKILL.md"
        ]
    },
    {
        "domain": "Playwright Webapp Testing, MCP Builder & Document Artifacts",
        "category": "sdlc-engineering",
        "repos": ["anthropic-skills", "scrapling", "browser-testing-with-devtools"],
        "keywords": [
            "webapp-testing", "e2e test", "mcp server", "mcp-builder", "skill-creator",
            "generate pdf", "create docx", "create pptx", "create xlsx", "spreadsheet"
        ],
        "priority_files": [
            "anthropic-skills/skills/webapp-testing/SKILL.md",
            "anthropic-skills/skills/mcp-builder/SKILL.md",
            "anthropic-skills/skills/skill-creator/SKILL.md"
        ]
    },
    {
        "domain": "Swarm Intelligence & Parallel World Social Simulation",
        "category": "ai-agents-orchestration",
        "repos": ["MiroFish", "ruflo", "gods-eye-view"],
        "keywords": [
            "mirofish", "swarm intelligence", "prediction", "predict", "social simulation",
            "oasis", "parallel digital world", "gods eye", "opinion simulation", "public opinion",
            "counterfactual", "sandbox simulation", "rehearse", "scenario deduction", "agent society"
        ],
        "priority_files": [
            "../skills/MiroFish/SKILL.md",
            "MiroFish/README.md"
        ]
    },
    {
        "domain": "AI Engineering Curriculum & Claude Tutor",
        "category": "aie-curriculum",
        "repos": [
            "ai-engineering-from-scratch",
            "aie-blueprint-figure", "aie-build-project", "aie-check-understanding",
            "aie-claude-certification", "aie-course-guide", "aie-course-style",
            "aie-find-your-level", "aie-interview-prep", "aie-isometric-explainer",
            "aie-learn", "aie-learn-agent-skills", "aie-learn-mcp",
            "aie-learn-reverse-engineering", "aie-lesson-screen", "aie-mcpa-certification",
            "aie-motion-figure", "aie-start-learning", "aie-write-manual"
        ],
        "keywords": [
            "ai engineering", "from scratch", "math for ai", "pretraining", "mini-gpt",
            "placement quiz", "find your level", "ai curriculum", "learn ai", "tutor",
            "542 lessons", "transformer architecture", "aie-interview-prep",
            "aie-claude-certification", "aie-mcpa-certification", "aie-check-understanding"
        ],
        "priority_files": [
            "ai-engineering-from-scratch/.claude/skills/find-your-level/SKILL.md",
            "ai-engineering-from-scratch/.claude/skills/learn/SKILL.md",
            "../skills/aie-interview-prep/SKILL.md",
            "ai-engineering-from-scratch/README.md"
        ]
    },
    {
        "domain": "Up-To-Date Library Documentation (Context7)",
        "category": "sdlc-engineering",
        "repos": ["context7", "context7-cli", "context7-mcp", "find-docs"],
        "keywords": [
            "context7", "context7-cli", "context7-mcp", "find-docs", "up-to-date docs", "library docs", "deprecated api", "latest docs",
            "documentation mcp", "react docs", "next.js docs", "cloudflare docs", "supabase docs"
        ],
        "priority_files": [
            "../skills/find-docs/SKILL.md",
            "../skills/context7-mcp/SKILL.md",
            "../skills/context7-cli/SKILL.md",
            "context7/README.md"
        ]
    },
    {
        "domain": "Instant UI Components & Design System MCP (21st)",
        "category": "ui-design-motion",
        "repos": ["magic-mcp", "21st-ui", "ui-ux-pro-max-skill", "open-design"],
        "keywords": [
            "magic-mcp", "magic mcp", "21st mcp", "21st.dev", "21st-ui", "instant component",
            "ui component library", "tailwind component", "ready component", "inject component"
        ],
        "priority_files": [
            "../skills/21st-ui/SKILL.md",
            "magic-mcp/README.md"
        ]
    },
    {
        "domain": "Multi-Agent Financial & Quantitative Trading",
        "category": "data-science-finance",
        "repos": ["TradingAgents"],
        "keywords": [
            "tradingagents", "trading agents", "market research", "financial agent",
            "hedge fund", "bull vs bear", "stock analysis", "alpaca", "sec edgar",
            "quantitative trading", "technical analysis", "fundamental analysis"
        ],
        "priority_files": [
            "TradingAgents/README.md"
        ]
    },
    {
        "domain": "Spec-Driven Architecture, Design Drafting & Subagent Review (EGM)",
        "category": "sdlc-engineering",
        "repos": [
            "elephant-goldfish-model", "agent-skills", "archify",
            "egm-bootstrap", "egm-brainstorm", "egm-draft", "egm-drift-report",
            "egm-resolve", "egm-review", "egm-review-loop"
        ],
        "keywords": [
            "elephant", "goldfish", "egm", "design doc", "design draft", "concepts brief",
            "spec-driven", "architectural review", "zero-context review", "drift report",
            "rfc", "brainstorm architecture", "design review", "subagent review",
            "egm-brainstorm", "egm-draft", "egm-review", "egm-bootstrap", "egm-drift-report",
            "egm-resolve", "egm-review-loop"
        ],
        "priority_files": [
            "elephant-goldfish-model/skills/egm-draft/SKILL.md",
            "elephant-goldfish-model/skills/egm-review/SKILL.md",
            "elephant-goldfish-model/skills/egm-brainstorm/SKILL.md",
            "../skills/egm-drift-report/SKILL.md",
            "elephant-goldfish-model/README.md"
        ]
    },
    {
        "domain": "Engineering Lifecycle Quality Gates & Agent Skills",
        "category": "sdlc-engineering",
        "repos": [
            "agent-skills", "archify",
            "api-and-interface-design", "browser-testing-with-devtools", "ci-cd-and-automation",
            "code-review-and-quality", "code-simplification", "constraint-driven-development",
            "context-engineering", "debugging-and-error-recovery", "deprecation-and-migration",
            "documentation-and-adrs", "doubt-driven-development", "git-workflow-and-versioning",
            "idea-refine", "incremental-implementation", "interview-me",
            "observability-and-instrumentation", "performance-optimization",
            "planning-and-task-breakdown", "security-and-hardening", "shipping-and-launch",
            "source-driven-development", "spec-driven-development", "test-driven-development",
            "using-agent-skills"
        ],
        "keywords": [
            "agent-skills", "agent skills", "spec-driven", "task breakdown", "/spec",
            "/plan", "/build", "/test", "/constraints", "/review", "/webperf", "/code-simplify",
            "/ship", "development lifecycle", "unit test", "unit tests", "tdd", "test suite", "test case", "write test",
            "debugging", "debug race", "error recovery", "adr", "ci/cd", "git workflow", "git rebase",
            "code review", "code simplification", "observability", "deprecation", "migration",
            "api design", "performance optimization", "shipping", "release checklist", "interview me"
        ],
        "priority_files": [
            "../skills/planning-and-task-breakdown/SKILL.md",
            "../skills/test-driven-development/SKILL.md",
            "../skills/spec-driven-development/SKILL.md",
            "../skills/debugging-and-error-recovery/SKILL.md",
            "../skills/code-review-and-quality/SKILL.md",
            "../skills/ci-cd-and-automation/SKILL.md",
            "../skills/git-workflow-and-versioning/SKILL.md",
            "../skills/documentation-and-adrs/SKILL.md"
        ]
    },
    {
        "domain": "Adaptive Web Scraping & Stealth Anti-Bot Defense",
        "category": "web-research",
        "repos": ["scrapling", "scrapling-official", "agent-reach", "strix"],
        "keywords": [
            "scrapling", "stealthyfetcher", "stealthy fetcher", "cloudflare", "turnstile",
            "anti-bot", "bypass cloudflare", "web scraping", "dom tracking", "stealth browser",
            "waf test", "spider", "crawl", "adaptive scraping"
        ],
        "priority_files": [
            "scrapling/agent-skill/Scrapling-Skill/SKILL.md",
            "scrapling/README.md"
        ]
    },

    {
        "domain": "Apple HIG & macOS/iOS Polish",
        "category": "ui-design-motion",
        "repos": ["dickwu-apple-design-skill", "apple-design", "emilkowalski-skills"],
        "keywords": ["apple", "ios", "macos", "swift", "swiftui", "hig", "glassmorphism", "sf pro", "cupertino", "ipad"],
        "priority_files": [
            "dickwu-apple-design-skill/SKILL.md",
            "../skills/apple-design/SKILL.md",
            "emilkowalski-skills/skills/write-swift/SKILL.md"
        ]
    },
    {
        "domain": "Web Animations & Micro-Interactions",
        "category": "ui-design-motion",
        "repos": ["emilkowalski-skills", "animate", "transitions-dev", "beui", "libraries-dev", "bencho", "proton", "lottie-web", "paper-shaders", "originkit", "atropos", "vanta", "hairline"],
        "keywords": [
            "animate", "animation", "spring", "transition", "framer", "motion", "micro-interaction",
            "keyframe", "toast", "sonner", "drawer", "proton", "proton.js", "particle engine",
            "particle effect", "particle effects", "particle emitter", "ambient particles",
            "canvas particles", "webgl particles", "lottie", "lottie-web", "lottie web",
            "bodymovin", "lottie json", "after effects web", "lightweight web animation",
            "atropos", "atroposjs", "3d tilt", "tilt card", "vanta", "vantajs", "3d background"
        ],
        "priority_files": [
            "emilkowalski-skills/skills/emil-design-eng/SKILL.md",
            "proton/README.md",
            "lottie-web/README.md",
            "atropos/README.md",
            "vanta/README.md",
            "../skills/animate/SKILL.md",
            "emilkowalski-skills/performance-cheatsheet.md",
            "hairline/skills/hairline-create/SKILL.md"
        ]
    },
    {
        "domain": "UI/UX Design Systems, Landing Pages & Frontend",
        "category": "ui-design-motion",
        "repos": ["ui-ux-pro-max-skill", "ui-ux-pro-max", "unslop", "impeccable", "awesome-claude-design", "frontend-ui-engineering", "reimagine-it", "open-design", "pretext", "OpenDots", "arc-ui", "boardui"],
        "keywords": [
            "ui", "ux", "landing page", "dashboard", "tailwind", "shadcn", "component", "redesign",
            "layout", "typography", "color palette", "frontend", "css", "card", "modal", "button",
            "responsive", "unslop", "ai tells", "ai-made", "looks ai", "anti-slop", "impeccable",
            "design critique", "design audit", "design score", "awesome-claude-design", "design.md",
            "godly.website", "awwwards", "futurepedia", "left-aligned layout", "no gradients",
            "no emoji icons", "three equal boxes", "homepage"
        ],
        "priority_files": [
            "ui-ux-pro-max-skill/.claude/skills/ui-ux-pro-max/SKILL.md",
            "unslop/skills/unslop/SKILL.md",
            "impeccable/plugin/skills/impeccable/SKILL.md",
            "awesome-claude-design/README.md",
            "../skills/frontend-ui-engineering/SKILL.md",
            "reimagine-it/skills/reimagine-it/SKILL.md",
            "pretext/README.md"
        ]
    },
    {
        "domain": "Modern Go (Golang) Engineering",
        "category": "sdlc-engineering",
        "repos": ["go-modern-guidelines"],
        "keywords": ["golang", "go module", "go.mod", "goroutine", "go server", "go api", "go struct", "go test", "write go "],
        "priority_files": [
            "go-modern-guidelines/plugin/skills/use-modern-go/SKILL.md"
        ]
    },
    {
        "domain": "SEO, Copywriting & Anti-Slop Content",
        "category": "web-research",
        "repos": ["open-seo"],
        "keywords": ["seo", "sitemap", "meta tag", "open graph", "json-ld", "copywriting", "deslop", "ai slop", "keyword research", "competitor analysis", "serp", "marketing copy"],
        "priority_files": [
            "open-seo/.agents/skills/deslop/SKILL.md",
            "open-seo/.agents/skills/ai-visibility-audit/SKILL.md",
            "open-seo/.agents/skills/competitor-analysis/SKILL.md"
        ]
    },
    {
        "domain": "Security Auditing, Pentesting, Container Verification, AI Deception Proxy & Binary RE",
        "category": "security-audit",
        "repos": ["cloudflare-security-audit-skill", "cloudflare-security-audit", "0security", "strix", "chicane", "zword", "rea"],
        "keywords": [
            "security audit", "audit skill", "trust boundary", "pentest", "vulnerability",
            "xss", "sqli", "csrf", "owasp", "exploit", "security scan", "penetration test",
            "cve", "auth bypass", "idor", "attack classes", "reconnaissance", "threat model",
            "0security", "sbom", "container security", "mcp security", "zword", "decompile",
            "binary reverse", "reverse engineer", "artex", "chicane", "deception proxy",
            "decoy proxy", "honeypot", "trap ai scanner", "cve-2026-70094", "skill rotsquatting"
        ],
        "priority_files": [
            "cloudflare-security-audit-skill/skills/security-audit/SKILL.md",
            "0security/README.md",
            "chicane/README.md",
            "zword/README.md",
            "strix/README.md"
        ]
    },
    {
        "domain": "Codebase Architecture, Refactoring & Knowledge Graph",
        "category": "sdlc-engineering",
        "repos": ["graphify", "spannercg", "archify", "rea"],
        "keywords": [
            "architecture", "refactor", "simplify codebase", "dependency graph", "knowledge graph",
            "module boundary", "coupling", "clean architecture", "dead code",
            "spannercg", "code graph", "blast radius", "call path", "spanner omni"
        ],
        "priority_files": [
            "archify/archify/SKILL.md",
            "archify/.agents/skills/simplify-codebase/SKILL.md",
            "graphify/graphify/skill.md",
            "spannercg/README.md"
        ]
    },
    {
        "domain": "Cross-Session Agent Memory & Post-Mortems",
        "category": "ai-agents-orchestration",
        "repos": ["agentmemory", "hindsight"],
        "keywords": ["remember", "recall", "memory", "handoff", "session history", "postmortem", "lesson learned", "recap"],
        "priority_files": [
            "hindsight/SKILL.md",
            "agentmemory/plugin/skills/memory-discipline/SKILL.md",
            "agentmemory/plugin/skills/recall/SKILL.md"
        ]
    },
    {
        "domain": "Time-Series Forecasting & Quantitative Analytics",
        "category": "data-science-finance",
        "repos": ["timesfm"],
        "keywords": ["forecast", "time series", "timeseries", "predict trend", "anomaly detection", "seasonality", "arima", "timesfm"],
        "priority_files": [
            "timesfm/timesfm-forecasting/SKILL.md"
        ]
    },
    {
        "domain": "Scientific Research, Bioinformatics & Literature",
        "category": "data-science-finance",
        "repos": ["scientific-agent-skills", "OpenMAIC"],
        "keywords": ["pubmed", "arxiv", "biorxiv", "protein", "genomics", "clinical trial", "molecule", "chembl", "citation", "literature review", "scientific"],
        "priority_files": [
            "scientific-agent-skills/README.md"
        ]
    },
    {
        "domain": "AI Video, Podcast, Documentary, 3D Explainer & Avatar Generation",
        "category": "video-3d-cinema",
        "repos": ["cinematic-marathi-podcast-production", "explainer-video", "cinematic-film", "cinematic-skill", "cinetic", "claude-animation-skills", "make-the-film", "3d-animator-lite", "FreeVideo", "jolteon", "sculta", "hullyeah", "bonedry", "img2threejs", "motion-video", "stage-type-motion", "story-reel", "rea-video", "opentv", "bob", "blender-anything", "open-higgsfield", "higgsfield-video", "LongCat-Video", "bible-strong-avatar-lab", "ffmpeg-skill", "huashu-motion", "manimgx", "motion-video-kit", "motionmaxxing", "openfilm", "motion-canvas"],
        "keywords": [
            "video generation", "avatar", "lip sync", "higgsfield", "longcat", "text-to-video",
            "image-to-video", "storyboard", "podcast", "documentary", "marathi", "multi-cam",
            "google flow", "2-shot", "b-roll", "episode", "omni flash", "explainer video",
            "kurzgesagt", "3blue1brown", "vox style", "explainer-video",
            "bob 3d", "path tracing", "headless 3d", "blender-anything", "phone video to blender",
            "real scale 3d", "opentv", "dramabox", "reelshort", "short drama", "motion comic",
            "rea-video", "reverse engineer video", "cinematic-film", "cinematic-skill", "skia documentary",
            "cinetic", "cinetic-studio", "make-the-film", "claude-animation-skills", "3d-animator-lite",
            "freevideo", "jolteon", "bonedry", "hullyeah", "img2threejs",
            "motion-video", "reference video", "stage-type-motion", "kinetic typography",
            "story-reel", "lyria 4", "veo 3.1 lite", "v17.1", "v18.0",
            "ffmpeg-skill", "huashu-motion", "manimgx", "motion-video-kit", "business-motion-film",
            "motionmaxxing", "openfilm", "v18.1", "v18.2", "protransitioncraft"
        ],
        "priority_files": [
            "../skills/cinematic-marathi-podcast-production/SKILL.md",
            "explainer-video/skills/explainer-video/SKILL.md",
            "../skills/cinematic-film/SKILL.md",
            "cinetic/skills/cinetic-studio/SKILL.md",
            "make-the-film/skills/make-the-film/SKILL.md",
            "3d-animator-lite/skills/3d-animator-lite/SKILL.md",
            "FreeVideo/SKILL.md",
            "jolteon/SKILL.md",
            "ffmpeg-skill/skills/ffmpeg-skill/SKILL.md",
            "huashu-motion/skills/huashu-motion/SKILL.md",
            "manimgx/skills/manimgx/SKILL.md",
            "motion-video-kit/business-motion-film/SKILL.md",
            "motionmaxxing/SKILL.md",
            "openfilm/skills/openfilm/SKILL.md",
            "../skills/motion-video/SKILL.md",
            "../skills/stage-type-motion/SKILL.md",
            "../skills/story-reel/SKILL.md",
            "rea-video/skills/rea-video/SKILL.md",
            "opentv/skills/cinematic-shot-designer/SKILL.md"
        ]
    },
    {
        "domain": "Multi-Agent Swarms, Cross-Platform Computer-Use, Overnight Builders & 3D CAD",
        "category": "ai-agents-orchestration",
        "repos": ["freefall", "deskdive", "bob", "sculta", "sleepytoken", "fastsh", "awesome-free-ai-apis", "pixelcore", "ruflo", "radiant", "9router", "agent-reach", "openclaude", "jcode", "RuView", "gods-eye-view", "minimind"],
        "keywords": [
            "multi-agent", "swarm", "browser automation", "scrape", "crawler", "playwright",
            "router", "subagent", "workflow automation", "spatial view", "wifi sensing",
            "freefall", "skydive", "voice agent", "computer-use", "sculta", "3d cad",
            "b-rep", "blender alternative", "fastsh", "windows command runner",
            "free ai api", "free ai apis", "pixelcore", "pixel art", "sprite animation",
            "deskdive", "rust skydive", "cross-platform computer use", "stdio mcp desktop",
            "sleepytoken", "overnight agent", "leftover tokens", "unused quota", "bob"
        ],
        "priority_files": [
            "deskdive/skills/deskdive/SKILL.md",
            "bob/skills/bob/SKILL.md",
            "sculta/README.md",
            "sleepytoken/README.md",
            "pixelcore/skills/pixelcore/SKILL.md",
            "freefall/README.md",
            "awesome-free-ai-apis/README.md",
            "fastsh/README.md",
            "agent-reach/agent_reach/skill/SKILL.md",
            "9router/skills/9router/SKILL.md"
        ]
    },
    {
        "domain": "Aegis Blog & News Auto-Publisher (Cloudflare Workers + NB3)",
        "category": "ai-agents-orchestration",
        "repos": ["aegis-blog-autopublisher", "exa-tavily-serper-search", "build-with-exa", "tavily-search"],
        "keywords": [
            "aegis blog", "blog.aegishealthai", "autopublisher", "build-blog",
            "documentvisual", "publish article", "daily brief blog", "blog visual",
            "cloudflare blog", "blog post", "news autopublisher"
        ],
        "priority_files": [
            "../skills/aegis-blog-autopublisher/SKILL.md",
            "../skills/exa-tavily-serper-search/SKILL.md",
            "../skills/build-with-exa/SKILL.md"
        ]
    },
    {
        "domain": "Aegis Health AI 9:16 Reels & Short-Form Video Production",
        "category": "video-3d-cinema",
        "repos": ["aegis-health-ai-reels-engine", "aegis-motion-3d-director", "aegis-script-writer", "cinematic-film", "cinematic-skill", "explainer-video", "cinetic", "claude-animation-skills", "make-the-film", "3d-animator-lite", "jolteon", "sculta", "hullyeah", "bonedry", "img2threejs", "FreeVideo", "rea-video", "stage-type-motion", "story-reel", "motion-video", "opentv", "exa-tavily-serper-search", "remotion-skills", "build-with-exa", "tavily-search"],
        "keywords": [
            "aegis", "aegis health", "health reel", "health reels", "hinglish", "9:16",
            "vertical reel", "instagram reel", "youtube shorts", "short-form", "reels engine",
            "medical reel", "ayurveda reel", "health fact", "reel script",
            "opentv", "short drama", "motion comic", "hook rewriter", "shot designer",
            "aegis-motion-3d-director", "aegis-script-writer", "beat sync", "beat_sync_director",
            "tribe v2", "motion 3d director", "3-hook", "hinglish hook", "hybrid 3d reel",
            "rea-video", "reverse engineer video", "stage-type-motion", "kinetic typography",
            "story-reel", "motion-video", "lyria 4", "veo 3.1 lite", "v17.1", "v18.0",
            "v18.1", "v18.2", "protransitioncraft", "ig_comment_dm_dispatcher", "comment dm", "dm playbook",
            "reel_cutaway_9x16", "aegis_karaoke", "cinematic-film", "cinetic-studio"
        ],
        "priority_files": [
            "../skills/aegis-health-ai-reels-engine/SKILL.md",
            "../skills/aegis-motion-3d-director/SKILL.md",
            "../skills/aegis-script-writer/SKILL.md",
            "../skills/cinematic-film/SKILL.md",
            "explainer-video/skills/explainer-video/SKILL.md",
            "cinetic/skills/cinetic-studio/SKILL.md",
            "make-the-film/skills/make-the-film/SKILL.md",
            "jolteon/SKILL.md",
            "rea-video/skills/rea-video/SKILL.md",
            "../skills/stage-type-motion/SKILL.md",
            "../skills/story-reel/SKILL.md",
            "../skills/exa-tavily-serper-search/SKILL.md"
        ]
    },
    {
        "domain": "Live Web Search, Deep Research & Fact-Checking (Exa, Tavily & Serper)",
        "category": "web-research",
        "repos": ["exa-tavily-serper-search", "build-with-exa", "tavily-search", "tavily-research", "tavily-monitor", "agent-reach"],
        "keywords": [
            "exa", "exa-cli", "tavily", "serper", "google news", "multi-search", "multi_search",
            "consensus search", "perplexity", "gate 0b", "web search", "deep research",
            "fact check", "fact checking", "fact-check", "web monitor", "monitor web",
            "search news", "extract url", "site crawl", "neural search", "verify online"
        ],
        "priority_files": [
            "../skills/exa-tavily-serper-search/SKILL.md",
            "../skills/build-with-exa/SKILL.md",
            "../skills/tavily-search/SKILL.md",
            "../skills/tavily-research/SKILL.md",
            "../skills/tavily-monitor/SKILL.md"
        ]
    },
    {
        "domain": "Academic & Technical PowerPoint Presentation Engineering",
        "category": "sdlc-engineering",
        "repos": ["cpp-presentation-generator", "OpenMAIC", "anthropic-skills"],
        "keywords": [
            "pptx", "powerpoint", "presentation", "slide deck", "slides",
            "thesis defense", "academic presentation", "deck generator",
            "cpp presentation", "keynote"
        ],
        "priority_files": [
            "../skills/cpp-presentation-generator/SKILL.md",
            "OpenMAIC/README.md",
            "anthropic-skills/skills/pptx/SKILL.md"
        ]
    },
    {
        "domain": "Indian Legal, Arbitration, IP & Digital Forensics Analysis",
        "category": "indian-legal",
        "repos": [
            "indian-legal-case-analyzer",
            "indian-arbitration-strategy",
            "indian-copyright-ip-litigation",
            "indian-evidence-digital-forensics",
            "indian-litigation-redteam-forensics",
            "indian-procedural-limitation-toolkit"
        ],
        "keywords": [
            "indian law", "supreme court", "high court", "arbitration", "section 65b",
            "section 63", "bsa 2023", "cpc", "commercial courts", "limitation act",
            "copyright act", "trademarks act", "petition", "judgment", "litigation",
            "redteam forensics", "digital forensics", "court fee"
        ],
        "priority_files": [
            "../skills/indian-legal-case-analyzer/SKILL.md",
            "../skills/indian-arbitration-strategy/SKILL.md",
            "../skills/indian-evidence-digital-forensics/SKILL.md",
            "../skills/indian-copyright-ip-litigation/SKILL.md",
            "../skills/indian-litigation-redteam-forensics/SKILL.md",
            "../skills/indian-procedural-limitation-toolkit/SKILL.md"
        ]
    },
    {
        "domain": "PRP Context Engineering & 5-Stage Vibe MVP Workflow",
        "category": "sdlc-engineering",
        "repos": ["prp-context-engineering", "vibe-workflow-5-stage", "elephant-goldfish-model"],
        "keywords": [
            "prp", "product requirement prompt", "vibe coding", "vibe workflow",
            "5-stage", "mvp workflow", "prd to mvp", "context engineering",
            "one-pass implementation", "tech design"
        ],
        "priority_files": [
            "../skills/prp-context-engineering/SKILL.md",
            "../skills/vibe-workflow-5-stage/SKILL.md",
            "elephant-goldfish-model/skills/egm-draft/SKILL.md"
        ]
    },
    {
        "domain": "Android CLI, Emulator & SDK Automation",
        "category": "sdlc-engineering",
        "repos": ["android-cli"],
        "keywords": [
            "android cli", "android emulator", "avd", "adb", "sdkmanager",
            "avdmanager", "android sdk", "android studio", "apk", "logcat"
        ],
        "priority_files": [
            "../skills/android-cli/SKILL.md"
        ]
    }
]


def _extract_frontmatter_and_summary(md_path: Path) -> Dict[str, str]:
    """Reads name, description, and a concise instructional excerpt from a SKILL.md or README.md file."""
    try:
        text = md_path.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return {"name": md_path.parent.name, "description": "", "excerpt": ""}

    name = md_path.parent.name
    desc = ""
    body = text

    if text.startswith("---"):
        parts = text.split("---", 2)
        if len(parts) >= 3:
            fm = parts[1]
            body = parts[2].strip()
            m_name = re.search(r"^name:\s*(.+)$", fm, re.MULTILINE)
            if m_name:
                name = m_name.group(1).strip().strip("'\"")
            m_desc = re.search(r"^description:\s*(?:>-\s*\n)?(.+?)(?:\n\w+:|\Z)", fm, re.MULTILINE | re.DOTALL)
            if m_desc:
                desc = " ".join(m_desc.group(1).split())[:300]

    # Clean excerpt (first 700 chars of actionable markdown body)
    clean_lines = []
    for line in body.splitlines():
        s = line.strip()
        if not s or s.startswith("![") or s.startswith("<img"):
            continue
        clean_lines.append(line)
        if sum(len(x) for x in clean_lines) > 750:
            break
    excerpt = "\n".join(clean_lines)[:750]
    if not desc:
        desc = excerpt[:200].replace("\n", " ")

    return {
        "name": name,
        "description": desc,
        "excerpt": excerpt
    }


def _format_display_path(rel_path: str) -> str:
    """Formats relative skill path cleanly without redundant tools/../skills prefixes."""
    norm = str(rel_path).replace("\\", "/")
    if norm.startswith("../skills/"):
        return norm[3:]
    if norm.startswith("skills/"):
        return norm
    return f"tools/{norm}"


def _current_tools_repo_count() -> int:
    if not TOOLS_DIR.exists():
        return 0
    return sum(
        1 for d in TOOLS_DIR.iterdir()
        if d.is_dir() and not d.name.startswith((".", "_"))
    )


def _current_bundled_skill_count() -> int:
    bundled = WORKSPACE_ROOT / "skills"
    if not bundled.exists():
        return 0
    return sum(
        1 for d in bundled.iterdir()
        if d.is_dir() and not d.name.startswith((".", "_")) and (d / "SKILL.md").exists()
    )


def build_or_load_skill_index(force_rebuild: bool = False) -> List[Dict[str, str]]:
    """
    Builds or loads a fast cached index of all indexed SKILL.md files across curated tool repos in tools/
    and bundled first-party skills in skills/.
    Completes in <1ms when in-memory cached and auto-invalidates when tool or bundled skill directories change.
    """
    repo_count = _current_tools_repo_count()
    bundled_count = _current_bundled_skill_count()
    if not force_rebuild and SKILL_INDEX_CACHE.exists():
        try:
            cache_stat = SKILL_INDEX_CACHE.stat()
            cache_age = time.time() - cache_stat.st_mtime
            if cache_age < 86400:
                if (
                    _MEM_INDEX_CACHE["entries"] is not None
                    and _MEM_INDEX_CACHE["mtime"] == cache_stat.st_mtime
                    and _MEM_INDEX_CACHE["repo_count"] == repo_count
                    and _MEM_INDEX_CACHE.get("bundled_count") == bundled_count
                ):
                    return _MEM_INDEX_CACHE["entries"]

                entries_disk = json.loads(SKILL_INDEX_CACHE.read_text(encoding="utf-8"))
                indexed_repos = {e.get("repo") for e in entries_disk if not str(e.get("rel_path", "")).startswith("../")}
                indexed_bundled = sum(1 for e in entries_disk if str(e.get("rel_path", "")).startswith("../skills/"))
                has_categories = bool(entries_disk) and all("category" in e for e in entries_disk)
                if has_categories and abs(len(indexed_repos) - repo_count) <= 2 and indexed_bundled == bundled_count:
                    _MEM_INDEX_CACHE["entries"] = entries_disk
                    _MEM_INDEX_CACHE["mtime"] = cache_stat.st_mtime
                    _MEM_INDEX_CACHE["repo_count"] = repo_count
                    _MEM_INDEX_CACHE["bundled_count"] = bundled_count
                    return entries_disk
        except Exception:
            pass

    entries: List[Dict[str, str]] = []
    if not TOOLS_DIR.exists():
        return entries

    for repo_dir in sorted(TOOLS_DIR.iterdir()):
        if not repo_dir.is_dir() or repo_dir.name.startswith((".", "_")):
            continue
        repo_name = repo_dir.name
        skill_files = list(repo_dir.rglob("SKILL.md")) + list(repo_dir.rglob("skill.md"))
        # Deduplicate case-insensitive paths and skip test fixtures / multi-harness mirrors
        _skip_parts = {"tests", "__tests__", "test", "fixtures", "node_modules", ".git"}
        seen_paths = set()
        unique_skills = []
        for sf in skill_files:
            if sf.name.startswith("._") or any(part.startswith("._") for part in sf.parts):
                continue
            rel_parts_lower = [pt.lower() for pt in sf.relative_to(repo_dir).parts]
            if any(pt in _skip_parts for pt in rel_parts_lower):
                continue
            norm = str(sf.resolve()).lower()
            if norm not in seen_paths:
                seen_paths.add(norm)
                unique_skills.append(sf)

        def _skill_path_priority(sf: Path) -> tuple:
            rel_parts = [pt.lower() for pt in sf.relative_to(repo_dir).parts]
            rel_s = "/".join(rel_parts)
            if rel_parts[:1] == ["skills"]:
                rank = 0
            elif rel_parts[:2] == ["plugin", "skills"]:
                rank = 1
            elif rel_parts[:1] == ["plugins"]:
                rank = 2
            elif rel_parts[:2] == [".claude", "skills"]:
                rank = 3
            elif rel_parts[:2] == [".agents", "skills"]:
                rank = 4
            elif rel_parts[:2] == [".gemini", "skills"]:
                rank = 5
            elif not any(pt.startswith(".") for pt in rel_parts):
                rank = 6
            else:
                rank = 7
            return (rank, len(rel_parts), rel_s)

        if unique_skills:
            unique_skills.sort(key=_skill_path_priority)
            seen_repo_skill_names = set()
            added_for_repo = 0
            # Cap per-repo indexed skills at 80 to keep index compact and fast while covering key skills
            for sf in unique_skills:
                if added_for_repo >= 80:
                    break
                meta = _extract_frontmatter_and_summary(sf)
                name_key = (meta["name"] or sf.parent.name).strip().lower()
                if name_key in seen_repo_skill_names:
                    continue
                seen_repo_skill_names.add(name_key)
                rel_path = str(sf.relative_to(TOOLS_DIR)).replace("\\", "/")
                entries.append({
                    "repo": repo_name,
                    "name": meta["name"],
                    "rel_path": rel_path,
                    "category": classify_skill_category(meta["name"], repo_name, rel_path, meta["description"]),
                    "description": meta["description"],
                    "excerpt": meta["excerpt"]
                })
                added_for_repo += 1
        else:
            readme = repo_dir / "README.md"
            if readme.exists():
                meta = _extract_frontmatter_and_summary(readme)
                rel_p = f"{repo_name}/README.md"
                entries.append({
                    "repo": repo_name,
                    "name": repo_name,
                    "rel_path": rel_p,
                    "category": classify_skill_category(repo_name, repo_name, rel_p, meta["description"]),
                    "description": meta["description"],
                    "excerpt": meta["excerpt"]
                })

    # Also index bundled first-party skills in <REPO_ROOT>/skills/
    bundled_skills_dir = WORKSPACE_ROOT / "skills"
    if bundled_skills_dir.exists():
        for sdir in sorted(bundled_skills_dir.iterdir()):
            if not sdir.is_dir() or sdir.name.startswith((".", "_")):
                continue
            sf = sdir / "SKILL.md"
            if sf.exists():
                meta = _extract_frontmatter_and_summary(sf)
                rel_p = f"../skills/{sdir.name}/SKILL.md"
                entries.append({
                    "repo": sdir.name,
                    "name": meta["name"],
                    "rel_path": rel_p,
                    "category": classify_skill_category(meta["name"], sdir.name, rel_p, meta["description"]),
                    "description": meta["description"],
                    "excerpt": meta["excerpt"]
                })

    try:
        SKILL_INDEX_CACHE.write_text(json.dumps(entries, separators=(",", ":")), encoding="utf-8")
        _MEM_INDEX_CACHE["entries"] = entries
        _MEM_INDEX_CACHE["mtime"] = SKILL_INDEX_CACHE.stat().st_mtime
        _MEM_INDEX_CACHE["repo_count"] = repo_count
        _MEM_INDEX_CACHE["bundled_count"] = bundled_count
    except Exception:
        pass
    return entries


@functools.lru_cache(maxsize=512)
def _compiled_kw_regex(kw: str) -> re.Pattern[str]:
    return re.compile(rf"(?<![a-z0-9_]){re.escape(kw)}(?![a-z0-9_])")


def _keyword_matches(keyword: str, text_lower: str) -> bool:
    """Matches keywords on whole-word boundaries using LRU-cached compiled regexes."""
    kw = keyword.strip().lower()
    if not kw:
        return False
    # Slash commands or symbol-prefixed keywords (e.g. '/spec', 'go.mod')
    if kw.startswith("/") or "." in kw:
        return kw in text_lower
    return _compiled_kw_regex(kw).search(text_lower) is not None


def auto_route_domain_tools(task: str, max_skills: int = 3, max_chars: int = 1600) -> Dict[str, Any]:
    """
    Analyzes a user task/prompt (without requiring tool or repo names) and returns:
      - matched_domains: list of matched domain names
      - matched_repos: list of activated repository names from the installed tools
      - matched_skills: list of relative SKILL.md paths activated
      - context_block: formatted markdown block ready for prompt injection
    """
    t_lower = task.lower()
    matched_domains: List[str] = []
    matched_categories: List[str] = []
    matched_repos: List[str] = []
    selected_excerpts: List[str] = []
    matched_skills: List[str] = []
    matched_skill_names: List[str] = []

    # 0. Exact-skill-name match boost across all indexed bundled & repo skills
    prompt_exact_tokens = set(re.findall(r"[a-z0-9][a-z0-9_.-]{3,}", t_lower))
    exact_hits: List[Dict[str, str]] = []
    for item in build_or_load_skill_index():
        s_name = item.get("name", "").lower()
        s_repo = item.get("repo", "").lower()
        if s_name and (s_name in prompt_exact_tokens or (len(s_name) >= 7 and "-" in s_name and _keyword_matches(s_name, t_lower))):
            exact_hits.append(item)
        elif s_repo and s_repo not in {"agent-skills", "anthropic-skills", "ui-ux-pro-max-skill", "emilkowalski-skills"} and (
            s_repo in prompt_exact_tokens or (len(s_repo) >= 6 and "-" in s_repo and _keyword_matches(s_repo, t_lower))
        ):
            # Prefer primary skill matching repo name or README
            if s_name == s_repo or item.get("rel_path", "").endswith("/README.md"):
                exact_hits.append(item)
    # Deduplicate by rel_path, preferring bundled first then exact name == repo
    exact_hits.sort(key=lambda it: (
        0 if str(it.get("rel_path", "")).startswith("../skills/") else 1,
        0 if it.get("name", "").lower() in prompt_exact_tokens else 1,
        0 if it.get("name", "").lower() == it.get("repo", "").lower() else 1,
    ))
    seen_exact_repos = set()
    seen_exact_names = set()
    for eh in exact_hits:
        rel_f = eh["rel_path"]
        eh_repo = eh.get("repo", "")
        eh_name = eh.get("name") or eh_repo
        if rel_f in matched_skills or eh_repo in seen_exact_repos or eh_name.lower() in seen_exact_names:
            continue
        if len(matched_skills) >= min(2, max_skills):
            break
        seen_exact_repos.add(eh_repo)
        seen_exact_names.add(eh_name.lower())
        matched_skills.append(rel_f)
        matched_skill_names.append(eh_name)
        if eh_repo and eh_repo not in matched_repos:
            matched_repos.append(eh_repo)
        eh_cat = eh.get("category") or classify_skill_category(eh.get("name", ""), eh_repo, rel_f)
        if eh_cat not in matched_categories:
            matched_categories.append(eh_cat)
        selected_excerpts.append(
            f"### [{eh['name']}] (from `{_format_display_path(rel_f)}`)\n{eh.get('excerpt', '')[:480]}"
        )

    # 1. Deterministic Domain Matrix Check (Word-boundary matched, ranked by hit count)
    scored_rules = []
    for rule in DOMAIN_INTENT_MATRIX:
        hits = sum(1 for kw in rule["keywords"] if _keyword_matches(kw, t_lower))
        if hits > 0:
            scored_rules.append((hits, rule))
    scored_rules.sort(key=lambda x: x[0], reverse=True)
    matched_rules = [rule for _, rule in scored_rules[:3]]

    prompt_words = set(re.findall(r"[a-z0-9_-]{3,}", t_lower))

    def _repo_hit_score(repo_name: str) -> int:
        rl = repo_name.lower()
        r_parts = [p for p in re.split(r"[-_/]+", rl) if len(p) >= 3]
        score = 10 if _keyword_matches(rl, t_lower) else 0
        score += sum(3 for p in r_parts if p in prompt_words)
        return score

    def _file_hit_score(rel_f: str) -> int:
        fl = rel_f.lower()
        parts = [p for p in re.split(r"[-_/.]+", fl) if len(p) >= 3 and p not in {"skills", "skill", "agents", "plugin", "readme"}]
        score = 0
        for p in parts:
            if p in prompt_words:
                score += 4
            elif _keyword_matches(p, t_lower):
                score += 2
        return score

    for rule in matched_rules:
        matched_domains.append(rule["domain"])
        rcat = rule.get("category")
        if rcat and rcat not in matched_categories:
            matched_categories.append(rcat)
        ranked_repos = sorted(
            enumerate(rule["repos"]),
            key=lambda pair: (-_repo_hit_score(pair[1]), pair[0]),
        )
        for _, r in ranked_repos:
            if r not in matched_repos and (
                (TOOLS_DIR / r).exists() or (WORKSPACE_ROOT / "skills" / r).exists()
            ):
                matched_repos.append(r)

    # First pass: pick best-matching priority file from each matched domain
    for rule in matched_rules:
        ranked_files = sorted(
            enumerate(rule["priority_files"]),
            key=lambda pair: (-_file_hit_score(pair[1]), pair[0]),
        )
        for _, rel_f in ranked_files:
            full_f = (TOOLS_DIR / rel_f).resolve()
            if full_f.exists() and rel_f not in matched_skills and len(matched_skills) < max_skills:
                meta = _extract_frontmatter_and_summary(full_f)
                sname = meta.get("name") or full_f.parent.name
                if sname.lower() in {x.lower() for x in matched_skill_names}:
                    continue
                matched_skills.append(rel_f)
                matched_skill_names.append(sname)
                selected_excerpts.append(
                    f"### [{meta['name']}] (from `{_format_display_path(rel_f)}`)\n{meta['excerpt'][:480]}"
                )
                break

    # Second pass: fill remaining slots from matched domains (ranked by prompt token overlap)
    if len(matched_skills) < max_skills:
        for rule in matched_rules:
            ranked_files = sorted(
                enumerate(rule["priority_files"]),
                key=lambda pair: (-_file_hit_score(pair[1]), pair[0]),
            )
            for _, rel_f in ranked_files:
                full_f = (TOOLS_DIR / rel_f).resolve()
                if full_f.exists() and rel_f not in matched_skills and len(matched_skills) < max_skills:
                    meta = _extract_frontmatter_and_summary(full_f)
                    sname = meta.get("name") or full_f.parent.name
                    if sname.lower() in {x.lower() for x in matched_skill_names}:
                        continue
                    matched_skills.append(rel_f)
                    matched_skill_names.append(sname)
                    selected_excerpts.append(
                        f"### [{meta['name']}] (from `{_format_display_path(rel_f)}`)\n{meta['excerpt'][:480]}"
                    )

    # 2. Dynamic Whole-Word Scoring across indexed SKILL.md ONLY if no strong domain rule already filled slots
    if len(matched_skills) < max_skills and len(matched_rules) == 0:
        stop_words = {
            "the", "and", "for", "with", "that", "this", "from", "into", "update",
            "check", "make", "please", "file", "code", "build", "create", "write",
            "add", "fix", "use", "using", "project", "app", "apps", "test", "run",
            "running", "repo", "repos", "repository", "repositories", "skill", "skills",
            "tool", "tools", "there", "where", "here", "they", "them", "their",
            "are", "not", "nit", "getting", "got", "get", "active", "activate",
            "activated", "automatically", "auto", "install", "installed",
            "give", "status", "what", "when", "why", "how", "who", "our", "your",
            "can", "will", "just", "like", "also", "created", "other", "others",
            "work", "works", "working", "setup", "set", "everything", "right", "now", "okay",
            "model", "models", "mode", "modes", "banner", "banners", "showing",
            "shows", "uses", "used", "properly", "proper", "which", "does", "dont",
            "look", "looks", "mac", "pc", "slow", "slowing", "fast", "faster",
            "disable", "enable", "improve", "better", "useful", "usefull", "agent",
            "agents", "system", "issue", "issues", "problem", "help", "need", "want",
            "local", "cloud", "server", "start", "stop", "error", "adn"
        }
        tokens = list(dict.fromkeys(
            w for w in re.findall(r"[a-z0-9_-]{3,}", t_lower)
            if w not in stop_words
        ))
        if tokens:
            index = build_or_load_skill_index()
            scored = []
            for item in index:
                if item["rel_path"] in matched_skills:
                    continue
                name_low = item["name"].lower()
                repo_low = item["repo"].lower()
                desc_low = item["description"].lower()
                name_words = set(re.findall(r"[a-z0-9]{3,}", name_low))
                repo_words = set(re.findall(r"[a-z0-9]{3,}", repo_low))
                desc_words = set(re.findall(r"[a-z0-9]{3,}", desc_low))
                score = 0
                hits = 0
                for tok in tokens:
                    if tok == name_low or tok in name_words:
                        score += 5
                        hits += 1
                    elif tok == repo_low or tok in repo_words:
                        score += 4
                        hits += 1
                    elif tok in desc_words:
                        score += 2
                        hits += 1
                if score >= 6 and (hits >= 2 or score >= 5 and any(tok == name_low for tok in tokens)):
                    scored.append((score, item))
            scored.sort(key=lambda x: x[0], reverse=True)
            for _, winner in scored[: (max_skills - len(matched_skills))]:
                matched_skills.append(winner["rel_path"])
                matched_skill_names.append(winner.get("name") or winner["rel_path"].split("/")[0])
                if winner["repo"] not in matched_repos:
                    matched_repos.append(winner["repo"])
                selected_excerpts.append(
                    f"### [{winner['name']}] (from `{_format_display_path(winner['rel_path'])}`)\n{winner['excerpt'][:450]}"
                )

    if not matched_skills and not matched_repos:
        return {
            "matched_domains": [],
            "matched_categories": [],
            "matched_repos": [],
            "matched_skills": [],
            "matched_skill_names": [],
            "matched_skill_abs_paths": [],
            "context_block": ""
        }

    matched_skill_abs_paths: List[str] = []
    plugin_skills_root = Path.home() / ".gemini" / "config" / "plugins" / "antigravity-workstation" / "skills"
    global_skills_root = Path.home() / ".gemini" / "config" / "skills"
    bundled_skills_root = WORKSPACE_ROOT / "skills"
    for r in matched_repos[:3]:
        for base_root in (plugin_skills_root, global_skills_root, bundled_skills_root):
            cand = base_root / r / "SKILL.md"
            if cand.exists():
                resolved = str(cand.resolve())
                if resolved not in matched_skill_abs_paths:
                    matched_skill_abs_paths.append(resolved)
                break
    for rel_s in matched_skills:
        cand2 = (TOOLS_DIR / rel_s).resolve()
        if cand2.exists() and str(cand2) not in matched_skill_abs_paths:
            matched_skill_abs_paths.append(str(cand2))

    header = (
        f"\n[AUTO-ACTIVATED WORKSTATION SKILLS & REPOS]\n"
        f"Activated Repos: {', '.join(matched_repos[:6])}\n"
        f"Activated Skills: {', '.join(matched_skill_names or matched_skills)}\n"
        f"Native Skill Paths: {', '.join(matched_skill_abs_paths[:3])}\n"
    )
    body = "\n\n".join(selected_excerpts)
    context_block = (header + body)[:max_chars] + "\n"

    return {
        "matched_domains": matched_domains,
        "matched_categories": matched_categories,
        "matched_repos": matched_repos,
        "matched_skills": matched_skills,
        "matched_skill_names": matched_skill_names,
        "matched_skill_abs_paths": matched_skill_abs_paths,
        "context_block": context_block
    }


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if len(sys.argv) < 2 or sys.argv[1] == "--index":
        idx = build_or_load_skill_index(force_rebuild=True)
        print(f"[OK] Built workstation skill index: {len(idx)} skills indexed across {_current_tools_repo_count()} repositories.")
        sys.exit(0)

    query = " ".join(sys.argv[1:])
    res = auto_route_domain_tools(query)
    print(json.dumps({
        "query": query,
        "matched_categories": res.get("matched_categories", []),
        "matched_domains": res["matched_domains"],
        "matched_repos": res["matched_repos"],
        "matched_skills": res["matched_skills"],
        "matched_skill_names": res.get("matched_skill_names", [])
    }, indent=2))
    if res["context_block"]:
        print(res["context_block"])
