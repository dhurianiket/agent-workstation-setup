#!/usr/bin/env python3
"""Check your render against the reference: same moments, same timing, same feel.

  python3 scripts/compare.py --ref ref.mp4 --mine out.mp4 [--ref-start 10.6 --ref-end 13.0] [--mine-start 0]
                             [--at 0.3,0.8,1.5] --out work/compare-1

Prints:
  * cut timing: every cut in the reference and the nearest cut in yours (error in ms)
  * motion timing: where the motion curves start, peak and settle, and the best overall offset
  * per-segment offset: which part of yours runs early or late
  * picture difference: mean change between matching frames (only meaningful when you rebuilt the same layout)
Writes a side-by-side sheet (reference | yours | difference) at the given moments, or at the motion peaks.

Pass marks (motion-faithful): every cut within 0.08 s, start/peak/settle within 0.08 s.
Fonts, colours and pictures may differ: judge those by eye on the sheet, not by the numbers.
"""
import argparse, os, subprocess, sys
from io import BytesIO
import numpy as np
from PIL import Image, ImageChops, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from read_video import probe_info, gray_frames, activity, find_cuts, font

FPS = 30

def grab(path, t, w=360):
    raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-ss', f'{max(0, t):.3f}', '-i', path, '-frames:v', '1', '-vf', f'scale={w}:-2', '-f', 'image2pipe', '-vcodec', 'png', '-'])
    return Image.open(BytesIO(raw)).convert('RGB')

def marks(a, fps):
    a = np.convolve(a, np.ones(3) / 3, mode='same'); top = a.max() or 1
    on = np.where(a > 0.15 * top)[0]
    if not len(on): return None
    return {'start': on[0] / fps, 'peak': int(a.argmax()) / fps, 'settle': on[-1] / fps}

def best_offset(a, b, fps, max_s=0.6):
    n = int(max_s * fps); best = (1e18, 0)
    for k in range(-n, n + 1):
        if k >= 0: x, y = a[k:], b[:len(b) - k] if k else b
        else: x, y = a[:len(a) + k], b[-k:]
        m = min(len(x), len(y));
        if m < 5: continue
        err = np.mean((x[:m] - y[:m]) ** 2)
        if err < best[0]: best = (err, k)
    return best[1] / fps   # >0: yours is early by this much (the reference happens later)

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--ref', required=True); ap.add_argument('--mine', required=True)
    ap.add_argument('--ref-start', type=float, default=0); ap.add_argument('--ref-end', type=float)
    ap.add_argument('--mine-start', type=float, default=0)
    ap.add_argument('--at', help='comma list of moments (s, relative to the segment) for the sheet')
    ap.add_argument('--out', default='compare'); a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    ri = probe_info(a.ref); mi = probe_info(a.mine)
    rend = a.ref_end if a.ref_end is not None else ri['dur']; seg = rend - a.ref_start
    R, _ = gray_frames(a.ref, fps=FPS, start=a.ref_start, end=rend)
    M, _ = gray_frames(a.mine, fps=FPS, start=a.mine_start, end=a.mine_start + seg)
    n = min(len(R), len(M)); R, M = R[:n], M[:n]
    if M.shape[1:] != R.shape[1:]:
        M = np.stack([np.asarray(Image.fromarray(f.astype(np.uint8)).resize(R.shape[1:][::-1], Image.BILINEAR), np.float32) for f in M])
    ar, am = activity(R), activity(M)
    rc, _ = find_cuts(R, FPS); mc, _ = find_cuts(M, FPS)
    ok = True
    print(f'segment {seg:.2f} s, {n} frames compared at {FPS} fps')
    print('\nCUTS  reference -> yours')
    if not rc: print('  (no cuts in the reference)')
    for c in rc:
        near = min(mc, key=lambda x: abs(x - c)) if mc else None
        e = (near - c) if near is not None else None
        good = e is not None and abs(e) <= 0.08; ok &= good
        print(f"  {c:6.2f}s -> {('%6.2fs' % near) if near is not None else '  none'}  {'' if e is None else '%+5.0f ms' % (e*1000)}  {'ok' if good else 'FIX'}")
    extra = [c for c in mc if not rc or min(abs(c - x) for x in rc) > 0.15]
    if extra: ok = False; print('  extra cuts in yours: ' + ', '.join(f'{c:.2f}s' for c in extra))
    mr, mm = marks(ar, FPS), marks(am, FPS)
    print('\nMOTION  reference | yours | error')
    if mr and mm:
        for k in ('start', 'peak', 'settle'):
            e = mm[k] - mr[k]; good = abs(e) <= 0.08; ok &= good
            print(f'  {k:7s} {mr[k]:6.2f}s | {mm[k]:6.2f}s | {e*1000:+5.0f} ms  {"ok" if good else "FIX"}')
    off = best_offset(ar, am, FPS)
    print(f'  best overall shift: yours runs {"early" if off > 0 else "late"} by {abs(off)*1000:.0f} ms' if abs(off) > 1e-6 else '  best overall shift: 0 ms')
    print('\nPER SECOND (positive = yours early)')
    for s0 in np.arange(0, seg, 1.0):
        i0, i1 = int(s0 * FPS), min(n, int((s0 + 1) * FPS))
        if i1 - i0 < 10 or (ar[i0:i1].max() < 1 and am[i0:i1].max() < 1): continue
        print(f'  {s0:4.1f}-{s0+1:4.1f}s  {best_offset(ar[i0:i1], am[i0:i1], FPS, 0.3)*1000:+5.0f} ms')
    diff = float(np.abs(R - M).mean() / 255 * 100)
    print(f'\nPICTURE mean difference {diff:.1f}%  (layout clones of the same scene: under 6% is close)')
    # sheet
    if a.at: ts = [float(x) for x in a.at.split(',')]
    else:
        sm = np.convolve(ar, np.ones(5) / 5, 'same'); idx = sorted(np.argsort(sm)[::-1][:40]); ts = []
        for i in idx:
            if not ts or i / FPS - ts[-1] > seg / 10: ts.append(i / FPS)
        ts = ts[:8] or [seg / 2]
    rows = []
    for t in ts:
        r = grab(a.ref, a.ref_start + t); m = grab(a.mine, a.mine_start + t).resize(r.size)
        d = ImageChops.difference(r, m)
        row = Image.new('RGB', (r.width * 3 + 8, r.height + 28), (20, 20, 20)); row.paste(r, (0, 28)); row.paste(m, (r.width + 4, 28)); row.paste(d, (2 * r.width + 8, 28))
        ImageDraw.Draw(row).text((6, 4), f'{t:.2f}s   reference | yours | difference', fill=(255, 220, 90), font=font(18)); rows.append(row)
    S = Image.new('RGB', (rows[0].width, sum(r.height + 6 for r in rows)), (10, 10, 10)); y = 0
    for r in rows: S.paste(r, (0, y)); y += r.height + 6
    p = os.path.join(a.out, 'side_by_side.jpg'); S.save(p, quality=88)
    print(f'\nsheet: {p}  (look at it every round)')
    print('\nRESULT: ' + ('PASS (timing within 80 ms)' if ok else 'NOT YET: fix the rows marked FIX, render, compare again'))

if __name__ == '__main__':
    main()
