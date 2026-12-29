#!/usr/bin/env python3
"""Sound design for a stage-type-motion film: one sound per visible event, varied, mixed to -14 LUFS.

  python3 sound.py events.json --dur 16.5 -o sfx.wav [--sfx-dir DIR] [--voice vo.wav] [--music bed.wav --music-db -20]

events.json comes from `render.py <dir> --events`. Each cue kind maps to a list of sound files in --sfx-dir
(our kit: video-skills/sfx/sfx). A cue whose files are missing gets a synthesized sound instead
(whoosh / hit / tick / shimmer), so the tool works with no library at all.
The SAME file is never used on two cues in a row; files rotate.
With --voice: voice on top, SFX under it, optional music ducked under the voice (sidechain), loudnorm -14 LUFS / -1.5 dBTP.
"""
import argparse, json, os, subprocess, numpy as np

SR = 48000
MAP = {  # cue -> candidate files (relative to --sfx-dir), gain dB
    'trans-whip':   (['transition/inertia-ramp-01.wav'], -6, 'whoosh'),
    'trans-glitch': (['glitch/glitch-click-burst-01.wav'], -4, 'glitch'),
    'trans-zoom':   (['riser/low-rise-01.wav', 'shine/glass-shine-01.wav'], -6, 'whoosh'),
    'trans-dip':    (['impact/thump-drop-01.wav'], -3, 'hit'),
    'key':          (['impact/sub-boom-01.wav', 'impact/sub-boom-02.wav', 'impact/sub-drop-shimmer-01.wav'], -5, 'hit'),
    'strike':       (['glitch/glitch-click-burst-01.wav', 'impact/thump-drop-01.wav'], -4, 'glitch'),
    'lead':         (['typing/keyboard-click-01.wav', 'click/tick-01.wav'], -14, 'tick'),
    'decode':       (['click/tick-burst-01.wav', 'click/ratchet-ticks-01.wav'], -8, 'tick'),
    'assemble':     (['shine/sparkle-shimmer-01.wav'], -12, 'shimmer'),
    'pop':          (['click/gear-click-03.wav', 'click/gear-click-01.wav', 'click/gear-click-04.wav'], -6, 'tick'),
    'lamp':         (['click/gear-click-burst-01.wav'], -8, 'tick'),
    'highlight':    (['magic/magic-chime-01.wav', 'magic/magic-chime-03.wav'], -8, 'shimmer'),
    'chime':        (['magic/magic-chime-02.wav', 'magic/magic-chime-04.wav'], -8, 'shimmer'),
    'riser':        (['riser/riser-01.wav'], -8, 'whoosh'),
    'type':         (['typing/keyboard-typing-burst-01.wav'], -12, 'tick'),
}

def load(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()

def synth(kind, r):
    t = np.arange(int(SR * {'whoosh': .7, 'hit': 1.0, 'tick': .05, 'glitch': .35, 'shimmer': .9}[kind])) / SR
    if kind == 'whoosh':
        n = r.standard_normal(len(t)); env = np.sin(np.pi * t / t[-1]) ** 2
        k = np.ones(40) / 40; x = np.convolve(n, k, 'same') * env * 1.6
    elif kind == 'hit':
        f = 90 * np.exp(-t * 4) + 38; x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 4.5) * .9
    elif kind == 'tick':
        x = r.standard_normal(len(t)) * np.exp(-t * 180) * .5
    elif kind == 'glitch':
        x = np.sign(np.sin(2 * np.pi * (300 + 900 * r.random()) * t)) * (r.random(len(t)) > .4) * np.exp(-t * 8) * .25
    else:
        x = sum(np.sin(2 * np.pi * f * t) for f in (1760, 2217, 2637, 3520)) * np.exp(-t * 3.5) * .08
    return np.stack([x, x], 1).astype(np.float32)

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('events'); ap.add_argument('--dur', type=float, required=True); ap.add_argument('-o', '--out', default='sfx.wav')
    ap.add_argument('--sfx-dir', default='/mnt/project-files/video-skills/sfx/sfx'); ap.add_argument('--voice'); ap.add_argument('--music'); ap.add_argument('--music-db', type=float, default=-20)
    a = ap.parse_args(); ev = json.load(open(a.events)); r = np.random.default_rng(7)
    mix = np.zeros((int(SR * (a.dur + 2)), 2), np.float32); rot = {}; cache = {}; last = None
    for e in ev:
        files, db, fb = MAP.get(e['k'], ([], -10, 'tick'))
        files = [f for f in files if os.path.exists(os.path.join(a.sfx_dir, f))]
        if files:
            i = rot.get(e['k'], 0); f = files[i % len(files)]
            if f == last and len(files) > 1: i += 1; f = files[i % len(files)]
            rot[e['k']] = i + 1; last = f
            x = cache.get(f); x = cache.setdefault(f, load(os.path.join(a.sfx_dir, f))) if x is None else x
        else: x = synth(fb, r)
        x = x[:int(SR * 1.6)] * 10 ** (db / 20); fade = min(len(x), 2400); x[-fade:] *= np.linspace(1, 0, fade)[:, None]
        s = int(max(0, e['t'] - (0.04 if e['k'].startswith('trans') else 0)) * SR); mix[s:s + len(x)] += x[:len(mix) - s]
    mix = mix[:int(SR * a.dur)]; peak = np.abs(mix).max() or 1; mix *= min(1, .89 / peak)
    import soundfile as sf
    tmp = a.out + '.sfx.wav'; sf.write(tmp, mix, SR)
    ins, fl = ['-i', tmp], '[0:a]anull[s]'
    if a.voice: ins += ['-i', a.voice]
    if a.music: ins += ['-i', a.music]
    if a.voice and a.music:
        fl = f"[1:a]aresample={SR},aformat=channel_layouts=stereo,asplit[v][vk];[2:a]volume={a.music_db}dB[mu];[mu][vk]sidechaincompress=threshold=0.02:ratio=5:attack=15:release=350[md];[0:a]volume=0.8[sx];[v][sx][md]amix=inputs=3:normalize=0[s]"
    elif a.voice: fl = f"[1:a]aresample={SR},aformat=channel_layouts=stereo[v];[0:a]volume=0.8[sx];[v][sx]amix=inputs=2:normalize=0[s]"
    elif a.music: fl = f"[1:a]volume={a.music_db}dB[mu];[0:a][mu]amix=inputs=2:normalize=0[s]"
    subprocess.check_call(['ffmpeg', '-y', '-v', 'error', *ins, '-filter_complex', fl + ';[s]loudnorm=I=-14:TP=-1.5:LRA=11[m]', '-map', '[m]', '-ar', str(SR), '-t', str(a.dur), a.out])
    os.unlink(tmp); print('sound ->', a.out, f'({len(ev)} cues)')

if __name__ == '__main__':
    main()
