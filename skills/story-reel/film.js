// film.js : the STORY reel, six scenes. at(n) = the second when word n is spoken (see words.json).
const NAME = '@yourhandle';
const at = n => T[n].t;
let lens, tile, fx, shards, body, eye, pill;
const cameraBody = (c, w, h) => { c.beginPath(); c.roundRect(0, h * 0.16, w, h * 0.84, 90);
  c.roundRect(w * 0.33, 0, w * 0.34, h * 0.3, 40); c.fill(); };
async function setup() { lens = makeGlass(880, 880, disc, { bevel: 440, thick: 330 });
  tile = makeGlass(820, 250, roundBox(64), { bevel: 34, thick: 90 });
  pill = makeGlass(930, 170, roundBox(85), { bevel: 30, thick: 80 });
  body = makeGlass(900, 600, cameraBody, { bevel: 60, thick: 120 });
  eye = makeGlass(400, 400, disc, { bevel: 200, thick: 170 });
  fx = makeGlass(860, 760, letters('FX'), { bevel: 26, thick: 110 }); shards = makeShards(860, 760, letters('FX'));
  // scene starts, a little before their first word
  S = [0, at(9) - 0.12, at(13) - 0.12, at(16) - 0.12, at(26) - 0.14, at(47) - 0.12]; window.END = at(52) + 1.9;
  // frames with motion blur
  window.FAST = [[0, 0.5],...S.slice(1).map(s => [s - 0.05, s + 0.4]), [at(24), at(24) + 0.6],
    ...[30, 34, 41].map(n => [at(n) - 0.2, at(n)])];
  // [second, sound, loudness]
  window.SFX = [[0.1, 'whoosh', 0.2], [0.45, 'glass', 0.22], [at(4), 'thud', 0.5], [at(8), 'pop', 0.2],
    ...S.slice(1).map(s => [s, 'whoosh', 0.22]), [at(12), 'tick', 0.4], [at(12) + 0.25, 'thud', 0.35],
    [at(15), 'glass', 0.4], [at(15), 'thud', 0.4], [at(24), 'shatter', 0.6], [at(24), 'thud', 0.5],
    ...[30, 34, 41].flatMap(n => [[at(n), 'glass', 0.4], [at(n), 'thud', 0.4]]), [at(44), 'thud', 0.4],
    [at(51), 'pop', 0.25],...[0, 1, 2, 3, 4].map(k => [at(52) + k * 0.08, 'tick', 0.3]), [at(52) + 0.7, 'glass', 0.2]];
}
let S;
const FEED = ['swipe   next   swipe   next', 'next   next   swipe   next', 'swipe   swipe   next   swipe',
  'next   swipe   next   next'];
function hook(c, t) { word(c, 'People', 176, 512, 'bold', 156, INK, t, at(0));
  word(c, 'give', 176 + width(c, 'People ', 'bold', 156), 512, 'thin', 156, INK, t, at(1));
  word(c, 'your', 176, 700, 'thin', 156, INK, t, at(2));
  word(c, 'reel', 176 + width(c, 'your ', 'thin', 156), 700, 'serif', 176, INK, t, at(3)); const k = Math.floor(t * 2),
    up = ((t * 2) % 1) * 78; for (let i = 0; i < 10; i++)
    text(c, FEED[(i + k) % 4], 600, 880 + i * 78 - up, 'bold', 56, GREY, {
      a: clamp(i / 2, 0, 1) * clamp((9 - i) / 2, 0, 1) }); punch(c, '3', 176, 1480, 'big', 720, RED, t, at(4));
  if (t > at(5) - 0.05) sag(c, 'SECONDS', 176, 1850, 'big', 330, RED, t, at(8));
  word(c, 'Then,', 176, 2015, 'thin', 104, INK, t, at(6)); word(c, "they're", 430, 2015, 'thin', 104, INK, t, at(7));
  word(c, 'gone.', 790, 2015, 'serif', 160, RED, t, at(8)); light(c); const p = easeOut(seg(t, 0, 0.7));
  drawGlass(c, lens, lerp(1700, 890, p), lerp(700, 1190, p), { s: lerp(1, 0.78, p) }); }
function problem(c, t) { word(c, "It's", 176, 520, 'thin', 156, INK, t, at(9));
  word(c, 'not', 176 + width(c, "It's ", 'thin', 156), 520, 'bold', 156, INK, t, at(10));
  word(c, 'your', 176, 700, 'serif', 180, INK, t, at(11)); for (let i = 0; i < 8; i++)
    text(c, ['4K   60FPS   F1.8   ISO', 'RAW   LOG   LUT   HDR'][i % 2], 200, 880 + i * 88, 'mono', 62, '#c2b9a9');
  punch(c, 'CAMERA', 176, 1920, 'big', 340, INK, t, at(12)); strike(c, 160, 1090, 1780, t, at(12) + 0.22); light(c);
  const p = easeOut(seg(t, S[1], S[1] + 0.6)); drawGlass(c, body, lerp(1900, 700, p), 1170);
  drawGlass(c, eye, lerp(1900, 700, p), 1215); }
const PAGE = ['A reel is a small promise. You ask', 'one question, and you make someone',
  'care about the answer. New lenses will', 'not do that for you. Nobody stays for',
  'sharp pixels. They stay to find out', '', '', '', '', 'Tell them who it is for. Show them',
  'what is at risk. Then keep your word', 'and give them the answer you', 'promised at the start. That is the part'];
function truth(c, t) { word(c, "It's", 176, 540, 'thin', 170, INK, t, at(13));
  word(c, 'your', 176 + width(c, "It's ", 'thin', 170), 540, 'serif', 205, INK, t, at(14)); PAGE.forEach((l, i) => text(
      c, l, 176, 720 + i * 94 + (1 - easeOut(seg(t, S[2] + i * 0.012, S[2] + 0.4 + i * 0.012))) * 60, 'bold', 52,
      '#7d766a')); punch(c, 'STORY', 720, 1430, 'big', 268, RED, t, at(15), { align: 'center' }); light(c);
  const p = easeInOut(seg(t, S[2] + 0.05, at(15) + 0.08));
  drawGlass(c, lens, lerp(1600, 720, p), lerp(640, 1318, p) - Math.sin(p * 3.14) * 90); }
const WORDS = [['GLOW  BLUR  ZOOM', '#c9beab'], ['GLITCH  SHAKE  FLARE', RED], ['WARP  NEON  SMOKE', GREEN],
  ['SPARKS  LIGHTS  LUT', '#c9beab'], ['GRAIN  SPIN  FLASH', '#f2b200']];
function proof(c, t) { const crack = at(24); word(c, 'When the', 176, 500, 'thin', 140, INK, t, at(16));
  word(c, 'story', 176 + width(c, 'When the ', 'thin', 140), 500, 'bold', 140, INK, t, at(18));
  word(c, 'is', 176, 660, 'thin', 140, INK, t, at(19));
  if (t > at(20) - 0.05) sag(c, 'weak,', 214 + width(c, 'is ', 'thin', 140), 660, 'bold', 140, RED, t, at(20) + 0.15);
  word(c, 'even expensive', 176, 840, 'serif', 172, INK, t, at(21));
  if (t > at(23) - 0.05) sag(c, 'EFFECTS', 176, 1155, 'big', 300, ORANGE, t, crack); WORDS.forEach(([x, col], i) =>
    text(c, x, 176, 1345 + i * 142, 'big', 112, col, { a: 1 - seg(t, crack, crack + 0.18) }));
  word(c, 'fall', 176, 1600, 'serif', 290, RED, t, crack + 0.12);
  word(c, 'apart.', 176, 1850, 'serif', 290, RED, t, at(25)); light(c);
  if (t < crack) drawGlass(c, fx, 640, 1610 + (1 - easeOut(seg(t, S[3], S[3] + 0.6))) * 700);
  else if (t < crack + 1) drawShards(c, shards, 640, 1610, t - crack); }
function plan(c, t) { const up = (1 - easeOut(seg(t, S[4] - 0.05, S[4] + 0.4))) * 2400; c.translate(0, up); c.save();
  c.shadowColor = 'rgba(40,34,26,.3)'; c.shadowBlur = 90; c.shadowOffsetX = 30; c.shadowOffsetY = 46;
  c.fillStyle = '#fffdf8'; c.beginPath(); c.roundRect(120, 386, 1200, 1720, 12); c.fill(); c.restore();
  text(c, 'MY SCRIPT', 176, 456, 'mono', 36, '#857f74'); const rows = [
    [['So', 'start', 'with', 'a'], 26, 'HOOK', RED, 30, ['the first', '3 seconds']],
    [['Give', 'them', 'a'], 31, 'REASON', ORANGE, 34, ['why they', 'stay']],
    [['And', 'end', 'with', 'an'], 37, 'ANSWER', GREEN, 41, ['what they', 'came for']]];
  rows.forEach(([ws, n, key, col, hit, note], i) => { const y = 750 + i * 370; let x = 176; ws.forEach((w, j) => {
      word(c, w, x, y - 146, 'serif', 112, INK, t, at(n + j)); x += width(c, w + ' ', 'serif', 112); });
    if (t > at(hit) - 0.1)
      text(c, key, 588, y + 66, 'big', 152, col, { align: 'center', a: seg(t, at(hit) - 0.1, at(hit)) });
    note.forEach((q, j) => word(c, q, 1040, y - 8 + j * 58, 'bold', 46, '#6b655a', t, at(hit) + 0.2)); });
  word(c, "That's a", 176, 1756, 'thin', 100, INK, t, at(42));
  punch(c, 'SCRIPT', 176, 1998, 'big', 236, RED, t, at(44)); word(c, 'people', 800, 1882, 'serif', 128, INK, t, at(45));
  word(c, 'finish.', 800, 1998, 'serif', 128, INK, t, at(46)); light(c); rows.forEach((r, i) => { const h = at(r[4]),
      q = 1 - seg(t, h - 0.18, h) ** 2; if (t > h - 0.18) drawGlass(c, tile, 588 + 300 * q, 750 + i * 370 - 420 * q, {
        s: 1 + 0.35 * q, r: 0.12 * q, a: seg(t, h - 0.18, h - 0.1) }); }); }
function ask(c, t) { word(c, 'Want my', 176, 520, 'serif', 190, INK, t, at(47));
  punch(c, 'STORY', 176, 900, 'big', 400, RED, t, at(49));
  word(c, 'framework?', 176, 1070, 'bold', 156, INK, t, at(50)); const p = easeOut(seg(t, at(51) - 0.12, at(51) + 0.3)),
    y = 1420 + (1 - p) * 300, n = Math.floor(seg(t, at(52) - 0.05, at(52) + 0.36) * 5 + 0.01); if (p > 0) { c.save();
    c.globalAlpha = p; c.fillStyle = 'rgba(255,253,248,.9)'; c.beginPath(); c.roundRect(176, y - 80, 910, 160, 80);
    c.fill(); c.fillStyle = RED; for (const x of [270, 990]) { c.beginPath(); c.arc(x, y, 46, 0, 7); c.fill(); }
    text(c, NAME[1].toUpperCase(), 270, y + 21, 'bold', 58, '#fff', { align: 'center' });
    text(c, '↑', 990, y + 24, 'bold', 66, '#fff', { align: 'center' });
    if (n) text(c, 'STORY'.slice(0, n), 350, y + 38, 'big', 96);
    else text(c, 'Comment here', 350, y + 21, 'bold', 58, '#7d766a'); c.restore(); } light(c);
  if (p > 0) drawGlass(c, pill, 631, y, { a: p }); }
const SCENES = [hook, problem, truth, proof, plan, ask], HITS = [4, 15, 24, 30, 34, 41, 44];
function scene(c, t) { let i = 0; while (i < S.length - 1 && t >= S[i + 1]) i++;
  const into = 1 - easeOut(seg(t, S[i], S[i] + 0.4)),
    d = HITS.map(n => shake(t, at(n), 16)).reduce((a, b) => [a[0] + b[0], a[1] + b[1]], [0, 0]); c.save();
  camera(c, 1 + 0.03 * seg(t, S[i], S[i + 1] || END), d[0] + (i && i !== 4 ? into * 1500 : 0), d[1]); SCENES[i](c, t);
  c.restore(); handle(c, NAME); }
async function coverFrame() { const c = CX; c.setTransform(1, 0, 0, 1, 0, 0); c.drawImage(PAPER, 0, 0);
  text(c, 'Why people', 176, 540, 'thin', 190); text(c, 'SKIP', 176, 1110, 'big', 600, RED);
  text(c, 'your reel', 176, 1310, 'serif', 210);
  for (let i = 0; i < 9; i++) text(c, FEED[i % 4] + '   next   swipe', 176, 1480 + i * 78, 'bold', 58, GREY); light(c);
  drawGlass(c, lens, 850, 1790, { s: 0.9 }); handle(c, NAME); }
