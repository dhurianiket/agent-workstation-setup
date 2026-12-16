# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "python-pptx>=1.0.0",
#     "pillow>=10.0.0",
#     "pytest>=7.0.0",
# ]
# ///
"""
Comprehensive Test Suite for cpp_deck_engine.py & validate_scaffold.py
======================================================================
Tests all layouts, geometry bounds, anti-flattening protections, and academic formatting.
"""

from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from PIL import Image
import pytest
from pptx import Presentation
from pptx.util import Inches, Pt

# Add scripts directory to path
SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import cpp_deck_engine as engine
import validate_scaffold as validator


def test_init_and_metadata():
    prs = engine.create_cpp_deck(
        chapter_number=5,
        chapter_title="Heat",
        subject="SCIENCE 01",
        standard="STD 10 SSC"
    )
    assert prs.slide_width == Inches(13.333)
    assert prs.slide_height == Inches(7.5)
    assert prs._cpp_context["chapter_title"] == "Heat"
    assert prs._cpp_context["chapter_number"] == 5


def test_cover_slide():
    prs = engine.create_cpp_deck(
        chapter_number=5,
        chapter_title="Heat",
        subject="SCIENCE 01"
    )
    slide = engine.layout_cover_slide(
        prs,
        chapter_number=5,
        chapter_title="Heat",
        subject="SCIENCE 01",
        subtitle="Latent heat, anomalous behavior of water, specific heat capacity"
    )
    shape_names = [s.name for s in slide.shapes]
    assert "cover-brand" in shape_names
    assert "cover-chap-title" in shape_names
    assert "cover-meta-pill" in shape_names


def test_chapter_roadmap():
    prs = engine.create_cpp_deck(
        chapter_number=6,
        chapter_title="Refraction of Light"
    )
    branches = [
        ("Refraction", "Change in direction of light"),
        ("Laws of Refraction", "Ray geometry + Snell's law"),
        ("Refractive Index", "Light speeds across media"),
        ("Atmospheric Effects", "Mirage, twinkling stars"),
        ("Dispersion", "Spectrum of white light"),
        ("Total Internal Reflection", "Critical angle, optical fibers"),
    ]
    slide = engine.layout_chapter_map(prs, "Chapter Roadmap", branches)
    shape_names = [s.name for s in slide.shapes]
    assert "chapter-hub" in shape_names
    assert "hub-text" in shape_names
    connectors = [s for s in slide.shapes if s.name.startswith("hub-connector")]
    assert len(connectors) == 6


def test_two_column_with_formula():
    with TemporaryDirectory() as tmp_dir:
        prs = engine.create_cpp_deck(chapter_number=5, chapter_title="Heat")
        cards = [
            {"tag": "LATENT HEAT OF FUSION", "bullets": ["Amount of heat energy absorbed at constant temperature by unit mass of solid to convert into liquid."]},
            {"tag": "SPECIFIC LATENT HEAT", "bullets": ["Heat energy per unit mass required for phase change."]},
        ]
        dummy_img = Path(tmp_dir) / "diag.png"
        Image.new("RGB", (600, 450), "white").save(dummy_img)

        slide = engine.layout_two_column(
            prs,
            "Latent Heat of Transformation",
            cards,
            diagram_path=dummy_img,
            formula="Q = m · L"
        )
        shape_names = [s.name for s in slide.shapes]
        assert "header-pill" in shape_names
        assert "chapter-stack" in shape_names
        assert "formula-pill" in shape_names
        assert "diagram-container" in shape_names


def test_three_column_comparative():
    prs = engine.create_cpp_deck(chapter_number=6, chapter_title="Refraction of Light")
    cols = [
        {"tag": "RARER TO DENSER", "bullets": ["Ray bends towards normal", "i > r"]},
        {"tag": "DENSER TO RARER", "bullets": ["Ray bends away from normal", "i < r"]},
        {"tag": "NORMAL INCIDENCE", "bullets": ["Ray passes straight through", "i = r = 0°"]},
    ]
    slide = engine.layout_three_column_cards(prs, "Comparative Refraction", cols)
    shape_names = [s.name for s in slide.shapes]
    assert "column-card-1" in shape_names
    assert "column-card-2" in shape_names
    assert "column-card-3" in shape_names
    assert "column-diagram-1" in shape_names


def test_numerical_layout():
    prs = engine.create_cpp_deck(chapter_number=5, chapter_title="Heat")
    slide = engine.layout_numerical(
        prs,
        "Numerical: Heat Absorbed",
        "How much heat energy is required to raise the temperature of 5 kg of water from 20°C to 100°C?",
        ["m = 5 kg", "c = 1 kcal/(kg·°C)", "ΔT = 100 - 20 = 80°C"],
        "Q = m · c · ΔT",
        ["Q = 5 × 1 × 80", "Q = 400 kcal"],
        final_answer="Q = 400 kcal"
    )
    shape_names = [s.name for s in slide.shapes]
    assert "problem-card" in shape_names
    assert "given-card" in shape_names
    assert "solution-card" in shape_names
    assert "formula-pill" in shape_names


def test_preflight_rejection():
    # Test that overlong text raises ValueError
    with pytest.raises(ValueError):
        engine._short_text_preflight("word " * 150, 3.0, size=16.0, max_lines=3)

    # Test that unbroken words too wide raise ValueError
    with pytest.raises(ValueError):
        engine._short_text_preflight("supercalifragilisticexpialidocious_unbroken_long_token", 2.0, size=16.0)


def test_full_deck_audit_pass():
    with TemporaryDirectory() as tmp_dir:
        prs = engine.create_cpp_deck(chapter_number=6, chapter_title="Refraction of Light")
        engine.layout_cover_slide(prs, chapter_number=6, chapter_title="Refraction of Light")
        
        cards = [{"tag": "DEFINITION", "bullets": ["Change in direction of light when passing media."]}]
        engine.layout_two_column(prs, "Refraction Concept", cards)
        
        out_file = Path(tmp_dir) / "audit_test.pptx"
        prs.save(out_file)

        audit_result = validator.audit_deck(out_file)
        assert audit_result["passed"] is True
        assert len(audit_result["errors"]) == 0
        assert audit_result["total_slides"] == 2


if __name__ == "__main__":
    pytest.main(["-v", str(__file__)])
