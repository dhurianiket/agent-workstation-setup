#!/usr/bin/env python3
"""
Aegis v18.2 23-Engine Zero-Drift ProTransitionCraft & Script-Matched B-Roll Hybrid Master Studio
Flagship Showcase Run: 2027-01-01_slot04_vitd3-b12-magnesium-fat-absorption-metformin-v182

Showcases all v18.2 breakthroughs in one unified <85s 1080x1920 @ 30fps BT.709 Master Reel:
  - 6 Living Flow ULTRA Veo 3.1 - Lite 8s 1080x1920 Cinema B-Rolls (B01, B04, B07, B09, B12, B14)
  - B02: cinematic-film 9:16 Albers India Vitamin D Deficiency GeoMap (80%-90%, PMC6060930)
  - B03: papercraft 0.8.1 3D Hinged Pop-Up Cardstock Indian Balcony & Window-Glass UVB Block Diorama
  - B05: Manim Community 0.22.1 1080x1920 Vector Tufts +32% Fat-Meal Pharmacokinetics Curve (200ms visual lead)
  - B06: anidoodle 0.10.2 (--blur auto) Self-Drawing Cyanotype Blueprint Mg2+ Enzyme Activation Pathway
  - B08: Warm-Cream Snell's-Law Refractive Optical Glass NIH 25(OH)D Diagnostic Scale
  - B10: cinematic-film 9:16 NIH ODS Clinical PaperDoc Word-Locked Yellow Highlighter Swipes + Rubber Stamp
  - B11: Jolteon Apple Metal 3 (64spp + CC0 Poly Haven studio_small_09_1k.hdr) 8-Angle 3D Turntable
  - B13: Cinetic + Hallmark Anti-Slop 4-Step Saveable Checklist + rembg Floating RGBA 3D Prop Badge + COMMENT "REPORT"
  - 13 Live-Handle 0.48-0.54s 2-Layer ProTransitionCraft VFX Transitions (untorn Layer-2 HUD & y=1412px Karaoke)
  - Sample-Locked 0.000s-Drift Per-Clip faster-whisper + 0.00..1.48s Dry Vocal Hook + Vocal-Pocket 48 kHz SFX + Bespoke Lyria 4 (-14.0 LUFS)
"""
from __future__ import annotations

import argparse
import json
import math
import shutil
import subprocess
import sys
import wave
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

STUDIO = Path(os.path.abspath("./aegis-reels-studio"))
DEFAULT_RUN_DIR = STUDIO / "daily_runs" / "2027-01-01_slot04_vitd3-b12-magnesium-fat-absorption-metformin-v182"
CF_SCRIPTS = Path("$STUDIO_VOLUME/antigravity workspace /aniket /.agents/skills/cinematic-film/scripts")
FONTS_DIR = STUDIO / "engines" / "aegis_premium_stage_v15" / "fonts"
SFX_DIR = STUDIO / "assets" / "sfx"
PY = "~/.miniforge_ssd_link/bin/python3"
FFMPEG = "~/.miniforge_ssd_link/bin/ffmpeg"
FFPROBE = "~/.miniforge_ssd_link/bin/ffprobe"

W, H, FPS, SR = 1080, 1920, 30, 48000
VISUAL_LEAD_SEC = 6.0 / FPS  # 200ms (6-frame) talking-head-b-roll visual context lead!

TRANSITIONS: List[Tuple[str, float, str, float, str]] = [
    ("zoom_punch_portal", 0.50, "whoosh_fast.wav", 0.17, "circleopen"),
    ("whip_pan_left", 0.48, "whip_whoosh.wav", 0.16, "slideleft"),
    ("optical_iris_portal", 0.52, "whoosh_fast.wav", 0.16, "circleopen"),
    ("refractive_glass_prism_wipe", 0.50, "scene_wipe.wav", 0.15, "wiperight"),
    ("whip_pan_right", 0.48, "whip_whoosh.wav", 0.16, "slideright"),
    ("zoom_punch_portal", 0.50, "whoosh_fast.wav", 0.16, "radial"),
    ("refractive_glass_prism_wipe", 0.50, "scene_wipe.wav", 0.15, "wipeleft"),
    ("whip_pan_left", 0.48, "whip_whoosh.wav", 0.16, "slideleft"),
    ("vertical_film_push", 0.48, "whoosh_fast.wav", 0.16, "smoothup"),
    ("optical_iris_portal", 0.52, "whoosh_fast.wav", 0.16, "circleopen"),
    ("whip_pan_right", 0.48, "whip_whoosh.wav", 0.16, "slideright"),
    ("vertical_film_push", 0.48, "scene_wipe.wav", 0.15, "smoothup"),
    ("rack_focus_pull", 0.54, "whoosh_fast.wav", 0.14, "fadeblack"),
]

BEAT_HUD: List[Tuple[str, str, str, bool, bool]] = [
    ("01 · THE 60K WATER TRAP", "Empty-Stomach Water Wastes 32% Vitamin D3", "#f59e0b", False, True),
    ("02 · INDIA 80–90% GAP", "", "#f59e0b", False, False),
    ("03 · 3D PAPERCRAFT UVB", "Window Glass Blocks ~100% UVB Rays (NIH)", "#fbbf24", False, True),
    ("04 · FAT-SOLUBLE MICELLE", "Vitamin D Dissolves In Healthy Fat, Not Water", "#2dd4bf", False, True),
    ("05 · MANIM TUFTS CURVE", "", "#2dd4bf", False, False),
    ("06 · ANIDOODLE MG2+ LOCK", "", "#38bdf8", False, False),
    ("07 · BONE & MUSCLE ATP", "Low Magnesium Leaves Vitamin D Inactive", "#34d399", False, True),
    ("08 · NIH 25(OH)D SCALE", "", "#dc2626", True, False),
    ("MEERA · METFORMIN & PPI", "Diabetes & Acidity Pills Deplete Vitamin B12", "#fbbf24", False, True),
    ("MEERA · NIH B12 & 60K RULE", "", "#fbbf24", False, False),
    ("11 · METAL 3 + HDRI LABS", "", "#2dd4bf", False, False),
    ("12 · ₹0 DAILY SUN + FAT", "Step 1 Open Sun · Step 2 Curd/Nuts · Step 3 Seeds", "#34d399", False, True),
    ("13 · SAVE & COMMENT REPORT", "", "#2dd4bf", False, False),
    ("14 · SHARE WITH PARENTS", "Forward To Family Group & Metformin Users", "#fbbf24", False, True),
]

VEO_FILES: Dict[int, str] = {
    0: "V01_vitd3_capsule_empty_water_trap.mp4",
    3: "V04_fat_soluble_lipid_micelle_glow.mp4",
    6: "V07_magnesium_enzyme_bone_activation.mp4",
    8: "V09_metformin_ppi_ruby_b12_nerve_flicker.mp4",
    11: "V12_morning_sun_curd_almonds_seeds_bowl.mp4",
    13: "V14_family_vitd3_b12_crystal_shield.mp4",
}


# Import shared low-level signal/transition primitives cleanly from v181_protransition_hybrid_engine
sys.path.insert(0, str(STUDIO / "scripts"))
from v181_protransition_hybrid_engine import (  # type: ignore
    align_clip_words_whisper,
    apply_snells_optical_glass,
    clamp,
    clamp_int,
    decode_mp4_to_frames,
    draw_hud_rgba,
    ffprobe_dur,
    fit_font,
    hex_rgba,
    load_fonts,
    load_pcm_stereo_48k,
    make_edge_scrim,
    out3,
    render_pro_transition_frame,
    write_pcm_stereo_48k,
)


def render_cf_b02_india_vitd_map(proj: Path, render_dur: float, seg_words: List[Dict[str, Any]], seg_origin_sec: float) -> Tuple[Path, float]:
    """B02 cinematic-film 9:16 Albers India Vitamin D Deficiency Map (80%-90%, Aparna et al. PMC6060930)."""
    if proj.exists():
        shutil.rmtree(proj)
    (proj / "assets" / "photos").mkdir(parents=True)
    (proj / "audio").mkdir(parents=True)

    rel_words = [
        {
            "word": w["word"],
            "start": round(max(0.0, w["start"] - seg_origin_sec), 3),
            "end": round(max(0.05, w["end"] - seg_origin_sec), 3),
        }
        for w in seg_words
    ]
    # 6-frame (200ms) visual context lead before "80" / "90%"
    t_card = 1.6
    for rw in rel_words:
        if "80" in rw["word"] or "90" in rw["word"]:
            t_card = max(0.35, rw["start"] - VISUAL_LEAD_SEC)
            break

    timing = {
        "total_duration": round(render_dur, 3),
        "segments": [
            {
                "id": "B02",
                "speaker": "aniket",
                "start": 0.0,
                "end": round(max(1.0, render_dur - 0.05), 3),
                "caption": "Indian studies review mein 80 se 90% Bharatiya adults mein Vitamin D ki kami paayi gayi!",
                "vo": "Indian studies review mein 80 se 90% Bharatiya adults mein Vitamin D ki kami paayi gayi!",
                "words": rel_words,
            }
        ],
    }
    (proj / "audio" / "timing.json").write_text(json.dumps(timing, indent=2), encoding="utf-8")
    (proj / "photos.json").write_text(json.dumps({"grade": "natural", "photos": []}, indent=2), encoding="utf-8")

    map_json = {
        "maps": [
            {
                "name": "india",
                "source": "https://cdn.jsdelivr.net/npm/world-atlas@2/countries-50m.json",
                "object": "countries",
                "projection": {"type": "albers", "lon0": 79.0, "lat0": 22.2, "p1": 12.0, "p2": 30.0},
                "keep": ["India"],
                "neighbors": {
                    "source": "https://cdn.jsdelivr.net/npm/world-atlas@2/countries-50m.json",
                    "object": "countries",
                    "keep": ["Pakistan", "Nepal", "Bangladesh", "Sri Lanka", "Bhutan", "Myanmar", "China"],
                    "dark": ["Pakistan", "China", "Myanmar"],
                    "clip": [66.0, 5.0, 98.0, 37.5],
                },
                "frame": [67.0, 6.0, 97.5, 36.5],
                "places": {
                    "New Delhi": [28.6139, 77.2090],
                    "Jaipur": [26.9124, 75.7873],
                    "Mumbai": [19.0760, 72.8777],
                    "Pune": [18.5204, 73.8567],
                    "Bengaluru": [12.9716, 77.5946],
                    "Chennai": [13.0827, 80.2707],
                    "Hyderabad": [17.3850, 78.4867],
                    "Kolkata": [22.5726, 88.3639],
                },
            }
        ]
    }
    (proj / "map.json").write_text(json.dumps(map_json, indent=2), encoding="utf-8")

    scene_py = f'''"""B02 9:16 Albers India Vitamin D Epidemic Map (Aparna et al., JFMPC 2018, PMC6060930)."""
from engine import BigText, Card, Film, GeoMap, MUSTARD, RED, RegionFill, Route, RUST, TEAL, WHITE, XMarker

def build_film(doc):
    film = Film(doc.duration, fps=30, look="aegis_dark")
    film.fade_in = 0.0
    film.fade_out = 0.0
    cx, cy = 0.0, 0.0

    gmap = film.add(GeoMap(doc.map("india"), K=5450, origin=(cx, cy - 540), look="explainer", t_in=-1))
    film.add(RegionFill(gmap, ["India"], MUSTARD, t_in=0.18, to_rgb=RUST, t_change=1.65))
    film.add(BigText("INDIA VITAMIN D EPIDEMIC", cx, cy - 2280, 162, t_in=0.08, rgb=WHITE, bar=RED, bar_h=0.92, grunge=False))

    cities = [
        ("New Delhi", "right"),
        ("Jaipur", "left"),
        ("Mumbai", "left"),
        ("Pune", "right"),
        ("Bengaluru", "left"),
        ("Chennai", "right"),
        ("Hyderabad", "right"),
        ("Kolkata", "left"),
    ]
    for idx, (cname, side) in enumerate(cities):
        px, py = gmap.place(cname)
        film.add(XMarker(px, py, label=cname.upper(), t_in=0.24 + idx * 0.19, side=side, size=0.96, label_size=68))

    corridor = [
        ("New Delhi", "Jaipur"),
        ("Jaipur", "Mumbai"),
        ("Mumbai", "Pune"),
        ("Pune", "Bengaluru"),
        ("Bengaluru", "Chennai"),
        ("Chennai", "Hyderabad"),
        ("Hyderabad", "Kolkata"),
    ]
    for r_i, (pa, pb) in enumerate(corridor):
        film.add(Route(gmap.place(pa), gmap.place(pb), t_in=0.34 + r_i * 0.22, dur=0.42, width=11, rgb=(255, 248, 225)))

    film.add(
        Card(
            cx, cy + 1050, w=2920, h=660, t_in={t_card:.3f},
            title="80% – 90% INDIANS DEFICIENT",
            lines=["All-India Epidemiological Review · JFMPC (PMC6060930)"],
            rgb=(14, 22, 36), text_rgb=(248, 250, 252), accent=TEAL,
            title_size=124, body_size=72,
        )
    )

    film.reel_shot(0.0, cx, cy - 210, zoom=0.86)
    film.reel_shot(doc.duration, cx, cy - 140, zoom=0.93)
    return film
'''
    (proj / "scene.py").write_text(scene_py, encoding="utf-8")
    subprocess.check_call([PY, str(CF_SCRIPTS / "make_map.py"), "--project", str(proj)])
    subprocess.check_call([PY, str(CF_SCRIPTS / "prep_assets.py"), "--project", str(proj)])
    out_mp4 = proj / "out" / "b02_vitd_map_raw.mp4"
    subprocess.check_call([PY, str(CF_SCRIPTS / "render.py"), "--project", str(proj), "--size", "1080x1920", "--captions", "none", "--out", str(out_mp4)])
    return out_mp4, seg_origin_sec + t_card


def render_cf_b10_nih_b12_doc(proj: Path, render_dur: float, seg_words: List[Dict[str, Any]], seg_origin_sec: float) -> Tuple[Path, Tuple[float, float, float]]:
    """B10 cinematic-film 9:16 NIH ODS Vitamin B12 (<200 pg/mL) & 60K D3 Toxicity PaperDoc + Stamp."""
    if proj.exists():
        shutil.rmtree(proj)
    (proj / "assets" / "photos").mkdir(parents=True)
    (proj / "audio").mkdir(parents=True)

    rel_words = [
        {
            "word": w["word"],
            "start": round(max(0.0, w["start"] - seg_origin_sec), 3),
            "end": round(max(0.05, w["end"] - seg_origin_sec), 3),
        }
        for w in seg_words
    ]
    t_200, t_nerve, t_60k = 1.25, 3.25, 5.45
    for rw in rel_words:
        wl = rw["word"].lower().strip(".,!?")
        if "200" in wl:
            t_200 = max(0.30, rw["start"])
        elif "nerves" in wl or "jhanjhanati" in wl:
            t_nerve = max(t_200 + 0.85, rw["start"])
        elif "60k" in wl or "calcium" in wl:
            t_60k = max(t_nerve + 0.85, rw["start"])

    t_stamp = min(render_dur - 0.85, t_60k + 0.35)

    timing = {
        "total_duration": round(render_dur, 3),
        "segments": [
            {
                "id": "B10",
                "speaker": "meera",
                "start": 0.0,
                "end": round(max(1.0, render_dur - 0.05), 3),
                "caption": "NIH alert: B12 200 pg/mL se girne par nerves jhanjhanati hain, aur bina test mahino tak 60K calcium badhata hai!",
                "vo": "NIH alert: B12 200 pg/mL se girne par nerves jhanjhanati hain, aur bina test mahino tak 60K calcium badhata hai!",
                "words": rel_words,
            }
        ],
    }
    (proj / "audio" / "timing.json").write_text(json.dumps(timing, indent=2), encoding="utf-8")
    (proj / "photos.json").write_text(json.dumps({"grade": "natural", "photos": []}, indent=2), encoding="utf-8")

    scene_py = f'''"""B10 9:16 NIH ODS Vitamin B12 & Vitamin D Safety PaperDoc Highlighter Swipe + Stamp."""
from engine import BigText, Film, PaperDoc, PenMark, RED, Stamp, WHITE

def build_film(doc):
    film = Film(doc.duration, fps=30, look="aegis_dark")
    film.fade_in = 0.0
    film.fade_out = 0.0
    res = doc.res()
    cx, cy = 0.0, 0.0

    film.add(BigText("NIH B12 & 60K SAFETY RULE", cx, cy - 2120, 160, t_in=0.08, rgb=WHITE, bar=RED, bar_h=0.92, grunge=False))

    sentence = "Metformin and PPIs lower serum B12 below 200 pg/mL causing peripheral nerve tingling, while unchecked 60,000 IU Vitamin D raises blood calcium."
    pdoc = film.add(
        PaperDoc(
            cx, cy - 480, w=2640, h=2720, rot=-1.1, t_in=0.10,
            header=[
                ("NIH OFFICE OF DIETARY SUPPLEMENTS", 38, "mono"),
                ("Vitamin B12 & Vitamin D Clinical Fact Sheet", 50, "serif"),
            ],
            rows=15,
            sentence=sentence,
            sentence_row=4,
            sentence_size=75,
            row_start=0.26,
        )
    )

    for s_i, ((sx, sy), sw) in enumerate(pdoc.phrase_spans(res, "serum B12 below 200 pg/mL")):
        film.add(PenMark("highlight", sx, sy + 18, sw + 30, 0, t_in={t_200:.3f} + s_i * 0.16, dur=0.32, width=74, rot=-1.1))

    for s_i, ((sx, sy), sw) in enumerate(pdoc.phrase_spans(res, "peripheral nerve tingling")):
        film.add(PenMark("highlight", sx, sy + 18, sw + 30, 0, t_in={t_nerve:.3f} + s_i * 0.16, dur=0.32, width=74, rot=-1.1))

    for s_i, ((sx, sy), sw) in enumerate(pdoc.phrase_spans(res, "unchecked 60,000 IU Vitamin D raises blood calcium")):
        film.add(PenMark("highlight", sx, sy + 18, sw + 30, 0, t_in={t_60k:.3f} + s_i * 0.16, dur=0.32, width=74, rot=-1.1))

    film.add(Stamp("NIH ODS ALERT", cx + 330, cy + 440, size=172, rot=-8.5, t_in={t_stamp:.3f}, rgb=(184, 28, 24)))

    film.reel_shot(0.0, cx, cy - 210, zoom=0.98)
    film.reel_shot(doc.duration, cx, cy - 160, zoom=1.08)
    return film
'''
    (proj / "scene.py").write_text(scene_py, encoding="utf-8")
    subprocess.check_call([PY, str(CF_SCRIPTS / "prep_assets.py"), "--project", str(proj)])
    out_mp4 = proj / "out" / "b10_nih_doc_raw.mp4"
    subprocess.check_call([PY, str(CF_SCRIPTS / "render.py"), "--project", str(proj), "--size", "1080x1920", "--captions", "none", "--out", str(out_mp4)])
    return out_mp4, (seg_origin_sec + t_200, seg_origin_sec + t_nerve, seg_origin_sec + t_stamp)


def render_b08_vitd_optical_glass_frame(lt: float, dur: float, fonts: Dict[str, Any]) -> Image.Image:
    im = Image.new("RGB", (W, H), (249, 244, 233))
    d = ImageDraw.Draw(im)
    for gx in range(36, W, 36):
        for gy in range(36, H, 36):
            d.point((gx, gy), fill=(214, 206, 190))

    lead = "Official NIH ODS Serum 25(OH)D Scale"
    lw = d.textlength(lead, font=fonts["label_lg"])
    d.text((W // 2 - lw // 2, 248), lead, font=fonts["label_lg"], fill=(55, 65, 81))
    key_txt = "20 – 50  ng/mL"
    f_key = fit_font(fonts["anton_path"], key_txt, 108, 920)
    kw = d.textlength(key_txt, font=f_key)
    d.text((W // 2 - kw // 2, 314), key_txt, font=f_key, fill=(20, 21, 24))

    cx0, cy0, cx1, cy1 = 84, 535, W - 84, 1238
    d.rounded_rectangle([cx0 + 8, cy0 + 14, cx1 + 8, cy1 + 14], radius=28, fill=(225, 218, 204))
    d.rounded_rectangle([cx0, cy0, cx1, cy1], radius=28, fill=(255, 255, 255), outline=(212, 205, 192), width=3)
    d.text((cx0 + 42, cy0 + 38), "NIH ODS · 25-HYDROXYVITAMIN D THRESHOLDS", font=fonts["glyph_md"], fill=(185, 28, 28))
    f_ct = fit_font(str(FONTS_DIR / "AnekLatin-Bold.ttf"), "Serum 25(OH)D Blood Report Zones (ng/mL)", 42, (cx1 - cx0) - 84)
    d.text((cx0 + 42, cy0 + 84), "Serum 25(OH)D Blood Report Zones (ng/mL)", font=f_ct, fill=(17, 24, 39))

    zones = [
        {"label": "DEFICIENT", "range": "< 12", "bg": "#fee2e2", "fg": "#991b1b", "border": "#ef4444", "w": 0.31},
        {"label": "ADEQUATE", "range": "20–50", "bg": "#dcfce7", "fg": "#166534", "border": "#22c55e", "w": 0.38},
        {"label": "TOXICITY", "range": "> 100", "bg": "#fef3c7", "fg": "#92400e", "border": "#f59e0b", "w": 0.31},
    ]
    zx = cx0 + 42
    total_zw = (cx1 - cx0) - 84
    zy0, zy1 = cy0 + 182, cy0 + 384
    prog = clamp((lt + VISUAL_LEAD_SEC) / max(0.5, dur))
    for zi, z in enumerate(zones):
        zw = int(total_zw * z["w"]) - 12
        lit = (zi == 1 and prog < 0.38) or (zi == 0 and 0.38 <= prog < 0.72) or (zi == 2 and prog >= 0.72)
        d.rounded_rectangle([zx, zy0, zx + zw, zy1], radius=20, fill=hex_rgba(z["bg"])[:3], outline=hex_rgba(z["border"])[:3], width=7 if lit else 3)
        d.text((zx + 18, zy0 + 26), z["label"], font=fonts["glyph"], fill=hex_rgba(z["fg"])[:3])
        f_rg = fit_font(fonts["anton_path"], z["range"], 54, zw - 28)
        d.text((zx + 18, zy0 + 84), z["range"], font=f_rg, fill=(15, 23, 42))
        zx += int(total_zw * z["w"]) + 6

    d.rounded_rectangle([cx0 + 42, cy0 + 442, cx1 - 42, cy1 - 40], radius=22, fill=(24, 24, 27))
    d.text((cx0 + 70, cy0 + 472), "12–20 ng/mL = INADEQUATE GREY ZONE", font=fonts["glyph_md"], fill=(250, 204, 21))
    f_sub = fit_font(str(FONTS_DIR / "AnekLatin-Bold.ttf"), "Never take 60,000 IU weekly for months without retesting!", 31, (cx1 - cx0) - 140)
    d.text((cx0 + 70, cy0 + 518), "Never take 60,000 IU weekly for months without retesting!", font=f_sub, fill=(248, 250, 252))
    d.text((cx0 + 70, cy0 + 568), "Source: NIH Office of Dietary Supplements (1 ng/mL = 2.5 nmol/L)", font=fonts["body"], fill=(148, 163, 184))

    d.rounded_rectangle([84, 1575, W - 84, 1735], radius=22, fill=(24, 27, 34))
    d.text((122, 1602), "UNIT CHECK · ng/mL vs nmol/L ON INDIAN LABS", font=fonts["glyph"], fill=(45, 212, 191))
    f_bt = fit_font(str(FONTS_DIR / "AnekLatin-Bold.ttf"), "20 ng/mL equals 50 nmol/L — check unit column on report!", 28, W - 244)
    d.text((122, 1644), "20 ng/mL equals 50 nmol/L — check unit column on report!", font=f_bt, fill=(241, 245, 249))

    # Lens follows spoken order: 20 ng/mL (center) -> <12 (left) -> >100 (right)
    if prog < 0.34:
        gx = 540.0
    elif prog < 0.46:
        gx = 540.0 + (252.0 - 540.0) * out3((prog - 0.34) / 0.12)
    elif prog < 0.68:
        gx = 252.0
    elif prog < 0.80:
        gx = 252.0 + (828.0 - 252.0) * out3((prog - 0.68) / 0.12)
    else:
        gx = 828.0
    gy = 822.0 + math.sin(lt * 2.2) * 8.0
    return apply_snells_optical_glass(im, gx, gy, radius=134.0, zoom=1.36)


def render_b11_metal3_hdri_frame(lt: float, dur: float, turntable_imgs: List[Image.Image], fonts: Dict[str, Any]) -> Image.Image:
    t_g = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None, None]
    grad = (np.array((7, 15, 26), dtype=np.float32) * (1.0 - t_g) + np.array((4, 8, 14), dtype=np.float32) * t_g).astype(np.uint8)
    im = Image.fromarray(np.broadcast_to(grad, (H, W, 3)).copy(), "RGB")

    u = clamp(lt / max(0.2, dur - 0.05)) * (len(turntable_imgs) - 1)
    i0 = int(math.floor(u))
    i1 = min(len(turntable_imgs) - 1, i0 + 1)
    frac = u - i0
    r3d = turntable_imgs[i0] if (frac < 0.01 or i0 == i1) else Image.blend(turntable_imgs[i0], turntable_imgs[i1], frac)

    hero_sz = 940
    r_scaled = r3d.resize((hero_sz, hero_sz), Image.Resampling.LANCZOS)
    im.paste(r_scaled, ((W - hero_sz) // 2, 185))

    d = ImageDraw.Draw(im, "RGBA")
    for yy in range(185, 275):
        a = int(235 * (1.0 - (yy - 185) / 90.0))
        d.line([(0, yy), (W, yy)], fill=(7, 14, 24, a))
    for yy in range(975, 1130):
        a = int(250 * ((yy - 975) / 155.0))
        d.line([(0, yy), (W, yy)], fill=(5, 9, 16, a))

    lead = "Smart Fatigue & Nerve Tingling Panel"
    lw = d.textlength(lead, font=fonts["label_md"])
    d.text((W // 2 - lw // 2, 214), lead, font=fonts["label_md"], fill=(148, 226, 213, 245))
    f_key = fit_font(fonts["anton_path"], "3-NUTRIENT LAB CHECK", 82, 900)
    kw = d.textlength("3-NUTRIENT LAB CHECK", font=f_key)
    d.text((W // 2 - kw // 2, 254), "3-NUTRIENT LAB CHECK", font=f_key, fill=(248, 250, 252, 255))

    # 6-frame (200ms) visual context lead on card entrances!
    t_eff = lt + VISUAL_LEAD_SEC
    cards = [
        ("01", "25-OH VITAMIN D", "Target >= 20–30 ng/mL · Retest Before Repeat 60K", "#f59e0b", 0.25),
        ("02", "SERUM VITAMIN B12", "Critical On Metformin / PPIs (< 200 pg/mL Alert)", "#fb7185", 1.15),
        ("03", "CALCIUM & MAGNESIUM", "Mg2+ Unlocks D3 · Serum Ca Guards Against Overdose", "#2dd4bf", 2.05),
    ]
    for idx, (num, title, desc, col, t_appear) in enumerate(cards):
        p = out3((t_eff - t_appear) / 0.40)
        if p <= 0.02:
            continue
        cy = 930 + idx * 124 + int((1.0 - p) * 24)
        c_rgba = hex_rgba(col, int(240 * p))
        d.rounded_rectangle([82, cy, W - 82, cy + 108], radius=20, fill=(10, 18, 30, int(238 * p)), outline=c_rgba, width=3)
        d.rounded_rectangle([104, cy + 22, 174, cy + 86], radius=14, fill=c_rgba)
        d.text((120, cy + 36), num, font=fonts["label_md"], fill=(6, 14, 22, int(255 * p)))
        f_t = fit_font(str(FONTS_DIR / "AnekLatin-Bold.ttf"), title, 32, 740)
        d.text((196, cy + 16), title, font=f_t, fill=(255, 255, 255, int(255 * p)))
        f_d = fit_font(str(FONTS_DIR / "InterDisplay-Regular.otf"), desc, 23, 740)
        d.text((196, cy + 60), desc, font=f_d, fill=(203, 213, 225, int(255 * p)))

    return im


def render_b13_cinetic_checklist_cta_frame(lt: float, dur: float, cutout_rgba: Image.Image, fonts: Dict[str, Any]) -> Image.Image:
    t_g = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None, None]
    grad = (np.array((8, 18, 30), dtype=np.float32) * (1.0 - t_g) + np.array((5, 9, 16), dtype=np.float32) * t_g).astype(np.uint8)
    im = Image.fromarray(np.broadcast_to(grad, (H, W, 3)).copy(), "RGB").convert("RGBA")
    d = ImageDraw.Draw(im, "RGBA")

    lead = "Save karo 4-step absorption playbook"
    d.text((78, 238), lead, font=fonts["label_lg"], fill=(226, 232, 240, 245))
    f_key = fit_font(fonts["anton_path"], "COMMENT  \"REPORT\"", 96, 760)
    d.text((78, 298), "COMMENT  \"REPORT\"", font=f_key, fill=(250, 204, 21, 255))

    # Floating rembg RGBA 3D hero cutout badge top-right with gentle levitation!
    bob_y = int(round(math.sin(lt * 3.0) * 8.0))
    badge_sz = 230
    cut_sm = cutout_rgba.resize((badge_sz, badge_sz), Image.Resampling.LANCZOS)
    im.alpha_composite(cut_sm, (W - badge_sz - 42, 228 + bob_y))

    cx0, cy0, cx1, cy1 = 76, 488, W - 76, 1272
    d.rounded_rectangle([cx0, cy0, cx1, cy1], radius=28, fill=(9, 17, 28, 244), outline=(45, 212, 191, 215), width=3)
    d.text((cx0 + 38, cy0 + 34), "AEGIS HEALTH AI · VITAMIN D3 + B12 PLAYBOOK", font=fonts["glyph_md"], fill=(45, 212, 191))
    f_ct = fit_font(str(FONTS_DIR / "AnekLatin-Bold.ttf"), "4-Rule Indian Absorption & Safety Checklist", 38, (cx1 - cx0) - 76)
    d.text((cx0 + 38, cy0 + 76), "4-Rule Indian Absorption & Safety Checklist", font=f_ct, fill=(255, 255, 255))

    t_eff = lt + VISUAL_LEAD_SEC
    steps = [
        ("STEP 1", "Take D3 With Curd, Milk, Ghee Or Nuts", "Tufts trial: +32% peak absorption vs water", "#f59e0b", 0.18),
        ("STEP 2", "Direct Outdoor Sun (Not Window Glass)", "Window glass blocks ~100% UVB rays (NIH)", "#fbbf24", 0.54),
        ("STEP 3", "Pair Natural Magnesium Foods Daily", "Pumpkin seeds, almonds & palak unlock D3", "#34d399", 0.90),
        ("STEP 4", "On Metformin / PPI? Check B12 & 25(OH)D", "Guard <200 pg/mL B12 & avoid blind 60K", "#38bdf8", 1.26),
    ]
    for idx, (clk, title, sub, col, t_in) in enumerate(steps):
        sp = out3((t_eff - t_in) / 0.36)
        if sp <= 0.02:
            continue
        sy = cy0 + 146 + idx * 124
        c_rgba = hex_rgba(col, int(255 * sp))
        d.rounded_rectangle([cx0 + 36, sy, cx1 - 36, sy + 108], radius=18, fill=(16, 28, 46, int(242 * sp)), outline=c_rgba, width=3)
        d.rounded_rectangle([cx0 + 52, sy + 24, cx0 + 166, sy + 84], radius=12, fill=c_rgba)
        f_clk = fit_font(str(FONTS_DIR / "SpaceMono-Bold.ttf"), clk, 23, 98)
        clkw = d.textlength(clk, font=f_clk)
        d.text((cx0 + 109 - clkw // 2, sy + 38), clk, font=f_clk, fill=(6, 14, 22, int(255 * sp)))
        f_t = fit_font(str(FONTS_DIR / "AnekLatin-Bold.ttf"), title, 29, (cx1 - cx0) - 236)
        d.text((cx0 + 184, sy + 16), title, font=f_t, fill=(255, 255, 255, int(255 * sp)))
        f_s = fit_font(str(FONTS_DIR / "InterDisplay-Regular.otf"), sub, 23, (cx1 - cx0) - 236)
        d.text((cx0 + 184, sy + 60), sub, font=f_s, fill=(203, 213, 225, int(245 * sp)))

    pulse = 0.92 + 0.08 * math.sin(lt * 6.0)
    d.rounded_rectangle([cx0 + 36, cy1 - 98, cx1 - 36, cy1 - 26], radius=20, fill=(45, 212, 191, int(255 * pulse)))
    cta_txt = "COMMENT \"REPORT\" · aegishealthai.co.in/tools"
    f_cta = fit_font(str(FONTS_DIR / "AnekLatin-Bold.ttf"), cta_txt, 33, (cx1 - cx0) - 108)
    ctaw = d.textlength(cta_txt, font=f_cta)
    d.text((W // 2 - ctaw // 2, cy1 - 80), cta_txt, font=f_cta, fill=(6, 16, 24, 255))

    return im.convert("RGB")


def build_v182_rembg_poster_bg(v01_mp4: Path, cutout_png: Path, out_bg: Path) -> Path:
    """Builds a rich dark-cinema 1080x1920 poster backdrop compositing V01 cinema + floating rembg RGBA 3D hero cutout!"""
    tmp_top = out_bg.parent / "_tmp_v01_poster.png"
    subprocess.check_call([FFMPEG, "-y", "-v", "error", "-ss", "1.4", "-i", str(v01_mp4), "-frames:v", "1", str(tmp_top)])

    base = Image.open(tmp_top).convert("RGB").resize((W, H), Image.Resampling.LANCZOS).convert("RGBA")
    # Darken center pocket y=30%..68% for high-contrast Anton typography while floating rembg 3D props below y=1180px!
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    for y in range(H):
        u = y / float(H)
        if 0.26 <= u <= 0.72:
            a = int(156 * math.sin(math.pi * (u - 0.26) / 0.46) ** 0.75)
        elif u > 0.72:
            a = int(165 * ((u - 0.72) / 0.28))
        else:
            a = int(70 * (1.0 - u / 0.26))
        od.line([(0, y), (W, y)], fill=(5, 10, 20, clamp_int(a)))
    base = Image.alpha_composite(base, ov)

    cut = Image.open(cutout_png).convert("RGBA").resize((760, 760), Image.Resampling.LANCZOS)
    base.alpha_composite(cut, ((W - 760) // 2, 1135))

    out_bg.parent.mkdir(parents=True, exist_ok=True)
    base.convert("RGB").save(out_bg, "JPEG", quality=94)
    tmp_top.unlink(missing_ok=True)
    return out_bg


def run_master(run_dir: Path) -> None:
    from faster_whisper import WhisperModel
    sys.path.insert(0, "~/.gemini/antigravity/brain/fe9def05-3679-40b7-9bd1-a8f800469607/scratch")
    from build_dec30_scripts_and_audio import build_viral_poster  # type: ignore

    manifest = json.loads((run_dir / "reel_manifest.json").read_text(encoding="utf-8"))
    timing_path = run_dir / "lemo_film" / "voices" / "timing.json"
    timing = json.loads(timing_path.read_text(encoding="utf-8")) if timing_path.is_file() else {"cues": [{} for _ in manifest["clips"]]}
    veo_dir = run_dir / "veo_clips"
    voices_dir = run_dir / "lemo_film" / "voices"
    assets_dir = run_dir / "05_assets"
    assets_dir.mkdir(parents=True, exist_ok=True)

    work = run_dir / "_v182_build"
    if work.exists():
        shutil.rmtree(work)
    (work / "vo_clips").mkdir(parents=True)

    # ==========================================================================
    # STEP 1: SAMPLE-ACCURATE PER-CLIP VOICE ASSEMBLY + PER-CLIP WHISPER (0.000s DRIFT)
    # ==========================================================================
    n_beats = len(manifest["clips"])
    assert n_beats == 14
    tempo = 1.155
    gap_sec = 0.12
    outro_tail_sec = 0.36
    gap_samples = int(round(gap_sec * SR))
    half_gap_samples = gap_samples // 2

    cached_cw_path = run_dir / "captions_words.json"
    cached_by_clip: Dict[str, List[Dict[str, Any]]] = {}
    if cached_cw_path.is_file():
        try:
            cw_data = json.loads(cached_cw_path.read_text(encoding="utf-8"))
            for wobj in cw_data.get("words") or []:
                cached_by_clip.setdefault(wobj.get("clip_code", ""), []).append(wobj)
        except Exception:
            cached_by_clip = {}

    whisper_model = None if cached_by_clip else WhisperModel("small", device="cpu", compute_type="int8")
    vo_chunks: List[np.ndarray] = []
    speech_starts_sec: List[float] = []
    speech_ends_sec: List[float] = []
    cut_midpoints_sec: List[float] = []
    words: List[Dict[str, Any]] = []

    cur_samples = 0
    for i, clip in enumerate(manifest["clips"]):
        code = clip["code"]
        src_wav = voices_dir / f"{code}.wav"
        tight_wav = work / "vo_clips" / f"{code}_tight.wav"
        subprocess.check_call(
            [FFMPEG, "-y", "-v", "error", "-i", str(src_wav), "-af", f"atempo={tempo:.4f}", "-ar", str(SR), "-ac", "2", str(tight_wav)]
        )
        pcm = load_pcm_stereo_48k(tight_wav)
        raw_slot_samples = pcm.shape[0] + (half_gap_samples if i == 0 else gap_samples) + (int(round(outro_tail_sec * SR)) if i == n_beats - 1 else 0)
        snapped_frames = max(45, int(round((raw_slot_samples / SR) * FPS)))
        target_slot_samples = snapped_frames * (SR // FPS)

        lead_pad = 0 if i == 0 else half_gap_samples
        slot_pcm = np.zeros((target_slot_samples, 2), dtype=np.float32)
        slot_pcm[lead_pad : lead_pad + pcm.shape[0], :] = pcm[: target_slot_samples - lead_pad, :]
        vo_chunks.append(slot_pcm)

        sp_start = (cur_samples + lead_pad) / SR
        sp_end = (cur_samples + lead_pad + pcm.shape[0]) / SR
        speech_starts_sec.append(sp_start)
        speech_ends_sec.append(sp_end)

        expected_toks = [t for t in clip["text"].strip().split() if t]
        if code in cached_by_clip and [w["word"] for w in cached_by_clip[code]] == expected_toks:
            clip_words = cached_by_clip[code]
        else:
            if whisper_model is None:
                whisper_model = WhisperModel("small", device="cpu", compute_type="int8")
            clip_words = align_clip_words_whisper(
                whisper_model=whisper_model,
                wav_path=tight_wav,
                roman_text=clip["text"],
                offset_sec=sp_start,
                clip_code=code,
                speaker=clip["speaker"],
            )
        words.extend(clip_words)

        cur_samples += target_slot_samples
        if i < n_beats - 1:
            cut_midpoints_sec.append(cur_samples / SR)

    vo_master = np.concatenate(vo_chunks, axis=0)
    total_frames = vo_master.shape[0] // (SR // FPS)
    total_dur = total_frames / FPS
    assert total_dur < 89.5, f"Total duration {total_dur:.2f}s exceeds 89.5s IG Explore ceiling!"
    vo_raw_path = work / "vo_master_dry.wav"
    write_pcm_stereo_48k(vo_raw_path, vo_master)
    print(f"[V18.2 SYNC CLOCK] total_frames={total_frames} | total_dur={total_dur:.4f}s | words={len(words)} | 0.000s drift!", flush=True)

    beat_starts = [0.0] + cut_midpoints_sec
    beat_ends = cut_midpoints_sec + [total_dur]
    beat_durs = [round(beat_ends[i] - beat_starts[i], 4) for i in range(n_beats)]
    tr_frames_list = [max(12, int(round(TRANSITIONS[k][1] * FPS))) for k in range(n_beats - 1)]
    tr_frames_list = [tf + (tf % 2) for tf in tr_frames_list]

    # ==========================================================================
    # STEP 2: 4:5 IG GRID-SAFE VIRAL POSTER WITH REMBG 3D HERO CUTOUT
    # ==========================================================================
    cutout_png = assets_dir / "b11_vitd3_b12_mg_cutout.png"
    poster_bg = assets_dir / "poster_bg_vitd3.jpg"
    build_v182_rembg_poster_bg(
        v01_mp4=veo_dir / VEO_FILES[0],
        cutout_png=cutout_png,
        out_bg=poster_bg,
    )
    build_viral_poster(
        bg_path=poster_bg,
        out_916=run_dir / "cover_thumbnail_1080x1920.jpg",
        out_1x1=run_dir / "cover_grid_1080x1080.jpg",
        top_pill="AEGIS 3D HEALTH CINEMA · v18.2",
        warn_pill="NUTRITION & LAB SCIENCE",
        line1="VITAMIN D 60K TRAP",
        line2="32% PAANI MEIN WASTE?",
        chips="Fat Meal +32%  ·  Magnesium Lock  ·  Metformin B12",
    )

    tt_paths = sorted((run_dir / "_metal3_b11" / "turntable_frames").glob("f_*.png"))
    turntable_imgs = [Image.open(p).convert("RGB") for p in tt_paths]
    cutout_rgba = Image.open(cutout_png).convert("RGBA")
    fonts = load_fonts()
    scrim = make_edge_scrim()

    # ==========================================================================
    # STEP 3: RENDER / INGEST ALL 14 LIVE LAYER-1 VISUAL SCENES WITH OVERLAP HANDLES
    # ==========================================================================
    beat_frame_banks: List[List[np.ndarray]] = []
    accent_sfx_events: List[Tuple[float, str, float]] = [
        (0.05, "pop_card.wav", 0.18),
        (1.48, "bass_drop.wav", 0.34),
    ]

    def decode_clip_stretched(src_mp4: Path, need_f: int, need_dur: float, idx: int) -> List[np.ndarray]:
        vdur = ffprobe_dur(src_mp4)
        pts_mult = need_dur / max(0.5, vdur)
        vf_bg = (
            f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
            f"setpts={pts_mult:.5f}*PTS"
            + (",minterpolate=fps=30:mi_mode=blend" if pts_mult > 1.18 else ",fps=30")
            + ",format=yuv420p"
        )
        tmp_mp4 = work / f"layer1_live_{idx+1:02d}.mp4"
        subprocess.check_call(
            [FFMPEG, "-y", "-v", "error", "-i", str(src_mp4), "-vf", vf_bg, "-frames:v", str(need_f), "-an", "-c:v", "libx264", "-preset", "fast", "-crf", "15", str(tmp_mp4)]
        )
        fr = decode_mp4_to_frames(tmp_mp4, need_f)
        tmp_mp4.unlink(missing_ok=True)
        return fr

    for i in range(n_beats):
        left_hf = (tr_frames_list[i - 1] // 2) if i > 0 else 0
        right_hf = (tr_frames_list[i] // 2) if i < n_beats - 1 else 0
        core_f = int(round(beat_durs[i] * FPS))
        need_f = left_hf + core_f + right_hf
        need_dur = need_f / FPS
        seg_origin_sec = beat_starts[i] - (left_hf / FPS)
        clip_code = f"B{i+1:02d}"
        seg_words = [w for w in words if w["clip_code"] == clip_code]

        if i in VEO_FILES:
            vfile = VEO_FILES[i]
            vpath = veo_dir / vfile
            shutil.copy2(vpath, assets_dir / vfile)
            frames_i = decode_clip_stretched(vpath, need_f, need_dur, i)
            tag = "VEO_3.1"

        elif i == 1:
            cached_b02 = assets_dir / "b02_cinematic_film_india_vitd_map.mp4"
            if cached_b02.is_file() and cached_b02.stat().st_size > 100_000:
                cf_mp4, t_card_abs = cached_b02, seg_origin_sec + 1.6
            else:
                cf_mp4, t_card_abs = render_cf_b02_india_vitd_map(run_dir / "_cf_b02_india_vitd_map", need_dur, seg_words, seg_origin_sec)
                shutil.copy2(cf_mp4, cached_b02)
            frames_i = decode_mp4_to_frames(cf_mp4, need_f)
            accent_sfx_events.append((beat_starts[i] + 0.75, "ui_click.wav", 0.22))
            accent_sfx_events.append((t_card_abs, "check_ding.wav", 0.28))
            tag = "CF_MAP"

        elif i == 2:
            pc_mp4 = assets_dir / "b03_papercraft_window_uvb_9x16.mp4"
            frames_i = decode_clip_stretched(pc_mp4, need_f, need_dur, i)
            accent_sfx_events.append((beat_starts[i] + 0.45, "pop_card.wav", 0.22))
            tag = "PAPERCRAFT"

        elif i == 4:
            mn_mp4 = assets_dir / "b05_manim_tufts_32pct_curve.mp4"
            frames_i = decode_clip_stretched(mn_mp4, need_f, need_dur, i)
            accent_sfx_events.append((beat_starts[i] + 0.80, "ui_click.wav", 0.22))
            accent_sfx_events.append((beat_starts[i] + min(need_dur - 0.8, 3.10), "check_ding.wav", 0.27))
            tag = "MANIM_9x16"

        elif i == 5:
            ad_mp4 = assets_dir / "b06_anidoodle_mg_blueprint_9x16.mp4"
            frames_i = decode_clip_stretched(ad_mp4, need_f, need_dur, i)
            accent_sfx_events.append((beat_starts[i] + 0.90, "ui_click.wav", 0.21))
            accent_sfx_events.append((beat_starts[i] + min(need_dur - 0.8, 3.40), "pop_card.wav", 0.23))
            tag = "ANIDOODLE"

        elif i == 7:
            frames_i = [
                np.asarray(render_b08_vitd_optical_glass_frame(fi / FPS, need_dur, fonts), dtype=np.uint8)
                for fi in range(need_f)
            ]
            accent_sfx_events.append((seg_origin_sec + need_dur * 0.36, "ui_click.wav", 0.24))
            accent_sfx_events.append((seg_origin_sec + need_dur * 0.72, "check_ding.wav", 0.26))
            tag = "OPT_GLASS"

        elif i == 9:
            cached_b10 = assets_dir / "b10_cinematic_film_nih_b12_doc.mp4"
            if cached_b10.is_file() and cached_b10.stat().st_size > 100_000:
                cf_mp4 = cached_b10
                t200_abs, tnerve_abs, tstamp_abs = seg_origin_sec + 1.25, seg_origin_sec + 3.25, seg_origin_sec + max(2.5, need_dur - 1.1)
            else:
                cf_mp4, (t200_abs, tnerve_abs, tstamp_abs) = render_cf_b10_nih_b12_doc(run_dir / "_cf_b10_nih_doc", need_dur, seg_words, seg_origin_sec)
                shutil.copy2(cf_mp4, cached_b10)
            frames_i = decode_mp4_to_frames(cf_mp4, need_f)
            accent_sfx_events.append((t200_abs, "ui_click.wav", 0.22))
            accent_sfx_events.append((tnerve_abs, "ui_click.wav", 0.22))
            accent_sfx_events.append((tstamp_abs, "sub_hit.wav", 0.32))
            accent_sfx_events.append((tstamp_abs + 0.02, "shutter_snap.wav", 0.26))
            tag = "CF_DOC"

        elif i == 10:
            frames_i = [
                np.asarray(render_b11_metal3_hdri_frame(fi / FPS, need_dur, turntable_imgs, fonts), dtype=np.uint8)
                for fi in range(need_f)
            ]
            accent_sfx_events.append((seg_origin_sec + 0.35, "pop_card.wav", 0.24))
            accent_sfx_events.append((seg_origin_sec + 1.25, "pop_card.wav", 0.24))
            accent_sfx_events.append((seg_origin_sec + 2.15, "check_ding.wav", 0.26))
            tag = "METAL3_HDRI"

        elif i == 12:
            frames_i = [
                np.asarray(render_b13_cinetic_checklist_cta_frame(fi / FPS, need_dur, cutout_rgba, fonts), dtype=np.uint8)
                for fi in range(need_f)
            ]
            accent_sfx_events.append((seg_origin_sec + 0.55, "ui_click.wav", 0.22))
            accent_sfx_events.append((seg_origin_sec + 1.35, "check_ding.wav", 0.30))
            tag = "CINETIC_CTA"

        else:
            raise RuntimeError(f"Unhandled beat index {i}")

        beat_frame_banks.append(frames_i)
        print(f"  [LAYER-1 BEAT {i+1:02d}/14] {tag:11s} core={core_f:3d}f + handles=({left_hf},{right_hf}) -> {len(frames_i)} live frames", flush=True)

    # ==========================================================================
    # STEP 4: STREAM LAYER-1 PROTRANSITIONCRAFT + LAYER-2 UNIFIED HUD & KARAOKE
    # ==========================================================================
    bf_starts = [int(round(bs * FPS)) for bs in beat_starts]
    bf_ends = [int(round(be * FPS)) for be in beat_ends]
    bf_ends[-1] = total_frames

    video_only_mp4 = work / "video_master_protransitions.mp4"
    enc_proc = subprocess.Popen(
        [
            FFMPEG, "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
            "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-maxrate", "6.4M", "-bufsize", "13M",
            "-pix_fmt", "yuv420p", "-r", str(FPS), "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
            str(video_only_mp4),
        ],
        stdin=subprocess.PIPE,
    )
    assert enc_proc.stdin is not None

    tr_windows: List[Tuple[int, int, int, str]] = []
    for k in range(n_beats - 1):
        cf = bf_ends[k]
        tf = tr_frames_list[k]
        tr_windows.append((cf - tf // 2, cf + tf // 2, k, TRANSITIONS[k][0]))

    def get_layer1_rgb(gf: int) -> Tuple[np.ndarray, int]:
        for w0, w1, k, tkind in tr_windows:
            if w0 <= gf < w1:
                p = (gf - w0 + 0.5) / float(w1 - w0)
                left_hk = (tr_frames_list[k - 1] // 2) if k > 0 else 0
                idx_a = left_hk + (gf - bf_starts[k])
                fa = beat_frame_banks[k][max(0, min(len(beat_frame_banks[k]) - 1, idx_a))]
                idx_b = gf - w0
                fb = beat_frame_banks[k + 1][max(0, min(len(beat_frame_banks[k + 1]) - 1, idx_b))]
                active_beat = k if p < 0.5 else (k + 1)
                return render_pro_transition_frame(fa, fb, tkind, p), active_beat

        bi = n_beats - 1
        for cand in range(n_beats):
            if bf_starts[cand] <= gf < bf_ends[cand]:
                bi = cand
                break
        left_h = (tr_frames_list[bi - 1] // 2) if bi > 0 else 0
        local_idx = left_h + (gf - bf_starts[bi])
        bank = beat_frame_banks[bi]
        return bank[max(0, min(len(bank) - 1, local_idx))], bi

    hook_pill_text = str(manifest.get("title_hook_pill") or "Empty-Stomach D3? 32% Loss!")
    print(f"[ENCODING] Streaming {total_frames} frames with 13 ProTransitionCraft VFX + untorn Layer-2 HUD/Karaoke...", flush=True)
    for gf in range(total_frames):
        t_abs = gf / FPS
        rgb_arr, active_bi = get_layer1_rgb(gf)
        chap, sub, accent, is_paper, show_sub = BEAT_HUD[active_bi]
        hook_pill = hook_pill_text if active_bi == 0 else None

        base_im = Image.fromarray(rgb_arr, "RGB").convert("RGBA")
        if not is_paper and show_sub:
            base_im = Image.alpha_composite(base_im, scrim)
        composed = draw_hud_rgba(
            im=base_im,
            t=t_abs,
            total_dur=total_dur,
            chap=chap,
            sub=sub,
            accent=accent,
            hook_pill=hook_pill,
            words=words,
            fonts=fonts,
            is_paper=is_paper,
            show_sub=show_sub,
        ).convert("RGB")
        enc_proc.stdin.write(composed.tobytes())

    enc_proc.stdin.close()
    if enc_proc.wait() != 0:
        raise RuntimeError("Video master FFmpeg encode failed")
    beat_frame_banks.clear()

    # ==========================================================================
    # STEP 5: SAMPLE-ACCURATE 48 KHZ BROADCAST AUDIO MIX (-14.0 LUFS / -1.2 dBTP)
    # ==========================================================================
    vo_eq_path = work / "vo_eq.wav"
    subprocess.check_call(
        [
            FFMPEG, "-y", "-v", "error", "-i", str(vo_raw_path),
            "-af", "highpass=f=78,equalizer=f=240:t=q:w=1.2:g=-1.5,equalizer=f=3200:t=q:w=1.4:g=2.0,acompressor=threshold=-19dB:ratio=2.8:attack=10:release=120:makeup=1.8dB",
            "-ar", str(SR), "-ac", "2", str(vo_eq_path),
        ]
    )
    vo_arr = load_pcm_stereo_48k(vo_eq_path)
    total_samples = vo_master.shape[0]
    vo_arr = np.pad(vo_arr, ((0, max(0, total_samples - vo_arr.shape[0])), (0, 0)))[:total_samples, :]

    vo_mono_abs = np.max(np.abs(vo_arr), axis=1)
    win = int(0.08 * SR)
    vo_env = np.convolve(vo_mono_abs, np.ones(win, dtype=np.float32) / float(win), mode="same")
    speaking_mask = np.clip((vo_env - 0.015) / 0.065, 0.0, 1.0)
    rel_win = int(0.22 * SR)
    duck_curve = np.convolve(speaking_mask, np.ones(rel_win, dtype=np.float32) / float(rel_win), mode="same")

    music_src = STUDIO / manifest["music_track"]
    if not music_src.is_file():
        music_src = STUDIO / "assets" / "music" / "aegis_medical_discovery_lyria4.wav"
    music_eq_path = work / "music_eq.wav"
    subprocess.check_call(
        [
            FFMPEG, "-y", "-v", "error", "-stream_loop", "-1", "-i", str(music_src),
            "-t", f"{total_dur + 1.0:.3f}",
            "-af", "highpass=f=45,equalizer=f=1800:t=q:w=1.1:g=-3.4,equalizer=f=3000:t=q:w=1.2:g=-2.2",
            "-ar", str(SR), "-ac", "2", str(music_eq_path),
        ]
    )
    bgm_raw = load_pcm_stereo_48k(music_eq_path)
    bgm_arr = np.zeros((total_samples, 2), dtype=np.float32)
    drop_sample = int(round(1.48 * SR))
    need_bgm = total_samples - drop_sample
    bgm_slice = bgm_raw[:need_bgm, :].copy()

    fi_len = min(int(1.15 * SR), need_bgm // 4)
    fo_len = min(int(2.20 * SR), need_bgm // 4)
    bgm_slice[:fi_len, :] *= (0.5 * (1.0 - np.cos(np.linspace(0.0, math.pi, fi_len, dtype=np.float32))))[:, None]
    bgm_slice[-fo_len:, :] *= (0.5 * (1.0 + np.cos(np.linspace(0.0, math.pi, fo_len, dtype=np.float32))))[:, None]
    bgm_arr[drop_sample:, :] = bgm_slice
    bgm_arr *= (0.255 - 0.110 * duck_curve)[:, None]

    sfx_cache: Dict[str, np.ndarray] = {}
    for p in SFX_DIR.glob("*.wav"):
        if not p.name.startswith("._"):
            raw_sfx = subprocess.check_output(
                [
                    FFMPEG, "-v", "error", "-i", str(p),
                    "-af", "highpass=f=55,lowpass=f=6200,equalizer=f=2400:t=q:w=1.0:g=-7.8,afade=t=in:st=0:d=0.012,afade=t=out:st=0.10:d=0.18",
                    "-f", "s16le", "-acodec", "pcm_s16le", "-ar", str(SR), "-ac", "2", "-",
                ]
            )
            sfx_cache[p.name] = np.frombuffer(raw_sfx, dtype=np.int16).reshape(-1, 2).astype(np.float32) / 32768.0

    scheduled_sfx: List[Tuple[float, str, float, bool]] = []
    for k in range(n_beats - 1):
        c_sec = cut_midpoints_sec[k]
        _, _, sfx_name, sfx_gain, _ = TRANSITIONS[k]
        scheduled_sfx.append((max(0.10, c_sec - 0.09), sfx_name, sfx_gain, True))

    tr_times = [t for t, _, _, _ in scheduled_sfx]
    last_acc_t = -9.0
    for at_t, sfx_name, sfx_gain in sorted(accent_sfx_events, key=lambda x: x[0]):
        is_stamp_pair = sfx_name == "shutter_snap.wav" and abs(at_t - last_acc_t) < 0.05
        if not is_stamp_pair:
            if any(abs(at_t - tt) < 0.55 for tt in tr_times):
                continue
            if at_t - last_acc_t < 0.70:
                continue
        scheduled_sfx.append((at_t, sfx_name, min(0.20, sfx_gain * 0.65), False))
        last_acc_t = at_t

    scheduled_sfx.sort(key=lambda x: x[0])
    sfx_arr = np.zeros((total_samples, 2), dtype=np.float32)
    applied_cues: List[Dict[str, Any]] = []
    for at_t, sfx_name, sfx_gain, is_tr in scheduled_sfx:
        if sfx_name not in sfx_cache:
            continue
        clip_pcm = sfx_cache[sfx_name]
        s0 = int(round(at_t * SR))
        if s0 >= total_samples - 200:
            continue
        s1 = min(total_samples, s0 + clip_pcm.shape[0])
        env_duck = 1.0 - (0.48 if is_tr else 0.58) * speaking_mask[s0:s1]
        sfx_arr[s0:s1, :] += clip_pcm[: s1 - s0, :] * (sfx_gain * env_duck[:, None])
        applied_cues.append({"t": round(at_t, 3), "sfx": sfx_name.replace(".wav", ""), "gain": round(float(sfx_gain), 3)})

    premix = vo_arr * 0.96 + bgm_arr + sfx_arr
    peak_pre = float(np.max(np.abs(premix)))
    if peak_pre > 0.96:
        premix *= 0.96 / peak_pre
    premix_path = work / "master_premix.wav"
    write_pcm_stereo_48k(premix_path, premix)

    master_wav = work / "master_audio_14lufs.wav"
    subprocess.check_call(
        [FFMPEG, "-y", "-v", "error", "-i", str(premix_path), "-af", "loudnorm=I=-14.0:TP=-1.2:LRA=7", "-t", f"{total_dur:.4f}", "-ar", str(SR), "-ac", "2", str(master_wav)]
    )

    # ==========================================================================
    # STEP 6: MUX FINAL MASTER MP4 + ATTACHED_PIC COVER WITH EXPLICIT -t <dur>
    # ==========================================================================
    final_mp4 = run_dir / "final_reel_1080x1920.mp4"
    poster_jpg = run_dir / "cover_thumbnail_1080x1920.jpg"
    subprocess.check_call(
        [
            FFMPEG, "-y", "-v", "error",
            "-i", str(video_only_mp4),
            "-i", str(master_wav),
            "-i", str(poster_jpg),
            "-map", "0:v:0", "-map", "1:a:0", "-map", "2:v:0",
            "-c:v:0", "copy", "-c:a", "aac", "-b:a", "256k", "-ar", str(SR), "-ac", "2",
            "-c:v:1", "mjpeg", "-disposition:v:1", "attached_pic",
            "-t", f"{total_dur:.4f}", "-movflags", "+faststart",
            str(final_mp4),
        ]
    )
    shutil.copy2(master_wav, run_dir / "master_audio_preview.wav")

    v_stream_dur = float(
        subprocess.check_output([FFPROBE, "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(final_mp4)]).decode().strip()
    )
    a_stream_dur = float(
        subprocess.check_output([FFPROBE, "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(final_mp4)]).decode().strip()
    )
    print(f"[STREAM PARITY] video={v_stream_dur:.4f}s | audio={a_stream_dur:.4f}s | delta={abs(v_stream_dur - a_stream_dur):.4f}s", flush=True)

    # ==========================================================================
    # STEP 7: SYNCED METADATA + PROOF GRIDS (14-BEAT SHEET + 8-TRANSITION SHEET)
    # ==========================================================================
    (run_dir / "captions_words.json").write_text(
        json.dumps(
            {
                "schema_version": "18.2.0",
                "total_duration_sec": round(total_dur, 3),
                "word_count": len(words),
                "flagged_clips": [],
                "words": words,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    card_by_idx = {
        1: ("cinematic_film_dark", "cinematic_film_india_map"),
        2: ("papercraft_3d_world", "papercraft_3d_window_uvb"),
        4: ("manim_vector_dark", "manim_9x16_tufts_curve"),
        5: ("anidoodle_cyanotype", "anidoodle_mg2_blueprint"),
        7: ("warm_paper_glass", "optical_glass_scale"),
        9: ("cinematic_film_dark", "cinematic_film_paperdoc_stamp"),
        10: ("metal3_studio_dark", "metal3_hdri_3d_turntable"),
        12: ("cinetic_dark", "cinetic_checklist_rembg_cta"),
    }
    vbeats_out = []
    punch_set = {0, 4, 9}
    while len(timing.get("cues", [])) < n_beats:
        timing.setdefault("cues", []).append({})
    for i in range(n_beats):
        bs = round(beat_starts[i], 3)
        be = round(beat_ends[i], 3)
        bd = round(be - bs, 3)
        c = manifest["clips"][i]
        c["duration_sec"] = bd
        if i > 0:
            c["transition_in"] = TRANSITIONS[i - 1][4]
            c["pro_transition_in"] = TRANSITIONS[i - 1][0]
        w_name, c_type = card_by_idx.get(i, ("veo_cinema_dark", "veo_cinema_beat"))
        vbeats_out.append(
            {
                "id": f"v182_b{i+1:02d}",
                "act": f"b{i+1:02d}",
                "world": w_name,
                "eyebrow": f"BEAT {i+1:02d}",
                "headline": "",
                "card_type": c_type,
                "start_sec": bs,
                "end_sec": be,
                "punch_in": i in punch_set,
                **({"transition_in": TRANSITIONS[i - 1][4], "pro_transition_in": TRANSITIONS[i - 1][0]} if i > 0 else {}),
            }
        )
        timing["cues"][i]["start_sec"] = bs
        timing["cues"][i]["end_sec"] = be
        timing["cues"][i]["t0"] = round(speech_starts_sec[i], 3)
        timing["cues"][i]["t1"] = round(speech_ends_sec[i], 3)
        timing["cues"][i]["duration_sec"] = bd

    manifest["schema_version"] = "18.2.0"
    manifest["total_duration_sec"] = round(total_dur, 3)
    manifest["duration_sec"] = round(total_dur, 3)
    manifest["visual_beats"] = vbeats_out
    manifest["sfx_cues"] = applied_cues
    manifest["status"] = "rendered"
    (run_dir / "reel_manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    timing_path.parent.mkdir(parents=True, exist_ok=True)
    timing_path.write_text(json.dumps(timing, indent=2, ensure_ascii=False), encoding="utf-8")

    tr_imgs: List[Image.Image] = []
    sample_cuts = [0, 1, 2, 3, 4, 6, 9, 12]
    for ci in sample_cuts:
        mid_t = cut_midpoints_sec[ci]
        tp = work / f"tr_{ci:02d}.jpg"
        subprocess.check_call([FFMPEG, "-y", "-v", "error", "-ss", f"{mid_t:.3f}", "-i", str(final_mp4), "-frames:v", "1", str(tp)])
        im_t = Image.open(tp).convert("RGB").resize((360, 640), Image.Resampling.LANCZOS)
        d_t = ImageDraw.Draw(im_t)
        d_t.rectangle([0, 0, 360, 38], fill=(8, 12, 20))
        d_t.text((10, 8), f"C{ci+1}->{ci+2} {TRANSITIONS[ci][0][:18]}", font=fonts["glyph"], fill=(45, 212, 191))
        tr_imgs.append(im_t)
    tr_sheet = Image.new("RGB", (360 * 4, 640 * 2), (6, 10, 18))
    for idx, tim in enumerate(tr_imgs):
        tr_sheet.paste(tim, ((idx % 4) * 360, (idx // 4) * 640))
    tr_sheet.save(run_dir / "transitions_proof.jpg", "JPEG", quality=91)

    beat_imgs: List[Image.Image] = []
    for bi in range(n_beats):
        st = beat_starts[bi] + beat_durs[bi] * 0.72
        bp = work / f"bt_{bi:02d}.jpg"
        subprocess.check_call([FFMPEG, "-y", "-v", "error", "-ss", f"{st:.3f}", "-i", str(final_mp4), "-frames:v", "1", str(bp)])
        im_b = Image.open(bp).convert("RGB").resize((270, 480), Image.Resampling.LANCZOS)
        d_b = ImageDraw.Draw(im_b)
        d_b.rectangle([0, 0, 270, 30], fill=(8, 12, 20))
        eng = manifest["clips"][bi].get("visual_engine", "")
        d_b.text((8, 5), f"B{bi+1:02d} · {eng[:16]}", font=fonts["disc"], fill=(250, 204, 21))
        beat_imgs.append(im_b)
    b_sheet = Image.new("RGB", (270 * 7, 480 * 2), (6, 10, 18))
    for idx, bim in enumerate(beat_imgs):
        b_sheet.paste(bim, ((idx % 7) * 270, (idx // 7) * 480))
    b_sheet.save(run_dir / "v182_14beat_grid.jpg", "JPEG", quality=91)

    shutil.rmtree(work)
    print(f"[V18.2 MASTER COMPLETE] {final_mp4} ({final_mp4.stat().st_size/1e6:.2f} MB | {total_dur:.3f}s)", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser(description="Aegis v18.2 23-Engine Zero-Drift ProTransitionCraft Hybrid Master Studio")
    ap.add_argument("--run-dir", default=str(DEFAULT_RUN_DIR), help="Target Reel run directory")
    args = ap.parse_args()
    run_master(Path(args.run_dir).resolve())


if __name__ == "__main__":
    main()
