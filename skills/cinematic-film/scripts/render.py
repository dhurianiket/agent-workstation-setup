#!/usr/bin/env python3
"""Render a cinematic-film project (its scene.py) to stills, contact strips, a cue list or an MP4.

  python3 render.py --project my-film --probe 1.0,6.2,11.5 --size 1080x1920 --captions aegis_karaoke
  python3 render.py --project my-film --strip 17.9:21.6:12 --size 1280x720
  python3 render.py --project my-film --cues
  python3 render.py --project my-film --size 1080x1920 --captions aegis_karaoke --srt out/captions.srt --out out/reel.mp4 --audio audio/mix.m4a
  python3 render.py --project my-film --size 1920x1080 --out out/final.mp4 --audio audio/mix.m4a

Supports single-pass caption compositing (--captions {aegis_karaoke,highlighter,clean,paper,redbar}),
eliminating the second-pass burn_captions.py decode+encode while enforcing BT.709 color metadata and
clean streaming bitrate caps (-maxrate 6.5M at 1080p / 9:16 Reels).
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import multiprocessing as mp
import os
import pathlib
import subprocess
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

CAPTION_STYLES = ["none", "aegis_karaoke", "highlighter", "clean", "paper", "redbar"]


def load_scene(project):
    path = pathlib.Path(project) / "scene.py"
    if not path.exists():
        sys.exit(f"{path} not found (new_project.py makes one)")
    spec = importlib.util.spec_from_file_location("scene", path)
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(path.parent))
    spec.loader.exec_module(mod)
    return mod


def make(project, size, fast: bool = False):
    from engine import Doc, Renderer
    w, h = map(int, size.lower().split("x"))
    doc = Doc(project)
    film = load_scene(project).build_film(doc)
    if fast:
        film.max_blur_samples = 2
    return film, Renderer(film, w, h, doc), doc


def total_ram_gb() -> float:
    try:
        if sys.platform == "darwin":
            return int(subprocess.run(["sysctl", "-n", "hw.memsize"], capture_output=True, text=True).stdout) / 2 ** 30
        with open("/proc/meminfo") as f:
            return int(f.readline().split()[1]) / 2 ** 20
    except Exception:
        return 8.0


def auto_workers(w: int, h: int) -> int:
    px = w * h
    per = 0.55 + 1.5 * px / (3840 * 2160)
    by_ram = int(total_ram_gb() * 0.6 / per)
    by_cpu = max(1, (os.cpu_count() or 4) - 1)
    return max(1, min(by_ram, by_cpu, 8))


def encoder_args(w: int, h: int, crf: int, preset: str, maxrate_mbps: float) -> list[str]:
    lean = ["-rc-lookahead", "10", "-threads", "2"] if max(w, h) >= 2000 else []
    rate_flags: list[str] = []
    if maxrate_mbps > 0:
        mr = f"{maxrate_mbps:g}M"
        buf = f"{maxrate_mbps * 2:g}M"
        rate_flags = ["-maxrate", mr, "-bufsize", buf]
    return [
        "-c:v", "libx264",
        "-preset", preset,
        "-crf", str(crf),
        *rate_flags,
        *lean,
        "-pix_fmt", "yuv420p",
        "-colorspace", "bt709",
        "-color_primaries", "bt709",
        "-color_trc", "bt709",
    ]


def worker(args):
    project, size, f0, f1, out, crf, preset, maxrate_mbps, caption_style, fast = args
    film, r, doc = make(project, size, fast=fast)
    cap = None
    if caption_style and caption_style != "none":
        from captions import Captions
        fonts_dir = str(doc.dir / "fonts") if (doc.dir / "fonts").exists() else None
        cap = Captions(caption_style, r.W, r.H, doc.timing, fonts_dir)
    ff = subprocess.Popen(
        [
            "ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
            "-s", f"{r.W}x{r.H}", "-r", str(film.fps), "-i", "-",
            *encoder_args(r.W, r.H, crf, preset, maxrate_mbps), str(out),
        ],
        stdin=subprocess.PIPE,
    )
    t0 = time.time()
    for n in range(f0, f1):
        frm = r.frame(n)
        if cap is not None:
            frm = cap.composite_into(frm, n / film.fps)
        ff.stdin.write(frm.tobytes())
    ff.stdin.close()
    if ff.wait() != 0:
        raise RuntimeError(f"ffmpeg failed for chunk {out}")
    return f0, f1, time.time() - t0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project", required=True)
    ap.add_argument("--size", default="1920x1080", help="WxH, e.g. 1920x1080 (16:9) or 1080x1920 (9:16 vertical Reel)")
    ap.add_argument("--probe", default="", help="comma-separated times: one PNG still each")
    ap.add_argument("--strip", default="", help="t0:t1:n  contact sheet of n frames between t0 and t1")
    ap.add_argument("--t0", type=float, default=0.0)
    ap.add_argument("--t1", type=float, default=None)
    ap.add_argument("--out", default="")
    ap.add_argument("--audio", default="")
    ap.add_argument("--captions", default="none", choices=CAPTION_STYLES, help="Single-pass burned-in caption style")
    ap.add_argument("--srt", default="", help="Optional output SRT path written alongside the render")
    ap.add_argument("--workers", type=int, default=0, help="0 = as many as fit in memory")
    ap.add_argument("--crf", type=int, default=20)
    ap.add_argument("--preset", default="fast", choices=["ultrafast", "veryfast", "fast", "medium"])
    ap.add_argument("--maxrate", type=float, default=0.0, help="Max video bitrate in Mbps (0 = auto 6.5M for <=1080p, 18M for 4K)")
    ap.add_argument("--fast", action="store_true", help="Cap motion-blur subframes at 2 and use veryfast x264 preset")
    ap.add_argument("--cues", action="store_true")
    a = ap.parse_args()
    proj = pathlib.Path(a.project).resolve()

    if a.cues:
        from engine import Doc
        film = load_scene(proj).build_film(Doc(proj))
        cues = film.all_cues()
        (proj / "sfx_cues.json").write_text(json.dumps({"duration": film.duration, "cues": cues, "room_tone": film.room_tone}, indent=1))
        kinds = {}
        for c in cues:
            kinds[c["type"]] = kinds.get(c["type"], 0) + 1
        print(f"sfx_cues.json: {len(cues)} cues  " + ", ".join(f"{k} {v}" for k, v in sorted(kinds.items())))
        return

    if a.probe or a.strip:
        from PIL import Image
        film, r, doc = make(proj, a.size, fast=a.fast)
        cap = None
        if a.captions and a.captions != "none":
            from captions import Captions
            fonts_dir = str(doc.dir / "fonts") if (doc.dir / "fonts").exists() else None
            cap = Captions(a.captions, r.W, r.H, doc.timing, fonts_dir)
        pdir = proj / "out" / "probe"
        pdir.mkdir(parents=True, exist_ok=True)
        if a.probe:
            for ts in [float(x) for x in a.probe.split(",") if x.strip()]:
                t0 = time.time()
                fn = round(ts * film.fps)
                img = r.frame(fn)
                if cap is not None:
                    img = cap.composite_into(img, fn / film.fps)
                p = pdir / f"t{ts:07.2f}.png"
                Image.fromarray(img).save(p)
                print(f"{p}  ({time.time() - t0:.2f}s)")
        if a.strip:
            s0, s1, n = a.strip.split(":")
            s0, s1, n = float(s0), float(s1), int(n)
            pil_frames = []
            for i in range(n):
                fn = round((s0 + (s1 - s0) * i / max(1, n - 1)) * film.fps)
                img = r.frame(fn)
                if cap is not None:
                    img = cap.composite_into(img, fn / film.fps)
                pil_frames.append(Image.fromarray(img))
            cols = 4
            rows = (n + cols - 1) // cols
            tw, th = pil_frames[0].width // 2, pil_frames[0].height // 2
            sheet = Image.new("RGB", (cols * tw, rows * th), "white")
            for i, f in enumerate(pil_frames):
                sheet.paste(f.resize((tw, th)), ((i % cols) * tw, (i // cols) * th))
            p = pdir / f"strip_{s0:06.2f}_{s1:06.2f}.jpg"
            sheet.save(p, quality=85)
            print(p)
        return

    if not a.out:
        sys.exit("--out is required for a video render (or use --probe, --strip, --cues)")
    from engine import Doc
    doc = Doc(proj)
    film = load_scene(proj).build_film(doc)
    fps = film.fps
    t1 = a.t1 if a.t1 is not None else film.duration
    f0, f1 = round(a.t0 * fps), round(t1 * fps)
    n = f1 - f0
    w, h = map(int, a.size.lower().split("x"))
    preset = "veryfast" if a.fast and a.preset == "fast" else a.preset
    maxrate_mbps = a.maxrate if a.maxrate > 0 else (18.0 if max(w, h) > 2000 else 6.5)
    k = max(1, min(a.workers or auto_workers(w, h), n // 30 or 1))
    work = proj / "out" / "chunks"
    work.mkdir(parents=True, exist_ok=True)
    for old in work.glob("*.mp4"):
        old.unlink(missing_ok=True)
    bounds = [f0 + n * i // k for i in range(k + 1)]
    jobs = [
        (str(proj), a.size, bounds[i], bounds[i + 1], work / f"c{i:03d}.mp4", a.crf, preset, maxrate_mbps, a.captions, a.fast)
        for i in range(k)
    ]
    cap_label = f" + captions={a.captions}" if a.captions != "none" else ""
    print(f"rendering {n} frames ({n / fps:.1f}s) at {a.size}{cap_label} on {k} workers (preset={preset}, crf={a.crf}, maxrate={maxrate_mbps:g}M)")
    t0 = time.time()
    with mp.get_context("spawn").Pool(k) as pool:
        for b0, b1, dt in pool.imap_unordered(worker, jobs):
            print(f"  frames {b0}-{b1}: {dt:.1f}s ({(b1 - b0) / max(dt, 1e-3):.1f} fps/worker)", flush=True)
    lst = work / "list.txt"
    lst.write_text("".join(f"file '{j[4].resolve()}'\n" for j in jobs))
    out = pathlib.Path(a.out)
    out = (out if out.is_absolute() else proj / out).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst)]
    if a.audio:
        audio = pathlib.Path(a.audio)
        audio = audio if audio.is_absolute() else proj / audio
        cmd += [
            "-ss", f"{a.t0:.3f}", "-t", f"{t1 - a.t0:.3f}", "-i", str(audio.resolve()),
            "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "192k", "-shortest",
        ]
    cmd += ["-c:v", "copy", "-movflags", "+faststart", str(out)]
    subprocess.run(cmd, check=True)
    if a.srt:
        from burn_captions import srt as write_srt
        srt_out = pathlib.Path(a.srt)
        srt_out = (srt_out if srt_out.is_absolute() else proj / srt_out).resolve()
        srt_out.parent.mkdir(parents=True, exist_ok=True)
        write_srt(doc.timing, srt_out)
    print(f"wrote {out}  ({n} frames in {time.time() - t0:.1f}s)")


if __name__ == "__main__":
    main()
