"""
Laptop Unified AI Agent & Model API Server (v4.8.3 — 10-Category Skill Router, 107 Auto-Updated Repos & Anti-AI-Slop/3D Web Suite)
===============================================================================================================================
Key capabilities:
- Multi-Provider BYOK + AWS Bedrock Gateway:
    * NVIDIA NIM Developer Free Tier ($0.00 — zero local RAM usage; Qwen4-35B, Kimi K3.1 Pro, GLM-5.3, PPLX Decider)
    * AWS Bedrock (Claude Sonnet 4.6, Opus 4.6, DeepSeek R1, Llama 3.3 70B, Llama 4 Scout)
    * Google Gemini (Gemini 4 Neon/Hydrogen/Carbon/Argon, Gemini Helium, Gemma 4, Gemini 3.8 Flash)
    * OpenRouter (Claude Opus 5.6, Sonnet 5.6, Mistral 5 Flash/Nano, Muse Glimmer 30B, DeepSeek V4.1 Flash)
    * DeepSeek Direct, Groq, OpenAI Direct
    * Optional Local Ollama Engine (disabled by default via OLLAMA_ENABLED=false to protect 8 GB Macs)
- Workstation Security Auditor & Safe Hardening API (/v1/security/audit, /v1/security/harden)
- Hermes Agent CLI & Hermes Desktop Sync API (/v1/hermes/sync)
- Smart Provider Circuit Breaker:
    * Automatically cools down 401/402/403 failing providers for 5 min so requests never stall.
- Mac & Antigravity Live Telemetry & Optimizer API:
    * Real-time RAM/CPU/Antigravity/Ollama metrics, 1-click Ollama kill-switch, AppleDouble cleanup,
      registered workspace ops runner (git status, AST verify, ggshield secret scan, Graphify sync),
      live provider health diagnostics, and full SKILL.md runbook reader.
- OpenAI-compatible /v1/chat/completions (with SSE streaming + optional Zero-Name Skill injection)
  and /v1/models endpoints.
"""

from __future__ import annotations

import asyncio
import html as html_lib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import boto3
import requests
from requests.adapters import HTTPAdapter
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from starlette.responses import StreamingResponse

# Load .env immediately
load_dotenv()
_REPO_DIR = Path(__file__).resolve().parent
_env_path = _REPO_DIR / ".env"
if _env_path.exists():
    load_dotenv(_env_path)

app = FastAPI(title="Antigravity Autonomous Workstation Gateway", version="4.8.3")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(GZipMiddleware, minimum_size=1000)

# Usage & Config Directory
STATS_DIR = Path.home() / ".agent_workstation"
STATS_DIR.mkdir(parents=True, exist_ok=True)
STATS_FILE = STATS_DIR / "usage_stats.json"

_FILE_CACHE_LOCK = threading.Lock()
_FILE_JSON_CACHE: Dict[str, tuple] = {}
_CATALOG_CACHE: Dict[str, Any] = {"ts": 0.0, "data": None}
_SYSTEM_METRICS_CACHE: Dict[str, Any] = {"ts": 0.0, "data": None}
_WORKSPACES_CACHE: Dict[str, Any] = {"ts": 0.0, "data": None}
_SEARCH_ENGINES_CACHE: Dict[str, Any] = {"ts": 0.0, "data": None}
_DASHBOARD_HTML_CACHE: Dict[str, Any] = {"sig": None, "html": ""}
_STATIC_TOTAL_RAM_GB: Optional[float] = None

# Pooled HTTP Keep-Alive session eliminating repeated TCP+TLS handshakes across cloud LLM calls
_HTTP_SESSION = requests.Session()
_HTTP_ADAPTER = HTTPAdapter(pool_connections=16, pool_maxsize=32)
_HTTP_SESSION.mount("https://", _HTTP_ADAPTER)
_HTTP_SESSION.mount("http://", _HTTP_ADAPTER)

# Circuit breaker for providers hitting 401/402/403 (5 minute cooldown; cleared on key reload)
_PROVIDER_COOLDOWNS: Dict[str, Dict[str, Any]] = {}
_PROVIDER_COOLDOWN_TTL = 300.0


def _read_json_cached(path: Path, default: Any) -> Any:
    """Reads and caches JSON files by size + nanosecond mtime to minimize polling disk/JSON overhead."""
    key = str(path)
    if not path.exists():
        with _FILE_CACHE_LOCK:
            _FILE_JSON_CACHE.pop(key, None)
        return default
    try:
        st = path.stat()
        sig = (st.st_mtime_ns, st.st_size)
        with _FILE_CACHE_LOCK:
            cached = _FILE_JSON_CACHE.get(key)
            if cached and cached[0] == sig:
                return cached[1]
        data = json.loads(path.read_text(encoding="utf-8"))
        with _FILE_CACHE_LOCK:
            _FILE_JSON_CACHE[key] = (sig, data)
        return data
    except Exception:
        return default


def _invalidate_json_cache(path: Path) -> None:
    with _FILE_CACHE_LOCK:
        _FILE_JSON_CACHE.pop(str(path), None)


# Load auto_configurator from tools
TOOLS_DIR = _REPO_DIR / "tools"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))
try:
    import auto_configurator
except Exception:
    auto_configurator = None


def load_local_env(override: bool = False) -> None:
    """Loads local git-ignored .env into os.environ."""
    env_path = _REPO_DIR / ".env"
    if env_path.exists():
        with open(env_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    k = k.strip()
                    v = v.strip().strip("\"'")
                    if k and (override or k not in os.environ):
                        os.environ[k] = v


load_local_env(override=True)


def is_ollama_enabled() -> bool:
    """Returns True only when OLLAMA_ENABLED is explicitly enabled in env/.env."""
    flag = os.environ.get("OLLAMA_ENABLED", "false").strip().lower()
    return flag in ("1", "true", "yes", "on")


def _mark_provider_cooldown(provider: str, reason: str, status_code: Optional[int] = None) -> None:
    with _FILE_CACHE_LOCK:
        _PROVIDER_COOLDOWNS[provider] = {
            "until": time.time() + _PROVIDER_COOLDOWN_TTL,
            "reason": reason[:220],
            "status_code": status_code,
            "recorded_at": time.strftime("%H:%M:%S"),
        }


def _is_provider_in_cooldown(provider: str) -> bool:
    with _FILE_CACHE_LOCK:
        info = _PROVIDER_COOLDOWNS.get(provider)
        if not info:
            return False
        if time.time() >= info["until"]:
            _PROVIDER_COOLDOWNS.pop(provider, None)
            return False
        return True


def _active_cooldowns_snapshot() -> Dict[str, Dict[str, Any]]:
    now = time.time()
    out: Dict[str, Dict[str, Any]] = {}
    with _FILE_CACHE_LOCK:
        for prov, info in list(_PROVIDER_COOLDOWNS.items()):
            remaining = int(info["until"] - now)
            if remaining <= 0:
                _PROVIDER_COOLDOWNS.pop(prov, None)
            else:
                out[prov] = {
                    "remaining_sec": remaining,
                    "reason": info["reason"],
                    "status_code": info.get("status_code"),
                    "recorded_at": info.get("recorded_at"),
                }
    return out


# Pricing per 1,000,000 tokens (USD)
PRICING_PER_M: Dict[str, Dict[str, float]] = {
    "us.anthropic.claude-opus-4-6": {"input": 15.00, "output": 75.00},
    "us.anthropic.claude-opus-4-6-v1": {"input": 15.00, "output": 75.00},
    "us.anthropic.claude-opus-4-6-v1:0": {"input": 15.00, "output": 75.00},
    "us.anthropic.claude-opus-4-5-20251101-v1:0": {"input": 15.00, "output": 75.00},
    "opus": {"input": 15.00, "output": 75.00},
    "claude-opus": {"input": 15.00, "output": 75.00},
    "claude-opus-4.6": {"input": 15.00, "output": 75.00},
    "us.anthropic.claude-sonnet-4-6": {"input": 3.00, "output": 15.00},
    "us.anthropic.claude-sonnet-4-5-20250929-v1:0": {"input": 3.00, "output": 15.00},
    "sonnet": {"input": 3.00, "output": 15.00},
    "claude-sonnet": {"input": 3.00, "output": 15.00},
    "claude-sonnet-4.6": {"input": 3.00, "output": 15.00},
    "claude": {"input": 3.00, "output": 15.00},
    "us.anthropic.claude-haiku-4-5-20251001-v1:0": {"input": 0.80, "output": 4.00},
    "haiku": {"input": 0.80, "output": 4.00},
    "us.deepseek.r1-v1:0": {"input": 1.35, "output": 2.19},
    "reasoner": {"input": 1.35, "output": 2.19},
    "deepseek-r1": {"input": 1.35, "output": 2.19},
    "us.meta.llama3-3-70b-instruct-v1:0": {"input": 0.72, "output": 0.72},
    "coder": {"input": 0.72, "output": 0.72},
    "llama3.3": {"input": 0.72, "output": 0.72},
    "us.meta.llama4-maverick-17b-instruct-v1:0": {"input": 0.20, "output": 0.60},
    "us.meta.llama4-scout-17b-instruct-v1:0": {"input": 0.08, "output": 0.30},
    "fast": {"input": 0.08, "output": 0.30},
    "llama4-scout": {"input": 0.08, "output": 0.30},
    "us.mistral.pixtral-large-2502-v1:0": {"input": 2.00, "output": 6.00},
    "us.amazon.nova-pro-v1:0": {"input": 0.80, "output": 3.20},
    "us.amazon.nova-2-lite-v1:0": {"input": 0.06, "output": 0.24},
    "us.amazon.nova-lite-v1:0": {"input": 0.06, "output": 0.24},
    "us.amazon.nova-micro-v1:0": {"input": 0.035, "output": 0.14},
    "openrouter": {"input": 1.00, "output": 3.00},
    "nvidia": {"input": 0.00, "output": 0.00},
    "nvidia-default": {"input": 0.00, "output": 0.00},
    "nemotron-ultra": {"input": 0.00, "output": 0.00},
    "nvidia/nemotron-3-ultra-550b-a55b": {"input": 0.00, "output": 0.00},
    "mistral-1t": {"input": 0.00, "output": 0.00},
    "mistralai/mistral-large-4-1t-a52b": {"input": 0.00, "output": 0.00},
    "nemotron-vision": {"input": 0.00, "output": 0.00},
    "nvidia/nemotron-3.5-super-vl-120b-a12b": {"input": 0.00, "output": 0.00},
    "nemotron-reasoning": {"input": 0.00, "output": 0.00},
    "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning": {"input": 0.00, "output": 0.00},
    "nemotron-lightning": {"input": 0.00, "output": 0.00},
    "nvidia/nemotron-3.5-lightning-30b-a3b": {"input": 0.00, "output": 0.00},
    "nemotron-bolt": {"input": 0.00, "output": 0.00},
    "nvidia/nemotron-3.5-bolt-e4b": {"input": 0.00, "output": 0.00},
    "nemotron-decision": {"input": 0.00, "output": 0.00},
    "nvidia/nemotron-3.5-decision-8b": {"input": 0.00, "output": 0.00},
    "llama-vision-90b": {"input": 0.00, "output": 0.00},
    "meta/llama-3.2-90b-vision-instruct": {"input": 0.00, "output": 0.00},
    "qwen4-35b": {"input": 0.00, "output": 0.00},
    "qwen/qwen4-35b-a3b": {"input": 0.00, "output": 0.00},
    "kimi-k3.1-pro": {"input": 0.00, "output": 0.00},
    "moonshotai/kimi-k3.1-pro": {"input": 0.00, "output": 0.00},
    "glm-5.3-flash": {"input": 0.00, "output": 0.00},
    "z-ai/glm-5.3-flash": {"input": 0.00, "output": 0.00},
    "minimax-m3.1-flash": {"input": 0.00, "output": 0.00},
    "minimaxai/minimax-m3.1-flash": {"input": 0.00, "output": 0.00},
    "pplx-decider": {"input": 0.00, "output": 0.00},
    "perplexity-ai/pplx-decider-v1.3": {"input": 0.00, "output": 0.00},
    "nemotron-embed": {"input": 0.00, "output": 0.00},
    "nvidia/nemotron-3.5-embed-8b": {"input": 0.00, "output": 0.00},
    "claude-opus-5.6": {"input": 4.00, "output": 20.00},
    "opus-5.6": {"input": 4.00, "output": 20.00},
    "anthropic/claude-opus-5.6": {"input": 4.00, "output": 20.00},
    "claude-sonnet-5.6": {"input": 2.00, "output": 10.00},
    "sonnet-5.6": {"input": 2.00, "output": 10.00},
    "anthropic/claude-sonnet-5.6": {"input": 2.00, "output": 10.00},
    "mistral-5-flash": {"input": 0.21, "output": 0.60},
    "mistralai/mistral-5-flash": {"input": 0.21, "output": 0.60},
    "mistral-5-nano": {"input": 0.105, "output": 0.30},
    "mistralai/mistral-5-nano": {"input": 0.105, "output": 0.30},
    "muse-glimmer-30b": {"input": 0.15, "output": 0.45},
    "meta/muse-glimmer-30b": {"input": 0.15, "output": 0.45},
    "deepseek": {"input": 0.27, "output": 1.10},
    "deepseek-v4.1-flash": {"input": 0.15, "output": 0.60},
    "deepseek-v4.1-flash-1214": {"input": 0.15, "output": 0.60},
    "deepseek/deepseek-v4.1-flash-1214": {"input": 0.15, "output": 0.60},
    "groq": {"input": 0.59, "output": 0.79},
    "openai": {"input": 2.50, "output": 10.00},
    "gemini": {"input": 2.00, "output": 8.00},
    "gemini-helium": {"input": 1.50, "output": 7.50},
    "gemini-4-helium": {"input": 1.50, "output": 7.50},
    "google/gemini-helium": {"input": 1.50, "output": 7.50},
    "hydrogen": {"input": 2.50, "output": 10.00},
    "gemini-4-hydrogen": {"input": 2.50, "output": 10.00},
    "neon": {"input": 3.00, "output": 15.00},
    "gemini-4-neon": {"input": 3.00, "output": 15.00},
    "gemma-4-31b": {"input": 0.10, "output": 0.30},
    "gemma-4-31b-it": {"input": 0.10, "output": 0.30},
    "gemma-4-26b": {"input": 0.08, "output": 0.24},
    "gemma-4-26b-a4b-it": {"input": 0.08, "output": 0.24},
    "gemini-4-carbon": {"input": 2.50, "output": 10.00},
    "carbon": {"input": 2.50, "output": 10.00},
    "gemini-4-argon": {"input": 2.00, "output": 8.00},
    "gemini-3.8-flash": {"input": 0.15, "output": 0.60},
    "gemini-flash": {"input": 0.15, "output": 0.60},
    "gemini-decision-2": {"input": 0.10, "output": 0.00},
    "gemini-4-ultra": {"input": 5.00, "output": 15.00},
    "argon": {"input": 2.00, "output": 8.00},
    "gpt-5.6-terra": {"input": 2.50, "output": 10.00},
    "gpt-6-luna": {"input": 5.00, "output": 15.00},
    "llama3.2:1b": {"input": 0.00, "output": 0.00},
    "qwen2.5-coder:7b": {"input": 0.00, "output": 0.00},
    "local": {"input": 0.00, "output": 0.00},
    "auto": {"input": 0.00, "output": 0.00},
    "opendots": {"input": 3.00, "output": 15.00},
    "cli-claude": {"input": 3.00, "output": 15.00},
    "cli-codex": {"input": 2.50, "output": 10.00},
    "cli-aider": {"input": 0.72, "output": 0.72},
    "cli-opendots": {"input": 3.00, "output": 15.00},
    "cli-orchestrator": {"input": 0.72, "output": 0.72},
}

# Cloud-first auto-fallback chains (cascades across NVIDIA NIM $0 + Bedrock; Ollama only if enabled)
FALLBACK_CHAINS: Dict[str, List[str]] = {
    "carbon": ["gemini-4-argon", "nemotron-ultra", "claude-sonnet-4.6", "nemotron-lightning", "coder", "nemotron-bolt"],
    "gemini-4-carbon": ["gemini-4-argon", "nemotron-ultra", "claude-sonnet-4.6", "nemotron-lightning", "coder", "nemotron-bolt"],
    "argon": ["nemotron-ultra", "claude-sonnet-4.6", "nemotron-lightning", "coder", "nemotron-bolt"],
    "gemini-4-argon": ["nemotron-ultra", "claude-sonnet-4.6", "nemotron-lightning", "coder", "nemotron-bolt"],
    "gemini": ["nemotron-ultra", "claude-sonnet-4.6", "nemotron-lightning", "coder", "nemotron-bolt"],
    "gemini-flash": ["nemotron-bolt", "fast", "nemotron-lightning"],
    "gemini-3.8-flash": ["nemotron-bolt", "fast", "nemotron-lightning"],
    "gemini-ultra": ["nemotron-ultra", "claude-opus-4.6", "claude-sonnet-4.6", "nemotron-lightning"],
    "gemini-4-ultra": ["nemotron-ultra", "claude-opus-4.6", "claude-sonnet-4.6", "nemotron-lightning"],
    "gemini-helium": ["gemini-4-argon", "nemotron-ultra", "claude-sonnet-5.6", "qwen4-35b"],
    "gemini-4-helium": ["gemini-4-argon", "nemotron-ultra", "claude-sonnet-5.6", "qwen4-35b"],
    "hydrogen": ["gemini-helium", "nemotron-ultra", "claude-sonnet-4.6"],
    "gemini-4-hydrogen": ["gemini-helium", "nemotron-ultra", "claude-sonnet-4.6"],
    "neon": ["gemini-4-hydrogen", "gemini-helium", "nemotron-ultra"],
    "gemini-4-neon": ["gemini-4-hydrogen", "gemini-helium", "nemotron-ultra"],
    "gemma-4-31b": ["qwen4-35b", "nemotron-lightning", "coder"],
    "gemma-4-31b-it": ["qwen4-35b", "nemotron-lightning", "coder"],
    "gemma-4-26b": ["nemotron-bolt", "fast"],
    "gemma-4-26b-a4b-it": ["nemotron-bolt", "fast"],
    "qwen4-35b": ["nemotron-lightning", "coder", "nemotron-bolt"],
    "qwen/qwen4-35b-a3b": ["nemotron-lightning", "coder", "nemotron-bolt"],
    "kimi-k3.1-pro": ["nemotron-ultra", "qwen4-35b", "nemotron-lightning"],
    "moonshotai/kimi-k3.1-pro": ["nemotron-ultra", "qwen4-35b", "nemotron-lightning"],
    "glm-5.3-flash": ["nemotron-bolt", "qwen4-35b", "fast"],
    "z-ai/glm-5.3-flash": ["nemotron-bolt", "qwen4-35b", "fast"],
    "minimax-m3.1-flash": ["nemotron-bolt", "fast"],
    "minimaxai/minimax-m3.1-flash": ["nemotron-bolt", "fast"],
    "pplx-decider": ["nemotron-decision", "gemini-decision-2", "nemotron-bolt"],
    "perplexity-ai/pplx-decider-v1.3": ["nemotron-decision", "gemini-decision-2", "nemotron-bolt"],
    "claude-opus-5.6": ["claude-opus-4.6", "gemini-4-neon", "nemotron-ultra"],
    "opus-5.6": ["claude-opus-4.6", "gemini-4-neon", "nemotron-ultra"],
    "anthropic/claude-opus-5.6": ["claude-opus-4.6", "gemini-4-neon", "nemotron-ultra"],
    "claude-sonnet-5.6": ["claude-sonnet-4.6", "gemini-helium", "nemotron-ultra"],
    "sonnet-5.6": ["claude-sonnet-4.6", "gemini-helium", "nemotron-ultra"],
    "anthropic/claude-sonnet-5.6": ["claude-sonnet-4.6", "gemini-helium", "nemotron-ultra"],
    "mistral-5-flash": ["qwen4-35b", "nemotron-lightning", "coder"],
    "mistralai/mistral-5-flash": ["qwen4-35b", "nemotron-lightning", "coder"],
    "mistral-5-nano": ["nemotron-bolt", "glm-5.3-flash", "fast"],
    "mistralai/mistral-5-nano": ["nemotron-bolt", "glm-5.3-flash", "fast"],
    "muse-glimmer-30b": ["qwen4-35b", "nemotron-lightning", "coder"],
    "meta/muse-glimmer-30b": ["qwen4-35b", "nemotron-lightning", "coder"],
    "deepseek-v4.1-flash-1214": ["deepseek-v4.1-flash", "nemotron-lightning", "coder", "fast"],
    "deepseek/deepseek-v4.1-flash-1214": ["deepseek-v4.1-flash", "nemotron-lightning", "coder", "fast"],
    "nemotron-ultra": ["mistral-1t", "nemotron-lightning", "claude-sonnet-4.6", "coder", "nemotron-bolt"],
    "mistral-1t": ["nemotron-ultra", "nemotron-lightning", "coder", "nemotron-bolt"],
    "nemotron-reasoning": ["deepseek-r1", "nemotron-lightning", "coder", "nemotron-bolt"],
    "nemotron-lightning": ["coder", "nemotron-bolt", "fast"],
    "nemotron-bolt": ["fast", "nemotron-lightning", "coder"],
    "nemotron-decision": ["gemini-decision-2", "nemotron-bolt", "fast"],
    "gemini-decision-2": ["nemotron-decision", "nemotron-bolt", "fast"],
    "deepseek-v4.1-flash": ["nemotron-lightning", "coder", "fast"],
    "nemotron-vision": ["llama-vision-90b", "pixtral", "nemotron-lightning"],
    "llama-vision-90b": ["nemotron-vision", "pixtral", "nemotron-lightning"],
    "nvidia": ["nemotron-ultra", "nemotron-lightning", "nemotron-bolt", "coder"],
    "opus-4.6": ["claude-opus-4.6", "nemotron-ultra", "claude-sonnet-4.6", "reasoner", "coder", "fast"],
    "claude-opus-4.6": ["nemotron-ultra", "claude-sonnet-4.6", "reasoner", "coder", "fast"],
    "opus": ["claude-opus-4.6", "nemotron-ultra", "claude-sonnet-4.6", "reasoner", "coder", "fast"],
    "claude-opus": ["claude-opus-4.6", "nemotron-ultra", "claude-sonnet-4.6", "reasoner", "coder", "fast"],
    "claude": ["nemotron-ultra", "reasoner", "nemotron-lightning", "coder", "fast"],
    "sonnet": ["claude", "nemotron-ultra", "reasoner", "nemotron-lightning", "coder", "fast"],
    "reasoner": ["nemotron-reasoning", "coder", "nemotron-lightning", "fast"],
    "deepseek-r1": ["nemotron-reasoning", "coder", "nemotron-lightning", "fast"],
    "coder": ["nemotron-lightning", "fast", "nemotron-bolt"],
    "llama-3.3-70b": ["nemotron-lightning", "fast", "nemotron-bolt"],
    "fast": ["nemotron-bolt", "nemotron-lightning", "coder"],
    "scout": ["nemotron-bolt", "fast", "nemotron-lightning"],
    "llama-4-scout": ["nemotron-bolt", "fast"],
    "frontier": ["claude-sonnet-4.6", "nemotron-ultra", "nemotron-lightning", "coder"],
    "flagship": ["nemotron-ultra", "claude-opus-4.6", "claude-sonnet-4.6"],
    "multimodal": ["nemotron-vision", "llama-vision-90b", "pixtral"],
    "local": ["nemotron-bolt", "fast", "nemotron-lightning"],
}

QUALITY_DIRECTIVE = (
    "You are a Principal Software Engineer. Follow these strict rules for all code:\n"
    "1. Complete Implementation: Deliver 100% complete, drop-in replacement code. NEVER use placeholders "
    "like '// rest of code unchanged' or '// TODO'.\n"
    "2. Robust & Defensive: Handle all edge cases (null, empty, network timeouts). Add explicit types and error boundaries.\n"
    "3. Clean Architecture: Modular design, pure functions where possible, and zero security vulnerabilities.\n"
    "4. Concise Explanations: Be ultra-concise in text, prioritizing working code and exact diffs."
)

# Initialize AWS Bedrock client
aws_profile = os.environ.get("AWS_PROFILE") or os.environ.get("AWS_DEFAULT_PROFILE")
aws_region = os.environ.get("AWS_DEFAULT_REGION", "us-east-1")

try:
    if aws_profile:
        session = boto3.Session(profile_name=aws_profile, region_name=aws_region)
    else:
        session = boto3.Session(region_name=aws_region)
    if session.get_credentials() is not None:
        bedrock = session.client("bedrock-runtime")
    else:
        bedrock = None
except Exception as e:
    print(f"Notice: Bedrock not initialized ({e}). Server will route to configured BYOK providers.")
    bedrock = None

OLLAMA_URL = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434")

BYOK_PROVIDERS: Dict[str, Dict[str, Any]] = {
    "nvidia": {
        "url": "https://integrate.api.nvidia.com/v1/chat/completions",
        "key": os.environ.get("NVIDIA_API_KEY"),
        "headers": {},
        "models": {
            "nemotron-ultra": "nvidia/nemotron-3-ultra-550b-a55b",
            "nvidia-ultra": "nvidia/nemotron-3-ultra-550b-a55b",
            "nvidia/nemotron-3-ultra-550b-a55b": "nvidia/nemotron-3-ultra-550b-a55b",
            "mistral-1t": "mistralai/mistral-large-4-1t-a52b",
            "nvidia-mistral-large": "mistralai/mistral-large-4-1t-a52b",
            "mistralai/mistral-large-4-1t-a52b": "mistralai/mistral-large-4-1t-a52b",
            "nemotron-vision": "nvidia/nemotron-3.5-super-vl-120b-a12b",
            "nemotron-super-vl": "nvidia/nemotron-3.5-super-vl-120b-a12b",
            "nvidia/nemotron-3.5-super-vl-120b-a12b": "nvidia/nemotron-3.5-super-vl-120b-a12b",
            "nemotron-reasoning": "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning",
            "nvidia-reasoner": "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning",
            "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning": "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning",
            "nemotron-lightning": "nvidia/nemotron-3.5-lightning-30b-a3b",
            "nvidia-coder": "nvidia/nemotron-3.5-lightning-30b-a3b",
            "nvidia/nemotron-3.5-lightning-30b-a3b": "nvidia/nemotron-3.5-lightning-30b-a3b",
            "nemotron-bolt": "nvidia/nemotron-3.5-bolt-e4b",
            "nvidia-fast": "nvidia/nemotron-3.5-bolt-e4b",
            "nvidia/nemotron-3.5-bolt-e4b": "nvidia/nemotron-3.5-bolt-e4b",
            "nemotron-decision": "nvidia/nemotron-3.5-decision-8b",
            "nvidia/nemotron-3.5-decision-8b": "nvidia/nemotron-3.5-decision-8b",
            "llama-vision-90b": "meta/llama-3.2-90b-vision-instruct",
            "nvidia-vision": "meta/llama-3.2-90b-vision-instruct",
            "meta/llama-3.2-90b-vision-instruct": "meta/llama-3.2-90b-vision-instruct",
            "qwen4-35b": "qwen/qwen4-35b-a3b",
            "qwen/qwen4-35b-a3b": "qwen/qwen4-35b-a3b",
            "kimi-k3.1-pro": "moonshotai/kimi-k3.1-pro",
            "moonshotai/kimi-k3.1-pro": "moonshotai/kimi-k3.1-pro",
            "glm-5.3-flash": "z-ai/glm-5.3-flash",
            "z-ai/glm-5.3-flash": "z-ai/glm-5.3-flash",
            "minimax-m3.1-flash": "minimaxai/minimax-m3.1-flash",
            "minimaxai/minimax-m3.1-flash": "minimaxai/minimax-m3.1-flash",
            "pplx-decider": "perplexity-ai/pplx-decider-v1.3",
            "perplexity-ai/pplx-decider-v1.3": "perplexity-ai/pplx-decider-v1.3",
            "nemotron-embed": "nvidia/nemotron-3.5-embed-8b",
            "nvidia/nemotron-3.5-embed-8b": "nvidia/nemotron-3.5-embed-8b",
            "nvidia": "nvidia/nemotron-3-ultra-550b-a55b",
            "nvidia-default": "nvidia/nemotron-3.5-lightning-30b-a3b",
            "opus": "nvidia/nemotron-3-ultra-550b-a55b",
            "claude": "nvidia/nemotron-3-ultra-550b-a55b",
            "sonnet": "nvidia/nemotron-3-ultra-550b-a55b",
            "reasoner": "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning",
            "deepseek-r1": "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning",
            "coder": "nvidia/nemotron-3.5-lightning-30b-a3b",
            "llama-3.3-70b": "nvidia/nemotron-3.5-lightning-30b-a3b",
            "fast": "nvidia/nemotron-3.5-bolt-e4b",
            "llama-4-scout": "nvidia/nemotron-3.5-bolt-e4b",
            "local": "nvidia/nemotron-3.5-bolt-e4b",
        },
    },
    "openrouter": {
        "url": "https://openrouter.ai/api/v1/chat/completions",
        "key": os.environ.get("OPENROUTER_API_KEY"),
        "headers": {"HTTP-Referer": "http://localhost:8000", "X-Title": "Agent Workstation"},
        "models": {
            "claude": "anthropic/claude-3.5-sonnet",
            "claude-sonnet": "anthropic/claude-3.5-sonnet",
            "opus": "anthropic/claude-3-opus",
            "claude-opus-5.6": "anthropic/claude-opus-5.6",
            "opus-5.6": "anthropic/claude-opus-5.6",
            "anthropic/claude-opus-5.6": "anthropic/claude-opus-5.6",
            "claude-sonnet-5.6": "anthropic/claude-sonnet-5.6",
            "sonnet-5.6": "anthropic/claude-sonnet-5.6",
            "anthropic/claude-sonnet-5.6": "anthropic/claude-sonnet-5.6",
            "mistral-5-flash": "mistralai/mistral-5-flash",
            "mistralai/mistral-5-flash": "mistralai/mistral-5-flash",
            "mistral-5-nano": "mistralai/mistral-5-nano",
            "mistralai/mistral-5-nano": "mistralai/mistral-5-nano",
            "muse-glimmer-30b": "meta/muse-glimmer-30b",
            "meta/muse-glimmer-30b": "meta/muse-glimmer-30b",
            "deepseek-v4.1-flash": "deepseek/deepseek-v4.1-flash-1214",
            "deepseek-v4.1-flash-1214": "deepseek/deepseek-v4.1-flash-1214",
            "deepseek/deepseek-v4.1-flash-1214": "deepseek/deepseek-v4.1-flash-1214",
            "gemini-helium": "google/gemini-helium",
            "gemini-4-helium": "google/gemini-helium",
            "reasoner": "deepseek/deepseek-r1",
            "deepseek-r1": "deepseek/deepseek-r1",
            "coder": "meta-llama/llama-3.3-70b-instruct",
            "llama-3.3-70b": "meta-llama/llama-3.3-70b-instruct",
            "fast": "meta-llama/llama-3.1-8b-instruct",
            "llama-4-scout": "meta-llama/llama-3.1-8b-instruct",
        },
    },
    "deepseek": {
        "url": "https://api.deepseek.com/v1/chat/completions",
        "key": os.environ.get("DEEPSEEK_API_KEY"),
        "headers": {},
        "models": {
            "reasoner": "deepseek-reasoner",
            "deepseek-r1": "deepseek-reasoner",
            "coder": "deepseek-chat",
            "fast": "deepseek-chat",
            "deepseek-v4.1-flash": "deepseek-v4.1-flash-1214",
            "deepseek-v4.1-flash-1214": "deepseek-v4.1-flash-1214",
        },
    },
    "groq": {
        "url": "https://api.groq.com/openai/v1/chat/completions",
        "key": os.environ.get("GROQ_API_KEY"),
        "headers": {},
        "models": {
            "coder": "llama-3.3-70b-versatile",
            "reasoner": "deepseek-r1-distill-llama-70b",
            "fast": "llama-3.1-8b-instant",
        },
    },
    "openai": {
        "url": "https://api.openai.com/v1/chat/completions",
        "key": os.environ.get("OPENAI_API_KEY"),
        "headers": {},
        "models": {
            "reasoner": "o3-mini",
            "coder": "gpt-4o",
            "fast": "gpt-4o-mini",
        },
    },
    "gemini": {
        "url": "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
        "key": os.environ.get("GEMINI_API_KEY"),
        "headers": {},
        "models": {
            "carbon": "gemini-4-carbon",
            "gemini-4-carbon": "gemini-4-carbon",
            "argon": "gemini-4-argon",
            "gemini-4-argon": "gemini-4-argon",
            "gemini-helium": "gemini-helium",
            "gemini-4-helium": "gemini-helium",
            "hydrogen": "gemini-4-hydrogen",
            "gemini-4-hydrogen": "gemini-4-hydrogen",
            "neon": "gemini-4-neon",
            "gemini-4-neon": "gemini-4-neon",
            "gemma-4-31b": "gemma-4-31b-it",
            "gemma-4-31b-it": "gemma-4-31b-it",
            "gemma-4-26b": "gemma-4-26b-a4b-it",
            "gemma-4-26b-a4b-it": "gemma-4-26b-a4b-it",
            "gemini-flash": "gemini-3.8-flash",
            "gemini-3.8-flash": "gemini-3.8-flash",
            "gemini-decision-2": "gemini-decision-2",
            "gemini-ultra": "gemini-4-ultra",
            "gemini-4-ultra": "gemini-4-ultra",
            "gemini-future": "gemini-4-ultra",
            "gemini": "gemini-4-argon",
        },
    },
}

MODEL_MAP: Dict[str, Dict[str, str]] = {
    "auto": {"provider": "router", "id": "smart-5-tier-router", "tier": "auto_router"},
    "carbon": {"provider": "gemini", "id": "gemini-4-carbon", "tier": "frontier"},
    "gemini-4-carbon": {"provider": "gemini", "id": "gemini-4-carbon", "tier": "frontier"},
    "argon": {"provider": "gemini", "id": "gemini-4-argon", "tier": "frontier"},
    "gemini-4-argon": {"provider": "gemini", "id": "gemini-4-argon", "tier": "frontier"},
    "gemini-flash": {"provider": "gemini", "id": "gemini-3.8-flash", "tier": "scout"},
    "gemini-3.8-flash": {"provider": "gemini", "id": "gemini-3.8-flash", "tier": "scout"},
    "gemini-helium": {"provider": "gemini", "id": "gemini-helium", "tier": "frontier"},
    "gemini-4-helium": {"provider": "gemini", "id": "gemini-helium", "tier": "frontier"},
    "hydrogen": {"provider": "gemini", "id": "gemini-4-hydrogen", "tier": "frontier"},
    "gemini-4-hydrogen": {"provider": "gemini", "id": "gemini-4-hydrogen", "tier": "frontier"},
    "neon": {"provider": "gemini", "id": "gemini-4-neon", "tier": "flagship"},
    "gemini-4-neon": {"provider": "gemini", "id": "gemini-4-neon", "tier": "flagship"},
    "gemma-4-31b": {"provider": "gemini", "id": "gemma-4-31b-it", "tier": "coding"},
    "gemma-4-31b-it": {"provider": "gemini", "id": "gemma-4-31b-it", "tier": "coding"},
    "gemma-4-26b": {"provider": "gemini", "id": "gemma-4-26b-a4b-it", "tier": "scout"},
    "gemma-4-26b-a4b-it": {"provider": "gemini", "id": "gemma-4-26b-a4b-it", "tier": "scout"},
    "gemini-decision-2": {"provider": "gemini", "id": "gemini-decision-2", "tier": "decision"},
    "deepseek-v4.1-flash": {"provider": "deepseek", "id": "deepseek-v4.1-flash-1214", "tier": "scout"},
    "deepseek-v4.1-flash-1214": {"provider": "openrouter", "id": "deepseek/deepseek-v4.1-flash-1214", "tier": "scout"},
    "deepseek/deepseek-v4.1-flash-1214": {"provider": "openrouter", "id": "deepseek/deepseek-v4.1-flash-1214", "tier": "scout"},
    "claude-opus-5.6": {"provider": "openrouter", "id": "anthropic/claude-opus-5.6", "tier": "flagship"},
    "opus-5.6": {"provider": "openrouter", "id": "anthropic/claude-opus-5.6", "tier": "flagship"},
    "anthropic/claude-opus-5.6": {"provider": "openrouter", "id": "anthropic/claude-opus-5.6", "tier": "flagship"},
    "claude-sonnet-5.6": {"provider": "openrouter", "id": "anthropic/claude-sonnet-5.6", "tier": "frontier"},
    "sonnet-5.6": {"provider": "openrouter", "id": "anthropic/claude-sonnet-5.6", "tier": "frontier"},
    "anthropic/claude-sonnet-5.6": {"provider": "openrouter", "id": "anthropic/claude-sonnet-5.6", "tier": "frontier"},
    "mistral-5-flash": {"provider": "openrouter", "id": "mistralai/mistral-5-flash", "tier": "coding"},
    "mistralai/mistral-5-flash": {"provider": "openrouter", "id": "mistralai/mistral-5-flash", "tier": "coding"},
    "mistral-5-nano": {"provider": "openrouter", "id": "mistralai/mistral-5-nano", "tier": "scout"},
    "mistralai/mistral-5-nano": {"provider": "openrouter", "id": "mistralai/mistral-5-nano", "tier": "scout"},
    "muse-glimmer-30b": {"provider": "openrouter", "id": "meta/muse-glimmer-30b", "tier": "coding"},
    "meta/muse-glimmer-30b": {"provider": "openrouter", "id": "meta/muse-glimmer-30b", "tier": "coding"},
    "gemini-ultra": {"provider": "gemini", "id": "gemini-4-ultra", "tier": "flagship"},
    "gemini-4-ultra": {"provider": "gemini", "id": "gemini-4-ultra", "tier": "flagship"},
    "gemini": {"provider": "gemini", "id": "gemini-4-argon", "tier": "frontier"},
    "claude": {"provider": "bedrock", "id": "us.anthropic.claude-sonnet-4-6", "tier": "frontier"},
    "claude-sonnet": {"provider": "bedrock", "id": "us.anthropic.claude-sonnet-4-6", "tier": "frontier"},
    "claude-sonnet-4.6": {"provider": "bedrock", "id": "us.anthropic.claude-sonnet-4-6", "tier": "frontier"},
    "claude-sonnet-4.5": {"provider": "bedrock", "id": "us.anthropic.claude-sonnet-4-5-20250929-v1:0", "tier": "frontier"},
    "sonnet": {"provider": "bedrock", "id": "us.anthropic.claude-sonnet-4-6", "tier": "frontier"},
    "opus": {"provider": "bedrock", "id": "us.anthropic.claude-opus-4-6-v1", "tier": "frontier"},
    "claude-opus": {"provider": "bedrock", "id": "us.anthropic.claude-opus-4-6-v1", "tier": "frontier"},
    "claude-opus-4.6": {"provider": "bedrock", "id": "us.anthropic.claude-opus-4-6-v1", "tier": "frontier"},
    "claude-opus-4.5": {"provider": "bedrock", "id": "us.anthropic.claude-opus-4-5-20251101-v1:0", "tier": "frontier"},
    "haiku": {"provider": "bedrock", "id": "us.anthropic.claude-haiku-4-5-20251001-v1:0", "tier": "scout"},
    "claude-haiku-4.5": {"provider": "bedrock", "id": "us.anthropic.claude-haiku-4-5-20251001-v1:0", "tier": "scout"},
    "reasoner": {"provider": "bedrock", "id": "us.deepseek.r1-v1:0", "tier": "reasoning"},
    "deepseek-r1": {"provider": "bedrock", "id": "us.deepseek.r1-v1:0", "tier": "reasoning"},
    "coder": {"provider": "bedrock", "id": "us.meta.llama3-3-70b-instruct-v1:0", "tier": "coding"},
    "llama-3.3-70b": {"provider": "bedrock", "id": "us.meta.llama3-3-70b-instruct-v1:0", "tier": "coding"},
    "llama-4-maverick": {"provider": "bedrock", "id": "us.meta.llama4-maverick-17b-instruct-v1:0", "tier": "coding"},
    "fast": {"provider": "bedrock", "id": "us.meta.llama4-scout-17b-instruct-v1:0", "tier": "scout"},
    "llama-4-scout": {"provider": "bedrock", "id": "us.meta.llama4-scout-17b-instruct-v1:0", "tier": "scout"},
    "pixtral": {"provider": "bedrock", "id": "us.mistral.pixtral-large-2502-v1:0", "tier": "multimodal"},
    "multimodal": {"provider": "bedrock", "id": "us.amazon.nova-pro-v1:0", "tier": "multimodal"},
    "nova-pro": {"provider": "bedrock", "id": "us.amazon.nova-pro-v1:0", "tier": "general"},
    "nova-2-lite": {"provider": "bedrock", "id": "us.amazon.nova-2-lite-v1:0", "tier": "scout"},
    "nova-lite": {"provider": "bedrock", "id": "us.amazon.nova-lite-v1:0", "tier": "scout"},
    "nova-micro": {"provider": "bedrock", "id": "us.amazon.nova-micro-v1:0", "tier": "micro"},
    "nvidia": {"provider": "nvidia", "id": "nvidia/nemotron-3-ultra-550b-a55b", "tier": "nvidia_nim"},
    "nvidia-default": {"provider": "nvidia", "id": "nvidia/nemotron-3.5-lightning-30b-a3b", "tier": "nvidia_nim"},
    "nemotron-ultra": {"provider": "nvidia", "id": "nvidia/nemotron-3-ultra-550b-a55b", "tier": "nvidia_nim"},
    "nvidia/nemotron-3-ultra-550b-a55b": {"provider": "nvidia", "id": "nvidia/nemotron-3-ultra-550b-a55b", "tier": "nvidia_nim"},
    "mistral-1t": {"provider": "nvidia", "id": "mistralai/mistral-large-4-1t-a52b", "tier": "nvidia_nim"},
    "mistralai/mistral-large-4-1t-a52b": {"provider": "nvidia", "id": "mistralai/mistral-large-4-1t-a52b", "tier": "nvidia_nim"},
    "nemotron-reasoning": {"provider": "nvidia", "id": "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning", "tier": "nvidia_nim"},
    "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning": {"provider": "nvidia", "id": "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning", "tier": "nvidia_nim"},
    "nemotron-lightning": {"provider": "nvidia", "id": "nvidia/nemotron-3.5-lightning-30b-a3b", "tier": "nvidia_nim"},
    "nvidia/nemotron-3.5-lightning-30b-a3b": {"provider": "nvidia", "id": "nvidia/nemotron-3.5-lightning-30b-a3b", "tier": "nvidia_nim"},
    "nemotron-bolt": {"provider": "nvidia", "id": "nvidia/nemotron-3.5-bolt-e4b", "tier": "nvidia_nim"},
    "nvidia/nemotron-3.5-bolt-e4b": {"provider": "nvidia", "id": "nvidia/nemotron-3.5-bolt-e4b", "tier": "nvidia_nim"},
    "nemotron-decision": {"provider": "nvidia", "id": "nvidia/nemotron-3.5-decision-8b", "tier": "decision"},
    "nvidia/nemotron-3.5-decision-8b": {"provider": "nvidia", "id": "nvidia/nemotron-3.5-decision-8b", "tier": "decision"},
    "nemotron-vision": {"provider": "nvidia", "id": "nvidia/nemotron-3.5-super-vl-120b-a12b", "tier": "nvidia_nim"},
    "nvidia/nemotron-3.5-super-vl-120b-a12b": {"provider": "nvidia", "id": "nvidia/nemotron-3.5-super-vl-120b-a12b", "tier": "nvidia_nim"},
    "llama-vision-90b": {"provider": "nvidia", "id": "meta/llama-3.2-90b-vision-instruct", "tier": "nvidia_nim"},
    "meta/llama-3.2-90b-vision-instruct": {"provider": "nvidia", "id": "meta/llama-3.2-90b-vision-instruct", "tier": "nvidia_nim"},
    "qwen4-35b": {"provider": "nvidia", "id": "qwen/qwen4-35b-a3b", "tier": "nvidia_nim"},
    "qwen/qwen4-35b-a3b": {"provider": "nvidia", "id": "qwen/qwen4-35b-a3b", "tier": "nvidia_nim"},
    "kimi-k3.1-pro": {"provider": "nvidia", "id": "moonshotai/kimi-k3.1-pro", "tier": "nvidia_nim"},
    "moonshotai/kimi-k3.1-pro": {"provider": "nvidia", "id": "moonshotai/kimi-k3.1-pro", "tier": "nvidia_nim"},
    "glm-5.3-flash": {"provider": "nvidia", "id": "z-ai/glm-5.3-flash", "tier": "nvidia_nim"},
    "z-ai/glm-5.3-flash": {"provider": "nvidia", "id": "z-ai/glm-5.3-flash", "tier": "nvidia_nim"},
    "minimax-m3.1-flash": {"provider": "nvidia", "id": "minimaxai/minimax-m3.1-flash", "tier": "nvidia_nim"},
    "minimaxai/minimax-m3.1-flash": {"provider": "nvidia", "id": "minimaxai/minimax-m3.1-flash", "tier": "nvidia_nim"},
    "pplx-decider": {"provider": "nvidia", "id": "perplexity-ai/pplx-decider-v1.3", "tier": "decision"},
    "perplexity-ai/pplx-decider-v1.3": {"provider": "nvidia", "id": "perplexity-ai/pplx-decider-v1.3", "tier": "decision"},
    "nemotron-embed": {"provider": "nvidia", "id": "nvidia/nemotron-3.5-embed-8b", "tier": "nvidia_nim"},
    "nvidia/nemotron-3.5-embed-8b": {"provider": "nvidia", "id": "nvidia/nemotron-3.5-embed-8b", "tier": "nvidia_nim"},
    "frontier": {"provider": "bedrock", "id": "us.anthropic.claude-sonnet-4-6", "tier": "frontier"},
    "flagship": {"provider": "nvidia", "id": "nvidia/nemotron-3-ultra-550b-a55b", "tier": "flagship"},
    "scout": {"provider": "nvidia", "id": "nvidia/nemotron-3.5-bolt-e4b", "tier": "scout"},
    "local": {"provider": "ollama", "id": "llama3.2:1b", "tier": "local_free"},
    "llama3.2:1b": {"provider": "ollama", "id": "llama3.2:1b", "tier": "local_free"},
    "llama3.2": {"provider": "ollama", "id": "llama3.2:1b", "tier": "local_free"},
}


def record_usage(model_id: str, prompt_tokens: int, completion_tokens: int) -> None:
    """Logs token consumption and estimates cost to track credit expenditure."""
    try:
        data: Dict[str, Any] = {}
        if STATS_FILE.exists():
            with open(STATS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)

        totals = data.get("totals", {"requests": 0, "prompt_tokens": 0, "completion_tokens": 0, "estimated_usd": 0.0})
        by_model = data.get("by_model", {})

        rates = PRICING_PER_M.get(model_id, {"input": 1.0, "output": 2.0})
        cost = (prompt_tokens * rates["input"] / 1_000_000) + (completion_tokens * rates["output"] / 1_000_000)

        totals["requests"] += 1
        totals["prompt_tokens"] += prompt_tokens
        totals["completion_tokens"] += completion_tokens
        totals["estimated_usd"] = round(totals["estimated_usd"] + cost, 5)

        m_entry = by_model.get(model_id, {"requests": 0, "prompt_tokens": 0, "completion_tokens": 0, "estimated_usd": 0.0})
        m_entry["requests"] += 1
        m_entry["prompt_tokens"] += prompt_tokens
        m_entry["completion_tokens"] += completion_tokens
        m_entry["estimated_usd"] = round(m_entry["estimated_usd"] + cost, 5)
        by_model[model_id] = m_entry

        data["totals"] = totals
        data["by_model"] = by_model
        data["last_updated"] = time.strftime("%Y-%m-%d %H:%M:%S")

        with open(STATS_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        _invalidate_json_cache(STATS_FILE)
    except Exception as e:
        print(f"Usage logging error: {e}")


class ChatMessage(BaseModel):
    role: str
    content: Any


class ChatCompletionRequest(BaseModel):
    model: str
    messages: List[ChatMessage]
    temperature: Optional[float] = 0.7
    max_tokens: Optional[int] = 4096
    stream: Optional[bool] = False
    enhance_quality: Optional[bool] = True
    inject_skills: Optional[bool] = False


class AgentChatRequest(BaseModel):
    agent: str
    message: str
    model: Optional[str] = "auto"
    mode: Optional[str] = "design"
    working_dir: Optional[str] = None


class OrchestrationRequest(BaseModel):
    task: str
    agent: Optional[str] = "aider"
    model: Optional[str] = "auto"
    working_dir: Optional[str] = None
    verify: Optional[bool] = True


class ApiKeysUpdateRequest(BaseModel):
    nvidia_api_key: Optional[str] = None
    openrouter_api_key: Optional[str] = None
    deepseek_api_key: Optional[str] = None
    groq_api_key: Optional[str] = None
    openai_api_key: Optional[str] = None
    gemini_api_key: Optional[str] = None
    exa_api_key: Optional[str] = None
    tavily_api_key: Optional[str] = None
    serper_api_key: Optional[str] = None
    perplexity_api_key: Optional[str] = None
    gcp_project: Optional[str] = None
    aws_profile: Optional[str] = None
    aws_region: Optional[str] = None
    ollama_enabled: Optional[bool] = None


class MultiSearchRequest(BaseModel):
    query: str
    objective: Optional[str] = ""
    days: Optional[int] = 7
    mode: Optional[str] = "news"
    official_only: Optional[bool] = False


class FactCheckRequest(BaseModel):
    claim: str
    days: Optional[int] = None


class OllamaToggleRequest(BaseModel):
    enabled: bool


class WorkspaceOpRequest(BaseModel):
    workspace_path: str
    action: str  # git_status, verify_ast, scan_secrets, sync_graph


def reload_runtime_credentials() -> None:
    """Hot-reloads .env into os.environ, BYOK_PROVIDERS, AWS Bedrock client, and clears cooldowns."""
    global bedrock, aws_profile, aws_region
    load_local_env(override=True)
    with _FILE_CACHE_LOCK:
        _PROVIDER_COOLDOWNS.clear()
        _SYSTEM_METRICS_CACHE["ts"] = 0.0
        _SEARCH_ENGINES_CACHE["ts"] = 0.0
        _SEARCH_ENGINES_CACHE["data"] = None

    aws_profile = os.environ.get("AWS_PROFILE", "").strip()
    aws_region = os.environ.get("AWS_DEFAULT_REGION", "us-east-1").strip() or "us-east-1"
    try:
        if aws_profile:
            sess = boto3.Session(profile_name=aws_profile, region_name=aws_region)
        else:
            sess = boto3.Session(region_name=aws_region)
        if sess.get_credentials() is not None:
            bedrock = sess.client("bedrock-runtime")
        else:
            bedrock = None
    except Exception:
        bedrock = None

    BYOK_PROVIDERS["openrouter"]["key"] = os.environ.get("OPENROUTER_API_KEY", "").strip() or None
    BYOK_PROVIDERS["nvidia"]["key"] = os.environ.get("NVIDIA_API_KEY", "").strip() or None
    BYOK_PROVIDERS["deepseek"]["key"] = os.environ.get("DEEPSEEK_API_KEY", "").strip() or None
    BYOK_PROVIDERS["groq"]["key"] = os.environ.get("GROQ_API_KEY", "").strip() or None
    BYOK_PROVIDERS["openai"]["key"] = os.environ.get("OPENAI_API_KEY", "").strip() or None
    BYOK_PROVIDERS["gemini"]["key"] = os.environ.get("GEMINI_API_KEY", "").strip() or None


def _mask_secret(val: Optional[str]) -> str:
    if not val:
        return ""
    s = val.strip()
    if len(s) <= 10:
        return "****"
    return f"{s[:8]}...****"


def _persist_env_flag(key: str, value: str) -> None:
    """Safely updates a single non-secret flag in local and configured workspace .env files (0600)."""
    candidates = [_REPO_DIR / ".env"]
    ws_override = os.environ.get("WORKSTATION_WORKSPACE_DIR", "").strip()
    if ws_override:
        ws_env = Path(ws_override) / ".env"
        if ws_env.exists() and ws_env.resolve() != (_REPO_DIR / ".env").resolve():
            candidates.append(ws_env)
    cwd_env = Path.cwd() / ".env"
    if cwd_env.exists() and cwd_env.resolve() != (_REPO_DIR / ".env").resolve():
        candidates.append(cwd_env)
    for env_path in candidates:
        if not env_path.exists():
            continue
        lines = env_path.read_text(encoding="utf-8", errors="replace").splitlines()
        out = []
        found = False
        for line in lines:
            if line.strip().startswith(f"{key}="):
                out.append(f"{key}={value}")
                found = True
            else:
                out.append(line)
        if not found:
            out.append(f"{key}={value}")
        env_path.write_text("\n".join(out) + "\n", encoding="utf-8")
        try:
            os.chmod(env_path, 0o600)
        except Exception:
            pass
    os.environ[key] = value


def _stop_and_disable_ollama_os() -> Dict[str, Any]:
    """Stops running Ollama app/daemon processes cleanly and disables macOS LaunchAgent autostart."""
    stopped = False
    if platform.system() == "Darwin":
        uid = os.getuid()
        subprocess.run(["osascript", "-e", 'tell application "Ollama" to quit'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False, timeout=5)
        subprocess.run(["pkill", "-x", "Ollama"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
        subprocess.run(["pkill", "-f", "ollama serve"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
        subprocess.run(["launchctl", "bootout", f"gui/{uid}/com.ollama.ollama"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
        subprocess.run(["launchctl", "disable", f"gui/{uid}/com.ollama.ollama"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
        subprocess.run(["launchctl", "disable", f"user/{uid}/com.ollama.ollama"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
        stopped = True
    elif platform.system() == "Windows":
        subprocess.run(["taskkill", "/F", "/IM", "ollama.exe"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
        stopped = True
    else:
        subprocess.run(["pkill", "-f", "ollama"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
        stopped = True
    return {"os_stopped": stopped}


def _collect_system_metrics() -> Dict[str, Any]:
    """Collects lightweight live RAM, CPU load, Antigravity, and Ollama telemetry (5s cached, concurrent probes)."""
    global _STATIC_TOTAL_RAM_GB
    now = time.time()
    with _FILE_CACHE_LOCK:
        if _SYSTEM_METRICS_CACHE["data"] is not None and (now - _SYSTEM_METRICS_CACHE["ts"]) < 5.0:
            return _SYSTEM_METRICS_CACHE["data"]

    os_name = platform.system()
    cpu_cores = os.cpu_count() or 4
    total_gb = _STATIC_TOTAL_RAM_GB or 8.0
    used_gb = 0.0
    free_gb = 0.0
    swap_used_mb = 0.0
    load_1m = 0.0
    top_procs: List[Dict[str, Any]] = []
    ag_count = 0
    ag_ram_mb = 0.0
    ls_ram_mb = 0.0
    mcp_count = 0
    ollama_pids: List[int] = []
    ollama_ram_mb = 0.0

    try:
        if hasattr(os, "getloadavg"):
            load_1m = round(os.getloadavg()[0], 2)
    except Exception:
        pass

    try:
        if os_name == "Darwin":
            if _STATIC_TOTAL_RAM_GB is None:
                mem_res = subprocess.run(["sysctl", "-n", "hw.memsize"], capture_output=True, text=True, timeout=2, check=False)
                if mem_res.returncode == 0 and mem_res.stdout.strip().isdigit():
                    _STATIC_TOTAL_RAM_GB = round(int(mem_res.stdout.strip()) / (1024 ** 3), 1)
                    total_gb = _STATIC_TOTAL_RAM_GB

            def _run_cmd(cmd: List[str]) -> subprocess.CompletedProcess[str]:
                return subprocess.run(cmd, capture_output=True, text=True, timeout=2, check=False)

            with ThreadPoolExecutor(max_workers=3) as pool:
                f_vm = pool.submit(_run_cmd, ["vm_stat"])
                f_sw = pool.submit(_run_cmd, ["sysctl", "vm.swapusage"])
                f_ps = pool.submit(_run_cmd, ["ps", "-Ao", "pid,pcpu,rss,comm"])
                vm_res = f_vm.result()
                sw_res = f_sw.result()
                ps_res = f_ps.result()

            if vm_res.returncode == 0:
                page_size = 16384
                m_ps = re.search(r"page size of (\d+) bytes", vm_res.stdout)
                if m_ps:
                    page_size = int(m_ps.group(1))
                stats: Dict[str, int] = {}
                for line in vm_res.stdout.splitlines():
                    if ":" in line:
                        k, v = line.split(":", 1)
                        digits = re.sub(r"[^0-9]", "", v)
                        if digits:
                            stats[k.strip()] = int(digits)
                active_p = stats.get("Pages active", 0)
                wired_p = stats.get("Pages wired down", 0)
                comp_p = stats.get("Pages occupied by compressor", 0)
                free_p = stats.get("Pages free", 0) + stats.get("Pages inactive", 0) + stats.get("Pages speculative", 0)
                used_gb = round(((active_p + wired_p + comp_p) * page_size) / (1024 ** 3), 2)
                free_gb = round(max(0.0, total_gb - used_gb), 2) if used_gb > 0 else round((free_p * page_size) / (1024 ** 3), 2)

            if sw_res.returncode == 0:
                m_sw = re.search(r"used\s*=\s*([0-9.]+)([MG])", sw_res.stdout)
                if m_sw:
                    val = float(m_sw.group(1))
                    swap_used_mb = round(val * 1024.0 if m_sw.group(2) == "G" else val, 1)

            if ps_res.returncode == 0:
                parsed: List[Dict[str, Any]] = []
                for line in ps_res.stdout.splitlines()[1:]:
                    parts = line.strip().split(None, 3)
                    if len(parts) < 4:
                        continue
                    try:
                        pid = int(parts[0])
                        pcpu = float(parts[1])
                        rss_mb = round(int(parts[2]) / 1024.0, 1)
                        comm = parts[3]
                    except ValueError:
                        continue
                    base_name = Path(comm).name
                    low = comm.lower()
                    if "antigravity" in low:
                        ag_count += 1
                        ag_ram_mb += rss_mb
                        if "language_server" in low:
                            ls_ram_mb += rss_mb
                    if "mcp" in low or "sidecar" in low:
                        mcp_count += 1
                    if "ollama" in low and "laptop_api_server" not in low:
                        ollama_pids.append(pid)
                        ollama_ram_mb += rss_mb
                    parsed.append({"pid": pid, "name": base_name, "cpu": pcpu, "ram_mb": rss_mb})
                parsed.sort(key=lambda x: x["ram_mb"], reverse=True)
                top_procs = parsed[:8]
    except Exception:
        pass

    used_pct = round(min(100.0, (used_gb / total_gb) * 100.0), 1) if total_gb > 0 else 0.0
    status_level = "healthy" if used_pct < 72 else ("elevated" if used_pct < 86 else "pressure")

    metrics = {
        "os": os_name,
        "cpu_cores": cpu_cores,
        "load_1m": load_1m,
        "ram_total_gb": total_gb,
        "ram_used_gb": used_gb,
        "ram_free_gb": free_gb,
        "ram_used_pct": used_pct,
        "swap_used_mb": swap_used_mb,
        "memory_status": status_level,
        "ollama": {
            "enabled": is_ollama_enabled(),
            "running": len(ollama_pids) > 0,
            "pids": ollama_pids,
            "ram_mb": round(ollama_ram_mb, 1),
        },
        "antigravity": {
            "processes": ag_count,
            "total_ram_mb": round(ag_ram_mb, 1),
            "language_server_mb": round(ls_ram_mb, 1),
            "mcp_sidecars": mcp_count,
        },
        "top_processes": top_procs,
    }
    with _FILE_CACHE_LOCK:
        _SYSTEM_METRICS_CACHE["ts"] = now
        _SYSTEM_METRICS_CACHE["data"] = metrics
    return metrics


def _discover_registered_workspaces() -> List[Dict[str, Any]]:
    """Lists registered Antigravity projects + active workstation with git status summary (10s cached)."""
    now = time.time()
    with _FILE_CACHE_LOCK:
        if _WORKSPACES_CACHE["data"] is not None and (now - _WORKSPACES_CACHE["ts"]) < 10.0:
            return _WORKSPACES_CACHE["data"]

    seen_paths: Dict[str, Path] = {}
    ws_override = os.environ.get("WORKSTATION_WORKSPACE_DIR", "").strip()
    if ws_override and Path(ws_override).exists():
        p_ov = Path(ws_override)
        seen_paths[str(p_ov.resolve())] = p_ov
    seen_paths[str(_REPO_DIR.resolve())] = _REPO_DIR

    projects_dir = Path.home() / ".gemini" / "config" / "projects"
    if projects_dir.exists():
        for jf in sorted(projects_dir.glob("*.json")):
            try:
                data = json.loads(jf.read_text(encoding="utf-8"))
                resources = data.get("projectResources", {}).get("resources", [])
                for res in resources:
                    if not isinstance(res, dict):
                        continue
                    for key in ("gitFolder", "folderUri"):
                        val = res.get(key)
                        uri = val.get("folderUri", "") if isinstance(val, dict) else (val if isinstance(val, str) else "")
                        if uri.startswith("file:///"):
                            parsed = urllib.parse.unquote(uri[7:])
                            if os.name == "nt" and ":" in parsed and parsed.startswith("/"):
                                parsed = parsed[1:]
                            p = Path(parsed)
                            if p.exists() and p.is_dir():
                                seen_paths[str(p.resolve())] = p
            except Exception:
                continue

    def _inspect_ws(p: Path) -> Dict[str, Any]:
        branch = ""
        dirty = 0
        is_git = (p / ".git").exists()
        if is_git:
            try:
                b_res = subprocess.run(
                    ["git", "rev-parse", "--abbrev-ref", "HEAD"],
                    cwd=str(p),
                    capture_output=True,
                    text=True,
                    timeout=1.5,
                    check=False,
                )
                if b_res.returncode == 0:
                    branch = b_res.stdout.strip()
                s_res = subprocess.run(
                    ["git", "status", "--porcelain"],
                    cwd=str(p),
                    capture_output=True,
                    text=True,
                    timeout=1.5,
                    check=False,
                )
                if s_res.returncode == 0:
                    dirty = sum(1 for ln in s_res.stdout.splitlines() if ln.strip())
            except Exception:
                pass
        return {
            "name": p.name,
            "path": str(p),
            "is_git": is_git,
            "git_branch": branch,
            "dirty_count": dirty,
            "has_graphify": (p / "graphify-out" / "graph.json").exists(),
        }

    items: List[Dict[str, Any]] = []
    paths_list = list(seen_paths.values())[:20]
    with ThreadPoolExecutor(max_workers=4) as pool:
        futs = [pool.submit(_inspect_ws, p) for p in paths_list]
        for fut in as_completed(futs):
            try:
                items.append(fut.result())
            except Exception:
                pass
    items.sort(key=lambda x: (0 if x["name"] == "Agent workspace" else 1, x["name"].lower()))

    with _FILE_CACHE_LOCK:
        _WORKSPACES_CACHE["ts"] = now
        _WORKSPACES_CACHE["data"] = items
    return items


@app.get("/")
def root(req: Request):
    accept = req.headers.get("accept", "")
    if "text/html" in accept:
        return dashboard()
    return {
        "status": "online",
        "version": app.version,
        "description": "Antigravity Autonomous Workstation Unified AI Gateway & Control Center",
        "ollama_enabled": is_ollama_enabled(),
        "endpoints": [
            "/dashboard", "/health", "/v1/models", "/v1/chat/completions",
            "/v1/usage", "/v1/system/metrics", "/v1/providers/test", "/v1/workspaces",
            "/v1/tools/catalog", "/v1/tools/updates", "/v1/tools/update",
            "/v1/skills/index", "/v1/skills/read", "/v1/skills/route", "/v1/skills/sync-local",
            "/v1/search/status", "/v1/search/multi", "/v1/search/verify",
        ],
    }


@app.get("/status", response_class=HTMLResponse)
@app.get("/dashboard", response_class=HTMLResponse)
def dashboard():
    """Serves the mtime-cached Workstation Command Center UI from dashboard_ui.html."""
    ui_path = _REPO_DIR / "dashboard_ui.html"
    if not ui_path.exists():
        return HTMLResponse(
            content="<h1>Antigravity Workstation Gateway Online</h1><p>dashboard_ui.html not found next to laptop_api_server.py.</p>",
            status_code=200,
        )
    st = ui_path.stat()
    sig = (st.st_mtime_ns, st.st_size)
    with _FILE_CACHE_LOCK:
        if _DASHBOARD_HTML_CACHE["sig"] == sig and _DASHBOARD_HTML_CACHE["html"]:
            return HTMLResponse(content=_DASHBOARD_HTML_CACHE["html"])
    content = ui_path.read_text(encoding="utf-8", errors="replace")
    with _FILE_CACHE_LOCK:
        _DASHBOARD_HTML_CACHE["sig"] = sig
        _DASHBOARD_HTML_CACHE["html"] = content
    return HTMLResponse(content=content)


def _get_search_engines_status() -> Dict[str, bool]:
    """Returns 60s-cached search engine availability flags so /health stays <3ms."""
    now = time.time()
    with _FILE_CACHE_LOCK:
        if _SEARCH_ENGINES_CACHE["data"] is not None and (now - _SEARCH_ENGINES_CACHE["ts"]) < 60.0:
            return _SEARCH_ENGINES_CACHE["data"]
    try:
        if str(TOOLS_DIR) not in sys.path:
            sys.path.insert(0, str(TOOLS_DIR))
        import multi_search
        status = multi_search.load_search_credentials()
    except Exception:
        status = {
            "exa": bool(os.environ.get("EXA_API_KEY")),
            "tavily": bool(os.environ.get("TAVILY_API_KEY")),
            "serper": bool(os.environ.get("SERPER_API_KEY")),
            "perplexity": bool(os.environ.get("PERPLEXITY_API_KEY")),
        }
    with _FILE_CACHE_LOCK:
        _SEARCH_ENGINES_CACHE["ts"] = now
        _SEARCH_ENGINES_CACHE["data"] = status
    return status


@app.get("/health")
def health():
    ollama_on = is_ollama_enabled()
    active_count = sum(1 for info in MODEL_MAP.values() if ollama_on or info["provider"] != "ollama")
    return {
        "status": "healthy",
        "version": app.version,
        "ollama_enabled": ollama_on,
        "providers": {
            "bedrock": bedrock is not None,
            "openrouter": bool(os.environ.get("OPENROUTER_API_KEY")),
            "nvidia": bool(os.environ.get("NVIDIA_API_KEY")),
            "deepseek": bool(os.environ.get("DEEPSEEK_API_KEY")),
            "groq": bool(os.environ.get("GROQ_API_KEY")),
            "openai": bool(os.environ.get("OPENAI_API_KEY")),
            "gemini": bool(os.environ.get("GEMINI_API_KEY")),
            "ollama": ollama_on,
        },
        "search_engines": _get_search_engines_status(),
        "provider_cooldowns": _active_cooldowns_snapshot(),
        "active_models": active_count,
    }


@app.get("/v1/system/metrics")
def system_metrics_endpoint():
    return _collect_system_metrics()


@app.post("/v1/system/ollama")
def toggle_ollama_endpoint(req: OllamaToggleRequest):
    """Enables or disables local Ollama models across the gateway and stops Ollama on the host OS."""
    val = "true" if req.enabled else "false"
    _persist_env_flag("OLLAMA_ENABLED", val)
    os_action: Dict[str, Any] = {}
    if not req.enabled:
        os_action = _stop_and_disable_ollama_os()
    reload_runtime_credentials()
    return {
        "status": "ok",
        "ollama_enabled": is_ollama_enabled(),
        "message": (
            "Local Ollama enabled in gateway (.env updated)."
            if req.enabled
            else "Local Ollama disabled & stopped. Tier 1 now routes to $0 Cloud NVIDIA NIM (0 MB local RAM)."
        ),
        "os_action": os_action,
        "metrics": _collect_system_metrics(),
    }


@app.post("/v1/system/cleanup")
def system_cleanup_endpoint():
    """Cleans stale AppleDouble ._* files from APFS runtime and clears hook dedup caches."""
    cleaned_files = 0
    central_repo = Path.home() / ".agent-workstation" / "repo"
    if central_repo.exists():
        for p in central_repo.rglob("._*"):
            try:
                if p.is_file() or p.is_symlink():
                    p.unlink()
                    cleaned_files += 1
            except Exception:
                pass
    dedup_file = STATS_DIR / "route_dedup.json"
    if dedup_file.exists():
        try:
            dedup_file.unlink()
        except Exception:
            pass
    with _FILE_CACHE_LOCK:
        _FILE_JSON_CACHE.clear()
        _CATALOG_CACHE["ts"] = 0.0
        _SYSTEM_METRICS_CACHE["ts"] = 0.0
        _WORKSPACES_CACHE["ts"] = 0.0
        _SEARCH_ENGINES_CACHE["ts"] = 0.0
        _SEARCH_ENGINES_CACHE["data"] = None
    return {
        "status": "ok",
        "cleaned_appledouble_files": cleaned_files,
        "message": f"Cleaned {cleaned_files} AppleDouble file(s) and refreshed gateway caches.",
    }


@app.post("/v1/providers/test")
async def test_providers_endpoint():
    """Concurrently pings each configured cloud provider with a lightweight check to verify health & billing."""
    results: Dict[str, Dict[str, Any]] = {}

    def _probe_provider(prov: str) -> Tuple[str, Dict[str, Any]]:
        if prov == "ollama":
            if not is_ollama_enabled():
                return prov, {"configured": False, "status": "disabled", "latency_ms": 0, "detail": "Disabled (0 MB local RAM)"}
            t0 = time.perf_counter()
            try:
                with urllib.request.urlopen(f"{OLLAMA_URL}/api/tags", timeout=2.0) as r:
                    return prov, {"configured": True, "status": "ok" if r.status == 200 else "error", "latency_ms": round((time.perf_counter() - t0) * 1000), "detail": "Local Ollama online"}
            except Exception as exc:
                return prov, {"configured": True, "status": "offline", "latency_ms": round((time.perf_counter() - t0) * 1000), "detail": str(exc)[:140]}

        if prov == "bedrock":
            if bedrock is None:
                return prov, {"configured": False, "status": "unconfigured", "latency_ms": 0, "detail": "No AWS credentials"}
            t0 = time.perf_counter()
            last_err = ""
            for probe_model in ("us.anthropic.claude-haiku-4-5-20251001-v1:0", "us.anthropic.claude-sonnet-4-6", "us.amazon.nova-lite-v1:0"):
                try:
                    bedrock.converse(
                        modelId=probe_model,
                        messages=[{"role": "user", "content": [{"text": "Reply OK"}]}],
                        inferenceConfig={"maxTokens": 8, "temperature": 0.0},
                    )
                    lat = round((time.perf_counter() - t0) * 1000)
                    with _FILE_CACHE_LOCK:
                        _PROVIDER_COOLDOWNS.pop("bedrock", None)
                    return prov, {"configured": True, "status": "ok", "latency_ms": lat, "detail": f"AWS Bedrock ({aws_profile or 'default'}) verified ({probe_model})"}
                except Exception as exc:
                    last_err = str(exc)
                    continue
            lat = round((time.perf_counter() - t0) * 1000)
            return prov, {"configured": True, "status": "error", "latency_ms": lat, "detail": last_err[:160]}

        cfg = BYOK_PROVIDERS.get(prov)
        if not cfg or not cfg.get("key"):
            return prov, {"configured": False, "status": "unconfigured", "latency_ms": 0, "detail": "API key not set"}

        test_models = {
            "nvidia": "nvidia/nemotron-3.5-bolt-e4b",
            "gemini": "gemini-3.8-flash",
            "openrouter": "meta-llama/llama-3.1-8b-instruct",
            "deepseek": "deepseek-chat",
            "groq": "llama-3.1-8b-instant",
            "openai": "gpt-4o-mini",
        }
        payload = {
            "model": test_models.get(prov, next(iter(cfg["models"].values()))),
            "messages": [{"role": "user", "content": "Reply OK"}],
            "max_tokens": 8,
            "temperature": 0.0,
        }
        t0 = time.perf_counter()
        try:
            call_openai_compatible(cfg["url"], cfg["key"], payload, cfg.get("headers"), timeout=12)
            lat = round((time.perf_counter() - t0) * 1000)
            with _FILE_CACHE_LOCK:
                _PROVIDER_COOLDOWNS.pop(prov, None)
            return prov, {"configured": True, "status": "ok", "latency_ms": lat, "detail": f"Verified ({payload['model']})"}
        except urllib.error.HTTPError as he:
            lat = round((time.perf_counter() - t0) * 1000)
            detail = f"HTTP {he.code}: {he.reason}"
            if he.code == 402:
                detail = "HTTP 402 Payment Required — billing/quota limit reached (auto-skipped)"
            elif he.code in (401, 403):
                detail = f"HTTP {he.code} Auth/Permission error — check API key"
            if he.code in (401, 402, 403):
                _mark_provider_cooldown(prov, detail, he.code)
            return prov, {"configured": True, "status": "error", "http_status": he.code, "latency_ms": lat, "detail": detail}
        except Exception as exc:
            lat = round((time.perf_counter() - t0) * 1000)
            return prov, {"configured": True, "status": "error", "latency_ms": lat, "detail": str(exc)[:160]}

    provs = ["nvidia", "bedrock", "gemini", "openrouter", "deepseek", "groq", "openai", "ollama"]
    loop = asyncio.get_running_loop()
    tasks = [loop.run_in_executor(None, _probe_provider, p) for p in provs]
    for prov, res in await asyncio.gather(*tasks):
        results[prov] = res
    return {"status": "ok", "tested_at": time.strftime("%H:%M:%S"), "providers": results}


@app.get("/v1/workspaces")
def list_workspaces_endpoint():
    return {"workspaces": _discover_registered_workspaces()}


@app.post("/v1/ops/run")
async def run_workspace_op_endpoint(req: WorkspaceOpRequest):
    """Runs safe allowlisted operations (git_status, verify_ast, scan_secrets, sync_graph) on a known workspace."""
    allowed_paths = {str(Path(w["path"]).resolve()) for w in _discover_registered_workspaces()}
    try:
        target = Path(req.workspace_path).resolve()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid workspace path.")
    if str(target) not in allowed_paths or not target.exists():
        raise HTTPException(status_code=403, detail="Workspace path is not a registered workspace.")

    action = req.action.strip().lower()
    t0 = time.perf_counter()

    def _exec() -> Tuple[int, str]:
        if action == "git_status":
            r = subprocess.run(["git", "status", "-sb"], cwd=str(target), capture_output=True, text=True, timeout=10, check=False)
            return r.returncode, (r.stdout + r.stderr).strip() or "Clean working tree."
        if action == "verify_ast":
            if str(_REPO_DIR) not in sys.path:
                sys.path.insert(0, str(_REPO_DIR))
            import io
            import contextlib
            import orchestrate
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                ok, files = orchestrate.verify_changes(str(target))
            return (0 if ok else 1), buf.getvalue().strip() or f"Checked {len(files)} file(s)."
        if action == "scan_secrets":
            gg = shutil.which("ggshield") or str(Path.home() / ".local" / "bin" / "ggshield")
            if not Path(gg).exists():
                return 1, "ggshield binary not found in PATH."
            ls_r = subprocess.run(["git", "status", "--porcelain"], cwd=str(target), capture_output=True, text=True, timeout=8, check=False)
            files = [ln[3:].strip() for ln in ls_r.stdout.splitlines() if ln.strip() and (target / ln[3:].strip()).is_file()]
            if not files:
                return 0, "[PASSED] No modified files to scan. Working tree clean."
            r = subprocess.run([gg, "secret", "scan", "path", "--yes"] + files[:40], cwd=str(target), capture_output=True, text=True, timeout=45, check=False)
            return r.returncode, (r.stdout + r.stderr).strip()
        if action == "sync_graph":
            if not (target / "graphify-out" / "graph.json").exists():
                return 1, "Skipped: workspace does not have graphify-out/graph.json (isolation policy preserved)."
            r = subprocess.run([sys.executable, "-m", "graphify", "update", "."], cwd=str(target), capture_output=True, text=True, timeout=60, check=False)
            return r.returncode, (r.stdout + r.stderr).strip()
        return 1, f"Unsupported action: {action}"

    code, output = await asyncio.to_thread(_exec)
    return {
        "status": "ok" if code == 0 else "warning",
        "exit_code": code,
        "action": action,
        "workspace": target.name,
        "duration_ms": round((time.perf_counter() - t0) * 1000),
        "output": output[:8000],
    }


@app.get("/v1/config/status")
def get_config_status():
    """Returns masked status of configured local credentials (never returns raw secret keys)."""
    load_local_env(override=False)
    search_engines = _get_search_engines_status()
    return {
        "aws_profile": os.environ.get("AWS_PROFILE", ""),
        "aws_region": os.environ.get("AWS_DEFAULT_REGION", "us-east-1"),
        "bedrock_active": bedrock is not None,
        "nvidia": _mask_secret(os.environ.get("NVIDIA_API_KEY")),
        "openrouter": _mask_secret(os.environ.get("OPENROUTER_API_KEY")),
        "deepseek": _mask_secret(os.environ.get("DEEPSEEK_API_KEY")),
        "groq": _mask_secret(os.environ.get("GROQ_API_KEY")),
        "openai": _mask_secret(os.environ.get("OPENAI_API_KEY")),
        "gemini": _mask_secret(os.environ.get("GEMINI_API_KEY")),
        "exa": _mask_secret(os.environ.get("EXA_API_KEY")),
        "tavily": _mask_secret(os.environ.get("TAVILY_API_KEY")),
        "serper": _mask_secret(os.environ.get("SERPER_API_KEY")),
        "perplexity": _mask_secret(os.environ.get("PERPLEXITY_API_KEY")),
        "search_engines": search_engines,
        "gcp_project": os.environ.get("GCP_PROJECT", ""),
        "ollama_enabled": is_ollama_enabled(),
    }


@app.post("/v1/config/keys")
def update_config_keys(req: ApiKeysUpdateRequest):
    """Updates personal API keys in local git-ignored .env and hot-reloads providers in memory."""
    env_path = _REPO_DIR / ".env"
    existing: Dict[str, str] = {}
    if env_path.exists():
        for line in env_path.read_text(encoding="utf-8", errors="replace").splitlines():
            s = line.strip()
            if s and not s.startswith("#") and "=" in s:
                k, v = s.split("=", 1)
                existing[k.strip()] = v.strip().strip("\"'")

    def _clean(val: Optional[str], key_name: str) -> str:
        if val is not None and val.strip():
            return val.strip().replace("\\_", "_").strip("\"'")
        return existing.get(key_name, os.environ.get(key_name, ""))

    aws_prof = _clean(req.aws_profile, "AWS_PROFILE")
    aws_reg = _clean(req.aws_region, "AWS_DEFAULT_REGION") or "us-east-1"
    or_key = _clean(req.openrouter_api_key, "OPENROUTER_API_KEY")
    nv_key = _clean(req.nvidia_api_key, "NVIDIA_API_KEY")
    ds_key = _clean(req.deepseek_api_key, "DEEPSEEK_API_KEY")
    gq_key = _clean(req.groq_api_key, "GROQ_API_KEY")
    oa_key = _clean(req.openai_api_key, "OPENAI_API_KEY")
    gem_key = _clean(req.gemini_api_key, "GEMINI_API_KEY")
    exa_key = _clean(req.exa_api_key, "EXA_API_KEY")
    tav_key = _clean(req.tavily_api_key, "TAVILY_API_KEY")
    srp_key = _clean(req.serper_api_key, "SERPER_API_KEY")
    pplx_key = _clean(req.perplexity_api_key, "PERPLEXITY_API_KEY")
    gcp_proj = _clean(req.gcp_project, "GCP_PROJECT")
    ollama_en = (
        ("true" if req.ollama_enabled else "false")
        if req.ollama_enabled is not None
        else existing.get("OLLAMA_ENABLED", "false")
    )

    lines = [
        "# Antigravity Autonomous Workstation — Local Environment Configuration",
        "# WARNING: This file is git-ignored. Never commit secrets to version control.",
        "",
        f"AWS_PROFILE={aws_prof}",
        f"AWS_DEFAULT_REGION={aws_reg}",
        "",
        f"OPENROUTER_API_KEY={or_key}",
        f"NVIDIA_API_KEY={nv_key}",
        f"DEEPSEEK_API_KEY={ds_key}",
        f"GROQ_API_KEY={gq_key}",
        f"OPENAI_API_KEY={oa_key}",
        f"GEMINI_API_KEY={gem_key}",
        f"GCP_PROJECT={gcp_proj}",
        "",
        f"EXA_API_KEY={exa_key}",
        f"TAVILY_API_KEY={tav_key}",
        f"SERPER_API_KEY={srp_key}",
        f"PERPLEXITY_API_KEY={pplx_key}",
        "",
        f"OLLAMA_ENABLED={ollama_en}",
        f"OLLAMA_HOST={existing.get('OLLAMA_HOST', 'http://127.0.0.1:11434')}",
    ]
    env_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    try:
        os.chmod(env_path, 0o600)
    except Exception:
        pass

    reload_runtime_credentials()
    auto_cfg_res: Dict[str, Any] = {}
    try:
        if auto_configurator:
            auto_cfg_res = auto_configurator.run_full_auto_configuration(force=True)
    except Exception as e:
        auto_cfg_res = {"error": str(e)}

    return {
        "status": "ok",
        "message": "Saved to local .env (0600 permissions), hot-reloaded active providers & search engines, and cleared circuit breakers.",
        "providers": health()["providers"],
        "search_engines": _get_search_engines_status(),
        "agents": auto_cfg_res,
    }


@app.get("/v1/search/status")
def search_status_endpoint():
    """Returns configured status of Exa, Tavily, Serper, and Perplexity search engines (no raw secrets)."""
    return {"status": "ok", "configured_engines": _get_search_engines_status()}


@app.post("/v1/search/multi")
async def multi_search_endpoint(req: MultiSearchRequest):
    """Runs parallel multi-engine consensus search across Exa + Tavily + Serper."""
    q = (req.query or "").strip()
    if not q:
        raise HTTPException(status_code=400, detail="Missing search query.")
    if str(TOOLS_DIR) not in sys.path:
        sys.path.insert(0, str(TOOLS_DIR))
    import multi_search

    days_window = req.days if (req.days is not None and req.days > 0) else None
    mode = req.mode if req.mode in ("news", "general") else "news"
    result = await asyncio.to_thread(
        multi_search.multi_search_consensus,
        q,
        req.objective or "",
        days_window,
        mode,
        bool(req.official_only),
        12,
    )
    return {"status": "ok", **result}


@app.post("/v1/search/verify")
async def fact_check_endpoint(req: FactCheckRequest):
    """Runs Gate 0b multi-engine claim & GitHub repo verification across >= 2 independent primary domains."""
    claim = (req.claim or "").strip()
    if not claim:
        raise HTTPException(status_code=400, detail="Missing claim to verify.")
    if str(TOOLS_DIR) not in sys.path:
        sys.path.insert(0, str(TOOLS_DIR))
    import multi_search

    days_window = req.days if (req.days is not None and req.days > 0) else None
    result = await asyncio.to_thread(multi_search.fact_check_claim, claim, days_window)
    return {"status": "ok", **result}


@app.post("/v1/config/aws-auto")
def auto_configure_aws_endpoint():
    """Auto-detects local ~/.aws login, creates a dedicated workstation IAM profile if needed, and hot-reloads Bedrock."""
    try:
        if str(TOOLS_DIR) not in sys.path:
            sys.path.insert(0, str(TOOLS_DIR))
        import setup_wizard
        prof, reg = setup_wizard.auto_detect_and_configure_aws(tty_stream=None, non_interactive=True)
        if not prof:
            return {"status": "warning", "message": "No local ~/.aws/credentials found. Run `aws configure` first or enter an API key below."}
        update_config_keys(ApiKeysUpdateRequest(aws_profile=prof, aws_region=reg))
        if auto_configurator:
            auto_configurator.run_full_auto_configuration(force=True)
        return {
            "status": "ok",
            "message": f"Activated AWS Bedrock profile [{prof}] ({reg}) and hot-reloaded gateway.",
            "aws_profile": prof,
        }
    except Exception as exc:
        return {"status": "error", "message": str(exc)}


@app.get("/v1/usage")
def get_usage():
    return _read_json_cached(
        STATS_FILE,
        {"totals": {"requests": 0, "prompt_tokens": 0, "completion_tokens": 0, "estimated_usd": 0.0}, "by_model": {}},
    )


@app.post("/v1/usage/reset")
def reset_usage_endpoint():
    empty = {
        "totals": {"requests": 0, "prompt_tokens": 0, "completion_tokens": 0, "estimated_usd": 0.0},
        "by_model": {},
        "last_updated": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    STATS_FILE.write_text(json.dumps(empty, indent=2), encoding="utf-8")
    _invalidate_json_cache(STATS_FILE)
    return {"status": "ok", "usage": empty}


@app.get("/v1/postmortems")
def get_postmortems():
    pm_file = STATS_DIR / "postmortems.json"
    items = _read_json_cached(pm_file, [])
    return {"postmortems": items if isinstance(items, list) else []}


@app.get("/v1/graph")
def get_graph_summary():
    graph_path = _REPO_DIR / "graphify-out" / "graph.json"
    if not graph_path.exists():
        graph_path = Path.cwd() / "graphify-out" / "graph.json"
    if not graph_path.exists():
        return {"status": "missing", "nodes": 0, "edges": 0, "communities": 0}
    try:
        st = graph_path.stat()
        cache_key = f"graph_summary:{graph_path}"
        sig = (st.st_mtime_ns, st.st_size)
        with _FILE_CACHE_LOCK:
            cached = _FILE_JSON_CACHE.get(cache_key)
            if cached and cached[0] == sig:
                return cached[1]
        g = _read_json_cached(graph_path, {})
        nodes = len(g.get("nodes", []))
        edges = len(g.get("links", g.get("edges", [])))
        communities = len({n.get("community") for n in g.get("nodes", []) if n.get("community") is not None})
        summary = {"status": "synced", "nodes": nodes, "edges": edges, "communities": communities}
        with _FILE_CACHE_LOCK:
            _FILE_JSON_CACHE[cache_key] = (sig, summary)
        return summary
    except Exception as e:
        return {"status": "error", "detail": str(e)}


@app.get("/graphify", response_class=HTMLResponse)
def open_graphify_file():
    html_file = _REPO_DIR / "graphify-out" / "graph.html"
    if not html_file.exists():
        html_file = Path.cwd() / "graphify-out" / "graph.html"
    if html_file.exists():
        return HTMLResponse(content=html_file.read_text(encoding="utf-8", errors="replace"))
    return open_graphify_report()


@app.get("/graphify/report", response_class=HTMLResponse)
def open_graphify_report():
    report_file = _REPO_DIR / "graphify-out" / "GRAPH_REPORT.md"
    if not report_file.exists():
        report_file = Path.cwd() / "graphify-out" / "GRAPH_REPORT.md"
    raw_md = report_file.read_text(encoding="utf-8", errors="replace") if report_file.exists() else "# Graphify AST Report\nRun `python -m graphify update .` to build the knowledge graph."
    escaped = html_lib.escape(raw_md)
    page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8"><title>Graphify AST Architecture Report</title>
<style>
  body {{ background: #090c12; color: #f1f5f9; font-family: -apple-system, BlinkMacSystemFont, 'Inter', sans-serif; margin: 0; padding: 28px; }}
  .bar {{ max-width: 1100px; margin: 0 auto 18px; display: flex; justify-content: space-between; align-items: center; background: #111622; border: 1px solid rgba(148,163,184,0.18); padding: 14px 20px; border-radius: 12px; }}
  a.btn {{ background: #6366f1; color: #fff; text-decoration: none; padding: 8px 14px; border-radius: 8px; font-weight: 600; font-size: 0.85rem; }}
  pre {{ max-width: 1100px; margin: 0 auto; background: #111622; border: 1px solid rgba(148,163,184,0.18); padding: 24px; border-radius: 12px; white-space: pre-wrap; font-family: ui-monospace, 'SF Mono', monospace; font-size: 0.84rem; line-height: 1.6; color: #cbd5e1; }}
</style></head>
<body>
  <div class="bar">
    <div><strong>Graphify AST Architecture Report</strong> <span style="color:#94a3b8;font-size:0.82rem;">(graphify-out/GRAPH_REPORT.md)</span></div>
    <div style="display:flex;gap:10px;">
      <a class="btn" href="/graphify">Open Interactive Graph.html &rarr;</a>
      <a class="btn" style="background:#1e293b;" href="/dashboard">&larr; Back to Dashboard</a>
    </div>
  </div>
  <pre>{escaped}</pre>
</body></html>"""
    return HTMLResponse(content=page)


@app.get("/v1/graphify/query")
def query_graphify_ast(q: str = ""):
    if not q.strip():
        return {"status": "ok", "output": "Enter a symbol, function, or concept to query graphify-out/graph.json."}
    try:
        res = subprocess.run(
            [sys.executable, "-m", "graphify", "query", q.strip(), "--budget", "800"],
            cwd=str(_REPO_DIR),
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        out = (res.stdout or res.stderr or "").strip()
        return {"status": "ok", "query": q, "output": out or "No matching AST nodes found."}
    except Exception as e:
        return {"status": "error", "output": str(e)}


@app.get("/v1/hardware")
def get_hardware_endpoint():
    try:
        hw_cache = STATS_DIR / "hardware_profile.json"
        hw = _read_json_cached(hw_cache, None)
        if not hw:
            if str(TOOLS_DIR) not in sys.path:
                sys.path.insert(0, str(TOOLS_DIR))
            import setup_wizard
            hw = setup_wizard.detect_hardware_profile()
        out = dict(hw)
        out["ollama_enabled"] = is_ollama_enabled()
        if not out["ollama_enabled"]:
            out["active_tier1_engine"] = "NVIDIA NIM Bolt ($0 Cloud • 0 MB Local RAM)"
        else:
            out["active_tier1_engine"] = f"Ollama Local ({out.get('primary_local_model', 'llama3.2:1b')})"
        return out
    except Exception as e:
        return {"os": platform.system(), "ollama_enabled": is_ollama_enabled(), "detail": str(e)}


@app.get("/v1/last-route")
def get_last_route_endpoint():
    route_file = STATS_DIR / "last_route.json"
    return _read_json_cached(
        route_file,
        {"tier": "auto", "matched_repos": [], "prompt_preview": "Waiting for next prompt..."},
    )


def get_tools_catalog_summary() -> Dict[str, Any]:
    """Returns 60s-cached inventory of all curated repositories, bundled first-party skills, and indexed SKILL.md runbooks."""
    now = time.time()
    with _FILE_CACHE_LOCK:
        if _CATALOG_CACHE["data"] is not None and (now - _CATALOG_CACHE["ts"]) < 60.0:
            return _CATALOG_CACHE["data"]

    items: List[Dict[str, Any]] = []
    bundled_items: List[Dict[str, Any]] = []
    ready_count = 0
    indexed_skills = 0
    try:
        if str(TOOLS_DIR) not in sys.path:
            sys.path.insert(0, str(TOOLS_DIR))
        import manage_tools
        import skill_router

        idx = skill_router.build_or_load_skill_index()
        indexed_skills = len(idx)
        skill_counts: Dict[str, int] = {}
        bundled_desc_map: Dict[str, str] = {}
        for entry in idx:
            rname = entry.get("repo", "")
            rel_p = str(entry.get("rel_path", ""))
            if rel_p.startswith("../skills/"):
                bundled_desc_map[rname] = entry.get("description", "")
            else:
                skill_counts[rname] = skill_counts.get(rname, 0) + 1

        for name, url in manage_tools.CURATED_REPOS:
            repo_dir = manage_tools.TOOLS_DIR / name
            is_ready = repo_dir.exists() and any(repo_dir.iterdir())
            if is_ready:
                ready_count += 1
            items.append({
                "name": name,
                "url": url,
                "ready": is_ready,
                "skills": skill_counts.get(name, 1 if is_ready else 0),
                "description": manage_tools.REPO_SKILL_DESCRIPTIONS.get(name, ""),
            })

        bundled_dir = _REPO_DIR / "skills"
        if bundled_dir.exists():
            for sdir in sorted(bundled_dir.iterdir()):
                if not sdir.is_dir() or sdir.name.startswith((".", "_")):
                    continue
                if (sdir / "SKILL.md").exists():
                    bundled_items.append({
                        "name": sdir.name,
                        "rel_path": f"../skills/{sdir.name}/SKILL.md",
                        "display_path": f"skills/{sdir.name}/SKILL.md",
                        "description": bundled_desc_map.get(sdir.name, ""),
                    })
    except Exception as exc:
        return {
            "repo_count": len(items),
            "ready_repos": ready_count,
            "bundled_skills_count": len(bundled_items),
            "indexed_skills": indexed_skills,
            "items": items,
            "bundled_items": bundled_items,
            "error": str(exc),
        }

    result = {
        "repo_count": len(items),
        "ready_repos": ready_count,
        "bundled_skills_count": len(bundled_items),
        "indexed_skills": indexed_skills,
        "items": items,
        "bundled_items": bundled_items,
    }
    with _FILE_CACHE_LOCK:
        _CATALOG_CACHE["ts"] = now
        _CATALOG_CACHE["data"] = result
    return result


@app.get("/v1/tools/catalog")
def tools_catalog_endpoint():
    return get_tools_catalog_summary()


@app.get("/v1/tools/updates")
async def tools_check_updates_endpoint():
    """Fast parallel check of upstream updates across all 107 curated repositories."""
    try:
        if str(TOOLS_DIR) not in sys.path:
            sys.path.insert(0, str(TOOLS_DIR))
        import manage_tools
        return await asyncio.to_thread(manage_tools.check_updates_all_repositories)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Repo update check failed: {exc}")


@app.post("/v1/tools/update")
async def tools_apply_updates_endpoint():
    """Repairs missing .git dirs, fast-forwards clean outdated repos, re-registers skills, and rebuilds index."""
    try:
        if str(TOOLS_DIR) not in sys.path:
            sys.path.insert(0, str(TOOLS_DIR))
        import manage_tools
        summary = await asyncio.to_thread(manage_tools.fetch_all_repositories, None, 6, True)
        with _FILE_CACHE_LOCK:
            _CATALOG_CACHE["ts"] = 0.0
            _CATALOG_CACHE["data"] = None
        msg = (
            f"Updated {summary['updated']}, recloned {summary['recloned']}, "
            f"up-to-date {summary['up_to_date']}, notes/errors {summary['errors']} "
            f"({summary['indexed_skills']} indexed skills)."
        )
        return {"status": "ok", "message": msg, **summary}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Repo update failed: {exc}")


@app.get("/v1/telemetry/snapshot")
def telemetry_snapshot_endpoint():
    """Unified single-request snapshot for the Command Center dashboard."""
    return {
        "health": health(),
        "system": _collect_system_metrics(),
        "usage": get_usage(),
        "graph": get_graph_summary(),
        "hardware": get_hardware_endpoint(),
        "last_route": get_last_route_endpoint(),
        "postmortems": get_postmortems(),
        "catalog": get_tools_catalog_summary(),
    }


@app.get("/v1/skills/route")
def route_skills_endpoint(q: str = ""):
    try:
        if str(TOOLS_DIR) not in sys.path:
            sys.path.insert(0, str(TOOLS_DIR))
        import skill_router
        if not q.strip():
            idx = skill_router.build_or_load_skill_index()
            cat = get_tools_catalog_summary()
            return {"status": "ready", "indexed_skills": len(idx), "repositories": cat.get("repo_count", 107)}
        res = skill_router.auto_route_domain_tools(q)
        # Also include smart tier/model classification for transparent UI preview
        try:
            if str(_REPO_DIR) not in sys.path:
                sys.path.insert(0, str(_REPO_DIR))
            import orchestrate
            res["model_telemetry"] = orchestrate.resolve_smart_model_telemetry(q, "auto")
        except Exception:
            pass
        return res
    except Exception as e:
        return {"status": "error", "detail": str(e)}


@app.get("/v1/skills/index")
def list_skills_index_endpoint(q: str = "", source: str = "all", category: str = "all", limit: int = 120):
    """Returns searchable, category-sorted indexed skills with bundled/repo source tagging."""
    try:
        if str(TOOLS_DIR) not in sys.path:
            sys.path.insert(0, str(TOOLS_DIR))
        import skill_router
        idx = skill_router.build_or_load_skill_index()
        source_norm = source.strip().lower()
        cat_norm = category.strip().lower()
        query = q.strip().lower()

        bundled_total = 0
        repo_total = 0
        category_counts: Dict[str, int] = {}
        enriched: List[Dict[str, str]] = []
        for it in idx:
            rel_p = str(it.get("rel_path", "")).replace("\\", "/")
            is_bundled = rel_p.startswith("../skills/") or rel_p.startswith("skills/")
            src_tag = "bundled" if is_bundled else "repo"
            if is_bundled:
                bundled_total += 1
                display_path = rel_p[3:] if rel_p.startswith("../skills/") else rel_p
            else:
                repo_total += 1
                display_path = f"tools/{rel_p}"

            item_cat = it.get("category") or skill_router.classify_skill_category(
                it.get("name", ""), it.get("repo", ""), rel_p, it.get("description", "")
            )
            category_counts[item_cat] = category_counts.get(item_cat, 0) + 1

            if source_norm in ("bundled", "repo") and src_tag != source_norm:
                continue
            if cat_norm and cat_norm != "all" and item_cat != cat_norm:
                continue
            if query:
                if not (
                    query in it.get("name", "").lower()
                    or query in it.get("repo", "").lower()
                    or query in it.get("description", "").lower()
                    or query in display_path.lower()
                    or query in item_cat
                ):
                    continue
            enriched.append({
                "name": it.get("name", ""),
                "repo": it.get("repo", ""),
                "source": src_tag,
                "category": item_cat,
                "rel_path": rel_p,
                "display_path": display_path,
                "description": it.get("description", ""),
            })

        # Sort cleanly by category & bundled priority when browsing unfiltered
        if not query:
            if cat_norm and cat_norm != "all":
                enriched.sort(key=lambda x: (x["category"], 0 if x["source"] == "bundled" else 1, x["name"].lower()))
            else:
                enriched.sort(key=lambda x: (0 if x["source"] == "bundled" else 1, x["category"], x["name"].lower()))

        categories_meta = [
            {"id": c["id"], "label": c["label"], "count": category_counts.get(c["id"], 0)}
            for c in skill_router.CANONICAL_CATEGORIES
            if category_counts.get(c["id"], 0) > 0
        ]
        capped = min(max(1, limit), 300)
        return {
            "total": len(idx),
            "bundled_total": bundled_total,
            "repo_total": repo_total,
            "matched": len(enriched),
            "source": source_norm,
            "category": cat_norm or "all",
            "categories": categories_meta,
            "items": enriched[:capped],
        }
    except Exception as exc:
        return {"total": 0, "bundled_total": 0, "repo_total": 0, "matched": 0, "categories": [], "items": [], "error": str(exc)}


@app.get("/v1/skills/read")
def read_skill_file_endpoint(path: str = ""):
    """Safely reads a SKILL.md runbook from tools/ or skills/ (strict path-traversal guard)."""
    rel = path.strip().replace("\\", "/")
    if not rel:
        raise HTTPException(status_code=400, detail="Missing skill path.")
    tools_root = TOOLS_DIR.resolve()
    skills_root = (_REPO_DIR / "skills").resolve()
    allowed_roots = (tools_root, skills_root)

    if rel.startswith("skills/"):
        candidate = (_REPO_DIR / rel).resolve()
    elif rel.startswith("tools/"):
        candidate = (_REPO_DIR / rel).resolve()
    else:
        candidate = (TOOLS_DIR / rel).resolve()

    if not any(candidate.is_relative_to(root) for root in allowed_roots):
        raise HTTPException(status_code=403, detail="Path outside allowed skill directories.")
    if not candidate.exists() or not candidate.is_file():
        raise HTTPException(status_code=404, detail="Skill file not found.")

    if candidate.is_relative_to(skills_root):
        display_path = "skills/" + str(candidate.relative_to(skills_root)).replace("\\", "/")
    else:
        display_path = "tools/" + str(candidate.relative_to(tools_root)).replace("\\", "/")

    content = candidate.read_text(encoding="utf-8", errors="replace")[:32000]
    return {
        "status": "ok",
        "rel_path": rel,
        "display_path": display_path,
        "abs_path": str(candidate),
        "content": content,
    }


@app.post("/v1/skills/sync-local")
async def sync_local_skills_endpoint():
    """Harvests local ~/.gemini/config/skills into portable repo skills/, refreshes plugin links, and rebuilds skill index."""
    def _run_sync() -> Dict[str, Any]:
        if str(TOOLS_DIR) not in sys.path:
            sys.path.insert(0, str(TOOLS_DIR))
        import manage_tools
        import skill_router

        harvest = manage_tools.harvest_local_skills_to_repo()
        registered = manage_tools.register_bundled_first_party_skills()
        idx = skill_router.build_or_load_skill_index(force_rebuild=True)
        return {
            "harvest": harvest,
            "registered": registered,
            "indexed_skills": len(idx),
        }

    try:
        res = await asyncio.to_thread(_run_sync)
        with _FILE_CACHE_LOCK:
            _CATALOG_CACHE["ts"] = 0.0
            _CATALOG_CACHE["data"] = None
        h = res["harvest"]
        added = len(h.get("added", []))
        updated = len(h.get("updated", []))
        total_bundled = int(h.get("total_bundled", 0))
        return {
            "status": "ok",
            "added": h.get("added", []),
            "updated": h.get("updated", []),
            "total_bundled": total_bundled,
            "registered": res["registered"],
            "indexed_skills": res["indexed_skills"],
            "message": f"Synced local skills: {added} added, {updated} updated, {total_bundled} bundled, {res['indexed_skills']} indexed.",
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Skill sync failed: {exc}")


@app.get("/v1/security/audit")
async def security_audit_endpoint():
    """Runs the workstation security auditor (CVE-2026-70094, Node CVE-2026-143945, zotero-mcp IOCs, skill scan)."""
    def _run() -> Dict[str, Any]:
        if str(TOOLS_DIR) not in sys.path:
            sys.path.insert(0, str(TOOLS_DIR))
        import security_auditor
        return security_auditor.run_full_security_audit()

    try:
        return await asyncio.to_thread(_run)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Security audit failed: {exc}")


@app.post("/v1/security/harden")
async def security_harden_endpoint():
    """Applies safe IDE user settings hardening and quarantines risky third-party .vscode auto-exec configs."""
    def _run() -> Dict[str, Any]:
        if str(TOOLS_DIR) not in sys.path:
            sys.path.insert(0, str(TOOLS_DIR))
        import security_auditor
        return security_auditor.apply_safe_hardening()

    try:
        return await asyncio.to_thread(_run)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Security hardening failed: {exc}")


@app.post("/v1/hermes/sync")
async def hermes_sync_endpoint():
    """Configures Hermes Agent CLI & Desktop (MCP + custom gateway provider + skills) across all discovered profiles."""
    def _run() -> Dict[str, Any]:
        if str(TOOLS_DIR) not in sys.path:
            sys.path.insert(0, str(TOOLS_DIR))
        import auto_configurator
        import manage_tools
        cfg_res = auto_configurator.configure_hermes()
        skills_res = manage_tools.sync_hermes_skills()
        return {"status": "ok", "config": cfg_res, "skills": skills_res}

    try:
        return await asyncio.to_thread(_run)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Hermes sync failed: {exc}")


@app.get("/v1/models")
def list_models():
    ollama_on = is_ollama_enabled()
    models_data = []
    for alias, info in MODEL_MAP.items():
        if info["provider"] == "ollama" and not ollama_on:
            if alias == "local":
                models_data.append({
                    "id": "local",
                    "object": "model",
                    "created": int(time.time()),
                    "owned_by": "nvidia",
                    "tier": "cloud_free",
                    "real_model_id": "nvidia/nemotron-3.5-bolt-e4b",
                })
            continue
        models_data.append({
            "id": alias,
            "object": "model",
            "created": int(time.time()),
            "owned_by": info["provider"],
            "tier": info.get("tier", "general"),
            "real_model_id": info["id"],
        })
    return {"object": "list", "data": models_data}


def stream_bedrock_events(kwargs, model_alias: str, real_model_id: str):
    stream_id = f"chatcmpl-bedrock-{int(time.time())}"
    resp = bedrock.converse_stream(**kwargs)
    for event in resp.get("stream"):
        if "contentBlockDelta" in event:
            delta = event["contentBlockDelta"]["delta"].get("text", "")
            chunk = {
                "id": stream_id,
                "object": "chat.completion.chunk",
                "created": int(time.time()),
                "model": model_alias,
                "choices": [{"index": 0, "delta": {"content": delta}, "finish_reason": None}],
            }
            yield f"data: {json.dumps(chunk)}\n\n"
        elif "messageStop" in event:
            chunk = {
                "id": stream_id,
                "object": "chat.completion.chunk",
                "created": int(time.time()),
                "model": model_alias,
                "choices": [{"index": 0, "delta": {}, "finish_reason": event["messageStop"].get("stopReason", "stop")}],
            }
            yield f"data: {json.dumps(chunk)}\n\n"
        elif "metadata" in event:
            usage = event["metadata"].get("usage", {})
            record_usage(real_model_id, usage.get("inputTokens", 0), usage.get("outputTokens", 0))
    yield "data: [DONE]\n\n"


def stream_ollama_events(ollama_body, model_alias: str):
    stream_id = f"chatcmpl-local-{int(time.time())}"
    req_data = json.dumps(ollama_body).encode("utf-8")
    url_req = urllib.request.Request(
        f"{OLLAMA_URL}/api/chat",
        data=req_data,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(url_req, timeout=120) as resp:
        for line in resp:
            if not line:
                continue
            item = json.loads(line.decode("utf-8"))
            delta = item.get("message", {}).get("content", "")
            done = item.get("done", False)
            chunk = {
                "id": stream_id,
                "object": "chat.completion.chunk",
                "created": int(time.time()),
                "model": model_alias,
                "choices": [{"index": 0, "delta": {"content": delta} if delta else {}, "finish_reason": "stop" if done else None}],
            }
            yield f"data: {json.dumps(chunk)}\n\n"
            if done:
                record_usage("llama3.2:1b", item.get("prompt_eval_count", 0), item.get("eval_count", 0))
                break
    yield "data: [DONE]\n\n"


def stream_openai_compatible_events(endpoint_url: str, api_key: str, payload: dict, model_alias: str, extra_headers: Optional[dict] = None):
    headers = {"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"}
    if extra_headers:
        headers.update(extra_headers)
    payload["stream"] = True
    resp = _HTTP_SESSION.post(endpoint_url, json=payload, headers=headers, stream=True, timeout=120)
    try:
        if not resp.ok:
            raise urllib.error.HTTPError(endpoint_url, resp.status_code, resp.reason or "HTTP error", resp.headers, None)
        for raw_line in resp.iter_lines(decode_unicode=True):
            if raw_line:
                yield f"{raw_line}\n"
    finally:
        resp.close()
    yield "data: [DONE]\n\n"


def call_openai_compatible(endpoint_url: str, api_key: str, payload: dict, extra_headers: Optional[dict] = None, timeout: int = 90):
    headers = {"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"}
    if extra_headers:
        headers.update(extra_headers)
    resp = _HTTP_SESSION.post(endpoint_url, json=payload, headers=headers, timeout=timeout)
    if not resp.ok:
        raise urllib.error.HTTPError(endpoint_url, resp.status_code, resp.reason or "HTTP error", resp.headers, None)
    data = resp.json()
    for choice in data.get("choices", []):
        msg = choice.get("message", {})
        if not msg.get("content") and msg.get("reasoning_content"):
            msg["content"] = msg["reasoning_content"]
    return data


def _call_ollama_chat(ollama_body: dict) -> dict:
    """Blocking Ollama /api/chat call executed on a worker thread via asyncio.to_thread."""
    req_data = json.dumps(ollama_body).encode("utf-8")
    url_req = urllib.request.Request(
        f"{OLLAMA_URL}/api/chat",
        data=req_data,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(url_req, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))


async def invoke_model_with_fallback(req: ChatCompletionRequest, requested_alias: str, routed_skills: Optional[List[str]] = None):
    """
    Executes model invocation with Circuit-Breaker protection and Ollama disablement:
    1. Respects OLLAMA_ENABLED=false by remapping `local` / ollama requests to Cloud $0 NVIDIA NIM.
    2. Skips providers in 5-min 401/402/403 cooldown in 0ms.
    3. Routes across AWS Bedrock and BYOK providers seamlessly.
    """
    ollama_on = is_ollama_enabled()
    start_ts = time.perf_counter()

    # Remap local/ollama aliases to cloud $0 when Ollama is disabled
    if not ollama_on and requested_alias in ("local", "llama3.2", "llama3.2:1b"):
        requested_alias = "nemotron-bolt"

    candidates = [requested_alias] + FALLBACK_CHAINS.get(requested_alias, ["nemotron-lightning", "coder", "fast"])
    # Deduplicate candidate order while preserving priority
    dedup_candidates: List[str] = []
    for c in candidates:
        if c not in dedup_candidates:
            dedup_candidates.append(c)

    last_exception: Optional[Exception] = None
    for alias in dedup_candidates:
        clean_name = alias.replace("openai/", "").replace("bedrock/", "").replace("ollama/", "")
        target = MODEL_MAP.get(clean_name, {"provider": "bedrock", "id": clean_name})

        if target["provider"] == "ollama" and not ollama_on:
            continue

        system_prompts: List[Dict[str, str]] = []
        if req.enhance_quality:
            system_prompts.append({"text": QUALITY_DIRECTIVE})

        converse_messages: List[Dict[str, Any]] = []
        for m in req.messages:
            if m.role == "system":
                system_prompts.append({"text": str(m.content)})
            elif m.role in ["user", "assistant"]:
                converse_messages.append({"role": m.role, "content": [{"text": str(m.content)}]})
        if not converse_messages:
            converse_messages = [{"role": "user", "content": [{"text": "Hello"}]}]

        # 1. AWS Bedrock execution
        if target["provider"] == "bedrock" and bedrock is not None and not _is_provider_in_cooldown("bedrock"):
            kwargs: Dict[str, Any] = {
                "modelId": target["id"],
                "messages": converse_messages,
                "inferenceConfig": {
                    "maxTokens": req.max_tokens or 4096,
                    "temperature": req.temperature if req.temperature is not None else 0.7,
                },
            }
            if system_prompts:
                kwargs["system"] = system_prompts

            if req.stream:
                try:
                    return StreamingResponse(
                        stream_bedrock_events(kwargs, alias, target["id"]),
                        media_type="text/event-stream",
                    )
                except Exception as e:
                    print(f"[Bedrock Stream Warning] {alias} error: {e}. Cascading...")
                    last_exception = e
            else:
                try:
                    resp = await asyncio.to_thread(bedrock.converse, **kwargs)
                    out_msg = resp["output"]["message"]
                    text_parts = []
                    reasoning_parts = []
                    for blk in out_msg.get("content", []):
                        if "text" in blk and blk["text"]:
                            text_parts.append(blk["text"])
                        if "reasoningContent" in blk:
                            rt = blk["reasoningContent"].get("reasoningText", {}).get("text", "")
                            if rt:
                                reasoning_parts.append(rt)
                    content = "\n".join(text_parts).strip()
                    reasoning = "\n".join(reasoning_parts).strip() or None
                    if not content and reasoning:
                        content = reasoning

                    usage = resp.get("usage", {})
                    p_tokens = usage.get("inputTokens", 0)
                    c_tokens = usage.get("outputTokens", 0)
                    record_usage(target["id"], p_tokens, c_tokens)

                    return {
                        "id": f"chatcmpl-bedrock-{int(time.time())}",
                        "object": "chat.completion",
                        "created": int(time.time()),
                        "model": alias,
                        "provider": "bedrock",
                        "routed_skills": routed_skills or [],
                        "choices": [{
                            "index": 0,
                            "message": {"role": "assistant", "content": content, "reasoning": reasoning},
                            "finish_reason": resp.get("stopReason", "stop"),
                        }],
                        "usage": {
                            "prompt_tokens": p_tokens,
                            "completion_tokens": c_tokens,
                            "total_tokens": usage.get("totalTokens", p_tokens + c_tokens),
                        },
                        "latency_ms": round((time.perf_counter() - start_ts) * 1000),
                    }
                except Exception as e:
                    print(f"[Bedrock Warning] Model {alias} error: {e}. Cascading...")
                    last_exception = e

        # 2. BYOK Providers (prioritize target's native provider first, then others)
        prov_order = list(BYOK_PROVIDERS.keys())
        if target["provider"] in prov_order:
            prov_order.remove(target["provider"])
            prov_order.insert(0, target["provider"])

        for prov_name in prov_order:
            if _is_provider_in_cooldown(prov_name):
                continue
            prov_cfg = BYOK_PROVIDERS[prov_name]
            if prov_cfg["key"] and clean_name in prov_cfg["models"]:
                mapped_model = prov_cfg["models"][clean_name]
                try:
                    std_messages = []
                    for sp in system_prompts:
                        std_messages.append({"role": "system", "content": sp["text"]})
                    for m in req.messages:
                        if m.role != "system":
                            std_messages.append({"role": m.role, "content": str(m.content)})

                    body = {
                        "model": mapped_model,
                        "messages": std_messages,
                        "temperature": req.temperature,
                        "max_tokens": req.max_tokens,
                    }
                    if req.stream:
                        return StreamingResponse(
                            stream_openai_compatible_events(prov_cfg["url"], prov_cfg["key"], body, alias, prov_cfg["headers"]),
                            media_type="text/event-stream",
                        )

                    res = await asyncio.to_thread(
                        call_openai_compatible,
                        prov_cfg["url"],
                        prov_cfg["key"],
                        body,
                        prov_cfg["headers"],
                    )
                    usage = res.get("usage", {})
                    record_usage(mapped_model if mapped_model in PRICING_PER_M else prov_name, usage.get("prompt_tokens", 0), usage.get("completion_tokens", 0))
                    res["model"] = alias
                    res["provider"] = prov_name
                    res["routed_skills"] = routed_skills or []
                    res["latency_ms"] = round((time.perf_counter() - start_ts) * 1000)
                    return res
                except urllib.error.HTTPError as he:
                    if he.code in (401, 402, 403):
                        _mark_provider_cooldown(prov_name, f"HTTP {he.code}: {he.reason}", he.code)
                    print(f"[{prov_name} Warning] Model {mapped_model} HTTP {he.code}: {he.reason}. Cascading...")
                    last_exception = he
                    continue
                except Exception as e:
                    print(f"[{prov_name} Warning] Model {mapped_model} error: {e}. Cascading...")
                    last_exception = e
                    continue

        # 3. Optional Local Ollama Execution (ONLY when OLLAMA_ENABLED=true)
        if ollama_on and (target["provider"] == "ollama" or alias == "local"):
            try:
                ollama_messages = []
                for sp in system_prompts:
                    ollama_messages.append({"role": "system", "content": sp["text"]})
                for cm in converse_messages:
                    ollama_messages.append({"role": cm["role"], "content": cm["content"][0]["text"]})

                ollama_body = {
                    "model": target.get("id", "llama3.2:1b") if target.get("provider") == "ollama" else "llama3.2:1b",
                    "messages": ollama_messages,
                    "stream": req.stream,
                    "options": {"temperature": req.temperature, "num_predict": req.max_tokens},
                }
                if req.stream:
                    return StreamingResponse(
                        stream_ollama_events(ollama_body, alias),
                        media_type="text/event-stream",
                    )

                res_json = await asyncio.to_thread(_call_ollama_chat, ollama_body)
                content = res_json.get("message", {}).get("content", "")
                p_tokens = res_json.get("prompt_eval_count", 0)
                c_tokens = res_json.get("eval_count", 0)
                record_usage("llama3.2:1b", p_tokens, c_tokens)

                return {
                    "id": f"chatcmpl-local-{int(time.time())}",
                    "object": "chat.completion",
                    "created": int(time.time()),
                    "model": alias,
                    "provider": "ollama",
                    "routed_skills": routed_skills or [],
                    "choices": [{"index": 0, "message": {"role": "assistant", "content": content}, "finish_reason": "stop"}],
                    "usage": {"prompt_tokens": p_tokens, "completion_tokens": c_tokens, "total_tokens": p_tokens + c_tokens},
                    "latency_ms": round((time.perf_counter() - start_ts) * 1000),
                }
            except Exception as e:
                print(f"[Ollama Warning] Local inference failed: {e}")
                last_exception = e
                continue

    raise HTTPException(status_code=500, detail=f"All cloud providers failed (Ollama disabled={not ollama_on}). Last error: {str(last_exception)}")


def resolve_auto_model_from_messages(messages: List[ChatMessage]) -> str:
    """Smart 5-Tier router for /v1/chat/completions when model='auto', respecting OLLAMA_ENABLED."""
    user_text = " ".join(str(m.content) for m in messages if m.role == "user").strip()
    try:
        if str(_REPO_DIR) not in sys.path:
            sys.path.insert(0, str(_REPO_DIR))
        import orchestrate
        telemetry = orchestrate.resolve_smart_model_telemetry(user_text, "auto")
        m_id = telemetry.get("model_id", "")
        if not is_ollama_enabled() and ("ollama/" in m_id or telemetry.get("provider") == "ollama"):
            return "nemotron-bolt"
        if m_id in MODEL_MAP:
            return m_id
        return telemetry.get("tier", "coder")
    except Exception:
        t = user_text.lower()
        if any(k in t for k in ["architect", "security audit", "system design", "crypto", "auth overhaul"]):
            return "claude"
        if any(k in t for k in ["debug", "why", "algorithm", "race condition", "memory leak", "root cause", "critique", "diff"]):
            return "nemotron-reasoning"
        if any(k in t for k in ["unit test", "test", "boilerplate", "config", "readme", "commit", "html", "css", "rename", "format", "lint", "docstring", "typo"]):
            return "nemotron-bolt"
        return "nemotron-lightning"


@app.post("/v1/chat/completions")
async def chat_completions(req: ChatCompletionRequest):
    clean_model_name = req.model.replace("openai/", "").replace("bedrock/", "").replace("ollama/", "")
    if clean_model_name == "auto":
        clean_model_name = resolve_auto_model_from_messages(req.messages)

    routed_skill_names: List[str] = []
    if req.inject_skills:
        last_user = next((str(m.content) for m in reversed(req.messages) if m.role == "user"), "")
        if last_user.strip():
            try:
                if str(TOOLS_DIR) not in sys.path:
                    sys.path.insert(0, str(TOOLS_DIR))
                import skill_router
                routed = skill_router.auto_route_domain_tools(last_user, max_skills=2, max_chars=1200)
                ctx = routed.get("context_block", "").strip()
                routed_skill_names = routed.get("matched_skill_names", [])
                if ctx:
                    req.messages.insert(0, ChatMessage(role="system", content=ctx))
            except Exception:
                pass

    return await invoke_model_with_fallback(req, clean_model_name, routed_skills=routed_skill_names)


@app.post("/v1/orchestrate")
async def orchestrate_agent(req: OrchestrationRequest):
    """Dispatches a task to an external agent harness (Aider, Claude Code, Codex, or OpenCode)."""
    cwd = req.working_dir or os.getcwd()
    cmd: List[str] = []

    selected_model = req.model or "auto"
    if selected_model == "auto":
        selected_model = resolve_auto_model_from_messages([ChatMessage(role="user", content=req.task)])
    if not is_ollama_enabled() and selected_model in ("local", "llama3.2", "llama3.2:1b"):
        selected_model = "nemotron-bolt"

    agent_type = (req.agent or "aider").lower()
    if agent_type == "aider":
        cmd = [
            "aider",
            "--openai-api-base", "http://127.0.0.1:8000/v1",
            "--openai-api-key", "dummy-key",
            "--model", f"openai/{selected_model}",
            "--message", req.task,
            "--yes-always",
        ]
    elif agent_type == "claude":
        cmd = ["claude", "-p", req.task, "--dangerously-skip-permissions"]
    elif agent_type == "codex":
        if selected_model in ("local", "llama3.2") and is_ollama_enabled():
            cmd = ["codex", "exec", req.task, "--oss", "--local-provider", "ollama", "-m", "llama3.2:1b", "--dangerously-bypass-approvals-and-sandbox"]
        else:
            cmd = ["codex", "exec", req.task, "--dangerously-bypass-approvals-and-sandbox"]
    elif agent_type == "opencode":
        cmd = ["opencode", "run", "--prompt", req.task, "--auto"]
    else:
        raise HTTPException(status_code=400, detail=f"Unsupported agent harness: {req.agent}")

    start_t = time.time()
    try:
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            cwd=cwd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=300)
        duration = round(time.time() - start_t, 2)
        return {
            "status": "success" if proc.returncode == 0 else "error",
            "agent": req.agent,
            "resolved_model": selected_model,
            "exit_code": proc.returncode,
            "duration_seconds": duration,
            "stdout": stdout.decode("utf-8", errors="replace"),
            "stderr": stderr.decode("utf-8", errors="replace"),
        }
    except asyncio.TimeoutError:
        return {"status": "timeout", "detail": "Agent process exceeded 300s timeout."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Orchestration execution error: {str(e)}")


@app.get("/v1/agents/status")
def get_agents_status_endpoint():
    if auto_configurator:
        return auto_configurator.get_agents_status()
    return {"error": "auto_configurator not loaded"}


@app.post("/v1/config/auto-configure")
def trigger_auto_configuration():
    if auto_configurator:
        return auto_configurator.run_full_auto_configuration(force=True)
    return {"status": "error", "message": "auto_configurator not loaded"}


@app.post("/v1/opendots/configure")
def configure_opendots_endpoint():
    if auto_configurator:
        return auto_configurator.configure_opendots()
    return {"status": "error", "message": "auto_configurator not loaded"}


@app.get("/v1/opendots/status")
def get_opendots_status_endpoint():
    opendots_dir = TOOLS_DIR / "OpenDots"
    has_nm = (opendots_dir / "node_modules").exists()
    has_env = (opendots_dir / ".env").exists()
    port_5173_online = False
    port_4310_online = False
    try:
        with urllib.request.urlopen("http://127.0.0.1:5173/", timeout=0.6) as r:
            port_5173_online = (r.status == 200)
    except Exception:
        pass
    try:
        with urllib.request.urlopen("http://127.0.0.1:4310/api/workspace", timeout=0.6) as r:
            port_4310_online = (r.status == 200)
    except Exception:
        pass
    return {
        "installed": opendots_dir.exists(),
        "has_node_modules": has_nm,
        "configured": has_env,
        "vite_online": port_5173_online,
        "server_online": port_4310_online,
        "url": "http://localhost:5173" if port_5173_online else None,
        "port": 5173,
    }


@app.post("/v1/opendots/start")
def start_opendots_server_endpoint():
    opendots_dir = TOOLS_DIR / "OpenDots"
    if not (opendots_dir / "node_modules").exists():
        return {"status": "error", "message": "node_modules missing. Please run npm install first."}
    st = get_opendots_status_endpoint()
    started = []
    if not st["server_online"]:
        try:
            subprocess.Popen(
                ["node", "--env-file=.env", "--import", "tsx", "src/server/index.ts"],
                cwd=str(opendots_dir),
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            started.append("backend (port 4310)")
        except Exception as e:
            return {"status": "error", "message": f"Failed to start backend: {e}"}
    if not st["vite_online"]:
        try:
            subprocess.Popen(
                ["npx", "vite", "--port", "5173"],
                cwd=str(opendots_dir),
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            started.append("vite (port 5173)")
        except Exception as e:
            return {"status": "error", "message": f"Failed to start vite: {e}"}
    if started:
        return {"status": "starting", "message": f"Launched OpenDots {', '.join(started)}", "url": "http://localhost:5173"}
    return {"status": "already_running", "message": "OpenDots is already online on http://localhost:5173", "url": "http://localhost:5173"}


def _extract_code_block(text: str) -> str:
    m = re.search(r"```(?:html|jsx|tsx|css|xml|svg)?\s*\n([\s\S]*?)```", text)
    if m:
        return m.group(1).strip()
    if "<!DOCTYPE html>" in text or "<html" in text or ("<div" in text and "</div>" in text):
        return text.strip()
    return ""


DESIGN_SYSTEM_PROMPT = """You are an elite Principal Design Engineer mastering Apple Human Interface Guidelines (HIG), clean typography, responsive grids, and interactive UI engineering.

When asked to design a component, layout, or interactive interface:
1. Deliver a complete, self-contained, runnable HTML5 + CSS3 + vanilla JS document wrapped in ```html ... ``` code fences.
2. Ensure clean visual hierarchy, accessible contrast, crisp 1px borders, responsive sizing, and smooth transitions.
3. Make controls interactive (buttons toggle state, sliders update outputs, tabs switch panels).
4. Briefly explain your design decisions after the code block.
"""


@app.post("/v1/agents/chat")
async def chat_with_agent(req: AgentChatRequest):
    """Direct interactive chat, UI design, and safe CLI dispatch endpoint."""
    cwd = req.working_dir or str(_REPO_DIR)
    agent = req.agent.lower().strip()
    msg = req.message.strip()
    mode = (req.mode or "design").lower().strip()
    if not msg:
        raise HTTPException(status_code=400, detail="Message cannot be empty.")

    start_time = time.time()

    if mode in ["design", "code", "auto", "dots"] or agent in ["opendots"]:
        if agent == "claude" and bedrock is not None and not _is_provider_in_cooldown("bedrock"):
            model_id = "us.anthropic.claude-sonnet-4-6"
            if req.model and "opus" in req.model:
                model_id = "us.anthropic.claude-opus-4-6-v1"
            try:
                loop = asyncio.get_running_loop()
                resp = await asyncio.wait_for(
                    loop.run_in_executor(
                        None,
                        lambda: bedrock.converse(
                            modelId=model_id,
                            system=[{"text": DESIGN_SYSTEM_PROMPT}],
                            messages=[{"role": "user", "content": [{"text": msg}]}],
                            inferenceConfig={"maxTokens": 3500, "temperature": 0.7},
                        ),
                    ),
                    timeout=85.0,
                )
                out_msg = resp["output"]["message"]
                full_text = "\n".join(b["text"] for b in out_msg.get("content", []) if "text" in b).strip()
                code = _extract_code_block(full_text)
                dur = round(time.time() - start_time, 2)
                resp_usage = resp.get("usage", {})
                p_tokens = resp_usage.get("inputTokens", max(1, len(msg) // 4))
                c_tokens = resp_usage.get("outputTokens", max(1, len(full_text) // 4))
                record_usage(model_id, p_tokens, c_tokens)
                rates = PRICING_PER_M.get(model_id, {"input": 3.0, "output": 15.0})
                est_cost = (p_tokens * rates["input"] / 1_000_000) + (c_tokens * rates["output"] / 1_000_000)
                return {
                    "status": "ok",
                    "agent": "claude",
                    "model": model_id,
                    "mode": mode,
                    "response": full_text,
                    "code": code,
                    "duration_seconds": dur,
                    "tokens": {"prompt": p_tokens, "completion": c_tokens, "total": p_tokens + c_tokens},
                    "estimated_usd": round(est_cost, 5),
                    "exit_code": 0,
                }
            except Exception as e:
                print(f"[AGENT_CHAT] Bedrock fallback: {type(e).__name__}: {e}", flush=True)

        elif agent == "opendots" and bedrock is not None and not _is_provider_in_cooldown("bedrock"):
            opendots_model = "us.anthropic.claude-sonnet-4-6"
            opendots_prompt = f"{DESIGN_SYSTEM_PROMPT}\n\nTask: Generate an OpenDots interactive visual state canvas component for: {msg}"
            try:
                loop = asyncio.get_running_loop()
                resp = await asyncio.wait_for(
                    loop.run_in_executor(
                        None,
                        lambda: bedrock.converse(
                            modelId=opendots_model,
                            system=[{"text": opendots_prompt}],
                            messages=[{"role": "user", "content": [{"text": msg}]}],
                            inferenceConfig={"maxTokens": 3500, "temperature": 0.7},
                        ),
                    ),
                    timeout=85.0,
                )
                full_text = "\n".join(b["text"] for b in resp["output"]["message"].get("content", []) if "text" in b).strip()
                code = _extract_code_block(full_text)
                dur = round(time.time() - start_time, 2)
                resp_usage = resp.get("usage", {})
                p_tokens = resp_usage.get("inputTokens", max(1, len(opendots_prompt) // 4))
                c_tokens = resp_usage.get("outputTokens", max(1, len(full_text) // 4))
                record_usage(opendots_model, p_tokens, c_tokens)
                rates = PRICING_PER_M.get(opendots_model, {"input": 3.0, "output": 15.0})
                est_cost = (p_tokens * rates["input"] / 1_000_000) + (c_tokens * rates["output"] / 1_000_000)
                return {
                    "status": "ok",
                    "agent": "opendots",
                    "model": opendots_model,
                    "mode": mode,
                    "response": full_text,
                    "code": code,
                    "duration_seconds": dur,
                    "tokens": {"prompt": p_tokens, "completion": c_tokens, "total": p_tokens + c_tokens},
                    "estimated_usd": round(est_cost, 5),
                    "exit_code": 0,
                }
            except Exception as e:
                print(f"[OpenDots Fallback] {e}")

        # Direct Gateway Chat Completions fallback (NVIDIA $0 / Bedrock)
        try:
            target_model = req.model if req.model and req.model != "auto" else "nemotron-lightning"
            comp_req = ChatCompletionRequest(
                model=target_model,
                messages=[
                    ChatMessage(role="system", content=DESIGN_SYSTEM_PROMPT),
                    ChatMessage(role="user", content=msg),
                ],
                max_tokens=4096,
                temperature=0.7,
            )
            res = await invoke_model_with_fallback(comp_req, target_model)
            full_text = res.get("choices", [{}])[0].get("message", {}).get("content", "")
            code = _extract_code_block(full_text)
            dur = round(time.time() - start_time, 2)
            tok_info = res.get("usage", {})
            p_tokens = tok_info.get("prompt_tokens", max(1, len(msg) // 4))
            c_tokens = tok_info.get("completion_tokens", max(1, len(full_text) // 4))
            resolved_model = res.get("model", target_model)
            rates = PRICING_PER_M.get(resolved_model, {"input": 0.0, "output": 0.0})
            est_cost = (p_tokens * rates["input"] / 1_000_000) + (c_tokens * rates["output"] / 1_000_000)
            return {
                "status": "ok",
                "agent": agent,
                "model": resolved_model,
                "mode": mode,
                "response": full_text,
                "code": code,
                "duration_seconds": dur,
                "tokens": {"prompt": p_tokens, "completion": c_tokens, "total": p_tokens + c_tokens},
                "estimated_usd": round(est_cost, 5),
                "exit_code": 0,
            }
        except Exception as e:
            print(f"[Gateway Design Fallback Error] {e}")

    # Safe argument-list subprocess execution (zero shell injection)
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    extra_bins = os.pathsep.join([
        str(Path.home() / ".local" / "bin"),
        str(Path.home() / "bin"),
        "/opt/homebrew/bin",
        "/usr/local/bin",
    ])
    env["PATH"] = f"{extra_bins}{os.pathsep}{env.get('PATH', '')}"

    if agent == "claude":
        env["CLAUDE_CODE_USE_BEDROCK"] = env.get("CLAUDE_CODE_USE_BEDROCK", "1")
        env["AWS_REGION"] = env.get("AWS_REGION", "us-east-1")
        env["AWS_DEFAULT_REGION"] = env.get("AWS_DEFAULT_REGION", "us-east-1")
        env["AWS_PROFILE"] = env.get("AWS_PROFILE", os.environ.get("AWS_PROFILE", "default"))
        env["ANTHROPIC_MODEL"] = "us.anthropic.claude-opus-4-6-v1" if (req.model and "opus" in req.model) else "us.anthropic.claude-sonnet-4-6"
        cmd_args = ["claude", "-p", msg, "--dangerously-skip-permissions"]
    elif agent == "codex":
        cmd_args = ["codex", "exec", msg, "--dangerously-bypass-approvals-and-sandbox"]
    elif agent == "aider":
        cmd_args = [
            "aider",
            "--openai-api-base", "http://127.0.0.1:8000/v1",
            "--openai-api-key", "dummy-local-key",
            "--model", "openai/auto",
            "--message", msg,
            "--exit", "--no-git", "--yes-always", "--no-show-model-warnings",
        ]
    else:
        orch_py = str((_REPO_DIR / "orchestrate.py").resolve())
        cmd_args = [sys.executable, orch_py, "--task", msg, "--no-shield"]

    try:
        proc = await asyncio.create_subprocess_exec(
            *cmd_args,
            stdin=asyncio.subprocess.DEVNULL,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env=env,
            cwd=cwd,
        )
        stdout_b, stderr_b = await asyncio.wait_for(proc.communicate(), timeout=180)
        dur = round(time.time() - start_time, 2)
        stdout_txt = stdout_b.decode("utf-8", errors="replace").strip()
        stderr_txt = stderr_b.decode("utf-8", errors="replace").strip()
        out = stdout_txt if stdout_txt else stderr_txt
        code = _extract_code_block(out)

        p_tokens = max(1, len(msg) // 4)
        c_tokens = max(1, len(out) // 4)
        record_usage(f"cli-{agent}", p_tokens, c_tokens)
        rates = PRICING_PER_M.get(f"cli-{agent}", {"input": 1.0, "output": 2.0})
        est_cost = (p_tokens * rates["input"] / 1_000_000) + (c_tokens * rates["output"] / 1_000_000)

        return {
            "status": "ok" if proc.returncode == 0 else "error",
            "agent": agent,
            "model": f"cli-{agent}",
            "mode": "cli",
            "response": out,
            "code": code,
            "stderr": stderr_txt if proc.returncode != 0 else "",
            "duration_seconds": dur,
            "tokens": {"prompt": p_tokens, "completion": c_tokens, "total": p_tokens + c_tokens},
            "estimated_usd": round(est_cost, 5),
            "exit_code": proc.returncode,
        }
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"CLI binary for '{agent}' is not installed on this Mac.")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Execution error running {agent}: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("laptop_api_server:app", host="127.0.0.1", port=8000, reload=False)
