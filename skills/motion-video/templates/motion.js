/* motion.js - a tiny seekable timeline for frame-exact video rendering.
   The page never animates on its own while rendering: render.py calls window.__seek(t) for every frame,
   so every frame is exact and two renders are identical.

   Usage:
     const tl = Motion.timeline({ duration: 8, fps: 30 });
     tl.to('#title', { start: 0.2, dur: 0.5, from: { y: 120, opacity: 0, blur: 12 }, to: { y: 0, opacity: 1, blur: 0 }, ease: 'outBack' });
     tl.to('.word', { start: 1, dur: 0.3, stagger: 0.12, from: { opacity: 0, x: 26 }, to: { opacity: 1, x: 0 } });
     tl.scene('#scene2', 3.0, 6.0);           // visible only from 3.0 s to 6.0 s
     tl.call(t => { ... });                    // any custom drawing (canvas etc.), run every frame
     tl.video('#clip', 2.0, 7.0, 0.5);        // a muted <video> shown 2-7 s, starting 0.5 s into the file
     Motion.ready(tl);                          // exposes __seek / __duration to the renderer
   Measure text (Motion.box, offsetWidth, Motion.fit) only after fonts load: put the whole build inside
     Motion.build(() => { const tl = Motion.timeline(...); ...; return tl; });   // it calls ready() for you

   Props: x, y (px), scale, scaleX, scaleY, rotate (deg), opacity, blur (px), brightness,
          clipL, clipR, clipT, clipB (inset in %, for wipes and reveals), width (px),
          color, bg (CSS colours, blended from -> to).
   Option mblur: n  adds motion blur from the speed of x/y (n = strength, 0.6-1.5 is typical).
   Ease: a name from Motion.ease, a CSS-like [x1,y1,x2,y2] bezier, or a function.
*/
(function () {
  const E = {
    linear: t => t,
    inQuad: t => t * t, outQuad: t => 1 - (1 - t) * (1 - t),
    inCubic: t => t * t * t, outCubic: t => 1 - Math.pow(1 - t, 3),
    inOutCubic: t => t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2,
    outQuart: t => 1 - Math.pow(1 - t, 4), outQuint: t => 1 - Math.pow(1 - t, 5),
    outExpo: t => t === 1 ? 1 : 1 - Math.pow(2, -10 * t),
    inExpo: t => t === 0 ? 0 : Math.pow(2, 10 * t - 10),
    inOutExpo: t => t === 0 ? 0 : t === 1 ? 1 : t < .5 ? Math.pow(2, 20 * t - 10) / 2 : (2 - Math.pow(2, -20 * t + 10)) / 2,
    outBack: t => { const c1 = 1.70158, c3 = c1 + 1; return 1 + c3 * Math.pow(t - 1, 3) + c1 * Math.pow(t - 1, 2); },
    outBackSoft: t => { const c1 = 0.9, c3 = c1 + 1; return 1 + c3 * Math.pow(t - 1, 3) + c1 * Math.pow(t - 1, 2); },
    spring: t => t >= 1 ? 1 : 1 - Math.exp(-6.5 * t) * Math.cos(9 * t),   // settles with one or two small overshoots
  };
  function bezier(x1, y1, x2, y2) {
    const cx = 3 * x1, bx = 3 * (x2 - x1) - cx, ax = 1 - cx - bx, cy = 3 * y1, by = 3 * (y2 - y1) - cy, ay = 1 - cy - by;
    const X = t => ((ax * t + bx) * t + cx) * t, Y = t => ((ay * t + by) * t + cy) * t, dX = t => (3 * ax * t + 2 * bx) * t + cx;
    return x => { let t = x; for (let i = 0; i < 8; i++) { const d = X(t) - x; if (Math.abs(d) < 1e-5) break; const s = dX(t); if (Math.abs(s) < 1e-6) break; t -= d / s; } return Y(Math.min(1, Math.max(0, t))); };
  }
  const ease = e => typeof e === 'function' ? e : Array.isArray(e) ? bezier(...e) : (E[e] || E.outCubic);
  const $ = s => typeof s === 'string' ? document.querySelector(s) : s;
  const $$ = s => typeof s === 'string' ? [...document.querySelectorAll(s)] : (Array.isArray(s) ? s : [s]);
  const DEF = { x: 0, y: 0, scale: 1, scaleX: 1, scaleY: 1, rotate: 0, opacity: 1, blur: 0, brightness: 1, clipL: 0, clipR: 0, clipT: 0, clipB: 0 };
  function parseColor(c) {
    const d = document.createElement('div'); d.style.color = c; document.body.appendChild(d);
    const m = getComputedStyle(d).color.match(/[\d.]+/g).map(Number); document.body.removeChild(d);
    return [m[0], m[1], m[2], m[3] ?? 1];
  }
  const mixC = (a, b, k) => `rgba(${a.map((v, i) => i < 3 ? Math.round(v + (b[i] - v) * k) : (v + (b[i] - v) * k)).join(',')})`;

  function timeline(opts = {}) {
    const tracks = [], scenes = [], calls = [], videos = [];
    const tl = {
      duration: opts.duration || 5, fps: opts.fps || 30,
      to(sel, o) {
        $$(sel).forEach((el, i) => {
          if (!el) throw new Error('motion.js: nothing matches ' + sel);
          const start = (o.start || 0) + (o.stagger || 0) * i;
          const tr = { el, start, dur: Math.max(1e-4, o.dur ?? 0.5), from: { ...(o.from || {}) }, to: { ...(o.to || {}) }, ease: ease(o.ease), mblur: o.mblur || 0 };
          for (const k of ['color', 'bg']) { if (tr.from[k]) tr.from[k] = parseColor(tr.from[k]); if (tr.to[k]) tr.to[k] = parseColor(tr.to[k]); }
          tracks.push(tr);
        });
        return tl;
      },
      scene(sel, a, b) { $$(sel).forEach(el => scenes.push({ el, a, b })); return tl; },
      call(fn) { calls.push(fn); return tl; },
      // play a <video> (muted) from `start` s on the timeline, beginning `offset` s into the clip; shown from start to end
      video(sel, start, end, offset = 0) { $$(sel).forEach(el => { el.muted = true; el.pause(); videos.push({ el, start, end, offset }); scenes.push({ el, a: start, b: end }); }); return tl; },
      seek(t) {
        for (const s of scenes) s.el.style.visibility = (t >= s.a && t < s.b) ? 'visible' : 'hidden';
        const byEl = new Map();
        for (const tr of tracks) { if (!byEl.has(tr.el)) byEl.set(tr.el, []); byEl.get(tr.el).push(tr); }
        for (const [el, list] of byEl) {
          // tracks run in start order; for each prop the latest started track wins,
          // and before the first start the first track's "from" value holds
          const st = {};
          for (const tr of list.slice().sort((p, q) => p.start - q.start)) {
            for (const k of new Set([...Object.keys(tr.from), ...Object.keys(tr.to)])) {
              const a = k in tr.from ? tr.from[k] : (k in st ? st[k].v : DEF[k]);
              const b = k in tr.to ? tr.to[k] : a;
              if (t < tr.start) { if (!(k in st)) st[k] = { v: a, vel: 0 }; continue; }
              const p = Math.min(1, (t - tr.start) / tr.dur), k1 = tr.ease(p);
              let v, vel = 0;
              if (Array.isArray(a)) v = mixC(a, b, k1);
              else { v = a + (b - a) * k1; if (p < 1) { const p2 = Math.min(1, p + 0.01); vel = ((b - a) * (tr.ease(p2) - k1)) / (0.01 * tr.dur); } }
              st[k] = { v, vel, mb: tr.mblur };
            }
          }
          apply(el, st);
        }
        for (const fn of calls) fn(t);
        const waits = [];
        for (const v of videos) {
          const want = Math.max(0, Math.min((v.el.duration || 1e9) - 0.001, t - v.start + v.offset));
          if (Math.abs(v.el.currentTime - want) > 0.0005) waits.push(new Promise(r => { v.el.addEventListener('seeked', r, { once: true }); v.el.currentTime = want; }));
        }
        return Promise.all(waits);
      },
    };
    return tl;
  }
  function apply(el, st) {
    const g = k => k in st ? st[k].v : DEF[k];
    const tf = [];
    if ('x' in st || 'y' in st) tf.push(`translate(${g('x')}px,${g('y')}px)`);
    if ('rotate' in st) tf.push(`rotate(${g('rotate')}deg)`);
    if ('scale' in st) tf.push(`scale(${g('scale')})`);
    if ('scaleX' in st || 'scaleY' in st) tf.push(`scale(${g('scaleX')},${g('scaleY')})`);
    if (tf.length) el.style.transform = tf.join(' ');
    if ('opacity' in st) el.style.opacity = g('opacity');
    let mb = 0;
    for (const k of ['x', 'y']) if (st[k] && st[k].mb) mb = Math.max(mb, Math.abs(st[k].vel) * st[k].mb / 1000);
    const blur = Math.max('blur' in st ? g('blur') : 0, Math.min(mb, 30));
    if ('blur' in st || 'brightness' in st || mb > 0 || el.__mb) {
      const fl = [];
      if (blur > 0.05) fl.push(`blur(${blur.toFixed(2)}px)`);
      if ('brightness' in st) fl.push(`brightness(${g('brightness')})`);
      el.style.filter = fl.join(' ') || 'none'; el.__mb = mb > 0;
    }
    if (['clipL', 'clipR', 'clipT', 'clipB'].some(k => k in st)) el.style.clipPath = `inset(${g('clipT')}% ${g('clipR')}% ${g('clipB')}% ${g('clipL')}%)`;
    if ('width' in st) el.style.width = g('width') + 'px';
    if ('color' in st) el.style.color = g('color');
    if ('bg' in st) el.style.background = g('bg');
  }
  // Split text into word spans so words can enter one by one. Returns the spans in reading order.
  // Child elements (an accent <span>, a <b>) are kept whole and count as one word each.
  function words(sel, cls = 'w') {
    const out = [];
    $$(sel).forEach(el => {
      for (const n of [...el.childNodes]) {
        if (n.nodeType === 1) { if (n.tagName === 'BR') continue; n.classList.add(cls); if (getComputedStyle(n).display === 'inline') n.style.display = 'inline-block'; out.push(n); continue; }
        if (n.nodeType !== 3) continue;
        const frag = document.createDocumentFragment();
        for (const p of n.nodeValue.split(/(\s+)/)) {
          if (!p) continue;
          if (/^\s+$/.test(p)) { frag.append(' '); continue; }
          const s = document.createElement('span'); s.className = cls; s.style.display = 'inline-block'; s.textContent = p; frag.append(s); out.push(s);
        }
        el.replaceChild(frag, n);
      }
    });
    return out;
  }
  // Layout box that ignores transforms in flight (uses offset*), relative to an ancestor (default: page).
  function box(el, ancestor) {
    el = $(el); ancestor = ancestor ? $(ancestor) : null; let x = 0, y = 0, n = el;
    while (n && n !== ancestor) { x += n.offsetLeft; y += n.offsetTop; n = n.offsetParent; }
    return { x, y, w: el.offsetWidth, h: el.offsetHeight };
  }
  // Shrink font size until the text fits maxW on one line (call before building the timeline).
  function fit(sel, maxW, minPx = 24) {
    $$(sel).forEach(el => { let fs = parseFloat(getComputedStyle(el).fontSize); el.style.whiteSpace = 'nowrap'; while (el.scrollWidth > maxW && fs > minPx) { fs -= 2; el.style.fontSize = fs + 'px'; } });
  }
  async function ready(tl) {
    if (document.fonts) await document.fonts.ready;
    await Promise.all([...document.images].map(i => i.complete ? 0 : new Promise(r => { i.onload = i.onerror = r; })));
    await Promise.all([...document.querySelectorAll('video')].map(v => v.readyState >= 2 ? 0 : new Promise(r => { v.addEventListener('loadeddata', r, { once: true }); v.load(); })));
    window.__duration = tl.duration; window.__fps = tl.fps;
    window.__seek = t => tl.seek(t);
    await tl.seek(0);
    window.__ready = true;
    // opened in a normal browser (no ?render): loop the animation in real time as a preview
    if (!/render/.test(location.search)) {
      const t0 = performance.now();
      const loop = () => { tl.seek(((performance.now() - t0) / 1000) % tl.duration); requestAnimationFrame(loop); };
      requestAnimationFrame(loop);
    }
  }
  // Build after fonts and images have loaded, so every measurement uses the real fonts:
  //   Motion.build(() => { const tl = Motion.timeline({...}); ...; return tl; });
  async function build(fn) {
    if (document.fonts) await document.fonts.ready;
    await Promise.all([...document.images].map(i => i.complete ? 0 : new Promise(r => { i.onload = i.onerror = r; })));
    const tl = await fn(); await ready(tl); return tl;
  }
  window.Motion = { timeline, ease: E, bezier, words, box, fit, ready, build };
})();
