#!/usr/bin/env python3
"""Render an HTML motion page (built with templates/motion.js) to an MP4, frame by frame.

  python3 scripts/render.py page.html -o out.mp4 [--w 1080 --h 1920 --fps 30] [--audio voice.mp3]
                            [--start 0 --end 5]  [--check]  [--still 2.5 -o frame.png]

Every frame: window.__seek(t) is called, the page is screenshotted, the PNG goes straight to ffmpeg.
Nothing runs on the real clock, so frames are exact and repeat renders are identical.

--check   no video; samples the timeline every 0.1 s and reports text problems:
          text outside the frame or the safe zone, text boxes overlapping, text cut by its box.
--still t saves one frame as PNG (fast way to look at a moment).
Needs: python3, playwright (pip install playwright; python3 -m playwright install chromium), ffmpeg.
"""
import argparse, json, multiprocessing as mp, os, pathlib, subprocess, sys, time
from playwright.sync_api import sync_playwright

CHECK_JS = r"""(safe) => {
  const W = innerWidth, H = innerHeight, out = [];
  const vis = el => { for (let n = el; n && n !== document.documentElement; n = n.parentElement) { const cs = getComputedStyle(n); if (cs.visibility === 'hidden' || cs.display === 'none' || parseFloat(cs.opacity) < 0.05) return false; } return true; };
  // leaf text blocks: elements that own a non-empty text node
  const els = [...document.body.querySelectorAll('*')].filter(e => [...e.childNodes].some(n => n.nodeType === 3 && n.nodeValue.trim()) && !e.closest('[data-nocheck]'));
  const boxes = [];
  for (const e of els) {
    if (!vis(e)) continue;
    const rg = document.createRange(); rg.selectNodeContents(e);
    const r = rg.getBoundingClientRect(); if (r.width < 2 || r.height < 2) continue;   // the text itself, not its (often full-width) block
    const label = (e.id ? '#' + e.id : e.tagName.toLowerCase() + (e.className && typeof e.className === 'string' ? '.' + e.className.split(' ')[0] : '')) + ' "' + e.textContent.trim().slice(0, 28) + '"';
    if (r.left < -1 || r.top < -1 || r.right > W + 1 || r.bottom > H + 1) out.push(['outside-frame', label]);
    else if (r.left < safe.l || r.top < safe.t || r.right > W - safe.r || r.bottom > H - safe.b) out.push(['outside-safe-zone', label]);
    if (e.scrollWidth > e.clientWidth + 2 && getComputedStyle(e).overflow !== 'visible') out.push(['text-clipped', label]);
    boxes.push({ e, r, label });
  }
  for (let i = 0; i < boxes.length; i++) for (let j = i + 1; j < boxes.length; j++) {
    const a = boxes[i], b = boxes[j];
    if (a.e.contains(b.e) || b.e.contains(a.e)) continue;
    if (a.e.closest('[data-group]') && a.e.closest('[data-group]') === b.e.closest('[data-group]')) continue;
    // font boxes include empty space above and below the letters: compare the inked band only
    const ink = r => ({ l: r.left, r: r.right, t: r.top + 0.18 * r.height, b: r.bottom - 0.14 * r.height });
    const A = ink(a.r), B = ink(b.r);
    const ix = Math.min(A.r, B.r) - Math.max(A.l, B.l), iy = Math.min(A.b, B.b) - Math.max(A.t, B.t);
    if (ix > 4 && iy > 3) out.push(['overlap', a.label + ' x ' + b.label]);
  }
  return out;
}"""

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('html'); ap.add_argument('-o', '--out', default='out.mp4')
    ap.add_argument('--w', type=int, default=1080); ap.add_argument('--h', type=int, default=1920)
    ap.add_argument('--fps', type=float, default=None, help='default: the page timeline fps')
    ap.add_argument('--start', type=float, default=0.0); ap.add_argument('--end', type=float, default=None)
    ap.add_argument('--audio', help='mux this audio file (voice, music) into the MP4')
    ap.add_argument('--crf', type=int, default=17); ap.add_argument('--check', action='store_true')
    ap.add_argument('--workers', type=int, default=max(1, min(4, (os.cpu_count() or 2) // 2)), help='browsers rendering in parallel')
    ap.add_argument('--jpeg', type=int, default=95, help='frame quality 1-100 (fast); 0 = PNG frames (lossless, slower)')
    ap.add_argument('--safe', default='60,180,60,320', help='safe zone l,t,r,b in px of a 1080-wide frame, for --check (9:16 social default; use 0,0,0,0 for none)')
    ap.add_argument('--still', type=float, default=None); ap.add_argument('--verbose', action='store_true')
    a = ap.parse_args()
    url = pathlib.Path(a.html).resolve().as_uri() + '?render'
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required', '--allow-file-access-from-files'])
        pg = b.new_page(viewport={'width': a.w, 'height': a.h}, device_scale_factor=1)
        errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(url); pg.wait_for_function('window.__ready === true', timeout=60000)
        if errs: print('page errors:', *errs, sep='\n  '); sys.exit(1)
        dur = pg.evaluate('window.__duration'); fps = a.fps or pg.evaluate('window.__fps') or 30
        end = a.end if a.end is not None else dur
        if a.still is not None:
            pg.evaluate('t => window.__seek(t)', a.still); pg.screenshot(path=a.out); print('saved', a.out); return
        if a.check:
            k = a.w / 1080  # safe zone is given for a 1080 px wide frame; scale it to this frame
            safe = dict(zip('ltrb', [int(v) * k for v in a.safe.split(',')]))
            seen = {}; t = a.start
            while t < end:
                pg.evaluate('t => window.__seek(t)', t)
                for kind, what in pg.evaluate(CHECK_JS, safe):
                    seen.setdefault((kind, what), []).append(round(t, 2))
                t += 0.1
            # a problem seen on 1-2 samples only is text flying in or out during a transition: listed, not counted
            real = {k: v for k, v in seen.items() if len(v) >= 3}; brief = {k: v for k, v in seen.items() if len(v) < 3}
            if brief and not a.verbose:
                print(f'  ({len(brief)} brief problem(s) at {", ".join(sorted({"%.1fs" % v[0] for v in brief.values()}))}: text flying in or out of a transition; look at those stills, --verbose lists them)')
            for (kind, what), ts in (sorted(brief.items(), key=lambda kv: kv[1][0]) if a.verbose else []):
                print(f'  (brief) {kind} at {ts[0]:.2f}s  {what}')
            if not real: print('TEXT CHECK OK'); return
            for (kind, what), ts in sorted(real.items(), key=lambda kv: kv[1][0]):
                print(f'{kind:18s} {ts[0]:6.2f}-{ts[-1]:6.2f}s  {what}')
            print(f'TEXT CHECK: {len(real)} problem(s). Fix them, or mark decorative text with data-nocheck.'); sys.exit(2)
        b.close()
    n = int(round((end - a.start) * fps))
    w = max(1, min(a.workers, n // 30 or 1))
    t0 = time.time()
    if w == 1:
        render_part((url, a.w, a.h, fps, a.start, 0, n, a.out if not a.audio else a.out + '.v.mp4', a.crf, a.jpeg, True))
        video = a.out if not a.audio else a.out + '.v.mp4'
    else:
        # split the frames into w parts, render them side by side in separate browsers, then join
        cuts = [round(n * k / w) for k in range(w + 1)]
        parts = [f'{a.out}.part{k}.mp4' for k in range(w)]
        jobs = [(url, a.w, a.h, fps, a.start, cuts[k], cuts[k + 1], parts[k], a.crf, a.jpeg, k == 0) for k in range(w)]
        with mp.Pool(w) as pool: pool.map(render_part, jobs)
        lst = a.out + '.parts.txt'
        open(lst, 'w').write(''.join(f"file '{os.path.abspath(p)}'\n" for p in parts))
        video = a.out if not a.audio else a.out + '.v.mp4'
        subprocess.check_call(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', video])
        for p in parts + [lst]: os.unlink(p)
    if a.audio:
        subprocess.check_call(['ffmpeg', '-y', '-loglevel', 'error', '-i', video, '-ss', str(a.start), '-i', a.audio, '-map', '0:v', '-map', '1:a',
                               '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', a.out])
        os.unlink(video)
    print(f'rendered {n} frames with {w} worker(s) in {time.time()-t0:.0f}s -> {a.out}')

def render_part(job):
    url, W, H, fps, start, i0, i1, out, crf, jpeg, show = job
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required', '--allow-file-access-from-files'])
        pg = b.new_page(viewport={'width': W, 'height': H}, device_scale_factor=1)
        errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(url); pg.wait_for_function('window.__ready === true', timeout=60000)
        cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', str(fps), '-i', '-',
               '-c:v', 'libx264', '-preset', 'medium', '-crf', str(crf), '-pix_fmt', 'yuv420p', '-r', str(fps), '-movflags', '+faststart', out]
        ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        for i in range(i0, i1):
            pg.evaluate('t => window.__seek(t)', start + i / fps)
            ff.stdin.write(pg.screenshot(type='jpeg', quality=jpeg) if jpeg else pg.screenshot(type='png'))
            if show and (i - i0) % int(fps * 2) == 0: print(f'\r~{(i - i0) * 100 // max(1, i1 - i0)}%', end='', flush=True)
        ff.stdin.close(); ff.wait(); b.close()
        if errs: print('\npage errors:', *errs, sep='\n  ')
    if show: print('\r', end='')

if __name__ == '__main__':
    main()
