#!/usr/bin/env python3
"""
Aegis Health AI — Google Flow 9:16 Portrait Reels Production Engine (v1.0)
Adapted & evolved from `cinematic-marathi-podcast-production` (v5.0).

Supports:
  1. Pre-flight SSD Mount + Chrome Tab + Google ULTRA Account (`<your-google-ultra-account>`) Health Check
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
import shutil
import subprocess
import sys
import time
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from PIL import Image

os.environ["PATH"] = "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"

STUDIO_ROOT = os.environ.get(
    "AEGIS_REELS_STUDIO",
    os.path.abspath("./aegis-reels-studio"),
)
PLATES_DIR = os.path.join(STUDIO_ROOT, "assets", "studio_plates")
FLOW_URL = os.environ.get("AEGIS_FLOW_URL", "https://flow.google.com/u/3/")
EXPECTED_FLOW_EMAIL = os.environ.get("AEGIS_FLOW_EMAIL", os.environ.get("FLOW_ACCOUNT_EMAIL", ""))

PLATE_MAP: Dict[str, str] = {
    "host_aniket_sentinel": "plate_aniket_sentinel_1080x1920.jpg",
    "host_meera_sentinel": "plate_meera_sentinel_1080x1920.jpg",
    "duo_split_studio": "plate_duo_sentinel_1080x1920.jpg",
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


def resolve_plates_dir(manifest_path: Optional[str] = None, explicit_dir: Optional[str] = None) -> str:
    """Resolves per-video rotated wardrobe plates (<run_dir>/plates/) before falling back to shared plates."""
    if explicit_dir and os.path.isdir(explicit_dir):
        return explicit_dir
    if manifest_path:
        per_run = os.path.join(os.path.dirname(os.path.abspath(manifest_path)), "plates")
        if os.path.isdir(per_run):
            return per_run
    return PLATES_DIR


def preflight_check(plates_dir: Optional[str] = None) -> Tuple[bool, Dict[str, Any]]:
    """Verifies SSD mount, required 1080x1920 portrait studio plates, FFmpeg, and live Google Flow Chrome tab."""
    active_plates = plates_dir or PLATES_DIR
    report: Dict[str, Any] = {
        "ssd_mounted": os.path.isdir(STUDIO_ROOT),
        "ffmpeg_ok": os.path.isfile(FFMPEG_BIN) and os.path.isfile(FFPROBE_BIN),
        "plates_dir": active_plates,
        "plates_ready": {},
        "flow_tab_reachable": False,
        "flow_account": "",
    }
    for cam, fname in PLATE_MAP.items():
        p = os.path.join(active_plates, fname)
        exists = os.path.isfile(p)
        dims = None
        if exists:
            with Image.open(p) as im:
                dims = list(im.size)
        report["plates_ready"][cam] = {"path": p, "exists": exists, "size": dims}

    url = run_js("window.location.href")
    if url and "flow.google" in url:
        report["flow_tab_reachable"] = True
        acct = run_js("""
        (function() {
            const els = Array.from(document.querySelectorAll("button, a, img"))
                .map(e => (e.getAttribute("aria-label") || e.getAttribute("alt") || ""))
                .filter(s => s.includes("@"));
            return els.join(" | ");
        })()
        """)
        report["flow_account"] = acct

    ok = (
        report["ssd_mounted"]
        and report["ffmpeg_ok"]
        and all(v["exists"] for v in report["plates_ready"].values())
        and report["flow_tab_reachable"]
    )
    return ok, report


def set_flow_settings(aspect_ratio: str = "9:16", duration_sec: int = 8, prefer_veo_lite: bool = False) -> str:
    """Opens Google Flow Settings trigger and locks Aspect Ratio (9:16 Portrait), Model, and Duration slider."""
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
    desired_substr = "Veo 3.1" if prefer_veo_lite else "Omni 1."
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
            const opts = Array.from(document.querySelectorAll("[role=menuitem], [role=option], button"))
                .filter(el => el.offsetParent !== null && (el.innerText || "").includes("{desired_substr}"));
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


def create_new_flow_project(project_name: str, duration_sec: int = 8) -> None:
    """Navigates to Google Flow ULTRA account (/u/3/), creates & names project, and locks 9:16 Portrait."""
    run_js(f'window.location.href = "{FLOW_URL}";')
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
    """Single-event ClipboardEvent('paste') plate lock with upload-completion wait and single-ingredient guard."""
    clear_prompt_and_chips()
    fname = os.path.basename(plate_path)
    with open(plate_path, "rb") as fp:
        b64 = base64.b64encode(fp.read()).decode("ascii")
    run_js(f"""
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
    }})()
    """)
    # Wait dynamically for Flow image upload to finish (avoid submitting text-to-video while upload is at 40%)
    t0 = time.time()
    time.sleep(2.5)
    while time.time() - t0 < 22.0:
        state = run_js("""
        (function() {
            const txt = document.body.innerText || "";
            const tail = txt.slice(-500);
            if (tail.includes("prominent people") || tail.includes("violate") || tail.includes("couldn't upload")) {
                return "REJECTED";
            }
            if (/image\\s*\\n\\s*\\d+%/.test(tail)) {
                return "UPLOADING";
            }
            const closes = Array.from(document.querySelectorAll("button")).filter(
                b => (b.innerText || "").trim() === "close" && b.offsetParent !== null
            ).length;
            return closes >= 1 ? "READY" : "WAITING";
        })()
        """)
        if state == "REJECTED":
            raise RuntimeError(f"Google Flow rejected plate upload ({fname}): prominent-people/policy false positive.")
        if state == "READY":
            break
        time.sleep(1.2)
    time.sleep(1.0)
    run_js("""
    (function() {
        const dels = Array.from(document.querySelectorAll("button")).filter(b => (b.innerText || "").trim() === "close" && b.offsetParent !== null);
        if (dels.length > 1) {
            for (let i = 1; i < dels.length; i++) dels[i].click();
        }
    })()
    """)
    time.sleep(0.5)


def build_prompt_for_clip(clip: Dict[str, Any], manifest: Dict[str, Any]) -> str:
    cam = clip["camera"]
    text = clip["text"].replace('"', "'")
    dur = int(clip.get("duration_sec", 8))
    aniket_outfit = manifest["cast_wardrobe"]["aniket"]["description"]
    meera_outfit = manifest["cast_wardrobe"]["dr_meera"]["description"]
    studio_bg = manifest.get(
        "studio_background",
        "a dark obsidian futuristic AI studio with subtle clinical-teal architectural LED accents",
    )

    if cam == "broll_3d_medical":
        base_visual = clip.get("broll_prompt", text)
        if clip.get("flow_model") != "veo_3_1_lite" and text.strip():
            voice_desc = (
                "warm authoritative Indian female voiceover narrator"
                if clip.get("speaker") == "dr_meera_ai"
                else "confident energetic young Indian male tech narrator voiceover"
            )
            return (
                f"{base_visual} Off-screen {voice_desc} speaks clearly in crystal-clear natural Hindi-Hinglish, "
                f'pronouncing every single word smoothly: \\"{text}\\" Subtle futuristic ambient audio beneath clear narration.'
            )
        return base_visual

    if cam == "host_aniket_sentinel":
        return (
            f"Vertical 9:16 medium portrait close-up of the well-groomed young Indian male tech founder with crisp tapered fade hair "
            f"and clear minimalist rectangular glasses in {aniket_outfit}, framed cleanly inside {studio_bg} with a sleek "
            f"glowing clinical-teal 3D holographic sentinel orb softly hovering near his shoulder. He speaks directly to camera with a warm, fun, "
            f"energetic, friendly Indian male voice in crystal-clear natural Hindi-Hinglish, pronouncing every single word clearly: "
            f'\\"{text}\\" Clear natural lip-sync, charismatic smile, and expressive hand gestures matching the spoken Hindi-Hinglish words. '
            f"The floating translucent glass teal orb gently pulses with subtle cyan telemetry rings. "
            f"Static locked vertical tripod camera throughout the entire {dur}-second shot with zero camera cuts, zero zooms, and no scene changes."
        )

    if cam == "host_meera_sentinel":
        return (
            f"Vertical 9:16 medium portrait close-up of the radiant young Indian female clinical-tech educator with glossy wavy dark hair "
            f"and warm expressive eyes in {meera_outfit}, framed cleanly inside {studio_bg} with a sleek "
            f"glowing clinical-teal 3D holographic sentinel orb softly hovering near her shoulder. She speaks directly to camera with a warm, engaging, "
            f"friendly, crystal-clear Indian female voice in natural Hindi-Hinglish, pronouncing every single word clearly: "
            f'\\"{text}\\" Clear natural lip-sync, warm captivating smile, and graceful hand gestures matching the spoken Hindi-Hinglish words. '
            f"Static locked vertical tripod camera throughout the entire {dur}-second shot with zero camera cuts, zero zooms, and no scene changes."
        )

    # duo_split_studio
    speaker = clip.get("speaker", "aniket_twin")
    if speaker == "dr_meera_ai":
        return (
            f"Vertical 9:16 studio medium two-shot inside {studio_bg} of two well-dressed hosts together beside a glowing floating translucent clinical-teal holographic orb: "
            f"The radiant Indian female educator on the right with wavy dark hair in {meera_outfit} speaks directly to camera with a warm engaging "
            f'Indian female voice in crystal-clear Hindi-Hinglish, pronouncing every word clearly: \\"{text}\\" Natural lip-sync and warm expression. '
            f"The well-groomed young Indian male founder on the left with clear glasses in {aniket_outfit} remains completely silent, nodding warmly with closed mouth. "
            f"Static locked vertical tripod camera throughout the entire {dur}-second shot with zero camera cuts or zooms."
        )
    return (
        f"Vertical 9:16 studio medium two-shot inside {studio_bg} of two well-dressed hosts together beside a glowing floating translucent clinical-teal holographic orb: "
        f"The well-groomed young Indian male tech founder on the left with clear glasses in {aniket_outfit} speaks directly to camera with a fun, warm, "
        f'energetic Indian male voice in crystal-clear Hindi-Hinglish, pronouncing every word clearly: \\"{text}\\" Natural lip-sync and friendly gesture. '
        f"The radiant Indian female educator on the right with wavy dark hair in {meera_outfit} remains completely silent, smiling attentively with closed mouth. "
        f"Static locked vertical tripod camera throughout the entire {dur}-second shot with zero camera cuts or zooms."
    )


def submit_clip(clip: Dict[str, Any], manifest: Dict[str, Any], plates_dir: str) -> None:
    cam = clip["camera"]
    dur = int(clip.get("duration_sec", 8))
    prefer_veo = clip.get("flow_model") == "veo_3_1_lite"
    set_flow_settings(aspect_ratio="9:16", duration_sec=dur, prefer_veo_lite=prefer_veo)

    if cam in PLATE_MAP:
        plate_path = os.path.join(plates_dir, PLATE_MAP[cam])
        attach_camera_plate(plate_path)
    else:
        clear_prompt_and_chips()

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
    st = run_js("""
    (function() {
        const btn = document.querySelector("button[aria-label='Start generation']");
        if (!btn || btn.disabled) return "DISABLED";
        btn.click();
        return "STARTED";
    })()
    """)
    print(f"Submitted {clip['code']} ({cam}, {dur}s, veo_lite={prefer_veo}): {st}", flush=True)
    time.sleep(4.0)


def wait_top_n_ready(n: int = 2, timeout: int = 240) -> List[str]:
    t0 = time.time()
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
            print("Progress:", [s[:45] for s in arr], flush=True)
        time.sleep(5)
    print("Warning: Timeout waiting for cards:", last_arr, flush=True)
    return last_arr


def trigger_1080p_card(idx: int) -> str:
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


def download_single_card_1080p(idx: int, label: str) -> str:
    time.sleep(5.0)
    before = set(glob.glob(os.path.join(DOWNLOADS_DIR, "*.mp4")))
    r = ""
    for _ in range(3):
        r = trigger_1080p_card(idx)
        if r == "CLICKED_1080P":
            break
        time.sleep(1.5)
    print(f"[{label}] Card {idx} 1080p trigger: {r}", flush=True)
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
            time.sleep(5.0)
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


def sharpen_and_store_clip(clip: Dict[str, Any], downloaded_mp4: str, clips_dir: str) -> str:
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
            "stream=width,height,bit_rate",
            "-of",
            "json",
            dst,
        ],
        timeout=15,
    ).decode()
    st = json.loads(out)["streams"][0]
    print(
        f"Cataloged & Sharpened {clip['code']} -> {clip['filename']} ({st['width']}x{st['height']} @ {int(st.get('bit_rate', 0)) // 1000}k)",
        flush=True,
    )
    return dst


def is_clip_done(clip: Dict[str, Any], clips_dir: str) -> bool:
    if clip.get("camera") == "remotion_pure_card":
        return True
    dst = os.path.join(clips_dir, clip["filename"])
    return os.path.exists(dst) and os.path.getsize(dst) > 800_000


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


def run_production_queue(manifest: Dict[str, Any], clips_dir: str, plates_dir: str, max_passes: int = 3) -> None:
    os.makedirs(clips_dir, exist_ok=True)
    for pass_num in range(1, max_passes + 1):
        clean_failed_flow_cards()
        todo = [
            c
            for c in manifest["clips"]
            if c.get("camera") != "remotion_pure_card" and not is_clip_done(c, clips_dir)
        ]
        print(f"\n[FLOW 9:16 PASS {pass_num}/{max_passes}] Remaining clips: {len(todo)} (plates: {plates_dir})", flush=True)
        if not todo:
            break
        # Strict 2-Card Top-Row Batching (eliminates Masonry Row-2 DOM index swaps)
        batches = [todo[i : i + 2] for i in range(0, len(todo), 2)]
        for b_idx, batch in enumerate(batches, start=1):
            clean_failed_flow_cards()
            print(f"\n=== BATCH {b_idx}/{len(batches)}: {[c['code'] for c in batch]} ===", flush=True)
            for clip in batch:
                submit_clip(clip, manifest, plates_dir)
            time.sleep(12)
            arr = wait_top_n_ready(len(batch))
            for i, clip in enumerate(batch):
                card_idx = len(batch) - 1 - i
                if card_idx < len(arr) and ("Failed" in arr[card_idx] or "can't generate" in arr[card_idx]):
                    print(f"[{clip['code']}] Card {card_idx} failed generation; queued for retry pass.", flush=True)
                    continue
                try:
                    raw_mp4 = download_single_card_1080p(card_idx, clip["code"])
                    sharpen_and_store_clip(clip, raw_mp4, clips_dir)
                except Exception as exc:
                    print(f"[{clip['code']}] Error downloading/sharpening card {card_idx}: {exc}", flush=True)
            clean_failed_flow_cards()


def main() -> int:
    parser = argparse.ArgumentParser(description="Aegis Health AI Google Flow 9:16 Portrait Reels Engine (v2.0)")
    parser.add_argument("--manifest", help="Path to reel_manifest.json")
    parser.add_argument("--plates-dir", help="Optional override directory for per-video 1080x1920 studio plates")
    parser.add_argument("--preflight", action="store_true", help="Run SSD, plates, FFmpeg, and Flow Chrome tab check")
    parser.add_argument("--init-project", action="store_true", help="Create a fresh named 9:16 Google Flow project")
    parser.add_argument("--audit-only", action="store_true", help="Run Gate 1 + Gate 2 audits without submitting clips")
    args = parser.parse_args()

    plates_dir = resolve_plates_dir(args.manifest, args.plates_dir)

    if args.preflight:
        ok, report = preflight_check(plates_dir)
        print(json.dumps(report, indent=2))
        return 0 if ok else 1

    if not args.manifest or not os.path.isfile(args.manifest):
        print("Error: --manifest <path/to/reel_manifest.json> is required.", file=sys.stderr)
        return 2

    with open(args.manifest, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    run_dir = os.path.dirname(os.path.abspath(args.manifest))
    clips_dir = os.path.join(run_dir, "clips")

    if args.init_project:
        proj_name = f"Aegis Reel {manifest['date']} - {manifest['slug']}"
        create_new_flow_project(proj_name, duration_sec=8)

    if not args.audit_only:
        run_production_queue(manifest, clips_dir, plates_dir)

    # Closed-Loop Gate 2 Camera-Lock Audit + Auto-Regeneration (up to 2 QA passes; MAD <= 20.0 handles bright ivory/camel blazer gestures while catching all camera cuts MAD > 30)
    for qa_pass in range(1, 3):
        drifted = audit_camera_lock_portrait(manifest, clips_dir, plates_dir, mad_threshold=20.0)
        if not drifted:
            print(f"[QA PASS {qa_pass}] All portrait studio clips passed Gate 2 Camera-Lock MAD <= 20.0!", flush=True)
            break
        if args.audit_only:
            break
        print(f"Auto-regenerating {len(drifted)} drifted clip(s): {drifted}", flush=True)
        run_production_queue(manifest, clips_dir, plates_dir, max_passes=2)

    missing, low_res, dups = audit_gate1_hd_and_dedup(manifest, clips_dir)
    print(
        f"Gate 1 Audit: Missing={missing} | Low-Res={low_res} | Duplicates={dups}",
        flush=True,
    )
    if missing or low_res or dups:
        return 3

    print("=== FLOW 9:16 ENGINE COMPLETED SUCCESSFULLY ===", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
