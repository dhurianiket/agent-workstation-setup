# CPP Academic Visual QC & Semantic Audit Rubric (Gate 2)

All visual assets must pass an independent academic audit against Maharashtra State Board (Balbharati) textbook ground truth before they are approved for insertion into `.pptx` slides.

---

## 1. Physics & Optics Checklist (High-Risk)

### Refraction of Light & Ray Geometry
- [ ] **Ray Direction:** Every light ray has a clear arrow indicating propagation direction. Arrows must point towards the observer/screen/sensor.
- [ ] **Normal Line:** Normal must be drawn perpendicular ($90^\circ$) to the refracting surface at the point of incidence, using a dashed line convention.
- [ ] **Rarer to Denser Medium (e.g. Air to Glass):**
  * Ray bends **towards the normal**.
  * Angle of incidence $i$ > Angle of refraction $r$ ($i > r$).
- [ ] **Denser to Rarer Medium (e.g. Glass to Air):**
  * Ray bends **away from the normal**.
  * Angle of incidence $i$ < Angle of refraction $r$ ($i < r$).
- [ ] **Normal Incidence:**
  * Ray entering along the normal ($i = 0^\circ$) passes through **without deviation** ($r = 0^\circ$).
- [ ] **Snell's Law Notation:**
  * Formula: $\frac{\sin i}{\sin r} = \text{constant} = {_1n_2}$ (Refractive index of medium 2 with respect to medium 1).
- [ ] **Refraction through Glass Slab:**
  * Lateral displacement: Incident ray and emergent ray must be parallel ($i = e$).
  * Refracted ray inside slab bends towards normal.
- [ ] **Total Internal Reflection (TIR):**
  * Light must originate in the optically denser medium traveling towards the rarer medium.
  * At critical angle $i = i_c$, angle of refraction $r = 90^\circ$ (ray skims the surface).
  * When $i > i_c$, total internal reflection occurs inside the denser medium ($i = r$).
- [ ] **Prism Dispersion (White Light):**
  * Deviation angle is inversely proportional to wavelength ($\lambda$).
  * Red light has largest wavelength, slowest bending (least deviation).
  * Violet light has shortest wavelength, sharpest bending (most deviation).
  * Spectrum sequence from base upwards: **VIBGYOR** (Violet closest to base, Red closest to apex).

---

## 2. Thermal Physics & Heat Checklist (High-Risk)

### Hope's Apparatus & Anomalous Expansion of Water
- [ ] **Apparatus Geometry:** Cylindrical vessel containing water, fitted with a trough around its middle containing a freezing mixture (ice + salt).
- [ ] **Thermometer Locations:**
  * **$T_1$ (Lower Thermometer):** Located in the lower portion of the cylinder.
  * **$T_2$ (Upper Thermometer):** Located in the upper portion of the cylinder.
- [ ] **Temperature Progression (Ground Truth):**
  * Initially, both thermometers record room temperature.
  * Water in central region cools to $4^\circ\text{C}$ and becomes denser (maximum density at $4^\circ\text{C}$), sinking to the bottom.
  * **$T_1$ rapidly drops to $4^\circ\text{C}$ first** and remains steady at $4^\circ\text{C}$.
  * Upper layer cools below $4^\circ\text{C}$, becomes lighter (anomalous expansion), and floats to the top.
  * **$T_2$ then rapidly drops from $4^\circ\text{C}$ down to $0^\circ\text{C}$**, where ice begins forming at the top.
  * In diagram: Bottom water must remain at $4^\circ\text{C}$ (enabling aquatic life to survive); top surface forms ice at $0^\circ\text{C}$.
- [ ] **Latent Heat Graphs:**
  * Temperature vs. Time graph must show flat horizontal plateaus during phase change (melting at $0^\circ\text{C}$, boiling at $100^\circ\text{C}$).

---

## 3. Biology & Environmental Management Checklist (Medium-Risk)

### Trophic Relationships & Ecology
- [ ] **Food Chain Arrows:** Arrows MUST point in the direction of energy transfer ($\text{Food} \rightarrow \text{Consumer}$).
  * Correct: $\text{Paddy / Plants} \rightarrow \text{Grasshopper} \rightarrow \text{Frog} \rightarrow \text{Snake} \rightarrow \text{Eagle}$.
  * Flaw: Arrows pointing backwards or bidirectional feeding arrows are strictly prohibited.
- [ ] **Classification Hierarchy:**
  * Biotic factors must cleanly divide into: Producers (Autotrophs), Consumers (Heterotrophs: Primary, Secondary, Tertiary, Apex), and Decomposers / Saprophytes.
  * Abiotic factors divide into Physical (air, water, sunlight, temperature) and Chemical (nutrients, minerals, gases).
- [ ] **Threatened Species Classifications (Balbharati Textbook):**
  * Endangered Species: Lion-tailed macaque, Lesser florican.
  * Rare Species: Red panda, Musk deer.
  * Vulnerable Species: Tiger, Lion.
  * Indeterminate Species: Giant squirrel (Shekru).
  * Strict rule: Use textbook classifications; do not substitute conflicting international IUCN designations without attribution.

---

## 4. Geography & Cartography Checklist (Strict Prohibitions)

- [ ] **ZERO Generative Map Hallucination:** Under NO circumstances should an AI image generator (Midjourney, DALL-E, Imagen) be prompted to draw political boundary maps of India or Brazil.
- [ ] **Locked Master Geometry:** Use only official Balbharati or Survey of India verified boundary SVG/GeoJSON files.
- [ ] **Thematic Overlays:** Thematic layers (rainfall, vegetation, population density) must be projected over the immutable master outline.
- [ ] **Legend & Orientation:** North arrow, scale bar, and verified legend must be natively present.

---

## 5. Audit Report Output Schema

Every visual asset must be assigned an audit status in `pipeline-state.json` and `asset-manifest.json`:

```json
{
  "asset_id": "V04",
  "slide_id": 4,
  "title": "Refraction through Glass Slab",
  "reviewer": "Academic Visual QC",
  "status": "PASS",
  "audit_date": "2026-10-03",
  "checks": {
    "ray_directions": "VERIFIED (Arrows point downwards toward receiver)",
    "normals": "VERIFIED (Dashed perpendicular lines at both surfaces)",
    "angle_relationship": "VERIFIED (i = e, lateral displacement observed)",
    "spurious_labels": "NONE"
  },
  "flaws_detected": [],
  "corrections_required": null
}
```

If an asset status is `FAIL`, the correction must specify exact geometric modifications, regenerate the asset, and trigger a re-audit. No failed asset may be inserted into a final deck.
