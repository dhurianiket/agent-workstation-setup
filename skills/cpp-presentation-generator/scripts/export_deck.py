# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "pymupdf>=1.24.0",
#     "pillow>=10.0.0",
# ]
# ///
"""
Companion PDF Exporter & Render Engine (scripts/export_deck.py)
==============================================================
Renders high-fidelity, student-ready 16:9 widescreen companion PDFs matching
the presentation deck without requiring Microsoft Office license or GUI automation.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any, Dict, List

import fitz  # PyMuPDF

PT_WIDTH = 13.333 * 72.0   # 960.0 pt
PT_HEIGHT = 7.5 * 72.0     # 540.0 pt


def hex_to_rgb(hex_code: str) -> tuple[float, float, float]:
    """Convert hex string (e.g. '0F2B5C') to 0.0-1.0 RGB tuple for PyMuPDF."""
    h = hex_code.lstrip("#")
    return tuple(int(h[i:i+2], 16) / 255.0 for i in (0, 2, 4))


def render_pdf_deck(slide_plan: Dict[str, Any], output_pdf_path: Path) -> Dict[str, Any]:
    """Build a student-ready 16:9 companion PDF matching the slide plan."""
    doc = fitz.open()

    chap_num = slide_plan.get("chapter_number", "1")
    chap_title = slide_plan.get("chapter_title", "CHAPTER")
    subject = slide_plan.get("subject", "SCIENCE")
    standard = slide_plan.get("standard", "STD 10 SSC")

    navy_rgb = hex_to_rgb("0F2B5C")
    slate_blue_rgb = hex_to_rgb("1E3A8A")
    amber_rgb = hex_to_rgb("F59E0B")
    card_border_rgb = hex_to_rgb("CBD5E1")
    bg_rgb = hex_to_rgb("F8FAFC")
    gray_rgb = hex_to_rgb("64748B")

    for slide in slide_plan.get("slides", []):
        page = doc.new_page(width=PT_WIDTH, height=PT_HEIGHT)
        layout = slide.get("layout", "layout_two_column")

        # Canvas background fill
        page.draw_rect(fitz.Rect(0, 0, PT_WIDTH, PT_HEIGHT), color=None, fill=bg_rgb)

        if layout == "layout_cover_slide":
            # Cover Slide Layout
            page.draw_rect(fitz.Rect(43, 43, PT_WIDTH - 43, 52), fill=navy_rgb)
            page.insert_text(fitz.Point(43, 100), "Chate Prep+\nTHE NEXT LEVEL OF PREPARATION", fontsize=14, color=navy_rgb)
            
            # Main Box
            main_rect = fitz.Rect(43, 140, 580, 440)
            page.draw_rect(main_rect, color=slate_blue_rgb, fill=hex_to_rgb("FFFFFF"), width=1.5)
            
            # Metadata Pill
            meta_rect = fitz.Rect(72, 170, 320, 205)
            page.draw_rect(meta_rect, color=amber_rgb, fill=hex_to_rgb("FFFBEB"), width=1)
            page.insert_text(fitz.Point(90, 194), f"{subject.upper()}  |  {standard.upper()}", fontsize=11, color=navy_rgb)
            
            # Chapter Number & Title
            page.insert_text(fitz.Point(72, 240), f"CHAPTER {chap_num}", fontsize=16, color=gray_rgb)
            page.insert_text(fitz.Point(72, 280), chap_title.upper(), fontsize=28, color=navy_rgb)
            
            # Subtitle
            sub = slide.get("subtitle", "Maharashtra State Board Class 10 SSC")
            page.insert_text(fitz.Point(72, 360), sub[:65], fontsize=13, color=hex_to_rgb("1E293B"))
            
            # Bottom Amber line
            page.draw_rect(fitz.Rect(43, PT_HEIGHT - 50, PT_WIDTH - 43, PT_HEIGHT - 44), fill=amber_rgb)

        else:
            # Interior Slide Persistent Chrome
            # 1. Top Pill Banner
            banner_rect = fitz.Rect(43.2, 28.8, PT_WIDTH - 43.2, 28.8 + 54.0)
            page.draw_rect(banner_rect, color=slate_blue_rgb, fill=bg_rgb, width=1.5)
            
            title_text = slide.get("title", "")
            page.insert_text(fitz.Point(70, 62), title_text[:50], fontsize=20, color=navy_rgb)

            # 3x3 Dots
            for r in range(3):
                for c in range(3):
                    page.draw_circle(fitz.Point(PT_WIDTH - 75 + c * 10, 46 + r * 10), 2.5, fill=amber_rgb, color=None)

            # 2. Bottom-Right Chapter Stack
            page.insert_text(fitz.Point(PT_WIDTH - 250, PT_HEIGHT - 65), f"{subject.upper()} | {standard.upper()}", fontsize=9, color=gray_rgb)
            page.insert_text(fitz.Point(PT_WIDTH - 250, PT_HEIGHT - 50), f"CHAPTER {chap_num}", fontsize=9, color=gray_rgb)
            page.insert_text(fitz.Point(PT_WIDTH - 250, PT_HEIGHT - 32), chap_title.upper()[:24], fontsize=12, color=navy_rgb)

            # 3. Watermark
            page.insert_text(fitz.Point(43.2, PT_HEIGHT - 32), "Chate Prep+  |  THE NEXT LEVEL OF PREPARATION", fontsize=8.5, color=hex_to_rgb("94A3B8"))

            # Layout 4: Chapter Map
            if layout == "layout_chapter_map":
                hub_rect = fitz.Rect(378, 220, 580, 310)
                page.draw_rect(hub_rect, color=amber_rgb, fill=hex_to_rgb("FFFBEB"), width=1.5)
                page.insert_text(fitz.Point(400, 270), chap_title.upper()[:20], fontsize=16, color=navy_rgb)

                branches = slide.get("branches", [])
                for b_idx, branch in enumerate(branches[:6]):
                    is_left = b_idx < 3
                    row = b_idx if is_left else (b_idx - 3)
                    bx = 43.2 if is_left else 662.4
                    by = 104.4 + row * 111.6
                    b_rect = fitz.Rect(bx, by, bx + 252, by + 90)
                    page.draw_rect(b_rect, color=hex_to_rgb("93C5FD"), fill=hex_to_rgb("FFFFFF"), width=1)
                    
                    b_title = branch[0] if isinstance(branch, (tuple, list)) else branch
                    b_sub = branch[1] if isinstance(branch, (tuple, list)) and len(branch) > 1 else ""
                    page.insert_text(fitz.Point(bx + 15, by + 35), b_title.upper()[:26], fontsize=12, color=navy_rgb)
                    if b_sub:
                        page.insert_text(fitz.Point(bx + 15, by + 60), b_sub[:34], fontsize=10, color=hex_to_rgb("1E293B"))

            elif layout == "layout_three_column_cards":
                cols = slide.get("columns", [])
                for c_idx, col in enumerate(cols[:3]):
                    cx = 43.2 + c_idx * 295.2
                    c_rect = fitz.Rect(cx, 100.8, cx + 280.8, 100.8 + 126.0)
                    page.draw_rect(c_rect, color=card_border_rgb, fill=hex_to_rgb("FFFFFF"), width=1)
                    page.insert_text(fitz.Point(cx + 12, 126), col.get("tag", "TOPIC").upper()[:24], fontsize=11, color=navy_rgb)
                    
                    b_y = 150
                    for bullet in col.get("bullets", [])[:2]:
                        page.insert_text(fitz.Point(cx + 12, b_y), f"• {bullet[:34]}", fontsize=10, color=hex_to_rgb("1E293B"))
                        b_y += 20

                    # Bottom Diagram Slot
                    diag_rect = fitz.Rect(cx, 241.2, cx + 280.8, 241.2 + 183.6)
                    page.draw_rect(diag_rect, color=card_border_rgb, fill=hex_to_rgb("FFFFFF"), width=1)

            elif layout == "layout_numerical":
                # Problem Statement
                page.draw_rect(fitz.Rect(43.2, 100.8, PT_WIDTH - 43.2, 205.2), color=card_border_rgb, fill=hex_to_rgb("FFFFFF"), width=1)
                page.insert_text(fitz.Point(60, 126), "PROBLEM STATEMENT", fontsize=11, color=navy_rgb)
                page.insert_text(fitz.Point(60, 155), slide.get("problem", "")[:120], fontsize=12, color=hex_to_rgb("1E293B"))

                # Given Card
                page.draw_rect(fitz.Rect(43.2, 219.6, 424.8, 424.8), color=card_border_rgb, fill=hex_to_rgb("FFFFFF"), width=1)
                page.insert_text(fitz.Point(60, 245), "GIVEN PARAMETERS", fontsize=11, color=navy_rgb)
                gy = 275
                for g in slide.get("given", []):
                    page.insert_text(fitz.Point(60, gy), f"• {g}", fontsize=11, color=hex_to_rgb("1E293B"))
                    gy += 24

                # Solution Card
                sol_rect = fitz.Rect(446.4, 219.6, PT_WIDTH - 43.2, 424.8)
                page.draw_rect(sol_rect, color=hex_to_rgb("93C5FD"), fill=hex_to_rgb("FFFFFF"), width=1)
                page.insert_text(fitz.Point(465, 245), "FORMULA & SOLUTION", fontsize=11, color=navy_rgb)
                
                # Formula pill
                page.draw_rect(fitz.Rect(465, 260, PT_WIDTH - 65, 305), color=amber_rgb, fill=hex_to_rgb("FFFBEB"), width=1)
                page.insert_text(fitz.Point(485, 290), slide.get("formula", ""), fontsize=14, color=navy_rgb)

            else:
                # Layout 1: Two-Column Split
                cards = slide.get("cards", [])
                card_h = 160.0 if len(cards) <= 2 else 105.0
                card_y = 100.8
                for ci, c in enumerate(cards[:2]):
                    c_rect = fitz.Rect(43.2, card_y, 424.8, card_y + card_h)
                    page.draw_rect(c_rect, color=card_border_rgb, fill=hex_to_rgb("FFFFFF"), width=1)
                    page.insert_text(fitz.Point(60, card_y + 24), c.get("tag", "CONCEPT").upper()[:30], fontsize=11, color=navy_rgb)
                    
                    by = card_y + 50
                    for bullet in c.get("bullets", [])[:2]:
                        page.insert_text(fitz.Point(60, by), f"{bullet[:55]}", fontsize=11, color=hex_to_rgb("1E293B"))
                        by += 22
                    card_y += card_h + 15.0

                # Right Diagram Container
                diag_rect = fitz.Rect(446.4, 100.8, PT_WIDTH - 43.2, 446.4)
                page.draw_rect(diag_rect, color=card_border_rgb, fill=hex_to_rgb("FFFFFF"), width=1)
                
                # Embed diagram image if available
                img_path = slide.get("diagram_path")
                if img_path and Path(img_path).is_file():
                    try:
                        # Insert image centered in container
                        img_rect = fitz.Rect(460, 115, PT_WIDTH - 60, 430)
                        page.insert_image(img_rect, filename=str(img_path), keep_proportion=True)
                    except Exception:
                        pass

    output_pdf_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(output_pdf_path))
    doc.close()

    return {
        "status": "PASS",
        "output_pdf": str(output_pdf_path),
        "total_pages": len(slide_plan.get("slides", []))
    }


def main():
    parser = argparse.ArgumentParser(description="Export student-ready companion PDF from slide plan")
    parser.add_argument("slide_plan_json", type=Path, help="Path to slide_plan.json")
    parser.add_argument("output_pdf", type=Path, help="Target PDF path")
    args = parser.parse_args()

    plan = json.loads(args.slide_plan_json.read_text(encoding="utf-8"))
    res = render_pdf_deck(plan, args.output_pdf)
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
