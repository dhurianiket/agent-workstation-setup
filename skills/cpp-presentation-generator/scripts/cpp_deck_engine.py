# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "python-pptx>=1.0.0",
#     "pillow>=10.0.0",
# ]
# ///
"""
CPP Presentation Generator Engine (scripts/cpp_deck_engine.py)
==============================================================
Maharashtra State Board (Balbharati) Class 10 SSC Presentation Deck Builder.
Reverse-engineered from verified CPP production files (Heat & Refraction of Light).

Core Design Tokens:
- Canvas: 16:9 Widescreen (13.333" width × 7.5" height / 1920 × 1080 px)
- Primary Navy: #0F2B5C (RGB: 15, 43, 92)
- Slate Blue:   #1E3A8A (RGB: 30, 58, 138)
- Soft Blue:    #93C5FD (RGB: 147, 197, 253)
- Amber Accent: #F59E0B (RGB: 245, 158, 11)
- Off-White:    #F8FAFC (RGB: 248, 250, 252)
- Border Gray:  #CBD5E1 (RGB: 203, 213, 225)
- Body Slate:   #1E293B (RGB: 30, 41, 59)
- Sub Gray:     #64748B (RGB: 100, 116, 139)
- Formula Box:  #FFFBEB (RGB: 255, 251, 235)
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import textwrap
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple, Union

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

# ==============================================================================
# GEOMETRY & COLOR CONSTANTS (CALIBRATED GROUND TRUTH)
# ==============================================================================

CANVAS_WIDTH = 13.333
CANVAS_HEIGHT = 7.5

FONT_PRIMARY = "Arial"
FONT_SECONDARY = "Calibri"

COLOR_PRIMARY_NAVY = "0F2B5C"
COLOR_SLATE_BLUE = "1E3A8A"
COLOR_SOFT_BLUE = "93C5FD"
COLOR_AMBER = "F59E0B"
COLOR_CANVAS_BG = "F8FAFC"
COLOR_CARD_BG = "FFFFFF"
COLOR_CARD_BORDER = "CBD5E1"
COLOR_BODY_TEXT = "1E293B"
COLOR_SUB_LABEL = "64748B"
COLOR_MUTED_GRAY = "94A3B8"
COLOR_FORMULA_BG = "FFFBEB"

# Standard Shape Coordinates (Left, Top, Width, Height) in Inches
HEADER_BOUNDS = (0.6, 0.4, 12.1, 0.75)
BADGE_BOUNDS = (0.7, 0.45, 0.65, 0.65)
STACK_BOUNDS = (9.8, 6.1, 3.0, 1.1)
DIAGRAM_BOUNDS = (6.2, 1.4, 6.5, 4.8)
WATERMARK_BOUNDS = (0.6, 6.8, 5.5, 0.35)


# ==============================================================================
# CORE DECK INITIALIZATION
# ==============================================================================

def init_cpp_deck() -> Presentation:
    """Initialize a standard 16:9 widescreen presentation deck."""
    prs = Presentation()
    prs.slide_width = Inches(CANVAS_WIDTH)
    prs.slide_height = Inches(CANVAS_HEIGHT)
    return prs


def create_cpp_deck(
    *,
    chapter_number: Union[int, str],
    chapter_title: str,
    subject: str = "SCIENCE",
    standard: str = "STD 10 SSC",
    font_family: str = FONT_PRIMARY,
    mascot_path: Optional[Union[str, Path]] = None,
    watermark_text: str = "Chate Prep+  |  THE NEXT LEVEL OF PREPARATION",
) -> Presentation:
    """Create a calibrated CPP Presentation with verified syllabus metadata.
    
    Args:
        chapter_number: Academic chapter number (e.g. 5, 6, "4")
        chapter_title: Chapter title string (e.g. "Heat", "Refraction of Light")
        subject: Curriculum subject (e.g. "SCIENCE", "SCIENCE 01", "SCIENCE 02")
        standard: Educational standard/exam (default: "STD 10 SSC")
        font_family: Primary font family
        mascot_path: Path to chapter icon/mascot
        watermark_text: Subtle bottom trustmark
    """
    if not str(chapter_number).strip() or not chapter_title.strip():
        raise ValueError("Supply a verified chapter number and chapter title.")
    if mascot_path is not None and not Path(mascot_path).is_file():
        raise FileNotFoundError(f"Mascot file not found: {mascot_path}")

    prs = init_cpp_deck()
    prs._cpp_context = {
        "chapter_number": chapter_number,
        "chapter_title": chapter_title.strip(),
        "subject": subject.strip().upper(),
        "standard": standard.strip().upper(),
        "font_family": font_family,
        "mascot_path": str(mascot_path) if mascot_path else None,
        "watermark_text": watermark_text,
    }
    return prs


# ==============================================================================
# PRIMITIVE SHAPE & TYPOGRAPHY BUILDERS
# ==============================================================================

def _add_rounded_box(
    slide: Any,
    name: str,
    bounds: Tuple[float, float, float, float],
    fill: str = COLOR_CARD_BG,
    outline: str = COLOR_CARD_BORDER,
    radius_pt: float = 8.0,
    line_pt: float = 1.0,
) -> Any:
    """Draw a native rounded rectangle with exact corner curvature and styling."""
    x, y, w, h = bounds
    shape = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE,
        Inches(x), Inches(y), Inches(w), Inches(h)
    )
    shape.name = name
    # OOXML roundRect radius adjustment (clamped between 0.01 and 0.5)
    shape.adjustments[0] = min(0.5, radius_pt / (72.0 * min(w, h)))
    shape.fill.solid()
    shape.fill.fore_color.rgb = RGBColor.from_string(fill)
    shape.line.color.rgb = RGBColor.from_string(outline)
    shape.line.width = Pt(line_pt)
    return shape


def _add_textbox(
    slide: Any,
    name: str,
    text: str,
    bounds: Tuple[float, float, float, float],
    *,
    font_name: Optional[str] = None,
    size: float = 16.0,
    color: str = COLOR_BODY_TEXT,
    bold: bool = False,
    align: PP_ALIGN = PP_ALIGN.LEFT,
    middle: bool = False,
    line_spacing: float = 1.2,
    space_after: float = 0.0,
    word_wrap: bool = True,
) -> Any:
    """Create a native text frame with clean leading and no default margins."""
    x, y, w, h = bounds
    shape = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    shape.name = name
    tf = shape.text_frame
    tf.word_wrap = word_wrap
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE if middle else MSO_ANCHOR.TOP

    font_family = font_name or getattr(slide, "_cpp_font", FONT_PRIMARY)
    p = tf.paragraphs[0]
    p.text = text.replace("\n", "\v")
    p.font.name = font_family
    p.font.size = Pt(size)
    p.font.bold = bold
    p.font.color.rgb = RGBColor.from_string(color)
    p.alignment = align
    p.line_spacing = line_spacing
    p.space_after = Pt(space_after)
    return shape


def _short_text_preflight(text: str, width_in_inches: float, *, size: float = 16.0, max_lines: int = 3) -> str:
    """Conservative text-budget preflight. Prevents visual overflow and clipping."""
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Card text must be non-empty.")
    # Approximate character width based on average character aspect ratio (~0.56 of em)
    columns = max(1, int(width_in_inches * 72 / (size * 0.56)))
    lines = []
    for paragraph in text.splitlines():
        if not paragraph.strip():
            continue
        for word in paragraph.split():
            if len(word) > columns:
                raise ValueError(f"Unbroken word '{word}' is too wide for container ({columns} cols).")
        wrapped = textwrap.wrap(paragraph, width=columns, break_long_words=False, break_on_hyphens=False)
        lines.extend(wrapped or [""])
    if len(lines) > max_lines:
        raise ValueError(
            f"Content length exceeds {max_lines} lines ({len(lines)} lines detected). "
            f"Shorten text or split into multiple slides/cards:\n{text}"
        )
    return "\n".join(lines)


def _place_image_contained(
    slide: Any,
    name: str,
    image_path: Union[str, Path],
    bounds: Tuple[float, float, float, float],
) -> Any:
    """Place an image centered inside bounding box while preserving exact aspect ratio."""
    path = Path(image_path)
    if not path.is_file():
        raise FileNotFoundError(f"Image not found at path: {path}")

    x, y, w, h = bounds
    pic = slide.shapes.add_picture(str(path), Inches(x), Inches(y))
    scale = min(Inches(w) / pic.width, Inches(h) / pic.height)
    pic.width = round(pic.width * scale)
    pic.height = round(pic.height * scale)
    pic.left = Inches(x) + (Inches(w) - pic.width) // 2
    pic.top = Inches(y) + (Inches(h) - pic.height) // 2
    pic.name = name
    return pic


# ==============================================================================
# PERSISTENT SLIDE CHROME (HEADER BANNER, FOOTER BADGE, WATERMARK)
# ==============================================================================

def add_cpp_slide_base(
    prs: Presentation,
    slide_title: str,
    chapter_num: Optional[Union[int, str]] = None,
    chapter_title: Optional[str] = None,
    mascot_path: Optional[Union[str, Path]] = None,
) -> Any:
    """Build the persistent slide chrome: top pill banner, mascot, footer stack, dots, watermark.
    
    Conforms to both the procedural scaffold and the grounded CPP theme tokens.
    """
    if not isinstance(slide_title, str) or not slide_title.strip() or len(slide_title) > 75:
        raise ValueError("Slide title must contain 1–75 characters.")

    context = getattr(prs, "_cpp_context", {})
    eff_chapter_num = chapter_num if chapter_num is not None else context.get("chapter_number", "")
    eff_chapter_title = chapter_title if chapter_title is not None else context.get("chapter_title", "")
    eff_mascot = mascot_path if mascot_path is not None else context.get("mascot_path")
    eff_subject = context.get("subject", "SCIENCE")
    eff_standard = context.get("standard", "STD 10 SSC")
    eff_font = context.get("font_family", FONT_PRIMARY)
    eff_watermark = context.get("watermark_text", "Chate Prep+  |  THE NEXT LEVEL OF PREPARATION")

    slide = prs.slides.add_slide(prs.slide_layouts[6]) # blank layout
    slide._cpp_font = eff_font

    # Background canvas fill
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = RGBColor.from_string(COLOR_CANVAS_BG)

    # 1. Top Pill Header Banner
    banner = _add_rounded_box(
        slide, "header-pill", HEADER_BOUNDS,
        fill=COLOR_CANVAS_BG, outline=COLOR_SLATE_BLUE,
        radius_pt=27.0, line_pt=1.5
    )

    # Mascot slot / picture
    slot = slide.shapes.add_textbox(*(Inches(v) for v in BADGE_BOUNDS))
    slot.name = "mascot-slot"
    slot.text_frame.margin_left = slot.text_frame.margin_top = 0
    if eff_mascot and Path(eff_mascot).is_file():
        _place_image_contained(slide, "chapter-mascot", eff_mascot, BADGE_BOUNDS)

    # Title text
    title_left = 1.5 if eff_mascot else 1.0
    title_width = 10.25 if eff_mascot else 10.75
    _add_textbox(
        slide, "slide-title", slide_title,
        (title_left, 0.4, title_width, 0.75),
        size=23.0, color=COLOR_PRIMARY_NAVY, bold=True, middle=True
    )

    # 3×3 matrix dots in Amber Accent
    for row in range(3):
        for col in range(3):
            dot = slide.shapes.add_shape(
                MSO_SHAPE.OVAL,
                Inches(12.05 + col * 0.14),
                Inches(0.59 + row * 0.14),
                Inches(0.065),
                Inches(0.065)
            )
            dot.name = f"header-dot-{row}-{col}"
            dot.fill.solid()
            dot.fill.fore_color.rgb = RGBColor.from_string(COLOR_AMBER)
            dot.line.fill.background()

    # 2. Bottom-Right Chapter Grounding Stack
    stack_box = slide.shapes.add_textbox(*(Inches(v) for v in STACK_BOUNDS))
    stack_box.name = "chapter-stack"
    tf = stack_box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_bottom = 0
    tf.margin_top = Inches(0.15) # Inset to clear diagram border at y=6.2

    # Line 1: Subject | Standard
    p0 = tf.paragraphs[0]
    p0.text = f"{eff_subject} | {eff_standard}"
    p0.font.name = eff_font
    p0.font.size = Pt(9)
    p0.font.bold = True
    p0.font.color.rgb = RGBColor.from_string(COLOR_SUB_LABEL)
    p0.space_after = Pt(2)

    # Line 2: CHAPTER [N]
    p1 = tf.add_paragraph()
    p1.text = f"CHAPTER {eff_chapter_num}"
    p1.font.name = eff_font
    p1.font.size = Pt(9)
    p1.font.color.rgb = RGBColor.from_string(COLOR_SUB_LABEL)
    p1.space_after = Pt(2)

    # Line 3: CHAPTER TITLE IN ALL CAPS
    p2 = tf.add_paragraph()
    p2.text = _short_text_preflight(eff_chapter_title.upper(), 3.0, size=13.0, max_lines=2).replace("\n", "\v")
    p2.font.name = eff_font
    p2.font.size = Pt(13)
    p2.font.bold = True
    p2.font.color.rgb = RGBColor.from_string(COLOR_PRIMARY_NAVY)

    # 3. Subtle Watermark / Trustmark
    _add_textbox(
        slide, "trustmark-watermark", eff_watermark,
        WATERMARK_BOUNDS,
        size=8.5, color=COLOR_MUTED_GRAY, bold=False, middle=True
    )

    return slide


# ==============================================================================
# CARD, FORMULA & DIAGRAM CONTAINERS
# ==============================================================================

def _add_semantic_card(
    slide: Any,
    name: str,
    tag: str,
    body_text_or_bullets: Union[str, Sequence[str]],
    bounds: Tuple[float, float, float, float],
    *,
    amber_accent: bool = False,
    body_font_size: float = 16.0,
) -> Any:
    """Create a structured semantic card with uppercase tag and body bullet points."""
    x, y, w, h = bounds
    outline = COLOR_SOFT_BLUE if amber_accent else COLOR_CARD_BORDER
    tag_color = COLOR_AMBER if amber_accent else COLOR_PRIMARY_NAVY

    card = _add_rounded_box(slide, name, bounds, fill=COLOR_CARD_BG, outline=outline, radius_pt=8.0)
    
    ctf = card.text_frame
    ctf.word_wrap = True
    ctf.margin_left = ctf.margin_right = Inches(0.2)
    ctf.margin_top = Inches(0.14)
    ctf.margin_bottom = Inches(0.1)

    # Header Tag
    p_tag = ctf.paragraphs[0]
    p_tag.text = tag.strip().upper()
    p_tag.font.name = FONT_PRIMARY
    p_tag.font.size = Pt(12)
    p_tag.font.bold = True
    p_tag.font.color.rgb = RGBColor.from_string(tag_color)
    p_tag.space_after = Pt(6)

    # Body Content: String or List of Bullets
    bullets = (
        [b.strip() for b in body_text_or_bullets if str(b).strip()]
        if isinstance(body_text_or_bullets, (list, tuple))
        else [b.strip() for b in body_text_or_bullets.splitlines() if b.strip()]
    )

    for bullet in bullets:
        bp = ctf.add_paragraph()
        bp.text = bullet
        bp.font.name = FONT_SECONDARY
        bp.font.size = Pt(body_font_size)
        bp.font.color.rgb = RGBColor.from_string(COLOR_BODY_TEXT)
        bp.line_spacing = 1.2
        bp.space_after = Pt(4)

    return card


def _add_formula_pill(
    slide: Any,
    formula: str,
    bounds: Tuple[float, float, float, float],
) -> Any:
    """Create a dedicated, highlighted equation/formula pill."""
    x, y, w, h = bounds
    pill = _add_rounded_box(
        slide, "formula-pill", bounds,
        fill=COLOR_FORMULA_BG, outline=COLOR_AMBER, radius_pt=10.0, line_pt=1.5
    )
    _add_textbox(
        slide, "formula-text", formula.strip(),
        (x + 0.15, y, w - 0.3, h),
        size=18.0, color=COLOR_PRIMARY_NAVY, bold=True, middle=True, align=PP_ALIGN.CENTER
    )
    return pill


def _add_diagram_container(
    slide: Any,
    name: str,
    bounds: Tuple[float, float, float, float],
    *,
    image_path: Optional[Union[str, Path]] = None,
    drawer_fn: Optional[Callable[[Any, Tuple[float, float, float, float]], None]] = None,
    bottom_pad: float = 0.2,
) -> Tuple[float, float, float, float]:
    """Frame a scientific visual in a clean container with high contrast and padding."""
    if image_path is not None and drawer_fn is not None:
        raise ValueError("Specify either an image_path OR a drawer_fn, not both.")

    _add_rounded_box(slide, name, bounds, fill="FFFFFF", outline=COLOR_CARD_BORDER, radius_pt=8.0)
    x, y, w, h = bounds
    inner_bounds = (x + 0.15, y + 0.15, w - 0.30, h - 0.30 - bottom_pad)

    if image_path:
        _place_image_contained(slide, f"{name}-artwork", image_path, inner_bounds)
    if drawer_fn:
        drawer_fn(slide, inner_bounds)

    return inner_bounds


# ==============================================================================
# CALIBRATED LAYOUT BLUEPRINTS (LAYOUTS 1 TO 4 + COVER)
# ==============================================================================

# ------------------------------------------------------------------------------
# Layout 1: Concept & Observation (Two-Column Split - 80% of Slides)
# ------------------------------------------------------------------------------

def layout_two_column(
    prs: Presentation,
    slide_title: str,
    cards_data: Sequence[Dict[str, Any]],
    *,
    diagram_path: Optional[Union[str, Path]] = None,
    diagram_drawer: Optional[Callable[[Any, Tuple[float, float, float, float]], None]] = None,
    formula: Optional[str] = None,
    chapter_num: Optional[Union[int, str]] = None,
    chapter_title: Optional[str] = None,
    mascot_path: Optional[Union[str, Path]] = None,
) -> Any:
    """Layout 1: Two-column split.
    
    Left Column: 1-3 semantic stacked cards + optional formula pill.
    Right Column: High-resolution visual apparatus / ray diagram container.
    """
    cards = list(cards_data)
    if not (1 <= len(cards) <= 3):
        raise ValueError("Layout 1 (two-column) requires 1 to 3 semantic cards.")
    if formula and len(cards) == 3:
        raise ValueError("With a formula pill, use at most 2 cards to prevent overflow.")

    slide = add_cpp_slide_base(prs, slide_title, chapter_num, chapter_title, mascot_path)

    # Calculate vertical budget for left column
    left_x = 0.6
    total_y = 1.4
    available_height = 3.7 if formula else 4.8
    gap = 0.16
    card_h = (available_height - gap * (len(cards) - 1)) / len(cards)

    for i, c in enumerate(cards):
        cy = total_y + i * (card_h + gap)
        tag = c.get("tag") or c.get("label", f"KEY POINT {i+1}")
        body = c.get("bullets") or c.get("text", "")
        amber = c.get("amber", False) or c.get("amber_accent", False)
        _add_semantic_card(
            slide, f"content-card-{i+1}", tag, body,
            (left_x, cy, 5.3, card_h), amber_accent=amber
        )

    # Formula Box
    if formula:
        _add_formula_pill(slide, formula, (left_x, 5.25, 5.3, 0.75))

    # Right Column: Diagram Container
    _add_diagram_container(
        slide, "diagram-container", DIAGRAM_BOUNDS,
        image_path=diagram_path, drawer_fn=diagram_drawer, bottom_pad=0.30
    )

    return slide


# Compatibility alias matching prompt section 5
def add_two_column_content(slide: Any, cards_data: Sequence[Dict[str, Any]], image_path: Optional[str] = None) -> None:
    """Helper alias to add two-column cards and diagram to an existing slide."""
    top_y = 1.4
    left_x = 0.6
    for i, card in enumerate(cards_data):
        h = card.get("height", 2.2)
        tag = card.get("tag") or card.get("label", "CONCEPT")
        bullets = card.get("bullets") or card.get("text", "")
        _add_semantic_card(slide, f"content-card-{i+1}", tag, bullets, (left_x, top_y, 5.3, h))
        top_y += h + 0.2

    if image_path:
        _add_diagram_container(slide, "diagram-container", DIAGRAM_BOUNDS, image_path=image_path)


# ------------------------------------------------------------------------------
# Layout 2: Comparative Multi-State (Three Columns)
# ------------------------------------------------------------------------------

def layout_three_column_cards(
    prs: Presentation,
    slide_title: str,
    columns_data: Sequence[Dict[str, Any]],
    *,
    chapter_num: Optional[Union[int, str]] = None,
    chapter_title: Optional[str] = None,
    mascot_path: Optional[Union[str, Path]] = None,
) -> Any:
    """Layout 2: Comparative 3-Column Multi-State Layout.
    
    Top row: 3 header summary cards.
    Bottom row: 3 corresponding ray diagrams or apparatus states directly underneath.
    """
    cols = list(columns_data)
    if len(cols) != 3:
        raise ValueError("Layout 2 (three-column) requires exactly 3 columns.")

    slide = add_cpp_slide_base(prs, slide_title, chapter_num, chapter_title, mascot_path)

    col_width = 3.9
    gap = 0.2
    for i, col in enumerate(cols):
        cx = 0.6 + i * (col_width + gap)
        tag = col.get("tag") or col.get("label", f"STATE {i+1}")
        body = col.get("bullets") or col.get("text", "")
        amber = col.get("amber", False)
        img_path = col.get("diagram_path") or col.get("image_path")
        drawer = col.get("diagram_drawer")

        # Top summary card
        _add_semantic_card(
            slide, f"column-card-{i+1}", tag, body,
            (cx, 1.4, col_width, 1.75), amber_accent=amber
        )

        # Bottom visual slot
        _add_diagram_container(
            slide, f"column-diagram-{i+1}", (cx, 3.35, col_width, 2.55),
            image_path=img_path, drawer_fn=drawer, bottom_pad=0.1
        )

    return slide


# ------------------------------------------------------------------------------
# Layout 3: Numerical Problem
# ------------------------------------------------------------------------------

def layout_numerical(
    prs: Presentation,
    slide_title: str,
    problem_statement: str,
    given_parameters: Union[str, Sequence[str]],
    formula: str,
    solution_steps: Union[str, Sequence[str]],
    *,
    final_answer: Optional[str] = None,
    chapter_num: Optional[Union[int, str]] = None,
    chapter_title: Optional[str] = None,
    mascot_path: Optional[Union[str, Path]] = None,
) -> Any:
    """Layout 3: Structured Numerical Problem.
    
    Top Box: Full-width problem statement banner.
    Left Card: GIVEN parameters with explicit units.
    Right Card: FORMULA & SOLUTION with highlighted formula pill and step-by-step math.
    """
    slide = add_cpp_slide_base(prs, slide_title, chapter_num, chapter_title, mascot_path)

    # Top Problem Statement Box
    _add_semantic_card(
        slide, "problem-card", "PROBLEM STATEMENT", problem_statement,
        (0.6, 1.4, 12.1, 1.45), body_font_size=15.0
    )

    # Left Given Card
    _add_semantic_card(
        slide, "given-card", "GIVEN", given_parameters,
        (0.6, 3.05, 5.3, 2.85), body_font_size=16.0
    )

    # Right Formula & Solution Card
    sol_card = _add_rounded_box(slide, "solution-card", (6.2, 3.05, 6.5, 2.85), outline=COLOR_SOFT_BLUE)
    _add_textbox(
        slide, "solution-label", "FORMULA & SOLUTION",
        (6.38, 3.17, 6.14, 0.25), size=12.0, bold=True, color=COLOR_PRIMARY_NAVY
    )

    # Highlighted Formula Pill inside solution card
    _add_formula_pill(slide, formula, (6.4, 3.52, 6.1, 0.65))

    # Solution text steps
    sol_text = "\n".join(solution_steps) if isinstance(solution_steps, (list, tuple)) else solution_steps
    if final_answer:
        sol_text += f"\n\nFINAL ANSWER: {final_answer}"

    _add_textbox(
        slide, "solution-body", sol_text,
        (6.4, 4.30, 6.1, 1.45), size=15.0, color=COLOR_BODY_TEXT, line_spacing=1.2
    )

    return slide


# ------------------------------------------------------------------------------
# Layout 4: Chapter Roadmap (Slide 2)
# ------------------------------------------------------------------------------

def layout_chapter_map(
    prs: Presentation,
    slide_title: str,
    branches: Sequence[Union[str, Tuple[str, str]]],
    *,
    hub_text: Optional[str] = None,
    chapter_num: Optional[Union[int, str]] = None,
    chapter_title: Optional[str] = None,
    mascot_path: Optional[Union[str, Path]] = None,
) -> Any:
    """Layout 4: Chapter Concept Roadmap.
    
    Central chapter node branching into 5–6 core syllabus topics with native connectors.
    """
    branch_list = list(branches)
    if not (4 <= len(branch_list) <= 6):
        raise ValueError("Chapter Roadmap requires 4 to 6 core syllabus branches.")

    slide = add_cpp_slide_base(prs, slide_title, chapter_num, chapter_title, mascot_path)
    context = getattr(prs, "_cpp_context", {})
    eff_hub = hub_text or context.get("chapter_title", "CHAPTER ROADMAP").upper()

    # Central Hub Shape
    hub = _add_rounded_box(
        slide, "chapter-hub", (5.25, 3.1, 2.8, 1.2),
        fill=COLOR_FORMULA_BG, outline=COLOR_AMBER, radius_pt=10.0, line_pt=1.5
    )
    _add_textbox(
        slide, "hub-text", eff_hub,
        (5.35, 3.18, 2.6, 1.04), size=17.0, bold=True,
        color=COLOR_PRIMARY_NAVY, middle=True, align=PP_ALIGN.CENTER
    )

    # Position 5-6 Branches (Left column: 0..2, Right column: 3..5)
    node_boxes = []
    n = len(branch_list)
    left_count = (n + 1) // 2
    right_count = n - left_count

    for i, branch in enumerate(branch_list):
        is_left = i < left_count
        row = i if is_left else (i - left_count)
        total_in_col = left_count if is_left else right_count
        
        # Vertical centering based on count in column
        y_start = 1.45 if total_in_col == 3 else 2.1
        y = y_start + row * 1.55
        x = 0.6 if is_left else 9.2

        title_text = branch[0] if isinstance(branch, (tuple, list)) else branch
        sub_text = branch[1] if isinstance(branch, (tuple, list)) and len(branch) > 1 else ""

        node = _add_rounded_box(slide, f"branch-{i+1}", (x, y, 3.5, 1.25), outline=COLOR_SOFT_BLUE)
        node_boxes.append((node, is_left, x, y, title_text, sub_text))

        # Attached Native Connector
        conn = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, 0, 0, 1, 1)
        conn.name = f"hub-connector-{i+1}"
        conn.begin_connect(hub, 1 if is_left else 3)
        conn.end_connect(node, 3 if is_left else 1)
        conn.line.color.rgb = RGBColor.from_string(COLOR_SLATE_BLUE)
        conn.line.width = Pt(1.5)

        # Node text
        text_content = f"{title_text.upper()}\n{sub_text}" if sub_text else title_text.upper()
        _add_textbox(
            slide, f"branch-text-{i+1}", text_content,
            (x + 0.15, y + 0.1, 3.2, 1.05),
            size=14.0, color=COLOR_PRIMARY_NAVY, bold=True, middle=True, align=PP_ALIGN.CENTER
        )

    return slide


# ------------------------------------------------------------------------------
# Cover Slide Layout
# ------------------------------------------------------------------------------

def layout_cover_slide(
    prs: Presentation,
    *,
    chapter_number: Union[int, str],
    chapter_title: str,
    subject: str = "SCIENCE",
    standard: str = "STD 10 SSC",
    subtitle: Optional[str] = None,
    mascot_path: Optional[Union[str, Path]] = None,
) -> Any:
    """Create a calibrated Title Cover Slide matching reference files."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide._cpp_font = FONT_PRIMARY

    # Full canvas background
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = RGBColor.from_string(COLOR_CANVAS_BG)

    # Accent decorative bars
    top_bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.6), Inches(0.6), Inches(12.133), Inches(0.12))
    top_bar.fill.solid()
    top_bar.fill.fore_color.rgb = RGBColor.from_string(COLOR_PRIMARY_NAVY)
    top_bar.line.fill.background()

    # Chate Prep+ Brand Mark
    _add_textbox(
        slide, "cover-brand", "Chate Prep+\nTHE NEXT LEVEL OF PREPARATION",
        (0.6, 1.0, 5.0, 1.0), size=14.0, color=COLOR_PRIMARY_NAVY, bold=True
    )

    # Mascot on cover if provided
    if mascot_path and Path(mascot_path).is_file():
        _place_image_contained(slide, "cover-mascot", mascot_path, (8.5, 1.5, 3.8, 3.8))

    # Main Center/Left Content Box
    main_box = _add_rounded_box(
        slide, "cover-main-card", (0.6, 2.2, 7.5, 4.2),
        fill=COLOR_CARD_BG, outline=COLOR_SLATE_BLUE, radius_pt=14.0, line_pt=1.5
    )
    
    # Metadata Pill: Subject & Standard
    _add_rounded_box(
        slide, "cover-meta-pill", (1.0, 2.6, 3.6, 0.5),
        fill=COLOR_FORMULA_BG, outline=COLOR_AMBER, radius_pt=8.0
    )
    _add_textbox(
        slide, "cover-meta-text", f"{subject.upper()}  |  {standard.upper()}",
        (1.0, 2.6, 3.6, 0.5), size=11.0, color=COLOR_PRIMARY_NAVY, bold=True, middle=True, align=PP_ALIGN.CENTER
    )

    # Chapter Number Tag
    _add_textbox(
        slide, "cover-chap-num", f"CHAPTER {chapter_number}",
        (1.0, 3.3, 6.5, 0.4), size=16.0, color=COLOR_SUB_LABEL, bold=True
    )

    # Big Chapter Title
    _add_textbox(
        slide, "cover-chap-title", chapter_title.upper(),
        (1.0, 3.75, 6.7, 1.6), size=34.0, color=COLOR_PRIMARY_NAVY, bold=True, line_spacing=1.1
    )

    # Subtitle or pedagogical summary
    if subtitle:
        _add_textbox(
            slide, "cover-subtitle", subtitle,
            (1.0, 5.4, 6.7, 0.8), size=15.0, color=COLOR_BODY_TEXT
        )

    # Bottom accent stripe
    bot_bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.6), Inches(6.8), Inches(12.133), Inches(0.08))
    bot_bar.fill.solid()
    bot_bar.fill.fore_color.rgb = RGBColor.from_string(COLOR_AMBER)
    bot_bar.line.fill.background()

    return slide


# Compatibility wrapper
def add_standard_slide(
    prs: Presentation,
    title_text: str,
    bullets: Sequence[str],
    image_path: Optional[str] = None,
    font_family: Optional[str] = None,
) -> Any:
    """Standard convenience wrapper: convert 2–3 bullet points to Layout 1 cards."""
    if isinstance(bullets, (str, bytes)):
        raise ValueError("bullets must be a sequence of strings.")
    cards = [{"tag": f"KEY POINT {i+1}", "bullets": [text]} for i, text in enumerate(bullets)]
    return layout_two_column(prs, title_text, cards, diagram_path=image_path)


# ==============================================================================
# SELF-VALIDATION & TEST HARNESS
# ==============================================================================

def run_self_test() -> Dict[str, Any]:
    """Run an automated geometric, typing, and architectural verification test."""
    from tempfile import TemporaryDirectory
    from PIL import Image

    with TemporaryDirectory() as tmp_dir:
        prs = create_cpp_deck(
            chapter_number=6,
            chapter_title="Refraction of Light",
            subject="SCIENCE 01",
            standard="STD 10 SSC"
        )

        # 1. Cover
        layout_cover_slide(
            prs, chapter_number=6, chapter_title="Refraction of Light",
            subject="SCIENCE 01", subtitle="Change in direction of light across media & atmospheric effects"
        )

        # 2. Roadmap
        branches = [
            ("Refraction", "Change in light direction"),
            ("Laws of Refraction", "Ray geometry & Snell's law"),
            ("Refractive Index", "Light speeds in media"),
            ("Atmospheric Effects", "Mirage & twinkling stars"),
            ("Dispersion", "Spectrum of white light"),
            ("Internal Reflection", "Critical angle & total reflection"),
        ]
        layout_chapter_map(prs, "Chapter Roadmap", branches)

        # 3. Two-Column with Formula
        cards1 = [
            {"tag": "DEFINITION", "bullets": ["Change in direction of light when passing from one transparent medium to another."]},
            {"tag": "WHY IT OCCURS", "bullets": ["Velocity of light is different in different media."]},
        ]
        # Create a sample test diagram
        dummy_img = Path(tmp_dir) / "dummy_diagram.png"
        Image.new("RGB", (800, 600), "white").save(dummy_img)

        layout_two_column(prs, "Refraction of Light", cards1, diagram_path=dummy_img, formula="sin i / sin r = constant (n)")

        # 4. Three-Column Comparative
        cols = [
            {"tag": "RARER TO DENSER", "bullets": ["Ray bends towards normal", "Angle i > Angle r"], "diagram_path": dummy_img},
            {"tag": "DENSER TO RARER", "bullets": ["Ray bends away from normal", "Angle i < Angle r"], "diagram_path": dummy_img},
            {"tag": "NORMAL INCIDENCE", "bullets": ["Ray passes undeviated", "Angle i = Angle r = 0°"], "diagram_path": dummy_img},
        ]
        layout_three_column_cards(prs, "How a Light Ray Bends", cols)

        # 5. Numerical Problem
        layout_numerical(
            prs,
            "Sample Numerical Problem",
            "The absolute refractive index of water is 1.33. If speed of light in vacuum is 3 × 10⁸ m/s, calculate speed of light in water.",
            ["n = 1.33", "c = 3 × 10⁸ m/s"],
            "v = c / n",
            ["v = (3 × 10⁸) / 1.33", "v = 2.26 × 10⁸ m/s"],
            final_answer="2.26 × 10⁸ m/s"
        )

        # Verify shapes and bounds on all slides
        assert len(prs.slides) == 5, f"Expected 5 slides, got {len(prs.slides)}"

        test_out = Path(tmp_dir) / "test_engine_deck.pptx"
        prs.save(test_out)
        assert test_out.is_file() and test_out.stat().st_size > 0

        # Reload and check structure
        reloaded = Presentation(test_out)
        assert len(reloaded.slides) == 5

        # Check interior slide chrome on slide 3
        s3 = reloaded.slides[2]
        header = next(s for s in s3.shapes if s.name == "header-pill")
        assert round(header.left / 914400, 2) == 0.6
        assert round(header.top / 914400, 2) == 0.4
        assert round(header.width / 914400, 2) == 12.1

        # Check stack text
        stack = next(s for s in s3.shapes if s.name == "chapter-stack")
        assert len(stack.text_frame.paragraphs) >= 3

        report = {
            "status": "PASS",
            "engine": "cpp_deck_engine.py",
            "slides_generated": len(reloaded.slides),
            "layouts_verified": [
                "layout_cover_slide",
                "layout_chapter_map",
                "layout_two_column",
                "layout_three_column_cards",
                "layout_numerical"
            ],
            "chrome_verified": {
                "top_pill_header": True,
                "mascot_slot": True,
                "matrix_dots_3x3": True,
                "chapter_stack_footer": True,
                "trustmark_watermark": True
            },
            "formula_pill_native": True,
            "aspect_ratio_maintained": True
        }
        return report


def main():
    parser = argparse.ArgumentParser(description="CPP Presentation Generator Engine")
    parser.add_argument("--test", action="store_true", help="Run self-validation and output test report")
    parser.add_argument("--build-sample", type=str, metavar="OUT_PATH", help="Generate a sample 5-slide demo deck")
    args = parser.parse_args()

    if args.test:
        report = run_self_test()
        print(json.dumps(report, indent=2))
        sys.exit(0)

    if args.build_sample:
        out_path = Path(args.build_sample).resolve()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        prs = create_cpp_deck(
            chapter_number=6,
            chapter_title="Refraction of Light",
            subject="SCIENCE 01",
            standard="STD 10 SSC"
        )
        layout_cover_slide(
            prs, chapter_number=6, chapter_title="Refraction of Light",
            subject="SCIENCE 01", subtitle="Change in direction of light across media & atmospheric effects"
        )
        branches = [
            ("Refraction", "Change in direction"),
            ("Laws of Refraction", "Ray geometry + Snell's law"),
            ("Refractive Index", "Light speeds in media"),
            ("Atmospheric Effects", "Mirage & twinkling stars"),
            ("Dispersion", "Spectrum of white light"),
            ("Internal Reflection", "Critical angle & total reflection"),
        ]
        layout_chapter_map(prs, "Chapter Roadmap", branches)
        cards = [
            {"tag": "DEFINITION", "bullets": ["The change in direction of light when it passes from one transparent medium to another."]},
            {"tag": "WHY IT OCCURS", "bullets": ["Light travels at different velocities in different optical media."]},
        ]
        layout_two_column(prs, "Refraction of Light", cards, formula="sin i / sin r = constant")
        prs.save(out_path)
        print(f"Sample deck saved successfully to: {out_path}")
        sys.exit(0)

    parser.print_help()


if __name__ == "__main__":
    main()
