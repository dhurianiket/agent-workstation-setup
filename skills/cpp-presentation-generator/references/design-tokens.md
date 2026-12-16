# CPP Design Tokens & Ground Truth Reference

Reverse-engineered from verified CPP Maharashtra State Board Class 10 SSC production decks (*Heat* & *Refraction of Light*).

---

## 1. Canvas Architecture

- **Aspect Ratio:** 16:9 Widescreen
- **Dimensions (Inches):** 13.333" width × 7.5" height
- **Dimensions (Pixels at 1x):** 1920 × 1080 px
- **Slide Layout Base:** Blank Layout (index 6 in `python-pptx`)
- **Canvas Background:** Off-White `#F8FAFC` (RGB: 248, 250, 252)

---

## 2. Color Palette & Semantic Tokens

| Role | Color Name | Hex Code | RGB | Usage |
| :--- | :--- | :--- | :--- | :--- |
| **Primary Navy** | Dark Navy | `#0F2B5C` | `(15, 43, 92)` | Slide titles, chapter titles, primary headers, key text |
| **Secondary Accent** | Slate Blue | `#1E3A8A` | `(30, 58, 138)` | Header pill border, node connectors, emphasis |
| **Tertiary Accent** | Soft Blue | `#93C5FD` | `(147, 197, 253)` | Card borders, secondary card outlines |
| **Warning / Key Accent** | Amber | `#F59E0B` | `(245, 158, 11)` | Formula borders, 3×3 matrix dots, key tags |
| **Card Fill** | Pure White / Slate | `#FFFFFF` / `#F8FAFC` | `(255, 255, 255)` | Card background fill |
| **Card Border** | Neutral Slate | `#CBD5E1` | `(203, 213, 225)` | 1pt card borders with rounded corners |
| **Body Text** | Dark Slate | `#1E293B` | `(30, 41, 59)` | Standard 15–18pt body bullet points and explanations |
| **Sub-labels** | Medium Gray | `#64748B` | `(100, 116, 139)` | Subject, standard, and chapter number metadata |
| **Formula Container** | Warm Cream | `#FFFBEB` | `(255, 251, 235)` | Dedicated formula and key law highlight background |
| **Watermark** | Muted Slate | `#94A3B8` | `(148, 163, 184)` | Subtle bottom trustmark text |

---

## 3. Persistent Slide Chrome (Interior Slides)

Every interior slide (slides 2 through N) **MUST** include:

### A. Top Pill Header Banner
- **Geometry:** `left: 0.6"`, `top: 0.4"`, `width: 12.1"`, `height: 0.75"`
- **Shape Type:** Rounded Rectangle (`adjustments[0] = 0.5` or `radius = 27pt`)
- **Fill:** Solid `#F8FAFC`
- **Border:** 1.5pt solid `#1E3A8A`
- **Mascot Slot:** `left: 0.7"`, `top: 0.45"`, `height: 0.65"`, aspect-ratio preserved
- **Slide Title:** Bold Navy `#0F2B5C`, 22–24pt Arial/Calibri, vertically centered, left-padded to `1.5"` if mascot present, `1.0"` if no mascot
- **Right Accent:** 3×3 matrix dots of oval shapes in Amber `#F59E0B` at `x: 12.05"–12.33"`, `y: 0.59"–0.87"`

### B. Bottom-Right Grounding Footer Stack
- **Geometry:** `left: 9.8"`, `top: 6.1"`, `width: 3.0"`, `height: 1.1"`
- **Padding:** Top inset `0.15"` to ensure clean visual separation below `y = 6.2"` diagram container boundary
- **Typography:**
  * Line 1: `[SUBJECT] | STD 10 SSC` — 9pt Bold `#64748B`, uppercase, tracked
  * Line 2: `CHAPTER [N]` — 9pt Regular `#64748B`, uppercase
  * Line 3: `[CHAPTER NAME IN ALL CAPS]` — 13pt Bold `#0F2B5C`

### C. Subtle Trustmark Watermark
- **Geometry:** `left: 0.6"`, `top: 6.8"`, `width: 5.5"`, `height: 0.35"`
- **Content:** `Chate Prep+  |  THE NEXT LEVEL OF PREPARATION`
- **Typography:** 8.5pt Regular `#94A3B8`, Arial/Calibri

---

## 4. Typography Hierarchy & Sizing Rules

| Element | Font Family | Size | Weight | Color | Line Spacing | Max Lines |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Slide Title** | Arial | 22–24pt | Bold | `#0F2B5C` | Single | 1 line |
| **Card Header Tag** | Arial | 12pt | Bold | `#0F2B5C` / `#F59E0B` | Single | 1 line |
| **Card Body Bullet** | Calibri | 16–18pt | Regular | `#1E293B` | 1.2x | 2–3 lines per card |
| **Formula Text** | Arial / Cambria | 17–18pt | Bold | `#0F2B5C` | Single | 1 line |
| **Footer Meta Line 1-2** | Arial | 9pt | Bold / Reg | `#64748B` | Single | 1 line each |
| **Footer Chapter Title** | Arial | 13pt | Bold | `#0F2B5C` | 1.0x | 1–2 lines |
| **Watermark** | Arial | 8.5pt | Regular | `#94A3B8` | Single | 1 line |

---

## 5. Prohibited Anti-Patterns

1. **NO Flattened Slides:** Slides must NEVER be generated as single full-slide background images. All text, cards, formulas, and banners must be native PPTX shapes.
2. **NO Overflowing Cards:** Never allow body text to exceed 3 lines per card or 4 lines total without splitting into a subsequent card or slide.
3. **NO Overlapping Shapes:** Native shapes must respect exact bounding boxes. The right diagram container ends at `y = 6.2"`, clearing the footer stack beginning at `y = 6.1"` (text inset at `y = 6.25"`).
4. **NO Image Distortion:** All diagrams and photos must be placed with aspect ratio preservation (`min(box_w / img_w, box_h / img_h)`).
