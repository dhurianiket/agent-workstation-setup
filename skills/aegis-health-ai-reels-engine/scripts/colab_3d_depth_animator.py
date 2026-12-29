#!/usr/bin/env python3
"""
Aegis Health AI — Google Colab Pro+ GPU 3D Depth-Parallax & Camera Motion Animator (v1.0)

Transforms bespoke script-linked 1080x1920 3D plates (`<run_dir>/05_assets/*.jpg`) into
true 3D perspective camera-orbiting / dolly-zooming 1080x1920 30fps MP4 B-rolls on
Google Colab Pro+ GPU (`L4` / `T4`) via `Depth-Anything-V2-Small-hf` + PyTorch CUDA
perspective depth-mesh warping, then wires `bg_video_src` into `reel_manifest.json`
and upgrades flat white/beige `lab_ivory` slides into rich dark glass over live 3D motion.

CRITICAL CREDIT SAFETY PROTOCOL:
  Always execute Colab GPU rendering inside a single short batch window and IMMEDIATELY
  terminate the runtime (`colab:delete_runtime`) + verify `colab:list_runtimes == {}`
  so ZERO Colab Pro+ compute units are ever consumed while idle.

Usage:
  1. Prepare batch JSON + Colab GPU worker code:
     python3 colab_3d_depth_animator.py --emit-colab-worker /tmp/aegis_colab_3d_worker.py
  2. Upload plates & run worker on Colab Pro+ L4/T4 GPU via `colab` MCP (`create_runtime` ->
     `create_session` -> `execute_code` -> download MP4s -> MANDATORY `delete_runtime`).
  3. Ingest rendered `*_3d_cam.mp4` into `<run_dir>/05_assets/` & wire `bg_video_src`:
     python3 colab_3d_depth_animator.py --ingest <run_dir> --videos-dir /tmp/colab_3d_out
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import shutil
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

CAMERA_CYCLE = ("orbit_3d", "dolly_push_3d", "crane_tilt_3d")

COLAB_WORKER_SOURCE = r'''#!/usr/bin/env python3
"""
Standalone Google Colab Pro+ CUDA GPU 3D Depth-Parallax Camera Renderer (v1.0)
Uses Depth-Anything-V2-Small-hf + PyTorch GPU grid_sample 3D perspective warping +
depth-weighted volumetric light sweep to turn 9:16 3D plates into smooth 1080x1920 30fps MP4s.
"""
import gc
import json
import math
import os
import subprocess
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image
from transformers import AutoImageProcessor, AutoModelForDepthEstimation


def ensure_depth_model(device: torch.device):
    model_id = "depth-anything/Depth-Anything-V2-Small-hf"
    processor = AutoImageProcessor.from_pretrained(model_id)
    model = AutoModelForDepthEstimation.from_pretrained(
        model_id,
        torch_dtype=torch.float16 if device.type == "cuda" else torch.float32,
    ).to(device).eval()
    return processor, model


@torch.inference_mode()
def estimate_depth_01(img_pil: Image.Image, processor, model, device: torch.device) -> torch.Tensor:
    inputs = processor(images=img_pil, return_tensors="pt")
    inputs = {k: v.to(device, dtype=torch.float16 if device.type == "cuda" else torch.float32) for k, v in inputs.items()}
    pred = model(**inputs).predicted_depth  # [1, h, w]
    depth = F.interpolate(pred.unsqueeze(1).float(), size=(img_pil.height, img_pil.width), mode="bicubic", align_corners=False)[0, 0]
    d_min, d_max = depth.min(), depth.max()
    depth_norm = (depth - d_min) / (d_max - d_min + 1e-6)
    # Gentle smoothing to prevent jagged depth-edge tearing
    depth_norm = F.avg_pool2d(depth_norm.unsqueeze(0).unsqueeze(0), kernel_size=11, stride=1, padding=5)[0, 0]
    return depth_norm.clamp(0.0, 1.0)


@torch.inference_mode()
def render_3d_parallax_mp4(
    img_path: str,
    out_mp4: str,
    processor,
    model,
    device: torch.device,
    camera_mode: str = "orbit_3d",
    duration_sec: float = 10.0,
    fps: int = 30,
) -> dict:
    t0 = time.time()
    im = Image.open(img_path).convert("RGB")
    tw, th = 1080, 1920
    # Center-crop to exact 9:16 1080x1920
    tr = tw / th
    w, h = im.size
    cr = w / h
    if cr > tr:
        nw = int(round(h * tr))
        im = im.crop(((w - nw) // 2, 0, (w - nw) // 2 + nw, h))
    elif cr < tr:
        nh = int(round(w / tr))
        im = im.crop((0, (h - nh) // 2, w, (h - nh) // 2 + nh))
    im = im.resize((tw, th), Image.Resampling.LANCZOS)

    depth = estimate_depth_01(im, processor, model, device)  # [H, W] float32 on GPU (1=near, 0=far)
    rgb = torch.from_numpy(np.asarray(im, dtype=np.float32)).to(device).permute(2, 0, 1).unsqueeze(0) / 255.0  # [1,3,H,W]

    yy, xx = torch.meshgrid(
        torch.linspace(-1.0, 1.0, th, device=device),
        torch.linspace(-1.0, 1.0, tw, device=device),
        indexing="ij",
    )

    total_frames = max(30, int(round(duration_sec * fps)))
    ff = subprocess.Popen(
        [
            "ffmpeg", "-y", "-loglevel", "error",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{tw}x{th}", "-r", str(fps),
            "-i", "-",
            "-c:v", "libx264", "-preset", "fast", "-crf", "17", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart",
            out_mp4,
        ],
        stdin=subprocess.PIPE,
    )

    # Disparity map: foreground (depth~1) shifts significantly more than background (depth~0)
    disp = (depth - 0.42) * 1.15
    # Subtle soft depth-of-field edge highlight glow mask
    near_mask = (depth.clamp(0.45, 1.0) - 0.45) / 0.55

    for f in range(total_frames):
        # Smooth seamless cyclic phase so any beat length loops cleanly with zero jump!
        p = f / max(1, total_frames)
        cyc = math.sin(2.0 * math.pi * p)
        cos_c = 0.5 - 0.5 * math.cos(2.0 * math.pi * p)  # 0 -> 1 -> 0

        if camera_mode == "dolly_push_3d":
            tx = 0.018 * cyc
            ty = -0.010 * cos_c
            zoom = 1.045 + 0.065 * cos_c
            parallax_amp = 0.044
        elif camera_mode == "crane_tilt_3d":
            tx = 0.022 * cyc
            ty = 0.024 * math.sin(2.0 * math.pi * p + 0.6)
            zoom = 1.055 + 0.040 * cos_c
            parallax_amp = 0.046
        else:  # orbit_3d
            tx = 0.032 * cyc
            ty = 0.014 * math.sin(4.0 * math.pi * p)
            zoom = 1.055 + 0.045 * cos_c
            parallax_amp = 0.052

        # True 3D depth-parallax inverse warp: near objects translate faster + expand slightly during push
        gx = (xx / zoom) - (tx * (1.0 + disp * parallax_amp * 14.0)) - (xx * disp * 0.028 * cos_c)
        gy = (yy / zoom) - (ty * (1.0 + disp * parallax_amp * 11.0)) - (yy * disp * 0.022 * cos_c)
        grid = torch.stack((gx, gy), dim=-1).unsqueeze(0)  # [1,H,W,2]

        warped = F.grid_sample(rgb, grid, mode="bilinear", padding_mode="border", align_corners=True)[0]  # [3,H,W]

        # Subtle moving cinematic volumetric rim sheen passing gently across foreground depth planes
        sweep_x = -1.2 + 2.4 * p
        band = torch.exp(-((xx - sweep_x) ** 2) / 0.14) * near_mask * 0.055
        warped = (warped + band.unsqueeze(0)).clamp(0.0, 1.0)

        frame_u8 = (warped.permute(1, 2, 0) * 255.0).to(torch.uint8).cpu().numpy()
        ff.stdin.write(frame_u8.tobytes())

    ff.stdin.close()
    rc = ff.wait()
    if rc != 0:
        raise RuntimeError(f"ffmpeg failed ({rc}) for {out_mp4}")

    elapsed = round(time.time() - t0, 2)
    return {
        "src": os.path.basename(img_path),
        "out": os.path.basename(out_mp4),
        "camera_mode": camera_mode,
        "frames": total_frames,
        "bytes": os.path.getsize(out_mp4),
        "elapsed_sec": elapsed,
    }


def run_batch(jobs_json_path: str, out_dir: str) -> list:
    os.makedirs(out_dir, exist_ok=True)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"[COLAB 3D ENGINE] Device={device} ({torch.cuda.get_device_name(0) if device.type == 'cuda' else 'CPU'})", flush=True)
    processor, model = ensure_depth_model(device)
    jobs = json.loads(Path(jobs_json_path).read_text(encoding="utf-8"))
    results = []
    for job in jobs:
        res = render_3d_parallax_mp4(
            img_path=job["src"],
            out_mp4=os.path.join(out_dir, job["out_name"]),
            processor=processor,
            model=model,
            device=device,
            camera_mode=job.get("camera_mode", "orbit_3d"),
            duration_sec=float(job.get("duration_sec", 10.0)),
            fps=int(job.get("fps", 30)),
        )
        print(f"  [RENDERED] {res}", flush=True)
        results.append(res)
    del model, processor
    gc.collect()
    if device.type == "cuda":
        torch.cuda.empty_cache()
    Path(os.path.join(out_dir, "colab_3d_results.json")).write_text(json.dumps(results, indent=2), encoding="utf-8")
    return results


if __name__ == "__main__":
    import sys as _sys
    run_batch(_sys.argv[1], _sys.argv[2])
'''


def emit_colab_worker(out_path: Path) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(COLAB_WORKER_SOURCE.lstrip("\n"), encoding="utf-8")
    print(f"[EMIT COLAB WORKER] {out_path} ({out_path.stat().st_size:,} bytes)", flush=True)
    return out_path


def collect_run_plates(run_dir: Path) -> List[Dict[str, Any]]:
    assets_dir = run_dir / "05_assets"
    if not assets_dir.is_dir():
        return []
    jobs: List[Dict[str, Any]] = []
    idx = 0
    for fn in sorted(os.listdir(assets_dir)):
        if fn.startswith("._") or "outro_bg" in fn.lower():
            continue
        if not fn.lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
            continue
        stem = Path(fn).stem
        out_name = f"{run_dir.name}__{stem}_3d_cam.mp4"
        jobs.append(
            {
                "run_id": run_dir.name,
                "stem": stem,
                "local_src": str(assets_dir / fn),
                "out_name": out_name,
                "asset_out_name": f"{stem}_3d_cam.mp4",
                "camera_mode": CAMERA_CYCLE[idx % len(CAMERA_CYCLE)],
                "duration_sec": 10.0,
                "fps": 30,
            }
        )
        idx += 1
    return jobs


def ingest_rendered_videos(run_dir: Path, videos_dir: Path, replace_light_slides: bool = True) -> int:
    """
    Copies `<run_id>__<stem>_3d_cam.mp4` (or `<stem>_3d_cam.mp4`) from `videos_dir` into
    `<run_dir>/05_assets/` and wires `bg_video_src` onto every beat whose `bg_image_src`
    matches that stem (or maps the available 3D videos across beats without videos).
    """
    assets_dir = run_dir / "05_assets"
    assets_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = run_dir / "reel_manifest.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Missing manifest: {manifest_path}")

    copied: Dict[str, str] = {}
    for fn in sorted(os.listdir(videos_dir)):
        if fn.startswith("._") or not fn.lower().endswith(".mp4"):
            continue
        if "__" in fn:
            if not fn.startswith(f"{run_dir.name}__"):
                continue
            asset_fn = fn[len(f"{run_dir.name}__") :]
        else:
            asset_fn = fn
        if not asset_fn.endswith("_3d_cam.mp4"):
            continue
        stem = asset_fn[: -len("_3d_cam.mp4")]
        dst = assets_dir / asset_fn
        shutil.copy2(videos_dir / fn, dst)
        copied[stem] = f"active_run/assets/{asset_fn}"

    if not copied:
        print(f"[INGEST] No matching *_3d_cam.mp4 files found for {run_dir.name} in {videos_dir}", flush=True)
        return 0

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    vbeats = manifest.get("visual_beats") or []
    avail_list = list(copied.values())
    wired = 0
    for idx, b in enumerate(vbeats):
        bg_img = str(b.get("bg_image_src") or "")
        stem = Path(bg_img).stem if bg_img else ""
        chosen_vid: Optional[str] = None
        if stem and stem in copied:
            chosen_vid = copied[stem]
        elif not b.get("scene_3d") and avail_list:
            chosen_vid = avail_list[idx % len(avail_list)]

        if chosen_vid:
            b["bg_video_src"] = chosen_vid
            b["bg_opacity"] = max(float(b.get("bg_opacity") or 0.78), 0.78)
            wired += 1

        if replace_light_slides and b.get("world") == "lab_ivory":
            b["world"] = "report_glass"
            if not b.get("bg_video_src") and avail_list:
                b["bg_video_src"] = avail_list[idx % len(avail_list)]
                b["bg_opacity"] = 0.76
                wired += 1

    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"[INGEST OK] {run_dir.name} | copied={len(copied)} MP4s | wired_beats={wired}", flush=True)
    return wired


def main() -> int:
    parser = argparse.ArgumentParser(description="Aegis Colab Pro+ GPU 3D Depth-Parallax Animator (v1.0)")
    parser.add_argument("--emit-colab-worker", default="", help="Write standalone Colab GPU worker script to path")
    parser.add_argument("--prepare-runs", nargs="*", default=[], help="Prepare batch job JSON for run_dirs")
    parser.add_argument("--out-manifest", default="/tmp/colab_3d_jobs.json", help="Batch jobs JSON output path")
    parser.add_argument("--ingest", default="", help="Ingest rendered *_3d_cam.mp4 into a run_dir")
    parser.add_argument("--videos-dir", default="/tmp/colab_3d_out", help="Directory containing downloaded Colab MP4s")
    args = parser.parse_args()

    if args.emit_colab_worker:
        emit_colab_worker(Path(args.emit_colab_worker))
    if args.prepare_runs:
        all_jobs: List[Dict[str, Any]] = []
        for rd in args.prepare_runs:
            all_jobs.extend(collect_run_plates(Path(rd).resolve()))
        Path(args.out_manifest).write_text(json.dumps(all_jobs, indent=2), encoding="utf-8")
        print(f"[PREPARE OK] {len(all_jobs)} plates queued -> {args.out_manifest}", flush=True)
    if args.ingest:
        ingest_rendered_videos(Path(args.ingest).resolve(), Path(args.videos_dir).resolve())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
