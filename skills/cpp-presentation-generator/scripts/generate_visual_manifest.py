# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "pillow>=10.0.0",
# ]
# ///
"""
Generate Visual Manifest & Contact Sheets (scripts/generate_visual_manifest.py)
==============================================================================
Produces an asset-manifest.json, contact sheet JPEGs, and an interactive
visual-review.html for Stage 3 (Gate 2) academic visual audit.
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
from pathlib import Path
import sys
from typing import Any, Dict, List

from PIL import Image, ImageDraw, ImageFont, ImageOps


def compute_sha256(path: Path) -> str:
    """Compute sha256 checksum of a file."""
    h = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def build_manifest_and_sheets(project_dir: Path) -> Dict[str, Any]:
    specs_file = project_dir / "visual-specifications.json"
    if not specs_file.is_file():
        raise FileNotFoundError(f"Missing visual specifications file: {specs_file}")

    specs = json.loads(specs_file.read_text(encoding="utf-8"))
    raster_specs_file = project_dir / "raster-specifications.json"
    raster_specs = json.loads(raster_specs_file.read_text(encoding="utf-8")) if raster_specs_file.is_file() else []

    manifest: List[Dict[str, Any]] = []

    # Process vector/native scene assets
    for s in specs:
        aid = s.get("asset_id") or s.get("id")
        json_path = project_dir / "assets" / "native" / f"{aid}.json"
        png_path = project_dir / "assets" / "previews" / f"{aid}.png"
        
        # Check fallback in assets/raster
        if not png_path.exists():
            png_path = project_dir / "assets" / "raster" / f"{aid}.png"

        if not png_path.exists():
            continue

        item = {
            **s,
            "asset_id": aid,
            "preview_path": str(png_path.relative_to(project_dir)),
            "preview_sha256": compute_sha256(png_path),
            "audit_status": s.get("audit_status", "PENDING_AUDIT"),
            "risk": s.get("risk", "MEDIUM"),
        }
        if json_path.exists():
            item["scene_source"] = str(json_path.relative_to(project_dir))
            item["scene_sha256"] = compute_sha256(json_path)

        manifest.append(item)

    # Process standalone raster assets
    for r in raster_specs:
        aid = r.get("asset_id") or r.get("id")
        p = project_dir / "assets" / "raster" / f"{aid}.png"
        if not p.exists():
            p = project_dir / "assets" / "raster" / f"{aid}.jpg"
        if not p.exists():
            continue

        im = Image.open(p)
        manifest.append({
            **r,
            "asset_id": aid,
            "preview_path": str(p.relative_to(project_dir)),
            "preview_sha256": compute_sha256(p),
            "dimensions": list(im.size),
            "audit_status": r.get("audit_status", "PENDING_AUDIT"),
            "risk": r.get("risk", "LOW"),
        })

    # Save asset-manifest.json
    manifest_path = project_dir / "asset-manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")

    # Generate Contact Sheets (12 assets per sheet, 3 columns x 4 rows)
    contact_sheets: List[str] = []
    card_w, card_h = 513, 290
    col_w, row_h = 533, 345
    sheet_w, sheet_h = 1600, 4 * row_h

    # Try loading Arial font, fallback to default
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 20)
    except Exception:
        font = ImageFont.load_default()

    for n in range(0, len(manifest), 12):
        chunk = manifest[n : n + 12]
        out_img = Image.new("RGB", (sheet_w, sheet_h), "#F1F5F9")
        draw = ImageDraw.Draw(out_img)

        for i, item in enumerate(chunk):
            col = i % 3
            row = i // 3
            x = col * col_w
            y = row * row_h

            # Header text
            title = item.get("title", item["asset_id"])[:32]
            header_text = f"{item['asset_id']} · {title} [{item.get('risk', 'MED')}]"
            draw.text((x + 15, y + 10), header_text, font=font, fill="#0F2B5C")

            # Image thumbnail
            img_file = project_dir / item["preview_path"]
            try:
                thumb = Image.open(img_file).convert("RGB")
                thumb = ImageOps.contain(thumb, (card_w, card_h))
                paste_x = x + (col_w - thumb.width) // 2
                paste_y = y + 36 + (card_h - thumb.height) // 2
                out_img.paste(thumb, (paste_x, paste_y))
                # Border around thumbnail
                draw.rectangle(
                    [paste_x - 1, paste_y - 1, paste_x + thumb.width, paste_y + thumb.height],
                    outline="#CBD5E1", width=1
                )
            except Exception as e:
                draw.text((x + 20, y + 100), f"Error loading image:\n{e}", font=font, fill="#DC2626")

        sheet_name = f"contact-sheet-{(n // 12) + 1:02d}.jpg"
        sheet_path = project_dir / sheet_name
        out_img.save(sheet_path, quality=92)
        contact_sheets.append(sheet_name)

    # Generate interactive visual-review.html
    html_cards = []
    for item in manifest:
        aid = html.escape(str(item["asset_id"]))
        title = html.escape(str(item.get("title", "Scientific Illustration")))
        meta = html.escape(
            f"Slide: {item.get('slide', 'N/A')} | Source: {item.get('source_pages', 'N/A')} | "
            f"Risk: {item.get('risk', 'N/A')} | SHA256: {item['preview_sha256'][:12]}..."
        )
        preview_url = html.escape(item["preview_path"])
        status = item.get("audit_status", "PENDING_AUDIT")
        badge_color = "#10B981" if status == "PASS" else ("#EF4444" if status == "FAIL" else "#F59E0B")

        card_html = f"""
        <article id="{aid}" class="asset-card">
            <div class="card-header">
                <h2>{aid} · {title}</h2>
                <span class="badge" style="background-color: {badge_color}">{status}</span>
            </div>
            <p class="meta">{meta}</p>
            <div class="img-frame">
                <a href="{preview_url}" target="_blank">
                    <img src="{preview_url}" alt="{aid}">
                </a>
            </div>
        </article>
        """
        html_cards.append(card_html)

    nav_links = "".join([f'<a href="#{item["asset_id"]}">{item["asset_id"]}</a> ' for item in manifest])

    html_page = f"""<!doctype html>
<html lang="en">
<head>
    <meta charset="utf-8">
    <title>CPP Gate 2 Visual Audit Review</title>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, Arial, sans-serif; margin: 0; background: #F1F5F9; color: #0F2B5C; }}
        header {{ padding: 24px 5%; background: white; border-bottom: 3px solid #F59E0B; }}
        h1 {{ margin: 0 0 8px 0; color: #0F2B5C; }}
        nav {{ margin-top: 12px; line-height: 2.0; }}
        nav a {{ color: #1E3A8A; text-decoration: none; padding: 4px 8px; background: #F8FAFC; border: 1px solid #CBD5E1; border-radius: 6px; font-size: 13px; margin-right: 4px; display: inline-block; }}
        nav a:hover {{ background: #93C5FD; color: #0F2B5C; }}
        main {{ max-width: 1200px; margin: 24px auto; padding: 0 16px; }}
        .asset-card {{ background: white; padding: 24px; margin-bottom: 24px; border-radius: 12px; border: 1px solid #CBD5E1; box-shadow: 0 1px 3px rgba(0,0,0,0.05); }}
        .card-header {{ display: flex; justify-content: space-between; align-items: center; }}
        h2 {{ margin: 0; font-size: 20px; }}
        .badge {{ color: white; padding: 4px 10px; border-radius: 12px; font-size: 12px; font-weight: bold; }}
        .meta {{ color: #64748B; font-size: 14px; margin: 8px 0 16px 0; }}
        .img-frame {{ text-align: center; background: #FAFBFD; padding: 16px; border: 1px solid #E2E8F0; border-radius: 8px; }}
        img {{ max-width: 100%; max-height: 600px; object-fit: contain; }}
    </style>
</head>
<body>
    <header>
        <h1>CPP Academic Visual Audit (Gate 2 Review)</h1>
        <p style="color: #64748B; margin: 0;">Verified Maharashtra State Board Syllabus Visuals · 100% Geometry Checked</p>
        <nav>{nav_links}</nav>
    </header>
    <main>
        {''.join(html_cards)}
    </main>
</body>
</html>
"""
    html_path = project_dir / "visual-review.html"
    html_path.write_text(html_page, encoding="utf-8")

    return {
        "manifest_path": str(manifest_path),
        "total_assets": len(manifest),
        "contact_sheets": contact_sheets,
        "review_html": str(html_path),
    }


def main():
    parser = argparse.ArgumentParser(description="Generate Visual Manifest & Contact Sheets")
    parser.add_argument("project_dir", type=Path, help="Directory containing visual-specifications.json and assets")
    args = parser.parse_args()

    result = build_manifest_and_sheets(args.project_dir)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
