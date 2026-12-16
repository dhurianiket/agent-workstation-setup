# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "python-pptx>=1.0.0",
#     "pillow>=10.0.0",
# ]
# ///
"""
Validate CPP Deck Scaffold & Architecture (scripts/validate_scaffold.py)
=======================================================================
Performs strict geometric, typographic, and architectural audit on generated .pptx decks.
Ensures zero flattened screenshots, verified chrome bounds, and no text overflow.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any, Dict, List

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.util import Inches, Pt

EXPECTED_WIDTH_INCHES = 13.333
EXPECTED_HEIGHT_INCHES = 7.5
MAX_BODY_LINES = 4


def audit_deck(pptx_path: Path) -> Dict[str, Any]:
    if not pptx_path.is_file():
        raise FileNotFoundError(f"PPTX file not found: {pptx_path}")

    prs = Presentation(str(pptx_path))
    slide_w = round(prs.slide_width / 914400, 3)
    slide_h = round(prs.slide_height / 914400, 3)

    results: Dict[str, Any] = {
        "file": str(pptx_path),
        "total_slides": len(prs.slides),
        "canvas_size": {"width": slide_w, "height": slide_h},
        "canvas_size_valid": (slide_w == EXPECTED_WIDTH_INCHES and slide_h == EXPECTED_HEIGHT_INCHES),
        "slides_audit": [],
        "errors": [],
        "warnings": [],
        "passed": True,
    }

    if not results["canvas_size_valid"]:
        results["errors"].append(
            f"Invalid canvas dimensions: {slide_w}x{slide_h} inches. Expected 13.333x7.5 inches."
        )
        results["passed"] = False

    for idx, slide in enumerate(prs.slides):
        slide_no = idx + 1
        slide_rep: Dict[str, Any] = {
            "slide_no": slide_no,
            "shape_count": len(slide.shapes),
            "chrome": {},
            "issues": [],
            "native_text_count": 0,
            "picture_count": 0,
        }

        # Check for shapes
        shape_names = [s.name for s in slide.shapes]
        
        # Cover slide detection
        is_cover = any("cover" in name.lower() for name in shape_names) or slide_no == 1

        if not is_cover:
            # Check interior chrome: header-pill, chapter-stack
            has_header = "header-pill" in shape_names
            has_stack = "chapter-stack" in shape_names
            slide_rep["chrome"]["has_header_pill"] = has_header
            slide_rep["chrome"]["has_chapter_stack"] = has_stack

            if not has_header:
                slide_rep["issues"].append("Missing required 'header-pill' top banner.")
            if not has_stack:
                slide_rep["issues"].append("Missing required 'chapter-stack' footer badge.")

        for shape in slide.shapes:
            left_in = round(shape.left / 914400, 2)
            top_in = round(shape.top / 914400, 2)
            w_in = round(shape.width / 914400, 2)
            h_in = round(shape.height / 914400, 2)

            # Check bounds within canvas (allow 0.1" margin for edge decorations)
            if left_in < -0.1 or top_in < -0.1:
                slide_rep["issues"].append(
                    f"Shape '{shape.name}' has negative coordinates ({left_in}, {top_in})."
                )
            if (left_in + w_in) > (slide_w + 0.1) or (top_in + h_in) > (slide_h + 0.1):
                slide_rep["issues"].append(
                    f"Shape '{shape.name}' overflows slide boundary (right: {left_in+w_in:.2f}\", bottom: {top_in+h_in:.2f}\")."
                )

            # Check picture vs native text
            if shape.shape_type == MSO_SHAPE_TYPE.PICTURE:
                slide_rep["picture_count"] += 1
                # Ensure picture is not taking entire slide (flattened slide screenshot check)
                if w_in >= 13.0 and h_in >= 7.0:
                    slide_rep["issues"].append(
                        f"CRITICAL: Picture '{shape.name}' fills entire slide! Flattened screenshot prohibited."
                    )

            if shape.has_text_frame:
                slide_rep["native_text_count"] += 1
                tf = shape.text_frame
                # Check for empty or overflowing text boxes
                for p in tf.paragraphs:
                    line_count = len(p.text.split("\v"))
                    if line_count > MAX_BODY_LINES and shape.name.endswith("-body"):
                        slide_rep["issues"].append(
                            f"Text box '{shape.name}' exceeds {MAX_BODY_LINES} lines ({line_count} lines)."
                        )

        if slide_rep["issues"]:
            results["errors"].extend([f"Slide {slide_no}: {issue}" for issue in slide_rep["issues"]])
            results["passed"] = False

        results["slides_audit"].append(slide_rep)

    return results


def main():
    parser = argparse.ArgumentParser(description="Audit CPP Deck Architecture")
    parser.add_argument("pptx_file", type=Path, help="Path to .pptx file to audit")
    parser.add_argument("--json", action="store_true", help="Output audit report as JSON")
    args = parser.parse_args()

    report = audit_deck(args.pptx_file)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"\n=======================================================")
        print(f"AUDIT REPORT FOR: {args.pptx_file.name}")
        print(f"=======================================================")
        print(f"Total Slides: {report['total_slides']}")
        print(f"Canvas:       {report['canvas_size']['width']}\" x {report['canvas_size']['height']}\" (Valid: {report['canvas_size_valid']})")
        print(f"Overall Status: {'[PASS]' if report['passed'] else '[FAIL]'}")
        if report["errors"]:
            print("\nErrors Found:")
            for err in report["errors"]:
                print(f"  - {err}")
        else:
            print("\nAll architecture, layout, and anti-flattening checks passed.")
        print(f"=======================================================\n")

    sys.exit(0 if report["passed"] else 1)


if __name__ == "__main__":
    main()
