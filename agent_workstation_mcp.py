#!/usr/bin/env python3
"""
agent_workstation_mcp.py
Antigravity Autonomous Developer Workstation - Model Context Protocol (MCP) Server (v4.8.3).

Exposes 16 native tools & skill:// resources for Cursor, Windsurf, Claude Code, Hermes Agent/Desktop, and Antigravity:
  - workstation_health: Gateway health, active models, latency (proxy-bypass safe).
  - workstation_spend: Real-time token metrics and USD budget guardrails.
  - workstation_orchestrate: Autonomous 5-tier task execution with AST sensors.
  - workstation_judge: Frontier critic consensus review on git diffs.
  - workstation_scan_secrets: GitGuardian (ggshield) zero-leakage secret audit.
  - workstation_security_audit: CVE-2026-70094 / Node / zotero-mcp / skill exfil audit & safe hardening.
  - workstation_sync_graph / workstation_query_graph: Graphify AST knowledge graph tools.
  - workstation_list_tools: Inspection and status of all 107 curated repos & 88 bundled skills.
  - workstation_update_repos: Parallel check/update of all 107 curated GitHub repos.
  - workstation_complete: Live inference through the Unified AI Gateway (NVIDIA/Gemini/OpenRouter/Bedrock/Ollama).
  - workstation_auto_route_skills: Natural language tool & runbook routing (107 repos + 88 bundled skills, 10 categories).
  - workstation_read_skill: Read any bundled or repo SKILL.md runbook directly.
  - workstation_sync_local_skills: Harvest & sanitize local skills into portable repo skills/.
  - workstation_web_search: Parallel Exa + Tavily + Serper consensus web/news search.
  - workstation_fact_check: Gate 0b multi-engine claim & GitHub repo verification (>= 2 primary domains).
  - skill://{skill_name} (MCP Resource): Direct MCP-Skills convergence resource access.
"""

import os
import sys
import json
import shutil
import asyncio
import subprocess
from pathlib import Path
from typing import Optional, List

try:
    from mcp.server.fastmcp import FastMCP
except ImportError:
    try:
        from mcp.server.mcpserver import MCPServer as FastMCP
    except ImportError:
        print("Error: 'mcp' package is required. Install via 'pip install \"mcp<2\"'", file=sys.stderr)
        sys.exit(1)

# Initialize FastMCP Server
mcp = FastMCP("Autonomous-Agent-Workstation")

WORKSPACE_DIR = Path(__file__).parent.resolve()
TOOLS_DIR = WORKSPACE_DIR / "tools"
ORCHESTRATE_PY = WORKSPACE_DIR / "orchestrate.py"
STATS_FILE = Path.home() / ".agent_workstation" / "usage_stats.json"

_EXTRA_PATH = os.pathsep.join([
    str(Path.home() / ".local" / "bin"),
    str(Path.home() / "bin"),
    "/opt/homebrew/bin",
    "/usr/local/bin",
])
if str(Path.home() / ".local" / "bin") not in os.environ.get("PATH", ""):
    os.environ["PATH"] = f"{_EXTRA_PATH}{os.pathsep}{os.environ.get('PATH', '')}"

def _localhost_opener():
    """Returns a urllib opener that bypasses shell HTTP_PROXY for 127.0.0.1 gateway calls."""
    import urllib.request
    return urllib.request.build_opener(urllib.request.ProxyHandler({}))


@mcp.tool()
async def workstation_health() -> str:
    """Check gateway health, active providers (AWS Bedrock, Ollama GPU, BYOK), search engines, and latency."""
    import urllib.request
    try:
        req = urllib.request.Request("http://127.0.0.1:8000/health")
        with _localhost_opener().open(req, timeout=3.0) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return json.dumps(data, indent=2)
    except Exception as e:
        return f"Local Gateway Offline or Unreachable (http://127.0.0.1:8000): {e}"

@mcp.tool()
async def workstation_spend() -> str:
    """Return real-time token spend, requests count, and free local compute savings."""
    if not STATS_FILE.exists():
        return "No usage statistics recorded yet (~/.agent_workstation/usage_stats.json)."
    try:
        data = json.loads(STATS_FILE.read_text(encoding="utf-8"))
        totals = data.get("totals", {})
        by_model = data.get("by_model", {})
        total_spent = totals.get("estimated_usd", data.get("total_cost_usd", 0.0))
        reqs = totals.get("requests", data.get("total_requests", 0))
        prompt_t = totals.get("prompt_tokens", data.get("total_prompt_tokens", 0))
        compl_t = totals.get("completion_tokens", data.get("total_completion_tokens", 0))
        
        # Estimate savings: if all tokens ran on Claude Opus ($15/$75 per M) vs what was actually spent
        opus_equiv = (prompt_t / 1e6 * 15.0) + (compl_t / 1e6 * 75.0)
        saved = max(0.0, opus_equiv - total_spent)

        output = [
            "=== WORKSTATION SPEND & CREDIT GUARD ===",
            f"Total Requests:       {reqs}",
            f"Prompt Tokens:        {prompt_t:,}",
            f"Completion Tokens:    {compl_t:,}",
            f"Total Cost (USD):     ${total_spent:.4f}",
            f"Frontier Cost Equiv:  ${opus_equiv:.4f}",
            f"Smart-Tier Savings:   ${saved:.4f} USD saved",
            "----------------------------------------"
        ]
        for m_id, m_stat in by_model.items():
            m_reqs = m_stat.get("requests", 0)
            m_toks = m_stat.get("prompt_tokens", 0) + m_stat.get("completion_tokens", 0)
            m_usd = m_stat.get("estimated_usd", 0.0)
            output.append(f"  {m_id:<34} | {m_reqs:>3} reqs | {m_toks:>7,} toks | ${m_usd:.4f}")
        output.append("========================================")
        return "\n".join(output)
    except Exception as e:
        return f"Error reading stats: {e}"

@mcp.tool()
async def workstation_orchestrate(task: str, model: str = "auto", agent: str = "aider", judge: bool = False) -> str:
    """
    Execute a development task using the Autonomous Workstation Orchestrator.
    Auto-routes through 5 model tiers, enforces AST Code Constitution, runs bytecode
    sensors, and optionally runs Frontier Critic consensus review.
    """
    cmd = [sys.executable, str(ORCHESTRATE_PY), "--task", task, "--model", model, "--agent", agent]
    if judge:
        cmd.append("--judge")

    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"

    proc = await asyncio.create_subprocess_exec(
        *cmd,
        cwd=str(WORKSPACE_DIR),
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
        env=env
    )
    stdout, stderr = await proc.communicate()
    out_str = stdout.decode("utf-8", errors="replace")
    err_str = stderr.decode("utf-8", errors="replace")
    
    if proc.returncode != 0:
        return f"[ORCHESTRATION FAILED (code {proc.returncode})]\n{err_str}\n{out_str}"
    return f"[ORCHESTRATION SUCCESS]\n{out_str}"

@mcp.tool()
async def workstation_judge() -> str:
    """Run Frontier Critic consensus review + AST Constitution + ggshield audit on current git diff without modifying files."""
    cmd = [sys.executable, str(ORCHESTRATE_PY), "--judge-only"]
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"

    proc = await asyncio.create_subprocess_exec(
        *cmd,
        cwd=str(WORKSPACE_DIR),
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
        env=env
    )
    stdout, stderr = await proc.communicate()
    out_str = stdout.decode("utf-8", errors="replace")
    err_str = stderr.decode("utf-8", errors="replace")
    return out_str if out_str.strip() else err_str

@mcp.tool()
async def workstation_scan_secrets(files: Optional[List[str]] = None) -> str:
    """Run GitGuardian (ggshield) secret scanner to ensure zero credential or API key leakage."""
    if not shutil.which("ggshield"):
        return "Warning: ggshield is not installed or not in PATH."

    target_files = files
    if not target_files:
        # Detect modified files from git status
        try:
            res = subprocess.run(["git", "status", "--porcelain"], capture_output=True, text=True, cwd=str(WORKSPACE_DIR))
            target_files = [line[3:].strip() for line in res.stdout.splitlines() if line.strip() and not line[3:].strip().endswith(".log")]
        except Exception:
            target_files = []

    if not target_files:
        return "No modified files detected to scan. Workspace clean."

    # Filter out large venv or git directories
    scan_list = [f for f in target_files if not any(ign in f for ign in [".venv", "node_modules", ".git"])]
    if not scan_list:
        return "No non-ignored files to scan."

    cmd = ["ggshield", "secret", "scan", "path", "--yes"] + scan_list
    proc = await asyncio.create_subprocess_exec(
        *cmd,
        cwd=str(WORKSPACE_DIR),
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE
    )
    stdout, stderr = await proc.communicate()
    out = stdout.decode("utf-8", errors="replace")
    
    if proc.returncode == 0:
        return f"[PASSED] Zero secrets detected across {len(scan_list)} file(s).\n{out}"
    else:
        return f"[FAILED - SECRETS DETECTED]\n{out}\n{stderr.decode('utf-8', errors='replace')}"

@mcp.tool()
async def workstation_sync_graph() -> str:
    """Synchronize the Graphify AST knowledge graph across the codebase (graphify update .)."""
    cmd = [sys.executable, "-m", "graphify", "update", "."]
    proc = await asyncio.create_subprocess_exec(
        *cmd,
        cwd=str(WORKSPACE_DIR),
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE
    )
    stdout, stderr = await proc.communicate()
    out = stdout.decode("utf-8", errors="replace")
    if proc.returncode == 0:
        return f"[GRAPHIFY SYNC SUCCESS]\n{out}"
    return f"[GRAPHIFY SYNC ERROR]\n{stderr.decode('utf-8', errors='replace')}\n{out}"

@mcp.tool()
async def workstation_query_graph(query: str) -> str:
    """Query the Graphify AST knowledge graph to trace symbols, relationships, and call flow."""
    cmd = [sys.executable, "-m", "graphify", "query", query]
    proc = await asyncio.create_subprocess_exec(
        *cmd,
        cwd=str(WORKSPACE_DIR),
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE
    )
    stdout, stderr = await proc.communicate()
    out = stdout.decode("utf-8", errors="replace")
    err = stderr.decode("utf-8", errors="replace")
    return out if out.strip() else err

@mcp.tool()
async def workstation_list_tools() -> str:
    """List all curated developer tools, harnesses, and frameworks available in the workstation."""
    manage_py = TOOLS_DIR / "manage_tools.py"
    if not manage_py.exists():
        return "manage_tools.py not found in tools/."

    proc = await asyncio.create_subprocess_exec(
        sys.executable, str(manage_py), "audit",
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE
    )
    stdout, stderr = await proc.communicate()
    return stdout.decode("utf-8", errors="replace")

@mcp.tool()
async def workstation_complete(
    prompt: str,
    system: Optional[str] = None,
    model: str = "auto",
    max_tokens: int = 4096,
    temperature: float = 0.2
) -> str:
    """
    Executes live model inference through the Unified AI Gateway (http://127.0.0.1:8000/v1).
    Supports 'auto' (5-tier router) or explicit models (nemotron-lightning, gemini-4-argon,
    nemotron-ultra, nemotron-reasoning, claude-opus-4.6, deepseek-r1, llama-3.3-70b).
    """
    import urllib.request

    target_model = model
    if target_model == "auto":
        try:
            if str(WORKSPACE_DIR) not in sys.path:
                sys.path.insert(0, str(WORKSPACE_DIR))
            import orchestrate
            telemetry = orchestrate.resolve_smart_model_telemetry(prompt, "auto")
            target_model = telemetry.get("model_id") or telemetry.get("tier", "coder")
        except Exception:
            target_model = "nemotron-lightning"

    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})

    payload = {
        "model": target_model,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": temperature
    }

    try:
        req = urllib.request.Request(
            "http://127.0.0.1:8000/v1/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"}
        )
        with _localhost_opener().open(req, timeout=90) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            content = ""
            for choice in data.get("choices", []):
                msg = choice.get("message", {})
                content += msg.get("content") or msg.get("reasoning_content") or ""
            return content if content else json.dumps(data, indent=2)
    except Exception as e:
        return f"[GATEWAY ERROR] Failed calling {target_model}: {e}"

def _resolve_skill_file(skill_name: str) -> Optional[Path]:
    """Safely resolves a skill name to its SKILL.md file across bundled, local, plugin, and repo directories."""
    raw = skill_name.strip().strip("/")
    if not raw or ".." in raw or "/" in raw or "\\" in raw:
        return None

    bundled_root = (WORKSPACE_DIR / "skills").resolve()
    local_root = (Path.home() / ".gemini" / "config" / "skills").resolve()
    plugin_root = (Path.home() / ".gemini" / "config" / "plugins" / "antigravity-workstation" / "skills").resolve()
    tools_root = TOOLS_DIR.resolve()

    for root in (bundled_root, local_root, plugin_root):
        cand = (root / raw / "SKILL.md").resolve()
        try:
            if cand.is_relative_to(root) and cand.is_file():
                return cand
        except ValueError:
            continue

    # Fallback: search indexed skills by exact name or repo match
    try:
        if str(TOOLS_DIR) not in sys.path:
            sys.path.insert(0, str(TOOLS_DIR))
        import skill_router
        target_low = raw.lower()
        for entry in skill_router.build_or_load_skill_index():
            if entry.get("name", "").lower() == target_low or entry.get("repo", "").lower() == target_low:
                rel_p = str(entry.get("rel_path", "")).replace("\\", "/")
                cand = (TOOLS_DIR / rel_p).resolve()
                if (cand.is_relative_to(tools_root) or cand.is_relative_to(bundled_root)) and cand.is_file():
                    return cand
    except Exception:
        return None
    return None


@mcp.tool()
async def workstation_auto_route_skills(prompt: str) -> str:
    """
    Automatically match any natural-language user prompt (from any project on the laptop)
    against the 107 installed repositories, 88 bundled first-party skills, and 1,046 indexed
    SKILL.md files without needing to know the repository or skill names.
    """
    router_py = TOOLS_DIR / "skill_router.py"
    if not router_py.exists():
        return "skill_router.py not found in tools/."
    proc = await asyncio.create_subprocess_exec(
        sys.executable, str(router_py), prompt,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE
    )
    stdout, stderr = await proc.communicate()
    out = stdout.decode("utf-8", errors="replace")
    return out if out.strip() else stderr.decode("utf-8", errors="replace")


@mcp.tool()
async def workstation_read_skill(skill_name: str) -> str:
    """
    Read the full SKILL.md runbook for any bundled workstation skill or indexed repository skill
    (for example: 'aegis-health-ai-reels-engine', 'cinematic-marathi-podcast-production',
    'build-with-exa', 'tavily-search', 'cpp-presentation-generator', 'indian-legal-case-analyzer').
    """
    path = _resolve_skill_file(skill_name)
    if path is None:
        return f"Skill '{skill_name}' not found. Run workstation_auto_route_skills to discover matching skill names."
    try:
        content = path.read_text(encoding="utf-8", errors="replace")[:32000]
        return f"# Skill Source: {path}\n\n{content}"
    except Exception as exc:
        return f"Error reading skill '{skill_name}': {exc}"


@mcp.tool()
async def workstation_sync_local_skills() -> str:
    """
    Harvest newly created or updated skills from ~/.gemini/config/skills/ into the portable
    workstation skills/ directory (with automatic path/PII sanitization), register zero-duplication
    plugin skills, and rebuild the workstation skill index.
    """
    manage_py = TOOLS_DIR / "manage_tools.py"
    if not manage_py.exists():
        return "manage_tools.py not found in tools/."
    proc = await asyncio.create_subprocess_exec(
        sys.executable, str(manage_py), "sync-local-skills",
        cwd=str(WORKSPACE_DIR),
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, stderr = await proc.communicate()
    out = stdout.decode("utf-8", errors="replace").strip()
    err = stderr.decode("utf-8", errors="replace").strip()
    if proc.returncode != 0:
        return f"[SKILL SYNC FAILED (code {proc.returncode})]\n{err}\n{out}"
    return out or "[SKILL SYNC COMPLETE]"


@mcp.tool()
async def workstation_web_search(
    query: str,
    objective: str = "",
    days: int = 7,
    mode: str = "news",
) -> str:
    """
    Run parallel multi-engine web/news search across Exa + Tavily + Serper via tools/multi_search.py,
    deduplicating URLs and surfacing stories corroborated across multiple independent search engines.
    """
    try:
        if str(TOOLS_DIR) not in sys.path:
            sys.path.insert(0, str(TOOLS_DIR))
        import multi_search

        days_window = days if days > 0 else None
        result = await asyncio.to_thread(
            multi_search.multi_search_consensus,
            query,
            objective,
            days_window,
            mode,
            False,
            12,
        )
        return json.dumps(result, indent=2, ensure_ascii=False)
    except Exception as exc:
        return f"[MULTI-SEARCH ERROR] {exc}"


@mcp.tool()
async def workstation_fact_check(claim: str, days: int = 0) -> str:
    """
    Run Gate 0b multi-engine claim verification across Exa (official-source preferred) +
    Tavily (advanced) + Serper (+ Perplexity Sonar & live GitHub REST API when applicable),
    enforcing the >= 2 independent primary source domains rule.
    """
    try:
        if str(TOOLS_DIR) not in sys.path:
            sys.path.insert(0, str(TOOLS_DIR))
        import multi_search

        days_window = days if days > 0 else None
        result = await asyncio.to_thread(multi_search.fact_check_claim, claim, days_window)
        return json.dumps(result, indent=2, ensure_ascii=False)
    except Exception as exc:
        return f"[FACT-CHECK ERROR] {exc}"


@mcp.tool()
async def workstation_update_repos(check_only: bool = True) -> str:
    """
    Check or update all 107 curated developer tool repositories in parallel.
    When check_only=True, runs fast `git ls-remote` comparison; when False, repairs missing `.git`
    dirs, fast-forwards outdated clean repos, re-registers skills (incl. Hermes), and rebuilds the compact skill index.
    """
    manage_py = TOOLS_DIR / "manage_tools.py"
    if not manage_py.exists():
        return "manage_tools.py not found in tools/."
    subcmd = "check-updates" if check_only else "update"
    proc = await asyncio.create_subprocess_exec(
        sys.executable, str(manage_py), subcmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, stderr = await proc.communicate()
    out = stdout.decode("utf-8", errors="replace").strip()
    err = stderr.decode("utf-8", errors="replace").strip()
    if proc.returncode != 0:
        return f"[REPO UPDATE ERROR (code {proc.returncode})]\n{err}\n{out}"
    return out or "[REPO UPDATE COMPLETE]"


@mcp.tool()
async def workstation_security_audit(apply_safe_hardening: bool = False) -> str:
    """
    Run the workstation security auditor checking CVE-2026-70094 (AI IDE JS Debugger pre-trust RCE),
    Node.js CVE-2026-143945, zotero-mcp-server malware IOCs, risky third-party .vscode auto-exec configs,
    and skill exfiltration/zero-width smuggling patterns. When apply_safe_hardening=True, also applies
    safe IDE User settings hardening and quarantines risky third-party .vscode JSON files.
    """
    try:
        if str(TOOLS_DIR) not in sys.path:
            sys.path.insert(0, str(TOOLS_DIR))
        import security_auditor

        result = await asyncio.to_thread(
            security_auditor.apply_safe_hardening if apply_safe_hardening else security_auditor.run_full_security_audit
        )
        return json.dumps(result, indent=2, ensure_ascii=False)
    except Exception as exc:
        return f"[SECURITY AUDIT ERROR] {exc}"


@mcp.resource("skill://{skill_name}")
def skill_resource(skill_name: str) -> str:
    """MCP Resource exposing any bundled or indexed workstation SKILL.md runbook as skill://<name>."""
    path = _resolve_skill_file(skill_name)
    if path is None:
        return f"Skill '{skill_name}' not found in workstation skills index."
    return path.read_text(encoding="utf-8", errors="replace")[:32000]


if __name__ == "__main__":
    mcp.run()
