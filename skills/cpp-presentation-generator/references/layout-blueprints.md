# CPP Layout Blueprints & Schemas

The `cpp-presentation-generator` engine relies on 4 calibrated interior layout blueprints plus an executive cover slide layout.

---

## Blueprint Overview

| Blueprint | Name | Primary Use Case | Slide Share |
| :--- | :--- | :--- | :--- |
| **Layout 1** | Concept & Observation | Core concept delivery, definitions, observations, single visual | ~80% |
| **Layout 2** | Comparative Multi-State | 3-state transitions (e.g. Rarer to Denser, Normal Incidence) | ~10% |
| **Layout 3** | Numerical Problem | Problem statement, given data, formula, step-by-step math | ~5% |
| **Layout 4** | Chapter Roadmap | Slide 2 conceptual syllabus roadmap with 5–6 nodes | Slide 2 |
| **Cover** | Executive Chapter Title | Opening slide with chapter metadata, branding, and mascot | Slide 1 |

---

## Layout 1: Concept & Observation (Two-Column Split)

### Geometry
- **Left Column:** `left: 0.6"`, `top: 1.4"`, `width: 5.3"`, `height: 4.8"` (or `3.7"` if formula present).
- **Right Column (Diagram Container):** `left: 6.2"`, `top: 1.4"`, `width: 6.5"`, `height: 4.8"`.

### Left Column Card Configurations
1. **Two Stacked Cards (Standard):**
   - Card 1: `height: 2.2"`, `y: 1.4"`
   - Gap: `0.2"`
   - Card 2: `height: 2.2"`, `y: 3.8"`
   - Header Tags: `DEFINITION`, `OBSERVATION`, `SETUP`, `WHY IT OCCURS`, `EFFECT`, `LAW 1`
   - Content: 1–3 clean bullet points or 1 direct sentence (16–18pt Calibri).

2. **Two Cards + Formula Pill:**
   - Card 1: `height: 1.7"`, `y: 1.4"`
   - Card 2: `height: 1.7"`, `y: 3.26"`
   - Formula Pill: `left: 0.6"`, `top: 5.25"`, `width: 5.3"`, `height: 0.75"`, fill `#FFFBEB`, border `#F59E0B`, text 18pt Bold Navy.

3. **Right Diagram Container:**
   - Background: Pure White `#FFFFFF`, border `#CBD5E1`, rounded corner radius 8pt.
   - Inner Padding: `0.15"` on all sides; bottom padding `0.30"` to guarantee clearance above footer stack.
   - Artwork must be placed centered with strictly locked aspect ratio.

---

## Layout 2: Comparative Multi-State (Three Columns)

### Use Cases
- Comparing light bending across media: *Rarer to Denser*, *Denser to Rarer*, *Normal Incidence*.
- Thermal states: *0°C to 4°C*, *At 4°C (Maximum Density)*, *Above 4°C*.
- Comparative biological kingdoms or classification classes.

### Geometry
- Three side-by-side columns:
  * Column 1: `left: 0.6"`, `width: 3.9"`
  * Column 2: `left: 4.7"`, `width: 3.9"`
  * Column 3: `left: 8.8"`, `width: 3.9"`
- **Top Row (Cards):** `top: 1.4"`, `height: 1.75"`. Header tag in uppercase (e.g. `RARER TO DENSER`), 1–2 bullet points (15pt).
- **Bottom Row (Diagram Slots):** `top: 3.35"`, `height: 2.55"`. Dedicated diagram container framing the state visual.

---

## Layout 3: Numerical Problem

### Geometry
1. **Full-Width Problem Statement Banner:**
   - `left: 0.6"`, `top: 1.4"`, `width: 12.1"`, `height: 1.45"`
   - Header Tag: `PROBLEM STATEMENT` (12pt Bold Navy)
   - Body Text: Full textbook problem statement in 15pt.

2. **Left Card: GIVEN:**
   - `left: 0.6"`, `top: 3.05"`, `width: 5.3"`, `height: 2.85"`
   - Header Tag: `GIVEN` (12pt Bold Navy)
   - Body: List of all parameters with explicit textbook SI/CGS units (e.g. `m = 5 kg`, `c = 1 kcal/(kg·°C)`, `ΔT = 20°C`).

3. **Right Card: FORMULA & SOLUTION:**
   - `left: 6.2"`, `top: 3.05"`, `width: 6.5"`, `height: 2.85"`
   - Header Tag: `FORMULA & SOLUTION` (12pt Bold Navy)
   - Highlighted Formula Pill: `left: 6.4"`, `top: 3.52"`, `width: 6.1"`, `height: 0.65"`, e.g. `Q = m · c · ΔT`
   - Step-by-Step Substitution: 15pt text showing substitution and boxed final result: `FINAL ANSWER: Q = 100 kcal`.

---

## Layout 4: Chapter Roadmap (Slide 2)

### Geometry
- **Central Hub:** `left: 5.25"`, `top: 3.1"`, `width: 2.8"`, `height: 1.2"`.
  - Fill: Warm Cream `#FFFBEB`, Border: Amber `#F59E0B` (1.5pt), Text: Chapter Name in 17pt Bold Navy.
- **Left Column Branches (Nodes 1, 2, 3):**
  - `left: 0.6"`, `width: 3.5"`, `height: 1.25"`, `y: 1.45", 3.0", 4.55"`
- **Right Column Branches (Nodes 4, 5, 6):**
  - `left: 9.2"`, `width: 3.5"`, `height: 1.25"`, `y: 1.45", 3.0", 4.55"`
- **Native Connectors:**
  - `MSO_CONNECTOR.STRAIGHT` connecting hub right side to right nodes, and hub left side to left nodes with 1.5pt Slate Blue `#1E3A8A`.
  - Text: Uppercase Topic Name (14pt Bold Navy) + 1-line sub-summary in regular navy.

---

## Cover Slide Layout (Slide 1)

### Geometry
- Top decorative Navy bar: `left: 0.6"`, `top: 0.6"`, `width: 12.133"`, `height: 0.12"`
- Brand block: `left: 0.6"`, `top: 1.0"`, `width: 5.0"`, `height: 1.0"` (`Chate Prep+\nTHE NEXT LEVEL OF PREPARATION`)
- Metadata Pill: `left: 1.0"`, `top: 2.6"`, `width: 3.6"`, `height: 0.5"` (`SCIENCE 01  |  STD 10 SSC`)
- Chapter Number: `left: 1.0"`, `top: 3.3"`, `width: 6.5"`, `height: 0.4"` (`CHAPTER 6`)
- Chapter Title: `left: 1.0"`, `top: 3.75"`, `width: 6.7"`, `height: 1.6"`, 34pt Bold Navy
- Subtitle: `left: 1.0"`, `top: 5.4"`, `width: 6.7"`, `height: 0.8"`, 15pt Slate
- Right Mascot / Graphic: `left: 8.5"`, `top: 1.5"`, `width: 3.8"`, `height: 3.8"`
- Bottom Amber Stripe: `left: 0.6"`, `top: 6.8"`, `width: 12.133"`, `height: 0.08"`
