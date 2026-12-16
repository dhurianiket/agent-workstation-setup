# CPP Visual Asset Prompt Engineering & Style Guardrails

To prevent AI hallucination, inaccurate science, and distracting "cinematic" graphics, all visual asset prompts generated in Stage 2 must adhere to these rigid textbook-illustration guardrails.

---

## 1. Visual Style Philosophy

The target aesthetic is **clean, authoritative, 2D educational textbook illustration** as found in Balbharati Class 10 science textbooks:
- **Clean Vector Lines:** Clear, high-contrast outlines (1.5–2pt stroke).
- **Flat or Restrained Shading:** Soft tints and clean color fills; no complex textures.
- **Isolated on Pure White Background:** White `#FFFFFF` or transparent background for seamless integration into PowerPoint containers.
- **Clear Scientific Hierarchy:** Key components, rays, or apparatus parts stand out clearly.

---

## 2. Hard Prohibitions (Negative Constraints)

Never use or allow these characteristics in visual generation:
- ❌ **NO Photorealism or 3D Render:** No octane render, unreal engine, hyper-realistic textures, or human hands holding equipment.
- ❌ **NO Cinematic Lighting:** No volumetric sun rays, dramatic dark shadows, moody vignettes, rim lighting, or neon glows.
- ❌ **NO Fantasy Backgrounds:** No laboratory tables cluttered with sci-fi gadgets, dark rooms, or surreal landscapes.
- ❌ **NO Baked-In illegible Text:** Do not let the image model attempt to generate long paragraphs or microscopic formulas (which turn into gibberish). Labels should either be added natively in Python or limited to single clean letters ($i, r, N, T_1$).

---

## 3. Standard Prompt Template

```
Educational science textbook diagram illustration of {SUBJECT_AND_APPARATUS}, 
showing {EXACT_SCIENTIFIC_COMPONENTS_AND_RELATIONSHIPS}. 
Style: clean 2D vector technical drawing, crisp black and navy outlines, flat educational color palette (slate blue, soft cyan, amber accents), pure solid white background, high contrast, balanced academic layout, standard school textbook figure.
Negative prompt: 3D render, photorealistic photograph, dark background, dramatic cinematic lighting, glowing neon, lens flare, volumetric fog, blurry, messy text, watermarks, artistic paint splatters.
```

---

## 4. Few-Shot Exemplars by Subject

### Example 1: Refraction of Light (Ray Diagram)
```
Educational physics textbook diagram of light refraction through a rectangular glass slab. Shows a straight incident ray of light traveling through air, striking the top glass surface at an angle, refracting towards the normal inside the glass, then emerging from the bottom surface parallel to the original incident path. Clean dashed lines for normals, distinct arrows on light rays showing downward propagation direction, angle of incidence i and angle of refraction r labeled clearly. 2D vector graphic style, crisp outlines, pure white background, school science book illustration.
Negative prompt: 3D, laser glow, dark room, sci-fi beam, photographic glass, reflections, shadows.
```

### Example 2: Hope's Apparatus (Thermal Physics)
```
Educational science textbook diagram of Hope's apparatus for demonstrating the anomalous expansion of water. Shows a tall cylindrical brass vessel filled with water, surrounded at its middle by a wide cylindrical trough containing a freezing mixture of crushed ice and salt. Two thermometer tubes are inserted: thermometer T1 near the bottom of the cylinder, and thermometer T2 near the top. Clean cutaway view showing water interior, crisp labels for T1, T2, Freezing mixture, and Water. School textbook line art style, light flat colors, pure white background.
Negative prompt: photorealistic metal, 3D render, rustic background, ice cubes falling, glowing cold effect.
```

### Example 3: Food Chain (Ecology & Biology)
```
Educational biology textbook illustration of a standard terrestrial food chain. Five clean cartoon-style biological organisms arranged sequentially in a horizontal line: Green Paddy Plant, Grasshopper, Frog, Snake, and Hawk. Crisp directional arrow pointing from plant to grasshopper, grasshopper to frog, frog to snake, snake to hawk, clearly demonstrating energy flow direction. Simple educational line art with soft natural colors, pure white background, uncluttered layout.
Negative prompt: realistic photograph, bloody prey, dark jungle background, 3D animals, complex scenery.
```

---

## 5. Batching & Review Cadence

- Assets must be batched in groups of **5 assets at a time**.
- Each batch must be reviewed against `academic-audit-rubric.md` before generating the next batch.
- High-risk assets (ray diagrams, apparatus with temperature gradients, electrical circuits) must be inspected individually.
