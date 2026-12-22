#!/usr/bin/env python3
"""
Aegis Health AI — 0-Credit 5-Slide Instagram Carousel Studio & Meta Publisher (v1.0)

Generates ultra-crisp 1080x1350 (4:5 vertical IG portrait) Hairline Glass 5-slide educational
carousels engineered for high Saves/Reach and family Shares in India (Tue/Thu/Sat cadence):
  - Slide 1: Scroll-stopping Hinglish Hook Cover + pillar color band + SWIPE indicator
  - Slides 2-4: One crystal-clear concept/stat/analogy per slide (zero clutter)
  - Slide 5: Screenshot-ready Save Checklist + Comment-to-DM utility keyword + disclaimer

Also enforces Instagram's 3-5 hashtag cap and supports live publishing via Meta Graph API v21.0
(`--publish`) using Meta CDN image hosting (zero external bucket required).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import textwrap
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

from PIL import Image, ImageDraw, ImageFilter, ImageFont

STUDIO_ROOT = Path(
    os.environ.get(
        "AEGIS_REELS_STUDIO",
        os.path.abspath("./aegis-reels-studio"),
    )
)
CAROUSEL_OUT_ROOT = STUDIO_ROOT / "carousels"
W, H = 1080, 1350

PALETTES: Dict[str, Tuple[int, int, int]] = {
    "lab_literacy": (16, 185, 129),      # Emerald
    "ai_explained": (34, 211, 238),      # Cyan
    "medical_ai": (99, 102, 241),        # Indigo
    "privacy_utility": (245, 158, 11),   # Amber
}

STARTER_DECKS: Dict[str, Dict[str, Any]] = {
    "hba1c-3-numbers-family-guide": {
        "slug": "hba1c-3-numbers-family-guide",
        "pillar": "lab_literacy",
        "badge": "LAB LITERACY · HINDI GUIDE",
        "dm_keyword": "HBA1C",
        "caption": (
            "HbA1c normal hai, phir bhi doctor poori report kyun dekhte hain? Ye 3 numbers har Indian family ko samajhne chahiye.\n\n"
            "• HbA1c pichle 2–3 mahine ka average blood sugar trend dikhata hai\n"
            "• Sirf ek fasting reading se poora pattern nahi samajh aata\n"
            "• Slide 5 save karo — doctor ke saath discuss karne ke 4 zaroori sawaal\n\n"
            "Comment HBA1C agar aapko hamara free 1-page HbA1c Doctor Questions Checklist chahiye (automated DM, no follow gate).\n"
            "Educational only, diagnosis ya medical advice nahi — hamesha qualified doctor se consult karein.\n\n"
            "#HbA1c #BloodReport #HealthLiteracy #HinglishHealth #AegisHealthAI"
        ),
        "hashtags": ["HbA1c", "BloodReport", "HealthLiteracy", "HinglishHealth", "AegisHealthAI"],
        "slides": [
            {
                "type": "cover",
                "eyebrow": "INDIAN FAMILY LAB GUIDE",
                "headline": "HbA1c Report:\n3 Numbers Jo\nSamajhna Zaroori Hai",
                "subline": "Sirf red arrow dekh kar ghabrana mat — pehle poora pattern samjho.",
                "stat_pill": "SAVE THIS 5-SLIDE GUIDE →",
            },
            {
                "type": "teach",
                "step": "NUMBER 01 / 03",
                "big_value": "2–3 Months",
                "title": "HbA1c = 3-Month Average Trend",
                "body": "Fasting sugar sirf us ek subah ka snapshot hota hai. HbA1c batata hai ki pichle 8–12 hafton mein aapke red blood cells par average glucose exposure kaisa raha.",
                "tip": "Key point: Ek din mithaai khane ya skip karne se HbA1c turant nahi badalta.",
            },
            {
                "type": "teach",
                "step": "NUMBER 02 / 03",
                "big_value": "Fasting vs PP",
                "title": "Average Normal ≠ Spikes Zero",
                "body": "Kai baar HbA1c borderline ya normal dikhta hai, par khane ke 2 ghante baad (Post-Prandial / PP) sugar tezi se upar jaati hai ya low swings aate hain.",
                "tip": "Isliye doctors HbA1c ke saath Fasting, PP aur symptoms teeno dekhte hain.",
            },
            {
                "type": "teach",
                "step": "NUMBER 03 / 03",
                "big_value": "Prev Trend",
                "title": "Pichli Report Se Direction Dekho",
                "body": "Ek isolated number se zyada zaroori hai ki trend kis taraf ja raha hai — kya pichle 6 mahine mein value dheere-dheere neeche aa rahi hai ya upar badh rahi hai?",
                "tip": "Bonus check: Anemia ya low hemoglobin HbA1c reading ko affect kar sakta hai — doctor se confirm karein.",
            },
            {
                "type": "checklist",
                "eyebrow": "SCREENSHOT & SAVE FOR YOUR NEXT OPD VISIT",
                "title": "Doctor Se Poochhne Wale 4 Sawaal",
                "items": [
                    "Meri pichli report ke comparison mein trend kaisa hai?",
                    "Kya mujhe HbA1c ke saath Fasting / PP ya CBC bhi check karwana chahiye?",
                    "Mere age aur health history ke hisaab se safe target range kya hai?",
                    "Next repeat test kitne mahine baad aur kis symptom par jaldi milna hai?",
                ],
                "cta": "Comment 'HBA1C' for Free Checklist DM · aegishealthai.co.in/tools",
            },
        ],
    },
    "reference-range-myth-vs-fact": {
        "slug": "reference-range-myth-vs-fact",
        "pillar": "lab_literacy",
        "badge": "LAB LITERACY · MYTH VS FACT",
        "dm_keyword": "REPORT",
        "caption": (
            "Blood report mein reference range ke bahar value aayi — kya iska matlab hamesha bimari hai? Nahi!\n\n"
            "• Reference range 95% healthy population ka statistical band hota hai\n"
            "• Age, fasting time, hydration, medicines aur lab method se number shift ho sakta hai\n"
            "• Slide 5 save karo — panic karne ke bajay doctor se ye 3 smart sawaal poochho\n\n"
            "Comment REPORT for our free Doctor Visit Questions Sheet (automated DM).\n"
            "Educational only, diagnosis ya medical advice nahi.\n\n"
            "#BloodReport #LabTest #HealthLiteracy #DoctorVisit #AegisHealthAI"
        ),
        "hashtags": ["BloodReport", "LabTest", "HealthLiteracy", "DoctorVisit", "AegisHealthAI"],
        "slides": [
            {
                "type": "cover",
                "eyebrow": "BLOOD REPORT MYTH VS FACT",
                "headline": "Reference Range\nKe Bahar =\nHamesha Bimari?",
                "subline": "Red arrow dekh kar Google panic mat karo — ye 3 sach jaan lo.",
                "stat_pill": "SWIPE FOR THE TRUTH →",
            },
            {
                "type": "teach",
                "step": "FACT 01 / 03",
                "big_value": "95% Band",
                "title": "Reference Range Statistical Hota Hai",
                "body": "Labs healthy population ke beech ke 95% values ko reference range banati hain — matlab 20 mein se 1 bilkul healthy insaan bhi thoda bahar aa sakta hai.",
                "tip": "Bold text ya red arrow ka matlab 'alert to review', automatic diagnosis nahi.",
            },
            {
                "type": "teach",
                "step": "FACT 02 / 03",
                "big_value": "Context",
                "title": "5 Cheezein Jo Value Shift Kar Sakti Hain",
                "body": "Fasting hours, paani ki kami (dehydration), pichli raat ki heavy exercise, running medicines, aur alag-alag lab machines — ye sab numbers ko halka shift kar sakte hain.",
                "tip": "Hamesha same lab aur proper fasting instructions follow karne se trend clear milta hai.",
            },
            {
                "type": "teach",
                "step": "FACT 03 / 03",
                "big_value": "Pattern",
                "title": "Ek Value Nahi, Poora Pattern Dekho",
                "body": "Doctors kabhi ek akela highlighted marker dekh kar faisla nahi karte — wo related biomarkers, aapke symptoms aur pichli report ka trend saath dekhte hain.",
                "tip": "Apni purani reports hamesha saath le kar OPD mein jaayein.",
            },
            {
                "type": "checklist",
                "eyebrow": "SAVE THIS BEFORE YOUR NEXT DOCTOR VISIT",
                "title": "Panic Chhodo — Ye 3 Sawaal Poochho",
                "items": [
                    "Kya ye borderline flag clinically significant hai ya normal variation?",
                    "Kya koi medicine, diet ya fasting timing is number ko affect kar rahi hai?",
                    "Kya repeat test ki zaroorat hai, aur kis red-flag symptom par turant aana hai?",
                ],
                "cta": "Comment 'REPORT' for Free Doctor Questions Sheet · aegishealthai.co.in/tools",
            },
        ],
    },
}


def load_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf" if bold else "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/System/Library/Fonts/HelveticaNeue.ttc",
        "/System/Library/Fonts/Helvetica.ttc",
    ]
    for c in candidates:
        if os.path.isfile(c):
            try:
                return ImageFont.truetype(c, size)
            except Exception:
                pass
    return ImageFont.load_default()


def make_aurora_bg(accent: Tuple[int, int, int], slide_idx: int) -> Image.Image:
    im = Image.new("RGBA", (W, H), (7, 13, 25, 255))
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    cx = int(W * (0.22 if slide_idx % 2 == 0 else 0.78))
    cy = int(H * (0.20 if slide_idx == 0 else 0.72))
    gd.ellipse([cx - 420, cy - 420, cx + 420, cy + 420], fill=accent + (52,))
    gd.ellipse([W - cx - 340, H - cy - 340, W - cx + 340, H - cy + 340], fill=(14, 165, 164, 34))
    glow = glow.filter(ImageFilter.GaussianBlur(110))
    im = Image.alpha_composite(im, glow)
    d = ImageDraw.Draw(im)
    # Subtle 1px optical grid dots
    for x in range(60, W - 40, 72):
        for y in range(180, H - 140, 72):
            d.ellipse([x, y, x + 2, y + 2], fill=(148, 163, 184, 24))
    return im


def draw_chrome(im: Image.Image, badge: str, accent: Tuple[int, int, int], idx: int, total: int) -> ImageDraw.ImageDraw:
    d = ImageDraw.Draw(im)
    # Hairline outer frame
    d.rounded_rectangle([26, 26, W - 26, H - 26], radius=34, outline=accent + (72,), width=2)
    f_pill = load_font(22, True)
    # Top-left brand
    d.rounded_rectangle([62, 62, 346, 114], radius=26, fill=(11, 20, 36, 220), outline=accent + (120,), width=2)
    d.ellipse([84, 79, 102, 97], fill=accent + (255,))
    d.text((116, 75), "AEGIS HEALTH AI", fill=(248, 250, 252, 255), font=f_pill)
    # Top-right pillar badge
    bw = int(d.textlength(badge, font=f_pill)) + 52
    d.rounded_rectangle([W - 62 - bw, 62, W - 62, 114], radius=26, fill=(11, 28, 42, 220), outline=accent + (180,), width=2)
    d.text((W - 62 - bw + 26, 75), badge, fill=accent + (255,), font=f_pill)

    # Bottom progress dots + disclaimer
    dot_y = H - 102
    start_x = (W - (total * 34)) // 2
    for i in range(total):
        x = start_x + i * 34
        if i == idx:
            d.rounded_rectangle([x - 4, dot_y, x + 24, dot_y + 10], radius=5, fill=accent + (255,))
        else:
            d.ellipse([x + 4, dot_y, x + 14, dot_y + 10], fill=(148, 163, 184, 90))

    f_disc = load_font(19, False)
    disc = "Educational Health & AI Literacy · Not Medical Advice · Always Consult a Qualified Doctor"
    dw = d.textlength(disc, font=f_disc)
    d.text(((W - dw) / 2, H - 68), disc, fill=(148, 163, 184, 200), font=f_disc)
    return d


def render_deck(deck: Dict[str, Any], out_dir: Path) -> List[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    accent = PALETTES.get(str(deck.get("pillar") or "lab_literacy"), (16, 185, 129))
    badge = str(deck.get("badge") or "AEGIS HEALTH AI")
    slides = deck.get("slides") or []
    total = len(slides)
    paths: List[Path] = []

    for idx, sl in enumerate(slides):
        im = make_aurora_bg(accent, idx)
        d = draw_chrome(im, badge, accent, idx, total)
        stype = sl.get("type", "teach")

        if stype == "cover":
            f_eye = load_font(26, True)
            f_h1 = load_font(84, True)
            f_sub = load_font(36, False)
            f_cta = load_font(28, True)

            d.text((76, 260), str(sl.get("eyebrow", "")).upper(), fill=accent + (255,), font=f_eye)
            y = 330
            for ln in str(sl.get("headline", "")).splitlines():
                d.text((76, y), ln, fill=(248, 250, 252, 255), font=f_h1)
                y += 102
            y += 38
            for ln in textwrap.wrap(str(sl.get("subline", "")), width=36):
                d.text((76, y), ln, fill=(203, 213, 225, 255), font=f_sub)
                y += 50

            pill_txt = str(sl.get("stat_pill", "SWIPE TO LEARN →"))
            pw = int(d.textlength(pill_txt, font=f_cta)) + 76
            d.rounded_rectangle([76, H - 270, 76 + pw, H - 190], radius=40, fill=accent + (255,))
            d.text((114, H - 246), pill_txt, fill=(6, 14, 24, 255), font=f_cta)

        elif stype == "teach":
            f_step = load_font(24, True)
            f_val = load_font(96, True)
            f_t = load_font(52, True)
            f_b = load_font(36, False)
            f_tip = load_font(28, True)

            d.text((76, 195), str(sl.get("step", "")).upper(), fill=accent + (255,), font=f_step)
            # Hero stat glass card
            d.rounded_rectangle([72, 250, W - 72, 430], radius=32, fill=(13, 24, 42, 225), outline=accent + (165,), width=2)
            val_txt = str(sl.get("big_value", ""))
            d.text((110, 286), val_txt, fill=accent + (255,), font=f_val)

            # Title + Body
            y = 492
            for ln in textwrap.wrap(str(sl.get("title", "")), width=26):
                d.text((76, y), ln, fill=(248, 250, 252, 255), font=f_t)
                y += 66
            y += 26
            for ln in textwrap.wrap(str(sl.get("body", "")), width=38):
                d.text((76, y), ln, fill=(203, 213, 225, 255), font=f_b)
                y += 52

            # Bottom callout card
            if sl.get("tip"):
                d.rounded_rectangle([72, H - 340, W - 72, H - 175], radius=28, fill=(12, 34, 48, 225), outline=accent + (140,), width=2)
                ty = H - 312
                for ln in textwrap.wrap(str(sl["tip"]), width=42):
                    d.text((104, ty), ln, fill=(241, 245, 249, 255), font=f_tip)
                    ty += 42

        else:  # checklist slide 5
            f_eye = load_font(24, True)
            f_t = load_font(54, True)
            f_item = load_font(31, False)
            f_cta = load_font(26, True)

            d.text((76, 180), str(sl.get("eyebrow", "SAVE THIS CHECKLIST")).upper(), fill=accent + (255,), font=f_eye)
            y = 228
            for ln in textwrap.wrap(str(sl.get("title", "")), width=26):
                d.text((76, y), ln, fill=(248, 250, 252, 255), font=f_t)
                y += 66

            y += 28
            for n, item in enumerate(sl.get("items") or [], 1):
                lines = textwrap.wrap(str(item), width=38)
                card_h = max(106, len(lines) * 42 + 44)
                d.rounded_rectangle([72, y, W - 72, y + card_h], radius=24, fill=(13, 24, 42, 228), outline=accent + (135,), width=2)
                d.ellipse([98, y + 26, 148, y + 76], fill=accent + (255,))
                d.text((114, y + 34), str(n), fill=(6, 14, 24, 255), font=load_font(28, True))
                iy = y + 24
                for ln in lines:
                    d.text((172, iy), ln, fill=(241, 245, 249, 255), font=f_item)
                    iy += 42
                y += card_h + 22

            cta_txt = str(sl.get("cta", "aegishealthai.co.in/tools"))
            d.rounded_rectangle([72, H - 245, W - 72, H - 165], radius=32, fill=accent + (255,))
            cw = d.textlength(cta_txt, font=f_cta)
            d.text(((W - cw) / 2, H - 220), cta_txt, fill=(6, 14, 24, 255), font=f_cta)

        out_p = out_dir / f"slide_{idx + 1:02d}.jpg"
        im.convert("RGB").save(out_p, "JPEG", quality=94)
        paths.append(out_p)

    # Save bundle manifest & 5-panel horizontal QA strip
    bundle = {
        "schema_version": "1.0.0",
        "slug": deck["slug"],
        "pillar": deck.get("pillar"),
        "dm_keyword": deck.get("dm_keyword"),
        "caption": deck["caption"],
        "hashtags": deck["hashtags"],
        "slide_paths": [str(p) for p in paths],
    }
    (out_dir / "carousel_bundle.json").write_text(json.dumps(bundle, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    pw, ph = 270, 338
    strip = Image.new("RGB", (pw * len(paths), ph), (7, 13, 25))
    for i, p in enumerate(paths):
        strip.paste(Image.open(p).convert("RGB").resize((pw, ph), Image.LANCZOS), (i * pw, 0))
    strip.save(out_dir / "carousel_qa_strip.jpg", "JPEG", quality=92)
    return paths


def publish_carousel_instagram(bundle_path: Path) -> Dict[str, Any]:
    """Publishes a staged 5-slide carousel to Instagram via Meta Graph API v21.0."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import publish_reel_multiplatform as prm  # noqa: E402

    bundle = json.loads(bundle_path.read_text(encoding="utf-8"))
    hashtags = bundle.get("hashtags") or []
    if not (3 <= len(hashtags) <= 5):
        raise ValueError(f"Instagram carousel requires 3..5 hashtags, got {len(hashtags)}")

    page_id = prm.get_env_var("META_PAGE_ID", "1434703356392770")
    ig_id = prm.get_env_var("META_IG_ACCOUNT_ID")
    child_ids: List[str] = []
    temp_photo_ids: List[str] = []
    try:
        for sp in bundle["slide_paths"]:
            photo_id, cdn_url = prm.upload_cover_to_meta_cdn(sp, page_id)
            if photo_id:
                temp_photo_ids.append(photo_id)
            res = prm.meta_request(
                f"{ig_id}/media",
                method="POST",
                data={"image_url": cdn_url, "is_carousel_item": "true"},
            )
            child_ids.append(str(res["id"]))
            time.sleep(1.5)

        parent = prm.meta_request(
            f"{ig_id}/media",
            method="POST",
            data={
                "media_type": "CAROUSEL",
                "children": ",".join(child_ids),
                "caption": bundle["caption"],
            },
        )
        parent_id = str(parent["id"])
        time.sleep(3)
        pub = prm.meta_request(f"{ig_id}/media_publish", method="POST", data={"creation_id": parent_id})
        media_id = str(pub["id"])
        info = prm.meta_request(media_id, method="GET", data={"fields": "permalink"})
        return {"media_id": media_id, "permalink": info.get("permalink"), "slides": len(child_ids)}
    finally:
        for pid in temp_photo_ids:
            try:
                prm.meta_request(pid, method="DELETE")
            except Exception:
                pass


def _trim_facebook_caption(caption: str, max_hashtags: int = 3) -> str:
    """Keep at most max_hashtags on native Facebook multi-photo posts."""
    import re

    seen = 0

    def _repl(match: re.Match[str]) -> str:
        nonlocal seen
        seen += 1
        return match.group(0) if seen <= max_hashtags else ""

    trimmed = re.sub(r"#\w+", _repl, caption or "")
    lines = [re.sub(r"[ \t]{2,}", " ", ln).strip() for ln in trimmed.splitlines()]
    return "\n".join(lines).strip()


def publish_carousel_facebook(bundle_path: Path) -> Dict[str, Any]:
    """Publishes a staged 5-slide carousel as a native Facebook Page multi-photo post."""
    import requests

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import publish_reel_multiplatform as prm  # noqa: E402

    bundle = json.loads(bundle_path.read_text(encoding="utf-8"))
    slide_paths = bundle.get("slide_paths") or []
    if len(slide_paths) < 2:
        raise ValueError(f"Facebook carousel requires >=2 slides, got {len(slide_paths)}")
    for sp in slide_paths:
        if not os.path.isfile(sp):
            raise FileNotFoundError(f"Carousel slide missing: {sp}")

    page_id = prm.get_env_var("META_PAGE_ID", "1434703356392770")
    page_token = prm.get_page_access_token(page_id)
    photo_ids: List[str] = []
    for sp in slide_paths:
        with open(sp, "rb") as img_fp:
            resp = requests.post(
                f"{prm.GRAPH_BASE_URL}/{page_id}/photos",
                headers={"Authorization": f"Bearer {page_token}"},
                data={"published": "false"},
                files={"source": (Path(sp).name, img_fp, "image/jpeg")},
                timeout=60,
            )
        up = prm._check_resp(resp, f"Facebook carousel slide upload ({Path(sp).name})")
        pid = str(up.get("id") or "")
        if not pid:
            raise RuntimeError(f"Facebook photo upload returned no id for {sp}: {up}")
        photo_ids.append(pid)
        time.sleep(0.8)

    fb_caption = _trim_facebook_caption(str(bundle.get("caption") or ""), max_hashtags=3)
    feed_data: Dict[str, str] = {"message": fb_caption}
    for idx, pid in enumerate(photo_ids):
        feed_data[f"attached_media[{idx}]"] = json.dumps({"media_fbid": pid})

    post_res = prm.meta_request(
        f"{page_id}/feed",
        method="POST",
        data=feed_data,
        token_override=page_token,
    )
    post_id = str(post_res.get("id") or "")
    if not post_id:
        raise RuntimeError(f"Facebook carousel feed post returned no id: {post_res}")
    permalink = None
    try:
        info = prm.meta_request(
            post_id,
            method="GET",
            data={"fields": "permalink_url"},
            token_override=page_token,
        )
        permalink = info.get("permalink_url")
    except Exception:
        permalink = f"https://www.facebook.com/{post_id}"
    return {"post_id": post_id, "permalink": permalink, "slides": len(photo_ids)}


def publish_carousel_multiplatform(
    bundle_path: Path,
    platforms: List[str] | None = None,
    force: bool = False,
) -> Dict[str, Any]:
    """Publishes a staged carousel bundle to Instagram and/or Facebook and persists state atomically."""
    import datetime as dt
    from zoneinfo import ZoneInfo

    target_platforms = [p.strip().lower() for p in (platforms or ["instagram", "facebook"]) if p.strip()]
    bundle = json.loads(bundle_path.read_text(encoding="utf-8"))
    if bundle.get("status") == "PUBLISHED" and not force:
        return {"status": "ALREADY_PUBLISHED", "published": bundle.get("published") or {}, "errors": []}

    slide_paths = bundle.get("slide_paths") or []
    if len(slide_paths) < 2:
        raise ValueError(f"Carousel bundle requires >=2 slide_paths, got {len(slide_paths)}")
    for sp in slide_paths:
        if not os.path.isfile(sp):
            raise FileNotFoundError(f"Carousel slide missing on disk: {sp}")

    hashtags = bundle.get("hashtags") or []
    if not (3 <= len(hashtags) <= 5):
        raise ValueError(f"Carousel requires 3..5 hashtags, got {len(hashtags)}")

    published: Dict[str, Any] = dict(bundle.get("published") or {}) if not force else {}
    errors: List[str] = []
    for plat in target_platforms:
        if plat in published and not force:
            continue
        try:
            if plat == "instagram":
                print(f"  [IG CAROUSEL] Publishing {len(slide_paths)} slides for {bundle.get('slug')}...", flush=True)
                ig_res = publish_carousel_instagram(bundle_path)
                published["instagram"] = ig_res
                print(f"  [IG CAROUSEL OK] media_id={ig_res.get('media_id')} | {ig_res.get('permalink')}", flush=True)
            elif plat == "facebook":
                print(f"  [FB CAROUSEL] Publishing {len(slide_paths)} slides for {bundle.get('slug')}...", flush=True)
                fb_res = publish_carousel_facebook(bundle_path)
                published["facebook"] = fb_res
                print(f"  [FB CAROUSEL OK] post_id={fb_res.get('post_id')} | {fb_res.get('permalink')}", flush=True)
            else:
                errors.append(f"unsupported_platform: {plat}")
        except Exception as exc:
            msg = f"{plat}: {exc}"
            errors.append(msg)
            print(f"  [CAROUSEL ERR] {msg}", file=sys.stderr, flush=True)

    now_ist = dt.datetime.now(ZoneInfo("Asia/Kolkata")).isoformat()
    if not errors and all(p in published for p in target_platforms):
        status = "PUBLISHED"
    elif published:
        status = "PARTIAL_ERROR"
    else:
        status = "PUBLISH_ERROR"

    bundle["status"] = status
    bundle["published_at_ist"] = now_ist
    bundle["published"] = published
    bundle["errors"] = errors
    tmp_path = bundle_path.with_suffix(bundle_path.suffix + ".tmp")
    tmp_path.write_text(json.dumps(bundle, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(tmp_path, bundle_path)
    return {"status": status, "published_at_ist": now_ist, "published": published, "errors": errors}


def main() -> int:
    ap = argparse.ArgumentParser(description="Aegis Health AI 0-Credit 5-Slide Instagram/Facebook Carousel Studio")
    ap.add_argument("--deck", choices=sorted(STARTER_DECKS.keys()), help="Render a built-in starter deck")
    ap.add_argument("--from-json", help="Path to custom carousel deck JSON")
    ap.add_argument("--out-dir", help="Custom output directory")
    ap.add_argument("--publish", action="store_true", help="Publish generated carousel live to Meta platforms")
    ap.add_argument("--publish-bundle", help="Publish an already-rendered carousel_bundle.json directly")
    ap.add_argument("--platforms", default="instagram,facebook", help="Comma-separated platforms (default instagram,facebook)")
    ap.add_argument("--force", action="store_true", help="Re-publish even if bundle is already marked PUBLISHED")
    args = ap.parse_args()

    platforms = [p.strip().lower() for p in args.platforms.split(",") if p.strip()]
    if args.publish_bundle:
        bp = Path(args.publish_bundle)
        if not bp.is_file():
            ap.error(f"Bundle not found: {bp}")
        res = publish_carousel_multiplatform(bp, platforms=platforms, force=args.force)
        print(f"[CAROUSEL PUBLISH RESULT] {json.dumps(res, ensure_ascii=False)}")
        return 0 if not res.get("errors") else 1

    if args.from_json:
        deck = json.loads(Path(args.from_json).read_text(encoding="utf-8"))
    elif args.deck:
        deck = STARTER_DECKS[args.deck]
    else:
        ap.error("Specify --deck, --from-json, or --publish-bundle")

    out_dir = Path(args.out_dir) if args.out_dir else (CAROUSEL_OUT_ROOT / deck["slug"])
    paths = render_deck(deck, out_dir)
    print(f"[CAROUSEL OK] Rendered {len(paths)} slides (1080x1350) -> {out_dir}")
    print(f"  QA Strip: {out_dir / 'carousel_qa_strip.jpg'}")
    if args.publish:
        res = publish_carousel_multiplatform(out_dir / "carousel_bundle.json", platforms=platforms, force=args.force)
        print(f"[CAROUSEL PUBLISHED] {json.dumps(res, ensure_ascii=False)}")
        return 0 if not res.get("errors") else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
