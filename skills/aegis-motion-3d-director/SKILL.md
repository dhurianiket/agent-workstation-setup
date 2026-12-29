---
name: aegis-motion-3d-director
description: >
  Aegis Cinema-First Hybrid 3D Director Runbook (v17.1) enforcing `.agents/rules/aegis-reel-visual-craft.md`:
  (1) Medical / Health / Human Cinema (`07:30` & `19:45 IST`): 70% living 1080x1920 Flow ULTRA Veo 3.1 - Lite Pixar/Amerra B-rolls (`5–12 cr/shot`, silky 30fps `mi_mode=blend` slow-mo, `v12`-clean >=85% unobstructed framing) + 30% `$0` precision intercuts (warm-cream Snell's-law optical glass `aegis_scale`, animated `aegis_curve`, saveable checklists) + 13 optical `xfade` transitions (BANS FFmpeg `zoomin` flash!) + 35–42 real 48 kHz studio SFX cues (`assets/sfx/`) + bespoke 95s Google `Lyria 4` documentary soundtrack (`+1.4s` beat-drop, `-14.0 LUFS / -1.2 dBTP`) + bespoke 4:5-safe Nano Banana 3 viral poster cover (`attached_pic` w/ `-t <dur>`),
  (2) AI / Math / Code / System 3D (`21:30 IST`, `$0` cr): `doorlessai/explainer-video` (`v13` standard, rendered on Best Colab GPU H100/A100/L4 w/ immediate `delete_runtime`),
  (3) Interactive GitHub / Tool Swaps (`13:30 IST`, `$0` cr): `AegisEditorialCinemaReel`, and
  (4) Daily AI Avatar Talking Duo (`17:00 IST`, `72 cr` ULTRA): `AegisTalkingDuoReel` + `$0` Three.js `ACT02` proof.
  BANS raw Three.js organic toy primitives, static Ken Burns JPEGs, wall-to-wall flat box cards, FFmpeg `zoomin`, scratched slab fonts, and mid-frame screenshot covers.
---

# Aegis Motion & 3D Reel Director (`v17.1` — Cinema-First Hybrid: Flow `Veo 3.1 Lite` × `explainer-video` AI/Math 3D × Optical Glass × Bespoke `Lyria 4` & 48 kHz SFX)

Use this skill whenever designing, upgrading, reverse-engineering, or self-critiquing `1080×1920` vertical Reels in `aegis-reels-studio/remotion-engine/`.

## 0. Mandatory `rea-video` Forensics, Beat-Locked Cuts, Delayed Beat-Drop & 13-Sound Text-Synced SFX (`v10.0`)
Calibrated across **`1,096` creator reels (`43` Big Creators + `31` Outliers)**, **`203` Meta TRIBE v2 cortical scans**, and **`9` `rea-video` shot-by-shot + audio-stem decompositions** (`state/tribe_v2_creator_corpus_2026-12-26_plus43.json`):
- **Two Cortically-Validated Visual Motion Modes (Both Clearing TRIBE v2 `P75 vis >= 0.1229`!):**
  - **Mode 1 — Continuous 3D Mechanism Cinema (`@professorofhow` `69.2M` `72% 3D`, `@professorof.ai` `37.3M` `66% 3D`):** Uses **`1.1–1.6` hard cuts/10s** paired with **continuous Colab GPU 3D depth-parallax / Three.js camera travel**, **`18–24` text-synced SFX hits**, and rapid `1.25s/line` subtitle cadence — proven on Meta TRIBE v2 to hit **`vis=+0.120..+0.147` & `hook_3s=100.0`** (`3.7×` higher visual motion than low-performing controls!).
  - **Mode 2 — High-Tempo UI / Tool-Stack Cinema (`@sillycorns.media` `6.88 shots/10s`, `@sanji.chien` `6.86 shots/10s`, `@aevyvideoschool` `5.06 shots/10s`, `@beebomco` `8.0 cuts/10s`):** Uses **`4.0–7.0` rapid shot/layout swaps per 10s** (`1.5–2.2s` shots) — proven on Meta TRIBE v2 to hit **`vis=+0.236..+0.266` & `comp=100.0`**!
- **`29–35%` Beat-Locked Cut Rule:** Top viral outliers (`@hashem.alghaili` `35%`, `@professorofhow` `33%`, `@sillycorns.media` `33%`, `@professorof.ai` `29%`) align **`>= 30%` of cuts directly to musical beats** (`101–167 BPM` driving beds via `beat_sync_director.py --snap-manifest`).
- **Text-Synced Micro-SFX Density (`1` SFX every `2.5–3.5s`, `40–60%` anchored to text/UI entries):** `aegis-reels-studio/assets/sfx/` provides 13 synthesized `48 kHz` stereo SFX WAVs (`bass_drop`, `sub_hit`, `whoosh_fast`, `whip_whoosh`, `whoosh_reverse`, `riser_swell`, `scene_wipe`, `pop_card`, `ui_click`, `key_tap`, `check_ding`, `shutter_snap`, `glitch_tick`), automatically staged by `render_composite.py` (`hasSfxAssets: true`, hard-gated in Gate 5 `v5.6` `GATE5_MISSING_STUDIO_SFX`). Prioritize the viral 4-sound core (`check_ding` on insight/stat reveal, `pop_card` on badge/card entry, `ui_click` on word/bullet pivot, `whoosh_fast` on camera/timeline shift).
- **Delayed Music Beat-Drop (`music_delay_sec`) & `-14.1 LUFS` Universal Standard:** `rea-video` stem separation proved top outliers start with a **dry vocal hook** (`1.5s` on `@professorofhow` `69.2M`, `4.99s` on `@sillycorns.media` `3.34M`, `5.49s` on `@ezsnippet` `13.3M`) before dropping the beat (`manifest.music_delay_sec` supported natively in `render_composite.py`!). Master to **`-14.1 LUFS`** with **`0.0%` dead-air silence** (`85.9%` of top creators!).
- **Mandatory `rea-video` Reference Forensics Workflow:** Whenever studying a new viral reference reel, run `~/.miniforge_ssd_link/bin/rea-video --lang en decompose <ref.mp4> -o <out_dir>` and read `VIDEO.md` + `video/sound.md` + `video/rhythm.md` before architecting the Remotion scene!
- **`ProTransitionCraft v8.0` Momentum Carry-Through:** Uses Emil Kowalski fast ease-out `(0.16, 1, 0.3, 1)` over `11f`, final-3f kinetic momentum lead-out (`outScale`) with zero blank opacity dips, directional motion blur, and tasteful micro-chromatic impact edges (`<= 0.42`).
- **NO Back-to-Back `save_checklist` Beats & NO Raw `!=` / `SAMPLE REPORT` Leaks:** Hard-blocked in Gate 5 `v5.6` (`GATE5_DUPLICATE_OUTRO_CHECKLIST` & `GATE5_PLACEHOLDER_OR_SYNTAX_LEAK`). Keep max hold `<= 4.5s/beat` in Mode 2 (or continuous 3D camera motion in Mode 1).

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
- **NO** ghost-overlapping headlines or translucent 3D bleed-through — enforce exits-before-entries and **hard `worldXfadeP = 1` cuts** on any `scene_3d` or dark↔light polarity swap (`AegisThreeWorldReel.tsx`).
- **NO** unlabeled `bar_tower_3d` bars — ALWAYS provide `labels[]` matching `values[]` + optional `highlight_index` (rendered cleanly at `y=1178px` inside the card safe zone).
- **NO** oversized `scene_3d_hero` headlines (`<= 26` chars max) and **NO** leading `1.`/`2.`/`3.` prefixes in `checklist_items[*].title` (`SaveChecklistCard` & `AegisTalkingDuoReel` strip defensively + Gate 5 v5.3 hard-blocks).
- **NO** empty dark-center `05_assets/` plates — every topic plate (except `outro_bg`) requires a rich centered focal subject (`mean >= 18` or `std >= 10` inside center `30–70%` crop).
- **TRUE FULL-SCREEN PURE 3D CINEMA LAW (`v12.0` — `AegisPure3DCinemaReel` Default for 3D Explainers, ZERO Dashboard Boxes!):**
  - **NEVER Bury Living 3D Video Behind Dark SaaS Dashboard Boxes, `SentinelOrb`, `[1][2][3][4]` Chrome, or Dim Scrims (`opacity: 0.42`)!** Even real Veo 3D clips look like "the same old template" if 65% of the screen is covered by opaque boxed cards and only 4 clips are recycled across 75 seconds.
  - **MANDATORY `AegisPure3DCinemaReel` Standard (`@professorofhow` `69.2M` Blueprint):**
    - Generate **10–12 UNIQUE story-driven 8s 9:16 living 3D scenes** on **Google Flow ULTRA `Veo 3.1 - Lite` (`5 cr/shot` = `35–55 cr` total out of our `10,050 cr/mo` ULTRA pool!)** via `flow_9x16_reel_engine.py --flow-account ultra --strict-account --animate-plates-json <jobs.json>` (supports BOTH I2V with `plate_path` AND pure T2V Pixar/Blender/UE5 3D storytelling with `plate_path: ""`!).
    - Every `5–8s` beat MUST show a **NEW full-screen 3D scene directly animating the spoken metaphor** (e.g., actual 3D runner → translucent X-ray beating heart, 3D resting ECG clinic bed, 3D cracking plaque dome forming a clot, actual 3D highway with 2 teal trucks vs 18 orange scooters colliding into arterial walls, 4 glass figures lighting up 1-in-4 with a 3D DNA helix!).
    - Render in **`AegisPure3DCinemaReel.tsx`** (`opacity: 1.0` bright unobstructed 3D video, ZERO dark cards, ZERO `SentinelOrb`, ZERO `[1][2][3][4]` bars, ONLY tiny surgical floating labels `<= 8%` frame area, edge-only subtitle vignette, §19 captions, and 13-sound studio SFX). Keep every beat `< 8.0s` so Veo clips never freeze at end-of-clip.
  - **`$0`-Credit `doorlessai/explainer-video` Unified Pure Three.js / Canvas Engine (`v13.0`, 133 Iconic Channel Styles + `.glb` Drop-In!):**
    - Installed centrally at `~/.agent-workstation/repo/tools/explainer-video` (symlinked at `$HOME/.cache/doorlessai/explainer-video`, skill mirrored in `.agents/skills/explainer-video` & `~/.gemini/config/skills/explainer-video`).
    - **Physical-World Art Direction Manifesto (`explainer-video/references/director-playbook.md`):** Pass the **Two-Second No-Text Test** (every beat shows a physical object/action in a believable lit environment — break the dark-blue neon monoculture with daylight museum, clinical white/ivory, sunlit concrete, or 3Blue1Brown noir-maquette lighting, `ACESFilmicToneMapping` + `PCFSoftShadowMap`, `<= 1` monumental phrase per beat!). Drop custom Blender/open-source `.glb` models via `/core/runtime/glb-loader.js` (`glb-3d-showcase`) with `model.registerBounds(stage, camera)` obstacle checking!
    - **5-Step Unified `explainer_video_bridge.py` (`v2.0`) Workflow:**
      1. **Auto-Pick Style:** `explainer_video_bridge.py --recommend-style --pillar <pillar> --topic "<topic>"` ranks top styles across Medical (`amerra-medical-3d`, `organ-physiology-anim`, `bio-cellular-micro`, `cellular-bio-3d`, `dopamine-brain-spike`, `pharma-moa-whiteboard`), AI/Math (`llm-transformer-3d`, `agent-swarm-orch`, `local-vs-cloud-stack`, `branch-hardware-3d`, `exploded-3d`, `system-arch-iso`), Tool/Cost (`api-cost-showdown`, `github-3d-skyline`, `cli-terminal-launch`, `old-vs-new-workflow`, `receipt-expose-scroll`), and India/Science (`vox-halftone`, `kurzgesagt-cosmos`, `stat-chart-race`, `domino-chain-3d`).
      2. **Scaffold With Automatic §19 Safe-Zone Obstacles:** `explainer_video_bridge.py --run-dir <run_dir> --scaffold <style-id>` copies the style demo + local assets into `05_assets/explainer_scene.html`, syncs duration to the synthesized Hindi audio, and **auto-injects `AEGIS_CAPTION_BOTTOM_ZONE` (`y=1295..1920`) & `AEGIS_TOP_SAFE_ZONE` (`y=0..225` for `t<=3.25s`) obstacles** so `readcheck.mjs --aspect 9:16` catches any Three.js text colliding with Aegis captions BEFORE rendering!
      3. **Render On Best Colab Pro+ GPU (`H100` → `A100` → `L4` → `T4`) + Bridge Foley → 48 kHz SFX:** Use `colab_explainer_renderer.py` on the highest-tier available Colab Pro+ GPU (`6-worker` parallel `1.5×` HiDPI `1620×2880` → Lanczos `1080×1920` `BT.709`, `h264_nvenc` / `crf 13`), download `explainer_master_9x16.mp4`, **IMMEDIATELY call `colab:delete_runtime` + verify `colab:list_runtimes == {}`**, and run `explainer_video_bridge.py --run-dir <run_dir> --use-existing-master --auto-poster` (or omit `--use-existing-master` for local Mac fallback). This scores 6 frames for the cleanest high-CTR `ev_cover_bg.jpg`, extracts frame-exact `events: [{ t, sfx, gain }]` into `manifest["sfx_cues"]` (mapped onto our 13 `48 kHz` studio WAVs), marks `native_explainer_beat: true` (1:1 pixel sharpness, zero zoom-jolt, zero top darkening, zero overlapping Aegis boxes inside `AegisPure3DCinemaReel.tsx`!), and slices beat clips!
      4. **True Hybrid Beat-for-Beat Mixing (`$0–25 cr`):** Mark organic/human/anatomical shots with `keep_existing_video: true` (`Veo 3.1 - Lite`, `5 cr`/shot) and technical/diagram/data shots with Three.js (`$0 cr`) in the exact same `AegisPure3DCinemaReel`!
      5. **Daily Talking Duo `ACT02` 3D Proof (`--duo-proof-clip`, `$0 cr`) & Daily `21:30 IST` 5th Night-Prime 3D Explainer Slot:** Author `05_assets/explainer_duo_proof.html` and run `--duo-proof-clip` (auto-invoked by `run_batch_reels.py`) to wire a 3Blue1Brown / Branch / Amerra 3D cutaway directly into `AegisTalkingDuoReel` `ACT02`, AND power our extra 5th daily Reel slot (`21:30 IST`, `105 min` after `19:45 IST`) with a `$0`-Flow-credit Three.js/Canvas deep mechanism explainer rendered on the best Colab GPU (`H100` → `A100` → `L4`)!
  - **FLAGSHIP `v17.1` CINEMA-FIRST HYBRID PIPELINE (Enforces `.agents/rules/aegis-reel-visual-craft.md` — Proven `v12`/`v17.1` Gold Standard):**
    - **STRICT ENGINE-TO-SUBJECT SPLIT (ZERO Raw Three.js Organic Toy Primitives!):**
      1. **Organic / Medical / Human Storytelling (`70%` of Health & Human Reels — `07:30` & `19:45 IST`):** Generate `8–10` unique `1080×1920` living cinema shots on **Google Flow ULTRA `Veo 3.1 - Lite`** (`flow_9x16_reel_engine.py --flow-account ultra --strict-account --animate-plates-json`; pure T2V for human scenes to avoid Flow face-upload rejections, I2V only for clean object/micro macro plates). Composite with **`v12`-clean unobstructed framing (`>= 85%` open cinema screen!)** — sleek `4px` progress rail, compact top-left chapter pill, 1-line micro-subhead, §19 `0–3.0s` Hook Pill, chest-level dual-voice karaoke captions (`#2dd4bf` Aniket / `#fbbf24` Meera), and silky `minterpolate=fps=30:mi_mode=blend` whenever `pts_mult > 1.25`.
      2. **Precision Numeric & Optical-Glass Intercuts (`20–30%` of Reel, `$0` cr via `aegis_premium_stage_v15`):** Interleave ONLY high-craft precision data beats — warm daylight cream **`aegis_scale` + multi-waypoint Snell's-law optical glass sweep**, animated `24-hr` glucose/metric curves (`aegis_curve`) w/ red strike-out splits, clean clinical safety splits, and saveable `COMMENT <WORD>` checklists.
      3. **Pure AI Science / Math / Architecture (`21:30 IST`, `$0` cr via `doorlessai/explainer-video` `v13` standard):** Reserve code-driven Three.js strictly for geometric tech visuals (`llm-transformer-3d`, `agent-swarm-orch`, `api-cost-showdown`, `github-3d-skyline`, `cli-terminal-launch`) rendered on Best Colab GPU (`H100 -> A100 -> L4`, immediately deleted + `colab:list_runtimes == {}` verified!).
      4. **13 Cinema Optical `xfade` Transitions (`0.00s` Drift, NO `zoomin` Flash!):** Pad outgoing segments via `tpad=stop_mode=clone:stop_duration=td` and rotate crisp `0.22–0.34s` `xfade` effects (`hlslice`, `slideleft`, `wiperight`, `smoothleft`, `circleopen`, `wipeleft`, `radial`, `vertopen`, `slideright`, `smoothup`, `fadeblack`). **BANNED:** `xfade=transition=zoomin` (single-pixel flat flash). Always visually inspect a 4-panel mid-transition strip via `read_file`!
      5. **42-Cue Real 48 kHz Studio SFX + Bespoke Google `Lyria 4` Score (`-14.0 LUFS / -1.2 dBTP`):** Layer `35–42` real `48 kHz` WAV cues from `assets/sfx/` (`sub_hit`, `bass_drop`, `whip_whoosh`, `whoosh_fast`, `whoosh_reverse` risers, `riser_swell`, `scene_wipe`, `glitch_tick`, `check_ding`, `pop_card`, `shutter_snap`, `ui_click`; stem `volume=0.58`) alongside a fresh bespoke `95s` purely instrumental **Google `Lyria 4`** WAV soundtrack (`POST /v1beta/interactions`, `model="lyria-4"`, audio in `steps[].content[].data`, dropped cleanly at `+1.40s` with `-2.5 dB @ 1.8 kHz` vocal pocket & gentle `3.5:1` sidechain ducking at `volume=0.36`, archived in `assets/music/`).
      6. **High-CTR `1080×1920` Viral Poster Cover (`4:5` IG Grid-Safe):** Generate a 100% text-free Nano Banana 3 dark-cinema backdrop w/ calm center pocket, composite crisp white `Anton` + signature glowing Aegis Yellow (`#facc15`) headline slab + 3-chip value proof bar strictly inside `y=660..1200px` (ZERO captions!), save standalone AND embed as MP4 `attached_pic` using `-t <dur>` (NEVER `-shortest`!).
  - **Optional Colab Pro+ Fallback:** Reserve `colab_3d_depth_animator.py` strictly as an offline backup if Flow is unavailable; whenever Colab is booted, **IMMEDIATELY call `colab:delete_runtime` + assert `colab:list_runtimes == {}`**.
- **NO** flat white/beige PowerPoint-style proof slides with pasted 16:9 thumbnail boxes (**Full-Bleed Animated B-Roll Law** — Gate 5 `v5.5` `GATE5_BLANK_WHITE_STAGE`): NEVER render `#f4f1e8` slide backgrounds leaving `y=48%..66%` or `y=72%..95%` flat beige/white (`mean > 210 & std < 14`). For talking-duo & explainer proof acts (`ACT02`), generate full-bleed `9:16` dark-studio script-linked plates (`0-cr`), animate them via **Google Flow ULTRA `Veo 3.1 - Lite` (`5 cr`/clip, `15 cr` for 3 sub-scenes)**, and composite **transparent-background dark-glass floating UI HUD cards strictly in `y=200..680px`** so `y=680..1920px` stays 100% live moving cinema (`proof_beat.world = "sentinel_dark"`, `world_switches = []`).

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
