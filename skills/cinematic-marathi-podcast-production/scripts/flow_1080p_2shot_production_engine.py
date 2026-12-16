#!/usr/bin/env python3
"""
Cinematic Marathi Podcast & Documentary Production Engine (v6.2 — Credit-Optimal Hybrid 10s [30 cr] / 15s [60 cr] + Natural Zero-Oversharpen 1080p Engine)
Deoyani Movies Pvt Ltd — Amazing Stories YouTube Channel

Credit Economics (Google Flow Omni 1.2 Flash):
  * 10s clip = 30 credits (3.0 credits/sec — economical default for 15-25w chunks, 37-50w 2x10s pairs, and ALL B-Roll cutaways)
  * 15s clip = 60 credits (4.0 credits/sec — use selectively via per-clip `"duration_sec": 15` ONLY on credit-neutral 26-36w single-take turns or 51-61w 15s+10s hybrids where it costs the exact same 60/90 credits as splitting into 10s clips while cutting generation cycles and eliminating mid-sentence cuts)

Supports:
  1. Automated New Google Flow Project Creation, Project Renaming, Mandatory `16:9` (`crop_16_9`) Aspect-Ratio Lock & Per-Clip Dynamic `10s` (val=7) / `15s` (val=12) Duration Switching (`init_new_project` + `set_flow_settings`)
  2. Camera 1 (`wide_2shot`): Establishing wide 2-shot of both hosts
  3. Camera 2 (`cam_a_chate_closeup`): Solo Medium Close-Up of Mr. Matchindra Chate (85mm portrait bokeh)
  4. Camera 3 (`cam_b_roohi_closeup`): Solo Medium Close-Up of Anchor Roohi (85mm portrait bokeh)
  5. Camera 4 (`broll`): Full-screen 1080p historical/scientific documentary B-Roll cutaways (always 10s / 30 credits by default)
  6. Single-Event `ClipboardEvent("paste")` Plate Lock + Duration-Grouped 2-Card Top-Row Batching (eliminates Masonry Row-2 swaps & double-paste races)
  7. Automated Google Flow Failed-Card Cleanup (`clean_failed_flow_cards`)
  8. Mandatory 1080p Upscaled downloads with CONSUMED_SIZES anti-duplicate guard
  9. Native Lossless 1080p Preservation (v6.2: ZERO harsh cas/unsharp oversharpening that scars/pits facial skin; optional gentle OPTICAL_SHARPEN=1 only if soft source requires it)
 10. Closed-Loop 4-Gate Post-Flight QA Audit (1080p + MD5 Deduplication + Rounded Dark-Border Scanner + Full-Duration 1s..Ns Multi-Frame Camera-Lock MAD <= 15.0 + faster-whisper Speech Audit + up to 3 Post-Regeneration Re-Verification Passes)
 11. Drift-Free Master Documentary MP4 concatenation + Episode Credit Estimator (`credits` CLI mode)
"""

import subprocess
import json
import time
import shutil
import os
import glob
import sys
import base64
import hashlib
import re
import numpy as np
from PIL import Image

os.environ["PATH"] = "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"

# Default paths (override per episode or via environment variables)
MASTER_DIR = os.environ.get(
    "EPISODE_DIR", os.path.abspath("./episode-output")
)
THUMB_DIR = os.path.join(MASTER_DIR, "thumbnails")
BY_SCENE_DIR = os.path.join(
    MASTER_DIR, os.environ.get("BY_SCENE_SUBDIR", "Scenes_01_to_22")
)
MANIFEST_PATH = os.path.join(
    MASTER_DIR, os.environ.get("MANIFEST_FILE", "parsed_script5_scenes.json")
)

PLATE_WIDE = os.environ.get("PLATE_WIDE", "script5_master_2shot_studio_plate_1080p.jpg")
PLATE_CAMA = os.environ.get("PLATE_CAMA", "script5_camA_chate_closeup_plate_1080p.jpg")
PLATE_CAMB = os.environ.get("PLATE_CAMB", "script5_camB_roohi_closeup_plate_1080p.jpg")

CHATE_OUTFIT = os.environ.get(
    "CHATE_OUTFIT",
    "a tailored rich burgundy-wine blazer, crisp light-cream dress shirt, and classic navy-and-gold striped silk tie",
)
ROOHI_OUTFIT = os.environ.get(
    "ROOHI_OUTFIT",
    "a tailored warm camel-beige structured blazer over a deep black silk blouse",
)

FFMPEG_BIN = os.environ.get("FFMPEG_BIN") or shutil.which("ffmpeg") or (os.path.expanduser("~/.miniforge_ssd_link/bin/ffmpeg") if os.path.exists(os.path.expanduser("~/.miniforge_ssd_link/bin/ffmpeg")) else "ffmpeg")
FFPROBE_BIN = os.environ.get("FFPROBE_BIN") or shutil.which("ffprobe") or (os.path.expanduser("~/.miniforge_ssd_link/bin/ffprobe") if os.path.exists(os.path.expanduser("~/.miniforge_ssd_link/bin/ffprobe")) else "ffprobe")

# Credit-Optimal Default: 10s (30 credits = 3.0 cr/sec) unless a manifest item explicitly sets "duration_sec": 15 (60 credits = 4.0 cr/sec) or FLOW_CLIP_DURATION is overridden
CLIP_DURATION_SEC = int(os.environ.get("FLOW_CLIP_DURATION", "10"))
CREDITS_BY_DURATION = {10: 30, 15: 60}
MIN_CLIP_BYTES = 2000000 if CLIP_DURATION_SEC >= 15 else 1500000


def get_clip_duration(item):
    """Returns per-clip target duration in seconds (10 or 15). B-Roll defaults to 10s (30 credits) unless explicitly overridden in manifest."""
    if "duration_sec" in item and item["duration_sec"] is not None:
        return int(item["duration_sec"])
    if item.get("role") == "broll":
        return 10
    return CLIP_DURATION_SEC


def min_bytes_for_duration(duration_sec):
    return 2000000 if int(duration_sec) >= 15 else 1500000


def estimate_manifest_credits(manifest=None):
    """Computes exact Google Flow credit budget for a hybrid 10s (30 cr) / 15s (60 cr) episode manifest."""
    items = manifest if manifest is not None else MANIFEST
    c10 = sum(1 for it in items if get_clip_duration(it) == 10)
    c15 = sum(1 for it in items if get_clip_duration(it) == 15)
    other = len(items) - c10 - c15
    total_sec = sum(get_clip_duration(it) for it in items)
    total_credits = sum(CREDITS_BY_DURATION.get(get_clip_duration(it), 30) for it in items)
    return {
        "clips_10s": c10,
        "clips_15s": c15,
        "clips_other": other,
        "total_clips": len(items),
        "total_seconds": total_sec,
        "total_credits": total_credits,
        "credits_per_sec": round(total_credits / max(1, total_sec), 2),
    }

os.makedirs(THUMB_DIR, exist_ok=True)
os.makedirs(BY_SCENE_DIR, exist_ok=True)

with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
    MANIFEST = json.load(f)


def run_js(js):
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
    for _ in range(4):
        try:
            return (
                subprocess.check_output(
                    ["/usr/bin/osascript", "-e", apple], stderr=subprocess.DEVNULL
                )
                .decode("utf-8", "ignore")
                .strip()
            )
        except Exception:
            time.sleep(0.8)
            subprocess.run(
                ["/usr/bin/pkill", "-f", "Google Chrome.*--user-data-dir="],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            time.sleep(0.5)
    return ""


def set_flow_settings(duration_sec=None, enforce_16_9=True, force_open=False):
    """Locks Google Flow Omni 1.2 Flash settings to BOTH 16:9 Landscape (crop_16_9) AND target duration (10s => val=7, 15s => val=12). Skips UI clicks if already locked."""
    target_sec = int(duration_sec or CLIP_DURATION_SEC)
    expected_dur_tag = f"{target_sec}s"
    pill = run_js(
        '((document.querySelector("button[aria-label=\'Settings trigger\']") || Array.from(document.querySelectorAll("button")).find(b => (b.innerText || "").includes("Video ·")) || {}).innerText || "").replace(/\\n+/g, " ").trim()'
    )
    if (
        not force_open
        and expected_dur_tag in pill
        and (not enforce_16_9 or "crop_16_9" in pill or "16:9" in pill)
    ):
        return pill

    for attempt in range(1, 3):
        run_js("""
        (function() {
            const b = document.querySelector("button[aria-label='Settings trigger']") ||
                      Array.from(document.querySelectorAll("button")).find(el => (el.innerText || "").includes("Video ·"));
            if (b) {
                b.dispatchEvent(new PointerEvent("pointerdown", {bubbles: true}));
                b.click();
            }
        })()
        """)
        time.sleep(1.2)

        if enforce_16_9:
            r_ar = run_js("""
            (function() {
                const els = Array.from(document.querySelectorAll("button, [role=tab], [role=radio], [role=option]")).filter(el => el.offsetParent !== null);
                const b169 = els.find(el => {
                    const aria = (el.getAttribute("aria-label") || "").toLowerCase();
                    if (aria.includes("settings trigger")) return false;
                    const txt = (el.innerText || "").toLowerCase();
                    if (txt.includes("video ·") || txt.includes("image ·")) return false;
                    const t = txt + " " + aria;
                    return t.includes("16:9") || t.includes("crop_16_9") || t.includes("landscape");
                });
                if (b169) {
                    b169.dispatchEvent(new PointerEvent("pointerdown", {bubbles: true}));
                    b169.click();
                    return "CLICKED_16_9";
                }
                return "ASPECT_16_9_NOT_FOUND";
            })()
            """)
            print(f"Aspect Ratio Lock (attempt {attempt}): {r_ar}", flush=True)
            time.sleep(0.6)

        r_dur = run_js(f"""
        (function() {{
            let inp = document.querySelector("input[type=range][aria-label='Length']") || document.querySelector("input[type=range]");
            if (!inp) {{
                const omni = Array.from(document.querySelectorAll("button")).find(b => (b.innerText || "").includes("Omni 1."));
                if (omni) {{
                    let p = omni;
                    for (let i = 0; i < 6; i++) if (p.parentElement) p = p.parentElement;
                    inp = p.querySelector("input[type=range]");
                }}
            }}
            if (inp) {{
                const minVal = parseInt(inp.min || "0", 10);
                const maxVal = parseInt(inp.max || "12", 10);
                const targetVal = maxVal >= 15
                    ? Math.max(minVal, Math.min(maxVal, {target_sec}))
                    : Math.max(minVal, Math.min(maxVal, {target_sec} - 3));
                const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, "value").set;
                setter.call(inp, String(targetVal));
                inp.dispatchEvent(new Event("input", {{bubbles: true}}));
                inp.dispatchEvent(new Event("change", {{bubbles: true}}));
                return "SLIDER_SET_{target_sec}S (val=" + inp.value + ", max=" + maxVal + ")";
            }}
            const btns = Array.from(document.querySelectorAll("button, [role=button], [role=tab], [role=option]"));
            const bDur = btns.find(el => (el.innerText || "").trim() === "{expected_dur_tag}" && el.offsetParent !== null);
            if (bDur) {{ bDur.click(); return "BUTTON_CLICKED_{target_sec}S"; }}
            return "DURATION_CONTROL_NOT_FOUND";
        }})()
        """)
        print(f"Duration Lock -> {expected_dur_tag} (attempt {attempt}): {r_dur}", flush=True)
        time.sleep(0.8)
        run_js("document.body.click();")
        time.sleep(0.6)
        pill = run_js(
            '((document.querySelector("button[aria-label=\'Settings trigger\']") || Array.from(document.querySelectorAll("button")).find(b => (b.innerText || "").includes("Video ·")) || {}).innerText || "").replace(/\\n+/g, " ").trim()'
        )
        if expected_dur_tag in pill and (not enforce_16_9 or "crop_16_9" in pill or "16:9" in pill):
            return pill

    raise RuntimeError(
        f"Google Flow settings lock verification failed! Expected {expected_dur_tag} + 16:9 (crop_16_9), got: '{pill}'"
    )


def create_new_flow_project(project_name=None, duration_sec=None):
    """Navigates to Google Flow home (/u/3/), clicks + New project, renames it, and locks BOTH 16:9 Landscape (crop_16_9) AND target duration (default 10s = 30 cr; hybrid 15s = 60 cr switched automatically per batch)."""
    project_name = project_name or os.environ.get("FLOW_PROJECT_NAME")
    target_sec = int(duration_sec or CLIP_DURATION_SEC)
    run_js('window.location.href = "https://flow.google.com/u/3/";')
    time.sleep(5.0)
    acct = run_js("""
    (function() {
        const els = Array.from(document.querySelectorAll("button, a, img"))
            .map(e => (e.getAttribute("aria-label") || e.getAttribute("alt") || ""))
            .filter(s => s.includes("@"));
        return els.join(" | ");
    })()
    """)
    print(f"Google Flow Account: {acct}", flush=True)
    # Dismiss any onboarding modal and switch to the Projects tab if "+ New project" is not yet visible
    run_js("""
    (function() {
        const btns = Array.from(document.querySelectorAll("button, a, [role=button]"));
        const skip = btns.find(b => (b.innerText || "").trim() === "Skip" && b.offsetParent !== null);
        if (skip) skip.click();
        const np = btns.find(b => ((b.innerText || "").includes("New project") || (b.getAttribute("aria-label") || "").includes("New project")) && b.offsetParent !== null);
        if (!np) {
            const proj = btns.find(b => (b.innerText || "").includes("Projects") && b.offsetParent !== null);
            if (proj) proj.click();
        }
    })()
    """)
    time.sleep(2.5)
    res = run_js("""
    (function() {
        const btns = Array.from(document.querySelectorAll("button, a"));
        const np = btns.find(b => ((b.innerText || "").includes("New project") || (b.getAttribute("aria-label") || "").includes("New project")) && b.offsetParent !== null);
        if (np) { np.click(); return "CLICKED_NEW_PROJECT"; }
        return "NOT_FOUND";
    })()
    """)
    print(f"Create New Project: {res}", flush=True)
    time.sleep(5.5)

    # Rename project if FLOW_PROJECT_NAME / project_name is supplied
    if project_name:
        safe_title = json.dumps(project_name)
        r_name = run_js(f"""
        (function() {{
            const inp = document.querySelector("input[aria-label='Editable text']");
            if (!inp) return "NO_TITLE_INPUT";
            inp.click();
            inp.focus();
            inp.select();
            document.execCommand("insertText", false, {safe_title});
            inp.dispatchEvent(new Event("input", {{bubbles: true}}));
            inp.dispatchEvent(new Event("change", {{bubbles: true}}));
            inp.dispatchEvent(new KeyboardEvent("keydown", {{key: "Enter", code: "Enter", keyCode: 13, which: 13, bubbles: true}}));
            inp.dispatchEvent(new KeyboardEvent("keyup", {{key: "Enter", code: "Enter", keyCode: 13, which: 13, bubbles: true}}));
            inp.blur();
            return "RENAMED: " + inp.value;
        }})()
        """)
        print(r_name, flush=True)
        time.sleep(1.0)

    pill = set_flow_settings(duration_sec=target_sec, enforce_16_9=True, force_open=True)
    url = run_js("window.location.href")
    print(f"Active Google Flow Project: {url} | Settings: {pill}", flush=True)


def clean_failed_flow_cards():
    """Deletes any Failed generation cards in Google Flow so card indexing stays 100% aligned."""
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


def upload_plates_to_flow():
    """Uploads all 3 episode studio plates into the active Google Flow project via Base64 DataTransfer."""
    for fname in (PLATE_WIDE, PLATE_CAMA, PLATE_CAMB):
        fpath = os.path.join(MASTER_DIR, fname)
        if not os.path.exists(fpath):
            continue
        with open(fpath, "rb") as fp:
            b64 = base64.b64encode(fp.read()).decode("ascii")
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
        time.sleep(0.8)
        res = run_js(f"""
        (function() {{
            const b64 = "{b64}";
            const bin = atob(b64);
            const arr = new Uint8Array(bin.length);
            for (let i = 0; i < bin.length; i++) arr[i] = bin.charCodeAt(i);
            const file = new File([arr], "{fname}", {{type: "image/jpeg"}});
            const dt = new DataTransfer();
            dt.items.add(file);
            const pm = document.querySelector(".ProseMirror") || document.body;
            pm.focus();
            pm.dispatchEvent(new ClipboardEvent("paste", {{bubbles: true, cancelable: true, clipboardData: dt}}));
            return "UPLOADED_" + "{fname}";
        }})()
        """)
        print(res, flush=True)
        time.sleep(6.0)


def attach_camera_plate(plate_filename, reuse_marker=None):
    """Directly attaches the exact 1920x1080 camera plate via single ClipboardEvent('paste') and enforces a single-ingredient lock."""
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

    fpath = os.path.join(MASTER_DIR, plate_filename)
    with open(fpath, "rb") as fp:
        b64 = base64.b64encode(fp.read()).decode("ascii")
    run_js(f"""
    (function() {{
        const b64 = "{b64}";
        const bin = atob(b64);
        const arr = new Uint8Array(bin.length);
        for (let i = 0; i < bin.length; i++) arr[i] = bin.charCodeAt(i);
        const file = new File([arr], "{plate_filename}", {{type: "image/jpeg"}});
        const dt = new DataTransfer();
        dt.items.add(file);
        const pm = document.querySelector(".ProseMirror") || document.body;
        pm.focus();
        pm.dispatchEvent(new ClipboardEvent("paste", {{bubbles: true, cancelable: true, clipboardData: dt}}));
    }})()
    """)
    # Poll until the pasted image finishes uploading (do not confuse with active video generation % tiles which contain play_circle)
    time.sleep(3.0)
    for _ in range(25):
        uploading = run_js("""
        (function() {
            const lines = (document.body.innerText || "").split("\\n").map(s => s.trim()).filter(Boolean);
            for (let i = 0; i < lines.length; i++) {
                if (/^\\d+%$/.test(lines[i])) {
                    const next = lines[i + 1] || "";
                    if (next !== "play_circle") return "UPLOADING_" + lines[i];
                }
            }
            return "DONE";
        })()
        """)
        if uploading == "DONE":
            break
        time.sleep(1.0)
    time.sleep(1.5)

    # Guarantee single-ingredient lock
    run_js("""
    (function() {
        const dels = Array.from(document.querySelectorAll("button")).filter(b => (b.innerText || "").trim() === "close" && b.offsetParent !== null);
        if (dels.length > 1) {
            for (let i = 1; i < dels.length; i++) dels[i].click();
        }
    })()
    """)
    time.sleep(0.5)


def submit_clip_by_camera(item):
    code = item["code"]
    role = item["role"]
    camera = item.get("camera", "wide_2shot")
    text = item["text"]
    dur_sec = get_clip_duration(item)

    if camera == "broll":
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
        new_text = text
    elif camera == "cam_a_chate_closeup":
        attach_camera_plate(PLATE_CAMA)
        new_text = f'Solo medium close-up of the mature Indian man with glasses and mustache in {CHATE_OUTFIT} seated at a wooden podcast studio desk: He speaks directly into his broadcast microphone with a deep, resonant, authoritative Indian male voice in crystal-clear Marathi, pronouncing every single word exactly: \\"{text}\\" Clear natural lip-sync and expressive facial nuances matching the spoken Marathi words, 85mm portrait lens with warm wood-slat and studio lamp bokeh in the background. Static locked tripod camera throughout the entire {dur_sec}-second shot with zero camera cuts, zero zooms, and no scene changes.'
    elif camera == "cam_b_roohi_closeup":
        attach_camera_plate(PLATE_CAMB)
        new_text = f'Solo medium close-up of the young Indian woman with glasses in {ROOHI_OUTFIT} seated at a wooden podcast studio desk: She speaks into her broadcast microphone with an engaging, expressive young Indian female voice in crystal-clear Marathi, pronouncing every single word exactly: \\"{text}\\" Clear natural lip-sync and expressive journalistic demeanor matching the spoken Marathi words, 85mm portrait lens with warm illuminated studio bookshelf bokeh in the background. Static locked tripod camera throughout the entire {dur_sec}-second shot with zero camera cuts, zero zooms, and no scene changes.'
    else:
        attach_camera_plate(PLATE_WIDE)
        if role == "chate":
            new_text = f'Wide two-shot of two podcast hosts seated together at a curved wooden podcast studio desk: The mature Indian man on the left with glasses and mustache in {CHATE_OUTFIT} leans forward speaking directly into his broadcast microphone with a deep, resonant, authoritative Indian male voice in crystal-clear Marathi, pronouncing every single word exactly: \\"{text}\\" Clear natural lip-sync matching the spoken Marathi words. The young woman on the right in {ROOHI_OUTFIT} remains completely silent, looking at him attentively with closed mouth. Both remain seated at the podcast desk in the studio. Static locked tripod camera throughout the entire {dur_sec}-second shot with zero camera cuts, zero zooms, and no scene changes.'
        else:
            new_text = f'Wide two-shot of two podcast hosts seated together at a curved wooden podcast studio desk: The young Indian woman on the right with glasses and {ROOHI_OUTFIT} leans forward speaking into her broadcast microphone with an engaging, enthusiastic young Indian female voice in crystal-clear Marathi, pronouncing every single word exactly: \\"{text}\\" Clear natural lip-sync matching the spoken Marathi words. The mature Indian man on the left in {CHATE_OUTFIT} remains completely silent, looking at her attentively with closed mouth. Both remain seated at the podcast desk in the studio. Static locked tripod camera throughout the entire {dur_sec}-second shot with zero camera cuts, zero zooms, and no scene changes.'

    run_js(f"""
    (function() {{
        const pm = document.querySelector(".ProseMirror");
        pm.focus();
        const p = pm.querySelector("p");
        const newText = "{new_text}";
        if (p.lastChild && p.lastChild.nodeType === 3) p.lastChild.nodeValue = newText;
        else p.textContent = newText;
        pm.dispatchEvent(new InputEvent("input", {{bubbles: true, inputType: "insertText", data: newText}}));
    }})()
    """)
    time.sleep(0.8)
    st = run_js("""
    (function() {
        const btn = document.querySelector("button[aria-label='Start generation']");
        if (!btn || btn.disabled) return "DISABLED";
        btn.click();
        return "STARTED";
    })()
    """)
    print(f"Submitted {code} ({camera}): {st}", flush=True)
    time.sleep(4.0)


def wait_top_n_ready(n=2, timeout=300):
    t0 = time.time()
    last_arr = []
    while time.time() - t0 < timeout:
        raw = run_js(f"""
        (function() {{
            const btns = Array.from(document.querySelectorAll("button[aria-label='Reuse prompt']"));
            return JSON.stringify(btns.slice(0, {n}).map((b, i) => {{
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
                print("All top", n, "cards finished!", flush=True)
                return arr
            print("Progress:", [s[:45] for s in arr], flush=True)
        time.sleep(5)
    print("Warning: Timeout waiting for top cards, proceeding with finished cards:", last_arr, flush=True)
    return last_arr


def trigger_1080p_card(idx):
    run_js(f"""
    (function() {{
        document.body.click();
        const reuseBtns = Array.from(document.querySelectorAll("button[aria-label='Reuse prompt']"));
        const b = reuseBtns[{idx}];
        if (b) {{
            b.scrollIntoView({{block: "center"}});
            const more = b.parentElement.querySelector("button[aria-label='More options']");
            if (more) more.click();
        }}
    }})()
    """)
    time.sleep(0.8)
    run_js("""
    (function() {
        const items = Array.from(document.querySelectorAll("[role=menuitem], .mat-mdc-menu-item")).filter(el => el.offsetParent !== null && el.innerText.includes("Download"));
        const dl = items.pop();
        if (dl) {
            dl.dispatchEvent(new MouseEvent("mouseenter", {bubbles: true}));
            dl.click();
        }
    })()
    """)
    time.sleep(0.8)
    res = run_js("""
    (function() {
        const items = Array.from(document.querySelectorAll("[role=menuitem], .mat-mdc-menu-item")).filter(el => el.offsetParent !== null && el.innerText.includes("1080p"));
        const up = items.pop();
        if (up) {
            up.click();
            return "CLICKED_1080P";
        }
        return "NO_1080P";
    })()
    """)
    return res


CONSUMED_SIZES = set()
for existing_dl in glob.glob(os.path.join(os.path.expanduser(os.environ.get("DOWNLOADS_DIR", "~/Downloads")), "*.mp4")):
    try:
        CONSUMED_SIZES.add(os.path.getsize(existing_dl))
    except Exception:
        pass


def download_single_card_1080p(idx, label, duration_sec=None):
    min_sz = min_bytes_for_duration(duration_sec or CLIP_DURATION_SEC)
    time.sleep(5.0)
    before = set(glob.glob(os.path.join(os.path.expanduser(os.environ.get("DOWNLOADS_DIR", "~/Downloads")), "*.mp4")))
    r = ""
    for _ in range(3):
        r = trigger_1080p_card(idx)
        if r == "CLICKED_1080P":
            break
        time.sleep(1.5)
    print(f"[{label}] Card {idx} trigger 1: {r}", flush=True)
    upscale_seen = False
    for attempt in range(75):
        time.sleep(3.0)
        now = set(glob.glob(os.path.join(os.path.expanduser(os.environ.get("DOWNLOADS_DIR", "~/Downloads")), "*.mp4"))) - before
        ready = [
            f
            for f in now
            if not os.path.exists(f + ".crdownload")
            and os.path.getsize(f) > min_sz
            and os.path.getsize(f) not in CONSUMED_SIZES
        ]
        if ready:
            f = sorted(ready, key=os.path.getmtime)[-1]
            sz = os.path.getsize(f)
            CONSUMED_SIZES.add(sz)
            print(f"[{label}] Downloaded: {os.path.basename(f)} ({sz//1024} KB)", flush=True)
            time.sleep(5.0)
            return f
        tail = run_js("document.body.innerText.slice(-350)")
        if "Upscaling your video" in tail:
            upscale_seen = True
        elif upscale_seen and attempt > 8:
            print(f"[{label}] Upscale toast cleared, clicking 1080p to fetch cached file...", flush=True)
            trigger_1080p_card(idx)
            upscale_seen = False
        elif not upscale_seen and attempt == 15:
            print(f"[{label}] No upscale toast seen after 45s, clicking 1080p once...", flush=True)
            trigger_1080p_card(idx)
    raise RuntimeError(f"Failed to download 1080p for {label} (card {idx})")


def catalog_and_sharpen_clip(item, downloaded_mp4):
    """Catalogs native Google Flow 1080p Upscaled clip losslessly (v6.2: zero harsh cas/unsharp skin oversharpening)."""
    code = item["code"]
    fname = item["filename"]
    dst = os.path.join(MASTER_DIR, fname)
    # v6.2: Google Flow's native 1080p Upscaled output is already tack-sharp when driven by Nano Banana 3 studio plates.
    # Applying cas=0.55 + unsharp=5:5:0.75:3:3:0.35 on top of native 1080p severely over-sharpens skin pores into harsh scratches.
    # Preserve the clean native 1080p file losslessly unless OPTICAL_SHARPEN=1 is explicitly requested (gentle cas=0.15 only).
    if os.environ.get("OPTICAL_SHARPEN", "0") == "1":
        try:
            subprocess.run(
                [
                    FFMPEG_BIN,
                    "-y",
                    "-i",
                    downloaded_mp4,
                    "-vf",
                    "cas=0.15",
                    "-c:v",
                    "libx264",
                    "-crf",
                    "16",
                    "-preset",
                    "fast",
                    "-c:a",
                    "copy",
                    dst,
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=90,
            )
        except Exception:
            shutil.copy2(downloaded_mp4, dst)
    else:
        shutil.copy2(downloaded_mp4, dst)

    sc = item["scene"]
    sc_dir = os.path.join(BY_SCENE_DIR, f"Scene_{sc:02d}")
    os.makedirs(sc_dir, exist_ok=True)
    link_dst = os.path.join(sc_dir, fname)
    if os.path.exists(link_dst):
        os.remove(link_dst)
    try:
        os.link(dst, link_dst)
    except Exception:
        shutil.copy2(dst, link_dst)

    jpg = os.path.join(THUMB_DIR, fname[:-4] + ".jpg")
    try:
        subprocess.run(
            [FFMPEG_BIN, "-y", "-ss", "00:00:03", "-i", dst, "-frames:v", "1", "-q:v", "2", jpg],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=15,
        )
        out = subprocess.check_output(
            [FFPROBE_BIN, "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,bit_rate", "-of", "json", dst],
            timeout=15,
        ).decode()
        st = json.loads(out)["streams"][0]
        print(
            f"Cataloged Native 1080p {code} ({item.get('camera')}) -> {fname} ({st['width']}x{st['height']} @ {int(st.get('bit_rate',0))//1000}k)",
            flush=True,
        )
    except Exception as e:
        print(f"Cataloged Native 1080p {code} -> {fname} (note: {e})", flush=True)


def is_clip_done(item):
    dst = os.path.join(MASTER_DIR, item["filename"])
    return os.path.exists(dst) and os.path.getsize(dst) > min_bytes_for_duration(get_clip_duration(item))


def run_camera_queue(camera_name, max_batches=None):
    for pass_num in range(1, 4):
        clean_failed_flow_cards()
        todo = [it for it in MANIFEST if it.get("camera") == camera_name and not is_clip_done(it)]
        print(f"\n[{camera_name.upper()} - Pass {pass_num}] Remaining clips to generate: {len(todo)}", flush=True)
        if not todo:
            break
        # Group by per-clip duration (10s [30 cr] first, then selective 15s [60 cr]) so Google Flow switches slider at most once per camera queue
        duration_groups = []
        for dur in sorted({get_clip_duration(it) for it in todo}):
            group_items = [it for it in todo if get_clip_duration(it) == dur]
            duration_groups.append((dur, group_items))

        batches_run = 0
        for dur_sec, group_items in duration_groups:
            if max_batches is not None and batches_run >= max_batches:
                break
            pill = set_flow_settings(duration_sec=dur_sec, enforce_16_9=True)
            print(
                f"[{camera_name.upper()}] Locked {dur_sec}s ({CREDITS_BY_DURATION.get(dur_sec, 30)} cr/clip) | {len(group_items)} clip(s) | Settings: {pill}",
                flush=True,
            )
            batches = [group_items[i : i + 2] for i in range(0, len(group_items), 2)]
            if max_batches is not None:
                batches = batches[: max(0, max_batches - batches_run)]
            for b_idx, batch in enumerate(batches, start=1):
                clean_failed_flow_cards()
                codes = [it["code"] for it in batch]
                print(
                    f"\n=== {camera_name.upper()} ({dur_sec}s) BATCH {b_idx}/{len(batches)}: {codes} ===",
                    flush=True,
                )
                for it in batch:
                    submit_clip_by_camera(it)
                time.sleep(12)
                arr = wait_top_n_ready(len(batch))
                for i, it in enumerate(batch):
                    card_idx = len(batch) - 1 - i
                    if card_idx < len(arr) and ("Failed" in arr[card_idx] or "can't generate" in arr[card_idx]):
                        print(f"[{it['code']}] Card {card_idx} reported generation failure, skipping for retry pass.", flush=True)
                        continue
                    try:
                        f = download_single_card_1080p(card_idx, it["code"], duration_sec=dur_sec)
                        catalog_and_sharpen_clip(it, f)
                    except Exception as e:
                        print(f"[{it['code']}] Error downloading/cataloging card {card_idx}: {e}", flush=True)
                clean_failed_flow_cards()
                batches_run += 1
        if max_batches is not None:
            break


def audit_rounded_borders(corner_threshold=5.0):
    """Gate 2A: Detects Omni 1.2 Flash rounded dark-border vignette frames across studio clips and removes them for full-bleed regeneration."""
    bordered = []
    for it in MANIFEST:
        if it.get("role") == "broll":
            continue
        p = os.path.join(MASTER_DIR, it["filename"])
        tp = os.path.join(THUMB_DIR, it["filename"][:-4] + ".jpg")
        if not os.path.exists(p) or not os.path.exists(tp):
            continue
        arr = np.array(Image.open(tp), dtype=np.float32)
        corners = [
            float(arr[:12, :12].mean()),
            float(arr[:12, -12:].mean()),
            float(arr[-12:, :12].mean()),
            float(arr[-12:, -12:].mean()),
        ]
        if max(corners) < corner_threshold:
            bordered.append((it["code"], it.get("camera"), [round(c, 1) for c in corners]))
            print(
                f"[ROUNDED BORDER ARTIFACT] {it['code']} ({it.get('camera')}): 4-corner brightness={[round(c, 1) for c in corners]} -> Removing for full-bleed regeneration",
                flush=True,
            )
            os.remove(p)
    return bordered


def audit_camera_lock_full_duration(mad_threshold=15.0):
    """Scans every second (1 fps, e.g. 1s..15s) across the full duration of every studio clip against its reference plate and removes any drifted clip."""
    plates = {}
    for cam, pfile in (
        ("wide_2shot", PLATE_WIDE),
        ("cam_a_chate_closeup", PLATE_CAMA),
        ("cam_b_roohi_closeup", PLATE_CAMB),
    ):
        ppath = os.path.join(MASTER_DIR, pfile)
        if os.path.exists(ppath):
            plates[cam] = np.array(
                Image.open(ppath).resize((160, 90)), dtype=np.float32
            )

    drifted = []
    for it in MANIFEST:
        cam = it.get("camera")
        if cam not in plates:
            continue
        p = os.path.join(MASTER_DIR, it["filename"])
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
                "fps=1,scale=160:90",
                "-f",
                "rawvideo",
                "-pix_fmt",
                "rgb24",
                "-",
            ],
            stderr=subprocess.DEVNULL,
        )
        n_frames = len(raw) // (160 * 90 * 3)
        if n_frames == 0:
            continue
        frames = (
            np.frombuffer(raw[: n_frames * 160 * 90 * 3], dtype=np.uint8)
            .reshape((n_frames, 90, 160, 3))
            .astype(np.float32)
        )
        mads = [
            round(float(np.mean(np.abs(frames[i] - plates[cam]))), 1)
            for i in range(n_frames)
        ]
        if max(mads) > mad_threshold:
            drifted.append((it["code"], cam, max(mads), mads))
            print(
                f"[CAMERA-LOCK DRIFT] {it['code']} ({cam}): max MAD={max(mads)} | 1s..{n_frames}s={mads} -> Removing for regeneration",
                flush=True,
            )
            os.remove(p)
    return drifted


# Backward-compatible alias for older episode runner scripts
audit_camera_lock_1s_to_10s = audit_camera_lock_full_duration


def audit_speech_with_whisper():
    """Gate 3: Runs faster-whisper on every studio clip to verify Marathi dialogue accuracy and catch garbled/mismatched audio."""
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        print("Note: faster_whisper not installed in active python; skipping Gate 3 speech audit.", flush=True)
        return []

    model = WhisperModel("small", device="cpu", compute_type="int8")

    def words_set(s):
        return set(re.findall(r"[\u0900-\u097F]+", s))

    flagged = []
    for it in MANIFEST:
        if it.get("role") == "broll":
            continue
        p = os.path.join(MASTER_DIR, it["filename"])
        if not os.path.exists(p):
            continue
        segs, info = model.transcribe(p, language="mr")
        tr = " ".join(s.text for s in segs).strip()
        target_w = words_set(it["text"])
        tr_w = words_set(tr)
        best_code = it["code"]
        best_score = len(target_w & tr_w)
        for other in MANIFEST:
            if other.get("role") == "broll":
                continue
            sc = len(words_set(other["text"]) & tr_w)
            if sc > best_score + 1:
                best_score = sc
                best_code = other["code"]
        if best_code != it["code"] or (best_score == 0 and len(tr_w) == 0):
            lang_prob = round(getattr(info, "language_probability", 0.0), 3)
            print(
                f"[SPEECH QA FLAGGED] {it['code']} ({it['camera']}): best_code={best_code}, score={best_score}, mr_prob={lang_prob}, transcript={tr[:70]} -> Removing for regeneration",
                flush=True,
            )
            flagged.append(it["code"])
            os.remove(p)
    return flagged


def audit_and_assemble_master(master_filename="EPISODE_FULL_DOCUMENTARY_1080P_MASTER.mp4", max_qa_passes=3):
    # Closed-loop Gate 2A (Rounded Border), Gate 2B (1s..15s full-duration MAD), & Gate 3 (faster-whisper Marathi speech) with up to 3 post-regeneration verification passes
    last_regenerated = []
    for qa_pass in range(1, max_qa_passes + 1):
        print(f"\n=== CLOSED-LOOP QA AUDIT PASS {qa_pass}/{max_qa_passes} ===", flush=True)
        bordered = audit_rounded_borders(corner_threshold=5.0)
        drifted = audit_camera_lock_full_duration(mad_threshold=15.0)
        visual_bad = [b[0] for b in bordered] + [d[0] for d in drifted]
        if visual_bad:
            print(f"Auto-regenerating {len(visual_bad)} visually flagged studio clips ({visual_bad})...", flush=True)
            for cam in ("cam_a_chate_closeup", "cam_b_roohi_closeup", "wide_2shot"):
                run_camera_queue(cam)

        bad_speech = audit_speech_with_whisper()
        if bad_speech:
            print(f"Auto-regenerating {len(bad_speech)} speech-flagged studio clips ({bad_speech})...", flush=True)
            for cam in ("cam_a_chate_closeup", "cam_b_roohi_closeup", "wide_2shot"):
                run_camera_queue(cam)

        last_regenerated = sorted(set(visual_bad + bad_speech))
        if not last_regenerated:
            print("All studio clips passed Gate 2A (Full-Bleed Borders), Gate 2B (Camera-Lock MAD <= 15.0), and Gate 3 (Marathi Speech QA)!", flush=True)
            break

    if last_regenerated:
        print(
            f"[QA NOTICE] Pass {max_qa_passes}/{max_qa_passes} regenerated {last_regenerated}; verify these clip(s) directly (MAD + audio check) if Whisper false-flagged a deep baritone voice.",
            flush=True,
        )

    missing, low_res, dups = [], [], []
    hashes = {}
    for it in MANIFEST:
        p = os.path.join(MASTER_DIR, it["filename"])
        if not os.path.exists(p):
            missing.append(it["code"])
            continue
        h = hashlib.md5(open(p, "rb").read()).hexdigest()
        if h in hashes:
            dups.append((hashes[h], it["code"]))
        else:
            hashes[h] = it["code"]
        out = subprocess.check_output(
            [FFPROBE_BIN, "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,bit_rate", "-of", "json", p]
        ).decode()
        st = json.loads(out)["streams"][0]
        if st["width"] != 1920 or st["height"] != 1080:
            low_res.append((it["code"], st["width"], st["height"]))

    print(
        f"Post-Flight Audit: {len(MANIFEST) - len(missing)}/{len(MANIFEST)} clips | Missing: {missing} | Low-Res: {low_res} | Duplicates: {dups}",
        flush=True,
    )
    if missing or low_res or dups:
        raise RuntimeError("Post-Flight QA Audit failed! Resolve missing/low-res/duplicate clips before master assembly.")

    concat_list_path = os.path.join(MASTER_DIR, "episode_concat_list.txt")
    with open(concat_list_path, "w", encoding="utf-8") as f:
        for item in MANIFEST:
            clip_path = os.path.join(MASTER_DIR, item["filename"])
            escaped_path = clip_path.replace("'", "'\\''")
            f.write(f"file '{escaped_path}'\n")

    output_master = os.path.join(MASTER_DIR, master_filename)
    subprocess.run(
        [
            FFMPEG_BIN,
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            concat_list_path,
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-ar",
            "48000",
            "-ac",
            "2",
            "-af",
            "aresample=async=1:first_pts=0",
            "-movflags",
            "+faststart",
            output_master,
        ],
        check=True,
    )
    print(f"Master 1080p Documentary rendered: {output_master}", flush=True)


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"
    if mode == "init_new_project":
        proj_name = sys.argv[2] if len(sys.argv) > 2 else os.environ.get("FLOW_PROJECT_NAME")
        create_new_flow_project(proj_name)
    elif mode == "credits":
        est = estimate_manifest_credits()
        print(
            f"Episode Credit Plan: {est['total_clips']} clips ({est['clips_10s']}x10s @ 30cr + {est['clips_15s']}x15s @ 60cr) "
            f"| Duration: {est['total_seconds']/60:.1f} min | Total: {est['total_credits']} credits ({est['credits_per_sec']} cr/sec)",
            flush=True,
        )
    elif mode == "upload_plates":
        upload_plates_to_flow()
    elif mode == "assemble":
        audit_and_assemble_master()
    elif mode in ("wide_2shot", "cam_a_chate_closeup", "cam_b_roohi_closeup", "broll"):
        limit = int(sys.argv[2]) if len(sys.argv) > 2 else None
        run_camera_queue(mode, limit)
    else:
        limit = int(sys.argv[2]) if len(sys.argv) > 2 else None
        for cam in ("cam_a_chate_closeup", "cam_b_roohi_closeup", "wide_2shot", "broll"):
            run_camera_queue(cam, limit)
        audit_and_assemble_master()
    print("\n=== MULTI-CAM 3-CAMERA + B-ROLL ENGINE (v6.2 — NATURAL 1080p HYBRID 10s/15s) COMPLETED SUCCESSFULLY ===", flush=True)
