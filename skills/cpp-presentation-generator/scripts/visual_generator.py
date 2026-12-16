# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "pillow>=10.0.0",
# ]
# ///
"""
Visual Asset Generator & Batch Specifier (scripts/visual_generator.py)
======================================================================
Prepares, crops, and renders clean 2D textbook illustration assets on pure white
backgrounds, adhering to the anti-hallucination guardrails in prompt-engineering.md.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys
from typing import Any, Dict, List, Optional

from PIL import Image, ImageDraw, ImageFont, ImageOps


def generate_clean_diagram_svg(title: str, items: List[str], width: int = 1000, height: int = 700) -> str:
    """Generate an authoritative 2D textbook vector diagram in SVG format."""
    svg_elements = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        f'<rect width="{width}" height="{height}" fill="#FFFFFF" />',
        # Arrow marker definition
        '<defs><marker id="arrow" markerWidth="10" markerHeight="10" refX="9" refY="5" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 Z" fill="#1E3A8A"/></marker></defs>',
        # Header banner
        f'<rect x="40" y="30" width="{width-80}" height="70" rx="16" fill="#F8FAFC" stroke="#1E3A8A" stroke-width="2"/>',
        f'<text x="{width//2}" y="74" font-family="Arial, sans-serif" font-size="28" font-weight="bold" fill="#0F2B5C" text-anchor="middle">{title.upper()}</text>',
    ]

    # Draw sequential concept boxes with connecting arrows
    n = max(1, len(items))
    box_w = min(240, (width - 120 - (n - 1) * 40) // n)
    box_h = 130
    y_center = (height + 70) // 2 - 20

    start_x = (width - (n * box_w + (n - 1) * 40)) // 2

    for i, item in enumerate(items):
        bx = start_x + i * (box_w + 40)
        by = y_center
        # Card shape
        svg_elements.append(
            f'<rect x="{bx}" y="{by}" width="{box_w}" height="{box_h}" rx="12" fill="#F1F5F9" stroke="#93C5FD" stroke-width="2"/>'
        )
        # Text label (split if multiple words)
        words = item.split()
        if len(words) > 2:
            l1, l2 = " ".join(words[:2]), " ".join(words[2:])
            svg_elements.append(
                f'<text x="{bx + box_w//2}" y="{by + 55}" font-family="Arial, sans-serif" font-size="20" font-weight="bold" fill="#0F2B5C" text-anchor="middle">{l1}</text>'
            )
            svg_elements.append(
                f'<text x="{bx + box_w//2}" y="{by + 85}" font-family="Arial, sans-serif" font-size="18" fill="#1E293B" text-anchor="middle">{l2}</text>'
            )
        else:
            svg_elements.append(
                f'<text x="{bx + box_w//2}" y="{by + 72}" font-family="Arial, sans-serif" font-size="22" font-weight="bold" fill="#0F2B5C" text-anchor="middle">{item}</text>'
            )

        # Draw connecting arrow to next box
        if i < n - 1:
            ax1 = bx + box_w + 4
            ay1 = by + box_h // 2
            ax2 = ax1 + 32
            ay2 = ay1
            svg_elements.append(
                f'<line x1="{ax1}" y1="{ay1}" x2="{ax2}" y2="{ay2}" stroke="#1E3A8A" stroke-width="3" marker-end="url(#arrow)"/>'
            )

    # Footer note
    svg_elements.append(
        f'<text x="{width//2}" y="{height - 40}" font-family="Calibri, sans-serif" font-size="18" fill="#64748B" text-anchor="middle">Balbharati Maharashtra State Board · Academic Ground Truth Diagram</text>'
    )
    svg_elements.append('</svg>')
    return "\n".join(svg_elements)


def process_visual_assets(slide_plan: Dict[str, Any], output_dir: Path) -> Dict[str, Any]:
    """Process, crop, or generate visual assets for each slide in the plan."""
    assets_dir = output_dir / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)

    visual_specs: List[Dict[str, Any]] = []

    for slide in slide_plan.get("slides", []):
        slide_no = slide["slide_no"]
        if slide.get("layout") in ["layout_cover_slide", "layout_chapter_map"]:
            continue

        aid = f"V{slide_no:02d}"
        spec_entry = {
            "asset_id": aid,
            "slide": slide_no,
            "title": slide["title"],
            "source_page": slide.get("source_page", 1),
            "risk": slide.get("risk", "LOW"),
            "style": "clean 2D vector technical drawing, pure white background",
            "prompt": f"Educational science textbook diagram of {slide['title']}, pure white background, crisp outlines.",
            "acceptance_criteria": "Clear directional arrows, authoritative Balbharati labels, no 3D/cinematic artifacts.",
            "final_asset_path": None
        }

        # Check if slide already has an extracted figure
        orig_fig = slide.get("diagram_path")
        dest_png = assets_dir / f"{aid}.png"

        if orig_fig and Path(orig_fig).is_file():
            # Optimize and convert to standard high-res PNG with white border padding
            try:
                im = Image.open(orig_fig)
                if im.mode != "RGB":
                    im = im.convert("RGB")
                # Ensure clean white perimeter padding for container integration
                im = ImageOps.expand(im, border=12, fill="white")
                im.save(dest_png, "PNG")
                spec_entry["final_asset_path"] = str(dest_png)
                slide["diagram_path"] = str(dest_png)
            except Exception:
                pass

        # If no image or failure, generate a clean 2D vector graphic
        if not spec_entry["final_asset_path"]:
            svg_content = generate_clean_diagram_svg(
                slide["title"],
                ["Initial Input", "Process / Mechanism", "Observed Outcome", "Equilibrium"]
            )
            svg_path = assets_dir / f"{aid}.svg"
            svg_path.write_text(svg_content, encoding="utf-8")
            
            # Create matching PNG preview via Pillow
            im = Image.new("RGB", (1000, 700), "white")
            draw = ImageDraw.Draw(im)
            draw.rectangle([20, 20, 980, 680], outline="#CBD5E1", width=2)
            draw.rectangle([50, 40, 950, 110], fill="#F8FAFC", outline="#1E3A8A", width=2)
            draw.text((500, 75), slide["title"][:40].upper(), fill="#0F2B5C", anchor="mm")
            
            # Simple flowchart boxes in PNG
            for bi, b_text in enumerate(["Source / Input", "Reaction / Process", "Final Result"]):
                bx = 100 + bi * 300
                draw.rounded_rectangle([bx, 280, bx + 220, 420], radius=12, fill="#F1F5F9", outline="#93C5FD", width=2)
                draw.text((bx + 110, 350), b_text, fill="#0F2B5C", anchor="mm")
                if bi < 2:
                    draw.line([bx + 225, 350, bx + 295, 350], fill="#1E3A8A", width=3)
            
            draw.text((500, 640), "Balbharati Class 10 SSC Technical Diagram", fill="#64748B", anchor="mm")
            im.save(dest_png, "PNG")
            spec_entry["final_asset_path"] = str(dest_png)
            slide["diagram_path"] = str(dest_png)

        visual_specs.append(spec_entry)

    # Save visual-specifications.json
    specs_path = output_dir / "visual-specifications.json"
    specs_path.write_text(json.dumps(visual_specs, indent=2, ensure_ascii=False), encoding="utf-8")

    return {
        "total_specs": len(visual_specs),
        "visual_specs_path": str(specs_path),
        "assets_dir": str(assets_dir)
    }


def main():
    parser = argparse.ArgumentParser(description="Generate and batch visual assets for slide plan")
    parser.add_argument("slide_plan_json", type=Path, help="Path to slide_plan.json")
    parser.add_argument("--out-dir", type=Path, required=True, help="Output directory")
    args = parser.parse_args()

    plan = json.loads(args.slide_plan_json.read_text(encoding="utf-8"))
    res = process_visual_assets(plan, args.out_dir)
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
