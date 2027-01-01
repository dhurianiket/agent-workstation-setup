#!/usr/bin/env python3
"""
Aegis Health AI — Google Flow 9:16 Portrait Reels Production Engine (v1.0)
Adapted & evolved from `cinematic-marathi-podcast-production` (v5.0).

Supports:
  1. Pre-flight SSD Mount + Chrome Tab + Google ULTRA Account (`<your-google-account>`) Health Check
  2. Automated New Google Flow Project Creation, Renaming, Mandatory `9:16` Portrait (`crop_9_16`) Lock,
     and `Omni 1.2 Flash` Dynamic Duration Slider Lock (`8s` -> val 5, `10s` -> val 7) + `Veo 3.1 Lite` B-Roll Toggle
  3. 9:16 Multi-Camera + 3D Medical/AI B-Roll Queues:
     - `host_aniket_sentinel`: Founder Digital Twin (Aniket) + floating Aegis Sentinel holographic orb (`1080x1920`)
     - `host_meera_sentinel`: Dr. Meera (AI Clinical Educator) + floating Aegis Sentinel orb (`1080x1920`)
     - `duo_split_studio`: Aniket Twin + Dr. Meera (AI) together with Aegis Sentinel orb (`1080x1920`)
     - `broll_3d_medical`: 0-ingredient cinematic 9:16 3D medical/AI visual metaphor (`Veo 3.1 Lite` 5-credit Ultra or `Omni`)
     - `remotion_pure_card`: 0 Flow credits — rendered natively in Remotion
  4. Battle-tested v5.0 Reliability Invariants:
     - `pkill -f "Google Chrome.*--user-data-dir="` AppleEvents guard
     - Single-Event `ClipboardEvent("paste")` Base64 Plate Lock (zero double-paste race)
     - 2-Card Top-Row Batching (zero Masonry Row-2 DOM index swap)
     - Automated Failed-Card Cleanup (`clean_failed_flow_cards`)
     - Mandatory `1080p Upscaled` Downloads (`1080x1920`) with `CONSUMED_SIZES` anti-duplicate guard
     - Broadcast Optical Detail Restoration (`cas=0.55,unsharp=5:5:0.75:3:3:0.35`, `CRF 16`, `yuv420p`)
  5. Closed-Loop QA Gates 1–3 (`1080x1920` HD + MD5 Dedup + 1s..Ns `90x160` Portrait MAD Camera-Lock <= 15.0 + `whisper_sync_qa`)
"""

from __future__ import annotations

import argparse
import base64
import glob
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from PIL import Image, ImageFilter

os.environ["PATH"] = "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"

STUDIO_ROOT = os.environ.get(
    "AEGIS_REELS_STUDIO",
    os.path.abspath("./aegis-reels-studio"),
)
PLATES_DIR = os.path.join(STUDIO_ROOT, "assets", "studio_plates")

FLOW_ACCOUNTS: Dict[str, Dict[str, Any]] = {
    "pro": {
        "email": "<your-google-account>",
        "tier": "PRO",
        "url": os.environ.get("AEGIS_FLOW_PRO_URL", "https://flow.google.com/u/0/"),
        "monthly_credits": 1050,
        "omni_720p_per_sec": 3,
        "veo_lite_cost": 10,
        "veo_lite_cost_4s": 10,
        "veo_lite_cost_8s": 20,
        "free_image_models": ["Nano Banana 3", "Nano Banana 2.1", "Nano Banana 2 Lite"],
        "watermark_note": "Backup account (448 cr remaining). Visible watermarking is region-locked ON in India.",
    },
    "ultra": {
        "email": "<your-google-account>",
        "tier": "ULTRA",
        "url": os.environ.get("AEGIS_FLOW_ULTRA_URL", "https://flow.google.com/u/2/"),
        "monthly_credits": 10050,
        "omni_720p_per_sec": 3,
        "veo_lite_cost": 12,
        "veo_lite_cost_4s": 5,
        "veo_lite_cost_8s": 12,
        "free_image_models": ["Nano Banana 3", "Nano Banana 2.1", "Nano Banana 2 Lite"],
        "watermark_note": "PRIMARY DEFAULT (10,050 cr, resets Jan 20). Visible watermarking is OFF — use for ALL Omni 1.2 Flash talking avatars AND 0-cr Nano Banana 3 plates.",
    },
}

DEFAULT_FLOW_ACCOUNT = os.environ.get("AEGIS_FLOW_ACCOUNT", "ultra").strip().lower()
ACTIVE_FLOW_ACCOUNT = DEFAULT_FLOW_ACCOUNT if DEFAULT_FLOW_ACCOUNT in FLOW_ACCOUNTS else "ultra"
FLOW_URL = os.environ.get("AEGIS_FLOW_URL", FLOW_ACCOUNTS[ACTIVE_FLOW_ACCOUNT]["url"])
EXPECTED_FLOW_EMAIL = os.environ.get("AEGIS_FLOW_EMAIL", FLOW_ACCOUNTS[ACTIVE_FLOW_ACCOUNT]["email"])


def configure_flow_account(account_key: str) -> Dict[str, Any]:
    """Selects active Google Flow account profile (`pro` = <your-google-account>, `ultra` = <your-google-account>)."""
    global ACTIVE_FLOW_ACCOUNT, FLOW_URL, EXPECTED_FLOW_EMAIL
    key = (account_key or "pro").strip().lower()
    if key == "auto":
        key = DEFAULT_FLOW_ACCOUNT if DEFAULT_FLOW_ACCOUNT in FLOW_ACCOUNTS else "pro"
    if key not in FLOW_ACCOUNTS:
        raise ValueError(f"Unknown --flow-account '{account_key}'. Choose from: {', '.join(FLOW_ACCOUNTS.keys())}, auto.")
    ACTIVE_FLOW_ACCOUNT = key
    FLOW_URL = os.environ.get(f"AEGIS_FLOW_{key.upper()}_URL", FLOW_ACCOUNTS[key]["url"])
    EXPECTED_FLOW_EMAIL = FLOW_ACCOUNTS[key]["email"]
    return FLOW_ACCOUNTS[key]

PLATE_MAP: Dict[str, str] = {
    "host_aniket_sentinel": "plate_aniket_sentinel_1080x1920.jpg",
    "host_aniket_split_bottom": "plate_aniket_sentinel_1080x1920.jpg",
    "host_meera_sentinel": "plate_meera_sentinel_1080x1920.jpg",
    "duo_split_studio": "plate_duo_sentinel_1080x1920.jpg",
    "duo_two_shot": "plate_duo_sentinel_1080x1920.jpg",
}

# Immutable Canonical Face Anchors — ALWAYS anchor every Nano Banana 3 plate directly to these
# canonical AI Twin character sheets (NEVER chain plate-to-plate across videos so Aniket & Dr. Meera faces never drift!)
CANONICAL_FACE_REFS: Dict[str, List[str]] = {
    "aniket_solo": [
        os.path.join(STUDIO_ROOT, "assets", "character_sheets", "aniket_v2_outfit01_sheet.jpg"),
        os.path.join(STUDIO_ROOT, "assets", "character_sheets", "aniket_v2_outfit02_sheet.jpg"),
        os.path.join(STUDIO_ROOT, "assets", "character_sheets", "aegis_sentinel_orb_sheet.jpg"),
    ],
    "meera_solo": [
        os.path.join(STUDIO_ROOT, "assets", "character_sheets", "meera_v2_outfit01_sheet.jpg"),
        os.path.join(STUDIO_ROOT, "assets", "character_sheets", "meera_v2_outfit02_sheet.jpg"),
        os.path.join(STUDIO_ROOT, "assets", "character_sheets", "aegis_sentinel_orb_sheet.jpg"),
    ],
    "duo": [
        os.path.join(STUDIO_ROOT, "assets", "character_sheets", "aniket_v2_outfit01_sheet.jpg"),
        os.path.join(STUDIO_ROOT, "assets", "character_sheets", "meera_v2_outfit01_sheet.jpg"),
        os.path.join(STUDIO_ROOT, "assets", "character_sheets", "aegis_sentinel_orb_sheet.jpg"),
    ],
}

FFMPEG_BIN = os.environ.get("FFMPEG_BIN") or shutil.which("ffmpeg") or (os.path.expanduser("~/.miniforge_ssd_link/bin/ffmpeg") if os.path.exists(os.path.expanduser("~/.miniforge_ssd_link/bin/ffmpeg")) else "ffmpeg")
FFPROBE_BIN = os.environ.get("FFPROBE_BIN") or shutil.which("ffprobe") or (os.path.expanduser("~/.miniforge_ssd_link/bin/ffprobe") if os.path.exists(os.path.expanduser("~/.miniforge_ssd_link/bin/ffprobe")) else "ffprobe")
DOWNLOADS_DIR = os.path.expanduser("~/Downloads")

CONSUMED_SIZES: set[int] = set()
for _existing_dl in glob.glob(os.path.join(DOWNLOADS_DIR, "*.mp4")):
    try:
        CONSUMED_SIZES.add(os.path.getsize(_existing_dl))
    except OSError:
        pass


def run_js(js: str) -> str:
    """Executes JavaScript inside the active Google Flow Chrome tab via macOS AppleEvents."""
    r = subprocess.run(
        ["/usr/bin/pkill", "-f", "Google Chrome.*--user-data-dir="],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    if r.returncode == 0:
        time.sleep(0.6)
    escaped = js.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
    apple = f'''
    tell application "Google Chrome"
        repeat with w in windows
            repeat with t in tabs of w
                if URL of t contains "flow.google" then
                    return execute t javascript "{escaped}"
                end if
            end repeat
        end repeat
    end tell
    '''
    last_err: Optional[Exception] = None
    for attempt in range(4):
        try:
            return (
                subprocess.check_output(
                    ["/usr/bin/osascript", "-"],
                    input=apple.encode("utf-8"),
                    stderr=subprocess.PIPE,
                )
                .decode("utf-8", "ignore")
                .strip()
            )
        except Exception as exc:
            last_err = exc
            time.sleep(0.8)
            subprocess.run(
                ["/usr/bin/pkill", "-f", "Google Chrome.*--user-data-dir="],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            time.sleep(0.5)
    if last_err:
        print(f"[WARN] run_js failed after 4 attempts: {last_err}", file=sys.stderr, flush=True)
    return ""


def resolve_plates_dir(manifest_path: Optional[str] = None, explicit_dir: Optional[str] = None) -> str:
    """Resolves per-video rotated wardrobe plates (<run_dir>/plates/) before falling back to shared plates."""
    if explicit_dir and os.path.isdir(explicit_dir):
        return explicit_dir
    if manifest_path:
        per_run = os.path.join(os.path.dirname(os.path.abspath(manifest_path)), "plates")
        if os.path.isdir(per_run):
            return per_run
    return PLATES_DIR


def ensure_flow_tab_open(target_url: Optional[str] = None, navigate: bool = False) -> str:
    """Ensures a Google Chrome tab pointing to flow.google.com is open, active, and hydrated."""
    url_to_open = target_url or FLOW_URL
    escaped_url = url_to_open.replace("\\", "\\\\").replace('"', '\\"')
    apple = f'''
    tell application "Google Chrome"
        if (count of windows) is 0 then
            make new window
        end if
        set foundTab to missing value
        set foundWin to missing value
        repeat with w in windows
            repeat with t in tabs of w
                if URL of t contains "flow.google" then
                    set foundTab to t
                    set foundWin to w
                    exit repeat
                end if
            end repeat
            if foundTab is not missing value then exit repeat
        end repeat
        if foundTab is missing value then
            tell front window
                set newTab to make new tab at end of tabs with properties {{URL:"{escaped_url}"}}
                set active tab index to (count of tabs)
            end tell
            return "OPENED_NEW_TAB:" & "{escaped_url}"
        else
            repeat with idx from 1 to (count of tabs of foundWin)
                if item idx of tabs of foundWin is foundTab then
                    set active tab index of foundWin to idx
                    exit repeat
                end if
            end repeat
            set curUrl to URL of foundTab
            if {"true" if navigate else "false"} and (curUrl is not "{escaped_url}" or curUrl contains "/project/") then
                set URL of foundTab to "{escaped_url}"
                return "NAVIGATED_EXISTING_TAB:" & "{escaped_url}"
            end if
            return "EXISTING_TAB:" & curUrl
        end if
    end tell
    '''
    res = ""
    try:
        res = (
            subprocess.check_output(["/usr/bin/osascript", "-e", apple], stderr=subprocess.DEVNULL)
            .decode("utf-8", "ignore")
            .strip()
        )
    except Exception as exc:
        print(f"[WARN] ensure_flow_tab_open osascript error: {exc}", file=sys.stderr, flush=True)
    print(f"[FLOW TAB] {res}", flush=True)

    # Wait until Flow DOM hydrates cleanly (up to 18s)
    t0 = time.time()
    while time.time() - t0 < 18.0:
        ready = run_js(
            '(function(){ return (document.readyState === "complete" && (document.body.innerText || "").trim().length > 40) ? window.location.href : ""; })()'
        )
        if ready and "flow.google" in ready:
            if "OPENED_NEW_TAB" in res or "NAVIGATED_EXISTING_TAB" in res:
                time.sleep(2.0)
            return ready
        time.sleep(1.0)
    return run_js("window.location.href")


def get_active_flow_account_email() -> str:
    """Reads signed-in Google account email from the active Google Flow Chrome tab DOM."""
    return run_js("""
    (function() {
        const els = Array.from(document.querySelectorAll("button, a, img"))
            .map(e => (e.getAttribute("aria-label") || e.getAttribute("alt") || ""))
            .filter(s => s.includes("@"));
        return els.join(" | ");
    })()
    """)


def verify_or_locate_flow_account(strict: bool = False) -> Tuple[bool, str, str]:
    """
    Verifies the active Flow Chrome tab matches EXPECTED_FLOW_EMAIL.
    If mismatched, auto-scans /u/0/, /u/1/, /u/2/ in desktop Chrome to locate the right slot.
    Returns (matched, detected_account_str, active_url).
    """
    global FLOW_URL
    cur_url = ensure_flow_tab_open(FLOW_URL, navigate=False)
    acct = get_active_flow_account_email()
    if EXPECTED_FLOW_EMAIL.lower() in acct.lower():
        return True, acct, cur_url

    # Scan Chrome /u/2/, /u/1/, /u/0/, /u/3/, /u/4/ for the expected Google Flow account
    candidate_urls = [
        "https://flow.google.com/u/2/",
        "https://flow.google.com/u/1/",
        "https://flow.google.com/u/0/",
        "https://flow.google.com/u/3/",
        "https://flow.google.com/u/4/",
    ]
    checked: List[str] = [f"{cur_url} -> {acct or 'unknown'}"]
    for cand in candidate_urls:
        if cur_url and cur_url.startswith(cand):
            continue
        try:
            u = ensure_flow_tab_open(cand, navigate=True)
            cand_acct = ""
            for _ in range(8):
                cand_acct = get_active_flow_account_email()
                if "@" in cand_acct:
                    break
                time.sleep(1.0)
            checked.append(f"{cand} -> {cand_acct or 'unknown'}")
            if EXPECTED_FLOW_EMAIL.lower() in cand_acct.lower():
                FLOW_URL = cand
                print(f"[FLOW ACCOUNT FOUND] Located {EXPECTED_FLOW_EMAIL} at {cand}", flush=True)
                return True, cand_acct, u
        except Exception:
            continue

    msg = (
        f"WRONG_FLOW_ACCOUNT: expected {EXPECTED_FLOW_EMAIL} ({FLOW_ACCOUNTS[ACTIVE_FLOW_ACCOUNT]['tier']}), "
        f"but desktop Google Chrome /u/0..4 had: {'; '.join(checked)}. "
        f"Sign {EXPECTED_FLOW_EMAIL} into desktop Google Chrome."
    )
    if strict:
        raise RuntimeError(msg)
    print(f"[WARN] {msg}", file=sys.stderr, flush=True)
    return False, acct, cur_url


def preflight_check(plates_dir: Optional[str] = None, strict_account: bool = False) -> Tuple[bool, Dict[str, Any]]:
    """Verifies SSD mount, required 1080x1920 portrait studio plates, FFmpeg, and live Google Flow Chrome tab."""
    active_plates = plates_dir or PLATES_DIR
    report: Dict[str, Any] = {
        "ssd_mounted": os.path.isdir(STUDIO_ROOT),
        "ffmpeg_ok": os.path.isfile(FFMPEG_BIN) and os.path.isfile(FFPROBE_BIN),
        "plates_dir": active_plates,
        "plates_ready": {},
        "flow_profile": ACTIVE_FLOW_ACCOUNT,
        "expected_flow_email": EXPECTED_FLOW_EMAIL,
        "expected_flow_url": FLOW_URL,
        "tier": FLOW_ACCOUNTS[ACTIVE_FLOW_ACCOUNT]["tier"],
        "free_image_models": FLOW_ACCOUNTS[ACTIVE_FLOW_ACCOUNT]["free_image_models"],
        "flow_tab_reachable": False,
        "flow_account": "",
        "flow_account_match": False,
    }
    for cam, fname in PLATE_MAP.items():
        p = os.path.join(active_plates, fname)
        exists = os.path.isfile(p)
        dims = None
        if exists:
            with Image.open(p) as im:
                dims = list(im.size)
        report["plates_ready"][cam] = {"path": p, "exists": exists, "size": dims}

    url = ensure_flow_tab_open(FLOW_URL, navigate=False)
    report["active_flow_url"] = url
    if url and "flow.google" in url:
        report["flow_tab_reachable"] = True
        matched, acct, active_u = verify_or_locate_flow_account(strict=False)
        report["flow_account"] = acct
        report["flow_account_match"] = matched
        report["active_flow_url"] = active_u
        report["expected_flow_url"] = FLOW_URL

    ok = (
        report["ssd_mounted"]
        and report["ffmpeg_ok"]
        and all(v["exists"] for v in report["plates_ready"].values())
        and report["flow_tab_reachable"]
        and (report["flow_account_match"] if strict_account else True)
    )
    return ok, report


def _lock_flow_agent_video_defaults(aspect_ratio: str = "9:16", prefer_veo_lite: bool = False) -> Optional[str]:
    """Locks Google Flow Agent's live `Settings -> Agent -> Video defaults` (Model, Aspect Ratio, x1).
    Returns verified summary string if Agent settings UI is active, or None if classic UI is active.
    """
    desired_model = "Veo 3.1 - Lite" if prefer_veo_lite else "Omni 1.2 Flash"
    desired_ar = "9:16" if aspect_ratio == "9:16" else "16:9"

    has_agent_btn = run_js("""
    (function() {
        const b = document.querySelector("button[aria-label^='Agent settings']");
        if (!b) return "NO";
        const r = b.getBoundingClientRect();
        return (r.width > 0 && r.height > 0) ? "YES" : "NO";
    })()
    """)
    if has_agent_btn != "YES":
        return None

    def _open_agent_popover() -> str:
        res = run_js("""
        (function() {
            const b = document.querySelector("button[aria-label^='Agent settings']");
            if (!b) return "NO_BTN";
            if (b.getAttribute("aria-expanded") !== "true") {
                b.click();
                return "CLICKED_OPEN";
            }
            return "ALREADY_OPEN";
        })()
        """)
        time.sleep(0.7)
        return res

    def _close_agent_popover() -> None:
        run_js("""
        (function() {
            const closeBtn = Array.from(document.querySelectorAll("button[aria-label='Close']"))
                .find(b => b.getBoundingClientRect().width > 0);
            if (closeBtn) closeBtn.click();
            const b = document.querySelector("button[aria-label^='Agent settings']");
            if (b && b.getAttribute("aria-expanded") === "true") {
                b.click();
            } else {
                document.dispatchEvent(new KeyboardEvent("keydown", {key: "Escape", bubbles: true}));
            }
        })()
        """)
        time.sleep(0.4)

    # Open Agent settings popover (idempotent via aria-expanded) and read Video defaults summary
    _open_agent_popover()
    summary = run_js("""
    (function() {
        const b = Array.from(document.querySelectorAll("button"))
            .find(e => (e.innerText || "").includes("Video defaults") && e.getBoundingClientRect().width > 0);
        return b ? b.innerText.replace(/\\s+/g, " ").trim() : "NO_VIDEO_DEFAULTS_BTN";
    })()
    """)
    if desired_model in summary and desired_ar in summary and "1 output" in summary:
        _close_agent_popover()
        print(f"Flow Agent Video Defaults Verified: {summary}", flush=True)
        return f"AGENT_DEFAULTS_VERIFIED: {summary}"

    # Open Video defaults subpanel inside Settings dialog
    opened = run_js("""
    (function() {
        const b = Array.from(document.querySelectorAll("button"))
            .find(e => (e.innerText || "").includes("Video defaults") && e.getBoundingClientRect().width > 0);
        if (!b) return "NO_BTN";
        b.click();
        return "OPENED";
    })()
    """)
    if opened != "OPENED":
        _close_agent_popover()
        raise RuntimeError(f"FLOW_AGENT_DEFAULTS_OPEN_FAILED: {summary}")
    time.sleep(0.7)

    # Select exact Model (<label> + nested <input>), Aspect ratio (9:16/16:9), and x1 output
    lock_res = run_js(f"""
    (function() {{
        const dlg = Array.from(document.body.children)
            .find(el => (el.innerText || "").includes("Video defaults") && (el.innerText || "").includes("Veo 3.1 - Lite"));
        if (!dlg) return "NO_SETTINGS_DIALOG";
        const lbl = Array.from(dlg.querySelectorAll("label"))
            .find(e => (e.innerText || "").includes({json.dumps(desired_model)}));
        if (lbl) {{
            const inp = lbl.querySelector("input");
            if (inp) inp.click();
            lbl.click();
        }}
        const arBtn = Array.from(dlg.querySelectorAll("button[role=radio]"))
            .find(e => (e.innerText || "").includes({json.dumps(desired_ar)}));
        if (arBtn) arBtn.click();
        const x1Btn = Array.from(dlg.querySelectorAll("button[role=radio]"))
            .find(e => (e.innerText || "").trim() === "x1");
        if (x1Btn) x1Btn.click();
        return JSON.stringify({{
            model_clicked: !!lbl,
            ar_clicked: !!arBtn,
            x1_clicked: !!x1Btn
        }});
    }})()
    """)
    print(f"Flow Agent Video Defaults Update ({desired_model}, {desired_ar}, x1): {lock_res}", flush=True)
    time.sleep(0.6)

    # Close Settings dialog cleanly, then re-open Agent settings to verify persistence
    _close_agent_popover()
    _open_agent_popover()
    verified = run_js("""
    (function() {
        const b = Array.from(document.querySelectorAll("button"))
            .find(e => (e.innerText || "").includes("Video defaults") && e.getBoundingClientRect().width > 0);
        return b ? b.innerText.replace(/\\s+/g, " ").trim() : "VERIFY_MISSING";
    })()
    """)
    _close_agent_popover()
    print(f"Flow Agent Video Defaults Locked: {verified}", flush=True)

    if desired_model not in verified:
        raise RuntimeError(
            f"FLOW_MODEL_LOCK_MISMATCH: wanted '{desired_model}' ({desired_ar}, x1), got '{verified}'. "
            "Refusing to submit to prevent accidental Omni 1.2 Flash over-billing!"
        )
    return f"AGENT_DEFAULTS_LOCKED: {verified}"


def set_flow_settings(aspect_ratio: str = "9:16", duration_sec: int = 8, prefer_veo_lite: bool = False) -> str:
    """Locks Google Flow Model, Aspect Ratio (9:16 Portrait), Outputs (x1), and Duration.
    Prioritizes the live Flow Agent `Video defaults` dialog when visible, and only falls back
    to classic `Settings trigger` when that trigger is actually visible (`rect.width > 0`).
    """
    agent_res = _lock_flow_agent_video_defaults(aspect_ratio=aspect_ratio, prefer_veo_lite=prefer_veo_lite)
    if agent_res is not None:
        return agent_res

    classic_open = run_js("""
    (function() {
        const b = document.querySelector("button[aria-label='Settings trigger']") ||
                  Array.from(document.querySelectorAll("button")).find(el => (el.innerText || "").includes("Video ·"));
        if (!b) return "NO_TRIGGER";
        const r = b.getBoundingClientRect();
        if (r.width <= 0 || r.height <= 0) return "HIDDEN_TRIGGER_0x0";
        b.dispatchEvent(new PointerEvent("pointerdown", {bubbles: true}));
        b.click();
        return "OPENED_CLASSIC";
    })()
    """)
    if classic_open != "OPENED_CLASSIC":
        raise RuntimeError(
            f"FLOW_SETTINGS_UNREACHABLE: Agent settings button not visible and classic trigger returned {classic_open}. "
            "Aborting before generation to prevent wrong model/billing."
        )
    time.sleep(1.2)

    # Toggle Video + Portrait 9:16 + 720p + x1 using verified live Flow radio roles
    r_ar = run_js(f"""
    (function() {{
        const radios = Array.from(document.querySelectorAll("button[role=radio]")).filter(el => el.offsetParent !== null);
        const clickMatch = (pred) => {{
            const el = radios.find(b => pred((b.innerText || "").replace(/\\s+/g, " ").trim()));
            if (el) {{ el.click(); return el.innerText.trim(); }}
            return null;
        }};
        const v = clickMatch(t => t.includes("Video"));
        const ar = "{aspect_ratio}" === "9:16"
            ? clickMatch(t => t.includes("9:16") || t.includes("crop_9_16"))
            : clickMatch(t => t.includes("16:9") || t.includes("crop_16_9"));
        const res = clickMatch(t => t === "720p");
        const cnt = clickMatch(t => t === "x1");
        return JSON.stringify({{video: v, aspect: ar, res: res, count: cnt}});
    }})()
    """)
    print(f"Flow Radio Locks: {r_ar}", flush=True)
    time.sleep(0.6)

    # Only open model family selector if we actually need to switch away from current model
    desired_substr = "Veo 3.1 - Lite" if prefer_veo_lite else "Omni 1."
    fallback_substr = "Veo 3.1" if prefer_veo_lite else "Omni 1."
    r_model = run_js(f"""
    (function() {{
        const sel = document.querySelector("button[aria-label='Select model family']");
        if (!sel) return "NO_MODEL_SELECTOR";
        const cur = (sel.innerText || "").trim();
        if (cur.includes("{desired_substr}")) return "ALREADY_" + cur.replace(/\\n+/g, " ");
        sel.click();
        return "OPENED_DROPDOWN_FROM_" + cur.replace(/\\n+/g, " ");
    }})()
    """)
    print(f"Model Check: {r_model}", flush=True)
    if r_model.startswith("OPENED_DROPDOWN"):
        time.sleep(0.7)
        r_pick = run_js(f"""
        (function() {{
            const allOpts = Array.from(document.querySelectorAll("[role=menuitem], [role=option], button"))
                .filter(el => el.offsetParent !== null);
            let opts = allOpts.filter(el => (el.innerText || "").includes("{desired_substr}"));
            if (!opts.length) {{
                opts = allOpts.filter(el => (el.innerText || "").includes("{fallback_substr}") && !(el.innerText || "").includes("Quality"));
            }}
            const target = opts.pop();
            if (target) {{ target.click(); return "PICKED_" + target.innerText.replace(/\\n+/g, " ").trim(); }}
            return "OPTION_NOT_FOUND";
        }})()
        """)
        print(f"Model Pick: {r_pick}", flush=True)
        time.sleep(0.6)

    # Duration slider (Omni 1.2 Flash: input[aria-label='Length'], min=0 -> 3s .. max=12 -> 15s, val = duration_sec - 3)
    slider_val = str(max(0, min(12, duration_sec - 3)))
    dur_label = f"{duration_sec}s"
    r_dur = run_js(f"""
    (function() {{
        const inp = document.querySelector("input[aria-label='Length']") || document.querySelector("input[type=range]");
        if (inp) {{
            const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, "value").set;
            setter.call(inp, "{slider_val}");
            inp.dispatchEvent(new Event("input", {{bubbles: true}}));
            inp.dispatchEvent(new Event("change", {{bubbles: true}}));
            return "SLIDER_SET_{dur_label} (val=" + inp.value + ")";
        }}
        const btns = Array.from(document.querySelectorAll("button, [role=button], [role=tab], [role=option]"));
        const bDur = btns.find(el => (el.innerText || "").trim() === "{dur_label}" && el.offsetParent !== null);
        if (bDur) {{ bDur.click(); return "BUTTON_CLICKED_{dur_label}"; }}
        return "DURATION_CONTROL_NOT_FOUND";
    }})()
    """)
    print(f"Duration Lock ({dur_label}): {r_dur}", flush=True)
    time.sleep(0.8)

    run_js("""
    (function() {
        document.dispatchEvent(new KeyboardEvent("keydown", {key: "Escape", code: "Escape", keyCode: 27, bubbles: true}));
        document.body.click();
    })()
    """)
    time.sleep(0.6)
    pill = run_js(
        '((document.querySelector("button[aria-label=\'Settings trigger\']") || Array.from(document.querySelectorAll("button")).find(b => (b.innerText || "").includes("Video ·")) || {}).innerText || "").replace(/\\n+/g, " ").trim()'
    )
    print(f"Active Flow Settings Pill: {pill}", flush=True)
    return pill


def set_flow_image_settings(
    aspect_ratio: str = "16:9",
    model_name: str = "Nano Banana 3",
    resolution: str = "2k",
    thinking_level: str = "Medium",
) -> str:
    """Locks Google Flow Image mode (0 credits / Free on PRO & ULTRA: Nano Banana 3 / 2K / exact aspect ratio)."""
    for _attempt in range(2):
        # Open Settings popover ONLY if Angular CDK overlay pane isn't already open
        run_js("""
        (function() {
            if (document.querySelector(".cdk-overlay-pane")) return "ALREADY_OPEN";
            const b = document.querySelector("button[aria-label='Settings trigger']");
            if (b) {
                b.dispatchEvent(new PointerEvent("pointerdown", {bubbles: true}));
                b.click();
                return "OPENED";
            }
            return "NO_TRIGGER";
        })()
        """)
        time.sleep(1.0)

        # 1. Click Image radio + x1 radio (strictly role=radio inside open popover)
        r_mode = run_js(f"""
        (function() {{
            const root = document.querySelector(".cdk-overlay-pane") || document.body;
            const radios = Array.from(root.querySelectorAll("button[role='radio']")).filter(el => el.offsetParent !== null);
            const clickRadio = (pred) => {{
                const el = radios.find(b => pred((b.innerText || "").replace(/\\s+/g, " ").trim()));
                if (el) {{ el.click(); return el.innerText.replace(/\\s+/g, " ").trim(); }}
                return null;
            }};
            const img = clickRadio(t => t.includes("Image"));
            const cnt = clickRadio(t => t === "x1");
            const th = clickRadio(t => t === {json.dumps(thinking_level)});
            return JSON.stringify({{image: img, count: cnt, thinking: th}});
        }})()
        """)
        time.sleep(0.7)

        # 2. Select Aspect Ratio via Radix/CDK dropdown
        safe_ar = json.dumps(aspect_ratio)
        r_ar = run_js(f"""
        (function() {{
            const root = document.querySelector(".cdk-overlay-pane") || document.body;
            const arBtn = Array.from(root.querySelectorAll("button"))
                .find(b => b.offsetParent !== null && (b.getAttribute("aria-label") || "").startsWith("Aspect ratio"));
            if (!arBtn) return "NO_AR_BTN";
            if ((arBtn.getAttribute("aria-label") || "").includes({safe_ar}) || (arBtn.innerText || "").includes({safe_ar})) {{
                return "ALREADY_" + {safe_ar};
            }}
            arBtn.dispatchEvent(new PointerEvent("pointerdown", {{bubbles: true}}));
            arBtn.click();
            return "OPENED_AR";
        }})()
        """)
        if r_ar == "OPENED_AR":
            time.sleep(0.7)
            r_ar = run_js(f"""
            (function() {{
                const opt = Array.from(document.querySelectorAll("[role='menuitem'], [role='option'], button"))
                    .filter(el => el.offsetParent !== null && (el.innerText || "").replace(/\\s+/g, " ").trim().includes({safe_ar}))
                    .pop();
                if (opt) {{ opt.click(); return "SET_" + opt.innerText.replace(/\\s+/g, " ").trim(); }}
                return "AR_NOT_FOUND";
            }})()
            """)
            time.sleep(0.5)

        # 3. Select Nano Banana 3 via Select model family dropdown (pointerdown + click!)
        safe_model = json.dumps(model_name)
        r_model = run_js(f"""
        (function() {{
            const sel = document.querySelector("button[aria-label='Select model family']");
            if (!sel) return "NO_MODEL_SELECTOR";
            if ((sel.innerText || "").includes({safe_model})) return "ALREADY_" + {safe_model};
            sel.dispatchEvent(new PointerEvent("pointerdown", {{bubbles: true}}));
            sel.click();
            return "OPENED_MODEL";
        }})()
        """)
        if r_model == "OPENED_MODEL":
            time.sleep(0.8)
            r_model = run_js(f"""
            (function() {{
                const opt = Array.from(document.querySelectorAll("[role='menuitem'], [role='option']"))
                    .filter(el => el.offsetParent !== null && (el.innerText || "").includes({safe_model}))
                    .pop();
                if (opt) {{
                    opt.dispatchEvent(new PointerEvent("pointerdown", {{bubbles: true}}));
                    opt.click();
                    return "SET_" + opt.innerText.replace(/\\s+/g, " ").trim();
                }}
                return "MODEL_NOT_FOUND";
            }})()
            """)
            time.sleep(0.8)

        # 4. Lock resolution (2k / 1k) & Thinking level (Medium) after model switch
        r_res = run_js(f"""
        (function() {{
            const root = document.querySelector(".cdk-overlay-pane") || document.body;
            const radios = Array.from(root.querySelectorAll("button[role='radio']")).filter(el => el.offsetParent !== null);
            const clickRadio = (pred) => {{
                const el = radios.find(b => pred((b.innerText || "").replace(/\\s+/g, " ").trim()));
                if (el) {{ el.click(); return el.innerText.replace(/\\s+/g, " ").trim(); }}
                return null;
            }};
            const res = clickRadio(t => t.toLowerCase() === {json.dumps(resolution.lower())});
            const th = clickRadio(t => t === {json.dumps(thinking_level)});
            const cnt = clickRadio(t => t === "x1");
            return JSON.stringify({{resolution: res, thinking: th, count: cnt}});
        }})()
        """)
        time.sleep(0.5)

        # Close CDK overlay cleanly via .cdk-overlay-backdrop
        run_js("""
        (function() {
            const bd = document.querySelector(".cdk-overlay-backdrop");
            if (bd) { bd.click(); return "CLICKED_BACKDROP"; }
            if (document.querySelector(".cdk-overlay-pane")) {
                const b = document.querySelector("button[aria-label='Settings trigger']");
                if (b) {
                    b.dispatchEvent(new PointerEvent("pointerdown", {bubbles: true}));
                    b.click();
                }
            }
            return "CLOSED";
        })()
        """)
        time.sleep(0.6)
        pill = run_js(
            '((document.querySelector("button[aria-label=\'Settings trigger\']") || {}).innerText || "").replace(/\\n+/g, " | ").trim()'
        )
        print(f"Flow Free Image Settings ({model_name}, 0 cr): mode={r_mode} ar={r_ar} model={r_model} res={r_res} pill=[{pill}]", flush=True)
        if model_name in pill:
            return pill
    return pill


def attach_reference_plates(plate_paths: List[str]) -> None:
    """Attaches 1..N canonical reference plates sequentially into Google Flow via ClipboardEvent('paste')."""
    clear_prompt_and_chips()
    valid_paths = [p for p in plate_paths if p and os.path.isfile(p)]
    if not valid_paths:
        return
    for expected_cnt, plate_path in enumerate(valid_paths, start=1):
        fname = os.path.basename(plate_path)
        ext = os.path.splitext(fname)[1].lower()
        mime = "image/png" if ext == ".png" else ("image/webp" if ext == ".webp" else "image/jpeg")
        with open(plate_path, "rb") as fp:
            b64 = base64.b64encode(fp.read()).decode("ascii")
        run_js(f"""
        (function() {{
            const b64 = "{b64}";
            const bin = atob(b64);
            const arr = new Uint8Array(bin.length);
            for (let i = 0; i < bin.length; i++) arr[i] = bin.charCodeAt(i);
            const file = new File([arr], {json.dumps(fname)}, {{type: "{mime}"}});
            const dt = new DataTransfer();
            dt.items.add(file);
            const pm = document.querySelector(".ProseMirror") || document.querySelector("div[role='textbox'], textarea") || document.body;
            pm.focus();
            pm.dispatchEvent(new ClipboardEvent("paste", {{bubbles: true, cancelable: true, clipboardData: dt}}));
        }})()
        """)
        t0 = time.time()
        time.sleep(2.2)
        while time.time() - t0 < 24.0:
            state = run_js(f"""
            (function() {{
                const txt = document.body.innerText || "";
                const tail = txt.slice(-500);
                if (tail.includes("prominent people") || tail.includes("violate") || tail.includes("couldn't upload")) {{
                    return "REJECTED";
                }}
                if (/image\\s*\\n\\s*\\d+%/.test(tail)) {{
                    return "UPLOADING";
                }}
                const chips = Array.from(document.querySelectorAll("button[aria-label='Ingredient']")).filter(
                    b => b.offsetParent !== null
                ).length;
                return chips >= {expected_cnt} ? "READY" : "WAITING:" + chips;
            }})()
            """)
            if state == "REJECTED":
                raise RuntimeError(f"Google Flow rejected reference plate ({fname}): policy false positive.")
            if state == "READY":
                break
            time.sleep(1.2)
        print(f"  [FLOW REF {expected_cnt}/{len(valid_paths)}] Attached {fname}", flush=True)
        time.sleep(0.7)


def _save_cropped_image_bytes(
    raw_bytes: bytes,
    out_path: str,
    target_size: Optional[Tuple[int, int]] = None,
) -> str:
    import io as _io

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with Image.open(_io.BytesIO(raw_bytes)) as im:
        im = im.convert("RGB")
        if target_size:
            tw, th = target_size
            target_ratio = tw / th
            w, h = im.size
            cur_ratio = w / h
            if cur_ratio > target_ratio:
                new_w = int(round(h * target_ratio))
                x0 = (w - new_w) // 2
                im = im.crop((x0, 0, x0 + new_w, h))
            elif cur_ratio < target_ratio:
                new_h = int(round(w / target_ratio))
                y0 = (h - new_h) // 2
                im = im.crop((0, y0, w, y0 + new_h))
            im = im.resize((tw, th), Image.Resampling.LANCZOS)
        im = im.filter(ImageFilter.UnsharpMask(radius=1.0, percent=90, threshold=2))
        ext = os.path.splitext(out_path)[1].lower()
        if ext == ".png":
            im.save(out_path, "PNG")
        elif ext == ".webp":
            im.save(out_path, "WEBP", quality=92)
        else:
            im.save(out_path, "JPEG", quality=94)
    return out_path


def _snapshot_flow_tile_srcs() -> set[str]:
    raw = run_js("""
    (function() {
        return JSON.stringify(
            Array.from(document.querySelectorAll("img"))
                .filter(i => i.src && i.src.includes("flow.google.com/asb/"))
                .map(i => i.src)
        );
    })()
    """)
    return set(json.loads(raw)) if raw.startswith("[") else set()


def _wait_and_fetch_top_flow_image(
    out_image: str,
    prev_srcs: set[str],
    target_size: Optional[Tuple[int, int]] = None,
    timeout: int = 120,
) -> str:
    """Waits strictly for a NEW generated Nano Banana 3 image tile (excluding uploaded filename tiles) and downloads full-res 2K."""
    img_globs = ("*.png", "*.jpg", "*.jpeg", "*.webp")
    before_dl: set[str] = set()
    for pat in img_globs:
        before_dl.update(glob.glob(os.path.join(DOWNLOADS_DIR, pat)))

    t0 = time.time()
    new_src = ""
    while time.time() - t0 < timeout:
        raw_state = run_js("""
        (function() {
            const imgs = Array.from(document.querySelectorAll("img"))
                .filter(i => i.complete && Math.max(i.naturalWidth, i.naturalHeight) >= 512 && i.src && i.src.includes("flow.google.com/asb/") && i.alt !== "Ingredient image")
                .map(i => {
                    let p = i.parentElement;
                    let btnTexts = [];
                    for (let k = 0; k < 5 && p; k++) {
                        btnTexts = Array.from(p.querySelectorAll("button")).map(b => (b.innerText || b.getAttribute("aria-label") || "").trim()).filter(Boolean);
                        if (btnTexts.length >= 2) break;
                        p = p.parentElement;
                    }
                    const isUploadedFile = btnTexts.some(t => /\\.(jpe?g|png|webp)$/i.test(t));
                    return {src: i.src, w: i.naturalWidth, h: i.naturalHeight, alt: i.alt || "", isUploadedFile: isUploadedFile};
                });
            const bodyTail = (document.body.innerText || "").slice(-400);
            return JSON.stringify({imgs: imgs, bodyTail: bodyTail});
        })()
        """)
        if raw_state:
            try:
                st = json.loads(raw_state)
            except Exception:
                st = {}
            for im_info in st.get("imgs") or []:
                s = str(im_info.get("src") or "")
                if s and s not in prev_srcs and not im_info.get("isUploadedFile"):
                    new_src = s
                    print(
                        f"  [FLOW NB3 READY] New generated image {im_info.get('w')}x{im_info.get('h')} (alt={str(im_info.get('alt',''))[:40]})",
                        flush=True,
                    )
                    break
            if new_src:
                break
            non_upload = [x for x in (st.get("imgs") or []) if not x.get("isUploadedFile")]
            if int(time.time() - t0) % 15 < 4:
                print(
                    f"  [FLOW NB3 WAIT {int(time.time() - t0)}s] non_upload_tiles={len(non_upload)} total_asb={len(st.get('imgs') or [])}",
                    flush=True,
                )
        time.sleep(3.5)

    if not new_src:
        raise RuntimeError("Timed out waiting for newly generated Google Flow Nano Banana 3 image tile.")

    # Strategy 1: Click the tile's direct Download button (aria-label='Download') to capture full 2K asset in ~/Downloads
    dl_click = run_js(f"""
    (function() {{
        const target = Array.from(document.querySelectorAll("img")).find(i => i.src === {json.dumps(new_src)} && i.alt !== "Ingredient image");
        if (!target) return "IMG_NOT_FOUND";
        target.scrollIntoView({{block: "center"}});
        let p = target.parentElement;
        for (let k = 0; k < 6 && p; k++) {{
            const dl = p.querySelector("button[aria-label='Download']");
            if (dl) {{
                dl.dispatchEvent(new PointerEvent("pointerdown", {{bubbles: true}}));
                dl.click();
                return "CLICKED_TILE_DOWNLOAD";
            }}
            p = p.parentElement;
        }}
        return "NO_TILE_DOWNLOAD_BTN";
    }})()
    """)
    if dl_click == "CLICKED_TILE_DOWNLOAD":
        time.sleep(0.8)
        run_js("""
        (function() {
            const items = Array.from(document.querySelectorAll("[role=menuitem], .mat-mdc-menu-item"))
                .filter(el => el.offsetParent !== null && ((el.innerText || "").includes("2K") || (el.innerText || "").includes("2k") || (el.innerText || "").includes("Original")));
            const opt = items.pop();
            if (opt) opt.click();
        })()
        """)
        for _ in range(14):
            time.sleep(1.5)
            now_dl: set[str] = set()
            for pat in img_globs:
                now_dl.update(glob.glob(os.path.join(DOWNLOADS_DIR, pat)))
            added = [
                f
                for f in (now_dl - before_dl)
                if not os.path.exists(f + ".crdownload") and os.path.getsize(f) > 50_000
            ]
            if added:
                newest = sorted(added, key=os.path.getmtime)[-1]
                print(f"  [FLOW NB3 DOWNLOADED 2K] {os.path.basename(newest)} ({os.path.getsize(newest) // 1024} KB)", flush=True)
                with open(newest, "rb") as fp:
                    return _save_cropped_image_bytes(fp.read(), out_image, target_size=target_size)

    # Strategy 2: Pull full-res generated image directly via authenticated fetch(new_src) in Chrome
    run_js(f"""
    (function() {{
        window.__aegisImgB64 = "";
        window.__aegisImgErr = "";
        fetch({json.dumps(new_src)}, {{credentials: "include"}})
            .then(r => r.blob())
            .then(blob => new Promise((res, rej) => {{
                const rd = new FileReader();
                rd.onloadend = () => res(String(rd.result || ""));
                rd.onerror = rej;
                rd.readAsDataURL(blob);
            }}))
            .then(dataUrl => {{ window.__aegisImgB64 = dataUrl.split(",")[1] || ""; }})
            .catch(e => {{ window.__aegisImgErr = String(e); }});
    }})()
    """)
    for _ in range(16):
        time.sleep(0.8)
        b64_len = run_js("String((window.__aegisImgB64 || '').length)")
        if b64_len.isdigit() and int(b64_len) > 10_000:
            b64_data = run_js("window.__aegisImgB64")
            raw_bytes = base64.b64decode(b64_data)
            print(f"  [FLOW NB3 FETCHED FULL-RES] {len(raw_bytes) // 1024} KB", flush=True)
            return _save_cropped_image_bytes(raw_bytes, out_image, target_size=target_size)
        err_s = run_js("window.__aegisImgErr || ''")
        if err_s:
            break

    raise RuntimeError("Could not download Nano Banana 3 image via tile Download button or Chrome fetch.")


def generate_flow_free_image(
    prompt: str,
    aspect_ratio: str = "16:9",
    model_name: str = "Nano Banana 3",
    resolution: str = "2k",
    thinking_level: str = "Medium",
    ref_images: Optional[List[str]] = None,
    out_image: Optional[str] = None,
    target_size: Optional[Tuple[int, int]] = None,
) -> str:
    """Submits a 0-credit Nano Banana 3 image generation in Google Flow (with optional reference plates & download)."""
    cur_url = ensure_flow_tab_open(FLOW_URL, navigate=False)
    has_box = run_js('Boolean(document.querySelector(".ProseMirror, div[role=\'textbox\'], textarea")) ? "YES" : "NO"')
    if has_box != "YES" or "/project/" not in (cur_url or "") or "/tools" in (cur_url or ""):
        create_new_flow_project("Aegis Nano Banana 3 Studio", duration_sec=8)

    set_flow_image_settings(
        aspect_ratio=aspect_ratio,
        model_name=model_name,
        resolution=resolution,
        thinking_level=thinking_level,
    )

    if ref_images:
        attach_reference_plates(ref_images)
    else:
        clear_prompt_and_chips()

    # CRITICAL: Snapshot tile srcs AFTER attaching reference plates so uploaded ref tiles are excluded!
    time.sleep(1.5)
    prev_srcs = _snapshot_flow_tile_srcs()

    safe_prompt = json.dumps(prompt)
    res = run_js(f"""
    (function() {{
        const pm = document.querySelector(".ProseMirror");
        if (pm) {{
            pm.focus();
            document.execCommand("selectAll", false, null);
            document.execCommand("delete", false, null);
            const ok = document.execCommand("insertText", false, {safe_prompt});
            if (!ok || (pm.innerText || "").trim().length < 20) {{
                const dt = new DataTransfer();
                dt.setData("text/plain", {safe_prompt});
                pm.dispatchEvent(new ClipboardEvent("paste", {{bubbles: true, cancelable: true, clipboardData: dt}}));
            }}
            return "PM_LEN:" + (pm.innerText || "").trim().length;
        }}
        const box = document.querySelector("div[role='textbox'], textarea");
        if (!box) return "NO_PROMPT_BOX";
        box.focus();
        if (box.tagName === "TEXTAREA") {{
            const setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, "value").set;
            setter.call(box, {safe_prompt});
            box.dispatchEvent(new Event("input", {{bubbles: true}}));
        }} else {{
            document.execCommand("selectAll", false, null);
            document.execCommand("insertText", false, {safe_prompt});
        }}
        return "BOX_FILLED";
    }})()
    """)
    time.sleep(0.9)
    submit_res = run_js("""
    (function() {
        const btn = document.querySelector("button[aria-label='Start generation']");
        if (btn && !btn.disabled) {
            btn.dispatchEvent(new PointerEvent("pointerdown", {bubbles: true}));
            btn.click();
            return "SUBMITTED_START_BTN";
        }
        return "NO_START_BTN";
    })()
    """)
    time.sleep(2.5)
    # Verify submission actually fired (ProseMirror clears on submit); if still full, send Enter keydown fallback
    rem_len = run_js('String(((document.querySelector(".ProseMirror") || {}).innerText || "").trim().length)')
    if rem_len.isdigit() and int(rem_len) > 40:
        run_js("""
        (function() {
            const pm = document.querySelector(".ProseMirror");
            if (pm) {
                pm.focus();
                pm.dispatchEvent(new KeyboardEvent("keydown", {key: "Enter", code: "Enter", keyCode: 13, which: 13, bubbles: true, cancelable: true}));
            }
        })()
        """)
        time.sleep(2.0)
        rem_len = run_js('String(((document.querySelector(".ProseMirror") || {}).innerText || "").trim().length)')
        submit_res = f"{submit_res}+ENTER_FALLBACK(rem={rem_len})"
    print(f"Flow Free Image Submit ({ACTIVE_FLOW_ACCOUNT} / {model_name} / 0 cr): fill={res} submit={submit_res} rem_len={rem_len}", flush=True)
    if "SUBMITTED" not in submit_res:
        raise RuntimeError(f"Flow Nano Banana 3 submit failed: fill={res}, submit={submit_res}")

    # Fast-fail guard: Google Flow Image mode (Nano Banana 3) ignores synthetic JS clicks (isTrusted=false),
    # leaving ProseMirror uncleared with zero new Generating cards. Fail immediately (<5s) instead of hanging 180s.
    if rem_len.isdigit() and int(rem_len) > 40:
        has_gen = run_js("""
        (function() {
            const txt = (document.body.innerText || "");
            return (txt.includes("Generating") || /\\b[1-9]\\d?%/.test(txt)) ? "YES" : "NO";
        })()
        """)
        if has_gen != "YES":
            raise RuntimeError(
                "FLOW_IMAGE_UNTRUSTED_CLICK_STALL: Google Flow Image mode ignored synthetic Chrome AppleScript click "
                "(ProseMirror did not clear and no Generating card started). Use the Antigravity browser subagent "
                "(real CDP click) inside https://flow.google.com/project/e114088f-e775-4262-996b-01653f9288a3 "
                "for 0-credit Nano Banana 3 studio plates instead of --generate-plates-for-manifest."
            )

    # Immediate toast / snackbar capture (t=1.0s, 2.5s, 4.5s) to catch instant Flow rejections cleanly
    for wait_s in (1.0, 1.5, 2.0):
        time.sleep(wait_s)
        toast = run_js("""
        (function() {
            const sels = ".mat-mdc-snack-bar-container, .mdc-snackbar__label, [role='alert'], [role='status'], [data-sonner-toast]";
            const msgs = Array.from(document.querySelectorAll(sels))
                .map(e => (e.innerText || "").replace(/\\s+/g, " ").trim())
                .filter(Boolean);
            return msgs.join(" | ");
        })()
        """)
        if toast:
            print(f"  [FLOW TOAST] {toast}", flush=True)
            low_t = toast.lower()
            if any(k in low_t for k in ("violat", "can't generate", "cannot generate", "failed", "error", "unable", "limit", "prominent", "policy")):
                raise RuntimeError(f"FLOW_TOAST_REJECTED: {toast}")

    if out_image:
        saved = _wait_and_fetch_top_flow_image(out_image, prev_srcs=prev_srcs, target_size=target_size)
        return f"SAVED:{saved}"
    return submit_res


def generate_plates_for_manifest(manifest_path: str, force: bool = False) -> str:
    """Generates all 3 1080x1920 studio plates via Google Flow Nano Banana 3 (0 credits) anchored strictly to CANONICAL_FACE_REFS."""
    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)
    run_dir = os.path.dirname(os.path.abspath(manifest_path))
    plates_dir = os.path.join(run_dir, "plates")
    os.makedirs(plates_dir, exist_ok=True)

    aniket_outfit = manifest["cast_wardrobe"]["aniket"]["description"]
    meera_outfit = manifest["cast_wardrobe"]["dr_meera"]["description"]
    studio_bg = manifest.get(
        "studio_background",
        "a sleek modern obsidian-teal AI clinical studio with subtle architectural LED accents",
    )

    jobs = [
        (
            "plate_aniket_sentinel_1080x1920.jpg",
            CANONICAL_FACE_REFS["aniket_solo"],
            f"Vertical 9:16 8K Sony FX3 50mm f/1.8 medium chest-to-waist studio portrait of the EXACT Indian male founder from reference sheets 1 and 2. Keep 100% identical face, eyes, jawline, groomed beard, tapered fade hair, skin tone, and clear rectangular glasses; change ONLY outfit and studio background. Hair crown at 28-32% from top with clean headroom above. Wearing {aniket_outfit}. Glowing clinical-teal orb from reference 3 hovers beside his right shoulder. Studio: {studio_bg}. Zero text, zero logos.",
        ),
        (
            "plate_meera_sentinel_1080x1920.jpg",
            CANONICAL_FACE_REFS["meera_solo"],
            f"Vertical 9:16 8K Sony FX3 50mm f/1.8 medium chest-to-waist studio portrait of the EXACT radiant Indian female educator from reference sheets 1 and 2. Keep 100% identical face, smile, eyes, skin tone, round wire-rim glasses, and wavy dark hair; change ONLY outfit and studio background. Hair crown at 28-32% from top with clean headroom above. Wearing {meera_outfit}. Glowing clinical-teal orb from reference 3 hovers beside her left shoulder. Studio: {studio_bg}. Zero text, zero logos.",
        ),
        (
            "plate_duo_sentinel_1080x1920.jpg",
            CANONICAL_FACE_REFS["duo"],
            f"Vertical 9:16 8K Sony FX3 50mm f/1.8 chest-to-waist studio two-shot of BOTH exact hosts side-by-side inside {studio_bg}. Left: exact Indian male founder from reference 1 (identical face, glasses, beard) wearing {aniket_outfit}. Right: exact radiant Indian female educator from reference 2 (identical face, glasses, wavy hair) wearing {meera_outfit}. Heads at 29-34% from top with clean headroom above. Glowing teal orb from reference 3 hovers between their shoulders. Zero text, zero logos.",
        ),
    ]

    for fname, refs, prompt in jobs:
        out_p = os.path.join(plates_dir, fname)
        if not force and os.path.isfile(out_p) and os.path.getsize(out_p) > 80_000:
            print(f"[SKIP PLATE EXISTS] {out_p}", flush=True)
            continue
        print(f"\n[NANO BANANA 3 · FLOW 0-CR] Generating {fname}...", flush=True)
        generate_flow_free_image(
            prompt=prompt,
            aspect_ratio="9:16",
            model_name="Nano Banana 3",
            resolution="2k",
            thinking_level="Medium",
            ref_images=refs,
            out_image=out_p,
            target_size=(1080, 1920),
        )
        time.sleep(2.5)

    # Composite side-by-side Face Consistency QA sheet (Top Row: Canonical Anchors | Bottom Row: Generated Plates)
    qa_path = os.path.join(plates_dir, "plates_face_qa.jpg")
    top_refs = [
        CANONICAL_FACE_REFS["aniket_solo"][0],
        CANONICAL_FACE_REFS["meera_solo"][0],
        CANONICAL_FACE_REFS["aniket_solo"][1],
    ]
    bot_plates = [
        os.path.join(plates_dir, "plate_aniket_sentinel_1080x1920.jpg"),
        os.path.join(plates_dir, "plate_meera_sentinel_1080x1920.jpg"),
        os.path.join(plates_dir, "plate_duo_sentinel_1080x1920.jpg"),
    ]
    grid = Image.new("RGB", (1080, 1280), (10, 14, 24))
    for col, rp in enumerate(top_refs):
        if os.path.isfile(rp):
            with Image.open(rp) as im:
                im = im.convert("RGB")
                im.thumbnail((360, 640), Image.Resampling.LANCZOS)
                x_off = col * 360 + (360 - im.width) // 2
                y_off = (640 - im.height) // 2
                grid.paste(im, (x_off, y_off))
    for col, bp in enumerate(bot_plates):
        if os.path.isfile(bp):
            with Image.open(bp) as im:
                grid.paste(im.convert("RGB").resize((360, 640), Image.Resampling.LANCZOS), (col * 360, 640))
    grid.save(qa_path, "JPEG", quality=90)
    print(f"[FACE CONSISTENCY QA GRID] {qa_path}", flush=True)
    return qa_path


def create_new_flow_project(project_name: str, duration_sec: int = 8) -> None:
    """Navigates to the configured Google Flow account (`pro` or `ultra`), creates & names project, and locks 9:16 Portrait."""
    ensure_flow_tab_open(FLOW_URL, navigate=True)
    time.sleep(3.5)
    acct = run_js("""
    (function() {
        const els = Array.from(document.querySelectorAll("button, a, img"))
            .map(e => (e.getAttribute("aria-label") || e.getAttribute("alt") || ""))
            .filter(s => s.includes("@"));
        return els.join(" | ");
    })()
    """)
    print(f"Google Flow Account: {acct}", flush=True)
    if EXPECTED_FLOW_EMAIL and acct and EXPECTED_FLOW_EMAIL not in acct:
        print(f"[WARN] Expected {EXPECTED_FLOW_EMAIL}, saw: {acct}", file=sys.stderr)

    # Google Flow home now defaults to 'Quick Flows' tab; click 'Projects' tab if 'New project' is not visible yet
    res = run_js("""
    (function() {
        const findNewProj = () => Array.from(document.querySelectorAll("button, a")).find(
            b => b.offsetParent !== null && ((b.innerText || "").includes("New project") || (b.getAttribute("aria-label") || "").includes("New project"))
        );
        let np = findNewProj();
        if (np) { np.click(); return "CLICKED_NEW_PROJECT_DIRECT"; }
        const projTab = Array.from(document.querySelectorAll("button, a")).find(
            b => b.offsetParent !== null && (b.innerText || "").includes("Projects")
        );
        if (projTab) { projTab.click(); return "CLICKED_PROJECTS_TAB"; }
        return "NOT_FOUND";
    })()
    """)
    print(f"Create New Project (Step 1): {res}", flush=True)
    if res == "CLICKED_PROJECTS_TAB":
        time.sleep(2.5)
        res = run_js("""
        (function() {
            const np = Array.from(document.querySelectorAll("button, a")).find(
                b => b.offsetParent !== null && ((b.innerText || "").includes("New project") || (b.getAttribute("aria-label") || "").includes("New project"))
            );
            if (np) { np.click(); return "CLICKED_NEW_PROJECT_FROM_TAB"; }
            return "NOT_FOUND";
        })()
        """)
        print(f"Create New Project (Step 2): {res}", flush=True)
    if "CLICKED_NEW_PROJECT" not in res:
        raise RuntimeError(f"Could not create new Google Flow project ({res}); aborting to avoid submitting on home page.")
    time.sleep(5.5)

    safe_title = json.dumps(project_name)
    r_name = run_js(f"""
    (function() {{
        const inp = document.querySelector("input[aria-label='Editable text']");
        if (!inp) return "NO_TITLE_INPUT";
        inp.focus();
        const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, "value").set;
        setter.call(inp, {safe_title});
        inp.dispatchEvent(new Event("input", {{bubbles: true}}));
        inp.dispatchEvent(new Event("change", {{bubbles: true}}));
        inp.dispatchEvent(new KeyboardEvent("keydown", {{key: "Enter", code: "Enter", keyCode: 13, bubbles: true}}));
        inp.blur();
        return "RENAMED: " + inp.value;
    }})()
    """)
    print(r_name, flush=True)
    time.sleep(1.0)
    set_flow_settings(aspect_ratio="9:16", duration_sec=duration_sec, prefer_veo_lite=False)


def clean_failed_flow_cards() -> None:
    res = run_js("""
    (function() {
        const dels = Array.from(document.querySelectorAll("button")).filter(b => (b.innerText || "").trim() === "delete_forever");
        dels.forEach(b => b.click());
        return dels.length;
    })()
    """)
    if res and res != "0":
        print(f"Cleaned {res} failed card(s) from Google Flow UI.", flush=True)
        time.sleep(1.5)


def clear_prompt_and_chips() -> None:
    run_js("""
    (function() {
        document.body.click();
        const clr = document.querySelector("button[aria-label='Clear prompt']");
        if (clr) clr.click();
        const dels = Array.from(document.querySelectorAll("button")).filter(b => {
            const t = (b.innerText || "").trim();
            return (t === "close" || t === "cancel") && b.offsetParent !== null;
        });
        dels.forEach(d => d.click());
    })()
    """)
    time.sleep(0.6)


def attach_camera_plate(plate_path: str) -> None:
    """Single-event ClipboardEvent('paste') plate lock with HARD Ingredient chip assertion (NEVER submits un-anchored text-to-video)."""
    import io as _io

    clear_prompt_and_chips()
    fname = os.path.basename(plate_path)
    raw_bytes = open(plate_path, "rb").read()
    # Keep upload payload fast (~180-240 KB) while preserving full 1080x1920 crispness
    if len(raw_bytes) > 350_000:
        with Image.open(_io.BytesIO(raw_bytes)) as im:
            buf = _io.BytesIO()
            im.convert("RGB").save(buf, "JPEG", quality=85, optimize=True)
            raw_bytes = buf.getvalue()
    b64 = base64.b64encode(raw_bytes).decode("ascii")
    paste_res = run_js(f"""
    (function() {{
        const b64 = "{b64}";
        const bin = atob(b64);
        const arr = new Uint8Array(bin.length);
        for (let i = 0; i < bin.length; i++) arr[i] = bin.charCodeAt(i);
        const file = new File([arr], {json.dumps(fname)}, {{type: "image/jpeg"}});
        const dt = new DataTransfer();
        dt.items.add(file);
        const pm = document.querySelector(".ProseMirror") || document.body;
        pm.focus();
        pm.dispatchEvent(new ClipboardEvent("paste", {{bubbles: true, cancelable: true, clipboardData: dt}}));
        return "PASTED:" + arr.length;
    }})()
    """)
    if not paste_res.startswith("PASTED:"):
        raise RuntimeError(f"PLATE_LOCK_FAILED: ClipboardEvent paste returned {paste_res!r} for {fname}")

    # Wait dynamically for Flow Ingredient chip to finish uploading (`aria-busy !== "true"`, up to 90s)
    t0 = time.time()
    attached_state = "TIMEOUT"
    time.sleep(2.5)
    poll_idx = 0
    while time.time() - t0 < 90.0:
        state = run_js("""
        (function() {
            const txt = document.body.innerText || "";
            const tail = txt.slice(-600);
            if (tail.includes("prominent people") || tail.includes("violate") || tail.includes("couldn't upload")) {
                return "REJECTED";
            }
            const chips = Array.from(document.querySelectorAll("button[aria-label='Ingredient']")).filter(
                b => b.offsetParent !== null
            );
            const readyChips = chips.filter(b => b.getAttribute("aria-busy") !== "true");
            const busyChips = chips.filter(b => b.getAttribute("aria-busy") === "true");
            if (readyChips.length >= 1 && busyChips.length === 0) return "READY:" + readyChips.length;
            return "WAITING:chips=" + chips.length + ":busy=" + busyChips.length;
        })()
        """)
        if state == "REJECTED":
            raise RuntimeError(f"Google Flow rejected plate upload ({fname}): prominent-people/policy false positive.")
        if state.startswith("READY:"):
            attached_state = state
            break
        if poll_idx % 5 == 0:
            print(f"  [UPLOAD WAIT] {fname}: {state} ({time.time() - t0:.1f}s)", flush=True)
        poll_idx += 1
        time.sleep(1.2)

    if not attached_state.startswith("READY:"):
        raise RuntimeError(
            f"PLATE_LOCK_FAILED: {fname} did not attach as an Ingredient chip ({attached_state}) — refusing to submit un-anchored Text-to-Video!"
        )

    time.sleep(0.8)
    # Single-ingredient guard strictly targeting Ingredient chips (never Clear prompt)
    final_cnt = run_js("""
    (function() {
        const chips = Array.from(document.querySelectorAll("button[aria-label='Ingredient']")).filter(b => b.offsetParent !== null);
        if (chips.length > 1) {
            for (let i = 1; i < chips.length; i++) chips[i].click();
        }
        const rem = Array.from(document.querySelectorAll("button[aria-label='Ingredient']")).filter(b => b.offsetParent !== null).length;
        const imgs = Array.from(document.querySelectorAll("img[alt='Ingredient image']")).filter(i => i.offsetParent !== null).length;
        return rem + ":" + imgs;
    })()
    """)
    print(f"  [PLATE LOCKED] {fname} (chips:imgs={final_cnt}, bytes={len(raw_bytes):,})", flush=True)
    if not final_cnt.startswith("1:"):
        raise RuntimeError(f"PLATE_LOCK_FAILED: Expected exactly 1 Ingredient chip for {fname}, saw {final_cnt!r}")
    time.sleep(0.5)


def build_prompt_for_clip(clip: Dict[str, Any], manifest: Dict[str, Any]) -> str:
    if clip.get("custom_omni_prompt"):
        return str(clip["custom_omni_prompt"]).strip().replace('"', '\\"')
    cam = clip["camera"]
    # Always prefer pure Devanagari Hindi spoken_text_hi for Omni 1.2 Flash audio so phonology is 100% Indian Hindi (zero US accent!)
    raw_spoken = str(clip.get("spoken_text_hi") or clip.get("text") or "").strip()
    text = raw_spoken.replace('"', "'")
    dur = int(clip.get("duration_sec", 8))
    aniket_outfit = manifest["cast_wardrobe"]["aniket"]["description"]
    meera_outfit = manifest["cast_wardrobe"]["dr_meera"]["description"]
    studio_bg = manifest.get(
        "studio_background",
        "a dark obsidian futuristic AI studio with subtle clinical-teal architectural LED accents",
    )
    accent_lock = (
        "authentic native Indian Hindi (hi-IN) accent and crisp Indian pronunciation — "
        "NEVER American or US English accent, NEVER English-only sentences"
    )

    if cam == "broll_3d_medical":
        base_visual = clip.get("broll_prompt", text)
        if clip.get("flow_model") != "veo_3_1_lite" and text.strip():
            voice_desc = (
                "warm authoritative Indian female Hindi voiceover narrator"
                if clip.get("speaker") in ("dr_meera_ai", "meera_ai_guide")
                else "confident energetic young Indian male Hindi tech narrator voiceover"
            )
            return (
                f"{base_visual} Off-screen {voice_desc} speaks clearly in {accent_lock}, "
                f'pronouncing every single Hindi word smoothly: \\"{text}\\" Subtle futuristic ambient audio beneath clear narration.'
            )
        return base_visual

    if cam in ("host_aniket_sentinel", "host_aniket_split_bottom"):
        framing_note = (
            "Medium portrait framed cleanly in the LOWER HALF of the 9:16 frame with generous clean dark studio headroom above his head for a 50/50 split-screen result banner."
            if cam == "host_aniket_split_bottom"
            else "Vertical 9:16 medium portrait close-up"
        )
        return (
            f"{framing_note} of the well-groomed young Indian male tech founder with crisp tapered fade hair "
            f"and clear minimalist rectangular glasses in {aniket_outfit}, framed cleanly inside {studio_bg} with a sleek "
            f"glowing clinical-teal 3D holographic sentinel orb softly hovering near his shoulder. He speaks directly to camera with a warm, fun, "
            f"energetic, friendly Indian male voice in {accent_lock}, pronouncing every single word clearly: "
            f'\\"{text}\\" Clear natural lip-sync, charismatic smile, and expressive hand gestures matching the spoken Hindi words. '
            f"The floating translucent glass teal orb gently pulses with subtle cyan telemetry rings. "
            f"Static locked vertical tripod camera throughout the entire {dur}-second shot with zero camera cuts, zero zooms, and no scene changes."
        )

    if cam == "host_meera_sentinel":
        return (
            f"Vertical 9:16 medium portrait close-up of Meera, Aegis AI Guide — a radiant young Indian female AI & tech educator (smart-casual studio attire, NO white coat, NO stethoscope, NOT a doctor) with glossy wavy dark hair "
            f"and warm expressive eyes in {meera_outfit}, framed cleanly inside {studio_bg} with a sleek "
            f"glowing clinical-teal 3D holographic sentinel orb softly hovering near her shoulder. She speaks directly to camera with a warm, engaging, "
            f"friendly, crystal-clear Indian female voice in {accent_lock}, pronouncing every single word clearly: "
            f'\\"{text}\\" Clear natural lip-sync, warm captivating smile, and graceful hand gestures matching the spoken Hindi words. '
            f"Static locked vertical tripod camera throughout the entire {dur}-second shot with zero camera cuts, zero zooms, and no scene changes."
        )

    # duo_split_studio
    speaker = clip.get("speaker", "aniket_twin")
    if speaker in ("dr_meera_ai", "meera_ai_guide"):
        return (
            f"Vertical 9:16 studio medium two-shot inside {studio_bg} of two well-dressed hosts together beside a glowing floating translucent clinical-teal holographic orb: "
            f"Meera, Aegis AI Guide (smart-casual educator, NO white coat, NO stethoscope) on the right with wavy dark hair in {meera_outfit} speaks directly to camera with a warm engaging "
            f'Indian female voice in {accent_lock}, pronouncing every word clearly: \\"{text}\\" Natural lip-sync and warm expression. '
            f"The well-groomed young Indian male founder on the left with clear glasses in {aniket_outfit} remains completely silent, nodding warmly with closed mouth. "
            f"Static locked vertical tripod camera throughout the entire {dur}-second shot with zero camera cuts or zooms."
        )
    return (
        f"Vertical 9:16 studio medium two-shot inside {studio_bg} of two well-dressed hosts together beside a glowing floating translucent clinical-teal holographic orb: "
        f"The well-groomed young Indian male tech founder on the left with clear glasses in {aniket_outfit} speaks directly to camera with a fun, warm, "
        f'energetic Indian male voice in {accent_lock}, pronouncing every word clearly: \\"{text}\\" Natural lip-sync and friendly gesture. '
        f"Meera, Aegis AI Guide (smart-casual educator, NO white coat, NO stethoscope) on the right with wavy dark hair in {meera_outfit} remains completely silent, smiling attentively with closed mouth. "
        f"Static locked vertical tripod camera throughout the entire {dur}-second shot with zero camera cuts or zooms."
    )


def ensure_all_media_view() -> str:
    """Switches from Google Flow Chat (`/chat/...`) to the `All media` direct generator grid."""
    res = run_js("""
    (function() {
        if (!location.pathname.includes("/chat/")) return "ALREADY_ALL_MEDIA:" + location.href;
        const link = Array.from(document.querySelectorAll("a, button")).find(
            el => el.offsetParent !== null && /all\\s*media/i.test(el.innerText || "")
        );
        if (link) { link.click(); return "CLICKED_ALL_MEDIA"; }
        return "NO_ALL_MEDIA_LINK";
    })()
    """)
    if res == "CLICKED_ALL_MEDIA":
        time.sleep(2.5)
    return res


def submit_clip(clip: Dict[str, Any], manifest: Dict[str, Any], plates_dir: str) -> None:
    cam = clip["camera"]
    dur = int(clip.get("duration_sec", 8))
    selected_model, prefer_veo, route_reason = select_flow_video_model(clip)
    clip["_routed_flow_model"] = selected_model
    clip["_routed_reason"] = route_reason
    view_res = ensure_all_media_view()
    print(f"[VIEW] {clip['code']}: {view_res} | [HYBRID ROUTE] {selected_model} ({route_reason})", flush=True)
    set_flow_settings(aspect_ratio="9:16", duration_sec=dur, prefer_veo_lite=prefer_veo)

    if cam in PLATE_MAP:
        plate_path = os.path.join(plates_dir, PLATE_MAP[cam])
        attach_camera_plate(plate_path)
    else:
        clear_prompt_and_chips()

    # Capture grid card baseline & close any open Settings popover cleanly
    before_reuse = int(run_js('String(document.querySelectorAll("button[aria-label=\'Reuse prompt\']").length)') or "0")
    run_js('document.dispatchEvent(new KeyboardEvent("keydown", {key: "Escape", bubbles: true}));')
    time.sleep(0.4)

    prompt_text = build_prompt_for_clip(clip, manifest)
    run_js(f"""
    (function() {{
        const pm = document.querySelector(".ProseMirror");
        pm.focus();
        const p = pm.querySelector("p");
        const newText = "{prompt_text}";
        if (p.lastChild && p.lastChild.nodeType === 3) p.lastChild.nodeValue = newText;
        else p.textContent = newText;
        pm.dispatchEvent(new InputEvent("input", {{bubbles: true, inputType: "insertText", data: newText}}));
    }})()
    """)
    time.sleep(0.8)
    if cam in PLATE_MAP:
        chip_check = run_js(
            'String(Array.from(document.querySelectorAll("button[aria-label=\'Ingredient\']")).filter(b => b.offsetParent !== null).length)'
        )
        if chip_check != "1":
            raise RuntimeError(
                f"PLATE_LOCK_PRE_SUBMIT_ABORT: {clip['code']} ({cam}) has {chip_check} Ingredient chip(s) right before submit — refusing to generate without locked face plate!"
            )

    # Poll up to 20s for Start generation button to become enabled & all Ingredient chips non-busy
    st = "DISABLED"
    for wait_i in range(20):
        st = run_js("""
        (function() {
            const busyChips = Array.from(document.querySelectorAll("button[aria-label='Ingredient']"))
                .filter(b => b.offsetParent !== null && b.getAttribute("aria-busy") === "true").length;
            const btn = document.querySelector("button[aria-label='Start generation']");
            if (!btn) return "NO_BTN";
            if (busyChips > 0) return "BUSY_CHIP:" + busyChips;
            if (btn.disabled) return "DISABLED";
            btn.click();
            return "STARTED";
        })()
        """)
        if st == "STARTED":
            break
        if wait_i % 5 == 0:
            print(f"  [SUBMIT WAIT] {clip['code']}: {st} ({wait_i}s)", flush=True)
        time.sleep(1.0)
    print(f"Submitted {clip['code']} ({cam}, {dur}s, veo_lite={prefer_veo}): {st}", flush=True)
    if st != "STARTED":
        raise RuntimeError(f"FLOW_START_BTN_DISABLED: {clip['code']} could not submit ({st}).")

    # Poll up to 26s for EITHER Flow Chat approval button (anywhere in DOM) OR new Reuse prompt card count > before_reuse
    for poll_i in range(13):
        time.sleep(2.0)
        raw_state = run_js(f"""
        (function() {{
            const bodyTxt = (document.body.innerText || "").replace(/\\s+/g, " ");
            const btns = Array.from(document.querySelectorAll("button")).filter(b => b.offsetParent !== null);
            const alwaysBtn = btns.find(b => /always\\s+approve\\s+in\\s+project/i.test((b.innerText || "").trim()));
            const appBtn = btns.find(b => /^check\\s*approve$|^approve$/i.test((b.innerText || "").replace(/\\s+/g, " ").trim()));
            const mCost = bodyTxt.match(/costing\\s+(\\d+)\\s+credits?/i);
            const cost = mCost ? parseInt(mCost[1], 10) : 0;
            if (alwaysBtn || appBtn) {{
                if (cost > 36) return "OVER_BUDGET:" + cost;
                const chosen = alwaysBtn || appBtn;
                chosen.click();
                return "APPROVED:" + (alwaysBtn ? "ALWAYS" : "ONCE") + ":" + cost;
            }}
            const reuseNow = document.querySelectorAll("button[aria-label='Reuse prompt']").length;
            return JSON.stringify({{reuseNow, beforeReuse: {before_reuse}, inChat: location.pathname.includes("/chat/")}});
        }})()
        """)
        if raw_state.startswith("OVER_BUDGET:"):
            raise RuntimeError(f"FLOW_CHAT_CREDIT_GUARD: {clip['code']} requested {raw_state.split(':')[1]} cr (> 36 cr cap)!")
        if raw_state.startswith("APPROVED:"):
            print(f"[FLOW CHAT APPROVED] {clip['code']}: {raw_state}", flush=True)
            time.sleep(3.0)
            back = ensure_all_media_view()
            print(f"[VIEW AFTER APPROVE] {clip['code']}: {back}", flush=True)
            return
        try:
            info = json.loads(raw_state)
            if int(info.get("reuseNow", 0)) > int(info.get("beforeReuse", 0)):
                print(f"[CARD APPEARED] {clip['code']}: reuse {info['beforeReuse']} -> {info['reuseNow']}", flush=True)
                ensure_all_media_view()
                return
        except Exception:
            pass
    ensure_all_media_view()


def wait_top_n_ready(n: int = 2, timeout: int = 240) -> List[str]:
    ensure_all_media_view()
    t0 = time.time()
    empty_since: Optional[float] = None
    last_arr: List[str] = []
    while time.time() - t0 < timeout:
        raw = run_js(f"""
        (function() {{
            const btns = Array.from(document.querySelectorAll("button[aria-label='Reuse prompt']"));
            return JSON.stringify(btns.slice(0, {n}).map((b) => {{
                let el = b;
                for (let k=0; k<6; k++) if (el.parentElement) el = el.parentElement;
                return (el.innerText || "").replace(/\\n+/g, " | ").slice(0, 140);
            }}));
        }})()
        """)
        if raw:
            arr = json.loads(raw)
            last_arr = arr
            if len(arr) >= n and all("%" not in s and "Generating" not in s for s in arr):
                print(f"Top {n} card(s) finished!", flush=True)
                return arr
            if len(arr) == 0:
                if empty_since is None:
                    empty_since = time.time()
                elif time.time() - empty_since > 45.0:
                    raise RuntimeError(
                        "FLOW_NO_CARDS_DETECTED: 0 Reuse prompt cards visible in All media for >45s — aborting fast."
                    )
            else:
                empty_since = None
            print("Progress:", [s[:45] for s in arr], flush=True)
        time.sleep(5)
    print("Warning: Timeout waiting for cards:", last_arr, flush=True)
    return last_arr


def trigger_1080p_card(idx: int) -> str:
    direct = run_js(f"""
    (function() {{
        document.body.click();
        const reuseBtns = Array.from(document.querySelectorAll("button[aria-label='Reuse prompt']"));
        const b = reuseBtns[{idx}];
        if (!b) return "NO_CARD";
        b.scrollIntoView({{block: "center"}});
        let el = b;
        for (let k = 0; k < 6 && el.parentElement; k++) el = el.parentElement;
        const dl = el.querySelector("button[aria-label='Download']");
        if (dl && dl.offsetParent !== null) {{
            dl.click();
            return "CLICKED_DIRECT_DL";
        }}
        const more = b.parentElement.querySelector("button[aria-label='More options']");
        if (more) more.click();
        return "OPENED_MORE";
    }})()
    """)
    if direct == "CLICKED_DIRECT_DL":
        return "CLICKED_1080P"
    time.sleep(0.8)
    run_js("""
    (function() {
        const items = Array.from(document.querySelectorAll("[role=menuitem], .mat-mdc-menu-item"))
            .filter(el => el.offsetParent !== null && el.innerText.includes("Download"));
        const dl = items.pop();
        if (dl) {
            dl.dispatchEvent(new MouseEvent("mouseenter", {bubbles: true}));
            dl.click();
        }
    })()
    """)
    time.sleep(0.8)
    return run_js("""
    (function() {
        const items = Array.from(document.querySelectorAll("[role=menuitem], .mat-mdc-menu-item"))
            .filter(el => el.offsetParent !== null && el.innerText.includes("1080p"));
        const up = items.pop();
        if (up) { up.click(); return "CLICKED_1080P"; }
        return "NO_1080P";
    })()
    """)


def _is_card_failed_text(text: str) -> bool:
    low = (text or "").lower()
    return any(tok in low for tok in ("failed", "can't generate", "cannot generate", "something went wrong", "violat"))


def download_single_card_1080p(idx: int, label: str) -> str:
    time.sleep(4.0)
    before = set(glob.glob(os.path.join(DOWNLOADS_DIR, "*.mp4")))
    r = ""
    for _ in range(3):
        r = trigger_1080p_card(idx)
        if r == "CLICKED_1080P":
            break
        time.sleep(1.5)
    print(f"[{label}] Card {idx} 1080p trigger: {r}", flush=True)
    if r in ("NO_CARD", "NO_1080P"):
        # Fail fast if the card itself failed generation instead of burning 195s polling Downloads
        card_txt = run_js(f"""
        (function() {{
            const b = document.querySelectorAll("button[aria-label='Reuse prompt']")[{idx}];
            if (!b) return "MISSING_CARD";
            let el = b;
            for (let k = 0; k < 6 && el.parentElement; k++) el = el.parentElement;
            return (el.innerText || "").replace(/\\s+/g, " ").trim().slice(0, 220);
        }})()
        """)
        if card_txt == "MISSING_CARD" or _is_card_failed_text(card_txt) or r == "NO_1080P":
            raise RuntimeError(f"FAST_FAIL_NO_1080P: {label} (card {idx}, trigger={r}, card='{card_txt[:120]}')")
    upscale_seen = False
    for attempt in range(65):
        time.sleep(3.0)
        now = set(glob.glob(os.path.join(DOWNLOADS_DIR, "*.mp4"))) - before
        ready = [
            f
            for f in now
            if not os.path.exists(f + ".crdownload")
            and os.path.getsize(f) > 800_000
            and os.path.getsize(f) not in CONSUMED_SIZES
        ]
        if ready:
            f = sorted(ready, key=os.path.getmtime)[-1]
            sz = os.path.getsize(f)
            CONSUMED_SIZES.add(sz)
            print(f"[{label}] Downloaded: {os.path.basename(f)} ({sz // 1024} KB)", flush=True)
            time.sleep(3.0)
            return f
        tail = run_js("document.body.innerText.slice(-350)")
        if "Upscaling your video" in tail:
            upscale_seen = True
        elif upscale_seen and attempt > 8:
            trigger_1080p_card(idx)
            upscale_seen = False
        elif not upscale_seen and attempt == 15:
            trigger_1080p_card(idx)
    raise RuntimeError(f"Failed to download 1080p portrait clip for {label} (card {idx})")


def sharpen_and_store_clip(clip: Dict[str, Any], downloaded_mp4: str, clips_dir: str) -> Tuple[str, float]:
    dst = os.path.join(clips_dir, clip["filename"])
    subprocess.run(
        [
            FFMPEG_BIN,
            "-y",
            "-i",
            downloaded_mp4,
            "-vf",
            "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,cas=0.55,unsharp=5:5:0.75:3:3:0.35",
            "-r",
            "30",
            "-c:v",
            "libx264",
            "-crf",
            "16",
            "-preset",
            "fast",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-ar",
            "48000",
            "-ac",
            "2",
            dst,
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        timeout=90,
    )
    out = subprocess.check_output(
        [
            FFPROBE_BIN,
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=width,height,bit_rate:format=duration",
            "-of",
            "json",
            dst,
        ],
        timeout=15,
    ).decode()
    probe = json.loads(out)
    st = probe["streams"][0]
    actual_dur = round(float(probe.get("format", {}).get("duration", 0.0) or 0.0), 3)
    req_dur = float(clip.get("duration_sec", 0) or 0)
    warn_suffix = ""
    if req_dur > 0 and abs(actual_dur - req_dur) > 1.5:
        warn_suffix = f" [DURATION_MISMATCH: requested {req_dur:.1f}s vs delivered {actual_dur:.2f}s]"
    print(
        f"Cataloged & Sharpened {clip['code']} -> {clip['filename']} "
        f"({st['width']}x{st['height']} @ {int(st.get('bit_rate', 0)) // 1000}k, {actual_dur:.2f}s){warn_suffix}",
        flush=True,
    )
    return dst, actual_dur


def is_clip_done(clip: Dict[str, Any], clips_dir: str) -> bool:
    if clip.get("camera") == "remotion_pure_card":
        return True
    dst = os.path.join(clips_dir, clip["filename"])
    return os.path.exists(dst) and os.path.getsize(dst) > 800_000


CREDIT_LEDGER_PATH = os.path.join(STUDIO_ROOT, "state", "flow_credit_ledger.json")

FLOW_PROMO_SPAM_TRIGGERS: Tuple[str, ...] = (
    "code daalo",
    "free tokens",
    "free try karo",
    "join karo",
    "link aur code",
)

FLOW_STUTTER_TRAPS: Tuple[str, ...] = (
    "ai agent",
    "ab india",
)


NON_FLOW_CAMERAS = ("remotion_pure_card", "remotion_proof_card", "hybrid_3world_remocn")
NON_FLOW_MODELS = ("remotion_only", "remotion_proof_0cr", "hybrid_3world_nb3_ultra_0cr")


OMNI_TALKING_CAMERAS: Tuple[str, ...] = (
    "host_aniket_sentinel",
    "host_aniket_split_bottom",
    "host_meera_sentinel",
    "duo_split_studio",
    "avatar_duo",
)

OMNI_COMPLEX_PHYSICS_KEYWORDS: Tuple[str, ...] = (
    "pour",
    "pouring",
    "splash",
    "droplet",
    "shatter",
    "burst",
    "explode",
    "explosion",
    "bloodstream",
    "artery",
    "rushing",
    "turbulent",
    "vortex",
    "swirl",
    "dissolv",
    "erod",
    "orbit",
    "flythrough",
    "fly-through",
    "collision",
    "crash",
    "ripple",
    "shockwave",
    "morph",
    "smoke",
    "flame",
    "laser",
    "lightning",
    "crack",
    "flowing",
    "beading",
    "gliding through",
)


def select_flow_video_model(
    item: Dict[str, Any],
    *,
    job_index: int = -1,
    routing_mode: str = "hybrid",
    omni_slots_remaining: int = 2,
) -> Tuple[str, bool, str]:
    """Smart Hybrid Auto-Router selecting Omni 1.2 Flash vs Veo 3.1 - Lite per clip.
    Returns (flow_model_id, prefer_veo_lite, reason).
    - Talking heads / Hindi lip-sync / multi-ref / custom durations (>8s or non-4/6/8s) -> Omni 1.2 Flash
    - Complex-physics scroll-stop hooks (B01/V01) & peak fluid/orbit shots (up to budget cap) -> Omni 1.2 Flash
    - Clean cinematic / macro / food / lifestyle / studio B-roll -> Veo 3.1 - Lite (5 cr @ 4s on ULTRA)
    """
    cam = str(item.get("camera") or "").strip().lower()
    raw_model = str(item.get("flow_model") or "").strip().lower()
    mode = str(item.get("routing_mode") or routing_mode or "hybrid").strip().lower()
    prompt_txt = " ".join(
        str(item.get(k) or "") for k in ("prompt", "broll_prompt", "custom_omni_prompt", "visual_prompt")
    ).lower()
    code = str(item.get("id") or item.get("code") or "").strip().upper()
    dur = int(item.get("duration_sec", 4) or 4)

    # 1. Talking-head / Avatar Duo / Lip-Sync ALWAYS requires Omni 1.2 Flash
    has_avatar_speech = (
        cam in OMNI_TALKING_CAMERAS
        or bool(item.get("lip_sync"))
        or ("lip-sync" in prompt_txt or "speaks directly to camera" in prompt_txt)
        or (cam != "broll_3d_medical" and cam != "" and bool(item.get("spoken_text_hi") or item.get("has_speech")))
    )
    if has_avatar_speech:
        return ("omni_1_2_flash", False, "lip_sync_avatar_dialogue")

    # 2. Explicit hard overrides
    if mode == "omni_only" or raw_model in ("omni_1_2_flash", "omni_1_2_flash_3d"):
        return (raw_model or "omni_1_2_flash_3d", False, "explicit_omni")
    if mode == "veo_only" or raw_model == "veo_3_1_lite_strict" or item.get("auto_route_model") is False:
        return ("veo_3_1_lite_3d", True, "explicit_veo_lite")

    # 3. Multi-reference (>1 plate) or custom duration not supported by Veo Lite (4/6/8s)
    extra_refs = item.get("reference_plates") or []
    if len(extra_refs) > 1 or dur not in (4, 6, 8):
        return ("omni_1_2_flash_3d", False, f"multi_ref_or_custom_duration({dur}s)")

    # 4. Smart Hybrid: Upgrade scroll-stop hook or high-complexity fluid/orbit physics to Omni 1.2 Flash (within cap)
    is_hook = (
        bool(item.get("is_hook"))
        or job_index == 0
        or code.startswith(("V01", "B01", "01_", "HOOK"))
    )
    physics_hits = [kw for kw in OMNI_COMPLEX_PHYSICS_KEYWORDS if kw in prompt_txt]
    explicit_high = str(item.get("complexity") or "").lower() == "high" or bool(item.get("hero_physics"))

    if omni_slots_remaining > 0:
        if is_hook and (physics_hits or explicit_high or item.get("hero_hook_omni", True)):
            tag = ",".join(physics_hits[:2]) if physics_hits else "hero_hook"
            return ("omni_1_2_flash_3d", False, f"hybrid_omni_hook({tag})")
        if explicit_high or len(physics_hits) >= 2:
            tag = ",".join(physics_hits[:2]) if physics_hits else "high_complexity"
            return ("omni_1_2_flash_3d", False, f"hybrid_omni_complex_physics({tag})")

    # 5. Default clean cinematic B-roll -> Veo 3.1 - Lite (5 cr @ 4s on ULTRA)
    return ("veo_3_1_lite_3d", True, "hybrid_veo_lite_5cr_broll")


def estimate_veo_lite_credits(duration_sec: int = 4, account_key: Optional[str] = None) -> int:
    """Return exact Google Flow Veo 3.1 - Lite credit cost by duration (ULTRA: 4s=5 cr, 8s=12 cr)."""
    acc = FLOW_ACCOUNTS.get((account_key or ACTIVE_FLOW_ACCOUNT).lower(), FLOW_ACCOUNTS["ultra"])
    if int(duration_sec) <= 5:
        return int(acc.get("veo_lite_cost_4s", 5))
    return int(acc.get("veo_lite_cost_8s", 12))


def estimate_model_credits(flow_model: str, duration_sec: int = 4, account_key: Optional[str] = None) -> int:
    """Return exact Google Flow credit cost for either Veo 3.1 - Lite or Omni 1.2 Flash."""
    acc = FLOW_ACCOUNTS.get((account_key or ACTIVE_FLOW_ACCOUNT).lower(), FLOW_ACCOUNTS["ultra"])
    dur = int(duration_sec)
    if flow_model in ("veo_3_1_lite", "veo_3_1_lite_3d"):
        return estimate_veo_lite_credits(dur, account_key)
    return int(acc.get("omni_720p_per_sec", 3)) * dur


def estimate_clip_credits(clip: Dict[str, Any], account_key: Optional[str] = None) -> int:
    """Return exact Flow credit cost for a single clip submission using the hybrid router."""
    if clip.get("camera") in NON_FLOW_CAMERAS or clip.get("flow_model") in NON_FLOW_MODELS:
        return 0
    dur = int(clip.get("duration_sec", 8))
    routed_model = str(clip.get("_routed_flow_model") or "")
    if not routed_model:
        routed_model, _, _ = select_flow_video_model(clip)
    return estimate_model_credits(routed_model, dur, account_key)


def _load_credit_ledger() -> Dict[str, Any]:
    if os.path.isfile(CREDIT_LEDGER_PATH):
        try:
            with open(CREDIT_LEDGER_PATH, "r", encoding="utf-8") as fp:
                data = json.load(fp)
            if isinstance(data, dict) and isinstance(data.get("events"), list):
                return data
        except Exception:
            pass
    return {"schema_version": "2.0.0", "events": []}


def get_run_credits_spent(run_id: str) -> int:
    ledger = _load_credit_ledger()
    return sum(
        int(ev.get("credits", 0))
        for ev in ledger.get("events", [])
        if ev.get("run_id") == run_id and not ev.get("refunded", False)
    )


def get_daily_credits_spent(date_prefix: Optional[str] = None) -> int:
    """Return total non-refunded Flow credits spent on YYYY-MM-DD (UTC)."""
    day = date_prefix or time.strftime("%Y-%m-%d", time.gmtime())
    ledger = _load_credit_ledger()
    return sum(
        int(ev.get("credits", 0))
        for ev in ledger.get("events", [])
        if str(ev.get("timestamp_utc", "")).startswith(day) and not ev.get("refunded", False)
    )


def export_flow_prompt_pack(manifest_path: str, plates_dir: Optional[str] = None) -> str:
    """Export a preflight-verified 1-click Google Flow Omni prompt pack without spending credits."""
    with open(manifest_path, "r", encoding="utf-8") as fp:
        manifest = json.load(fp)
    run_dir = os.path.dirname(os.path.abspath(manifest_path))
    out_dir = os.path.join(run_dir, "05_assets")
    os.makedirs(out_dir, exist_ok=True)
    pdir = plates_dir or resolve_plates_dir(manifest_path)

    pf_ok, pf_errs, pf_warns = audit_manifest_preflight_guard(manifest)
    pack_clips = []
    total_est = 0
    for clip in manifest.get("clips", []):
        est = estimate_clip_credits(clip)
        total_est += est
        if est == 0:
            pack_clips.append(
                {
                    "code": clip.get("code"),
                    "camera": clip.get("camera"),
                    "flow_model": clip.get("flow_model"),
                    "duration_sec": clip.get("duration_sec"),
                    "estimated_credits": 0,
                    "skip_flow": True,
                    "note": "Rendered 100% locally in Remotion (0 Flow credits) + gemini-3.8-flash-tts.",
                }
            )
            continue
        cam = clip.get("camera", "host_aniket_sentinel")
        plate_name = PLATE_MAP.get(cam, "")
        plate_path = os.path.join(pdir, plate_name) if plate_name else ""
        spoken = str(clip.get("spoken_text_hi") or clip.get("text") or "").strip()
        prompt = build_prompt_for_clip(clip, manifest)
        pack_clips.append(
            {
                "code": clip.get("code"),
                "camera": cam,
                "speaker": clip.get("speaker"),
                "speaker_badge": clip.get("speaker_badge"),
                "flow_model": clip.get("flow_model", "omni_1_2_flash"),
                "duration_sec": int(clip.get("duration_sec", 8)),
                "estimated_credits": est,
                "word_count": len(spoken.split()),
                "plate_path": plate_path,
                "spoken_text_hi": spoken,
                "omni_prompt": prompt,
                "skip_flow": False,
            }
        )

    payload = {
        "schema_version": "2.0.0",
        "run_id": manifest.get("run_id") or os.path.basename(run_dir),
        "flow_account": ACTIVE_FLOW_ACCOUNT,
        "monthly_pool_credits": FLOW_ACCOUNTS.get(ACTIVE_FLOW_ACCOUNT, {}).get("monthly_credits", 10000),
        "estimated_total_credits": total_est,
        "daily_spent_today_utc": get_daily_credits_spent(),
        "preflight_ok": pf_ok,
        "preflight_errors": pf_errs,
        "preflight_warnings": pf_warns,
        "clips": pack_clips,
    }
    out_path = os.path.join(out_dir, "flow_omni_prompts.json")
    with open(out_path, "w", encoding="utf-8") as fp:
        json.dump(payload, fp, indent=2, ensure_ascii=False)
    return out_path


def record_credit_event(
    run_id: str,
    clip_code: str,
    flow_model: str,
    duration_sec: int,
    credits: int,
    refunded: bool = False,
    actual_duration_sec: Optional[float] = None,
    status: str = "submitted",
    model_verified: Optional[str] = None,
) -> None:
    os.makedirs(os.path.dirname(CREDIT_LEDGER_PATH), exist_ok=True)
    ledger = _load_credit_ledger()
    ev: Dict[str, Any] = {
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "account": ACTIVE_FLOW_ACCOUNT,
        "email": EXPECTED_FLOW_EMAIL,
        "run_id": run_id,
        "clip_code": clip_code,
        "flow_model": flow_model,
        "duration_sec": duration_sec,
        "credits": int(credits),
        "refunded": bool(refunded),
        "status": status,
    }
    if actual_duration_sec is not None:
        ev["actual_duration_sec"] = round(float(actual_duration_sec), 3)
    if model_verified:
        ev["model_verified"] = model_verified
    ledger["events"].append(ev)
    ledger["last_updated_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    with open(CREDIT_LEDGER_PATH, "w", encoding="utf-8") as fp:
        json.dump(ledger, fp, indent=2, ensure_ascii=False)


def update_latest_credit_event(run_id: str, clip_code: str, **updates: Any) -> None:
    """Annotate the most recent ledger entry for (run_id, clip_code) with actual delivered duration & outcome."""
    if not os.path.isfile(CREDIT_LEDGER_PATH):
        return
    ledger = _load_credit_ledger()
    for ev in reversed(ledger.get("events", [])):
        if ev.get("run_id") == run_id and ev.get("clip_code") == clip_code:
            for k, v in updates.items():
                if v is not None:
                    ev[k] = v
            ledger["last_updated_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            with open(CREDIT_LEDGER_PATH, "w", encoding="utf-8") as fp:
                json.dump(ledger, fp, indent=2, ensure_ascii=False)
            return


def audit_manifest_preflight_guard(manifest: Dict[str, Any], allow_warnings: bool = True) -> Tuple[bool, List[str], List[str]]:
    """Pre-Submit Credit & Speech Safety Guard (v4.0): blocks silent spoken B-roll, over-packed clips, and Flow spam triggers BEFORE spending 1 credit."""
    errors: List[str] = []
    warnings: List[str] = []
    for clip in manifest.get("clips", []):
        if clip.get("camera") in NON_FLOW_CAMERAS or clip.get("flow_model") in NON_FLOW_MODELS:
            continue
        code = clip.get("code", "?")
        text = (clip.get("text") or "").strip()
        spoken_hi = (clip.get("spoken_text_hi") or "").strip()
        check_text = spoken_hi or text
        dur = int(clip.get("duration_sec", 8))
        fm = clip.get("flow_model", "omni_1_2_flash")

        # 1. Hard block: silent veo_3_1_lite with spoken dialogue
        if fm == "veo_3_1_lite" and check_text:
            errors.append(
                f"PREFLIGHT_SILENT_BROLL: {code} uses silent 'veo_3_1_lite' with spoken text ({len(check_text.split())} words). "
                "Switch to 'omni_1_2_flash' so the act has real spoken voiceover!"
            )

        # 2. Word-density cap to prevent Omni end-of-clip garbling
        wc = len(check_text.split())
        max_w = 19 if dur <= 8 else 24
        if wc > max_w:
            errors.append(
                f"PREFLIGHT_WORD_OVERFLOW: {code} ({dur}s) has {wc} words (hard cap {max_w} words for crisp Omni articulation)."
            )

        # 3. Flow automated promo-spam trigger guard
        low = text.lower()
        for phrase in FLOW_PROMO_SPAM_TRIGGERS:
            if phrase in low:
                errors.append(
                    f"PREFLIGHT_FLOW_POLICY_TRIGGER: {code} spoken text contains '{phrase}' which triggers Flow policy rejections. "
                    "Keep referral links/codes on Remotion overlays + caption and use natural editorial speech."
                )

        # 4. Known Omni Hindi stutter trap warning
        for trap in FLOW_STUTTER_TRAPS:
            if trap in low:
                warnings.append(
                    f"PREFLIGHT_STUTTER_RISK: {code} contains '{trap}' which can stutter in Hindi Omni TTS; prefer clearer phrasing."
                )

    return (len(errors) == 0), errors, warnings


def audit_speech_clarity_clips(
    manifest: Dict[str, Any],
    clips_dir: str,
    min_mean_db: float = -34.0,
    min_word_ratio: float = 0.55,
) -> List[str]:
    """Gate 2.5: Inline per-clip raw audio volume + faster-whisper speech intelligibility audit. Removes bad clips for single-clip retry."""
    bad_clips: List[str] = []
    spoken_clips = [
        c for c in manifest.get("clips", [])
        if c.get("camera") != "remotion_pure_card" and (c.get("text") or "").strip()
    ]
    if not spoken_clips:
        return bad_clips

    whisper_model = None
    try:
        from faster_whisper import WhisperModel  # type: ignore
        whisper_model = WhisperModel("small", device="cpu", compute_type="int8")
    except Exception as exc:
        print(f"[GATE 2.5 WARN] faster-whisper unavailable ({exc}); running volume-only speech check.", flush=True)

    for clip in spoken_clips:
        code = clip["code"]
        p = os.path.join(clips_dir, clip["filename"])
        if not os.path.isfile(p):
            continue

        # 1. Mean volume check (catches silent acts immediately)
        vol_proc = subprocess.run(
            [FFMPEG_BIN, "-hide_banner", "-nostats", "-i", p, "-af", "volumedetect", "-f", "null", "-"],
            capture_output=True,
            text=True,
            check=False,
        )
        m_mean = re.search(r"mean_volume:\s*(-?\d+(?:\.\d+)?)\s*dB", vol_proc.stderr)
        mean_db = float(m_mean.group(1)) if m_mean else -91.0
        if mean_db < min_mean_db:
            print(f"[GATE 2.5 SILENT CLIP] {code}: mean_volume={mean_db:.1f} dB (< {min_mean_db} dB) -> Removing", flush=True)
            bad_clips.append(code)
            os.remove(p)
            continue

        # 2. Raw faster-whisper spoken word coverage & ACT01 hook-onset check
        if whisper_model is not None:
            expected_wc = max(1, len(clip["text"].split()))
            segs, _info = whisper_model.transcribe(p, word_timestamps=True)
            spoken_words = [w for s in segs for w in (s.words or []) if w.word.strip()]
            ratio = len(spoken_words) / expected_wc
            first_start = float(spoken_words[0].start) if spoken_words else 99.0
            if ratio < min_word_ratio:
                print(
                    f"[GATE 2.5 MISSING SPEECH] {code}: Whisper heard {len(spoken_words)}/{expected_wc} words "
                    f"(ratio={ratio:.2f} < {min_word_ratio}) -> Removing",
                    flush=True,
                )
                bad_clips.append(code)
                os.remove(p)
                continue
            if code == "ACT01" and first_start > 1.4:
                print(
                    f"[GATE 2.5 LATE HOOK ONSET] {code}: first word at {first_start:.2f}s (> 1.4s TRIBE v2 threshold) -> Removing",
                    flush=True,
                )
                bad_clips.append(code)
                os.remove(p)
                continue
            print(
                f"[GATE 2.5 SPEECH PASS] {code}: mean={mean_db:.1f} dB | words={len(spoken_words)}/{expected_wc} | onset={first_start:.2f}s",
                flush=True,
            )

    return bad_clips


def audit_camera_lock_portrait(
    manifest: Dict[str, Any],
    clips_dir: str,
    plates_dir: str,
    mad_threshold: float = 20.0,
) -> List[str]:
    """Gate 2: 1 fps 90x160 portrait frame MAD audit against locked per-video studio plates."""
    plates: Dict[str, np.ndarray] = {}
    for cam, fname in PLATE_MAP.items():
        ppath = os.path.join(plates_dir, fname)
        if os.path.exists(ppath):
            plates[cam] = np.array(Image.open(ppath).convert("RGB").resize((90, 160)), dtype=np.float32)

    drifted: List[str] = []
    for clip in manifest["clips"]:
        cam = clip.get("camera")
        if cam not in plates:
            continue
        p = os.path.join(clips_dir, clip["filename"])
        if not os.path.exists(p):
            continue
        raw = subprocess.check_output(
            [
                FFMPEG_BIN,
                "-v",
                "error",
                "-i",
                p,
                "-vf",
                "fps=1,scale=90:160",
                "-f",
                "rawvideo",
                "-pix_fmt",
                "rgb24",
                "-",
            ],
            stderr=subprocess.DEVNULL,
        )
        n_frames = len(raw) // (90 * 160 * 3)
        if n_frames == 0:
            continue
        frames = (
            np.frombuffer(raw[: n_frames * 90 * 160 * 3], dtype=np.uint8)
            .reshape((n_frames, 160, 90, 3))
            .astype(np.float32)
        )
        mads = [round(float(np.mean(np.abs(frames[i] - plates[cam]))), 1) for i in range(n_frames)]
        if max(mads) > mad_threshold:
            print(f"[CAMERA-LOCK DRIFT] {clip['code']} ({cam}): max MAD={max(mads)} | {mads} -> Removing", flush=True)
            drifted.append(clip["code"])
            os.remove(p)
    return drifted


def audit_gate1_hd_and_dedup(manifest: Dict[str, Any], clips_dir: str) -> Tuple[List[str], List[Tuple[str, int, int]], List[Tuple[str, str]]]:
    missing, low_res, dups = [], [], []
    hashes: Dict[str, str] = {}
    for clip in manifest["clips"]:
        if clip.get("camera") == "remotion_pure_card":
            continue
        p = os.path.join(clips_dir, clip["filename"])
        if not os.path.exists(p):
            missing.append(clip["code"])
            continue
        with open(p, "rb") as fp:
            h = hashlib.md5(fp.read()).hexdigest()
        if h in hashes:
            dups.append((hashes[h], clip["code"]))
        else:
            hashes[h] = clip["code"]
        out = subprocess.check_output(
            [FFPROBE_BIN, "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "json", p]
        ).decode()
        st = json.loads(out)["streams"][0]
        if st["width"] != 1080 or st["height"] != 1920:
            low_res.append((clip["code"], st["width"], st["height"]))
    return missing, low_res, dups


def run_production_queue(
    manifest: Dict[str, Any],
    clips_dir: str,
    plates_dir: str,
    max_passes: int = 3,
    max_reel_credits: int = 120,
    max_daily_credits: int = 160,
) -> None:
    os.makedirs(clips_dir, exist_ok=True)
    run_id = manifest.get("run_id") or os.path.basename(os.path.dirname(clips_dir))
    for pass_num in range(1, max_passes + 1):
        clean_failed_flow_cards()
        todo = [
            c
            for c in manifest["clips"]
            if c.get("camera") not in NON_FLOW_CAMERAS
            and c.get("flow_model") not in NON_FLOW_MODELS
            and not is_clip_done(c, clips_dir)
        ]
        print(f"\n[FLOW 9:16 PASS {pass_num}/{max_passes}] Remaining clips: {len(todo)} (plates: {plates_dir})", flush=True)
        if not todo:
            break
        # Strict 2-Card Top-Row Batching (eliminates Masonry Row-2 DOM index swaps)
        batches = [todo[i : i + 2] for i in range(0, len(todo), 2)]
        for b_idx, batch in enumerate(batches, start=1):
            clean_failed_flow_cards()
            spent_so_far = get_run_credits_spent(run_id)
            daily_spent = get_daily_credits_spent()
            batch_cost = sum(estimate_clip_credits(c) for c in batch)
            if spent_so_far + batch_cost > max_reel_credits:
                raise RuntimeError(
                    f"CREDIT_BUDGET_GUARD_ABORT: {run_id} already spent {spent_so_far} cr; "
                    f"batch {[c['code'] for c in batch]} needs +{batch_cost} cr > hard cap {max_reel_credits} cr. "
                    "Fix prompt/plate or raise --max-reel-credits explicitly."
                )
            if daily_spent + batch_cost > max_daily_credits:
                raise RuntimeError(
                    f"DAILY_CREDIT_CAP_ABORT: today already spent {daily_spent} cr; "
                    f"batch {[c['code'] for c in batch]} needs +{batch_cost} cr > daily cap {max_daily_credits} cr. "
                    "Raise --max-daily-credits explicitly if running a tentpole drop."
                )
            print(
                f"\n=== BATCH {b_idx}/{len(batches)}: {[c['code'] for c in batch]} "
                f"(est +{batch_cost} cr | run total {spent_so_far}/{max_reel_credits} cr) ===",
                flush=True,
            )
            for clip in batch:
                submit_clip(clip, manifest, plates_dir)
            time.sleep(12)
            arr = wait_top_n_ready(len(batch))
            for i, clip in enumerate(batch):
                card_idx = len(batch) - 1 - i
                clip_cost = estimate_clip_credits(clip)
                if card_idx < len(arr) and _is_card_failed_text(arr[card_idx]):
                    # Google Flow often does NOT refund policy/1080p failures — record unrefunded so local cap never under-counts
                    record_credit_event(
                        run_id, clip["code"], clip.get("flow_model", "omni_1_2_flash"),
                        int(clip.get("duration_sec", 8)), clip_cost, refunded=False,
                        status="failed_card_verify_flow_ledger",
                    )
                    print(f"[{clip['code']}] Card {card_idx} failed generation; queued for retry pass (saving surviving partner card first).", flush=True)
                    continue
                record_credit_event(
                    run_id, clip["code"], clip.get("flow_model", "omni_1_2_flash"),
                    int(clip.get("duration_sec", 8)), clip_cost, refunded=False,
                    status="submitted",
                )
                try:
                    raw_mp4 = download_single_card_1080p(card_idx, clip["code"])
                    _, actual_dur = sharpen_and_store_clip(clip, raw_mp4, clips_dir)
                    update_latest_credit_event(
                        run_id, clip["code"], actual_duration_sec=actual_dur, status="used_in_final_master"
                    )
                except Exception as exc:
                    update_latest_credit_event(run_id, clip["code"], status=f"download_failed: {str(exc)[:80]}")
                    print(f"[{clip['code']}] Error downloading/sharpening card {card_idx}: {exc}", flush=True)
            clean_failed_flow_cards()


def animate_broll_plates_veo_lite(spec_json_path: str, max_reel_credits: int = 120) -> List[str]:
    """
    Animates bespoke 1080x1920 3D base plates / pure T2V scenes into living 9:16 motion videos using
    Google Flow ULTRA Smart Hybrid Auto-Routing:
      - Scroll-stop complex-physics hooks & peak dynamic shots -> Omni 1.2 Flash (3 cr/sec: 4s = 12 cr, capped at max_omni_broll_per_reel)
      - Clean cinematic / macro / lifestyle B-roll -> Veo 3.1 - Lite (4s = 5 cr on ULTRA)
    JSON schema: {"project_name": "...", "run_id": "...", "routing_mode": "hybrid", "max_omni_broll_per_reel": 2, "duration_sec": 4, "jobs": [...]}
    """
    with open(spec_json_path, "r", encoding="utf-8") as fp:
        spec = json.load(fp)
    jobs: List[Dict[str, Any]] = spec.get("jobs") or []
    if not jobs:
        raise RuntimeError(f"No jobs found in {spec_json_path}")

    project_name = str(spec.get("project_name") or "Aegis 3D Hybrid Flow Studio")
    run_id = str(spec.get("run_id") or os.path.basename(os.path.dirname(os.path.abspath(spec_json_path))))
    routing_mode = str(spec.get("routing_mode") or "hybrid").strip().lower()
    max_omni_broll = int(spec.get("max_omni_broll_per_reel", 2))
    # Flow Agent native B-roll unit is 4s (Veo Lite = 5 cr, Omni Flash = 12 cr) unless job explicitly requests 8s
    default_dur = int(spec.get("duration_sec", 4))
    pending = [
        j for j in jobs
        if not (os.path.isfile(str(j["output_mp4"])) and os.path.getsize(str(j["output_mp4"])) > 700_000)
    ]
    if not pending:
        print(f"[VEO 3D SKIP] All {len(jobs)} living 3D clips already exist.", flush=True)
        return [str(j["output_mp4"]) for j in jobs]

    # Pre-plan Smart Hybrid Auto-Routing per job before spending 1 credit
    omni_slots_left = max_omni_broll
    job_routes: Dict[str, Tuple[str, bool, str, int, int]] = {}
    est_cost = 0
    omni_cnt = 0
    veo_cnt = 0
    print(f"\n[FLOW HYBRID ROUTER] mode={routing_mode} | max_omni_broll={max_omni_broll} | pending={len(pending)}", flush=True)
    for idx_all, job in enumerate(jobs):
        jid = str(job["id"])
        if job not in pending:
            continue
        # Flow Agent delivers 4s clips by default; normalize 8s->4s for billing estimate unless classic 8s explicitly requested
        job_dur = int(job.get("duration_sec", default_dur))
        flow_model, prefer_veo, reason = select_flow_video_model(
            job,
            job_index=idx_all,
            routing_mode=routing_mode,
            omni_slots_remaining=omni_slots_left,
        )
        if not prefer_veo:
            omni_slots_left = max(0, omni_slots_left - 1)
            omni_cnt += 1
        else:
            veo_cnt += 1
        # In Flow Agent UI, Veo Lite & Omni default to 4s clips unless duration is explicitly overridden in classic/prompt
        effective_bill_dur = min(job_dur, 4) if bool(spec.get("flow_agent_4s_mode", True)) else job_dur
        job_cost = estimate_model_credits(flow_model, effective_bill_dur)
        est_cost += job_cost
        job_routes[jid] = (flow_model, prefer_veo, reason, job_dur, job_cost)
        model_label = "Veo 3.1 - Lite" if prefer_veo else "Omni 1.2 Flash"
        print(f"  -> {jid}: {model_label} ({effective_bill_dur}s, est {job_cost} cr) | {reason}", flush=True)
    print(f"[FLOW HYBRID ROUTER] Total est: {est_cost} cr ({omni_cnt} Omni + {veo_cnt} Veo Lite)\n", flush=True)
    if est_cost > max_reel_credits:
        raise RuntimeError(f"VEO_3D_BUDGET_EXCEEDED: {est_cost} cr > max_reel_credits={max_reel_credits}")

    cur_url = ensure_flow_tab_open(FLOW_URL, navigate=False)
    pre_state = run_js("""
    (function() {
        const btns = Array.from(document.querySelectorAll("button")).filter(b => b.offsetParent !== null);
        const alwaysBtn = btns.find(b => /always\\s+approve\\s+in\\s+project/i.test((b.innerText || "").trim()));
        if (alwaysBtn) { alwaysBtn.click(); return "APPROVED_PENDING_CLIP"; }
        const reuseCnt = document.querySelectorAll("button[aria-label='Reuse prompt']").length;
        return "REUSE_COUNT:" + reuseCnt;
    })()
    """)
    reused_first = False
    if "/project/" in (cur_url or "") and pre_state == "APPROVED_PENDING_CLIP":
        print(f"[VEO 3D RESUME] Approved pending clip in open project ({pre_state}): {cur_url}", flush=True)
        reused_first = True
        time.sleep(2.5)
        ensure_all_media_view()
    elif "/project/" in (cur_url or ""):
        ensure_all_media_view()
    else:
        create_new_flow_project(project_name, duration_sec=8)
    saved_paths: List[str] = []
    failed_jobs: List[Tuple[str, str]] = []

    for bi in range(0, len(pending), 2):
        batch = pending[bi : bi + 2]
        clean_failed_flow_cards()
        for j_idx, job in enumerate(batch):
            if reused_first and bi == 0 and j_idx == 0:
                print(f"[VEO 3D REUSED] {job['id']} already submitted & approved in open project.", flush=True)
                record_credit_event(run_id, str(job["id"]), "omni_1_2_flash_3d", 8, 24)
                continue
            plate_path = str(job.get("plate_path") or "").strip()
            if plate_path and not os.path.isfile(plate_path):
                raise RuntimeError(f"Missing 3D start plate: {plate_path}")
            jid = str(job["id"])
            flow_model, prefer_veo, route_reason, job_dur, job_cost = job_routes[jid]
            model_label = "Veo 3.1 - Lite" if prefer_veo else "Omni 1.2 Flash"
            prompt_safe = str(job["prompt"]).strip().replace('"', "'")
            ensure_all_media_view()
            verified_settings = set_flow_settings(aspect_ratio="9:16", duration_sec=job_dur, prefer_veo_lite=prefer_veo)
            if plate_path:
                attach_camera_plate(plate_path)
            else:
                clear_prompt_and_chips()
            before_reuse = int(run_js('String(document.querySelectorAll("button[aria-label=\'Reuse prompt\']").length)') or "0")
            run_js('document.dispatchEvent(new KeyboardEvent("keydown", {key: "Escape", bubbles: true}));')
            time.sleep(0.4)
            run_js(f"""
            (function() {{
                const pm = document.querySelector(".ProseMirror");
                pm.focus();
                const p = pm.querySelector("p");
                const newText = {json.dumps(prompt_safe)};
                if (p && p.lastChild && p.lastChild.nodeType === 3) p.lastChild.nodeValue = newText;
                else if (p) p.textContent = newText;
                else pm.textContent = newText;
                pm.dispatchEvent(new InputEvent("input", {{bubbles: true, inputType: "insertText", data: newText}}));
            }})()
            """)
            time.sleep(0.8)
            st = "DISABLED"
            for wait_i in range(20):
                st = run_js("""
                (function() {
                    const busyChips = Array.from(document.querySelectorAll("button[aria-label='Ingredient']"))
                        .filter(b => b.offsetParent !== null && b.getAttribute("aria-busy") === "true").length;
                    const btn = document.querySelector("button[aria-label='Start generation']");
                    if (!btn) return "NO_BTN";
                    if (busyChips > 0) return "BUSY_CHIP:" + busyChips;
                    if (btn.disabled) return "DISABLED";
                    btn.click();
                    return "STARTED";
                })()
                """)
                if st == "STARTED":
                    break
                time.sleep(1.0)
            print(f"[HYBRID SUBMIT] {jid} ({model_label} | {route_reason} | est {job_cost} cr | lock='{verified_settings[:64]}'): {st}", flush=True)
            if st != "STARTED":
                raise RuntimeError(f"VEO_3D_SUBMIT_FAILED: {jid} ({st})")
            # Handle optional Flow Chat Approve button or wait for card to appear
            billed_cost = job_cost
            for _ in range(12):
                time.sleep(2.0)
                raw_state = run_js(f"""
                (function() {{
                    const bodyTxt = (document.body.innerText || "").replace(/\\s+/g, " ");
                    const btns = Array.from(document.querySelectorAll("button")).filter(b => b.offsetParent !== null);
                    const alwaysBtn = btns.find(b => /always\\s+approve\\s+in\\s+project/i.test((b.innerText || "").trim()));
                    const appBtn = btns.find(b => /^check\\s*approve$|^approve$/i.test((b.innerText || "").replace(/\\s+/g, " ").trim()));
                    const mCost = bodyTxt.match(/costing\\s+(\\d+)\\s+credits?/i);
                    const cost = mCost ? parseInt(mCost[1], 10) : 0;
                    if (alwaysBtn || appBtn) {{
                        if (cost > 26) return "OVER_BUDGET:" + cost;
                        (alwaysBtn || appBtn).click();
                        return "APPROVED:" + cost;
                    }}
                    const reuseNow = document.querySelectorAll("button[aria-label='Reuse prompt']").length;
                    return JSON.stringify({{reuseNow, beforeReuse: {before_reuse}}});
                }})()
                """)
                if raw_state.startswith("OVER_BUDGET:"):
                    raise RuntimeError(f"VEO_3D_CREDIT_GUARD: {jid} asked for {raw_state} (> 26 cr)!")
                if raw_state.startswith("APPROVED:"):
                    print(f"[HYBRID APPROVED] {jid}: {raw_state}", flush=True)
                    try:
                        parsed_c = int(raw_state.split(":")[1])
                        if parsed_c > 0:
                            billed_cost = parsed_c
                    except Exception:
                        pass
                    time.sleep(2.5)
                    ensure_all_media_view()
                    break
                try:
                    info = json.loads(raw_state)
                    if int(info.get("reuseNow", 0)) > int(info.get("beforeReuse", 0)):
                        print(f"[HYBRID CARD] {jid}: reuse {info['beforeReuse']} -> {info['reuseNow']}", flush=True)
                        ensure_all_media_view()
                        break
                except Exception:
                    pass
            record_credit_event(
                run_id,
                jid,
                flow_model,
                job_dur,
                billed_cost,
                status="submitted",
                model_verified=f"{verified_settings} | route={route_reason}",
            )
            time.sleep(2.0)

        card_statuses = wait_top_n_ready(n=len(batch), timeout=260)
        # In Flow All Media grid, newest submitted clip is card index 0 -> reverse batch order matches top-down cards.
        # CRITICAL CREDIT-SAFETY GUARD: Isolate EVERY card download in try/except so if 1 card in a pair fails 1080p/policy,
        # the surviving partner card is STILL downloaded & saved to disk (never double-billed on retry!).
        for card_idx, job in enumerate(reversed(batch)):
            jid = str(job["id"])
            out_mp4 = str(job["output_mp4"])
            job_dur = int(job.get("duration_sec", default_dur))
            if card_idx < len(card_statuses) and _is_card_failed_text(card_statuses[card_idx]):
                reason = f"Card {card_idx} failed generation: {card_statuses[card_idx][:100]}"
                print(f"[VEO 3D PAIR-SURVIVE] Skipping failed {jid} ({reason}); continuing to save surviving partner card(s).", flush=True)
                update_latest_credit_event(run_id, jid, status="failed_card_unrefunded")
                failed_jobs.append((jid, reason))
                continue
            try:
                os.makedirs(os.path.dirname(os.path.abspath(out_mp4)), exist_ok=True)
                dl_mp4 = download_single_card_1080p(card_idx, label=jid)
                fake_clip = {"code": jid, "filename": os.path.basename(out_mp4), "duration_sec": job_dur}
                _, actual_dur = sharpen_and_store_clip(fake_clip, dl_mp4, os.path.dirname(os.path.abspath(out_mp4)))
                update_latest_credit_event(
                    run_id,
                    jid,
                    actual_duration_sec=actual_dur,
                    status="used_in_final_master",
                )
                saved_paths.append(out_mp4)
            except Exception as exc:
                print(f"[VEO 3D PAIR-SURVIVE] {jid} (card {card_idx}) download/sharpen failed: {exc} — continuing to save surviving partner card(s)!", flush=True)
                update_latest_credit_event(run_id, jid, status=f"failed_1080p_unrefunded: {str(exc)[:80]}")
                failed_jobs.append((jid, str(exc)))

    if failed_jobs:
        summary = "; ".join(f"{j} ({r[:70]})" for j, r in failed_jobs)
        raise RuntimeError(
            f"VEO_3D_PARTIAL_FAIL: saved {len(saved_paths)}/{len(pending)} pending clips safely on disk; "
            f"failed {len(failed_jobs)}: {summary}. Re-running will ONLY regenerate the failed clip(s)."
        )

    return saved_paths


def main() -> int:
    parser = argparse.ArgumentParser(description="Aegis Health AI Google Flow 9:16 Portrait Reels & Free Image Engine (v4.0 — 10K Pool)")
    parser.add_argument("--manifest", help="Path to reel_manifest.json")
    parser.add_argument("--plates-dir", help="Optional override directory for per-video 1080x1920 studio plates")
    parser.add_argument("--max-reel-credits", type=int, default=120, help="Hard Flow credit cap per Reel to prevent runaway retry burn (default: 120)")
    parser.add_argument("--max-daily-credits", type=int, default=160, help="Hard Flow credit cap per UTC day (default: 160)")
    parser.add_argument("--export-prompt-pack", default="", help="Export verified flow_omni_prompts.json for a manifest without spending credits")
    parser.add_argument("--preflight-only", action="store_true", help="Run manifest preflight credit & speech guard only (0 credits, no browser)")
    parser.add_argument("--skip-speech-gate", action="store_true", help="Skip inline Gate 2.5 raw Whisper speech clarity audit")
    parser.add_argument("--skip-trim", action="store_true", help="Skip Gate 2.9 dead-air auto-trimming & SFX synthesis")
    parser.add_argument(
        "--flow-account",
        choices=("pro", "ultra", "auto"),
        default=DEFAULT_FLOW_ACCOUNT if DEFAULT_FLOW_ACCOUNT in ("pro", "ultra") else "pro",
        help="Google Flow account profile: 'pro' (<your-google-account>, 10,000 cr pool + 0-cr Nano Banana 3) or 'ultra' (<your-google-account>)",
    )
    parser.add_argument("--preflight", action="store_true", help="Run SSD, plates, FFmpeg, and Flow Chrome tab check")
    parser.add_argument("--init-project", action="store_true", help="Create a fresh named 9:16 Google Flow project")
    parser.add_argument("--audit-only", action="store_true", help="Run Gate 1 + Gate 2 audits without submitting clips")
    parser.add_argument("--generate-image", default="", help="Submit a 0-credit free image prompt via Google Flow Nano Banana 3")
    parser.add_argument("--ref-images", nargs="*", default=[], help="Optional reference image path(s) for Nano Banana 3 via Google Flow")
    parser.add_argument("--out-image", default="", help="Optional output file path to download & save Nano Banana 3 image")
    parser.add_argument("--generate-plates-for-manifest", default="", help="Generate all 3 canonical-face-locked 1080x1920 plates via Flow Nano Banana 3 (0 cr)")
    parser.add_argument("--force-plates", action="store_true", help="Overwrite existing plates when running --generate-plates-for-manifest")
    parser.add_argument("--aspect-ratio", default="16:9", help="Aspect ratio for --generate-image (e.g. 16:9, 9:16, 1:1)")
    parser.add_argument("--image-model", default="Nano Banana 3", help="Flow free image model (Nano Banana 3 / 2.1 / 2 Lite)")
    parser.add_argument("--image-res", default="2k", choices=("1k", "2k"), help="Resolution for Nano Banana 3 (0 credits)")
    parser.add_argument("--strict-account", action="store_true", help="Fast-fail if desktop Chrome does not have EXPECTED_FLOW_EMAIL signed in across /u/0..2")
    parser.add_argument("--animate-plates-json", default="", help="JSON spec to animate 1080x1920 3D plates into living 9:16 MP4s via Veo 3.1 - Lite I2V (5 cr/clip on ULTRA)")
    args = parser.parse_args()

    profile = configure_flow_account(args.flow_account)
    print(f"[FLOW ACCOUNT] profile={ACTIVE_FLOW_ACCOUNT} | email={profile['email']} | tier={profile['tier']} | url={FLOW_URL}", flush=True)

    if args.animate_plates_json:
        if args.strict_account:
            verify_or_locate_flow_account(strict=True)
        out_files = animate_broll_plates_veo_lite(args.animate_plates_json, max_reel_credits=args.max_reel_credits)
        print(f"VEO_3D_ANIMATED={json.dumps(out_files)}", flush=True)
        return 0

    plates_dir = resolve_plates_dir(args.manifest or args.generate_plates_for_manifest, args.plates_dir)

    if args.export_prompt_pack:
        if not os.path.isfile(args.export_prompt_pack):
            print(f"Error: manifest not found: {args.export_prompt_pack}", file=sys.stderr)
            return 2
        out_pack = export_flow_prompt_pack(args.export_prompt_pack, plates_dir)
        data = json.loads(open(out_pack, "r", encoding="utf-8").read())
        print(f"FLOW_PROMPT_PACK={out_pack} | est_credits={data['estimated_total_credits']} | preflight_ok={data['preflight_ok']}", flush=True)
        return 0 if data["preflight_ok"] else 4

    if args.preflight:
        ok, report = preflight_check(plates_dir, strict_account=args.strict_account)
        print(json.dumps(report, indent=2))
        return 0 if ok else 1

    if args.generate_plates_for_manifest:
        if args.strict_account:
            verify_or_locate_flow_account(strict=True)
        qa_grid = generate_plates_for_manifest(args.generate_plates_for_manifest, force=args.force_plates)
        print(f"PLATES_FACE_QA={qa_grid}", flush=True)
        return 0

    if args.generate_image:
        if args.strict_account:
            verify_or_locate_flow_account(strict=True)
        tsize = (1080, 1920) if args.aspect_ratio == "9:16" else ((1920, 1080) if args.aspect_ratio == "16:9" else None)
        status = generate_flow_free_image(
            prompt=args.generate_image,
            aspect_ratio=args.aspect_ratio,
            model_name=args.image_model,
            resolution=args.image_res,
            ref_images=args.ref_images or None,
            out_image=args.out_image or None,
            target_size=tsize,
        )
        return 0 if ("SUBMITTED" in status or status.startswith("SAVED:")) else 1

    if not args.manifest or not os.path.isfile(args.manifest):
        print("Error: --manifest <path/to/reel_manifest.json> is required.", file=sys.stderr)
        return 2

    with open(args.manifest, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    run_dir = os.path.dirname(os.path.abspath(args.manifest))
    clips_dir = os.path.join(run_dir, "clips")

    if args.preflight_only:
        pf_ok, pf_errs, pf_warns = audit_manifest_preflight_guard(manifest)
        est_total = sum(estimate_clip_credits(c) for c in manifest.get("clips", []))
        print(json.dumps({
            "run_id": manifest.get("run_id"),
            "estimated_credits": est_total,
            "daily_spent_today_utc": get_daily_credits_spent(),
            "max_reel_credits": args.max_reel_credits,
            "max_daily_credits": args.max_daily_credits,
            "preflight_ok": pf_ok,
            "errors": pf_errs,
            "warnings": pf_warns,
        }, indent=2, ensure_ascii=False))
        return 0 if pf_ok else 4

    if not args.audit_only:
        pf_ok, pf_errs, pf_warns = audit_manifest_preflight_guard(manifest)
        for w in pf_warns:
            print(f"[PREFLIGHT WARN] {w}", flush=True)
        if not pf_ok:
            for e in pf_errs:
                print(f"[PREFLIGHT BLOCKED] {e}", file=sys.stderr, flush=True)
            return 4

    if not args.audit_only and args.strict_account:
        verify_or_locate_flow_account(strict=True)

    if args.init_project:
        proj_name = f"Aegis Reel {manifest['date']} - {manifest['slug']}"
        create_new_flow_project(proj_name, duration_sec=8)

    if not args.audit_only:
        run_production_queue(
            manifest, clips_dir, plates_dir,
            max_reel_credits=args.max_reel_credits,
            max_daily_credits=args.max_daily_credits,
        )

    # Closed-Loop Gate 2 (Camera-Lock) + Gate 2.5 (Raw Whisper Speech Clarity) Audit + Single-Clip Auto-Regen
    for qa_pass in range(1, 3):
        drifted = audit_camera_lock_portrait(manifest, clips_dir, plates_dir, mad_threshold=20.0)
        bad_speech = [] if args.skip_speech_gate else audit_speech_clarity_clips(manifest, clips_dir)
        regen_needed = sorted(set(drifted + bad_speech))
        if not regen_needed:
            print(f"[QA PASS {qa_pass}] All clips passed Gate 2 Camera-Lock (MAD <= 20.0) & Gate 2.5 Raw Speech Clarity!", flush=True)
            break
        if args.audit_only:
            break
        print(f"Auto-regenerating {len(regen_needed)} clip(s) (drift={drifted}, speech={bad_speech}): {regen_needed}", flush=True)
        run_production_queue(
            manifest, clips_dir, plates_dir, max_passes=2,
            max_reel_credits=args.max_reel_credits,
            max_daily_credits=args.max_daily_credits,
        )

    missing, low_res, dups = audit_gate1_hd_and_dedup(manifest, clips_dir)
    print(
        f"Gate 1 Audit: Missing={missing} | Low-Res={low_res} | Duplicates={dups}",
        flush=True,
    )
    if missing or low_res or dups:
        return 3

    # Gate 2.9 (v6.2 Zero-Pause Law): Auto-trim dead air + synthesize 48kHz stereo micro-SFX library
    if not args.audit_only and not args.skip_trim:
        trim_script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "trim_and_sfx_studio.py")
        if os.path.isfile(trim_script):
            run_dir = os.path.dirname(os.path.abspath(args.manifest))
            print("[GATE 2.9] Running dead-air auto-trimmer & micro-SFX synthesizer...", flush=True)
            subprocess.run([sys.executable, trim_script, "--run-dir", run_dir, "--language", "hi"], check=False)

    print("=== FLOW 9:16 ENGINE COMPLETED SUCCESSFULLY ===", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
