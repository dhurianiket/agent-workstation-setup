#!/usr/bin/env python3
"""
Aegis Health AI x doorlessai/explainer-video Unified Hybrid Bridge (v2.0 / Engine v13.0)

Deeply combines doorlessai/explainer-video's 133 deterministic Three.js / HiDPI Canvas 3D styles
($0 Flow credits) with Aegis Reels Studio's:
  - Curated Aegis Pillar & Topic Style Recommender (--recommend-style)
  - Automatic Aegis §19 Caption-Safe Obstacle & Duration Scaffolder (--scaffold <style-id>)
  - Automated readcheck.mjs --aspect 9:16 QA gate catching text-on-caption collisions BEFORE render
  - Smart High-CTR Cover Frame Auto-Picker (--auto-poster) scoring 3D richness vs headline clarity
  - Frame-Accurate Foley-to-Aegis 13-Sound 48 kHz Studio SFX Event Bridge (manifest["sfx_cues"])
  - Seamless native_explainer_beat playback inside AegisPure3DCinemaReel (1:1 sharpness, zero zoom jolt)
  - Hybrid per-beat mixing with Flow ULTRA Veo 3.1 Lite (keep_existing_video: true)
  - Daily AI Avatar Talking Duo ACT02 3D Proof Clip Bridge (--duo-proof-clip)

Usage:
  # 1. Recommend best 3D/Canvas styles for a pillar + topic
  python3 explainer_video_bridge.py --recommend-style --pillar ai_concept --topic "How LLM Self-Attention Works"

  # 2. Scaffold an Aegis §19-safe scene from any of the 133 styles
  python3 explainer_video_bridge.py --run-dir "<daily_runs/run_id>" --scaffold llm-transformer-3d

  # 3. Validate, render 9:16 master ($0 cr), bridge Foley SFX, pick best cover, and wire beats
  python3 explainer_video_bridge.py --run-dir "<daily_runs/run_id>" --auto-poster

  # 4. Render & wire an ACT02 3D proof clip into AegisTalkingDuoReel ($0 cr)
  python3 explainer_video_bridge.py --run-dir "<daily_runs/run_id>" --duo-proof-clip
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from typing import Any, Dict, List, Optional, Tuple

EXPLAINER_ROOT = os.environ.get(
    "EXPLAINER_ROOT",
    os.path.expanduser("~/.agent-workstation/repo/tools/explainer-video"),
)
NODE_BIN = os.environ.get("NODE_BIN") or shutil.which("node") or "node"
if not os.path.isfile(NODE_BIN):
    NODE_BIN = "node"
FFMPEG_BIN = os.environ.get("FFMPEG_BIN") or shutil.which("ffmpeg") or (os.path.expanduser("~/.miniforge_ssd_link/bin/ffmpeg") if os.path.exists(os.path.expanduser("~/.miniforge_ssd_link/bin/ffmpeg")) else "ffmpeg")
FFPROBE_BIN = os.environ.get("FFPROBE_BIN") or shutil.which("ffprobe") or (os.path.expanduser("~/.miniforge_ssd_link/bin/ffprobe") if os.path.exists(os.path.expanduser("~/.miniforge_ssd_link/bin/ffprobe")) else "ffprobe")

# 14 doorlessai/explainer-video Foley cues -> verified Aegis 48kHz stereo studio WAV stems
FOLEY_TO_AEGIS_SFX: Dict[str, Tuple[str, float]] = {
    "whoosh": ("whoosh_fast", 0.22),
    "paper_flip": ("whoosh_fast", 0.18),
    "marker": ("pop_card", 0.18),
    "pop": ("pop_card", 0.18),
    "click": ("ui_click", 0.16),
    "keystroke": ("key_tap", 0.14),
    "riser": ("riser_swell", 0.22),
    "sub_drop": ("bass_drop", 0.26),
    "chime": ("check_ding", 0.18),
    "radar_ping": ("check_ding", 0.16),
    "data_tick": ("ui_click", 0.14),
    "glitch": ("glitch_tick", 0.20),
    "shutter": ("shutter_snap", 0.20),
    "stamp": ("sub_hit", 0.24),
}

# Curated high-retention Aegis pillar/topic -> doorlessai/explainer-video style catalog
CURATED_AEGIS_STYLES: List[Dict[str, Any]] = [
    # Medical AI, Biology & Lab Literacy
    {
        "id": "amerra-medical-3d",
        "pillars": ["medical_ai", "lab_literacy", "health_explainer", "india_health"],
        "keywords": ["tissue", "organ", "airway", "nose", "lung", "heart", "artery", "medical", "device", "clinical", "anatomy", "body", "spray", "inhaler"],
        "why": "Clinical 3D tissue & anatomical cutaway (@Amerra benchmark)",
    },
    {
        "id": "organ-physiology-anim",
        "pillars": ["medical_ai", "lab_literacy", "health_explainer"],
        "keywords": ["blood", "heart", "cardiac", "cholesterol", "apob", "ldl", "lpa", "glucose", "hba1c", "cbc", "kidney", "liver", "artery", "circulation", "sugar", "bp"],
        "why": "Clean clinical anatomy & bloodflow physiology (@AniMedical benchmark)",
    },
    {
        "id": "bio-cellular-micro",
        "pillars": ["medical_ai", "lab_literacy", "health_explainer"],
        "keywords": ["pancreas", "insulin", "diabetes", "thyroid", "cell", "hormone", "metabolism", "beta", "organ", "gland", "biomarker"],
        "why": "3D medical anatomy & cellular cutaway (@NucleusMedicalMedia benchmark)",
    },
    {
        "id": "cellular-bio-3d",
        "pillars": ["medical_ai", "lab_literacy", "health_explainer"],
        "keywords": ["cell", "atp", "mitochondria", "dna", "gene", "genetic", "protein", "enzyme", "molecular", "vitamin", "b12", "immune", "cancer"],
        "why": "Bioluminescent microscopic 3D molecular biology (@CorticalStudios benchmark)",
    },
    {
        "id": "dopamine-brain-spike",
        "pillars": ["medical_ai", "health_explainer", "ai_concept"],
        "keywords": ["brain", "dopamine", "sleep", "stress", "cortisol", "habit", "neural", "mental", "scroll", "addiction", "screen", "neuron"],
        "why": "Neural pathway medical diagram (@AlilaMedicalMedia benchmark)",
    },
    {
        "id": "pharma-moa-whiteboard",
        "pillars": ["medical_ai", "lab_literacy", "health_explainer"],
        "keywords": ["drug", "medicine", "glp1", "ozempic", "statin", "metformin", "tablet", "pill", "receptor", "pharma", "side effect", "fda", "moa"],
        "why": "Pharmacology mechanism-of-action whiteboard (@SpeedPharmacology benchmark)",
    },
    {
        "id": "anatomy-orbit-tutorial",
        "pillars": ["medical_ai", "health_explainer"],
        "keywords": ["muscle", "bone", "joint", "spine", "knee", "shoulder", "posture", "orthopedic", "back pain", "skeleton"],
        "why": "3D anatomy orbit tutorial (@AnatomyZone benchmark)",
    },
    # AI Architecture, Math & Systems
    {
        "id": "llm-transformer-3d",
        "pillars": ["ai_concept", "tech_ai", "ai_update"],
        "keywords": ["llm", "transformer", "attention", "chatgpt", "gemini", "claude", "token", "embedding", "softmax", "neural", "model", "gpt", "reasoning", "context"],
        "why": "3Blue1Brown 3D matrix, embeddings & self-attention (@3Blue1Brown benchmark)",
    },
    {
        "id": "agent-swarm-orch",
        "pillars": ["ai_concept", "tech_ai", "ai_update", "automation"],
        "keywords": ["agent", "swarm", "mcp", "multi-agent", "workflow", "orchestrator", "autonomous", "skill", "tool", "claude code", "hermes", "antigravity"],
        "why": "Multi-agent 3D topology & autonomous workflow graph",
    },
    {
        "id": "local-vs-cloud-stack",
        "pillars": ["ai_concept", "tech_ai", "ai_update", "medical_ai"],
        "keywords": ["local", "offline", "privacy", "cloud", "ollama", "llama", "private", "on-device", "npu", "laptop", "report", "data"],
        "why": "Cloud vs local private AI architecture comparison",
    },
    {
        "id": "branch-hardware-3d",
        "pillars": ["ai_concept", "tech_ai", "ai_update"],
        "keywords": ["chip", "gpu", "cpu", "silicon", "nvidia", "tpu", "processor", "transistor", "hardware", "npu", "memory", "vram", "ram"],
        "why": "3D microchip & silicon cutaway (@BranchEducation benchmark)",
    },
    {
        "id": "exploded-3d",
        "pillars": ["ai_concept", "tech_ai", "ai_update"],
        "keywords": ["superchip", "datacenter", "cooling", "server", "blackwell", "cluster", "compute", "rack", "ai infrastructure"],
        "why": "3D liquid-cooled AI compute node cutaway (@Animagraffs benchmark)",
    },
    {
        "id": "system-arch-iso",
        "pillars": ["ai_concept", "tech_ai", "automation"],
        "keywords": ["system design", "cache", "api", "rag", "vector", "database", "latency", "edge", "cloudflare", "architecture", "pipeline"],
        "why": "Isometric cloud & system architecture diagram (@ByteByteGo benchmark)",
    },
    {
        "id": "algorithm-manim-canvas",
        "pillars": ["ai_concept", "tech_ai"],
        "keywords": ["algorithm", "search", "graph", "tree", "sort", "math", "optimization", "reinforcement", "diffusion"],
        "why": "Animated algorithm visualizer canvas (@Reducible benchmark)",
    },
    {
        "id": "quantum-fluid-shader",
        "pillars": ["ai_concept", "tech_ai", "ai_update"],
        "keywords": ["frontier", "quantum", "launch", "helium", "neon", "v4", "breakthrough", "wave", "next-gen"],
        "why": "Iridescent WebGL wavefield for frontier model reveals",
    },
    # Tool Swaps, GitHub Repos & Cost Breakdowns
    {
        "id": "api-cost-showdown",
        "pillars": ["tech_ai", "ai_update", "tool_swap", "automation"],
        "keywords": ["free", "price", "cost", "rupee", "rs", "dollar", "subscription", "paid", "open source", "swap", "cheap", "budget", "api", "save"],
        "why": "SaaS vs open-source itemized cost tear-down",
    },
    {
        "id": "github-3d-skyline",
        "pillars": ["tech_ai", "ai_update", "tool_swap", "automation"],
        "keywords": ["github", "repo", "open source", "stars", "commit", "release", "developer", "mit"],
        "why": "3D open-source GitHub repository skyline showcase",
    },
    {
        "id": "cli-terminal-launch",
        "pillars": ["tech_ai", "ai_update", "tool_swap", "automation"],
        "keywords": ["cli", "terminal", "npx", "pip", "install", "command", "script", "sdk", "coding"],
        "why": "Frosted 3D CLI walkthrough & command demo",
    },
    {
        "id": "old-vs-new-workflow",
        "pillars": ["tech_ai", "automation", "tool_swap", "ai_concept"],
        "keywords": ["before", "after", "manual", "automation", "faster", "speed", "prompt", "edit", "workflow", "compare"],
        "why": "Manual vs AI split-screen workflow comparison",
    },
    {
        "id": "before-after-ux-slider",
        "pillars": ["tech_ai", "tool_swap", "ai_concept"],
        "keywords": ["before", "after", "prompt", "upgrade", "redesign", "output", "quality", "difference"],
        "why": "Interactive before/after split wipe comparison",
    },
    {
        "id": "receipt-expose-scroll",
        "pillars": ["tech_ai", "tool_swap", "india_health", "medical_ai"],
        "keywords": ["bill", "hospital", "cost", "pricing", "hidden", "fee", "subscription", "receipt", "lab test", "package"],
        "why": "Itemized cost receipt unroll expose",
    },
    {
        "id": "tool-stack-blueprint",
        "pillars": ["tech_ai", "automation", "tool_swap"],
        "keywords": ["stack", "tools", "solo", "creator", "blueprint", "setup", "workstation", "free tools"],
        "why": "Layered creator/AI tool stack blueprint",
    },
    {
        "id": "cinema-code-diff",
        "pillars": ["tech_ai", "ai_update"],
        "keywords": ["code", "diff", "bug", "speedup", "benchmark", "compiler", "rust", "python"],
        "why": "Code diff & performance flamegraph breakdown",
    },
    # India Health, Science & High-Retention General Explainers
    {
        "id": "vox-halftone",
        "pillars": ["india_health", "medical_ai", "ai_concept", "tech_ai"],
        "keywords": ["india", "abha", "abdm", "policy", "map", "city", "hospital", "rural", "report", "study", "news", "survey"],
        "why": "Editorial halftone relief map & highlighter (@Vox benchmark)",
    },
    {
        "id": "kurzgesagt-cosmos",
        "pillars": ["ai_concept", "medical_ai", "health_explainer", "india_health"],
        "keywords": ["science", "explain", "how", "why", "immune", "future", "world", "scale", "universe", "energy"],
        "why": "Bold flat-vector science storytelling (@Kurzgesagt benchmark)",
    },
    {
        "id": "stat-chart-race",
        "pillars": ["india_health", "tech_ai", "ai_update", "medical_ai"],
        "keywords": ["ranking", "top", "growth", "adoption", "benchmark", "score", "leaderboard", "years", "trend"],
        "why": "Animated bar chart race (@DataIsBeautiful benchmark)",
    },
    {
        "id": "domino-chain-3d",
        "pillars": ["ai_concept", "health_explainer", "india_health"],
        "keywords": ["compound", "chain", "effect", "habit", "exponential", "loop", "flywheel", "impact"],
        "why": "Exponential 3D domino chain metaphor",
    },
    {
        "id": "glb-3d-showcase",
        "pillars": ["ai_concept", "medical_ai", "tech_ai"],
        "keywords": ["glb", "blender", "3d model", "custom", "cad", "product", "hardware"],
        "why": "Deterministic custom .glb 3D model stage",
    },
]

# Injected into scaffolded explainer_scene.html so readcheck.mjs enforces Aegis §19 safe zones
AEGIS_SAFE_OBSTACLE_SNIPPET = """
<!-- AEGIS §19 SAFE-ZONE OBSTACLE GUARD (auto-injected by explainer_video_bridge.py v2.0) -->
<script type="module">
(() => {
  const patch = () => {
    const stage = window.STAGE;
    if (!stage || stage.__aegisSafePatched) return Boolean(stage);
    stage.__aegisSafePatched = true;
    const origSeek = stage.seekTo.bind(stage);
    stage.seekTo = (t) => {
      origSeek(t);
      if (stage.isPortrait && typeof stage.registerObstacleRect === "function") {
        // Protect §19 KineticCaptions (y=1306..1498) + Bottom Danger Zone (1574..1920)
        stage.registerObstacleRect({ x0: 48, y0: 1295, x1: 1032, y1: 1920, label: "AEGIS_CAPTION_BOTTOM_ZONE" });
        // Protect §19 Top Danger Zone (0..134) + 0-3.2s Title Hook Pill (134..225)
        const topY = t <= 3.25 ? 225 : 134;
        stage.registerObstacleRect({ x0: 0, y0: 0, x1: 1080, y1: topY, label: "AEGIS_TOP_SAFE_ZONE" });
      }
    };
    return true;
  };
  let tries = 0;
  const timer = setInterval(() => {
    if (patch() || ++tries > 80) clearInterval(timer);
  }, 25);
})();
</script>
"""


def recommend_styles(pillar: str, topic: str, top_k: int = 4) -> List[Dict[str, Any]]:
    """Rank curated doorlessai/explainer-video styles for an Aegis pillar + topic."""
    p_norm = (pillar or "").strip().lower()
    t_norm = (topic or "").strip().lower()
    t_tokens = set(re.findall(r"[a-z0-9]+", t_norm))

    scored: List[Tuple[int, Dict[str, Any]]] = []
    for entry in CURATED_AEGIS_STYLES:
        style_dir = os.path.join(EXPLAINER_ROOT, "styles", entry["id"])
        if not os.path.isdir(style_dir):
            continue
        score = 0
        if p_norm and p_norm in entry["pillars"]:
            score += 30
        matched_kw: List[str] = []
        for kw in entry["keywords"]:
            if " " in kw:
                if kw in t_norm:
                    score += 22
                    matched_kw.append(kw)
            elif kw in t_tokens or kw in t_norm:
                score += 14
                matched_kw.append(kw)
        scored.append(
            (
                score,
                {
                    "id": entry["id"],
                    "score": score,
                    "matched_keywords": matched_kw,
                    "why": entry["why"],
                    "style_md": os.path.join(style_dir, "STYLE.md"),
                    "demo_html": os.path.join(style_dir, "demo", "index.html"),
                },
            )
        )
    scored.sort(key=lambda item: (-item[0], item[1]["id"]))
    return [item[1] for item in scored[: max(1, top_k)]]


def _read_manifest(run_dir: str) -> Optional[Dict[str, Any]]:
    manifest_path = os.path.join(run_dir, "reel_manifest.json")
    if not os.path.isfile(manifest_path):
        return None
    with open(manifest_path, "r", encoding="utf-8") as fp:
        return json.load(fp)


def _get_manifest_duration(run_dir: str, duo_proof: bool = False) -> Optional[float]:
    manifest = _read_manifest(run_dir)
    if not manifest:
        return None
    if duo_proof:
        for clip in manifest.get("clips") or []:
            if str(clip.get("code", "")).upper() == "ACT02":
                return float(clip.get("duration_sec") or 12.0)
    for key in ("total_duration_sec", "duration_sec"):
        val = manifest.get(key)
        if val and float(val) > 5.0:
            return float(val)
    beats = manifest.get("visual_beats") or []
    if beats:
        end_max = max(float(b.get("end_sec", 0.0)) for b in beats)
        if end_max > 5.0:
            return end_max
    return None


def scaffold_scene(
    style_id: str,
    run_dir: str,
    out_filename: str = "explainer_scene.html",
    target_dur: Optional[float] = None,
    inject_safe_obstacles: bool = True,
) -> str:
    """
    Copies a doorlessai/explainer-video style demo into <run_dir>/05_assets/<out_filename>,
    syncs duration to the manifest audio length if available, and injects Aegis §19 obstacle guards.
    """
    style_dir = os.path.join(EXPLAINER_ROOT, "styles", style_id)
    src_html = os.path.join(style_dir, "demo", "index.html")
    if not os.path.isfile(src_html):
        raise FileNotFoundError(f"Explainer style demo not found: {src_html}")

    assets_dir = os.path.join(run_dir, "05_assets")
    os.makedirs(assets_dir, exist_ok=True)
    dst_html = os.path.join(assets_dir, out_filename)

    # Copy any bundled local demo/assets (e.g., .glb models for glb-3d-showcase)
    src_demo_assets = os.path.join(style_dir, "demo", "assets")
    if os.path.isdir(src_demo_assets):
        dst_demo_assets = os.path.join(assets_dir, "assets")
        os.makedirs(dst_demo_assets, exist_ok=True)
        for fname in os.listdir(src_demo_assets):
            if fname.startswith("._"):
                continue
            src_f = os.path.join(src_demo_assets, fname)
            dst_f = os.path.join(dst_demo_assets, fname)
            if os.path.isfile(src_f) and not os.path.exists(dst_f):
                shutil.copy2(src_f, dst_f)

    with open(src_html, "r", encoding="utf-8") as fp:
        html = fp.read()

    if target_dur is not None and target_dur > 4.0:
        # Update numeric duration inside createStage({ ... duration: X ... }) if present
        m = re.search(r"(duration\s*:\s*)(\d+(?:\.\d+)?)", html)
        if m:
            orig_dur = float(m.group(2))
            if abs(orig_dur - target_dur) > 0.25:
                html = html[: m.start(2)] + f"{target_dur:.2f}" + html[m.end(2) :]
                print(
                    f"[EXPLAINER SCAFFOLD] Synced duration {orig_dur:.2f}s -> {target_dur:.2f}s (verify time scaling in scene!)",
                    flush=True,
                )

    if inject_safe_obstacles and "AEGIS §19 SAFE-ZONE OBSTACLE GUARD" not in html:
        if "</body>" in html:
            html = html.replace("</body>", f"{AEGIS_SAFE_OBSTACLE_SNIPPET}\n</body>", 1)
        else:
            html = html + "\n" + AEGIS_SAFE_OBSTACLE_SNIPPET

    with open(dst_html, "w", encoding="utf-8") as fp:
        fp.write(html)

    print(f"[EXPLAINER SCAFFOLD OK] {style_id} -> {dst_html}", flush=True)
    return dst_html


def extract_explainer_sfx_events(target: str, target_dur: Optional[float] = None) -> List[Dict[str, Any]]:
    """
    Parses Foley events ({ t, sfx, gain }) from an explainer_scene.html or style demo
    and maps them cleanly to Aegis's 13 verified 48 kHz stereo studio WAV stems.
    """
    html_path = target
    if not os.path.isfile(html_path):
        cand = os.path.join(EXPLAINER_ROOT, "styles", target, "demo", "index.html")
        if os.path.isfile(cand):
            html_path = cand
        else:
            return []

    try:
        with open(html_path, "r", encoding="utf-8") as fp:
            html = fp.read()
    except Exception:
        return []

    # Extract declared duration for optional scaling
    scene_dur = None
    m_dur = re.search(r"duration\s*:\s*(\d+(?:\.\d+)?)", html)
    if m_dur:
        scene_dur = float(m_dur.group(1))

    # Extract JS literal event objects like { t: 3.35, sfx: "whoosh", gain: 0.7 }
    pattern = re.compile(
        r"\{\s*t\s*:\s*(\d+(?:\.\d+)?)\s*,\s*sfx\s*:\s*['\"]([a-zA-Z0-9_]+)['\"](?:\s*,\s*gain\s*:\s*(\d+(?:\.\d+)?))?\s*\}"
    )
    raw_matches = pattern.findall(html)
    if not raw_matches:
        return []

    scale = 1.0
    if target_dur and scene_dur and scene_dur > 2.0 and abs(target_dur - scene_dur) > 0.5:
        scale = target_dur / scene_dur

    cues: List[Dict[str, Any]] = []
    last_t = -10.0
    for t_str, foley_name, gain_str in sorted(raw_matches, key=lambda x: float(x[0])):
        t_val = round(float(t_str) * scale, 3)
        if t_val < 0.15:
            continue
        if target_dur and t_val > target_dur - 0.35:
            continue
        if t_val - last_t < 0.45:
            continue
        aegis_sfx, base_vol = FOLEY_TO_AEGIS_SFX.get(foley_name.lower(), ("pop_card", 0.16))
        gain_mult = float(gain_str) if gain_str else 0.75
        vol = round(min(0.28, max(0.10, base_vol * (gain_mult / 0.75))), 3)
        cues.append({"at_sec": t_val, "sfx": aegis_sfx, "volume": vol, "source_foley": foley_name})
        last_t = t_val

    return cues[:26]


def pick_best_cover_timestamp(master_mp4: str, master_dur: float) -> float:
    """
    Samples 6 candidate timestamps across master_mp4 and picks the frame with the highest
    upper-canvas 3D richness AND cleanest middle headline band (y=48..70%) for AegisThreeWorldCover.
    """
    if master_dur <= 2.0:
        return max(0.5, master_dur * 0.5)

    try:
        import numpy as np
        from PIL import Image
    except Exception:
        return round(min(max(1.5, master_dur * 0.55), master_dur - 1.0), 2)

    fracs = [0.18, 0.32, 0.46, 0.58, 0.70, 0.82]
    best_ts = round(master_dur * 0.55, 2)
    best_score = -1e9

    with tempfile.TemporaryDirectory(prefix="aegis_cover_pick_") as tmpdir:
        for idx, frac in enumerate(fracs):
            ts = round(min(max(0.8, master_dur * frac), max(0.8, master_dur - 0.8)), 2)
            out_jpg = os.path.join(tmpdir, f"cand_{idx}.jpg")
            proc = subprocess.run(
                [FFMPEG_BIN, "-y", "-loglevel", "error", "-ss", f"{ts:.2f}", "-i", master_mp4, "-frames:v", "1", "-q:v", "3", out_jpg],
                check=False,
                timeout=30,
            )
            if proc.returncode != 0 or not os.path.isfile(out_jpg):
                continue
            arr = np.asarray(Image.open(out_jpg).convert("RGB"), dtype=np.float32)
            h, w, _ = arr.shape
            lum = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]

            # Upper-half focal visual richness (y = 14%..50%, x = 10%..90%)
            upper = lum[int(h * 0.14) : int(h * 0.50), int(w * 0.10) : int(w * 0.90)]
            upper_rgb = arr[int(h * 0.14) : int(h * 0.50), int(w * 0.10) : int(w * 0.90)]
            sat_proxy = float(np.std(upper_rgb, axis=2).mean())
            upper_std = float(upper.std())

            # Headline band readability (y = 50%..70%): penalize bright cluttered text pixels (>185)
            mid_band = lum[int(h * 0.50) : int(h * 0.70), int(w * 0.08) : int(w * 0.92)]
            bright_clutter_pct = float((mid_band > 185.0).mean()) * 100.0
            mid_mean = float(mid_band.mean())

            # Reward rich colorful 3D hero geometry up top, dark/clean backdrop under headline
            score = (upper_std * 1.15) + (sat_proxy * 1.4) - (bright_clutter_pct * 3.2) - max(0.0, mid_mean - 65.0) * 0.45
            if score > best_score:
                best_score = score
                best_ts = ts

    print(f"[EXPLAINER AUTO-COVER] Selected highest-CTR cover timestamp -> {best_ts:.2f}s (score={best_score:.1f})", flush=True)
    return best_ts


def run_readcheck(target: str, aspect: str = "9:16") -> Dict[str, Any]:
    cmd = [NODE_BIN, os.path.join(EXPLAINER_ROOT, "core", "render", "readcheck.mjs"), target, "--aspect", aspect]
    proc = subprocess.run(cmd, cwd=EXPLAINER_ROOT, capture_output=True, text=True, check=False, timeout=180)
    raw = (proc.stdout or "").strip()
    try:
        data = json.loads(raw)
    except Exception:
        data = {"passed": proc.returncode == 0, "stdout": raw[-600:], "stderr": (proc.stderr or "")[-600:]}
    if not data.get("passed"):
        raise RuntimeError(f"EXPLAINER_READCHECK_FAILED ({target}): {json.dumps(data, ensure_ascii=False)[:1000]}")
    print(f"[EXPLAINER READCHECK PASS] {target} ({aspect}) -> {json.dumps(data.get('aspects', {}).get(aspect, {}))}", flush=True)
    return data


def render_explainer_master(target: str, out_mp4: str, aspect: str = "9:16", fps: int = 30) -> str:
    os.makedirs(os.path.dirname(os.path.abspath(out_mp4)), exist_ok=True)
    cmd = [
        NODE_BIN,
        os.path.join(EXPLAINER_ROOT, "core", "render", "render-video.mjs"),
        target,
        "--aspect",
        aspect,
        "--fps",
        str(fps),
        "--out",
        os.path.abspath(out_mp4),
    ]
    print(f"[EXPLAINER RENDER] Rendering {aspect} Three.js/Canvas master ($0 Flow cr) -> {out_mp4}", flush=True)
    subprocess.run(cmd, cwd=EXPLAINER_ROOT, check=True, timeout=600)
    if not os.path.isfile(out_mp4) or os.path.getsize(out_mp4) < 200_000:
        raise RuntimeError(f"EXPLAINER_RENDER_EMPTY: {out_mp4}")
    print(f"[EXPLAINER RENDER OK] {out_mp4} ({os.path.getsize(out_mp4) // 1024} KB)", flush=True)
    return out_mp4


def _probe_duration(mp4_path: str) -> float:
    probe = subprocess.check_output(
        [FFPROBE_BIN, "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", mp4_path],
        text=True,
    ).strip()
    return float(probe or 0.0)


def slice_master_to_beats(
    run_dir: str,
    master_mp4: str,
    target: str,
    poster_sec: Optional[float] = None,
    auto_poster: bool = False,
    clean_native_labels: bool = True,
) -> List[str]:
    """
    Slices a continuous explainer-video 9:16 master MP4 into exact beat-local clips
    matching reel_manifest.json visual_beats[*], sets native_explainer_beat=True,
    cleans redundant Aegis labels on native explainer beats, bridges Foley->SFX cues,
    and wires ev_cover_bg.jpg + 3 reference stills for Gate 5 v5.7.
    """
    assets_dir = os.path.join(run_dir, "05_assets")
    os.makedirs(assets_dir, exist_ok=True)
    manifest_path = os.path.join(run_dir, "reel_manifest.json")
    with open(manifest_path, "r", encoding="utf-8") as fp:
        manifest = json.load(fp)

    master_dur = _probe_duration(master_mp4)
    if auto_poster or poster_sec is None:
        chosen_poster = pick_best_cover_timestamp(master_mp4, master_dur)
    else:
        chosen_poster = min(max(0.5, float(poster_sec)), max(0.5, master_dur - 1.0))

    still_specs = [
        ("ev_cover_bg.jpg", chosen_poster),
        ("ev_mid_still.jpg", min(master_dur * 0.48, max(0.5, master_dur - 1.0))),
        ("ev_climax_still.jpg", min(master_dur * 0.80, max(0.5, master_dur - 1.0))),
    ]
    for fname, ts in still_specs:
        out_jpg = os.path.join(assets_dir, fname)
        subprocess.run(
            [FFMPEG_BIN, "-y", "-loglevel", "error", "-ss", f"{ts:.2f}", "-i", master_mp4, "-frames:v", "1", "-q:v", "2", out_jpg],
            check=True,
            timeout=30,
        )

    beats = manifest.get("visual_beats") or []
    created: List[str] = []
    for idx, b in enumerate(beats):
        if b.get("keep_existing_video") and b.get("bg_video_src"):
            # Hybrid beat owned by Google Flow ULTRA Veo 3.1 Lite — leave untouched
            b["native_explainer_beat"] = False
            continue
        t0 = float(b.get("start_sec", 0.0))
        t1 = float(b.get("end_sec", t0 + 5.0))
        dur = max(0.5, t1 - t0)
        src_t0 = min(t0, max(0.0, master_dur - dur))
        clip_fname = f"ev_shot_{idx+1:02d}.mp4"
        clip_path = os.path.join(assets_dir, clip_fname)
        subprocess.run(
            [
                FFMPEG_BIN,
                "-y",
                "-loglevel",
                "error",
                "-ss",
                f"{src_t0:.3f}",
                "-i",
                master_mp4,
                "-t",
                f"{dur + 0.15:.3f}",
                "-c:v",
                "libx264",
                "-crf",
                "16",
                "-preset",
                "fast",
                "-r",
                "30",
                "-pix_fmt",
                "yuv420p",
                "-an",
                clip_path,
            ],
            check=True,
            timeout=90,
        )
        b["bg_video_src"] = f"active_run/assets/{clip_fname}"
        b["native_explainer_beat"] = True
        if not b.get("bg_image_src"):
            b["bg_image_src"] = "active_run/assets/ev_cover_bg.jpg"

        if clean_native_labels and not b.get("preserve_aegis_label"):
            b["headline"] = ""
            b.pop("subline", None)
            if b.get("card_type") == "save_checklist":
                b["card_type"] = "scene_3d_hero"
                b.pop("checklist_items", None)
        created.append(clip_path)

    # Bridge frame-accurate Foley cues -> Aegis 13-sound 48kHz studio SFX
    target_dur = _get_manifest_duration(run_dir) or master_dur
    bridged_sfx = extract_explainer_sfx_events(target, target_dur=target_dur)
    if bridged_sfx:
        manifest["sfx_cues"] = bridged_sfx
        print(f"[EXPLAINER FOLEY BRIDGE] Mapped {len(bridged_sfx)} frame-exact Foley cues -> Aegis 48kHz studio SFX", flush=True)

    thumb = manifest.setdefault("thumbnail", {})
    if not thumb.get("coverBgSrc") or "ev_cover_bg" in str(thumb.get("coverBgSrc")):
        thumb["coverBgSrc"] = "active_run/assets/ev_cover_bg.jpg"

    with open(manifest_path, "w", encoding="utf-8") as fp:
        json.dump(manifest, fp, indent=2, ensure_ascii=False)
    print(f"[EXPLAINER SLICED] {len(created)} native Three.js beat clips + 3 stills wired into {manifest_path}", flush=True)
    return created


def wire_duo_proof_clip(run_dir: str, master_mp4: str, target: str) -> str:
    """
    Wires a rendered $0 Three.js/Canvas 9:16 explainer master directly into AegisTalkingDuoReel's
    ACT02 proof act (proof_beat.bg_video_src) so Daily Talking Duos get broadcast 3D data visuals at $0 cr.
    """
    assets_dir = os.path.join(run_dir, "05_assets")
    os.makedirs(assets_dir, exist_ok=True)
    manifest_path = os.path.join(run_dir, "reel_manifest.json")
    with open(manifest_path, "r", encoding="utf-8") as fp:
        manifest = json.load(fp)

    act02 = next((c for c in (manifest.get("clips") or []) if str(c.get("code", "")).upper() == "ACT02"), None)
    if not act02:
        raise RuntimeError(f"ACT02 not found in {manifest_path}")

    act_dur = float(act02.get("duration_sec") or 12.0)
    master_dur = _probe_duration(master_mp4)
    out_clip = os.path.join(assets_dir, "ev_duo_proof.mp4")

    subprocess.run(
        [
            FFMPEG_BIN,
            "-y",
            "-loglevel",
            "error",
            "-i",
            master_mp4,
            "-t",
            f"{min(act_dur + 0.25, master_dur):.3f}",
            "-c:v",
            "libx264",
            "-crf",
            "16",
            "-preset",
            "fast",
            "-r",
            "30",
            "-pix_fmt",
            "yuv420p",
            "-an",
            out_clip,
        ],
        check=True,
        timeout=90,
    )

    # Extract clean still for Gate 5 asset diversity
    cover_ts = pick_best_cover_timestamp(master_mp4, master_dur)
    still_path = os.path.join(assets_dir, "ev_duo_proof_still.jpg")
    subprocess.run(
        [FFMPEG_BIN, "-y", "-loglevel", "error", "-ss", f"{cover_ts:.2f}", "-i", master_mp4, "-frames:v", "1", "-q:v", "2", still_path],
        check=True,
        timeout=30,
    )

    proof_beat = act02.setdefault("proof_beat", {})
    proof_beat["world"] = "sentinel_dark"
    proof_beat["bg_video_src"] = "active_run/assets/ev_duo_proof.mp4"
    proof_beat["bg_image_src"] = "active_run/assets/ev_duo_proof_still.jpg"
    proof_beat["native_explainer_beat"] = True
    act02["world_switches"] = []

    bridged_sfx = extract_explainer_sfx_events(target, target_dur=act_dur)
    if bridged_sfx:
        # Map into clip-local sfx_cues (filtered to TalkingDuo-safe stems)
        duo_safe = {"whip_whoosh", "scene_wipe", "pop_card", "sub_hit"}
        act02["sfx_cues"] = [
            {
                "at_sec": cue["at_sec"],
                "sfx": cue["sfx"] if cue["sfx"] in duo_safe else "pop_card",
                "volume": cue["volume"],
            }
            for cue in bridged_sfx[:8]
        ]

    with open(manifest_path, "w", encoding="utf-8") as fp:
        json.dump(manifest, fp, indent=2, ensure_ascii=False)
    print(f"[EXPLAINER DUO PROOF OK] Wired {out_clip} ({act_dur:.2f}s, $0 cr) -> ACT02 in {manifest_path}", flush=True)
    return out_clip


def main() -> int:
    parser = argparse.ArgumentParser(description="Aegis x doorlessai/explainer-video 9:16 Unified Hybrid Bridge (v2.0)")
    parser.add_argument("--run-dir", default="", help="Path to daily_runs/<run_id>")
    parser.add_argument("--target", default="", help="Path to explainer_scene.html or explainer-video style ID")
    parser.add_argument("--aspect", default="9:16", choices=("9:16", "16:9"))
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--poster-sec", type=float, default=None, help="Explicit cover frame timestamp (omit or use --auto-poster for smart pick)")
    parser.add_argument("--auto-poster", action="store_true", help="Automatically score 6 frames and pick cleanest high-CTR cover background")
    parser.add_argument("--keep-aegis-labels", action="store_true", help="Do not auto-clear Aegis headline/subline on native explainer beats")
    parser.add_argument("--skip-readcheck", action="store_true")
    parser.add_argument("--recommend-style", action="store_true", help="Recommend best doorlessai/explainer-video styles for --pillar and --topic")
    parser.add_argument("--pillar", default="ai_concept", help="Aegis pillar (medical_ai, lab_literacy, ai_concept, tech_ai, tool_swap, india_health)")
    parser.add_argument("--topic", default="", help="Topic / headline for style recommendation")
    parser.add_argument("--scaffold", default="", help="Scaffold <style-id> into <run-dir>/05_assets/explainer_scene.html with §19 safe-zone obstacles")
    parser.add_argument("--duo-proof-clip", action="store_true", help="Render & wire a $0 Three.js ACT02 proof clip into AegisTalkingDuoReel")
    parser.add_argument("--use-existing-master", action="store_true", help="Reuse pre-rendered master MP4 (e.g. from Colab H100/A100/L4 GPU) without re-rendering locally")
    parser.add_argument("--sync-sfx-only", action="store_true", help="Only extract Foley events -> manifest sfx_cues without re-rendering video")
    args = parser.parse_args()

    if args.recommend_style:
        recs = recommend_styles(args.pillar, args.topic, top_k=4)
        print(json.dumps({"pillar": args.pillar, "topic": args.topic, "recommendations": recs}, indent=2, ensure_ascii=False))
        return 0

    if not args.run_dir:
        parser.error("--run-dir is required unless --recommend-style is used")

    run_dir = os.path.abspath(args.run_dir)
    default_html_name = "explainer_duo_proof.html" if args.duo_proof_clip else "explainer_scene.html"

    if args.scaffold:
        target_dur = _get_manifest_duration(run_dir, duo_proof=args.duo_proof_clip)
        scaffold_scene(args.scaffold.strip(), run_dir, out_filename=default_html_name, target_dur=target_dur)
        return 0

    target = args.target.strip() or os.path.join(run_dir, "05_assets", default_html_name)
    if not os.path.isfile(target) and not os.path.isdir(os.path.join(EXPLAINER_ROOT, "styles", target)):
        raise FileNotFoundError(f"Explainer target not found as file or style ID: {target}")

    if args.sync_sfx_only:
        manifest_path = os.path.join(run_dir, "reel_manifest.json")
        with open(manifest_path, "r", encoding="utf-8") as fp:
            manifest = json.load(fp)
        cues = extract_explainer_sfx_events(target, target_dur=_get_manifest_duration(run_dir, duo_proof=args.duo_proof_clip))
        manifest["sfx_cues"] = cues
        for b in manifest.get("visual_beats") or []:
            if "ev_shot_" in str(b.get("bg_video_src") or ""):
                b["native_explainer_beat"] = True
        with open(manifest_path, "w", encoding="utf-8") as fp:
            json.dump(manifest, fp, indent=2, ensure_ascii=False)
        print(f"[EXPLAINER SFX SYNC OK] Wrote {len(cues)} cues & native_explainer_beat flags -> {manifest_path}", flush=True)
        return 0

    master_name = "explainer_duo_master_9x16.mp4" if args.duo_proof_clip else "explainer_master_9x16.mp4"
    master_mp4 = os.path.join(run_dir, "05_assets", master_name)
    if args.use_existing_master:
        if not os.path.isfile(master_mp4) or os.path.getsize(master_mp4) < 200_000:
            raise FileNotFoundError(f"--use-existing-master requested but master missing/empty: {master_mp4}")
        print(f"[EXPLAINER GPU MASTER REUSED] {master_mp4} ({os.path.getsize(master_mp4) // 1024} KB)", flush=True)
    else:
        if not args.skip_readcheck:
            run_readcheck(target, aspect=args.aspect)
        render_explainer_master(target, master_mp4, aspect=args.aspect, fps=args.fps)

    if args.duo_proof_clip:
        wire_duo_proof_clip(run_dir, master_mp4, target=target)
    else:
        slice_master_to_beats(
            run_dir,
            master_mp4,
            target=target,
            poster_sec=args.poster_sec,
            auto_poster=args.auto_poster or args.poster_sec is None,
            clean_native_labels=not args.keep_aegis_labels,
        )
    print("EXPLAINER_BRIDGE_OK", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
