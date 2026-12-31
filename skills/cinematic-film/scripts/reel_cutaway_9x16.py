#!/usr/bin/env python3
"""Build and render a 1080x1920 (9:16 vertical) cinematic-film Reel or cutaway from a JSON spec (or --demo-india-icmr).

Examples:
  # Render a 15s 1080x1920 (9:16) India ICMR-INDIAB evidence-board + map + study-highlight + stamp Reel cutaway:
  python3 reel_cutaway_9x16.py --project /tmp/test_icmr_9x16 --demo-india-icmr --captions aegis_karaoke

  # Build & render from a custom spec.json (for Aegis Reel Engine v18.0 intercuts or standalone documentary Reels):
  python3 reel_cutaway_9x16.py --project <dir> --spec <spec.json> --captions aegis_karaoke --out <out.mp4>
"""
from __future__ import annotations

import argparse
import json
import math
import os
import pathlib
import subprocess
import sys
import wave
from typing import Any

import numpy as np
from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


DEMO_INDIA_ICMR_SPEC: dict[str, Any] = {
    "title": "ICMR-INDIAB 101 Million Metabolic Evidence Cutaway",
    "look": "aegis_dark",
    "caption_style": "aegis_karaoke",
    "india_map": {
        "places": {
            "Mumbai": [19.076, 72.8777],
            "New Delhi": [28.6139, 77.2090],
            "Chennai": [13.0827, 80.2707],
            "Kolkata": [22.5726, 88.3639],
        },
        "routes": [
            ["Chennai", "Mumbai"],
            ["Mumbai", "New Delhi"],
            ["New Delhi", "Kolkata"],
        ],
    },
    "segments": [
        {
            "id": "L01",
            "speaker": "aniket",
            "start": 0.00,
            "end": 3.80,
            "caption": "ICMR ke India map par 101 million diabetic cases mile.",
            "spoken_text_hi": "आईसीएमआर के इंडिया मैप पर दस करोड़ दस लाख डायबिटिक केस मिले।",
            "vo": "ICMR ke India map par 101 million diabetic cases mile.",
            "beat": {
                "kind": "india_map",
                "headline": "ICMR-INDIAB NATIONAL SCAN",
            },
        },
        {
            "id": "L02",
            "speaker": "aniket",
            "start": 3.86,
            "end": 7.70,
            "caption": "Aur 136 million Indians silent prediabetes stage mein hain.",
            "spoken_text_hi": "और तेरह करोड़ साठ लाख भारतीय साइलेंट प्रीडायबिटीज़ स्टेज में हैं।",
            "vo": "Aur 136 million Indians silent prediabetes stage mein hain.",
            "beat": {
                "kind": "counter",
                "value": 136,
                "suffix": "M",
                "sublabel": "PREDIABETES IN INDIA · LANCET 2023",
            },
        },
        {
            "id": "L03",
            "speaker": "meera",
            "start": 7.76,
            "end": 11.80,
            "caption": "Lancet report mein fasting normal phir bhi HbA1c high nikla.",
            "spoken_text_hi": "लैंसेट रिपोर्ट में फास्टिंग नॉर्मल फिर भी एचबीए-वन-सी हाई निकला।",
            "vo": "Lancet report mein fasting normal phir bhi HbA1c high nikla.",
            "beat": {
                "kind": "study_doc",
                "header": [
                    ["THE LANCET DIABETES & ENDOCRINOLOGY", 40, "mono"],
                    ["ICMR-INDIAB Cross-Sectional Study (n = 113,043)", 50, "serif"],
                ],
                "sentence": "Isolated post-load dysglycemia and elevated HbA1c frequently persist despite normal fasting glucose.",
                "highlight_phrase": "elevated HbA1c frequently persist despite normal fasting",
                "highlight_word": "fasting",
            },
        },
        {
            "id": "L04",
            "speaker": "aniket",
            "start": 11.86,
            "end": 15.20,
            "caption": "Isliye saal mein do baar HbA1c aur CBC zaroor check karein.",
            "spoken_text_hi": "इसलिए साल में दो बार एचबीए-वन-सी और सीबीसी ज़रूर चेक करें।",
            "vo": "Isliye saal mein do baar HbA1c aur CBC zaroor check karein.",
            "beat": {
                "kind": "verdict_card",
                "card_title": "SAME-DAY LAB CHECKLIST",
                "lines": [
                    "1. Fasting Blood Glucose + 3-Month HbA1c",
                    "2. Pair CBC Hemoglobin (rules out iron skew)",
                    "3. Post-dinner 15-min walk activates GLUT4",
                ],
                "stamp_text": "CLINICAL PROOF",
                "stamp_word": "zaroor",
            },
        },
    ],
}


def _write_soft_bed_or_voice(proj: pathlib.Path, spec: dict[str, Any], use_aegis_tts: bool) -> pathlib.Path:
    """Generates regional hi-IN voiceover via Aegis gemini_voice_studio if requested, else clean ambient bed WAV -> M4A."""
    audio_dir = proj / "audio"
    audio_dir.mkdir(parents=True, exist_ok=True)
    segs = spec["segments"]
    total_dur = round(float(segs[-1]["end"]) + 0.35, 3)

    if use_aegis_tts:
        gvs_path = pathlib.Path.home() / ".gemini" / "config" / "skills" / "aegis-health-ai-reels-engine" / "scripts" / "gemini_voice_studio.py"
        if gvs_path.exists():
            sys.path.insert(0, str(gvs_path.parent))
            try:
                import gemini_voice_studio as gvs  # type: ignore
                profiles = json.loads(gvs.VOICE_PROFILES_PATH.read_text(encoding="utf-8")) if gvs.VOICE_PROFILES_PATH.exists() else {}
                male_id = str(
                    profiles.get("aniket_replicated_voice_id")
                    or profiles.get("aniket_regional_male_voice_id")
                    or gvs.FALLBACK_HI_IN_MALE_VOICES[0]
                )
                female_id = str(
                    profiles.get("meera_regional_female_voice_id")
                    or gvs.FALLBACK_HI_IN_FEMALE_VOICES[0]
                )
                cursor = 0.0
                wav_parts: list[pathlib.Path] = []
                rebuilt_segs: list[dict[str, Any]] = []
                for idx, s in enumerate(segs):
                    spk = str(s.get("speaker", "aniket")).lower()
                    is_fem = "meera" in spk
                    v_id = female_id if is_fem else male_id
                    style_str = gvs.STYLE_PROFILES["guide"] if is_fem else gvs.STYLE_PROFILES["explainer"]
                    raw_part = audio_dir / f"line_{idx:02d}_raw.wav"
                    part_wav = audio_dir / f"line_{idx:02d}.wav"
                    spoken_hi = str(s.get("spoken_text_hi") or s.get("caption"))
                    gvs.synthesize_line(
                        spoken_text_hi=spoken_hi,
                        voice_name=v_id,
                        style_instruction=style_str,
                        raw_out=raw_part,
                        is_female=is_fem,
                    )
                    probe_dur = gvs.master_voice_wav(raw_part, part_wav, is_female=is_fem)
                    st = round(cursor, 3)
                    en = round(st + probe_dur, 3)
                    s_copy = dict(s)
                    s_copy["start"] = st
                    s_copy["end"] = en
                    rebuilt_segs.append(s_copy)
                    wav_parts.append(part_wav)
                    cursor = en + 0.08
                spec["segments"] = rebuilt_segs
                total_dur = round(cursor + 0.30, 3)
                lst = audio_dir / "concat_vo.txt"
                lst.write_text("".join(f"file '{p.resolve()}'\n" for p in wav_parts), encoding="utf-8")
                vo_m4a = audio_dir / "narration.m4a"
                subprocess.run(
                    [
                        "ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst),
                        "-af", "apad=pad_dur=0.35", "-t", f"{total_dur:.3f}",
                        "-ar", "48000", "-ac", "2", "-c:a", "aac", "-b:a", "192k", str(vo_m4a),
                    ],
                    check=True,
                )
                return vo_m4a
            except Exception as exc:
                print(f"[WARN] Aegis TTS synthesis skipped ({exc}); falling back to clean reference timing track.")

    # Clean warm low-level documentary room tone so SFX + mix_soundtrack mux cleanly at exact segment timings
    sr = 48000
    n_samples = int(total_dur * sr)
    t_arr = np.arange(n_samples, dtype=np.float32) / sr
    tone = 0.008 * np.sin(2.0 * math.pi * 110.0 * t_arr) + 0.004 * np.sin(2.0 * math.pi * 165.0 * t_arr)
    fade_n = min(int(0.25 * sr), n_samples // 4)
    if fade_n > 0:
        env = np.ones(n_samples, dtype=np.float32)
        env[:fade_n] = np.linspace(0.0, 1.0, fade_n, dtype=np.float32)
        env[-fade_n:] = np.linspace(1.0, 0.0, fade_n, dtype=np.float32)
        tone *= env
    pcm = np.clip(tone * 32767.0, -32767, 32767).astype(np.int16)
    stereo = np.column_stack([pcm, pcm]).ravel()
    raw_wav = audio_dir / "narration.wav"
    with wave.open(str(raw_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(stereo.tobytes())
    vo_m4a = audio_dir / "narration.m4a"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", str(raw_wav), "-c:a", "aac", "-b:a", "192k", str(vo_m4a)],
        check=True,
    )
    return vo_m4a


def _write_project_files(proj: pathlib.Path, spec: dict[str, Any]) -> None:
    proj.mkdir(parents=True, exist_ok=True)
    (proj / "assets" / "photos").mkdir(parents=True, exist_ok=True)

    # 1. timing.json
    segs = spec["segments"]
    total_dur = round(float(segs[-1]["end"]) + 0.35, 3)
    timing = {
        "total_duration": total_dur,
        "segments": [
            {
                "id": s["id"],
                "speaker": s.get("speaker", "aniket"),
                "start": float(s["start"]),
                "end": float(s["end"]),
                "caption": s["caption"],
                "vo": s.get("vo", s["caption"]),
                **({"words": s["words"]} if "words" in s else {}),
            }
            for s in segs
        ],
    }
    (proj / "audio").mkdir(parents=True, exist_ok=True)
    (proj / "audio" / "timing.json").write_text(json.dumps(timing, indent=2), encoding="utf-8")

    # 2. photos.json (empty photo list is valid for pure map/document/card cutaways)
    (proj / "photos.json").write_text(json.dumps({"grade": "natural", "photos": []}, indent=2), encoding="utf-8")

    # 3. map.json (if india_map is configured)
    if spec.get("india_map"):
        m_cfg = spec["india_map"]
        map_json = {
            "maps": [
                {
                    "name": "india",
                    "source": "https://cdn.jsdelivr.net/npm/world-atlas@2/countries-50m.json",
                    "object": "countries",
                    "projection": {"type": "albers", "lon0": 79.0, "lat0": 22.5, "p1": 12.0, "p2": 30.0},
                    "keep": ["India"],
                    "neighbors": {
                        "source": "https://cdn.jsdelivr.net/npm/world-atlas@2/countries-50m.json",
                        "object": "countries",
                        "keep": ["Pakistan", "Nepal", "Bangladesh", "Sri Lanka", "Bhutan", "Myanmar", "China"],
                        "dark": ["Pakistan", "China", "Myanmar"],
                        "clip": [66.0, 5.0, 98.0, 37.5],
                    },
                    "frame": [67.0, 6.0, 97.5, 36.5],
                    "places": m_cfg.get("places", {}),
                }
            ]
        }
        (proj / "map.json").write_text(json.dumps(map_json, indent=2), encoding="utf-8")

    # 4. Write spec_resolved.json + deterministic scene.py tailored for 9:16 vertical framing
    (proj / "spec_resolved.json").write_text(json.dumps(spec, indent=2), encoding="utf-8")

    scene_code = '''"""Auto-generated 9:16 vertical Reel scene for cinematic-film."""
import json
import pathlib
from engine import (
    BigText, Card, Counter, Film, GeoMap, HILITE, MUSTARD, PaperDoc,
    PenMark, RED, RegionFill, Route, RUST, Stamp, StringLine, TEAL, WHITE, XMarker,
)


def build_film(doc):
    spec = json.loads((doc.dir / "spec_resolved.json").read_text(encoding="utf-8"))
    film = Film(doc.duration, fps=30, look=spec.get("look", "aegis_dark"))
    film.fade_in = 0.25
    film.fade_out = 0.45
    res = doc.res()

    # Vertical 9:16 cluster layout: stack beats cleanly down the Y axis (dy = 4600 world px)
    # At 1080x1920, zoom=1.0 shows 3840 world px horizontally and 6827 world px vertically.
    prev_anchor = None
    for idx, seg in enumerate(spec["segments"]):
        lid = seg["id"]
        t0 = doc.L(lid)
        b = seg.get("beat", {})
        kind = b.get("kind", "verdict_card")
        cx, cy = 0.0, idx * 5200.0

        if kind == "india_map":
            gmap = film.add(GeoMap(doc.map("india"), K=5600, origin=(cx, cy - 320), look="explainer", t_in=-1))
            film.add(RegionFill(gmap, ["India"], RUST, t_in=t0 + 0.10, to_rgb=MUSTARD, t_change=t0 + 2.0))
            if b.get("headline"):
                film.add(BigText(b["headline"], cx, cy - 2220, 154, t_in=t0, rgb=WHITE, bar=RED, bar_h=0.92, grunge=False))
            places = list((spec.get("india_map", {}).get("places") or {}).keys())
            for p_i, pname in enumerate(places):
                px, py = gmap.place(pname)
                side = "left" if pname.lower() == "kolkata" else "right"
                film.add(XMarker(px, py, label=pname.upper(), t_in=t0 + 0.25 + p_i * 0.30, side=side, size=1.12, label_size=88))
            for r_i, (pa, pb) in enumerate(spec.get("india_map", {}).get("routes") or []):
                film.add(Route(gmap.place(pa), gmap.place(pb), t_in=t0 + 0.55 + r_i * 0.55, dur=0.85, width=12, rgb=(255, 248, 225)))
            film.reel_shot(t0, cx, cy - 120, zoom=0.86)
            film.reel_shot(doc.E(lid) - 0.15, cx, cy - 60, zoom=0.93)
            top_pin = (cx, cy - 2100)
            anchor = (cx, cy + 1050)

        elif kind == "counter":
            film.add(
                Counter(
                    cx, cy - 420, size=640, value=int(b.get("value", 100)),
                    t_in=t0 + 0.08, dur=1.25, prefix=b.get("prefix", ""), suffix=b.get("suffix", ""),
                    caption=b.get("sublabel", ""), rgb=(45, 212, 191),
                )
            )
            film.reel_shot(t0, cx, cy - 120, zoom=1.02)
            film.reel_shot(doc.E(lid) - 0.15, cx, cy - 120, zoom=1.10)
            top_pin = (cx, cy - 1250)
            anchor = (cx, cy + 250)

        elif kind == "study_doc":
            hdr = [(row[0], row[1], row[2]) for row in b.get("header", [])]
            pdoc = film.add(
                PaperDoc(
                    cx, cy - 520, w=2500, h=2700, rot=-1.2, t_in=t0,
                    header=hdr, rows=15, sentence=b.get("sentence", ""),
                    sentence_row=5, sentence_size=76, row_start=0.28,
                )
            )
            phrase = b.get("highlight_phrase", "")
            hw = b.get("highlight_word", "")
            t_hit = doc.W(lid, hw) if hw else (t0 + 0.85)
            if phrase:
                spans = pdoc.phrase_spans(res, phrase)
                for s_i, ((sx, sy), sw) in enumerate(spans):
                    film.add(PenMark("highlight", sx, sy + 18, sw + 34, 0, t_in=t_hit + s_i * 0.28, dur=0.42, width=74, rot=-1.2))
            film.reel_shot(t0, cx, cy - 160, zoom=1.04)
            film.reel_shot(doc.E(lid) - 0.15, cx, cy - 130, zoom=1.14)
            top_pin = (cx, cy - 1775)
            anchor = (cx, cy + 820)

        else:  # verdict_card
            card = film.add(
                Card(
                    cx, cy - 540, w=2750, h=2050, t_in=t0,
                    title=b.get("card_title", "KEY TAKEAWAY"),
                    lines=b.get("lines", []),
                    rgb=(248, 245, 238), text_rgb=(20, 24, 32), accent=(45, 212, 191),
                    title_size=128, body_size=82,
                )
            )
            st_txt = b.get("stamp_text", "")
            if st_txt:
                sw = b.get("stamp_word", "")
                t_stamp = doc.W(lid, sw) if sw else (t0 + 1.1)
                film.add(Stamp(st_txt, cx + 460, cy + 160, size=168, rot=-9.0, t_in=t_stamp, rgb=(184, 28, 24)))
            film.reel_shot(t0, cx, cy - 180, zoom=1.00)
            film.reel_shot(doc.E(lid) - 0.10, cx, cy - 150, zoom=1.06)
            top_pin = (cx, cy - 1565)
            anchor = (cx, cy + 480)

        if prev_anchor is not None:
            film.add(StringLine(prev_anchor, top_pin, t_in=max(0.0, t0 - 0.20), dur=0.45, width=10, hold=4.0))
        prev_anchor = anchor

    return film
'''
    (proj / "scene.py").write_text(scene_code, encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project", required=True, help="Target project folder")
    ap.add_argument("--spec", default="", help="Path to JSON spec file")
    ap.add_argument("--demo-india-icmr", action="store_true", help="Run built-in 15s 9:16 India ICMR-INDIAB test Reel")
    ap.add_argument("--tts", action="store_true", help="Synthesize regional hi-IN dual-voice narration via Aegis gemini_voice_studio")
    ap.add_argument("--size", default="1080x1920", help="Output resolution (default 1080x1920 vertical 9:16)")
    ap.add_argument("--captions", default="aegis_karaoke", choices=["none", "aegis_karaoke", "highlighter", "clean", "paper", "redbar"])
    ap.add_argument("--out", default="", help="Output MP4 path (defaults to <project>/out/reel_9x16.mp4)")
    ap.add_argument("--fast", action="store_true", help="Fast preview preset")
    a = ap.parse_args()

    if not a.spec and not a.demo_india_icmr:
        sys.exit("Pass --spec <spec.json> or --demo-india-icmr")

    proj = pathlib.Path(a.project).resolve()
    spec = json.loads(pathlib.Path(a.spec).read_text(encoding="utf-8")) if a.spec else json.loads(json.dumps(DEMO_INDIA_ICMR_SPEC))

    vo_m4a = _write_soft_bed_or_voice(proj, spec, use_aegis_tts=a.tts)
    _write_project_files(proj, spec)

    py = sys.executable
    if (proj / "map.json").exists():
        subprocess.run([py, str(HERE / "make_map.py"), "--project", str(proj)], check=True)
    subprocess.run([py, str(HERE / "prep_assets.py"), "--project", str(proj)], check=True)
    subprocess.run([py, str(HERE / "render.py"), "--project", str(proj), "--cues"], check=True)
    subprocess.run([py, str(HERE / "build_sfx.py"), "--project", str(proj)], check=True)

    mix_m4a = proj / "audio" / "mix.m4a"
    subprocess.run(
        [
            py, str(HERE / "mix_soundtrack.py"),
            "--project", str(proj),
            "--voice", str(vo_m4a),
            "--out", str(mix_m4a),
        ],
        check=True,
    )

    out_mp4 = pathlib.Path(a.out).resolve() if a.out else (proj / "out" / "reel_9x16.mp4")
    srt_path = out_mp4.with_suffix(".srt")
    render_cmd = [
        py, str(HERE / "render.py"),
        "--project", str(proj),
        "--size", a.size,
        "--captions", a.captions,
        "--srt", str(srt_path),
        "--audio", str(mix_m4a),
        "--out", str(out_mp4),
    ]
    if a.fast:
        render_cmd.append("--fast")
    subprocess.run(render_cmd, check=True)

    # Generate 4-beat visual verification contact grid (2x2), sampling near beat payoff so highlights & stamps show
    segs = spec["segments"]
    probe_ts = ",".join(f"{float(s['end']) - 0.28:.2f}" for s in segs[:4])
    subprocess.run(
        [
            py, str(HERE / "render.py"),
            "--project", str(proj),
            "--size", a.size,
            "--captions", a.captions,
            "--probe", probe_ts,
        ],
        check=True,
    )
    probes = sorted((proj / "out" / "probe").glob("t*.png"))[:4]
    if probes:
        imgs = [Image.open(p).convert("RGB") for p in probes]
        tw, th = imgs[0].width // 2, imgs[0].height // 2
        grid = Image.new("RGB", (tw * 2, th * 2), (10, 12, 18))
        for idx, im in enumerate(imgs):
            grid.paste(im.resize((tw, th), Image.LANCZOS), ((idx % 2) * tw, (idx // 2) * th))
        grid_path = out_mp4.parent / "reel_9x16_4beat_grid.jpg"
        grid.save(grid_path, quality=90)
        print(f"wrote 4-beat verification grid: {grid_path}")


if __name__ == "__main__":
    main()
