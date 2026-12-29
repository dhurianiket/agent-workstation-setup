#!/usr/bin/env python3
"""Render a stage-type-motion film folder (film.html + stage.js + plan.js) to MP4, frame by frame.

  python3 render.py <film dir> -o out.mp4 [--w 1440] [--start 0 --end 5] [--workers 4]
  python3 render.py <film dir> --still 2.5 -o frame.png          one frame
  python3 render.py <film dir> --sheet 0 6 -o sheet.jpg            contact sheet of a range (8 fps, small), the fast check
  python3 render.py <film dir> --events -o events.json             sound cues for sound.py

--w is the OUTPUT width; the plan's logical size (1080x1920 or 1920x1080) is scaled to it (1440 = 2K vertical).
Frames are exact: the page never runs on the clock, window.__seek(t) draws each frame.
Needs playwright + chromium and ffmpeg (all in /opt/videoenv in our kit).
"""
import argparse, json, multiprocessing as mp, os, pathlib, subprocess, sys, time
from playwright.sync_api import sync_playwright

ARGS = ['--allow-file-access-from-files', '--disable-web-security']

def page(p, d, w, h):
    b = p.chromium.launch(args=ARGS)
    pg = b.new_page(viewport={'width': w, 'height': h}, device_scale_factor=1)
    errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(pathlib.Path(os.path.abspath(os.path.join(d, 'film.html'))).as_uri() + f'?w={w}')
    try: pg.wait_for_function('window.__ready === true', timeout=90000)
    except Exception: print('page never got ready:', *errs, sep='\n  '); sys.exit(1)
    if errs: print('page errors:', *errs, sep='\n  '); sys.exit(1)
    return b, pg

def size(d, w):
    plan = pathlib.Path(d, 'plan.js').read_text()
    j = json.loads(plan[plan.index('{'):plan.rindex('}') + 1])
    lw, lh = j.get('w', 1080), j.get('h', 1920)
    return w, round(w * lh / lw), j.get('fps', 60)

def part(job):
    d, w, h, fps, i0, i1, out, crf, show = job
    with sync_playwright() as p:
        b, pg = page(p, d, w, h)
        ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', str(fps), '-i', '-', '-c:v', 'libx264', '-preset', 'medium',
                               '-crf', str(crf), '-pix_fmt', 'yuv420p', '-r', str(fps), out], stdin=subprocess.PIPE)
        for i in range(i0, i1):
            pg.evaluate('t => window.__seek(t)', i / fps)
            ff.stdin.write(pg.locator('#c').screenshot(type='jpeg', quality=95))
            if show and (i - i0) % (fps * 2) == 0: print(f'\r~{(i - i0) * 100 // max(1, i1 - i0)}%', end='', flush=True)
        ff.stdin.close(); ff.wait(); b.close()

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('dir'); ap.add_argument('-o', '--out', default='out.mp4'); ap.add_argument('--w', type=int, default=1440)
    ap.add_argument('--start', type=float, default=0); ap.add_argument('--end', type=float, default=None)
    ap.add_argument('--workers', type=int, default=4); ap.add_argument('--crf', type=int, default=16)
    ap.add_argument('--still', type=float); ap.add_argument('--sheet', type=float, nargs=2); ap.add_argument('--events', action='store_true')
    a = ap.parse_args(); w, h, fps = size(a.dir, a.w)
    if a.still is not None or a.sheet or a.events:
        sw = 360 if a.sheet else w; sh = round(sw * h / w)
        with sync_playwright() as p:
            b, pg = page(p, a.dir, sw, sh)
            if a.events: json.dump(pg.evaluate('window.__events()'), open(a.out, 'w'), indent=0); print('events ->', a.out)
            elif a.still is not None: pg.evaluate('t => window.__seek(t)', a.still); pg.locator('#c').screenshot(path=a.out); print('saved', a.out)
            else:
                tmp = pathlib.Path(a.out).with_suffix(''); tmp.mkdir(exist_ok=True); t, k = a.sheet[0], 0
                while t <= a.sheet[1] + 1e-6:
                    pg.evaluate('t => window.__seek(t)', t); pg.locator('#c').screenshot(path=str(tmp / f'{k:04d}.jpg'), type='jpeg', quality=80); t += 1 / 8; k += 1
                cols = 8; subprocess.check_call(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '1', '-i', str(tmp / '%04d.jpg'), '-vf', f'tile={cols}x{(k + cols - 1) // cols}:padding=4', '-frames:v', '1', a.out])
                print('sheet', a.out, f'({k} frames, 8 fps)')
            b.close()
        return
    with sync_playwright() as p:
        b, pg = page(p, a.dir, 320, round(320 * h / w)); dur = pg.evaluate('window.__duration'); b.close()
    end = a.end if a.end is not None else dur; i0, i1 = round(a.start * fps), round(end * fps); n = i1 - i0
    k = max(1, min(a.workers, n // 30 or 1)); cuts = [i0 + round(n * j / k) for j in range(k + 1)]; parts = [f'{a.out}.part{j}.mp4' for j in range(k)]
    t0 = time.time()
    with mp.Pool(k) as pool: pool.map(part, [(a.dir, w, h, fps, cuts[j], cuts[j + 1], parts[j], a.crf, j == 0) for j in range(k)])
    lst = a.out + '.txt'; open(lst, 'w').write(''.join(f"file '{os.path.abspath(q)}'\n" for q in parts))
    subprocess.check_call(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', a.out])
    for q in parts + [lst]: os.unlink(q)
    print(f'\rrendered {n} frames ({w}x{h} {fps} fps) with {k} worker(s) in {time.time() - t0:.0f}s -> {a.out}')

if __name__ == '__main__':
    main()
