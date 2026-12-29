// render.mjs : node render.mjs still 1.2 4.5 | node render.mjs cover | node render.mjs (whole reel -> reel.mp4)
import { chromium } from 'playwright';
import ffmpeg from 'ffmpeg-static';
import { spawnSync } from 'child_process';
import http from 'http';
import fs from 'fs';
import path from 'path';
import os from 'os';
const types = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json',
    '.png': 'image/png', '.webp': 'image/webp', '.jpg': 'image/jpeg' }, root = process.cwd();
const server = http.createServer((q, r) => { const f = path.join(root, decodeURIComponent(q.url.split('?')[0]));
  if (!f.startsWith(root) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { r.writeHead(404); return r.end(); }
  r.writeHead(200, { 'content-type': types[path.extname(f)] || 'application/octet-stream' });
  fs.createReadStream(f).pipe(r); });
await new Promise(ok => server.listen(0, '127.0.0.1', ok));
const url = `http://127.0.0.1:${server.address().port}/index.html`, [mode, ...rest] = process.argv.slice(2);
async function open() { const b = await chromium.launch({ executablePath: process.env.CHROME_PATH || undefined }),
    p = await b.newPage({ viewport: { width: 1440, height: 2560 } }); p.on('pageerror', e => {
    console.error('ERROR in the film:', e.message); process.exit(1); }); await p.goto(url);
  await p.waitForFunction('window.READY === 1', null, { timeout: 120000 }); return p; }
const grab = async (p, call, file, type = 'image/jpeg') => fs.writeFileSync(file, Buffer.from((await p.evaluate(
          `(async () => { await ${call}; return document.getElementById('c').toDataURL('${type}', .95); })()`)
      ).split(',')[1], 'base64'));
const page = await open();
if (mode === 'still') { fs.mkdirSync('stills', { recursive: true }); for (const t of rest) {
    await grab(page, `draw(Math.round(${+t} * FPS))`, `stills/${t}.jpg`); console.log('stills/' + t + '.jpg'); }
  process.exit(); }
if (mode === 'cover') { await grab(page, `coverFrame()`, 'cover.png', 'image/png'); console.log('cover.png');
  process.exit(); }
const { fps, end, sfx } = await page.evaluate('({ fps: FPS, end: window.END, sfx: window.SFX || [] })'),
  total = Math.round(end * fps);
fs.rmSync('frames', { recursive: true, force: true });
fs.mkdirSync('frames');
// ---------- pictures: several browsers side by side ----------
let next = 0, t0 = Date.now();
const workers = Math.max(1, Math.min(6, Math.floor(os.cpus().length * 0.75), Math.floor(os.totalmem() / 2e9)));
await Promise.all(Array.from({ length: workers }, async (_, k) => { const p = k ? await open() : page;
    while (next < total) { const f = next++; await grab(p, `draw(${f})`, `frames/${String(f).padStart(5, '0')}.jpg`);
      if (f % 60 === 0) console.log(`${f}/${total} frames, ${Math.round((Date.now() - t0) / 1000)} s`); } }));
// ---------- sound: your voice plus small effects made with maths ----------
const SR = 48000, N = Math.ceil(end * SR), L = new Float32Array(N), R = new Float32Array(N),
  voice = ['voice.mp3', 'voice.wav', 'voice.m4a'].find(f => fs.existsSync(f));
if (voice) { const b = spawnSync(ffmpeg,
    ['-v', 'error', '-i', voice, '-af', 'loudnorm=I=-16:TP=-2', '-ac', '1', '-ar', '48000', '-f', 'f32le', '-'], {
      maxBuffer: 1e9 }).stdout; for (let i = 0; i < Math.min(N, b.length >> 2); i++) L[i] = R[i] = b.readFloatLE(i * 4);
}
const ping = (o, t, g, f = 1) => { for (const [h, d, a] of [[2093, 0.28, 1], [3420, 0.2, 0.7], [5330, 0.12, 0.5],
    [7810, 0.07, 0.35]]) for (let i = 0; i < d * 4 * SR; i++) { const j = ((t * SR) | 0) + i;
      if (j < o.length) o[j] += Math.sin((6.283 * h * f * i) / SR) * Math.exp(-i / SR / d) * a * g * 0.3; } };
const noise = (o, t, len, g, env, lo, hi) => { let a = 0, b = 0; for (let i = 0; i < len * SR; i++) {
    const p = i / (len * SR), c = lo + (hi - lo) * Math.sin(p * 3.1416), k = 1 - Math.exp((-6.283 * c) / SR),
      x = Math.random() * 2 - 1, j = ((t * SR) | 0) + i; a += k * (x - a); b += k * 0.4 * (a - b);
    if (j >= 0 && j < o.length) o[j] += (a - b) * env(p) * g; } };
const FX = { thud: (o, t, g) => { for (let i = 0; i < 0.4 * SR; i++) { const s = i / SR, j = ((t * SR) | 0) + i;
      if (j < o.length) o[j] += Math.sin(6.283 * (48 * s + 5.5 * (1 - Math.exp(-s * 22)))) * Math.exp(-s * 11) * g; }
    noise(o, t, 0.03, g * 0.8, p => 1 - p, 1500, 3000); },
  whoosh: (o, t, g) => noise(o, t - 0.2, 0.5, g * 1.6, p => Math.sin(p * 3.1416) ** 2, 300, 3800), glass: (o, t, g) => {
    ping(o, t, g * 0.5, 0.8); noise(o, t, 0.02, g, p => 1 - p, 4000, 8000); }, shatter: (o, t, g) => {
    noise(o, t, 0.25, g * 1.5, p => (1 - p) ** 3, 5000, 9000);
    for (let i = 0; i < 26; i++) ping(o, t + (i / 26) ** 1.4 * 0.9, g * 0.32 * (1 - i / 34), 0.7 + Math.random() * 1.2);
  }, tick: (o, t, g) => noise(o, t, 0.012, g * 1.4, p => 1 - p, 2500, 5000), pop: (o, t, g) => {
    for (let i = 0; i < 0.09 * SR; i++) { const s = i / SR, j = ((t * SR) | 0) + i;
      if (j < o.length) o[j] += Math.sin(6.283 * (380 * s + 2600 * s * s)) * Math.exp(-s * 38) * g; } } };
for (const [t, name, gain = 0.3] of sfx) { const o = new Float32Array(N); FX[name](o, t, gain);
  const pan = (Math.random() - 0.5) * 0.3; for (let i = 0; i < N; i++) { L[i] += o[i] * (1 - pan);
    R[i] += o[i] * (1 + pan); } }
const pcm = Buffer.alloc(N * 8);
for (let i = 0; i < N; i++) { pcm.writeFloatLE(Math.tanh(L[i]), i * 8); pcm.writeFloatLE(Math.tanh(R[i]), i * 8 + 4); }
fs.writeFileSync('sound.f32', pcm);
const r = spawnSync(ffmpeg, ['-y', '-v', 'error', '-framerate', String(fps), '-i', 'frames/%05d.jpg', '-f', 'f32le',
    '-ar', '48000', '-ac', '2', '-i', 'sound.f32', '-vf',
    'noise=alls=3:allf=t,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-af', 'loudnorm=I=-14:TP=-1.5',
    '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-colorspace', 'bt709', '-color_primaries', 'bt709',
    '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '256k', '-ar', '48000', '-movflags', '+faststart', '-shortest',
    'reel.mp4'], { stdio: 'inherit' });
console.log(r.status ? 'ffmpeg failed'
    : `reel.mp4 is ready: ${end.toFixed(1)} s, ${Math.round((Date.now() - t0) / 1000)} s to make`);
process.exit(r.status);
