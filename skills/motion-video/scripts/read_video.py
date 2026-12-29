#!/usr/bin/env python3
"""Read a reference video the way an editor would: its size, its cuts, where motion happens,
and frames you can actually look at.

  python3 scripts/read_video.py probe  ref.mp4                      # size, fps, length, audio, cuts, motion map
  python3 scripts/read_video.py frames ref.mp4 --start 2 --end 4 --fps 30 --out work/ref/f_2-4
                                                                    # every frame of a moment + labelled sheets
  python3 scripts/read_video.py sheet  ref.mp4 --every 1 --out work/ref/overview.jpg
                                                                    # one frame per second, whole video, one image
  python3 scripts/read_video.py silences voice.mp3                   # spoken segments, to time text to a voiceover
  python3 scripts/read_video.py crop   ref.mp4 --t 3.2 --box 0,400,720,500 --scale 2 --out zoom.png
                                                                    # zoom into a detail at one moment

Cuts come from a frame-difference score (not ffmpeg's scene filter, which misses fast punch-ins).
The motion map prints how much the picture changes in each 0.1 s: peaks are entrances, exits,
transitions; flat stretches are holds. Read frames around every peak.
Needs: python3, numpy, pillow, ffmpeg/ffprobe on PATH.
"""
import argparse, json, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

def probe_info(path):
    j = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', path]))
    v = next(s for s in j['streams'] if s['codec_type'] == 'video')
    num, den = map(int, v['r_frame_rate'].split('/'))
    return {'w': int(v['width']), 'h': int(v['height']), 'fps': num / den, 'dur': float(j['format']['duration']),
            'audio': any(s['codec_type'] == 'audio' for s in j['streams'])}

def gray_frames(path, w=96, fps=None, start=0, end=None):
    """Small grayscale frames as one numpy array (n, h, w)."""
    info = probe_info(path); fps = fps or info['fps']
    h = int(round(w * info['h'] / info['w'] / 2) * 2)
    cmd = ['ffmpeg', '-v', 'error', '-ss', str(start)] + (['-to', str(end)] if end else []) + ['-i', path,
           '-vf', f'fps={fps},scale={w}:{h}:flags=area,format=gray', '-f', 'rawvideo', '-']
    raw = subprocess.check_output(cmd)
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w).astype(np.float32), fps

def activity(frames):
    """Mean absolute change between consecutive frames (0-255), one value per frame."""
    d = np.abs(np.diff(frames, axis=0)).mean(axis=(1, 2))
    return np.concatenate([[0], d])

def find_cuts(frames, fps, k=4.0, floor=18.0):
    """A cut = a change much larger than its neighbourhood (and than an absolute floor)."""
    a = activity(frames); cuts = []
    for i in range(1, len(a)):
        lo, hi = max(1, i - 8), min(len(a), i + 9)
        around = np.median(np.r_[a[lo:i], a[i + 1:hi]]) if hi - lo > 2 else 0
        if a[i] > floor and a[i] > k * max(around, 2.0) and (not cuts or i - cuts[-1] > 2):
            cuts.append(i)
    return [round(i / fps, 3) for i in cuts], a

def font(sz):
    for f in ['/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', '/System/Library/Fonts/Helvetica.ttc', 'C:/Windows/Fonts/arial.ttf']:
        if os.path.exists(f): return ImageFont.truetype(f, sz)
    return ImageFont.load_default()

def sheet(images, labels, cols, thumb_w, out):
    tw = thumb_w; th = int(images[0].height * tw / images[0].width); lab = 22
    rows = (len(images) + cols - 1) // cols
    S = Image.new('RGB', (cols * (tw + 6) + 6, rows * (th + lab + 6) + 6), (24, 24, 24)); d = ImageDraw.Draw(S); f = font(16)
    for i, (im, l) in enumerate(zip(images, labels)):
        x = 6 + (i % cols) * (tw + 6); y = 6 + (i // cols) * (th + lab + 6)
        S.paste(im.convert('RGB').resize((tw, th), Image.LANCZOS), (x, y + lab)); d.text((x + 2, y + 2), l, fill=(255, 220, 90), font=f)
    S.save(out, quality=90); return out

def extract(path, out_dir, fps, start, end, w=None):
    os.makedirs(out_dir, exist_ok=True)
    vf = f'fps={fps}' + (f',scale={w}:-2' if w else '')
    subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-ss', str(start), '-to', str(end), '-i', path, '-vf', vf,
                           os.path.join(out_dir, 'f_%05d.png')])
    files = sorted(f for f in os.listdir(out_dir) if f.startswith('f_') and f.endswith('.png'))
    return [os.path.join(out_dir, f) for f in files]

def cmd_probe(a):
    info = probe_info(a.video)
    print(f"{a.video}: {info['w']}x{info['h']}  {info['fps']:.3f} fps  {info['dur']:.2f} s  audio={'yes' if info['audio'] else 'no'}")
    fr, fps = gray_frames(a.video, fps=min(info['fps'], 30))
    cuts, act = find_cuts(fr, fps)
    print(f"cuts ({len(cuts)}): " + ', '.join(f'{c:.2f}' for c in cuts))
    if len(cuts):
        segs = np.diff([0] + cuts + [info['dur']]); print(f'shot length: median {np.median(segs):.2f} s, min {segs.min():.2f} s, max {segs.max():.2f} s')
    print('motion map (0.1 s bins, # = change):')
    step = max(1, int(round(fps / 10))); bins = [act[i:i + step].mean() for i in range(0, len(act), step)]
    top = max(max(bins), 1)
    for i in range(0, len(bins), 10):
        row = bins[i:i + 10]
        print(f'{i/10:6.1f}s ' + ''.join(' .:-=+*#%@'[min(9, int(round(9 * (v / top) ** 0.5)))] for v in row))
    if a.json:
        json.dump({'info': info, 'cuts': cuts, 'activity': [round(float(x), 2) for x in act], 'activity_fps': fps}, open(a.json, 'w'))
        print('saved', a.json)

def cmd_frames(a):
    info = probe_info(a.video); end = a.end if a.end is not None else info['dur']
    files = extract(a.video, a.out, a.fps, a.start, end, a.width)
    per = a.cols * a.rows; sheets = []
    for k in range(0, len(files), per):
        chunk = files[k:k + per]
        labels = [f'{a.start + (k + i) / a.fps:.3f}s' for i in range(len(chunk))]
        sheets.append(sheet([Image.open(f) for f in chunk], labels, a.cols, a.thumb, os.path.join(a.out, f'sheet_{k // per + 1:02d}.jpg')))
    print(f'{len(files)} frames in {a.out}; look at every sheet:'); print('\n'.join(sheets))

def cmd_sheet(a):
    info = probe_info(a.video); ts = np.arange(0, info['dur'] - 0.05, a.every); ims = []
    for t in ts:
        raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-ss', f'{t:.3f}', '-i', a.video, '-frames:v', '1', '-vf', 'scale=320:-2', '-f', 'image2pipe', '-vcodec', 'png', '-'])
        from io import BytesIO; ims.append(Image.open(BytesIO(raw)))
    print(sheet(ims, [f'{t:.1f}s' for t in ts], a.cols, 200, a.out))

def cmd_silences(a):
    import re
    err = subprocess.run(['ffmpeg', '-v', 'info', '-i', a.audio, '-af', f'silencedetect=noise={a.noise}dB:d={a.min}', '-f', 'null', '-'], capture_output=True, text=True).stderr
    st = [float(x) for x in re.findall(r'silence_start: ([\d.]+)', err)]; en = [float(x) for x in re.findall(r'silence_end: ([\d.]+)', err)]
    dur = float(re.search(r'Duration: (\d+):(\d+):([\d.]+)', err).groups()[2]) + 60 * float(re.search(r'Duration: (\d+):(\d+)', err).groups()[1])
    t = 0.0; n = 0
    print('speech segments (start - end): use them to place each line of the script')
    for s0, e0 in zip(st, en + [dur]):
        if s0 - t > 0.05: n += 1; print(f'  {n:3d}  {t:7.2f} - {s0:7.2f}  ({s0 - t:.2f} s)')
        t = e0
    if dur - t > 0.05: n += 1; print(f'  {n:3d}  {t:7.2f} - {dur:7.2f}  ({dur - t:.2f} s)')

def cmd_crop(a):
    x, y, w, h = map(int, a.box.split(','))
    raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-ss', str(a.t), '-i', a.video, '-frames:v', '1', '-vf', f'crop={w}:{h}:{x}:{y},scale=iw*{a.scale}:-2:flags=lanczos', '-f', 'image2pipe', '-vcodec', 'png', '-'])
    open(a.out, 'wb').write(raw); print(a.out)

if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); sp = ap.add_subparsers(dest='cmd', required=True)
    p = sp.add_parser('probe'); p.add_argument('video'); p.add_argument('--json')
    p = sp.add_parser('frames'); p.add_argument('video'); p.add_argument('--start', type=float, default=0); p.add_argument('--end', type=float)
    p.add_argument('--fps', type=float, default=30); p.add_argument('--out', required=True); p.add_argument('--width', type=int, default=None)
    p.add_argument('--cols', type=int, default=6); p.add_argument('--rows', type=int, default=4); p.add_argument('--thumb', type=int, default=240)
    p = sp.add_parser('sheet'); p.add_argument('video'); p.add_argument('--every', type=float, default=1.0); p.add_argument('--cols', type=int, default=8); p.add_argument('--out', required=True)
    p = sp.add_parser('crop'); p.add_argument('video'); p.add_argument('--t', type=float, required=True); p.add_argument('--box', required=True); p.add_argument('--scale', type=float, default=2); p.add_argument('--out', required=True)
    p = sp.add_parser('silences'); p.add_argument('audio'); p.add_argument('--noise', type=float, default=-35); p.add_argument('--min', type=float, default=0.25)
    a = ap.parse_args(); {'silences': cmd_silences, 'probe': cmd_probe, 'frames': cmd_frames, 'sheet': cmd_sheet, 'crop': cmd_crop}[a.cmd](a)
