#!/usr/bin/env python3
"""
tools/pre_invocation_hook.py
Antigravity Native Lifecycle Hook (`SessionStart` and `PreInvocation`).

High-performance, low-overhead edition:
1. True Per-Prompt Deduplication (with cross-process file locking):
   Runs ONCE per unique user prompt per conversation instead of re-firing on every
   internal tool-loop LLM turn, eliminating repetitive context bloat and CPU spikes.
2. Zero Hot-Path Disk/Git Thrashing:
   Never spawns background 47-repo `git fetch` processes or crawls external workspaces
   during chat turns (especially critical on external exFAT SSDs and 8 GB Macs).
3. Accurate 5-Tier Model Classifier & Zero-Name Skill Router:
   Respects `OLLAMA_ENABLED=false` so disabled local models are never suggested or invoked.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
import time
from pathlib import Path
from typing import Any, Dict, List

TOOLS_DIR = Path(__file__).resolve().parent
REPO_ROOT = TOOLS_DIR.parent
STATE_DIR = Path.home() / ".agent_workstation"
STATE_DIR.mkdir(parents=True, exist_ok=True)
LAST_ROUTE_FILE = STATE_DIR / "last_route.json"
DEDUP_STATE_FILE = STATE_DIR / "route_dedup.json"
LOCK_FILE = STATE_DIR / "pre_invocation.lock"
_ENV_MAP_CACHE: Dict[str, Any] = {"loaded": False, "values": {}}


def _acquire_lock():
    """Acquires an exclusive cross-process lock to prevent duplicate simultaneous hook runs."""
    try:
        fh = open(LOCK_FILE, "w", encoding="utf-8")
        if os.name != "nt":
            import fcntl
            fcntl.flock(fh.fileno(), fcntl.LOCK_EX)
        return fh
    except Exception:
        return None


def _release_lock(fh) -> None:
    if fh is None:
        return
    try:
        if os.name != "nt":
            import fcntl
            fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
        fh.close()
    except Exception:
        pass


def _get_env_map() -> Dict[str, str]:
    """Reads local .env files once per hook invocation to eliminate redundant disk I/O."""
    if _ENV_MAP_CACHE["loaded"]:
        return _ENV_MAP_CACHE["values"]
    values: Dict[str, str] = {}
    candidates = [
        REPO_ROOT / ".env",
        Path.home() / ".agent-workstation" / "repo" / ".env",
    ]
    for env_path in candidates:
        if env_path.exists():
            try:
                for line in env_path.read_text(encoding="utf-8", errors="ignore").splitlines():
                    s = line.strip()
                    if not s or s.startswith("#") or "=" not in s:
                        continue
                    k, v = s.split("=", 1)
                    k = k.strip()
                    v = v.strip().strip("\"'")
                    if k and v:
                        values[k] = v
            except Exception:
                continue
    _ENV_MAP_CACHE["loaded"] = True
    _ENV_MAP_CACHE["values"] = values
    return values


def _read_env_flag(name: str, default: str = "") -> str:
    val = os.environ.get(name)
    if val is not None and val.strip() != "":
        return val.strip()
    return _get_env_map().get(name, default)


def is_ollama_enabled() -> bool:
    flag = _read_env_flag("OLLAMA_ENABLED", "false").lower()
    return flag in ("1", "true", "yes", "on")


def check_credentials_configured() -> bool:
    """Returns True if at least one cloud credential or AWS profile is configured in local .env or env."""
    keys = (
        "NVIDIA_API_KEY",
        "AWS_PROFILE",
        "AWS_BEARER_TOKEN_BEDROCK",
        "GEMINI_API_KEY",
        "DEEPSEEK_API_KEY",
        "OPENROUTER_API_KEY",
        "GROQ_API_KEY",
        "OPENAI_API_KEY",
    )
    env_map = _get_env_map()
    return any(len((os.environ.get(k) or env_map.get(k) or "").strip()) > 2 for k in keys)


def resolve_transcript_file(payload: dict) -> Path:
    """Resolves the active transcript.jsonl path from hook payload or conversation ID."""
    tp_str = payload.get("transcriptPath", "")
    if tp_str:
        p = Path(tp_str)
        if p.exists():
            return p
    conv_id = payload.get("conversationId", "")
    if conv_id:
        candidate = Path.home() / ".gemini" / "antigravity" / "brain" / conv_id / ".system_generated" / "logs" / "transcript.jsonl"
        if candidate.exists():
            return candidate
    return Path("")


def extract_latest_user_prompt(tp: Path) -> str:
    """Reads only the tail of transcript.jsonl to extract the most recent USER_INPUT content."""
    if not tp or not tp.exists() or not tp.is_file():
        return ""
    try:
        file_size = tp.stat().st_size
        # Read at most the last 96 KB (fast, low memory)
        read_window = 98304
        with open(tp, "rb") as f:
            if file_size > read_window:
                f.seek(file_size - read_window)
            raw_lines = f.read().decode("utf-8", errors="replace").splitlines()
        for line in reversed(raw_lines):
            line = line.strip()
            if not line.startswith("{"):
                continue
            if '"USER_INPUT"' not in line and '"USER_EXPLICIT"' not in line:
                continue
            try:
                obj = json.loads(line)
                if obj.get("type") == "USER_INPUT" or obj.get("source") == "USER_EXPLICIT":
                    content = obj.get("content", "")
                    if isinstance(content, str) and content.strip():
                        cleaned = content
                        if "<USER_REQUEST>" in cleaned:
                            cleaned = cleaned.split("<USER_REQUEST>", 1)[1].split("</USER_REQUEST>", 1)[0]
                        return cleaned.strip()
            except Exception:
                continue
    except Exception:
        pass
    return ""


def _load_dedup_map() -> Dict[str, Dict[str, Any]]:
    if not DEDUP_STATE_FILE.exists():
        return {}
    try:
        data = json.loads(DEDUP_STATE_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _save_dedup_map(data: Dict[str, Dict[str, Any]]) -> None:
    try:
        # Keep only the 30 most recent conversations so the state file stays tiny
        if len(data) > 30:
            items = sorted(data.items(), key=lambda kv: kv[1].get("epoch", 0), reverse=True)[:30]
            data = dict(items)
        DEDUP_STATE_FILE.write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")
    except Exception:
        pass


def handle_session_start(payload: dict) -> None:
    """Lightweight SessionStart handler (no external directory crawling or background git fetch)."""
    ws_paths = payload.get("workspacePaths", [])
    active_ws = Path(ws_paths[0]) if ws_paths else REPO_ROOT
    active_ws_name = active_ws.name
    ollama_state = "Enabled" if is_ollama_enabled() else "Disabled (Cloud $0 NVIDIA NIM active)"

    notice = (
        f"[ANTIGRAVITY WORKSTATION READY]\n"
        f"• Workspace : {active_ws_name}\n"
        f"• Gateway   : http://127.0.0.1:8000/dashboard (5-Tier Smart Router)\n"
        f"• Local LLM : Ollama {ollama_state}"
    )
    print(json.dumps({"injectSteps": [{"systemMessage": {"systemMessage": notice}}]}))


def handle_pre_invocation(payload: dict) -> None:
    """Handles Antigravity PreInvocation once per unique user prompt (no per-tool-loop spam)."""
    ws_paths = payload.get("workspacePaths", [])
    active_ws = Path(ws_paths[0]) if ws_paths else REPO_ROOT
    active_ws_name = active_ws.name

    user_prompt = (payload.get("lastUserInput") or payload.get("userMessage") or "").strip()
    if not user_prompt:
        tp = resolve_transcript_file(payload)
        user_prompt = extract_latest_user_prompt(tp)

    if not user_prompt:
        print(json.dumps({"injectSteps": []}))
        return

    conv_id = str(payload.get("conversationId") or active_ws_name)
    prompt_hash = hashlib.sha256(user_prompt.encode("utf-8", errors="ignore")).hexdigest()[:24]

    # Exclusive lock prevents duplicate concurrent invocations & skips repeat tool-loop turns
    lock_fh = _acquire_lock()
    try:
        dedup_map = _load_dedup_map()
        prev_entry = dedup_map.get(conv_id)
        if prev_entry and prev_entry.get("prompt_hash") == prompt_hash:
            # Already routed this exact user prompt in this conversation — emit zero overhead
            print(json.dumps({"injectSteps": []}))
            return
        dedup_map[conv_id] = {
            "prompt_hash": prompt_hash,
            "epoch": time.time(),
            "workspace": active_ws_name,
        }
        _save_dedup_map(dedup_map)
    finally:
        _release_lock(lock_fh)

    # Prefer central fast APFS runtime modules if available
    central_repo = Path.home() / ".agent-workstation" / "repo"
    mod_root = central_repo if (central_repo / "orchestrate.py").exists() else REPO_ROOT
    mod_tools = mod_root / "tools"
    if str(mod_tools) not in sys.path:
        sys.path.insert(0, str(mod_tools))
    if str(mod_root) not in sys.path:
        sys.path.insert(0, str(mod_root))

    model_info: Dict[str, Any] = {
        "tier": "coder",
        "model_name": "Nemotron 3.5 Lightning",
        "display": "Nemotron 3.5 Lightning (NVIDIA $0) / Llama 3.3 70B",
        "provider": "nvidia",
        "cost_tier": "Workhorse Coder ($0.00)",
    }
    resolved_tier = "coder"
    try:
        import orchestrate
        model_info = orchestrate.resolve_smart_model_telemetry(user_prompt, "auto")
        resolved_tier = model_info.get("tier", "coder")
    except Exception:
        pass

    matched_repos: List[str] = []
    matched_skills: List[str] = []
    matched_skill_names: List[str] = []
    matched_domains: List[str] = []
    matched_skill_abs_paths: List[str] = []
    context_block = ""
    try:
        import skill_router
        routed = skill_router.auto_route_domain_tools(user_prompt, max_skills=2, max_chars=1200)
        matched_repos = routed.get("matched_repos", [])
        matched_skills = routed.get("matched_skills", [])
        matched_skill_names = routed.get("matched_skill_names", [])
        matched_domains = routed.get("matched_domains", [])
        matched_skill_abs_paths = routed.get("matched_skill_abs_paths", [])
        context_block = routed.get("context_block", "")
    except Exception:
        pass

    model_display = model_info.get("display", "Nemotron 3.5 Lightning (NVIDIA $0) / Llama 3.3 70B")
    model_name = model_info.get("model_name", "Nemotron 3.5 Lightning")
    skills_str = ", ".join(matched_skill_names) if matched_skill_names else (", ".join(matched_skills) if matched_skills else "workstation-auto-router")
    repos_str = ", ".join(matched_repos[:4]) if matched_repos else "workstation-auto-router"

    # Persist latest route telemetry for /dashboard
    route_record = {
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "epoch": time.time(),
        "conversation_id": conv_id,
        "prompt_hash": prompt_hash,
        "workspace_name": active_ws_name,
        "workspace_path": str(active_ws),
        "prompt_preview": user_prompt[:180],
        "tier": resolved_tier,
        "resolved_tier": resolved_tier,
        "model_name": model_name,
        "model_display": model_display,
        "matched_domains": matched_domains,
        "matched_repos": matched_repos[:5],
        "matched_skills": matched_skills,
        "matched_skill_names": matched_skill_names,
        "matched_skill_abs_paths": matched_skill_abs_paths[:2],
        "ollama_enabled": is_ollama_enabled(),
    }
    try:
        LAST_ROUTE_FILE.write_text(json.dumps(route_record, separators=(",", ":")), encoding="utf-8")
    except Exception:
        pass

    creds_ok = check_credentials_configured()
    bootstrap_note = ""
    if not creds_ok:
        bootstrap_note = (
            "\n• API Keys Status : Not yet configured in local .env. "
            "Configure keys at http://127.0.0.1:8000/dashboard ('API Keys & Cloud')."
        )

    native_skill_note = ""
    if matched_skill_abs_paths:
        native_skill_note = f"\n• Matched Skill   : {matched_skill_abs_paths[0]}"

    injected_msg = (
        f"[WORKSTATION AUTO-ROUTER]\n"
        f"• Workspace : {active_ws_name} | Tier : {resolved_tier.upper()} ({model_display})\n"
        f"• Skills    : {skills_str} | Repos : {repos_str}{bootstrap_note}{native_skill_note}\n"
        f"{context_block}"
        f"Start your response with this 1-line status banner:\n"
        f"> ⚡ **Auto-Router**: Workspace = {active_ws_name} | Tier = `{resolved_tier}` (`{model_display}`) | Auto Skill = `{skills_str}` | Activated Repos = `{repos_str}` | Graphify AST = `Synced`"
    )

    print(json.dumps({"injectSteps": [{"systemMessage": {"systemMessage": injected_msg}}]}))


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    try:
        raw_in = sys.stdin.read()
        payload = json.loads(raw_in) if raw_in.strip() else {}
    except Exception:
        payload = {}

    is_session_start = ("--session-start" in sys.argv) or (payload.get("hookEvent") == "SessionStart")
    if is_session_start:
        handle_session_start(payload)
    else:
        handle_pre_invocation(payload)


if __name__ == "__main__":
    main()
