---
name: aegis-motion-3d-director
description: >
  Smart Hybrid 3D-Visual × Live Interactive UI Cinema director runbook (v8.6 — TRIBE v2 Calibrated) for Aegis Health AI Reels.
  Enforces 3–4 bespoke 1080×1920 3D studio artworks + `thumbnail.coverBgSrc` (no blank UI-only reels/covers),
  `bg_image_src` dark Ken Burns parallax, `@_post2all` × `@ais.hortcutlab` light editorial dot-grid UI demos,
  animated macOS cursor walkthroughs, strict 1-to-1 dark↔light polarity flips (`3.0–4.5 cuts/10s`),
  speech-locked `faster-whisper` beat timing, Prompt-Motion Plan->Check->Fix self-critique,
  `ProTransitionCraft` (zero pinhole/blank frames), pure-SciPy beat-sync (`beat_sync_director.py`),
  optional Three.js PBR 3D (`@remotion/three`), and Gate 5 v5.2 QA.
---

# Aegis Motion & 3D Reel Director (`v8.6` — Hybrid 3D × Live UI Cinema)

Use this skill whenever designing, upgrading, or self-critiquing `1080×1920` vertical Reels in `aegis-reels-studio/remotion-engine/`.

## 1. Prompt-Motion Plan → Check → Fix Loop (NEVER Ship Blind First Renders)
1. **Plan First (`beat_table.md`):** Before rendering, run `beat_sync_director.py --run-dir <run_dir> --snap-manifest`. Verify every row in `04_storyboard/beat_table.md` states: `Time | World / Camera | Layout / Card | 3D / Visual Focal | Transition In | Words / Headline | Why Beat Exists`. If a beat has no clear *why*, delete it.
2. **Check Stills Before Final Video:** Inspect contact sheets (`qa_review_grid.jpg`, `qa_zone_overlay_1fps.jpg`, `qa_brightest_frame_contrast.jpg`) for:
   - One loud focal element per frame (`>= 50–60%` frame width on hero visuals)
   - Phone-legible type (`>= 54px` captions, `>= 32px` key body)
   - Zero HUD clutter in §19 corners/danger zones (`top 7%`, `bottom 18%`, `right rail 88–100%`)
   - WCAG contrast `>= 4.5:1` on the brightest frame
3. **Check Transition Strips (`qa_transition_strips.jpg`):** Review the 7-frame `-0.20s..+0.20s` strip around every cut AND confirm Gate 5 v5.0 `single_frame_pops_ok: true`.
4. **Fix One Thing At A Time:** Pinpoint the exact second (`"At 11.4s, the outgoing headline ghosts into beat 3"`), protect working beats, and re-verify only the changed moment.

## 2. Anti-AI-Slop Banned List (Mandatory)
- **NO** gratuitous neon glows, particle bursts, shockwave rings, or white-out flashes (transition sheen hard-capped `<= 0.16` opacity).
- **NO** lazy crossfades where nothing connects outgoing and incoming beats — rotate `ProTransitionCraft` (`log_zoom_whip`, `decay_shake_cut`, `iris_aperture_wipe`, `card_flip_3d`, `shared_accent_morph`, `focus_rack_pull`).
- **NO** cartoon bouncy overshoot everywhere — use calibrated `AEGIS_SPRINGS` (`snappy` / `editorial`).
- **NO** lockstep equal-interval staggers — use `getOrganicStaggerFrames(idx)` (`0, 5, 11, 18, 26...`).
- **NO** `Math.random()`, `Date.now()`, CSS keyframes, or `requestAnimationFrame` — every frame MUST be a pure deterministic function of `useCurrentFrame()` and `@remotion/noise`.
- **NO** corner HUD labels, fake timecodes, or decorative brackets.
- **NO** ghost-overlapping headlines — enforce exits-before-entries (outgoing beat clears before incoming settles).

## 3. Live Interactive UI Cinema Visual Standard (`v8.0` — Default!) & Optional PBR 3D
- **DEFAULT ENGINE — `AegisEditorialCinemaReel.tsx` (`v8.0`, Modeled on `@_post2all` 6.91L + `@ais.hortcutlab` 110× + `@theharshchouksey` 2.44L):**
  - **Light Editorial Dot-Grid Paper (`lab_ivory` = `#f8f9fa`)** for tools, GitHub repos, browser demos, and rupee comparison matrices + **Intentional Dark-Mode Terminal Polarity Flip (`sentinel_dark` = `#090d16`)** for offline/local/privacy beats!
  - **Persistent Unlock Slot Progress Rack (`SlotProgressRack`):** `[1][2][3][4] X/4` right inside `y = 156px` so viewers immediately feel forward momentum.
  - **6 New Interactive Creator Beat Types (ALL with `AnimatedCursor` click-ripple physics & live typing/counters — ZERO static box slides!):**
    - `bill_slash_hook` (`₹1,700+` crimson slash → `₹0 FREE STACK` + 4 chips)
    - `github_repo_live` (real GitHub card + rolling gold star counter + cursor clicking `★ Star`)
    - `interactive_app_demo` (real `claude.ai` browser window + live typing prompt + metric tiles)
    - `benchmark_catch_matrix` (`₹` price & AA Index bars + amber insider-catch banner)
    - `dark_terminal_flip` (obsidian macOS terminal live-typing 1-command install + green `0 BYTES UPLOADED` shield)
    - `save_stack_summary` (screenshot-worthy `01..04` stack card + value-first Follow CTA)
  - **Anti-Blank `+0.00s` Transition Rule:** Start every headline & card at `opacity >= 0.92` (`ProTransitionCraft` `iris_aperture_wipe` starts at `52%` radius, NEVER a `14%` dark pinhole; prefer `slide_deck_push` for crisp card flow).
  - **BAN irrelevant generic 3D glass cubes** behind text — only use bespoke topic imagery or authentic interactive UI proofs!
  - **Fast Beat Pacing:** Change visual state every **`3.0–5.5s`** (hard cap `<= 6.0s/beat`).
- **Legacy v7.5 Obsidian Cinema Beat Types (backward-compatible):** `spotlight_portal`, `labeled_bar_compare`, `hardware_flow_cards`, `speed_dial_phone`, `privacy_vault_interrupt`, `light_routing_split`, `numbered_save_list`, `cinema_loop_outro`.
- **Optional Procedural Three.js PBR 3D (`0 Flow Credits`):** Located in `src/components/three3d/` — use **only** as full-frame standalone artistic moments with clean contrast and real labels, never colliding behind paragraphs of body text.
Located in `aegis-reels-studio/remotion-engine/src/components/three3d/`:
- **`Aegis3DStage.tsx`**: Wraps `@remotion/three` `ThreeCanvas` (`1080×1920`), `PMREMGenerator` + `RoomEnvironment`, `ACESFilmicToneMapping`, world-matched depth fog, 3-point cinema lighting (warm Key w/ soft shadows + cool Fill + crisp Teal Rim), tight near/far planes (`0.2..42`), and deterministic `FilmCameraRig` (`dolly_in`, `crane_reveal`, `orbit_arc`, `push_impact`, `rack_pull`) framed inside §19's upper-center focal band (`y: 35–48%`).
- **`Aegis3DHeroScenes.tsx`**: 4 ready `MeshPhysicalMaterial` presets:
  - `neural_pipeline`: 5 glass/ceramic agent nodes + spline `TubeGeometry` conduits + travelling data orbs.
  - `biomarker_helix`: Sculptural clinical double-helix + calibrated torus reference-range rings.
  - `kinetic_card_wall`: Prompt-Motion curved 20-tile wall with travelling spring light wave & unhinging hero tile.
  - `bar_tower_3d`: Physically-lit glass/metal 3D comparison bars rising on non-uniform spring delays (`values` array).
- **WebGL2 Rendering:** Always render with `--gl=angle` (hardware Metal/ANGLE on macOS); `render_composite.py` auto-retries `--gl=swangle` if unavailable.
- **When to use `card_type: "scene_3d_hero"`:** Full-stage 3D centerpiece with compact top headline + `AnimatedFlowConnector` (`@remotion/paths`) so the 3D sculpture dominates the frame.

## 3.5. TRIBE v2 Visual-Motion & Hybrid 3D Anti-Blank Protocol (`v8.6`)
Across **`175` Meta TRIBE v2 A100 scans**, **`net_visual_motion`** was the **#1 predictor of BOTH real organic outlier views (`r=+0.1583`) and TRIBE composite (`r=+0.6984`)**. All 4 prior Aegis reels sat **below Creator `P50=0.0677`** (`0.0461–0.0624`) and cut **`2.3×–4.8×` slower** (`0.54–1.13 cuts/10s` vs Creator `P50=2.57`, `P75=4.02`, `mean_shot_sec=3.58s`):
- **Hybrid 3D-Visual × Interactive-UI Mandate (ZERO Blank UI-Only Reels or Covers!):** Every `AegisEditorialCinemaReel` run MUST include **`3–4` bespoke `1080×1920` 3D studio artworks in `05_assets/`** (`hook_3d.jpg`, topic hero/hub 3D art, privacy/catch 3D art, warm `outro_bg.jpg` bokeh — `0` Flow credits via Nano Banana / `image-generator`, zero text/faces) AND wire **`thumbnail.coverBgSrc`** (`active_run/assets/hook_3d.jpg`) so `AegisThreeWorldCover` never falls back to a blank `"SAMPLE GUIDE"` card. Hard-blocked in Gate 5 (`GATE5_MISSING_TOPIC_VISUALS` + `GATE5_MISSING_COVER_ART` in `verify_reel_edit_qa.py`).
- **Dark Ambient 3D Parallax (`bg_image_src`) + Hero Portals:** Wire `bg_image_src` on `sentinel_dark` beats (`AegisEditorialCinemaReel.tsx` renders full-bleed logarithmic Ken Burns `scale 1.02→1.09` + subtle Y drift under dark editorial scrim `0.78→0.52→0.88`) and interleave `spotlight_portal` + `privacy_vault_interrupt` beats inside a strict 1-to-1 `sentinel_dark ↔ lab_ivory` polarity cadence (**`3.0–4.5 cuts/10s`**, **`>= 2` polarity cuts in `0–6s`**, **`>= 2.0s` final end-card hold**).
- **Acoustic Speech-Locked Cut Rule:** Pin `cinema_beats` start/end times to exact `faster-whisper small` spoken phrase boundaries — NEVER let music beat-snapping pull a tool-reveal card `> 0.15s` away from when the speaker introduces that tool. Verify every major boundary in `qa_frames_0_5s_sheet.jpg`.
- **Continuous Micro-Motion (Zero Static Holds `> 4.0s`):** Smooth continuous UI slides, `AnimatedCursor` travel, live counters, and kinetic highlights drive V-JEPA2 `visual_motion` **even between hard cuts** (proven by `@_post2all`, `comp=100.0`, `vis=0.1440`).
- **Auto-Grade Every Run:** Run `tribe_neuro_scorer.py benchmark-report --report <tribe_neuro_report.json>` to verify `net_visual_motion >= 0.0677` (`P50`) and push toward `0.1162` (`P75`).

## 4. Audio Beat-Sync (`beat_sync_director.py`)
Pure Python (`numpy` + `scipy.signal` + `ffmpeg`, zero `librosa`):
```bash
python3 \
  ~/.gemini/config/plugins/antigravity-workstation/skills/aegis-health-ai-reels-engine/scripts/beat_sync_director.py \
  --run-dir "<run_dir>" --snap-manifest
```
- Outputs `<run_dir>/beat_grid.json` (`music_bpm`, `beat_times_sec`, `downbeat_times_sec`, `speech_emphasis_sec`).
- Gently snaps beat cuts, `punch_in_at_sec`, and `sfx_cues` within `±0.18s`.
- Outputs `<run_dir>/04_storyboard/beat_table.md`.
- `render_composite.py` automatically feeds `beat_times_sec` to `Aegis3DStage` & `RestrainedBeatPulseBar`.

## 5. Verified External Motion & 3D Stack
| Resource | License | Role in Aegis Reels |
| --- | --- | --- |
| `prompt-motion.com` | Prompt patterns | Plan→Check→Fix loop, 3D template, anti-AI-slop banned list |
| `remotion-dev/skills` (`4.0.550`) | Official | Core Remotion API, `@remotion/three`, `@remotion/paths`, `@remotion/noise` |
| `remocn.dev`, `snapcn.dev`, `banger-elements.dev`, `remotion.dev/elements` | MIT | Registered in `remotion.config.ts` via `Config.addElementLibrary` |
| `lemomo-ai/lemo-opuscar` (`~/lemo-opuscar`) | MIT | 66 editorial film styles for `ACT02` animated data proof MP4s |
| `PedroJVDV/antigravity-ai-video-studio` & `vargHQ` (`transition-craft`, `code-3d-explainer`) | MIT | Log-zoom, decaying-sine shake, procedural 3D explainer architecture |
| `Hmzbo/animation-skills` | MIT | Reference patterns for Manim, Motion Canvas, Three.js, wgpu |
| `heygen-com/hyperframes` | Apache-2.0 | Optional standalone HTML/GSAP/Three.js renderer for non-React canvases |

## 6. Security Note
Before installing or running any external skill/repo from GitHub, inspect its README, license, package manifest, and scripts first; pin versions and keep credentials isolated.
