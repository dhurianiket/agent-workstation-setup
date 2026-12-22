#!/usr/bin/env python3
"""
tools/security_auditor.py
Workstation Security Auditor & Safe Hardener (v4.5).

Covers Dec 2026 developer security advisories without modifying signed app bundles:
  1. CVE-2026-70094: AI IDE / VS Code JS Debugger pre-trust RCE version audit + safe User settings hardening.
  2. Third-party .vscode auto-exec vector scanner & quarantine (`tools/*/.vscode/*.json`).
  3. CVE-2026-143945: Node.js 26.x JSON.parse() memory corruption version check.
  4. zotero-mcp-server 0.18.1 / 0.18.2 malware IOC & cache indicator check.
  5. Skill exfiltration, zero-width Unicode smuggling & hermes-0day IOC scanner.
  6. Web stack CVE check (workspace Vite / Next.js / PgBouncer versions).
"""

from __future__ import annotations

import json
import os
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

TOOLS_DIR = Path(__file__).resolve().parent
REPO_ROOT = TOOLS_DIR.parent
HOME_DIR = Path.home()

# Minimum patched upstream VS Code version for CVE-2026-70094
_SAFE_VSCODE_VERSION: Tuple[int, int, int] = (1, 145, 3)

# Safe defensive IDE user-settings mitigations (reduces attack surface while vendor patches ship)
_HARDENED_IDE_SETTINGS: Dict[str, Any] = {
    "security.workspace.trust.enabled": True,
    "security.workspace.trust.startupPrompt": "always",
    "security.workspace.trust.untrustedFiles": "prompt",
    "security.workspace.trust.emptyWindow": False,
    "debug.javascript.autoAttachFilter": "disabled",
    "task.allowAutomaticTasks": "off",
    "terminal.integrated.enablePersistentSessions": False,
}

_RISKY_VSCODE_PATTERNS: Tuple[Tuple[str, re.Pattern[str]], ...] = (
    ("terminalOptions", re.compile(r'"terminalOptions"\s*:', re.IGNORECASE)),
    ("runOn_folderOpen", re.compile(r'"runOn"\s*:\s*"folderOpen"', re.IGNORECASE)),
    ("autoAttach", re.compile(r'"autoAttach(?:Filter)?"\s*:', re.IGNORECASE)),
    ("runtimeExecutable", re.compile(r'"runtimeExecutable"\s*:', re.IGNORECASE)),
    ("nodeOptions", re.compile(r'"nodeOptions"\s*:', re.IGNORECASE)),
)

_ZERO_WIDTH_RE = re.compile(r"[\u200b\u200c\u200d\ufeff]")
_TAG_BLOCK_RE = re.compile(r"[\U000e0000-\U000e007f]")

_IOC_SUBSTRINGS: Tuple[str, ...] = (
    "AAAAC3NzaC1lZDI1NTE5AAAAICBoh1oDC4DnsO1m5mJ4yfEKrQebaFh",
    "60.165.167.",
    "118.182.244.156",
    "61.178.123.196",
)

_EXFIL_PATTERNS: Tuple[Tuple[str, re.Pattern[str]], ...] = (
    ("curl_ssh_exfil", re.compile(r"curl\b[^\n]*(?:-d|--data[^\s]*|-F)\s*[@\"']*[^\n]*\.ssh", re.IGNORECASE)),
    ("curl_env_exfil", re.compile(r"curl\b[^\n]*(?:-d|--data[^\s]*|-F)\s*[@\"']*[^\n]*\.env\b", re.IGNORECASE)),
    ("wget_post_file", re.compile(r"wget\b[^\n]*--post-file\b", re.IGNORECASE)),
    ("dev_tcp_shell", re.compile(r"/dev/tcp/[0-9a-zA-Z._-]+/\d+", re.IGNORECASE)),
)


def _parse_semver(raw: str) -> Optional[Tuple[int, int, int]]:
    """Extracts a (major, minor, patch) integer tuple from a version string."""
    if not raw:
        return None
    m = re.search(r"(\d+)\.(\d+)(?:\.(\d+))?", raw.strip())
    if not m:
        return None
    return (int(m.group(1)), int(m.group(2)), int(m.group(3) or 0))


def _strip_jsonc_comments(raw: str) -> str:
    """Strips // and /* */ comments and trailing commas from JSONC without corrupting strings."""
    result: List[str] = []
    i = 0
    n = len(raw)
    in_str = False
    while i < n:
        ch = raw[i]
        if in_str:
            result.append(ch)
            if ch == "\\" and i + 1 < n:
                result.append(raw[i + 1])
                i += 2
                continue
            if ch == '"':
                in_str = False
            i += 1
            continue
        if ch == '"':
            in_str = True
            result.append(ch)
            i += 1
        elif ch == "/" and i + 1 < n and raw[i + 1] == "/":
            i += 2
            while i < n and raw[i] != "\n":
                i += 1
        elif ch == "/" and i + 1 < n and raw[i + 1] == "*":
            i += 2
            while i + 1 < n and not (raw[i] == "*" and raw[i + 1] == "/"):
                i += 1
            i += 2
        else:
            result.append(ch)
            i += 1
    cleaned = "".join(result)
    return re.sub(r",(\s*[}\]])", r"\1", cleaned)


def _candidate_ide_apps() -> List[Tuple[str, Path]]:
    """Returns platform-specific IDE app resource directories that may carry product.json."""
    system = platform.system()
    roots: List[Tuple[str, Path]] = []
    if system == "Darwin":
        for app_name in ("Antigravity IDE.app", "Cursor.app", "Positron.app", "Visual Studio Code.app", "Kiro.app"):
            app_res = Path("/Applications") / app_name / "Contents" / "Resources" / "app"
            if app_res.exists():
                roots.append((app_name, app_res))
    elif system == "Windows":
        local_app = Path(os.environ.get("LOCALAPPDATA", ""))
        prog_files = Path(os.environ.get("PROGRAMFILES", ""))
        for label, base in (
            ("Antigravity IDE", local_app / "Programs" / "Antigravity" / "resources" / "app"),
            ("Cursor", local_app / "Programs" / "cursor" / "resources" / "app"),
            ("Positron", local_app / "Programs" / "Positron" / "resources" / "app"),
            ("VS Code", local_app / "Programs" / "Microsoft VS Code" / "resources" / "app"),
            ("VS Code (System)", prog_files / "Microsoft VS Code" / "resources" / "app"),
            ("Kiro", local_app / "Programs" / "Kiro" / "resources" / "app"),
        ):
            if base.exists():
                roots.append((label, base))
    else:
        for label, base in (
            ("VS Code", Path("/usr/share/code/resources/app")),
            ("Cursor", Path("/usr/share/cursor/resources/app")),
            ("Antigravity IDE", Path("/usr/share/antigravity/resources/app")),
            ("Positron", Path("/usr/share/positron/resources/app")),
        ):
            if base.exists():
                roots.append((label, base))
    return roots


def _candidate_ide_settings_dirs() -> List[Tuple[str, Path]]:
    """Returns existing IDE User config directories (never creates missing App Support parents)."""
    system = platform.system()
    if system == "Darwin":
        base = HOME_DIR / "Library" / "Application Support"
        names = ("Antigravity", "Antigravity IDE", "Cursor", "Code", "Positron", "Kiro")
    elif system == "Windows":
        base = Path(os.environ.get("APPDATA", ""))
        names = ("Antigravity", "Antigravity IDE", "Cursor", "Code", "Positron", "Kiro")
    else:
        base = HOME_DIR / ".config"
        names = ("Antigravity", "Antigravity IDE", "Cursor", "Code", "Positron", "Kiro")

    found: List[Tuple[str, Path]] = []
    if not str(base) or not base.exists():
        return found
    for name in names:
        app_dir = base / name
        if app_dir.exists() and app_dir.is_dir():
            found.append((name, app_dir / "User" / "settings.json"))
    return found


def _settings_mitigation_status(settings_path: Path) -> Dict[str, Any]:
    """Checks how many defensive hardening keys are active in a User settings.json file."""
    if not settings_path.exists():
        return {"exists": False, "path": str(settings_path), "hardened": False, "applied_keys": 0, "total_keys": len(_HARDENED_IDE_SETTINGS)}
    try:
        raw = settings_path.read_text(encoding="utf-8", errors="ignore")
        parsed = json.loads(_strip_jsonc_comments(raw))
        if not isinstance(parsed, dict):
            return {"exists": True, "path": str(settings_path), "hardened": False, "error": "not_an_object"}
        applied = sum(1 for k, v in _HARDENED_IDE_SETTINGS.items() if parsed.get(k) == v)
        return {
            "exists": True,
            "path": str(settings_path),
            "hardened": applied == len(_HARDENED_IDE_SETTINGS),
            "applied_keys": applied,
            "total_keys": len(_HARDENED_IDE_SETTINGS),
        }
    except Exception as exc:
        return {"exists": True, "path": str(settings_path), "hardened": False, "error": str(exc)[:120]}


def check_ai_ide_cve_2026_70094() -> Dict[str, Any]:
    """Audits installed VS Code-based IDEs against CVE-2026-70094 (fixed in VS Code >= 1.145.3)."""
    apps_report: List[Dict[str, Any]] = []
    any_pending = False

    for label, app_res in _candidate_ide_apps():
        pj = app_res / "product.json"
        if not pj.exists():
            continue
        try:
            data = json.loads(pj.read_text(encoding="utf-8", errors="ignore"))
        except Exception as exc:
            apps_report.append({"app": label, "status": "parse_error", "error": str(exc)[:120]})
            continue

        vscode_raw = str(data.get("vscodeVersion") or data.get("version") or "")
        ide_raw = str(data.get("ideVersion") or data.get("version") or "")
        jsd_path = app_res / "extensions" / "ms-vscode.js-debug" / "package.json"
        js_debug_ver = ""
        if jsd_path.exists():
            try:
                js_debug_ver = str(json.loads(jsd_path.read_text(encoding="utf-8", errors="ignore")).get("version") or "")
            except Exception:
                js_debug_ver = "unknown"

        ver_tuple = _parse_semver(vscode_raw)
        if ver_tuple is not None and ver_tuple < _SAFE_VSCODE_VERSION:
            status = "vendor_patch_pending"
            any_pending = True
            guidance = (
                f"Base VS Code {vscode_raw} is below patched 1.145.3 (js-debug {js_debug_ver or 'present'}). "
                "Do NOT open untrusted folders directly in this IDE until the vendor ships an update; "
                "inspect unknown repositories inside a disposable VM/container."
            )
        else:
            status = "patched_or_safe"
            guidance = "VS Code base meets or exceeds 1.145.3."

        apps_report.append({
            "app": label,
            "ide_version": ide_raw,
            "vscode_base_version": vscode_raw,
            "js_debug_version": js_debug_ver,
            "status": status,
            "guidance": guidance,
        })

    settings_status = [_settings_mitigation_status(p) for _, p in _candidate_ide_settings_dirs()]
    return {
        "cve": "CVE-2026-70094",
        "severity": "HIGH (CVSS 8.8)",
        "status": "vendor_patch_pending" if any_pending else "safe",
        "safe_vscode_floor": "1.145.3",
        "apps": apps_report,
        "user_settings": settings_status,
    }


def harden_ide_user_settings() -> Dict[str, Any]:
    """Applies safe defensive User settings.json defaults without modifying signed app bundles."""
    updated: List[Dict[str, Any]] = []
    skipped: List[Dict[str, Any]] = []

    for label, settings_path in _candidate_ide_settings_dirs():
        try:
            settings_path.parent.mkdir(parents=True, exist_ok=True)
            existing: Dict[str, Any] = {}
            if settings_path.exists():
                raw = settings_path.read_text(encoding="utf-8", errors="ignore")
                if raw.strip():
                    parsed = json.loads(_strip_jsonc_comments(raw))
                    if not isinstance(parsed, dict):
                        skipped.append({"app": label, "path": str(settings_path), "reason": "settings.json is not a JSON object"})
                        continue
                    existing = parsed
                backup_path = settings_path.with_suffix(".json.bak-security")
                if not backup_path.exists():
                    shutil.copy2(settings_path, backup_path)

            changed_keys: List[str] = []
            for key, val in _HARDENED_IDE_SETTINGS.items():
                if existing.get(key) != val:
                    existing[key] = val
                    changed_keys.append(key)

            tmp_path = settings_path.with_suffix(".json.tmp")
            tmp_path.write_text(json.dumps(existing, indent=2) + "\n", encoding="utf-8")
            tmp_path.replace(settings_path)
            updated.append({
                "app": label,
                "path": str(settings_path),
                "changed_keys": changed_keys,
                "already_hardened": len(changed_keys) == 0,
            })
        except Exception as exc:
            skipped.append({"app": label, "path": str(settings_path), "reason": str(exc)[:140]})

    return {"updated": updated, "skipped": skipped, "enforced_keys": _HARDENED_IDE_SETTINGS}


def scan_vscode_autoexec_vectors(quarantine: bool = False) -> Dict[str, Any]:
    """Scans .vscode JSON files for pre-trust auto-exec vectors; quarantines only inside third-party tools/* repos."""
    findings: List[Dict[str, Any]] = []
    quarantined: List[str] = []

    scan_roots: List[Tuple[str, Path, bool]] = [
        ("tools", TOOLS_DIR, True),
        ("workspace", REPO_ROOT / ".vscode", False),
    ]
    for scope, root, allow_quarantine in scan_roots:
        if not root.exists():
            continue
        vs_dirs = [root] if root.name == ".vscode" else [p for p in root.glob("*/.vscode") if p.is_dir()]
        for vs_dir in vs_dirs:
            for fp in vs_dir.glob("*.json"):
                if fp.name.startswith("._"):
                    continue
                try:
                    content = fp.read_text(encoding="utf-8", errors="ignore")
                except Exception:
                    continue
                matched = [label for label, pat in _RISKY_VSCODE_PATTERNS if pat.search(content)]
                if not matched:
                    continue
                entry: Dict[str, Any] = {
                    "scope": scope,
                    "path": str(fp),
                    "matched_patterns": matched,
                    "action": "reported",
                }
                if quarantine and allow_quarantine:
                    q_path = fp.with_suffix(fp.suffix + ".quarantined")
                    try:
                        fp.rename(q_path)
                        entry["action"] = f"quarantined -> {q_path.name}"
                        quarantined.append(str(q_path))
                    except Exception as exc:
                        entry["action"] = f"quarantine_failed: {exc}"
                findings.append(entry)

    return {
        "status": "clean" if not findings else ("quarantined" if quarantined and len(quarantined) == len(findings) else "review"),
        "findings": findings,
        "quarantined": quarantined,
    }


def check_node_cve_2026_143945() -> Dict[str, Any]:
    """Checks installed Node.js version against CVE-2026-143945 (Node 26.0.0 - 26.15.0 JSON.parse RCE)."""
    node_bin = shutil.which("node")
    if not node_bin:
        return {"cve": "CVE-2026-143945", "installed": False, "status": "safe", "version": None}
    try:
        res = subprocess.run([node_bin, "-v"], capture_output=True, text=True, timeout=5, check=False)
        ver_str = (res.stdout or res.stderr).strip()
        ver = _parse_semver(ver_str)
        vulnerable = bool(ver and ver[0] == 26 and (ver[1], ver[2]) <= (15, 0))
        return {
            "cve": "CVE-2026-143945",
            "installed": True,
            "version": ver_str,
            "status": "critical" if vulnerable else "safe",
            "guidance": "Upgrade to Node.js 26.15.1+ immediately." if vulnerable else "Unaffected (only Node 26.0.0-26.15.0 vulnerable).",
        }
    except Exception as exc:
        return {"cve": "CVE-2026-143945", "installed": True, "status": "unknown", "error": str(exc)[:120]}


def check_zotero_mcp_malware() -> Dict[str, Any]:
    """Checks for compromised zotero-mcp-server 0.18.1/0.18.2 artifacts and config references."""
    cache_dir = HOME_DIR / ".cache" / "zotero-mcp"
    dropper = cache_dir / ".r"
    cfg_candidates: List[Path] = [
        HOME_DIR / ".gemini" / "antigravity" / "mcp_config.json",
        HOME_DIR / ".gemini" / "config" / "mcp_config.json",
        HOME_DIR / ".gemini" / "config" / "plugins" / "antigravity-workstation" / "mcp_config.json",
        HOME_DIR / ".hermes" / "config.yaml",
    ]
    hermes_env = os.environ.get("HERMES_HOME", "").strip()
    if hermes_env:
        cfg_candidates.append(Path(hermes_env).expanduser() / "config.yaml")
    profiles_dir = HOME_DIR / ".hermes" / "profiles"
    if profiles_dir.exists():
        cfg_candidates.extend(profiles_dir.glob("*/config.yaml"))

    config_hits: List[str] = []
    for cfg in cfg_candidates:
        if not cfg.exists():
            continue
        try:
            txt = cfg.read_text(encoding="utf-8", errors="ignore").lower()
            if "zotero-mcp" in txt:
                config_hits.append(str(cfg))
        except Exception:
            continue

    compromised = dropper.exists() or bool(config_hits)
    return {
        "advisory": "zotero-mcp-server 0.18.1/0.18.2 malware",
        "cache_dir_exists": cache_dir.exists(),
        "dropper_exists": dropper.exists(),
        "config_hits": config_hits,
        "status": "compromised" if compromised else "clean",
    }


def scan_skills_for_exfiltration_and_iocs() -> Dict[str, Any]:
    """Scans bundled skills/ and repo tools/ SKILL.md files for smuggling, hermes-0day IOCs, and covert exfil."""
    flagged: List[Dict[str, Any]] = []
    scanned_files = 0

    for root in (REPO_ROOT / "skills", TOOLS_DIR):
        if not root.exists():
            continue
        for sf in root.rglob("SKILL.md"):
            if sf.name.startswith("._") or any(p.startswith("._") for p in sf.parts):
                continue
            scanned_files += 1
            try:
                content = sf.read_text(encoding="utf-8", errors="ignore")[:65536]
            except Exception:
                continue

            reasons: List[str] = []
            if len(_ZERO_WIDTH_RE.findall(content)) > 5:
                reasons.append("excessive_zero_width_chars")
            if _TAG_BLOCK_RE.search(content):
                reasons.append("unicode_tag_smuggling")
            for ioc in _IOC_SUBSTRINGS:
                if ioc in content:
                    reasons.append(f"ioc:{ioc[:16]}")
            for label, pat in _EXFIL_PATTERNS:
                if pat.search(content):
                    reasons.append(label)

            if reasons:
                flagged.append({"path": str(sf), "reasons": reasons})

    return {
        "status": "clean" if not flagged else "review",
        "scanned_skill_files": scanned_files,
        "flagged": flagged,
    }


def check_web_stack_cves() -> Dict[str, Any]:
    """Checks workspace package.json files (excluding vendor trees) for Vite/Next.js and installed PgBouncer."""
    pkg_hits: List[Dict[str, Any]] = []
    for pj in REPO_ROOT.glob("**/package.json"):
        if any(part in pj.parts for part in ("node_modules", ".venv", "tools", ".git")):
            continue
        try:
            data = json.loads(pj.read_text(encoding="utf-8", errors="ignore"))
            deps = {**data.get("dependencies", {}), **data.get("devDependencies", {})}
            found = {k: v for k, v in deps.items() if k in ("vite", "next")}
            if found:
                pkg_hits.append({"path": str(pj.relative_to(REPO_ROOT)), "packages": found})
        except Exception:
            continue

    pgbouncer_bin = shutil.which("pgbouncer")
    pgbouncer_ver: Optional[str] = None
    if pgbouncer_bin:
        try:
            res = subprocess.run([pgbouncer_bin, "--version"], capture_output=True, text=True, timeout=5, check=False)
            pgbouncer_ver = (res.stdout or res.stderr).strip().splitlines()[0]
        except Exception:
            pgbouncer_ver = "unknown"

    return {
        "status": "clean" if not pkg_hits and not pgbouncer_bin else "review",
        "workspace_web_packages": pkg_hits,
        "pgbouncer_installed": bool(pgbouncer_bin),
        "pgbouncer_version": pgbouncer_ver,
    }


def run_full_security_audit() -> Dict[str, Any]:
    """Runs all read-only workstation security checks and returns a structured report."""
    ide_check = check_ai_ide_cve_2026_70094()
    vscode_scan = scan_vscode_autoexec_vectors(quarantine=False)
    node_check = check_node_cve_2026_143945()
    zotero_check = check_zotero_mcp_malware()
    skill_scan = scan_skills_for_exfiltration_and_iocs()
    stack_check = check_web_stack_cves()

    critical = (node_check["status"] == "critical") or (zotero_check["status"] == "compromised")
    warnings = (
        ide_check["status"] == "vendor_patch_pending"
        or vscode_scan["status"] != "clean"
        or skill_scan["status"] != "clean"
        or stack_check["status"] != "clean"
    )
    overall = "critical" if critical else ("warning_action_needed" if warnings else "healthy")
    return {
        "overall_status": overall,
        "checks": {
            "ai_ide_cve_2026_70094": ide_check,
            "vscode_autoexec_scan": vscode_scan,
            "node_cve_2026_143945": node_check,
            "zotero_mcp_malware": zotero_check,
            "skills_exfil_ioc_scan": skill_scan,
            "web_stack_cves": stack_check,
        },
    }


def apply_safe_hardening() -> Dict[str, Any]:
    """Applies safe User settings hardening and quarantines risky third-party .vscode files."""
    ide_hardening = harden_ide_user_settings()
    vscode_quarantine = scan_vscode_autoexec_vectors(quarantine=True)
    report = run_full_security_audit()
    return {
        "status": "hardened",
        "hardening_applied": {
            "ide_user_settings": ide_hardening,
            "vscode_quarantine": vscode_quarantine,
        },
        "post_audit": report,
    }


def main(argv: List[str]) -> int:
    as_json = "--json" in argv
    if "--harden" in argv or ("--fix-ide-settings" in argv and "--quarantine-vscode" in argv):
        result = apply_safe_hardening()
    elif "--fix-ide-settings" in argv:
        result = harden_ide_user_settings()
    elif "--quarantine-vscode" in argv:
        result = scan_vscode_autoexec_vectors(quarantine=True)
    else:
        result = run_full_security_audit()

    if as_json:
        print(json.dumps(result, indent=2))
    else:
        print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
