#!/usr/bin/env python3
"""
Aegis Health AI — Best-Colab-GPU Supersampled 3D Explainer Render Helper (v1.0 / Engine v13.1)

Standardizes cloud GPU rendering of doorlessai/explainer-video 9:16 Three.js/Canvas scenes
on the highest-tier available Google Colab Pro+ GPU:
  Priority Ladder: H100 (SHAPE_STANDARD) -> A100 (SHAPE_HIGHMEM) -> A100 (SHAPE_STANDARD) -> L4 -> T4

Features:
  - Uploads explainer_scene.html (and optional local .glb assets) over authenticated Colab HTTP API
  - Emits deterministic 6-worker parallel 1.5x HiDPI supersampled (1620x2880 -> Lanczos 1080x1920 BT.709)
    render code using NVIDIA h264_nvenc (fallback libx264 -crf 13) + subtle edge unsharp
  - Downloads rendered explainer_master_9x16.mp4 directly into <run_dir>/05_assets/
  - Designed to pair with immediate colab:delete_runtime + colab:list_runtimes == {} verification

Usage:
  # 1. Upload explainer_scene.html (+ any sibling assets/*.glb) to Colab runtime
  python3 colab_explainer_renderer.py upload --run-dir "<run_dir>" --url "<colab_url>" --token "<colab_token>"

  # 2. Emit Colab Python render script (paste into colab:execute_code)
  python3 colab_explainer_renderer.py emit-script --duration 59.93 --workers 6 --scale 1.5

  # 3. Download finished GPU master into <run_dir>/05_assets/explainer_master_9x16.mp4
  python3 colab_explainer_renderer.py download --run-dir "<run_dir>" --url "<colab_url>" --token "<colab_token>"
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import shutil
import subprocess
import sys
import urllib.request
from typing import List, Tuple

FFPROBE_BIN = os.environ.get("FFPROBE_BIN") or shutil.which("ffprobe") or (os.path.expanduser("~/.miniforge_ssd_link/bin/ffprobe") if os.path.exists(os.path.expanduser("~/.miniforge_ssd_link/bin/ffprobe")) else "ffprobe")

COLAB_BEST_GPU_LADDER: List[Tuple[str, str]] = [
    ("H100", "SHAPE_STANDARD"),
    ("A100", "SHAPE_HIGHMEM"),
    ("A100", "SHAPE_STANDARD"),
    ("L4", "SHAPE_STANDARD"),
    ("G4", "SHAPE_STANDARD"),
    ("T4", "SHAPE_HIGHMEM"),
    ("T4", "SHAPE_STANDARD"),
]


def _colab_put_json(url: str, token: str, rel_path: str, payload: dict) -> int:
    endpoint = f"{url.rstrip('/')}/api/contents/{rel_path.lstrip('/')}"
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        endpoint,
        data=data,
        method="PUT",
        headers={
            "X-Colab-Runtime-Proxy-Token": token,
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        return int(resp.status)


def upload_scene_to_colab(run_dir: str, url: str, token: str, html_name: str = "explainer_scene.html") -> None:
    assets_dir = os.path.join(os.path.abspath(run_dir), "05_assets")
    html_path = os.path.join(assets_dir, html_name)
    if not os.path.isfile(html_path):
        raise FileNotFoundError(f"Scene HTML not found: {html_path}")

    with open(html_path, "r", encoding="utf-8") as fp:
        txt = fp.read()
    status = _colab_put_json(url, token, "content/explainer_scene.html", {"type": "file", "format": "text", "content": txt})
    print(f"[COLAB UPLOAD OK] content/explainer_scene.html ({len(txt)} bytes, HTTP {status})", flush=True)

    # Also upload any sibling 05_assets/assets/* (.glb / texture files)
    sub_assets = os.path.join(assets_dir, "assets")
    if os.path.isdir(sub_assets):
        _colab_put_json(url, token, "content/assets", {"type": "directory"})
        for fname in sorted(os.listdir(sub_assets)):
            if fname.startswith("._"):
                continue
            fpath = os.path.join(sub_assets, fname)
            if os.path.isfile(fpath) and os.path.getsize(fpath) < 40_000_000:
                b64 = base64.b64encode(open(fpath, "rb").read()).decode("ascii")
                st = _colab_put_json(url, token, f"content/assets/{fname}", {"type": "file", "format": "base64", "content": b64})
                print(f"[COLAB UPLOAD OK] content/assets/{fname} (HTTP {st})", flush=True)


def download_master_from_colab(run_dir: str, url: str, token: str, out_name: str = "explainer_master_9x16.mp4") -> str:
    dst = os.path.join(os.path.abspath(run_dir), "05_assets", out_name)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    remote = f"{url.rstrip('/')}/files/content/explainer_master_9x16_gpu.mp4"
    req = urllib.request.Request(remote, headers={"X-Colab-Runtime-Proxy-Token": token})
    with urllib.request.urlopen(req, timeout=180) as resp, open(dst, "wb") as out_f:
        while True:
            chunk = resp.read(1024 * 1024)
            if not chunk:
                break
            out_f.write(chunk)
    if not os.path.isfile(dst) or os.path.getsize(dst) < 200_000:
        raise RuntimeError(f"COLAB_DOWNLOAD_EMPTY: {dst}")
    probe = subprocess.check_output(
        [
            FFPROBE_BIN,
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=width,height,r_frame_rate,nb_frames,codec_name,color_space",
            "-show_entries",
            "format=duration",
            "-of",
            "json",
            dst,
        ],
        text=True,
    )
    print(f"[COLAB DOWNLOAD OK] {dst} ({os.path.getsize(dst) // (1024 * 1024)} MB)\n{probe.strip()}", flush=True)
    return dst


def emit_colab_render_script(duration: float, workers: int = 6, scale: float = 1.5, fps: int = 30) -> str:
    return f'''import os, subprocess, shutil, time
t0 = time.time()
print("GPU:", subprocess.check_output("nvidia-smi --query-gpu=name,memory.total --format=csv,noheader && nproc", shell=True, text=True).strip())
if not os.path.isdir("/content/explainer-video/.git"):
    subprocess.run("git clone --depth 1 https://github.com/doorlessai/explainer-video.git /content/explainer-video", shell=True, check=True)
subprocess.run("npm --prefix /content/explainer-video install --no-audit --no-fund", shell=True, check=True)
if not (shutil.which("chromium") or shutil.which("google-chrome") or shutil.which("chromium-browser")):
    subprocess.run("cd /content/explainer-video && npx playwright-core install chromium --with-deps", shell=True, check=True)

nvenc_ok = "h264_nvenc" in (subprocess.run("ffmpeg -hide_banner -encoders | grep h264_nvenc", shell=True, capture_output=True, text=True).stdout or "")
worker_mjs = """
import path from "node:path";
import fs from "node:fs";
import {{ renderExplainer }} from "/content/explainer-video/core/render/render-video.mjs";

const target = "/content/explainer_scene.html";
const totalDur = {duration:.3f};
const fps = {int(fps)};
const chunks = {int(workers)};
const scale = {float(scale):.2f};
const outDir = "/content/gpu_chunks";
fs.mkdirSync(outDir, {{ recursive: true }});

const totalFrames = Math.round(totalDur * fps);
const framesPerChunk = Math.ceil(totalFrames / chunks);
const jobs = [];
for (let i = 0; i < chunks; i++) {{
  const fStart = i * framesPerChunk;
  const fEnd = Math.min(totalFrames, (i + 1) * framesPerChunk);
  if (fStart >= fEnd) continue;
  const chunkOut = path.join(outDir, `chunk_${{String(i).padStart(2, "0")}}.mp4`);
  jobs.push(renderExplainer({{ target, aspect: "9:16", fps, startTime: fStart / fps, duration: (fEnd - fStart) / fps, scale, outMp4: chunkOut }}).then(() => chunkOut));
}}
const files = (await Promise.all(jobs)).sort();
fs.writeFileSync(path.join(outDir, "concat.txt"), files.map((f) => `file '${{f}}'`).join("\\n"));
console.log("CHUNKS_DONE", files.length);
"""
open("/content/gpu_parallel_render.mjs", "w").write(worker_mjs)
subprocess.run(["node", "/content/gpu_parallel_render.mjs"], cwd="/content/explainer-video", check=True)

out_master = "/content/explainer_master_9x16_gpu.mp4"
vf = "scale=1080:1920:flags=lanczos,unsharp=3:3:0.35:3:3:0.0"
if nvenc_ok:
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", "/content/gpu_chunks/concat.txt",
           "-vf", vf, "-c:v", "h264_nvenc", "-preset", "p7", "-rc", "vbr", "-cq", "15", "-b:v", "0",
           "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
           "-movflags", "+faststart", "-an", out_master]
    if subprocess.run(cmd, check=False).returncode != 0:
        nvenc_ok = False
if not nvenc_ok:
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", "/content/gpu_chunks/concat.txt",
                    "-vf", vf, "-c:v", "libx264", "-crf", "13", "-preset", "medium",
                    "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                    "-movflags", "+faststart", "-an", out_master], check=True)
print(f"GPU_MASTER_READY: {{out_master}} ({{os.path.getsize(out_master)/(1024*1024):.2f}} MB) in {{time.time()-t0:.1f}}s")
'''


def main() -> int:
    parser = argparse.ArgumentParser(description="Aegis Best-Colab-GPU Supersampled 3D Explainer Renderer (v1.0)")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_up = sub.add_parser("upload", help="Upload explainer_scene.html (+ assets/) to Colab runtime")
    p_up.add_argument("--run-dir", required=True)
    p_up.add_argument("--url", required=True)
    p_up.add_argument("--token", required=True)
    p_up.add_argument("--html-name", default="explainer_scene.html")

    p_dl = sub.add_parser("download", help="Download rendered GPU master MP4 from Colab runtime")
    p_dl.add_argument("--run-dir", required=True)
    p_dl.add_argument("--url", required=True)
    p_dl.add_argument("--token", required=True)
    p_dl.add_argument("--out-name", default="explainer_master_9x16.mp4")

    p_em = sub.add_parser("emit-script", help="Print Colab GPU parallel supersampled render Python script")
    p_em.add_argument("--duration", type=float, required=True)
    p_em.add_argument("--workers", type=int, default=6)
    p_em.add_argument("--scale", type=float, default=1.5)
    p_em.add_argument("--fps", type=int, default=30)

    sub.add_parser("gpu-ladder", help="Print the Best-Colab-GPU priority ladder")

    args = parser.parse_args()
    if args.cmd == "upload":
        upload_scene_to_colab(args.run_dir, args.url, args.token, html_name=args.html_name)
    elif args.cmd == "download":
        download_master_from_colab(args.run_dir, args.url, args.token, out_name=args.out_name)
    elif args.cmd == "emit-script":
        print(emit_colab_render_script(args.duration, workers=args.workers, scale=args.scale, fps=args.fps))
    elif args.cmd == "gpu-ladder":
        print(json.dumps([{"accelerator": a, "shape": s} for a, s in COLAB_BEST_GPU_LADDER], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
