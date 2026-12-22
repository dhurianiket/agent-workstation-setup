#!/usr/bin/env python3
"""
Aegis Health AI — Interactive Pre-Render HTML Storyboard Builder (v1.0)
Implements MASTER_PROMPT.md §10.8: editable, playable browser storyboard BEFORE full render.

Reads `<run_dir>/reel_manifest.json`, `<run_dir>/captions_words.json`, and
`<run_dir>/lemo_film/voices/timing.json`, and emits `<run_dir>/04_storyboard/index.html` with:
  - Real-time synced audio playback across all Gemini 3.8 Flash TTS WAV acts
  - Live 9:16 3-World visual stage preview (SENTINEL DARK / LAB IVORY / REPORT GLASS + Sentinel Orb)
  - Toggleable Instagram/Shorts 9:16 Safe-Zone & 1:1 Grid Cover Crop guides
  - Interactive beat list where Aniket can swap a beat's visual world, edit notes, scrub to any word,
    and download `storyboard_overrides.json` for `render_composite.py` before saying "render".
"""
from __future__ import annotations

import argparse
import html
import json
import pathlib
from typing import Any, Dict, List


def _default_beats(manifest: Dict[str, Any], timing: Dict[str, Any]) -> List[Dict[str, Any]]:
    if manifest.get("visual_beats"):
        return list(manifest["visual_beats"])
    worlds = ["sentinel_dark", "lab_ivory", "report_glass", "sentinel_dark", "lab_ivory", "report_glass"]
    orbs = ["hook_beacon", "pointer_beam", "pointer_beam", "rehook_pulse", "pointer_beam", "checklist_dock"]
    cues = timing.get("cues") or []
    beats: List[Dict[str, Any]] = []
    idx = 0
    for c_idx, cue in enumerate(cues):
        t0, t1 = float(cue["t0"]), float(cue["t1"])
        mid = round((t0 + t1) / 2.0, 2)
        words = str(cue.get("text") or "").split()
        half = max(1, len(words) // 2)
        part_a = " ".join(words[:half])
        part_b = " ".join(words[half:]) or part_a
        for sub_idx, (s0, s1, txt) in enumerate([(t0, mid, part_a), (mid, t1, part_b)]):
            beats.append(
                {
                    "id": f"b{idx + 1:02d}",
                    "act": cue.get("id", f"act{c_idx + 1:02d}"),
                    "start_sec": round(s0, 2),
                    "end_sec": round(s1, 2),
                    "world": worlds[idx % len(worlds)],
                    "orb_mode": orbs[idx % len(orbs)],
                    "eyebrow": f"ACT {c_idx + 1} · BEAT {sub_idx + 1}",
                    "headline": txt[:48],
                    "spoken_text": txt,
                    "card_type": "checklist" if c_idx == len(cues) - 1 else ("sample_report" if sub_idx == 1 else "hook"),
                    "note": "",
                }
            )
            idx += 1
    return beats


def build_storyboard(run_dir: pathlib.Path) -> pathlib.Path:
    mf_path = run_dir / "reel_manifest.json"
    if not mf_path.is_file():
        raise FileNotFoundError(f"Missing manifest: {mf_path}")
    manifest = json.loads(mf_path.read_text(encoding="utf-8"))
    timing_path = run_dir / "lemo_film/voices/timing.json"
    timing = json.loads(timing_path.read_text(encoding="utf-8")) if timing_path.is_file() else {"dur": manifest.get("duration_sec", 30.0), "cues": []}
    cap_path = run_dir / "captions_words.json"
    captions = json.loads(cap_path.read_text(encoding="utf-8")) if cap_path.is_file() else {"words": []}

    out_dir = run_dir / "04_storyboard"
    out_dir.mkdir(parents=True, exist_ok=True)
    beats = _default_beats(manifest, timing)

    # Compute relative audio paths from 04_storyboard/ -> ../lemo_film/voices/<id>.wav
    audio_cues = []
    for cue in timing.get("cues") or []:
        cid = str(cue["id"])
        rel = f"../lemo_film/voices/{cid}.wav"
        audio_cues.append(
            {
                "id": cid,
                "t0": float(cue["t0"]),
                "t1": float(cue["t1"]),
                "src": rel,
                "speaker": cue.get("speaker", "Aniket (AI Voice)"),
                "text": cue.get("text", ""),
            }
        )

    payload = {
        "run_id": run_dir.name,
        "title": manifest.get("title", run_dir.name),
        "pillar": manifest.get("pillar", "lab_literacy"),
        "dur": float(timing.get("dur") or manifest.get("duration_sec") or 30.0),
        "disclaimer": manifest.get(
            "disclaimer",
            "Educational only — diagnosis ya treatment ke liye apne doctor se salah lein.",
        ),
        "thumbnail": manifest.get("thumbnail") or {},
        "beats": beats,
        "audio_cues": audio_cues,
        "words": captions.get("words") or [],
    }
    safe_json = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    page_title = html.escape(f"Storyboard · {payload['title']} — Aegis Health AI")

    doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>{page_title}</title>
<style>
  :root {{
    --bg: #070D19; --panel: #0F172A; --border: rgba(148,163,184,0.22);
    --teal: #2DD4BF; --cyan: #38BDF8; --ivory: #F4F1E8; --ink: #14181F;
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    font-family: Inter, -apple-system, BlinkMacSystemFont, "SF Pro Display", sans-serif;
    background: var(--bg); color: #F8FAFC; min-height: 100vh;
    display: grid; grid-template-columns: 420px 1fr; gap: 20px; padding: 20px;
  }}
  .stage-col {{ display: flex; flex-direction: column; align-items: center; gap: 12px; position: sticky; top: 20px; align-self: start; }}
  .phone {{
    width: 360px; height: 640px; border-radius: 26px; overflow: hidden; position: relative;
    border: 1px solid rgba(45,212,191,0.38); box-shadow: 0 24px 60px rgba(0,0,0,0.65);
    transition: background 0.25s ease, color 0.25s ease;
  }}
  .world-sentinel_dark {{ background: radial-gradient(circle at 75% 18%, rgba(45,212,191,0.22), #070D19 60%); color: #F8FAFC; }}
  .world-lab_ivory {{ background: radial-gradient(circle at 20% 15%, rgba(13,148,136,0.12), #F4F1E8 65%); color: #14181F; }}
  .world-report_glass {{ background: linear-gradient(160deg, #091322 0%, #0E1F2E 55%, #070D19 100%); color: #F8FAFC; }}
  .orb {{
    position: absolute; width: 46px; height: 46px; border-radius: 50%;
    background: radial-gradient(circle at 32% 32%, #99F6E4, #0EA5A4 55%, rgba(14,165,164,0.15));
    box-shadow: 0 0 26px rgba(45,212,191,0.75);
    transition: all 0.35s cubic-bezier(0.22, 1, 0.36, 1); z-index: 4;
  }}
  .stage-content {{ position: absolute; inset: 78px 20px 136px 20px; display: flex; flex-direction: column; justify-content: center; gap: 12px; z-index: 3; }}
  .eyebrow {{ font-size: 11px; font-weight: 800; letter-spacing: 0.12em; text-transform: uppercase; color: var(--teal); }}
  .world-lab_ivory .eyebrow {{ color: #0D9488; }}
  .headline {{ font-size: 26px; font-weight: 900; line-height: 1.12; letter-spacing: -0.02em; }}
  .card-preview {{
    padding: 14px; border-radius: 14px; font-size: 13px; line-height: 1.45;
    background: rgba(15,23,42,0.78); border: 1px solid rgba(45,212,191,0.3); backdrop-filter: blur(12px);
  }}
  .world-lab_ivory .card-preview {{ background: #FFFFFF; color: #14181F; border: 1px solid rgba(20,24,31,0.16); box-shadow: 0 8px 24px rgba(20,24,31,0.08); }}
  .caption-bar {{
    position: absolute; bottom: 132px; left: 18px; right: 48px; z-index: 5; text-align: center;
  }}
  .caption-pill {{
    display: inline-flex; flex-wrap: wrap; justify-content: center; gap: 5px;
    padding: 8px 12px; border-radius: 12px; font-size: 14px; font-weight: 800;
    background: rgba(5,8,16,0.86); color: #F8FAFC; border: 1px solid rgba(45,212,191,0.35);
  }}
  .world-lab_ivory .caption-pill {{ background: rgba(255,255,255,0.92); color: #14181F; border: 1px solid rgba(13,148,136,0.35); }}
  .caption-pill .cur {{ color: #2DD4BF; transform: scale(1.06); }}
  .world-lab_ivory .caption-pill .cur {{ color: #0D9488; }}
  .disclaimer {{
    position: absolute; bottom: 16px; left: 16px; right: 16px; font-size: 9.5px; opacity: 0.82; text-align: center; z-index: 5;
  }}
  .safe-overlay {{ position: absolute; inset: 0; pointer-events: none; z-index: 10; display: none; }}
  .safe-overlay.on {{ display: block; }}
  .safe-top {{ position: absolute; top: 0; left: 0; right: 0; height: 7%; background: rgba(244,63,94,0.26); border-bottom: 1px dashed #F43F5E; }}
  .safe-hook {{ position: absolute; top: 7%; left: 8%; right: 12%; height: 11%; border: 1px dashed #F59E0B; background: rgba(245,158,11,0.08); }}
  .safe-eyes {{ position: absolute; top: 35%; left: 8%; right: 12%; height: 10%; border: 1px dashed #38BDF8; background: rgba(56,189,248,0.10); }}
  .safe-caps {{ position: absolute; top: 68%; left: 8%; right: 12%; height: 10%; border: 1px dashed #2DD4BF; background: rgba(45,212,191,0.10); }}
  .safe-bot {{ position: absolute; bottom: 0; left: 0; right: 0; height: 18%; background: rgba(244,63,94,0.26); border-top: 1px dashed #F43F5E; }}
  .safe-right {{ position: absolute; top: 45%; height: 35%; right: 0; width: 12%; background: rgba(244,63,94,0.22); border-left: 1px dashed #F43F5E; }}
  .grid-crop {{ position: absolute; top: 140px; left: 0; right: 0; height: 360px; border-top: 1px dotted #F59E0B; border-bottom: 1px dotted #F59E0B; }}
  .controls {{ width: 360px; display: flex; flex-direction: column; gap: 8px; background: var(--panel); padding: 12px; border-radius: 14px; border: 1px solid var(--border); }}
  .btn-row {{ display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }}
  button {{
    background: #1E293B; color: #F8FAFC; border: 1px solid var(--border); padding: 7px 12px;
    border-radius: 8px; font-size: 12px; font-weight: 700; cursor: pointer;
  }}
  button.primary {{ background: #0D9488; border-color: #2DD4BF; }}
  input[type=range] {{ width: 100%; accent-color: #2DD4BF; }}
  .right-col {{ display: flex; flex-direction: column; gap: 14px; }}
  .header-bar {{ background: var(--panel); padding: 16px; border-radius: 14px; border: 1px solid var(--border); display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px; }}
  .beat-list {{ display: flex; flex-direction: column; gap: 10px; }}
  .beat-row {{
    background: var(--panel); border: 1px solid var(--border); border-radius: 12px; padding: 12px 14px;
    display: grid; grid-template-columns: 95px 150px 1fr 180px; gap: 10px; align-items: center; cursor: pointer;
  }}
  .beat-row.active {{ border-color: #2DD4BF; background: rgba(13,148,136,0.14); }}
  select, input.note {{ background: #0B1220; color: #F8FAFC; border: 1px solid var(--border); border-radius: 6px; padding: 5px 8px; font-size: 12px; width: 100%; }}
  .tag {{ font-size: 11px; font-weight: 700; color: #94A3B8; font-family: ui-monospace, monospace; }}
  @media (max-width: 960px) {{ body {{ grid-template-columns: 1fr; }} .beat-row {{ grid-template-columns: 1fr; }} }}
</style>
</head>
<body>
<div class="stage-col">
  <div id="phone" class="phone world-sentinel_dark">
    <div id="orb" class="orb" style="top: 86px; right: 24px;"></div>
    <div class="stage-content">
      <div id="eyebrow" class="eyebrow">LOADING...</div>
      <div id="headline" class="headline"></div>
      <div id="cardPreview" class="card-preview"></div>
    </div>
    <div class="caption-bar"><div id="captionPill" class="caption-pill">...</div></div>
    <div id="disclaimer" class="disclaimer"></div>
    <div id="safeOverlay" class="safe-overlay">
      <div class="safe-top"></div><div class="safe-hook"></div><div class="safe-eyes"></div><div class="safe-caps"></div><div class="safe-bot"></div><div class="safe-right"></div><div class="grid-crop"></div>
    </div>
  </div>
  <div class="controls">
    <input id="scrubber" type="range" min="0" max="30" step="0.05" value="0" />
    <div class="btn-row">
      <button id="playBtn" class="primary">Play Synced</button>
      <button id="safeBtn">§19 Screen-Geometry Zones</button>
      <button id="exportBtn">Export Overrides JSON</button>
      <span id="timeLabel" class="tag">0.00s / 30.00s</span>
    </div>
  </div>
</div>

<div class="right-col">
  <div class="header-bar">
    <div>
      <div class="tag">AEGIS STORYBOARD · PRE-RENDER APPROVAL GATE (§10.8)</div>
      <h2 id="reelTitle" style="font-size:18px;margin-top:4px;"></h2>
    </div>
    <div class="tag" id="metaBadge"></div>
  </div>
  <div id="beatList" class="beat-list"></div>
</div>

<script>
const DATA = {safe_json};
document.getElementById('reelTitle').textContent = DATA.title;
document.getElementById('metaBadge').textContent = `${{DATA.pillar.toUpperCase()}} · ${{DATA.dur.toFixed(2)}}s · ${{DATA.beats.length}} BEATS`;
document.getElementById('disclaimer').textContent = DATA.disclaimer;
const scrubber = document.getElementById('scrubber');
scrubber.max = DATA.dur.toFixed(2);

let curTime = 0, playing = false, lastRaf = 0, activeAudioIdx = -1;
const audios = DATA.audio_cues.map(c => {{
  const a = new Audio(c.src);
  a.preload = 'auto';
  return {{ ...c, el: a }};
}});

const ORB_POS = {{
  hook_beacon: {{ top: '86px', left: '286px', scale: 1.0 }},
  pointer_beam: {{ top: '190px', left: '24px', scale: 0.82 }},
  rehook_pulse: {{ top: '240px', left: '157px', scale: 1.45 }},
  checklist_dock: {{ top: '120px', left: '26px', scale: 0.9 }},
}};

function stopAllAudio() {{
  audios.forEach(a => {{ a.el.pause(); }});
  activeAudioIdx = -1;
}}

function syncAudio(t) {{
  if (!playing) return;
  const idx = audios.findIndex(a => t >= a.t0 && t < a.t1);
  if (idx !== activeAudioIdx) {{
    stopAllAudio();
    if (idx >= 0) {{
      activeAudioIdx = idx;
      try {{
        audios[idx].el.currentTime = Math.max(0, t - audios[idx].t0);
        audios[idx].el.play().catch(() => {{}});
      }} catch (e) {{}}
    }}
  }}
}}

function renderAt(t) {{
  curTime = Math.max(0, Math.min(DATA.dur, t));
  scrubber.value = curTime.toFixed(2);
  document.getElementById('timeLabel').textContent = `${{curTime.toFixed(2)}}s / ${{DATA.dur.toFixed(2)}}s`;

  const beatIdx = Math.max(0, DATA.beats.findIndex(b => curTime >= b.start_sec && curTime < b.end_sec));
  const beat = DATA.beats[beatIdx] || DATA.beats[DATA.beats.length - 1];
  const phone = document.getElementById('phone');
  phone.className = `phone world-${{beat.world || 'sentinel_dark'}}`;
  const op = ORB_POS[beat.orb_mode] || ORB_POS.hook_beacon;
  const orb = document.getElementById('orb');
  orb.style.top = op.top; orb.style.left = op.left; orb.style.transform = `scale(${{op.scale}})`;

  document.getElementById('eyebrow').textContent = `${{beat.eyebrow || beat.id}} · ${{(beat.world || '').replace('_',' ').toUpperCase()}}`;
  document.getElementById('headline').textContent = beat.headline || '';
  document.getElementById('cardPreview').textContent = beat.card_summary || beat.spoken_text || '';

  // 4-word Whisper-aligned karaoke chunk
  const chunks = [];
  for (let i = 0; i < DATA.words.length; i += 4) chunks.push(DATA.words.slice(i, i + 4));
  const chunk = chunks.find(ch => curTime >= ch[0].start && curTime <= ch[ch.length - 1].end + 0.18);
  const pill = document.getElementById('captionPill');
  if (chunk) {{
    pill.style.display = 'inline-flex';
    pill.innerHTML = chunk.map(w => `<span class="${{curTime >= w.start && curTime <= w.end + 0.08 ? 'cur' : ''}}">${{w.word}}</span>`).join(' ');
  }} else {{
    pill.style.display = 'none';
  }}

  document.querySelectorAll('.beat-row').forEach((el, idx) => el.classList.toggle('active', idx === beatIdx));
}}

function renderBeatList() {{
  const box = document.getElementById('beatList');
  box.innerHTML = '';
  DATA.beats.forEach((b, idx) => {{
    const row = document.createElement('div');
    row.className = 'beat-row';
    row.innerHTML = `
      <div class="tag">${{b.start_sec.toFixed(1)}}–${{b.end_sec.toFixed(1)}}s<br/>${{b.id}}</div>
      <div>
        <select data-idx="${{idx}}">
          <option value="sentinel_dark" ${{b.world==='sentinel_dark'?'selected':''}}>SENTINEL DARK</option>
          <option value="lab_ivory" ${{b.world==='lab_ivory'?'selected':''}}>LAB IVORY</option>
          <option value="report_glass" ${{b.world==='report_glass'?'selected':''}}>REPORT GLASS</option>
        </select>
      </div>
      <div>
        <div style="font-weight:800;font-size:13px;">${{b.headline || ''}}</div>
        <div style="font-size:12px;color:#94A3B8;margin-top:3px;">${{b.spoken_text || ''}}</div>
      </div>
      <div><input class="note" data-note="${{idx}}" placeholder="Review note..." value="${{(b.note || '').replace(/"/g, '&quot;')}}" /></div>
    `;
    row.addEventListener('click', e => {{
      if (e.target.tagName === 'SELECT' || e.target.tagName === 'INPUT') return;
      stopAllAudio();
      renderAt(b.start_sec + 0.05);
      if (playing) syncAudio(curTime);
    }});
    row.querySelector('select').addEventListener('change', e => {{
      DATA.beats[idx].world = e.target.value;
      renderAt(curTime);
    }});
    row.querySelector('input').addEventListener('input', e => {{
      DATA.beats[idx].note = e.target.value;
    }});
    box.appendChild(row);
  }});
}}

function tick(ts) {{
  if (!playing) return;
  const dt = lastRaf ? (ts - lastRaf) / 1000 : 0;
  lastRaf = ts;
  if (curTime + dt >= DATA.dur) {{
    playing = false; stopAllAudio(); document.getElementById('playBtn').textContent = 'Play Synced';
    renderAt(0); return;
  }}
  renderAt(curTime + dt);
  syncAudio(curTime);
  requestAnimationFrame(tick);
}}

document.getElementById('playBtn').addEventListener('click', () => {{
  playing = !playing;
  document.getElementById('playBtn').textContent = playing ? 'Pause' : 'Play Synced';
  if (playing) {{ lastRaf = 0; syncAudio(curTime); requestAnimationFrame(tick); }}
  else stopAllAudio();
}});
scrubber.addEventListener('input', e => {{ stopAllAudio(); renderAt(parseFloat(e.target.value)); if (playing) syncAudio(curTime); }});
document.getElementById('safeBtn').addEventListener('click', () => document.getElementById('safeOverlay').classList.toggle('on'));
document.getElementById('exportBtn').addEventListener('click', () => {{
  const overrides = {{ run_id: DATA.run_id, visual_beats: DATA.beats.map(b => ({{ id: b.id, world: b.world, note: b.note || '' }})) }};
  const blob = new Blob([JSON.stringify(overrides, null, 2)], {{ type: 'application/json' }});
  const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = 'storyboard_overrides.json'; a.click();
}});

renderBeatList();
renderAt(0.15);
</script>
</body>
</html>
"""
    out_html = out_dir / "index.html"
    out_html.write_text(doc, encoding="utf-8")
    print(f"[STORYBOARD OK] {out_html} ({len(beats)} beats, {len(audio_cues)} audio cues)", flush=True)
    return out_html


def main() -> int:
    ap = argparse.ArgumentParser(description="Build interactive pre-render HTML storyboard")
    ap.add_argument("--run-dir", required=True)
    args = ap.parse_args()
    build_storyboard(pathlib.Path(args.run_dir))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
