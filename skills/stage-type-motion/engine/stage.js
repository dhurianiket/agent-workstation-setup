// stage-type-motion engine v1 (Dec 20, 2026). Our own code, written for this kit.
// One canvas, one deterministic draw(t). A film is a list of "beats"; each beat is one world (stage set),
// one idea: a small lead-in line, one big KEYWORD, an optional tiny label and one hero prop.
// Page contract: window.boot() / window.draw(t) / window.__total  (house text_check.py)
//                window.__ready / __duration / __fps / __seek(t)    (tools/render.py)
//                window.__events()  -> [{k, t}] sound cues for tools/sound.py
(() => {
const Q = new URLSearchParams(location.search);
const PLAN = window.PLAN || { beats: [] };
const LW = PLAN.w || 1080, LH = PLAN.h || 1920, FPS = PLAN.fps || 60, V = LH > LW;
const OUTW = +(Q.get('w') || PLAN.outW || LW), S = OUTW / LW;
const cv = document.getElementById('c'); cv.width = Math.round(LW * S); cv.height = Math.round(LH * S);
const ctx = cv.getContext('2d');

// ---------- maths ----------
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v)), lerp = (a, b, p) => a + (b - a) * p;
const seg = (t, a, b) => clamp((t - a) / (b - a));
const out3 = p => 1 - Math.pow(1 - p, 3), outX = p => p >= 1 ? 1 : 1 - Math.pow(2, -10 * p), in3 = p => p * p * p;
const io3 = p => p < .5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2;
const back = p => { const s = 1.6; return 1 + (s + 1) * Math.pow(p - 1, 3) + s * Math.pow(p - 1, 2); };
const rng = s => () => { s = (s * 16807) % 2147483647; return (s - 1) / 2147483646; };
const hash = (a, b = 0) => { let h = (a * 374761393 + b * 668265263) | 0; h = (h ^ (h >>> 13)) * 1274126177; return ((h ^ (h >>> 16)) >>> 0) / 4294967295; };
const rgba = (hex, a) => { const n = parseInt(hex.slice(1), 16); return `rgba(${n >> 16},${(n >> 8) & 255},${n & 255},${a})`; };
const mk = (w, h) => { const c = document.createElement('canvas'); c.width = Math.max(1, Math.ceil(w)); c.height = Math.max(1, Math.ceil(h)); return c; };

// ---------- worlds (stage sets) ----------
// wall = top/bottom of the back wall, floor = floor colour, edge = glowing horizon line, glyph = ink of particle figures.
// Worlds marked ref:true copy the reference exactly (navy / near-black) and are NOT for Shivam's reels (house rule: no black, no blue).
const WORLDS = {
  red:     { wall: ['#ea1820', '#c90e15'], floor: '#1c0407', edge: '#ff5a55', ink: '#ffffff', lead: '#ffe9e6', glyph: '#1a0306', hi: '#ffffff', ember: '#1a0306', light: [255, 150, 140] },
  crimson: { wall: ['#3a070c', '#5a0d14'], floor: '#2a0508', edge: '#e0303a', ink: '#ffffff', lead: '#f5d6d6', glyph: '#ff3b3b', hi: '#ffd0c8', ember: '#ff3b3b', light: [255, 90, 90] },
  cream:   { wall: ['#f6f2ea', '#e4ded3'], floor: '#ddd6ca', edge: '#ffffff', ink: '#141414', lead: '#6d6a66', glyph: '#151515', hi: '#c0141c', ember: '#c0141c', light: [255, 255, 255], paper: true },
  emerald: { wall: ['#082418', '#0f3b27'], floor: '#0d331f', edge: '#3fae74', ink: '#ffffff', lead: '#cfe9da', glyph: '#7dffb8', hi: '#ffffff', ember: '#4dff9a', light: [120, 255, 180] },
  teal:    { wall: ['#05302a', '#074238'], floor: '#3fe3c8', edge: '#b5fff1', ink: '#ffffff', lead: '#d2fff6', glyph: '#c9fff4', hi: '#ffffff', ember: '#4dffe0', light: [90, 255, 220], floorLit: true },
  gold:    { wall: ['#3a1d06', '#5c300b'], floor: '#2a1504', edge: '#ffc35a', ink: '#ffffff', lead: '#ffe7c2', glyph: '#ffc35a', hi: '#ffffff', ember: '#ffb43a', light: [255, 200, 120] },
  navy:    { wall: ['#1d2160', '#2b307c'], floor: '#f6e7d2', edge: '#fff4e2', ink: '#ffffff', lead: '#e2e3ff', glyph: '#f6e7d2', hi: '#ffffff', ember: '#ff4040', light: [255, 230, 200], floorLit: true, ref: true },
  ink:     { wall: ['#0a0c12', '#121624'], floor: '#0c1a20', edge: '#2d7d80', ink: '#ffffff', lead: '#c9d2dc', glyph: '#8aa0aa', hi: '#ffffff', ember: '#ff3030', light: [120, 200, 210], grid: true, ref: true },
};
const HOUSE_ORDER = ['red', 'cream', 'emerald', 'crimson', 'teal', 'gold'];

let GRAIN = null;
function makeGrain() { const n = 4, out = []; for (let k = 0; k < n; k++) { const c = mk(256, 256), g = c.getContext('2d'), id = g.createImageData(256, 256), r = rng(91 + k * 13);
  for (let i = 0; i < id.data.length; i += 4) { const v = r() * 255; id.data[i] = id.data[i + 1] = id.data[i + 2] = v; id.data[i + 3] = 255; } g.putImageData(id, 0, 0); out.push(c); } return out; }

function horizon(B) { return LH * (B.hz ?? (V ? 0.70 : 0.74)); }
function propPos(B) { const hz = horizon(B); return V ? { x: LW * 0.5, y: hz - LH * 0.17, s: LW * 0.62 } : { x: LW * 0.71, y: hz - LH * 0.30, s: LH * 0.52 }; }

function drawWorld(c, B, W, lt) {
  const hz = horizon(B), P = propPos(B), L = W.light;
  let g = c.createLinearGradient(0, 0, 0, hz); g.addColorStop(0, W.wall[0]); g.addColorStop(1, W.wall[1]); c.fillStyle = g; c.fillRect(-40, -40, LW + 80, hz + 41);
  // soft key light on the wall behind the prop
  g = c.createRadialGradient(P.x, P.y, 10, P.x, P.y, LW * (V ? 0.75 : 0.45)); g.addColorStop(0, `rgba(${L},${W.paper ? .9 : .32})`); g.addColorStop(1, `rgba(${L},0)`); c.fillStyle = g; c.fillRect(-40, -40, LW + 80, hz + 41);
  if (W.paper) { // paper: hot centre, warm fall-off, very light fibres
    g = c.createRadialGradient(LW * .5, hz * .55, 10, LW * .5, hz * .55, LW); g.addColorStop(0, 'rgba(255,255,255,.75)'); g.addColorStop(1, 'rgba(255,255,255,0)'); c.fillStyle = g; c.fillRect(0, 0, LW, LH); }
  else { c.save(); c.globalAlpha = .045; c.fillStyle = '#000'; for (let x = 0; x < LW; x += 9) c.fillRect(x, 0, 3, hz); c.restore(); }  // faint vertical scan texture
  // floor
  g = c.createLinearGradient(0, hz, 0, LH);
  if (W.floorLit) { g.addColorStop(0, W.edge); g.addColorStop(.12, W.floor); g.addColorStop(1, rgba(W.floor, 1)); }
  else { g.addColorStop(0, rgba(W.edge, .55)); g.addColorStop(.06, W.floor); g.addColorStop(1, W.floor); }
  c.fillStyle = g; c.fillRect(-40, hz, LW + 80, LH - hz + 40);
  if (W.floorLit) { c.save(); g = c.createLinearGradient(0, hz, 0, LH); g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(1, 'rgba(0,0,0,.35)'); c.fillStyle = g; c.fillRect(-40, hz, LW + 80, LH); c.restore(); }
  if (W.grid) { c.save(); c.strokeStyle = rgba(W.edge, .35); c.lineWidth = 1.5; for (let k = -12; k <= 12; k++) { c.beginPath(); c.moveTo(LW / 2 + k * 40, hz); c.lineTo(LW / 2 + k * 260, LH); c.stroke(); }
    for (let k = 1; k < 9; k++) { const y = hz + (LH - hz) * Math.pow(k / 9, 1.8); c.globalAlpha = .2 + k * .03; c.beginPath(); c.moveTo(0, y); c.lineTo(LW, y); c.stroke(); } c.restore(); }
  // horizon glow line
  c.save(); c.globalCompositeOperation = 'lighter'; g = c.createLinearGradient(0, hz - 26, 0, hz + 26); g.addColorStop(0, rgba(W.edge, 0)); g.addColorStop(.5, rgba(W.edge, W.paper ? .2 : .5)); g.addColorStop(1, rgba(W.edge, 0)); c.fillStyle = g; c.fillRect(-40, hz - 26, LW + 80, 52); c.restore();
}
function finish(c, B, W, t) {
  // vignette + grain (+ subtle top-down dark for depth)
  const g = c.createRadialGradient(LW / 2, LH * .45, Math.min(LW, LH) * .35, LW / 2, LH * .5, Math.max(LW, LH) * .78);
  g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(1, W.vig || (W.paper ? 'rgba(60,40,20,.28)' : 'rgba(0,0,0,.55)')); c.fillStyle = g; c.fillRect(0, 0, LW, LH);
  if (!GRAIN) GRAIN = makeGrain(); const gi = GRAIN[Math.floor(t * FPS) % GRAIN.length];
  c.save(); c.globalAlpha = W.paper ? .05 : .07; c.globalCompositeOperation = 'overlay'; c.fillStyle = c.createPattern(gi, 'repeat'); c.translate((hash(Math.floor(t * FPS)) * 256) | 0, (hash(7, Math.floor(t * FPS)) * 256) | 0); c.fillRect(-256, -256, LW + 512, LH + 512); c.restore();
}
function sparkle(c, x, y, r, t, a = 1, col = '#fff') { const tw = .55 + .45 * Math.sin(t * 5.3 + x); c.save(); c.translate(x, y); c.rotate(t * .4); c.globalAlpha = a * tw; c.fillStyle = col; c.shadowColor = col; c.shadowBlur = 18;
  c.beginPath(); for (let i = 0; i < 8; i++) { const rr = i % 2 ? r * .18 : r; const an = i * Math.PI / 4; c.lineTo(Math.cos(an) * rr, Math.sin(an) * rr); } c.closePath(); c.fill(); c.restore(); }

// ---------- glyph-particle figures (any emoji silhouette becomes a figure of tiny characters) ----------
const FIGS = {};
const CHARS = '01#%&*+=<>/$@x';
function figure(emoji, cells) {
  const key = emoji + '|' + cells; if (FIGS[key]) return FIGS[key];
  const N = 360, c = mk(N, N), g = c.getContext('2d'); g.textAlign = 'center'; g.textBaseline = 'middle'; g.font = `${N * .82}px "Noto Color Emoji"`; g.fillText(emoji, N / 2, N / 2 + N * .04);
  const d = g.getImageData(0, 0, N, N).data, step = N / cells, pts = [], r = rng(emoji.codePointAt(0) % 9999 + 3);
  for (let y = step / 2; y < N; y += step) for (let x = step / 2; x < N; x += step) {
    const i = ((y | 0) * N + (x | 0)) * 4; if (d[i + 3] < 120) continue;
    const l = (0.3 * d[i] + 0.59 * d[i + 1] + 0.11 * d[i + 2]) / 255;
    pts.push({ x: x / N - .5, y: y / N - .5, l, s: r(), ch: Math.floor(r() * CHARS.length), sx: r() * 2 - 1, sy: r() * 2 - 1 }); }
  return (FIGS[key] = { pts, step: 1 / cells });
}
// glyphs are drawn from a sprite atlas (fast, crisp at any scale, and not counted as "text" by the text checker)
const ATL = {};
function atlas(col, px, glow) { const k = col + px.toFixed(1) + glow; if (ATL[k]) return ATL[k]; const cw = px * 1.6, sp = cw * S, c = mk(sp * CHARS.length, sp), g = c.getContext('2d');
  g.font = `${px * S}px Glyph`; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillStyle = col; if (glow) { g.shadowColor = col; g.shadowBlur = px * S * 1.3; }
  for (let i = 0; i < CHARS.length; i++) g.fillText(CHARS[i], sp * i + sp / 2, sp / 2);
  return (ATL[k] = { c, sp, cw }); }
// o: { mode:'ink'|'ember'|'ghost', t0 (assemble start), t1 (disperse start), cells }
function drawFigure(c, emoji, x, y, size, lt, W, o = {}) {
  const F = figure(emoji, o.cells || 74), cs = F.step * size, t0 = o.t0 ?? 0, t1 = o.t1 ?? 1e9, ember = o.mode === 'ember';
  const col = ember ? W.ember : o.mode === 'ghost' ? '#8c8f94' : W.glyph, px = cs * (ember ? 1.25 : 1.55);
  const AM = atlas(col, px, ember), AH = atlas(W.hi, px, ember);
  const bob = Math.sin(lt * 2.1) * size * .012, fr = Math.floor(lt * 9);
  c.save();
  if (o.mode === 'ink' || !o.mode) { c.fillStyle = col; for (const p of F.pts) { const pa = out3(seg(lt, t0 + .25 + p.x * .35, t0 + .8 + p.x * .35)), pd = seg(lt, t1, t1 + .3); if (pa <= 0 || pd >= 1 || p.l > .9) continue;
      c.globalAlpha = .38 * pa * (1 - pd); c.fillRect(x + p.x * size - cs * .5, y + p.y * size - cs * .5 + bob, cs * 1.02, cs * 1.02); } }
  for (const p of F.pts) {
    const pa = out3(seg(lt, t0 + p.x * .35 + p.s * .25, t0 + .55 + p.x * .35 + p.s * .25));
    const pd = in3(seg(lt, t1 + p.s * .3, t1 + .6 + p.s * .3));
    if (pa <= 0 || pd >= 1) continue;
    const scat = (1 - pa) * size * .9, flyx = pd * size * (1.2 + p.s);
    const px0 = x + p.x * size + p.sx * scat + flyx + (hash(fr, p.ch) - .5) * cs * .25;
    const py0 = y + p.y * size + p.sy * scat - pd * size * .25 * p.sy + bob;
    let a = pa * (1 - pd), A = AM;
    if (!o.mode || o.mode === 'ink') { if (p.l > .93 || (p.s > .93 && p.l > .6)) { A = AH; a *= .9; } else if (p.l > .88) a *= .8; }
    else if (ember) { a *= p.l > .7 ? 1 : .75; if (p.l > .85) A = AH; }
    else a *= .35 + p.l * .45;
    const ci = (p.ch + Math.floor(hash(fr, p.ch * 7) * 3) * (hash(fr >> 1, p.ch) > .85 ? 1 : 0)) % CHARS.length;
    c.globalAlpha = a; c.drawImage(A.c, ci * A.sp, 0, A.sp, A.sp, px0 - A.cw / 2, py0 - A.cw / 2, A.cw, A.cw);
  }
  c.restore();
}

// ---------- solid prop: colour emoji lit like a studio object (rim light, gloss, floor shadow) ----------
const SOLID = {};
function solid(emoji) { if (SOLID[emoji]) return SOLID[emoji]; const N = 520, c = mk(N, N), g = c.getContext('2d'); g.textAlign = 'center'; g.textBaseline = 'middle'; g.font = `${N * .8}px "Noto Color Emoji"`; g.fillText(emoji, N / 2, N / 2 + N * .04);
  const sil = mk(N, N), s = sil.getContext('2d'); s.drawImage(c, 0, 0); s.globalCompositeOperation = 'source-in'; s.fillStyle = '#fff'; s.fillRect(0, 0, N, N);
  // gloss: top-left highlight, bottom-right shade, kept inside the shape
  g.globalCompositeOperation = 'source-atop'; let gr = g.createLinearGradient(0, 0, N, N); gr.addColorStop(0, 'rgba(255,255,255,.28)'); gr.addColorStop(.45, 'rgba(255,255,255,0)'); gr.addColorStop(1, 'rgba(0,0,0,.38)'); g.fillStyle = gr; g.fillRect(0, 0, N, N);
  return (SOLID[emoji] = { c, sil, N }); }
function drawSolid(c, emoji, x, y, size, lt, B, W, o = {}) {
  const P = solid(emoji), t0 = o.t0 ?? 0, p = back(seg(lt, t0, t0 + .55)), a = seg(lt, t0, t0 + .2); if (a <= 0) return;
  const hz = horizon(B), fl = Math.sin(lt * 1.7) * size * .025, rot = Math.sin(lt * 1.1) * .06 + (1 - p) * .5;
  c.save(); c.globalAlpha = a * .6; c.filter = `blur(${size * .03}px)`; c.fillStyle = 'rgba(0,0,0,.75)'; c.beginPath(); c.ellipse(x, hz + 6, size * .38, size * .06, 0, 0, 7); c.fill(); c.restore();
  c.save(); c.translate(x, y + fl); c.rotate(rot); c.scale(p, p); c.globalAlpha = a;
  c.globalCompositeOperation = 'lighter'; c.globalAlpha = a * .5; c.filter = `blur(${size * .02}px)`; c.drawImage(P.sil, -size / 2 + size * .012, -size / 2 - size * .012, size, size); c.filter = 'none'; c.globalCompositeOperation = 'source-over'; c.globalAlpha = a;
  c.shadowColor = 'rgba(0,0,0,.45)'; c.shadowBlur = size * .08; c.shadowOffsetY = size * .04; c.drawImage(P.c, -size / 2, -size / 2, size, size); c.restore();
}

// ---------- cards: UI / poster / image as a 3D tilted plane with thickness ----------
const CARDS = {}; const IMGS = {};
function cardFace(kind, B) { const k = kind + '|' + (B.src || '') + '|' + (B.title || ''); if (CARDS[k]) return CARDS[k];
  const w = 900, h = kind === 'poster' ? 1200 : 640, c = mk(w, h), g = c.getContext('2d'); g.textBaseline = 'alphabetic';
  if (kind === 'poster') { g.fillStyle = '#c0141c'; g.fillRect(0, 0, w, h); g.fillStyle = '#f2e8d8'; g.beginPath(); g.arc(w * .42, h * .55, w * .3, 0, 7); g.fill();
    g.fillStyle = '#141414'; g.save(); g.translate(w * .6, h * .5); g.rotate(-.9); for (let i = 0; i < 3; i++) g.fillRect(-60 + i * 95, -700, 46, 1400); g.restore();
    g.fillStyle = '#f2e8d8'; g.font = 'bold 74px Glyph'; g.fillText((B.title || 'MOTION').slice(0, 10), 50, 120); g.font = 'bold 34px Glyph'; g.fillText('FILM / 2026', 50, h - 60); }
  else if (kind === 'web') { g.fillStyle = '#ffffff'; g.fillRect(0, 0, w, h); g.fillStyle = '#ececec'; g.fillRect(0, 0, w, 54); ['#ff5f57', '#febc2e', '#28c840'].forEach((cl, i) => { g.fillStyle = cl; g.beginPath(); g.arc(34 + i * 30, 27, 9, 0, 7); g.fill(); });
    g.fillStyle = '#141414'; g.font = '86px Key'; g.fillText(B.title || 'BUILD.', 54, 190); g.fillStyle = '#d61e26'; g.beginPath(); g.arc(w - 150, 160, 70, 0, 7); g.fill();
    g.fillStyle = '#d61e26'; g.fillRect(54, 230, 220, 40); for (let i = 0; i < 3; i++) { g.fillStyle = '#efefef'; g.fillRect(54 + i * 270, 330, 240, 250); g.fillStyle = '#cfcfcf'; g.fillRect(74 + i * 270, 520, 150, 16); } }
  else if (kind === 'chart') { g.fillStyle = '#121212'; g.fillRect(0, 0, w, h); g.strokeStyle = '#2a2a2a'; g.lineWidth = 2; for (let i = 1; i < 6; i++) { g.beginPath(); g.moveTo(0, i * h / 6); g.lineTo(w, i * h / 6); g.stroke(); }
    g.strokeStyle = '#e8262e'; g.lineWidth = 7; g.beginPath(); g.moveTo(60, h - 80); g.bezierCurveTo(w * .45, h - 80, w * .5, 90, w - 60, 90); g.stroke(); g.fillStyle = '#fff'; [[60, h - 80], [w * .5, h * .45], [w - 60, 90]].forEach(([a, b]) => { g.beginPath(); g.arc(a, b, 12, 0, 7); g.fill(); }); }
  else if (kind === 'code') { g.fillStyle = '#16120f'; g.fillRect(0, 0, w, h); g.font = '30px Glyph'; const L = ['const film = plan(script);', 'for (const beat of film)', '  stage(beat.world)', '  type(beat.lead, beat.key)', '  prop(beat.prop)', 'render({ fps: 60 })'];
    L.forEach((s, i) => { g.fillStyle = i % 3 === 0 ? '#ff6b5e' : '#f2e8d8'; g.fillText(s, 50, 90 + i * 70); }); }
  else if (kind === 'image' && IMGS[B.src]) { const im = IMGS[B.src], r = Math.min(w / im.width, h / im.height); g.fillStyle = B.cardBg || '#ffffff'; g.fillRect(0, 0, w, h); g.drawImage(im, (w - im.width * r) / 2, (h - im.height * r) / 2, im.width * r, im.height * r); }
  else { g.fillStyle = '#fff'; g.fillRect(0, 0, w, h); }
  return (CARDS[k] = c); }
// perspective by vertical strips: rotY in radians (positive = right edge away)
function drawCard(c, face, x, y, w, rotY, a, depth = 26, B, W) {
  const h = w * face.height / face.width, D = w * 2.2, N = 64, sn = Math.sin(rotY), cs = Math.cos(rotY);
  const proj = u => { const X = u * w; const k = 1 / (1 + X * sn / D); return { x: x + X * cs * k, k }; };
  const hz = horizon(B);
  c.save(); c.globalAlpha = a * .5; c.fillStyle = 'rgba(0,0,0,.6)'; c.filter = `blur(${w * .05}px)`; c.beginPath(); c.ellipse(x, hz + 8, w * .45, w * .05, 0, 0, 7); c.fill(); c.restore();
  // thickness: stacked darker outlines behind
  const L = proj(-.5), R = proj(.5);
  c.save(); c.globalAlpha = a; for (let d = depth; d > 0; d -= 2) { c.fillStyle = d === depth ? 'rgba(0,0,0,.35)' : '#1b1b1b'; const dx = -sn * d * 1.4, dy = d * .35;
    c.beginPath(); c.moveTo(L.x + dx, y - h / 2 * L.k + dy); c.lineTo(R.x + dx, y - h / 2 * R.k + dy); c.lineTo(R.x + dx, y + h / 2 * R.k + dy); c.lineTo(L.x + dx, y + h / 2 * L.k + dy); c.closePath(); c.fill(); }
  for (let i = 0; i < N; i++) { const u0 = i / N - .5, u1 = (i + 1) / N - .5, p0 = proj(u0), p1 = proj(u1), k = (p0.k + p1.k) / 2;
    c.drawImage(face, i * face.width / N, 0, face.width / N + 1, face.height, p0.x, y - h / 2 * k, p1.x - p0.x + .8, h * k); }
  // light sweep / rim
  c.globalCompositeOperation = 'lighter'; const lg = c.createLinearGradient(L.x, 0, R.x, 0); lg.addColorStop(0, 'rgba(255,255,255,.14)'); lg.addColorStop(.35, 'rgba(255,255,255,0)'); c.fillStyle = lg;
  c.beginPath(); c.moveTo(L.x, y - h / 2 * L.k); c.lineTo(R.x, y - h / 2 * R.k); c.lineTo(R.x, y + h / 2 * R.k); c.lineTo(L.x, y + h / 2 * L.k); c.closePath(); c.fill(); c.restore();
}

// ---------- crowd (rows of silhouettes, phone glows, one highlighted person) ----------
function drawCrowd(c, B, W, lt) {
  const rows = V ? 7 : 5, hi = B.prop.hi ?? true, t0h = B.prop.hiAt ?? .9, hp = seg(lt, t0h, t0h + .35);
  for (let r = 0; r < rows; r++) { const s = (V ? 64 : 56) + r * (V ? 24 : 28), yb = (V ? LH * .47 : LH * .34) + r * s * (V ? .62 : .6), n = Math.ceil(LW / (s * 1.15)) + 2, R = rng(31 + r);
    const lum = 118 - r * 14; const hiI = Math.round((LW * .6 - (r % 2) * s * .55) / (s * 1.15) + .5);                     // back rows lighter (haze), front rows dark
    for (let i = 0; i < n; i++) { const sz = s * (.9 + R() * .22), x = (i - .5) * s * 1.15 + (r % 2) * s * .55 + (R() - .5) * s * .35, y = yb + (R() - .5) * s * .25, isHi = hi && r === rows - 2 && i === hiI; if (isHi) API.hiPos = [x, y - sz * .4];
      const tilt = (R() - .5) * .12, phone = !isHi && R() < .42;
      c.save(); c.translate(x, y); c.rotate(tilt);
      const g = c.createLinearGradient(0, -sz * 1.1, 0, sz * 1.3); g.addColorStop(0, `rgb(${lum},${lum},${lum + 4})`); g.addColorStop(1, `rgb(${lum * .25 | 0},${lum * .25 | 0},${lum * .27 | 0})`);
      const red = isHi ? hp : 0; c.fillStyle = red > 0 ? `rgb(${lerp(lum, 232, red) | 0},${lerp(lum, 30, red) | 0},${lerp(lum, 38, red) | 0})` : g;
      if (red > 0) { c.shadowColor = '#ff2a2a'; c.shadowBlur = 60 * red; }
      const pth = new Path2D(); pth.ellipse(0, -sz * .5, sz * .3, sz * .36, 0, 0, 7);
      pth.moveTo(-sz * .66, sz * 1.4); pth.bezierCurveTo(-sz * .7, sz * .05, -sz * .42, -sz * .12, -sz * .12, -sz * .16); pth.lineTo(sz * .12, -sz * .16); pth.bezierCurveTo(sz * .42, -sz * .12, sz * .7, sz * .05, sz * .66, sz * 1.4); pth.closePath();
      c.fill(pth); c.shadowBlur = 0;
      c.save(); c.clip(pth); c.globalCompositeOperation = 'lighter'; const rim = c.createLinearGradient(0, -sz * .9, 0, -sz * .3); rim.addColorStop(0, `rgba(${W.light},${.25 + red * .3})`); rim.addColorStop(1, 'rgba(0,0,0,0)'); c.fillStyle = rim; c.fillRect(-sz, -sz, sz * 2, sz); c.restore();
      if (phone) { const fl = .65 + .35 * Math.sin(lt * 3 + i * 1.7 + r); c.globalAlpha = fl; c.fillStyle = '#fff'; c.shadowColor = '#fff'; c.shadowBlur = 26; c.rotate((R() - .5) * .6); c.beginPath(); c.roundRect(-sz * .09, sz * .12, sz * .18, sz * .3, 4); c.fill();
        c.globalCompositeOperation = 'lighter'; c.globalAlpha = .07 * fl; c.beginPath(); c.arc(0, -sz * .3, sz * .26, 0, 7); c.fill(); }
      c.restore(); } }
  const fg = c.createLinearGradient(0, LH * .72, 0, LH); fg.addColorStop(0, 'rgba(0,0,0,0)'); fg.addColorStop(1, 'rgba(0,0,0,.55)'); c.fillStyle = fg; c.fillRect(-40, LH * .72, LW + 80, LH * .3);
}
// spotlight cone onto the floor (lamp at the top), with dust
function drawSpot(c, B, W, lt, cx) {
  const hz = horizon(B), top = B.spotTop ?? (V ? LH * .355 : LH * .06), wTop = LW * (V ? .07 : .05), wBot = LW * (V ? .46 : .26), on = seg(lt, B.spotAt ?? .05, (B.spotAt ?? .05) + .25);
  c.save(); c.globalCompositeOperation = 'lighter'; c.globalAlpha = on * (.9 + .1 * Math.sin(lt * 31) * (on < 1 ? 1 : 0));
  const g = c.createLinearGradient(0, top, 0, hz); g.addColorStop(0, `rgba(${W.light},.55)`); g.addColorStop(1, `rgba(${W.light},.12)`); c.fillStyle = g;
  c.beginPath(); c.moveTo(cx - wTop, top); c.lineTo(cx + wTop, top); c.lineTo(cx + wBot, hz); c.lineTo(cx - wBot, hz); c.closePath(); c.fill();
  const pg = c.createRadialGradient(cx, hz, 5, cx, hz, wBot * 1.1); pg.addColorStop(0, `rgba(${W.light},.55)`); pg.addColorStop(1, `rgba(${W.light},0)`); c.fillStyle = pg; c.save(); c.translate(cx, hz); c.scale(1, .18); c.beginPath(); c.arc(0, 0, wBot * 1.1, 0, 7); c.fill(); c.restore();
  c.fillStyle = '#fff'; c.shadowColor = `rgb(${W.light})`; c.shadowBlur = 40; c.beginPath(); c.roundRect(cx - wTop * 1.1, top - 26, wTop * 2.2, 30, 15); c.fill(); c.shadowBlur = 0;
  const R = rng(77); for (let i = 0; i < 40; i++) { const u = R(), v = (R() + lt * .03 * (R() + .2)) % 1, yy = lerp(top, hz, v), half = lerp(wTop, wBot, v); c.globalAlpha = on * .5 * R(); c.beginPath(); c.arc(cx + (u - .5) * 2 * half * .8, yy, 1.5 + R() * 2, 0, 7); c.fill(); }
  c.restore();
}
function drawLoner(c, B, W, lt, cx) { const hz = horizon(B), s = V ? 120 : 80; c.save(); c.translate(cx, hz - s * .2); c.fillStyle = '#0b0b0b';
  c.beginPath(); c.arc(0, -s * 1.15, s * .42, 0, 7); c.fill(); c.beginPath(); c.moveTo(-s * .8, 0); c.quadraticCurveTo(-s * .75, -s * .7, 0, -s * .72); c.quadraticCurveTo(s * .75, -s * .7, s * .8, 0); c.fill();
  c.fillStyle = '#1a1a1a'; c.fillRect(-s * .9, -s * .1, s * 1.8, s * .14); c.fillStyle = '#222'; c.beginPath(); c.moveTo(-s * .55, -s * .1); c.lineTo(-s * .45, -s * .75); c.lineTo(s * .45, -s * .75); c.lineTo(s * .55, -s * .1); c.fill();
  c.globalCompositeOperation = 'lighter'; c.fillStyle = `rgba(${W.light},.6)`; c.shadowColor = `rgb(${W.light})`; c.shadowBlur = 30; c.beginPath(); c.arc(0, -s * .45, s * .07, 0, 7); c.fill(); c.restore(); }

// ---------- type ----------
let TA = 1; // text alpha multiplier (fades the whole text block, e.g. before a camera push)
const TB = []; // text boxes drawn this frame (for checks)
function fitFont(c, text, fam, size, maxW, ls = 0) { c.font = `${size}px ${fam}`; c.letterSpacing = ls + 'px'; const w = c.measureText(text).width; return w > maxW ? size * maxW / w : size; }
// lead-in: words appear one by one with a soft blur rise
function lead(c, words, x, y, size, lt, times, W, align) {
  c.save(); c.textBaseline = 'alphabetic'; c.font = `${size}px Lead`; c.letterSpacing = '0px'; const sp = c.measureText(' ').width;
  const ws = words.map(w => c.measureText(w).width), total = ws.reduce((a, b) => a + b, 0) + sp * (words.length - 1);
  let cx = align === 'center' ? x - total / 2 : x;
  words.forEach((w, i) => { const p = seg(lt, times[i], times[i] + .28), e = out3(p); if (p > 0) {
    c.globalAlpha = e * .95 * TA; c.filter = p < 1 ? `blur(${(1 - e) * 8}px)` : 'none'; c.fillStyle = W.lead; c.fillText(w, cx, y + (1 - e) * 16); c.filter = 'none'; }
    cx += ws[i] + sp; });
  if (lt >= times[0]) TB.push([align === 'center' ? x - total / 2 : x, y - size * .8, total, size]);
  c.restore(); return { w: total };
}
const KEYS = {};
function keyArt(text, size, ink, fam = 'Key', cut = true) { const k = text + size + ink + fam + cut; if (KEYS[k]) return KEYS[k];
  const m = mk(10, 10).getContext('2d'); m.font = `${size}px ${fam}`; const tw = m.measureText(text).width, pad = size * .5;
  const c = mk(tw + pad * 2, size * 1.5 + pad), g = c.getContext('2d'); g.font = `${size}px ${fam}`; g.textBaseline = 'alphabetic'; g.fillStyle = ink; g.fillText(text, pad, size * 1.08 + pad / 2);
  if (cut) { // the sliced / cracked look: thin cuts through the letters, one half nudged
    g.globalCompositeOperation = 'destination-out'; const R = rng(text.length * 31 + size | 0); g.lineWidth = Math.max(2, size * .028);
    for (let i = 0; i < Math.ceil(text.length * .7); i++) { const x0 = pad + R() * tw, y0 = pad / 2 + size * (.2 + R() * .9); g.beginPath(); g.moveTo(x0 - size * .35, y0 + size * .28); g.lineTo(x0 + size * .35, y0 - size * .28); g.stroke(); } }
  const glow = mk(c.width, c.height), gg = glow.getContext('2d'); gg.filter = `blur(${size * .13}px)`; gg.drawImage(c, 0, 0);
  return (KEYS[k] = { c, glow, tw, pad, size }); }
// keyword: glitch-slice entrance, settle, glow. align: 'left' | 'center'. returns box
function keyword(c, text, x, y, size, lt, t0, W, o = {}) {
  const A = keyArt(text, size, o.ink || W.ink, o.fam || 'Key', o.cut !== false), p = lt - t0; if (p < 0) return null;
  const ox = (o.align === 'center' ? x - A.tw / 2 : x) - A.pad, oy = y - size * 1.08 - A.pad / 2;
  const gl = 1 - seg(p, .02, .3), set = outX(seg(p, 0, .45)), sc = lerp(1.08, 1, set), fr = Math.floor(lt * 30);
  c.save(); c.translate(ox + A.c.width / 2, oy + A.c.height / 2); c.scale(sc, sc); c.translate(-A.c.width / 2, -A.c.height / 2);
  const out = o.outAt != null ? seg(lt, o.outAt, o.outAt + .2) : 0; c.globalAlpha = (1 - out) * TA;
  if (!W.paper) { c.save(); c.globalCompositeOperation = 'lighter'; c.globalAlpha = (1 - out) * .5 * set * TA; c.drawImage(A.glow, 0, 0); c.restore(); }
  if (gl > 0) { const n = 9, bh = A.c.height / n; for (let i = 0; i < n; i++) { const dx = (hash(fr, i) - .5) * size * 1.4 * gl * (hash(fr + 3, i) > .4 ? 1 : .1);
      c.globalAlpha = (1 - out) * clamp(.3 + set) * TA; c.drawImage(A.c, 0, i * bh, A.c.width, bh, dx, i * bh, A.c.width, bh); }
    c.globalCompositeOperation = W.paper ? 'multiply' : 'lighter'; c.globalAlpha = .55 * gl * TA; c.filter = 'none';
    c.drawImage(tint(A, '#ff2a2a'), -size * .08 * gl, 0); c.drawImage(tint(A, '#2affea'), size * .08 * gl, 0); }
  else c.drawImage(A.c, 0, 0);
  c.restore();
  const box = [ox + A.pad, y - size * .78, A.tw, size * .82]; if (out < 1) TB.push(box); return box;
}
const TINT = new Map();
function tint(A, col) { const k = A.c; if (!TINT.has(k)) TINT.set(k, {}); const T = TINT.get(k); if (T[col]) return T[col]; const c = mk(A.c.width, A.c.height), g = c.getContext('2d'); g.drawImage(A.c, 0, 0); g.globalCompositeOperation = 'source-in'; g.fillStyle = col; g.fillRect(0, 0, c.width, c.height); return (T[col] = c); }
// strike: a red line cuts the keyword, then the two halves slide apart and fade
function strike(c, box, lt, t0, text, size, W, align, x, y, o = {}) {
  if (!box || lt < t0) return; const p = seg(lt, t0, t0 + .18), sp = io3(seg(lt, t0 + .3, t0 + .75)), [bx, by, bw, bh] = box;
  const x0 = bx - 30, y0 = by + bh * .95, x1 = bx + bw + 30, y1 = by + bh * .05;
  c.save(); c.strokeStyle = o.col || '#ff2a2a'; c.lineWidth = Math.max(4, size * .045); c.shadowColor = o.col || '#ff2a2a'; c.shadowBlur = 16; c.globalAlpha = 1 - sp;
  c.beginPath(); c.moveTo(x0, y0); c.lineTo(lerp(x0, x1, p), lerp(y0, y1, p)); c.stroke(); c.restore();
  return sp;
}
function splitKey(c, text, x, y, size, lt, t0, W, align) { // keyword drawn as two halves split along the strike line
  const A = keyArt(text, size, W.ink), sp = io3(seg(lt, t0 + .3, t0 + .75)); const ox = (align === 'center' ? x - A.tw / 2 : x) - A.pad, oy = y - size * 1.08 - A.pad / 2;
  const cw = A.c.width, ch = A.c.height, d = sp * size * .9;
  [[1, -1], [-1, 1]].forEach(([s1, s2], h) => { c.save(); c.globalAlpha = 1 - sp; c.beginPath();
    if (h === 0) { c.moveTo(ox, oy); c.lineTo(ox + cw, oy); c.lineTo(ox + cw, oy + ch * .2); c.lineTo(ox, oy + ch * .85); } else { c.moveTo(ox, oy + ch * .85); c.lineTo(ox + cw, oy + ch * .2); c.lineTo(ox + cw, oy + ch); c.lineTo(ox, oy + ch); }
    c.closePath(); c.clip(); c.drawImage(A.c, ox + (h ? d : -d), oy + (h ? d * .35 : -d * .35)); c.restore(); });
}
function label(c, text, x, y, size, lt, t0, W, align) { const a = seg(lt, t0, t0 + .3); if (a <= 0) return; c.save(); c.font = `${size}px Label`; c.letterSpacing = (size * .45) + 'px'; c.textAlign = align === 'center' ? 'center' : 'left';
  c.globalAlpha = a * .9 * TA; c.fillStyle = W.lead; c.fillText(text.toUpperCase(), x + (align === 'center' ? size * .22 : 0), y); const w = c.measureText(text.toUpperCase()).width; TB.push([align === 'center' ? x - w / 2 : x, y - size * .75, w, size * .8]); c.restore(); }
// condensed italic keyword (crowd / list scenes), letters decode from random glyphs
function condKey(c, text, x, y, size, lt, t0, col, align) { const p = lt - t0; if (p < 0) return; c.save(); c.font = `${size}px Cond`; c.letterSpacing = '0px'; c.textAlign = align === 'center' ? 'center' : 'left';
  const n = text.length, shown = Math.floor(clamp(p / .35) * n), fr = Math.floor(lt * 30); let s = ''; for (let i = 0; i < n; i++) s += i < shown || text[i] === ' ' ? text[i] : (i < shown + 3 ? CHARS[Math.floor(hash(fr, i) * 10)] : ' ');
  c.fillStyle = col; c.shadowColor = col; c.shadowBlur = size * .3; c.globalAlpha = clamp(p / .1) * TA; c.fillText(s, x, y); const w = c.measureText(text).width; TB.push([align === 'center' ? x - w / 2 : x, y - size * .75, w, size * .8]); c.restore(); }

// ---------- beats ----------
const REG = {}; // custom scenes: STAGE.register(name, (c, lt, B, api) => {...})
let BEATS = [], TOTAL = 0;
function layoutBeat(B, i) {
  B.world = B.world || HOUSE_ORDER[i % HOUSE_ORDER.length]; B.W = WORLDS[B.world] || WORLDS.red;
  B.lead = B.lead || ''; B.leadWords = B.lead ? B.lead.split(/\s+/) : [];
  const step = B.leadStep ?? .14; B.leadTimes = B.leadTimes || B.leadWords.map((_, k) => (B.leadAt ?? .12) + k * step);
  B.keyAt = B.keyAt ?? ((B.leadTimes.length ? B.leadTimes[B.leadTimes.length - 1] + .32 : .15));
  if (B.strike && B.strikeAt == null) B.strikeAt = B.keyAt + .75;
  if (B.labelAt == null) B.labelAt = B.keyAt + .35;
  B.trans = B.trans || (i ? ['whip', 'glitch', 'whip', 'zoom'][i % 4] : 'cut');
}
function drawBeat(c, B, lt) {
  const W = B.W, P = propPos(B), al = V ? 'center' : 'left';
  const cam = 1 + .035 * io3(seg(lt, 0, B.dur)) + (B.push ? 1.2 * in3(seg(lt, B.dur - .5, B.dur)) : 0);
  c.save(); const fx = B.push ? (B.pushX ?? P.x) : LW / 2, fy = B.push ? (B.pushY ?? P.y) : LH / 2; c.translate(fx, fy); c.scale(cam, cam); c.translate(-fx, -fy);
  drawWorld(c, B, W, lt);
  const pr = B.prop || {};
  if (pr.type === 'crowd') drawCrowd(c, B, W, lt);
  if (pr.type === 'spot' || B.spot) drawSpot(c, B, W, lt, pr.x ?? P.x);
  if (pr.type === 'spot' && !pr.custom) drawLoner(c, B, W, lt, pr.x ?? P.x);
  if (pr.type === 'glyph') drawFigure(c, pr.emoji, (pr.x ?? P.x) + (pr.drift || 0) * (lt - B.dur / 2), pr.y ?? P.y, (pr.scale || 1) * P.s, lt, W, { mode: pr.mode, t0: pr.at ?? .05, t1: pr.outAt, cells: pr.cells });
  if (pr.type === 'glyph2') pr.items.forEach(it => drawFigure(c, it.emoji, P.x + it.dx * P.s, P.y + (it.dy || 0) * P.s, (it.scale || .7) * P.s, lt, W, { mode: it.mode, t0: it.at ?? .05, cells: it.cells }));
  if (pr.type === 'solid') drawSolid(c, pr.emoji, pr.x ?? P.x, pr.y ?? P.y, (pr.scale || .8) * P.s, lt, B, W, { t0: pr.at ?? .05 });
  if (pr.type === 'card') { const t0 = pr.at ?? .05, e = out3(seg(lt, t0, t0 + .6)); if (e > 0) drawCard(c, cardFace(pr.kind || 'web', { src: pr.src, title: pr.title, cardBg: pr.bg }), (pr.x ?? P.x) + (1 - e) * LW * .3, pr.y ?? P.y, (pr.scale || .95) * P.s, lerp(1.1, pr.rot ?? .38, e) + Math.sin(lt * 1.2) * .04, e, 26, B, W); }
  if (REG[B.scene]) REG[B.scene](c, lt, B, API);
  if (pr.sparkle !== false && pr.type && pr.type !== 'crowd') sparkle(c, P.x + P.s * .45, P.y - P.s * .42, V ? 20 : 16, lt, seg(lt, .3, .6), W.paper ? W.hi : '#fff');
  c.restore();
  // text block (outside the camera push so type stays crisp and in the safe zone)
  const T = textPos(B); let box = null; TA = B.push ? 1 - seg(lt, B.dur - .55, B.dur - .35) : 1;
  if (B.leadWords.length) lead(c, B.leadWords, T.x, T.leadY, T.leadSize, lt, B.leadTimes, W, al);
  if (B.key) { if (B.cond) condKey(c, B.key, T.x, T.keyY, fitFont(c, B.key, 'Cond', T.keySize * 1.05, T.maxW), lt, B.keyAt, B.condCol || W.ember, al);
    else { const size = fitFont(c, B.key, 'Key', T.keySize, T.maxW); if (B.strike && lt > B.strikeAt + .3) splitKey(c, B.key, T.x, T.keyY, size, lt, B.strikeAt, W, al);
      else box = keyword(c, B.key, T.x, T.keyY, size, lt, B.keyAt, W, { align: al, outAt: B.keyOut });
      if (B.strike) { if (!box) box = [al === 'center' ? T.x - 200 : T.x, T.keyY - size * .78, 400, size * .8]; strike(c, box, lt, B.strikeAt, B.key, size, W, al, T.x, T.keyY); } } }
  if (B.swap && lt >= B.swap.at) { const size = fitFont(c, B.swap.key, 'Key', T.keySize, T.maxW); keyword(c, B.swap.key, T.x, T.keyY, size, lt, B.swap.at, W, { align: al }); }
  if (B.label) label(c, B.label, V ? LW / 2 : T.x, T.labelY, T.labelSize, lt, B.labelAt, W, V ? 'center' : 'left');
  finish(c, B, W, lt + B.start);
}
function textPos(B) { if (B.textPos) return B.textPos;
  return V ? { x: LW / 2, leadY: LH * .205, keyY: LH * .205 + 190, leadSize: 54, keySize: 150, maxW: LW * .84, labelY: horizon(B) + 150, labelSize: 30 }
           : { x: LW * .065, leadY: LH * .40, keyY: LH * .40 + 135, leadSize: 34, keySize: 118, maxW: LW * .5, labelY: horizon(B) + 110, labelSize: 18 }; }

function handle(c, h) { c.save(); const fs = V ? 30 : 22; c.font = `${fs}px Label`; c.letterSpacing = '1px'; c.textAlign = 'center'; c.textBaseline = 'middle'; const w = c.measureText(h).width + fs * 1.6, x = LW - (V ? 50 : 40) - w, y = V ? 70 : 36;
  c.globalAlpha = .9; c.fillStyle = 'rgba(0,0,0,.35)'; c.beginPath(); c.roundRect(x, y, w, fs * 1.8, fs * .9); c.fill(); c.fillStyle = '#fff'; c.fillText(h, x + w / 2, y + fs * .95); c.restore(); }
// ---------- transitions (applied over the first `td` seconds of a beat) ----------
const BUF = [mk(cv.width, cv.height), mk(cv.width, cv.height)];
function renderTo(buf, B, lt) { const g = buf.getContext('2d'); g.setTransform(S, 0, 0, S, 0, 0); g.clearRect(0, 0, LW, LH); g.globalAlpha = 1; drawBeat(g, B, lt); }
function composite(prev, next, B, lt) {
  const td = B.td ?? .32, p = io3(seg(lt, 0, td)), c = ctx, Wd = cv.width, Hd = cv.height; c.setTransform(1, 0, 0, 1, 0, 0);
  renderTo(BUF[0], prev, prev.dur + lt); renderTo(BUF[1], next, lt);
  if (B.trans === 'whip') { const dir = -1;
    for (const [buf, off] of [[BUF[0], dir * p * Wd * 1.15], [BUF[1], (1 - p) * Wd * 1.15 * -dir]]) { c.globalAlpha = 1; c.drawImage(buf, off, 0);
      const sm = Math.sin(p * Math.PI); for (let k = 1; k <= 6; k++) { c.globalAlpha = .16 * sm; c.drawImage(buf, off - dir * k * Wd * .035 * sm, 0); } }
    c.globalAlpha = 1; }
  else if (B.trans === 'glitch') { const src = p < .5 ? BUF[0] : BUF[1], amt = Math.sin(p * Math.PI), n = 14, bh = Hd / n, fr = Math.floor(lt * 60);
    c.drawImage(src, 0, 0); for (let i = 0; i < n; i++) { if (hash(fr, i) < .45) continue; const dx = (hash(fr + 1, i) - .5) * Wd * .25 * amt; c.drawImage(src, 0, i * bh, Wd, bh, dx, i * bh, Wd, bh); }
    c.globalCompositeOperation = 'lighter'; c.globalAlpha = .35 * amt; c.drawImage(src, Wd * .012 * amt, 0); c.globalAlpha = 1; c.globalCompositeOperation = 'source-over'; }
  else if (B.trans === 'zoom') { c.globalAlpha = 1; c.drawImage(BUF[1], 0, 0); const z = 1 + p * 2.5; c.globalAlpha = 1 - p; c.filter = `blur(${p * 14 * S}px)`; c.drawImage(BUF[0], Wd / 2 - Wd * z / 2, Hd / 2 - Hd * z / 2, Wd * z, Hd * z); c.filter = 'none'; c.globalAlpha = 1; }
  else if (B.trans === 'dip') { c.drawImage(p < .5 ? BUF[0] : BUF[1], 0, 0); c.fillStyle = B.dipCol || '#120204'; c.globalAlpha = Math.sin(p * Math.PI); c.fillRect(0, 0, Wd, Hd); c.globalAlpha = 1; }
  else c.drawImage(BUF[1], 0, 0);
}

function draw(t) {
  t = clamp(t, 0, TOTAL - 1e-4); TB.length = 0; let i = BEATS.findIndex(b => t < b.start + b.dur); if (i < 0) i = BEATS.length - 1; const B = BEATS[i], lt = t - B.start;
  ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalAlpha = 1; ctx.filter = 'none';
  if (i > 0 && B.trans !== 'cut' && lt < (B.td ?? .32)) composite(BEATS[i - 1], B, B, lt);
  else { ctx.setTransform(S, 0, 0, S, 0, 0); drawBeat(ctx, B, lt); }
  ctx.setTransform(S, 0, 0, S, 0, 0); if (REG.__overlay) REG.__overlay(ctx, t, API); else if (PLAN.handle) handle(ctx, PLAN.handle);
}
function events() { const E = []; BEATS.forEach((B, i) => {
  if (i && B.trans !== 'cut') E.push({ k: 'trans-' + B.trans, t: B.start });
  B.leadTimes.forEach((tt, k) => k === 0 && E.push({ k: 'lead', t: B.start + tt }));
  if (B.key) E.push({ k: B.cond ? 'decode' : 'key', t: B.start + B.keyAt });
  if (B.strike) E.push({ k: 'strike', t: B.start + B.strikeAt });
  if (B.prop && B.prop.type === 'glyph') E.push({ k: 'assemble', t: B.start + (B.prop.at ?? .05) });
  if (B.prop && (B.prop.type === 'card' || B.prop.type === 'solid')) E.push({ k: 'pop', t: B.start + (B.prop.at ?? .05) });
  if (B.prop && B.prop.type === 'spot') E.push({ k: 'lamp', t: B.start + (B.spotAt ?? .05) });
  if (B.prop && B.prop.type === 'crowd') E.push({ k: 'highlight', t: B.start + (B.prop.hiAt ?? .9) });
  (B.cues || []).forEach(q => E.push({ k: q.k, t: B.start + q.t }));
}); return E.sort((a, b) => a.t - b.t); }

const API = { LW, LH, V, S, WORLDS, clamp, lerp, seg, out3, outX, in3, io3, back, rng, hash, rgba, mk, horizon, propPos, textPos, drawWorld, drawFigure, drawSolid, drawCard, cardFace, drawSpot, drawCrowd, sparkle, lead, keyword, label, condKey, strike, fitFont, finish, TB, IMGS };
window.STAGE = { register: (n, f) => { REG[n] = f; }, API,
  start() { window.__readyP = this._start(); return window.__readyP; },
  async _start() {
    BEATS = PLAN.beats.map((b, i) => ({ ...b })); let s = 0; BEATS.forEach((B, i) => { layoutBeat(B, i); B.start = s; s += B.dur; }); TOTAL = s;
    const fams = ['Key', 'Lead', 'LeadR', 'Label', 'Cond', 'Glyph']; await Promise.all(fams.map(f => document.fonts.load(`40px ${f}`))); await document.fonts.load('40px "Noto Color Emoji"', '🐎'); await document.fonts.ready;
    const srcs = [...new Set(BEATS.map(b => b.prop && b.prop.src).filter(Boolean).concat(PLAN.images || []))];
    await Promise.all(srcs.map(src => new Promise(r => { const im = new Image(); im.onload = () => { IMGS[src] = im; r(); }; im.onerror = r; im.src = src; })));
    if (REG.__boot) await REG.__boot(API, BEATS);
    // warm caches so the first frame of every beat is not slow / different
    BEATS.forEach(B => { if (B.prop && B.prop.emoji) { figure(B.prop.emoji, B.prop.cells || 74); solid(B.prop.emoji); } });
    window.__total = window.__duration = TOTAL; window.__fps = FPS; window.draw = draw; window.__seek = draw; window.__events = events; window.__beats = BEATS; window.__textBoxes = () => TB.slice();
    draw(Q.has('t') ? +Q.get('t') : 0); window.__ready = true;
  } };
window.boot = () => window.__readyP;
})();
