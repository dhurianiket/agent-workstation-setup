# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "pymupdf>=1.24.0",
#     "pillow>=10.0.0",
# ]
# ///
"""
Chapter Extractor & Structure Mapper (scripts/extractor.py)
===========================================================
Extracts syllabus-accurate content, headings, definitions, laws, and figures
from Maharashtra State Board (Balbharati) textbook PDFs or teacher notes.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys
from typing import Any, Dict, List, Optional

import fitz  # PyMuPDF


def extract_from_pdf(pdf_path: Path) -> Dict[str, Any]:
    """Extract chapter content and metadata from a Balbharati textbook PDF."""
    if not pdf_path.is_file():
        raise FileNotFoundError(f"PDF file not found: {pdf_path}")

    doc = fitz.open(str(pdf_path))
    pages_text: List[Dict[str, Any]] = []
    full_text_chunks: List[str] = []

    for i in range(len(doc)):
        page = doc[i]
        text = page.get_text()
        full_text_chunks.append(text)
        pages_text.append({
            "page_index": i,
            "page_number": i + 1,
            "char_count": len(text),
            "text": text
        })

    combined_text = "\n".join(full_text_chunks)

    # 1. Infer Chapter Number and Title
    chapter_num = None
    chapter_title = ""
    subject = "SCIENCE"
    standard = "STD 10 SSC"

    # Search for patterns like "4. Environmental management" or "Chapter 4"
    match = re.search(r"(\d+)\.\s*([A-Za-z\s–—\-]+)", combined_text[:1000])
    if match:
        chapter_num = match.group(1).strip()
        raw_title = match.group(2).split("\n")[0].strip()
        # Clean title
        chapter_title = re.sub(r"\s+", " ", raw_title).strip()
    else:
        # Check filename
        file_match = re.search(r"(\d+)[._\s]+([A-Za-z\s_\-]+)", pdf_path.stem)
        if file_match:
            chapter_num = file_match.group(1).strip()
            chapter_title = file_match.group(2).replace("_", " ").strip()
        else:
            chapter_num = "1"
            chapter_title = pdf_path.stem.replace("_", " ").strip()

    # Detect subject part (Science 1 vs Science 2)
    path_lower = str(pdf_path).lower()
    if "sci02" in path_lower or "science 02" in path_lower or "science 2" in path_lower or "part 2" in path_lower:
        subject = "SCIENCE 02"
    elif "sci01" in path_lower or "science 01" in path_lower or "science 1" in path_lower or "part 1" in path_lower:
        subject = "SCIENCE 01"

    # 2. Extract Key Sections / Subtopics
    # Scan for bullet symbols or subheadings in Balbharati format (Ø or bold lines)
    subtopics = []
    lines = [l.strip() for l in combined_text.splitlines() if l.strip()]
    
    for l in lines:
        if l.startswith("Ø") or l.startswith("•") or l.startswith("v "):
            clean_topic = re.sub(r"^[Ø•v\s]+", "", l).strip()
            if 3 < len(clean_topic) < 60 and clean_topic not in subtopics:
                subtopics.append(clean_topic)

    # If subtopics not found via symbols, search for common headings
    if len(subtopics) < 3:
        for p in pages_text[:4]:
            p_lines = [l.strip() for l in p["text"].splitlines() if l.strip()]
            for pl in p_lines:
                if (pl.isupper() or pl.istitle()) and 5 < len(pl) < 50 and not pl.isdigit():
                    if pl not in subtopics and not any(k in pl.lower() for k in ["standard", "think", "tell", "answer", "recall"]):
                        subtopics.append(pl)
                if len(subtopics) >= 6:
                    break

    # 3. Extract Core Definitions & Key Phrases
    definitions = []
    def_patterns = [
        r"([A-Z][a-zA-Z\s]+ is called (?:as )?[a-z\s]+)",
        r"(The [a-z\s]+ is called [a-z\s]+)",
        r"([A-Z][a-zA-Z\s]+: [^\n.]+)",
    ]
    for pat in def_patterns:
        for match in re.finditer(pat, combined_text):
            sentence = match.group(1).strip()
            if 15 < len(sentence) < 160:
                definitions.append(sentence)

    # 4. Extract Images / Figures
    extracted_figures = []
    figure_dir = pdf_path.parent / "extracted_figures"
    figure_dir.mkdir(exist_ok=True)

    for i in range(len(doc)):
        page = doc[i]
        image_list = page.get_images(full=True)
        for img_idx, img_info in enumerate(image_list):
            xref = img_info[0]
            base_image = doc.extract_image(xref)
            image_bytes = base_image["image"]
            image_ext = base_image["ext"]
            w, h = base_image["width"], base_image["height"]
            
            # Filter out tiny icon decorations
            if w > 200 and h > 150:
                fig_path = figure_dir / f"page_{i+1}_fig_{img_idx+1}.{image_ext}"
                fig_path.write_bytes(image_bytes)
                extracted_figures.append({
                    "page_number": i + 1,
                    "figure_path": str(fig_path),
                    "width": w,
                    "height": h,
                    "aspect_ratio": round(w / h, 2)
                })

    return {
        "chapter_number": chapter_num or "1",
        "chapter_title": chapter_title.title(),
        "subject": subject,
        "standard": standard,
        "total_source_pages": len(doc),
        "subtopics": subtopics[:8],
        "definitions": definitions[:10],
        "extracted_figures": extracted_figures,
        "pages_text": pages_text,
    }


def main():
    parser = argparse.ArgumentParser(description="Extract structure from Balbharati PDF")
    parser.add_argument("pdf_path", type=Path, help="Path to textbook PDF")
    parser.add_argument("--json", action="store_true", help="Output JSON string")
    args = parser.parse_args()

    result = extract_from_pdf(args.pdf_path)
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print(f"Extracted Chapter: Chapter {result['chapter_number']} - {result['chapter_title']}")
        print(f"Subject: {result['subject']} | {result['standard']}")
        print(f"Total Pages: {result['total_source_pages']}")
        print(f"Subtopics Found ({len(result['subtopics'])}): {', '.join(result['subtopics'])}")
        print(f"Figures Extracted: {len(result['extracted_figures'])}")


if __name__ == "__main__":
    main()
