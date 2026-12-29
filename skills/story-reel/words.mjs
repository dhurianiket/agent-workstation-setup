// words.mjs : when does the voice say each word?  node words.mjs [language code, en if left out]
// reads voice.mp3 (or voice.wav, voice.m4a) and script.txt, writes words.json
import { pipeline } from '@huggingface/transformers';
import ffmpeg from 'ffmpeg-static';
import { spawnSync } from 'child_process';
import fs from 'fs';
const voice = ['voice.mp3', 'voice.wav', 'voice.m4a'].find(f => fs.existsSync(f));
if (!voice) throw new Error('Put voice.mp3 in this folder first');
const pcm = spawnSync(ffmpeg, ['-v', 'error', '-i', voice, '-ac', '1', '-ar', '16000', '-f', 'f32le', '-'], {
  maxBuffer: 1e9 }).stdout;
const audio = new Float32Array(pcm.buffer.slice(pcm.byteOffset, pcm.byteOffset + pcm.length));
const asr = await pipeline('automatic-speech-recognition', 'onnx-community/whisper-base_timestamped', { dtype: 'q8' });
const heard = (await asr(audio, { return_timestamps: 'word', chunk_length_s: 30, stride_length_s: 5,
    language: process.argv[2] || 'en' })).chunks.map(c => ({ w: c.text.trim(), t: c.timestamp[0] }));
const script = fs.readFileSync('script.txt', 'utf8').replace(/\[[^\]]*\]/g, ' ').split(/\s+/).filter(Boolean),
  key = x => x.toLowerCase().replace(/[^\p{L}\p{N}]/gu, '');
// line the heard words up with the script, so the text on screen is always your own
const n = script.length, m = heard.length,
  D = Array.from({ length: n + 1 }, (_, i) => Array.from({ length: m + 1 }, (_, j) => (i && j ? 0 : i + j)));
for (let i = 1; i <= n; i++) for (let j = 1; j <= m; j++) D[i][j] = Math.min(D[i - 1][j] + 1, D[i][j - 1] + 1,
      D[i - 1][j - 1] + (key(script[i - 1]) === key(heard[j - 1].w) ? 0 : 1.2));
const out = script.map(w => ({ w, t: null, heard: '' }));
for (let i = n, j = m; i && j;) { const same = key(script[i - 1]) === key(heard[j - 1].w);
  if (D[i][j] === D[i - 1][j - 1] + (same ? 0 : 1.2)) { out[--i].t = heard[--j].t;
    out[i].heard = same ? '' : heard[j].w; } else if (D[i][j] === D[i - 1][j] + 1) i--; else j--; }
for (let i = 0; i < n; i++) if (out[i].t === null) { let b = i; while (b < n && out[b].t === null) b++;
    const a = i ? out[i - 1].t : 0, z = b < n ? out[b].t : audio.length / 16000;
    for (let k = i; k < b; k++) out[k].t = a + ((z - a) * (k - i + 1)) / (b - i + 1); }
out.forEach((o, i) => { o.t = +Math.max(0, o.t - 0.06).toFixed(2);
  console.log(i, o.t, o.w, o.heard ? '(heard: ' + o.heard + ')' : ''); if (!o.heard) delete o.heard; });
fs.writeFileSync('words.json', JSON.stringify(out));
console.log('voice length', (audio.length / 16000).toFixed(2));
