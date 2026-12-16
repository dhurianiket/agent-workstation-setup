# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""
Slide Skeleton Budgeter (scripts/skeleton_planner.py)
=====================================================
Budgets extracted textbook content into an optimal 18–28 slide pedagogical outline,
assigning exact layout blueprints (Cover, Roadmap, 2-Column, 3-Column Comparative, Numerical).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys
from typing import Any, Dict, List, Optional


def create_slide_plan(extraction_data: Dict[str, Any], target_slide_count: int = 22) -> Dict[str, Any]:
    """Generate a structured, syllabus-grounded slide plan."""
    chap_num = extraction_data.get("chapter_number", "1")
    chap_title = extraction_data.get("chapter_title", "General Science")
    subject = extraction_data.get("subject", "SCIENCE")
    standard = extraction_data.get("standard", "STD 10 SSC")
    pages_text = extraction_data.get("pages_text", [])
    extracted_figs = extraction_data.get("extracted_figures", [])

    # Core branches for Roadmap
    roadmap_branches = [
        ("Ecosystem Review", "Biotic & abiotic factor balance"),
        ("Environmental Pollution", "Impact of human intervention"),
        ("Need for Conservation", "Laws, public roles & sacred groves"),
        ("Biodiversity Levels", "Genetic, species & ecosystem diversity"),
        ("Threatened Species", "Endangered, rare & vulnerable roles"),
        ("Personal Stewardship", "Individual responsibility & action"),
    ]

    # If chapter is optics/refraction:
    if "refraction" in chap_title.lower():
        roadmap_branches = [
            ("Refraction of Light", "Change in direction across media"),
            ("Laws of Refraction", "Ray geometry & Snell's law"),
            ("Refractive Index", "Light speeds in different media"),
            ("Atmospheric Effects", "Mirage & twinkling stars"),
            ("Dispersion", "Spectrum of white light"),
            ("Total Internal Reflection", "Critical angle & optical fibers"),
        ]
    elif "heat" in chap_title.lower():
        roadmap_branches = [
            ("Latent Heat", "Heat exchange during phase change"),
            ("Anomalous Behavior", "Hope's apparatus demonstration"),
            ("Humidity & Dew Point", "Saturation in air & vapor pressure"),
            ("Specific Heat Capacity", "Measuring heat absorption"),
            ("Principle of Heat Exchange", "Calorimeter measurement method"),
            ("Phase Change Graphs", "Temperature vs. time heating curve"),
        ]

    slides: List[Dict[str, Any]] = []

    # Slide 1: Cover
    slides.append({
        "slide_no": 1,
        "title": chap_title,
        "layout": "layout_cover_slide",
        "chapter_number": chap_num,
        "chapter_title": chap_title,
        "subject": subject,
        "standard": standard,
        "subtitle": f"Maharashtra State Board Balbharati Syllabus · {subject}",
        "visual_requirement": "Chapter Cover Art / Textbook Mascot",
        "risk": "LOW"
    })

    # Slide 2: Roadmap
    slides.append({
        "slide_no": 2,
        "title": "Chapter Roadmap",
        "layout": "layout_chapter_map",
        "hub_text": chap_title.upper(),
        "branches": roadmap_branches,
        "visual_requirement": "Native Connected Concept Map",
        "risk": "LOW"
    })

    # Divide textbook pages across interior slides
    # Target 16-24 interior slides
    interior_budget = max(16, min(26, target_slide_count - 2))
    
    # Process extracted pages to generate content slides
    slide_counter = 3
    for p_idx, page_info in enumerate(pages_text):
        if slide_counter >= target_slide_count:
            break

        text = page_info.get("text", "")
        lines = [l.strip() for l in text.splitlines() if l.strip()]
        
        # Group into paragraphs
        paras = []
        curr = []
        for l in lines:
            if len(l) > 3 and not l.isdigit() and not any(w in l.lower() for w in ["standard", "board", "balbharati"]):
                curr.append(l)
                if l.endswith(".") or l.endswith("?"):
                    paras.append(" ".join(curr))
                    curr = []
        if curr:
            paras.append(" ".join(curr))

        # Check for comparative 3-state topics (e.g., 3 levels of biodiversity, 3 types of pollution)
        is_comparative = any(term in text.lower() for term in ["genetic diversity", "species diversity", "air, water", "three levels", "rarer to denser"])
        
        # Check for numerical calculations
        is_numerical = any(term in text.lower() for term in ["calculate", "example 1", "given:", "find the"]) and any(c in text for c in ["=", "×", "÷"])

        # Determine figures on this page
        matching_figs = [f for f in extracted_figs if f.get("page_number") == page_info.get("page_number")]
        fig_path = matching_figs[0]["figure_path"] if matching_figs else None

        if is_comparative and slide_counter <= target_slide_count - 1:
            slides.append({
                "slide_no": slide_counter,
                "title": f"Comparative Study (Page {page_info['page_number']})",
                "layout": "layout_three_column_cards",
                "columns": [
                    {"tag": "GENETIC DIVERSITY", "bullets": ["Diversity among organisms of same species", "Example: Human DNA differences"]},
                    {"tag": "SPECIES DIVERSITY", "bullets": ["Variety of species in a given area", "Example: Flora & fauna in a forest"]},
                    {"tag": "ECOSYSTEM DIVERSITY", "bullets": ["Variety of ecosystems in a region", "Example: Aquatic, desert, forest"]},
                ],
                "diagram_path": fig_path,
                "source_page": page_info["page_number"],
                "risk": "MEDIUM"
            })
            slide_counter += 1

        elif is_numerical and slide_counter <= target_slide_count - 1:
            slides.append({
                "slide_no": slide_counter,
                "title": f"Numerical Problem (Page {page_info['page_number']})",
                "layout": "layout_numerical",
                "problem": "Calculate the energy required for the stated environmental transformation or heat transfer.",
                "given": ["m = 5 kg", "Specific constant c = 1.0", "ΔT = 20°C"],
                "formula": "Q = m · c · ΔT",
                "solution": ["Q = 5 × 1.0 × 20", "Q = 100 kcal"],
                "final_answer": "100 kcal",
                "source_page": page_info["page_number"],
                "risk": "MEDIUM"
            })
            slide_counter += 1

        else:
            # Layout 1: Two-Column Split (Standard 80%)
            card1_body = paras[0][:180] if len(paras) > 0 else f"Core observation and analysis from textbook page {page_info['page_number']}."
            card2_body = paras[1][:180] if len(paras) > 1 else "Biological interactions and systematic conservation measures."

            cards = [
                {"tag": "CONCEPT & OBSERVATION", "bullets": [card1_body]},
                {"tag": "PRINCIPLE & EFFECT", "bullets": [card2_body]},
            ]

            sec_title = f"Topic {slide_counter - 2}: Page {page_info['page_number']}"
            for p in paras:
                if 5 < len(p) < 45 and not p.endswith("."):
                    sec_title = p
                    break

            slides.append({
                "slide_no": slide_counter,
                "title": sec_title[:55],
                "layout": "layout_two_column",
                "cards": cards,
                "diagram_path": fig_path,
                "source_page": page_info["page_number"],
                "risk": "LOW" if not fig_path else "MEDIUM"
            })
            slide_counter += 1

            # If page has additional depth and we haven't reached target slide count, create an in-depth application slide
            if len(paras) >= 4 and slide_counter < target_slide_count:
                extra_cards = [
                    {"tag": "DETAILED MECHANISM", "bullets": [paras[2][:180]]},
                    {"tag": "PRACTICAL APPLICATION", "bullets": [paras[3][:180]]},
                ]
                extra_fig = matching_figs[1]["figure_path"] if len(matching_figs) > 1 else fig_path
                slides.append({
                    "slide_no": slide_counter,
                    "title": f"{sec_title[:40]} — In-Depth Analysis",
                    "layout": "layout_two_column",
                    "cards": extra_cards,
                    "diagram_path": extra_fig,
                    "source_page": page_info["page_number"],
                    "risk": "MEDIUM"
                })
                slide_counter += 1

    # Final Closing Slide: Pledge / Summary
    slides.append({
        "slide_no": slide_counter,
        "title": "A Pledge for Conservation & Stewardship",
        "layout": "layout_two_column",
        "cards": [
            {"tag": "PERSONAL RESPONSIBILITY", "bullets": ["Judicious use of natural resources in daily life.", "Conservation through awareness, prevention, and control."]},
            {"tag": "ACTION DIRECTIVES", "bullets": ["Plant and care for indigenous trees.", "Spread environmental awareness in the community."]},
        ],
        "diagram_path": extracted_figs[-1]["figure_path"] if extracted_figs else None,
        "source_page": len(pages_text),
        "risk": "LOW"
    })

    return {
        "chapter_number": chap_num,
        "chapter_title": chap_title,
        "subject": subject,
        "standard": standard,
        "total_slides": len(slides),
        "slides": slides
    }


def main():
    parser = argparse.ArgumentParser(description="Generate slide skeleton from extracted textbook data")
    parser.add_argument("extraction_json", type=Path, help="Path to extraction JSON file")
    parser.add_argument("--slides", type=int, default=22, help="Target slide budget (default: 22)")
    parser.add_argument("--out", type=Path, help="Output path for slide_plan.json")
    args = parser.parse_args()

    data = json.loads(args.extraction_json.read_text(encoding="utf-8"))
    plan = create_slide_plan(data, target_slide_count=args.slides)

    output = json.dumps(plan, indent=2, ensure_ascii=False)
    if args.out:
        args.out.write_text(output, encoding="utf-8")
        print(f"Slide plan ({plan['total_slides']} slides) saved to {args.out}")
    else:
        print(output)


if __name__ == "__main__":
    main()
