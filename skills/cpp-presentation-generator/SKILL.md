---
name: cpp-presentation-generator
description: Automates the creation of 100% editable, syllabus-accurate Maharashtra State Board (Balbharati) Class 10 SSC presentation decks (.pptx) and companion PDFs following the exact design and pedagogical structure of CPP Class 10 Science (Heat & Refraction of Light). Implements a strict 5-stage gated workflow, academic visual audit, and deterministic python-pptx layout engine.
---

# CPP Presentation Generator

Automate the creation of 100% editable, syllabus-accurate Maharashtra State Board (Balbharati) Class 10 SSC presentation decks (`.pptx`) and companion PDFs following the verified design tokens and pedagogical blueprints of **Chate Prep+ (CPP)** reference productions (*Heat* and *Refraction of Light*).

---

## 1. Objective & Operating Principles

When new chapter data (textbook PDF, teacher notes, or curriculum text) is provided:
1. **Study Reference Templates:** Lock in design continuity, typography, and geometry before generating content.
2. **Strict Syllabus Grounding:** Extract concepts directly from Balbharati textbooks. Never hallucinate out-of-syllabus concepts or invent speculative topics to meet a quota.
3. **5-Stage Gated Execution Pipeline:** Strictly enforce Approval Gate 1 (Slide Skeleton) and Approval Gate 2 (Visual Asset Audit) before deck assembly.
4. **100% Native Editability:** Never flatten slides into screenshot images. All text, cards, banners, formulas, and footers must be native PowerPoint shapes.
5. **Deterministic Alignment:** Build decks programmatically using `scripts/cpp_deck_engine.py`.

---

## 2. Embedded Reference System & Ground Truth

### A. Core Architecture & Theme Tokens
- **Canvas:** 16:9 Widescreen (`13.333"` width × `7.5"` height / 1920 × 1080 px).
- **Background:** Off-White `#F8FAFC` (RGB: `248, 250, 252`).
- **Primary Navy:** `#0F2B5C` (RGB: `15, 43, 92`) — Slide titles, chapter titles, primary headers, key text.
- **Slate Blue:** `#1E3A8A` (RGB: `30, 58, 138`) — Top pill banner border, connectors.
- **Soft Blue:** `#93C5FD` (RGB: `147, 197, 253`) — Secondary card borders, card highlights.
- **Amber Accent:** `#F59E0B` (RGB: `245, 158, 11`) — Formula borders, 3×3 matrix dots, warning badges.
- **Card Backgrounds:** Pure White `#FFFFFF` or `#F8FAFC`.
- **Card Borders:** Thin 1.0–1.5pt `#CBD5E1` or `#93C5FD` with rounded corners (radius ~8–10pt).
- **Body Text:** Dark Slate `#1E293B` or `#334155` (15–18pt Calibri/Arial).
- **Sub-labels:** Medium Gray `#64748B` (9–13pt Arial).
- **Formula Containers:** Warm Cream `#FFFBEB` with Amber border `#F59E0B`.
- **Watermark:** Muted Slate `#94A3B8` (8.5pt).

### B. Persistent Slide Chrome (Required on All Interior Slides)
1. **Top Pill Header Banner:**
   - **Shape:** Rounded rectangle (`left: 0.6"`, `top: 0.4"`, `width: 12.1"`, `height: 0.75"`).
   - **Style:** Border `#1E3A8A` (1.5pt), Fill `#F8FAFC`.
   - **Mascot Slot:** `left: 0.7"`, `top: 0.45"`, `height: 0.65"`, aspect ratio preserved (e.g. Rainbow Cloud for Light/Optics, Cool Sun / Thermometer for Heat, Seedling for Environmental Mgmt).
   - **Title:** Bold Navy `#0F2B5C`, 22–24pt Arial, vertically centered, left-padded past mascot.
   - **Right Accent:** 3×3 matrix dots in Amber `#F59E0B` (`x: 12.05"–12.33"`, `y: 0.59"–0.87"`).

2. **Bottom-Right Grounding Footer Stack:**
   - **Text Box:** `left: 9.8"`, `top: 6.1"`, `width: 3.0"`, `height: 1.1"`.
   - **Padding Inset:** `0.15"` top margin to clear diagram container at `y = 6.2"`.
   - **Line 1:** `SCIENCE | STD 10 SSC` (9pt Bold `#64748B`, wide tracking).
   - **Line 2:** `CHAPTER [N]` (9pt `#64748B`).
   - **Line 3:** `[CHAPTER NAME IN ALL CAPS]` (13pt Bold `#0F2B5C`).

3. **Subtle Trustmark Watermark:**
   - **Text Box:** `left: 0.6"`, `top: 6.8"`, `width: 5.5"`, `height: 0.35"`.
   - **Text:** `Chate Prep+  |  THE NEXT LEVEL OF PREPARATION` (8.5pt `#94A3B8`).

---

## 3. Calibrated Layout Blueprints

### Layout 1: Concept & Observation (Two-Column Split - 80% of Slides)
- **Left Column (`width: 5.3"`, `left: 0.6"`, `top: 1.4"`, `bottom: 6.2"`):**
  - Vertically stacked semantic cards (1 to 2 cards per slide, max 3 without formula).
  - Upper Card Header Tag: All-caps bold tag (`DEFINITION`, `OBSERVATION`, `SETUP`, `WHY IT OCCURS`, `EFFECT`, `LAW 1`).
  - Body Text: 1–3 clean bullet points or 1 direct sentence (16–18pt Calibri).
  - Formula Box / Key Result: Highlighted container for laws/formulas (`left: 0.6"`, `top: 5.25"`, `width: 5.3"`, `height: 0.75"`, fill `#FFFBEB`, border `#F59E0B`, text 18pt Bold Navy, e.g. `sin i / sin r = constant`, `Q = mcΔT`, `n = c / v`).
- **Right Column (`width: 6.5"`, `left: 6.2"`, `top: 1.4"`, `bottom: 6.2"`):**
  - Dedicated rounded container framing a standalone, high-resolution scientific diagram or apparatus setup on a clean white/transparent background with locked aspect ratio.

### Layout 2: Comparative Multi-State (Three Columns)
- **Top Row:** 3 header summary cards across the top (`width: 3.9"`, `height: 1.75"`, `top: 1.4"` at `x = 0.6"`, `4.7"`, `8.8"`).
  - Example Tags: `RARER TO DENSER`, `DENSER TO RARER`, `NORMAL INCIDENCE`.
- **Bottom Row:** 3 corresponding ray diagrams or apparatus states aligned directly underneath (`top: 3.35"`, `height: 2.55"`).

### Layout 3: Numerical Problem
- **Top Box:** Full-width problem statement banner (`left: 0.6"`, `top: 1.4"`, `width: 12.1"`, `height: 1.45"`).
- **Left Card:** `GIVEN` parameters with precise units (`left: 0.6"`, `top: 3.05"`, `width: 5.3"`, `height: 2.85"`, e.g. `m = 5 kg`, `c = 1 kcal/(kg·°C)`).
- **Right Card:** `FORMULA & SOLUTION` with step-by-step substitution and boxed final answer (`left: 6.2"`, `top: 3.05"`, `width: 6.5"`, `height: 2.85"`).

### Layout 4: Chapter Roadmap (Slide 2)
- High-level conceptual map with central chapter node (`x: 5.25"`, `y: 3.1"`, `width: 2.8"`, `height: 1.2"`, fill `#FFFBEB`, border `#F59E0B`) branching into 5–6 core syllabus topics with 1-line sub-summaries and attached native connectors (`MSO_CONNECTOR.STRAIGHT`).

### Executive Cover Slide Layout (Slide 1)
- Top decorative Navy bar (`12.133" × 0.12"`), Chate Prep+ brand mark, metadata pill (`SCIENCE 01 | STD 10 SSC`), chapter number badge, chapter title in 34pt Bold Navy, subtitle, mascot art slot, and bottom Amber accent stripe.

---

## 4. Multi-Stage Gated Execution Pipeline

```
[Raw Chapter Input: Balbharati PDF / Teacher Notes]
│
[Stage 1: Chapter Analyst & Slide Skeleton]  <─── [Approval Gate 1: Halt for User Approval]
│
[Stage 2: Visual Asset Spec & Batch Generation]
│
[Stage 3: Academic Visual QC & Semantic Audit] <─── [Approval Gate 2: Pass/Fail Visual Audit]
│
[Stage 4: Programmatic PPTX Construction (python-pptx)]
│
[Stage 5: Slide Render, Visual QA & PDF Export]
│
[Delivery: Editable .pptx + Student-Ready .pdf]
```

### Stage 1: Chapter Extraction & Slide Skeleton
1. Read the supplied textbook chapter PDF and teacher notes.
2. Determine slide budget (typically 18–28 slides).
3. Produce the **Slide Skeleton Table**:
   - `Slide #`
   - `Slide Title` (max 60 chars)
   - `Layout Type` (1: Two-Column, 2: Three-Column, 3: Numerical, 4: Roadmap, Cover)
   - `Left Card Headers & Keypoints` (1–3 concise points)
   - `Diagram Specification & Textbook Reference` (Page # / Figure #)
   - `Risk Level` (LOW: Concept art | MEDIUM: Graph/Process | HIGH: Ray diagram, apparatus, map)
4. Maintain `pipeline-state.json`.
5. **HALT FOR USER APPROVAL (GATE 1).** Do not proceed to asset generation until the user confirms.

### Stage 2: Visual Asset Specification
1. Group required visuals into manageable batches of **5 assets at a time**.
2. Enforce strict textbook illustration style guardrails:
   - Pure 2D educational textbook drawing, clean vector lines, high contrast.
   - Solid pure white `#FFFFFF` or transparent background.
   - **STRICT PROHIBITION:** NO 3D renders, NO cinematic lighting, NO lens flares, NO volumetric fog, NO dark fantasy backgrounds, NO baked-in unreadable text.
   - **Geography:** NEVER use AI image generators for political borders. Use locked Balbharati/Survey of India master boundary vectors.

### Stage 3: Academic Visual QC & Semantic Audit (Gate 2)
1. Audit each diagram against `references/academic-audit-rubric.md`:
   - **Optics:** Ray propagation direction (arrows pointing toward observer), dashed normal perpendicular to interface, rarer-to-denser ($i > r$), denser-to-rarer ($i < r$), normal incidence ($i = r = 0^\circ$), glass slab lateral displacement ($i = e$), prism dispersion VIBGYOR (Violet at base, Red at apex).
   - **Thermal Physics:** Hope's apparatus ($T_1$ at bottom = 4°C, $T_2$ at top = 0°C, freezing mixture in center trough, ice forming at top).
   - **Biology:** Food chain arrows pointing food $\rightarrow$ consumer.
2. Generate contact sheets and `visual-review.html` using `scripts/generate_visual_manifest.py`.
3. Require explicit approval before slide insertion.

### Stage 4: Programmatic PPTX Construction
1. Execute deterministic Python script powered by `scripts/cpp_deck_engine.py`.
2. Construct native shapes, text frames, formula pills, and grounding footers.
3. Validate slide architecture using `scripts/validate_scaffold.py`:
   - Canvas size 13.333" × 7.5".
   - Chrome presence (`header-pill`, `chapter-stack`).
   - Zero full-slide flattened screenshots.
   - Zero shape boundary overflows or negative coordinates.

### Stage 5: Slide Render, Visual QA & PDF Export
1. Render slide previews or export student-ready `.pdf`.
2. Verify slide count matches PDF page count.
3. Check for text overflows, line clippings, and asset clarity.
4. Deliver both editable `.pptx` and `.pdf`.

---

## 5. Python Deck Engine API (`scripts/cpp_deck_engine.py`)

Run via `uv run` or Python with `python-pptx` and `Pillow`:

```bash
uv run --with python-pptx --with pillow python3 scripts/cpp_deck_engine.py --test
```

### Key Functions
- `create_cpp_deck(*, chapter_number, chapter_title, subject="SCIENCE", standard="STD 10 SSC", mascot_path=None)`: Returns an initialized widescreen Presentation with attached academic context.
- `layout_cover_slide(prs, chapter_number=..., chapter_title=..., subject=..., subtitle=..., mascot_path=...)`: Creates the title cover slide.
- `layout_chapter_map(prs, slide_title, branches)`: Creates the Slide 2 roadmap with 5–6 connected topic cards.
- `layout_two_column(prs, slide_title, cards_data, diagram_path=None, formula=None)`: Creates the primary 2-column slide with semantic cards, formula pill, and framed visual.
- `layout_three_column_cards(prs, slide_title, columns_data)`: Creates the 3-column comparative multi-state slide.
- `layout_numerical(prs, slide_title, problem_statement, given_parameters, formula, solution_steps, final_answer=None)`: Creates the structured numerical slide.

---

## The Single Autonomous Command: `cpp-presentation-generator run --auto`

Whenever you have textbook material, notes, or a chapter PDF, execute:

```bash
cpp-presentation-generator run --auto "[path to textbook PDF / teacher notes / chapter topic]"
```

### Example:
```bash
cpp-presentation-generator run --auto "CPP_SCI02_Environmental_Management_Reference/SCI 02_TB_4. Environmental management.pdf"
```

### Autonomous Pipeline Flow:
1. **Chapter Extraction & Structure Mapping (`extractor.py`):** Ingests textbook material and extracts core definitions, formulas, and laws.
2. **Slide Skeleton Budgeting (`skeleton_planner.py`):** Structures an 18–28 slide outline using exact layout blueprints (Cover, Roadmap, 2-Column, 3-Column Comparative, Numerical).
3. **Visual Generation & Auto-QC (`visual_generator.py`):** Prepares textbook-accurate figures and diagrams in batches of 5 with 2D technical drawing guardrails (pure white background, zero cinematic glow).
4. **Auto-Audit against Academic Rubric (`academic_auditor.py`):** Verifies ray directions, apparatus labels, and formulas against Balbharati ground truth.
5. **Programmatic PPTX Build (`cpp_deck_engine.py`):** Constructs native shapes, top pill banner with mascot, card boxes, formula pills, chapter stack, and watermarks (100% native PowerPoint).
6. **Geometry & Overflow Verification (`validate_scaffold.py`):** Guarantees zero text overflow, validates 16:9 widescreen canvas, and checks shape margins.
7. **Companion PDF Render & Asset Packaging (`export_deck.py`):** Renders matching student-ready 16:9 PDF alongside the `.pptx`.

### Deliverables Output:
⚬ 📄 `[Chapter_Name].pptx` — Fully editable native PowerPoint presentation.
⚬ 📕 `[Chapter_Name].pdf` — Student-ready distribution document.
⚬ 📁 `assets/` — Standalone, high-resolution redrawn diagrams and figures.
⚬ 📋 `build_report.json` — Auto-audit log confirming all slides and diagrams passed verification.

---

## 6. Direct Operator Trigger Routing

The skill directly responds to these standard operator instructions:

- **"Study this chapter and make a skeleton: [file/input]"**
  $\rightarrow$ Read source, produce Chapter Extraction & Slide Skeleton table with risk ratings, save `pipeline-state.json`, and pause at **Gate 1**.
- **"Create prompts for visual batch [N]"**
  $\rightarrow$ Generate textbook illustration prompts (5 at a time) enforcing white background and negative constraints.
- **"Audit these diagrams: [images]"**
  $\rightarrow$ Run Stage 3 academic verification against `references/academic-audit-rubric.md`, produce contact sheets, and report PASS/FAIL at **Gate 2**.
- **"Build the deck in PPTX"**
  $\rightarrow$ Run deterministic script via `scripts/cpp_deck_engine.py` using approved skeleton and audited assets.
- **"Audit the final file and fix issues"**
  $\rightarrow$ Run `scripts/validate_scaffold.py`, inspect text fit and geometry, export `.pdf` and deliver finalized files.

---

## 7. Supporting Scripts & References

- `scripts/cpp_deck_engine.py`: Core programmatic PPTX builder.
- `scripts/validate_scaffold.py`: Automated deck architecture and anti-flattening audit.
- `scripts/generate_visual_manifest.py`: Contact sheet generator and `visual-review.html` creator.
- `references/design-tokens.md`: Ground truth coordinates, colors, typography, and margins.
- `references/layout-blueprints.md`: Detailed layout specs for Layouts 1 to 4 + Cover.
- `references/academic-audit-rubric.md`: Scientific accuracy checklists (Optics, Heat, Biology, Chemistry, Maps).
- `references/prompt-engineering.md`: Anti-hallucination prompt templates and few-shot exemplars.
- `references/pipeline-state-schema.json`: JSON schema for tracking stages and gate decisions.
