// engine.js : paper, light, type and real refracting glass on a 2D canvas. By @letsdecode.shivam
const W = 1440, H = 2560, FPS = 60;
const INK = '#17181c', RED = '#e2210f', ORANGE = '#ff7a00', GREEN = '#009a58', GREY = '#a59d8e';
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const seg = (t, a, b) => clamp((t - a) / (b - a));
const lerp = (a, b, p) => a + (b - a) * p;
const easeOut = p => 1 - (1 - p) ** 4;
const easeInOut = p => (p < 0.5 ? 8 * p ** 4 : 1 - (-2 * p + 2) ** 4 / 2);
const mk = (w, h) => Object.assign(document.createElement('canvas'), { width: w, height: h });
let seed = 7;
const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
// ---------- paper and window light ----------
let PAPER, LIGHT;
function makePaper() { PAPER = mk(W, H); const c = PAPER.getContext('2d'), im = c.createImageData(W, H), d = im.data;
  for (let i = 0; i < d.length; i += 4) { const n = (rnd() - 0.5) * 9; d[i] = 249 + n; d[i + 1] = 244 + n;
    d[i + 2] = 233 + n; d[i + 3] = 255; } c.putImageData(im, 0, 0); LIGHT = mk(W, H); const l = LIGHT.getContext('2d');
  l.fillStyle = '#e3dedd'; l.fillRect(0, 0, W, H); l.filter = 'blur(44px)'; l.fillStyle = '#fffdf6';
  for (let i = 0; i < 3; i++) for (let j = -1; j < 6; j++) { const x = 60 + i * 440, y = j * 540 - i * 70;
      l.beginPath(); l.moveTo(x, y); l.lineTo(x + 390, y - 62); l.lineTo(x + 390, y + 428); l.lineTo(x, y + 490);
      l.fill(); } }
function light(c) { c.save(); c.setTransform(1, 0, 0, 1, 0, 0); c.globalCompositeOperation = 'multiply';
  c.drawImage(LIGHT, 0, 0); c.restore(); }
// ---------- type ----------
const FONT = { big: 'Anton', bold: '800 1px "Inter Variable"', thin: '300 1px "Inter Variable"',
  serif: 'italic 1px "Instrument Serif"', mono: '700 1px "Space Mono"' };
const TRACK = { big: 0, bold: -0.045, thin: -0.05, serif: -0.02, mono: 0.02 };
function setFont(c, f, s) { c.font = f === 'big' ? s + 'px Anton' : FONT[f].replace('1px', s + 'px');
  c.letterSpacing = (TRACK[f] * s).toFixed(1) + 'px'; c.textBaseline = 'alphabetic'; }
function width(c, x, f, s) { c.save(); setFont(c, f, s); const w = c.measureText(x).width; c.restore(); return w; }
function fit(c, x, f, maxW, maxS) { return Math.min(maxS, (maxS * maxW) / width(c, x, f, maxS)); }
function text(c, x, X, Y, f, s, col = INK, o = {}) { c.save(); setFont(c, f, s); c.textAlign = o.align || 'left';
  c.fillStyle = col; c.globalAlpha *= o.a ?? 1; if (o.blur > 0.4) c.filter = `blur(${o.blur.toFixed(1)}px)`;
  c.fillText(x, X, Y); c.restore(); }
// a word rises in, slightly blurred, exactly when the voice says it
function word(c, x, X, Y, f, s, col, t, t0, o = {}) { const p = seg(t, t0 - 0.06, t0 + 0.24), e = easeOut(p);
  if (p > 0) text(c, x, X, Y + (1 - e) * s * 0.28, f, s, col, { ...o, a: seg(p, 0, 0.55), blur: (1 - e) * s * 0.09 }); }
// the key word punches in from large to normal
function punch(c, x, X, Y, f, s, col, t, t0, o = {}) { const p = seg(t, t0 - 0.05, t0 + 0.16),
    k = lerp(1.7, 1, easeOut(p)); if (p <= 0) return; const w = width(c, x, f, s); c.save();
  c.translate(o.align === 'center' ? X : X + w / 2, Y - s * 0.42); c.scale(k, k);
  text(c, x, 0, s * 0.42, f, s, col, { align: 'center', a: seg(p, 0, 0.4), blur: (1 - easeOut(p)) * 20 }); c.restore();
}
// letters lose their grip and tilt after t1
function sag(c, x, X, Y, f, s, col, t, t1) { const n = x.length; for (let i = 0; i < n; i++) {
    const q = seg(t, t1 + i * 0.03, t1 + i * 0.03 + 0.55) ** 2, w = width(c, x[i], f, s),
      px = X + width(c, x.slice(0, i + 1), f, s) - w; c.save();
    c.translate(px + w / 2 + q * (i - n / 2) * 10, Y + q * (12 + 14 * (i % 3))); c.rotate(q * 0.07 * (i % 2 ? 1 : -1));
    text(c, x[i], 0, 0, f, s, col, { align: 'center' }); c.restore(); } }
function strike(c, x0, x1, y, t, t0) { const p = easeInOut(seg(t, t0, t0 + 0.22)); if (p <= 0) return; c.save();
  c.strokeStyle = RED; c.lineWidth = 26; c.lineCap = 'round'; c.beginPath(); c.moveTo(x0, y + 22);
  c.lineTo(lerp(x0, x1, p), lerp(y + 22, y - 22, p)); c.stroke(); c.restore(); }
function handle(c, name) { const w = width(c, name, 'bold', 44) / 2 + 34;
  text(c, name, 720, 318, 'bold', 44, INK, { align: 'center' }); c.save(); c.strokeStyle = GREY; c.lineWidth = 3;
  for (const s of [-1, 1]) { c.beginPath(); c.moveTo(720 + s * w, 304); c.lineTo(720 + s * (w + 150), 304); c.stroke();
  } c.restore(); }
const shake = (t, t0, a) => { const d = t - t0; return d < 0 || d > 0.45 ? [0, 0]
    : [Math.sin(d * 92) * a * Math.exp(-d * 9), Math.cos(d * 77) * a * Math.exp(-d * 9)]; };
// .95 keeps every word inside the part that tall phones show
function camera(c, zoom = 1, dx = 0, dy = 0) { c.translate(W / 2 + dx, H / 2 + dy); c.scale(zoom * 0.95, zoom * 0.95);
  c.translate(-W / 2, -H / 2); }
// ---------- glass ----------
// distance from every inside pixel to the edge of the shape (exact, Felzenszwalb)
function distance(A, w, h) { const INF = 1e9, f = new Float64Array(Math.max(w, h)), d = new Float32Array(w * h),
    v = new Int32Array(f.length), z = new Float64Array(f.length + 1); const pass = (n, get, put) => { let k = 0;
    for (let i = 0; i < n; i++) f[i] = get(i); v[0] = 0; z[0] = -INF; z[1] = INF; for (let q = 1; q < n; q++) { let s;
      do { const r = v[k]; s = (f[q] + q * q - f[r] - r * r) / (2 * q - 2 * r); } while (s <= z[k] && --k > -1); k++;
      v[k] = q; z[k] = s; z[k + 1] = INF; } for (let q = 0, j = 0; q < n; q++) { while (z[j + 1] < q) j++;
      put(q, (q - v[j]) ** 2 + f[v[j]]); } }; for (let i = 0; i < w * h; i++) d[i] = A[i * 4 + 3] > 127 ? 1e7 : 0;
  for (let x = 0; x < w; x++) pass(h, i => d[i * w + x], (i, q) => (d[i * w + x] = q)); for (let y = 0; y < h; y++)
    pass(w, i => d[y * w + i], (i, q) => (d[y * w + i] = q)); return d.map(Math.sqrt); }
function blurMap(a, w, h, r) { const b = new Float32Array(a.length), run = (n, at, put) => {
      const g = i => at(i < 0 ? 0 : i >= n ? n - 1 : i); let s = 0; for (let k = -r; k <= r; k++) s += g(k);
      for (let i = 0; i < n; i++) { put(i, s / (2 * r + 1)); s += g(i + r + 1) - g(i - r); } };
  for (let y = 0; y < h; y++) run(w, i => a[y * w + i], (i, v) => (b[y * w + i] = v)); for (let x = 0; x < w; x++) run(
      h, i => b[i * w + x], (i, v) => (a[i * w + x] = v)); return a; }
// Turn any drawn shape into glass. paint(ctx, w, h) draws the shape in solid black, centred.
// bevel = width of the rounded edge, thick = height of the glass. For a dome use bevel = radius.
function makeGlass(w, h, paint, { bevel = 40, thick = 90, gap = 5 } = {}) { const m = 110; w += 2 * m; h += 2 * m;
  const k = mk(w, h), kc = k.getContext('2d'); kc.translate(m, m); paint(kc, w - 2 * m, h - 2 * m);
  const D = distance(kc.getImageData(0, 0, w, h).data, w, h), n = w * h, Z = new Float32Array(n);
  for (let i = 0; i < n; i++) { const q = 1 - Math.min(1, D[i] / bevel); Z[i] = D[i] ? thick * Math.sqrt(1 - q * q) : 0;
  } const e = (2 + thick / 60) | 0, S = blurMap(blurMap(Z.slice(), w, h, e), w, h, e); const dx = new Float32Array(n),
    dy = new Float32Array(n), T = new Float32Array(n).fill(1), R = new Float32Array(n), L = new Float32Array(n).fill(1);
  const add = (x, y, v) => { x |= 0; y |= 0; if (x >= 0 && y >= 0 && x < w && y < h) L[y * w + x] += v; };
  // bend a ray (x, y, -z) that enters the glass through normal (a, b, c) and leaves through the flat bottom
  const bend = (lx, ly, lz, a, b, c, z) => { const e = 1 / 1.5, ci = -(lx * a + ly * b + lz * c),
      g = e * ci - Math.sqrt(1 - e * e * (1 - ci * ci)); const x = e * lx + g * a, y = e * ly + g * b,
      q = e * lz + g * c, ax = 1.5 * x, ay = 1.5 * y, o = 1 - ax * ax - ay * ay; const f = z / -q,
      r = o > 0.02 ? gap / Math.sqrt(o) : 0; return [x * f + ax * r, y * f + ay * r, o > 0.02]; };
  const box = (v, a, b, s) => clamp((v - a) / s) * clamp((b - v) / s); for (let y = 1; y < h - 1; y++)
    for (let x = 1; x < w - 1; x++) { const i = y * w + x; if (!D[i]) continue; let a = (S[i - 1] - S[i + 1]) / 2,
        b = (S[i - w] - S[i + w]) / 2; const l = Math.hypot(a, b, 1), c = 1 / l; a /= l; b /= l;
      const [ex, ey, ok] = bend(0, 0, -1, a, b, c, Z[i]); dx[i] = ex; dy[i] = ey;
      T[i] = (ok ? 0.97 : 0.22) * clamp(c * 2, 0.4, 1);
      // reflection of a studio: a window with four panes top left, a strip light on the right, a soft sky
      const rx = 2 * c * a, ry = 2 * c * b, rz = 2 * c * c - 1, u = rx / Math.max(0.05, rz),
        v = ry / Math.max(0.05, rz); let E = 0.3 + 0.5 * clamp(-ry) + 0.25 * clamp(rx); for (const pu of [-0.95, -0.55])
        for (const pv of [-1.0, -0.58]) E += 16 * box(u, pu, pu + 0.34, 0.06) * box(v, pv, pv + 0.36, 0.06);
      E += 5 * box(u, 0.9, 1.5, 0.15) * box(v, -1.2, 1.0, 0.3) + 1.6 * clamp(0.25 - rz);
      const F = 0.04 + 0.96 * (1 - c) ** 5; R[i] = 1 - Math.exp(-F * E * 1.5) + (ok ? 0 : 0.1);
      // light from the window: taken away where it would have landed, put back where the glass sends it
      const s = Z[i] + gap; add(x + s * 0.62, y + s * 0.72, -1); const q = Math.hypot(0.62, 0.72, 1),
        [kx, ky, go] = bend(0.62 / q, 0.72 / q, -1 / q, a, b, c, Z[i]); if (go) add(x + kx, y + ky, 0.9); }
  const soft = (6 + thick / 16) | 0; blurMap(blurMap(L, w, h, soft), w, h, soft); for (let i = 0; i < n; i++) {
    const v = L[i]; L[i] = v < 1 ? lerp(0.62, 1, clamp(v)) : 1 + Math.min(0.28, (v - 1) * 0.3); }
  return { w, h, dx, dy, T, R, L }; }
// Lay the glass over whatever is already on the canvas. Draw flat things first, glass last.
function drawGlass(c, g, X, Y, { s = 1, r = 0, a = 1 } = {}) { const M = c.getTransform(), cx = M.a * X + M.c * Y + M.e,
    cy = M.b * X + M.d * Y + M.f, k = Math.hypot(M.a, M.b) * s, an = Math.atan2(M.b, M.a) + r; const co = Math.cos(an),
    si = Math.sin(an), ew = ((Math.abs(co) * g.w + Math.abs(si) * g.h) / 2) * k,
    eh = ((Math.abs(si) * g.w + Math.abs(co) * g.h) / 2) * k; const x0 = Math.max(0, (cx - ew) | 0),
    x1 = Math.min(W, Math.ceil(cx + ew)), y0 = Math.max(0, (cy - eh) | 0), y1 = Math.min(H, Math.ceil(cy + eh));
  if (x1 - x0 < 2 || y1 - y0 < 2) return; const P = Math.ceil(150 * k), sx = Math.max(0, x0 - P),
    sy = Math.max(0, y0 - P), sw = Math.min(W, x1 + P) - sx, sh = Math.min(H, y1 + P) - sy;
  const I = c.getImageData(sx, sy, sw, sh), A = I.data, out = c.createImageData(x1 - x0, y1 - y0), O = out.data;
  const at = (x, y, f) => {
    // from a screen pixel to the glass map
    const u = ((x - cx) * co + (y - cy) * si) / k + g.w / 2 - 0.5,
      v = (-(x - cx) * si + (y - cy) * co) / k + g.h / 2 - 0.5; if (u >= 0 && v >= 0 && u < g.w - 1 && v < g.h - 1) {
      const i = (v | 0) * g.w + (u | 0), p = u % 1, q = v % 1; f(i, (1 - p) * (1 - q), p * (1 - q), (1 - p) * q, p * q);
      return true; } }; const mix = (m, i, a, b, c, d) => m[i] * a + m[i + 1] * b + m[i + g.w] * c + m[i + g.w + 1] * d;
  for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) at(x, y, (i, ...w4) => {
        const l = 1 + (mix(g.L, i, ...w4) - 1) * a, p = ((y - sy) * sw + x - sx) * 4; A[p] *= l; A[p + 1] *= l;
        A[p + 2] *= l; }); const look = (x, y, ch) => { x = clamp(x, 0, sw - 2); y = clamp(y, 0, sh - 2);
    const i = ((y | 0) * sw + (x | 0)) * 4 + ch, p = x % 1, q = y % 1;
    return (A[i] * (1 - p) + A[i + 4] * p) * (1 - q) + (A[i + sw * 4] * (1 - p) + A[i + sw * 4 + 4] * p) * q; };
  for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) { const o = ((y - y0) * (x1 - x0) + x - x0) * 4,
        p = ((y - sy) * sw + x - sx) * 4; O[o] = A[p]; O[o + 1] = A[p + 1]; O[o + 2] = A[p + 2]; O[o + 3] = 255;
      at(x, y, (i, ...w4) => { const ex = mix(g.dx, i, ...w4) * k, ey = mix(g.dy, i, ...w4) * k, t = mix(g.T, i, ...w4),
          rf = mix(g.R, i, ...w4); if (t === 1 && !rf) return; const bx = ex * co - ey * si, by = ex * si + ey * co;
        for (let ch = 0; ch < 3; ch++) { const e = 1.035 - ch * 0.035,
            v = look(x - sx + bx * e, y - sy + by * e, ch) * t, z = 255 - (255 - v) * (1 - rf);
          O[o + ch] += (z - O[o + ch]) * a; } }); } c.putImageData(out, x0, y0); }
// break a glass shape into pieces that fly away
function makeShards(w, h, paint, n = 26, o = {}) { const k = mk(w, h), kc = k.getContext('2d'); paint(kc, w, h);
  const A = kc.getImageData(0, 0, w, h).data;
  const P = Array.from({ length: n }, () => ({ x: rnd() * w, y: rnd() * h, x0: w, x1: 0, y0: h, y1: 0, c: 0 })),
    id = new Uint8Array(w * h); for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const i = y * w + x;
      if (A[i * 4 + 3] < 128) continue; let b = 0, bd = 1e9, b2 = 1e9; for (let j = 0; j < n; j++) {
        const q = Math.hypot(P[j].x - x, P[j].y - y); if (q < bd) { b2 = bd; bd = q; b = j; } else if (q < b2) b2 = q; }
      if (b2 - bd < 3) continue; id[i] = b + 1; const p = P[b]; p.c++; p.x0 = Math.min(p.x0, x);
      p.x1 = Math.max(p.x1, x); p.y0 = Math.min(p.y0, y); p.y1 = Math.max(p.y1, y); }
  return P.map((p, j) => ({ ...p, j })).filter(p => p.c > 900).map(p => { const pw = p.x1 - p.x0 + 1,
        ph = p.y1 - p.y0 + 1, X = (p.x0 + p.x1) / 2 - w / 2, Y = (p.y0 + p.y1) / 2 - h / 2; const g = makeGlass(pw, ph,
        q => { const m = q.createImageData(pw, ph); for (let y = 0; y < ph; y++) for (let x = 0; x < pw; x++)
              if (id[(y + p.y0) * w + x + p.x0] === p.j + 1) m.data[(y * pw + x) * 4 + 3] = 255; const s = mk(pw, ph);
          s.getContext('2d').putImageData(m, 0, 0); q.drawImage(s, 0, 0); }, { bevel: 14, thick: 70, ...o });
      return { g, X, Y, vx: X * (2 + rnd() * 2), vy: Y * (1.5 + rnd() * 2) - 500 * rnd(), spin: (rnd() - 0.5) * 9 }; });
}
function drawShards(c, S, X, Y, dt, s = 1) { for (const p of S)
    drawGlass(c, p.g, X + (p.X + p.vx * dt) * s, Y + (p.Y + p.vy * dt + 2600 * dt * dt) * s, { s: s * (1 + dt * 0.5),
      r: p.spin * dt }); }
// shapes
const roundBox = r => (c, w, h) => { c.beginPath(); c.roundRect(0, 0, w, h, r); c.fill(); };
const disc = (c, w, h) => { c.beginPath(); c.arc(w / 2, h / 2, w / 2, 0, 7); c.fill(); };
const letters = str => (c, w, h) => { const s = fit(c, str, 'big', w, h * 1.16);
  text(c, str, w / 2, h / 2 + s * 0.43, 'big', s, '#000', { align: 'center' }); };
// ---------- frame loop: 5 samples a frame give motion blur ----------
let CV, CX;
const BLUR = 5;
async function boot() { CV = document.getElementById('c');
  CX = CV.getContext('2d', { alpha: false, willReadFrequently: true });
  window.T = await (await fetch('words.json')).json(); await Promise.all(['40px Anton',...Object.values(FONT).slice(1)
        .map(f => f.replace('1px', '40px'))].map(f => document.fonts.load(f, 'Aa@'))); makePaper(); await setup();
  window.READY = 1; }
function paint(t) { CX.setTransform(1, 0, 0, 1, 0, 0); CX.globalAlpha = 1; CX.filter = 'none';
  CX.drawImage(PAPER, 0, 0); scene(CX, t); }
window.draw = f => { const t = f / FPS, n = (window.FAST || []).some(([a, b]) => t >= a && t < b) ? BLUR : 1;
  if (n === 1) return paint(t); const acc = mk(W, H), a = acc.getContext('2d'); for (let i = 0; i < n; i++) {
    paint(t + ((i / n - 0.5) * 1.1) / FPS); a.globalAlpha = 1 / (i + 1); a.drawImage(CV, 0, 0); }
  CX.setTransform(1, 0, 0, 1, 0, 0); CX.globalAlpha = 1; CX.drawImage(acc, 0, 0); };
window.onload = boot;
