---
name: aegis-health-ai-reels-engine
description: >
  End-to-end daily & batch automated 9:16 vertical Reels & Shorts production engine (v8.6) for
  Aegis Health AI (https://aegishealthai.co.in). Calibrated on 427 Reels (423 creator + 4 Aegis)
  with openai-whisper-small (427/427) + Meta TRIBE v2 A100 cortical decode (175/175 scans, 0 failures).
  Defaults to Google Flow ULTRA `/u/1/` (Visible Watermarking OFF, 10,050 cr/mo pool) with 0-cr Nano Banana 3 ULTRA 3D plates,
  Hybrid 3D × Interactive-UI Cinema (`>= 2` bespoke `05_assets/` artworks + `thumbnail.coverBgSrc` hard-gated in Gate 5 v5.2),
  `bg_image_src` dark Ken Burns parallax, verbatim `faster-whisper` caption & beat lock (`±0.05s`),
  Exa + Tavily + Serper + Hermes 2:30 PM IST Daily Brief research, 31-Creator + 20-Big-Creator viral blueprints, Meta TRIBE v2
  Google Colab Pro+ MCP Pre-Scoring (`tribe_neuro_scorer.py v2.0`), Hard Flow Credit Budget Guard, Gate 2.9 adaptive RMS +
  Whisper (`vad_filter=False`) dead-air auto-trimmer (`trim_and_sfx_studio.py`), 48 kHz stereo
  micro-SFX (`assets/sfx/`), Remotion v8.6 (`3.0–4.5 cuts/10s`, `2.9–3.6 WPS`),
  native FB/IG caption routing, and Gate 5 v5.2 QA before staggered IST publishing to Instagram & Facebook Reels.
---

# Aegis Health AI — Autonomous 3-Reels + Daily AI Avatar Duo Studio (v8.6)

> **Precedence Anchor:** Always follow [`MASTER_PROMPT.md`]($STUDIO_VOLUME/antigravity%20workspace%20/aniket%20/MASTER_PROMPT.md) (v2.0 + §19 Screen-Geometry Law), [`.agents/rules/aegis-reel-screen-geometry.md`]($STUDIO_VOLUME/antigravity%20workspace%20/aniket%20/.agents/rules/aegis-reel-screen-geometry.md), `CREATOR_RESEARCH.md` (31-video frame-by-frame audit), and `.agents/product-marketing.md` above any installed community skill or generic viral advice.

An operational, zero-hallucination, retention-first **Hindi AI-Knowledge** short-form engine (`1080×1920` Reels `24–36s` + `1080×1350` 5-Slide Carousels) built on **all 31 top creator frame-by-frame benchmarks** (`@aikathekedaar`, `@trakin.ai`, `@theharshchouksey`, `@ais.hortcutlab`, `@anubhavbuildsai`, `@_post2all`, `@justyn.ai`, `@kallawaymarketing`, `@vaibhavsisinty`, `@vibha.in.progress`, `@techburner`, `@dhananjay_tech`).

## 0. v6.0 Knowledge-First + Daily Aniket & Meera Talking Avatar Duo Architecture
- **Single High-Reach Positioning (`CREATOR_RESEARCH.md`):** **Hindi AI-Knowledge Channel** (*Knowledge first, promotion last*):
  - **35% Trending AI Update** (`1/day`, verdict + demo + honest limit, NOT press release)
  - **25% Concept Explainer** (1 household analogy + mechanism + where the analogy breaks)
  - **25% Automation Tips / Free-Tool Swaps / GitHub Repos** (Result-First Frame 1 + 3 numbered steps)
  - **10–15% Medical AI & Lab Literacy** (paradox / 3-kaam utility + `SAMPLE REPORT` stamp + disclaimer)
  - **≤5% Aegis Product** (max 1–2/week, earned footnote after real value)
- **7 Repeatable Hindi Formats:** Trending update verdict · Concept in one analogy · Automation tip (3 steps) · Free-tool swap list · GitHub repo of the day · Before/after quality gap · Lab-literacy paradox (`SAMPLE REPORT`).
- **PRIMARY Google Flow Account (`ultra`):** `https://flow.google.com/u/1/` (`<your-google-account>`, **`10,050 Google Flow credits`**, Visible watermarking **`OFF`** — resets Jan 20). PRO `/u/0/` (`<your-google-account>`, `448 cr`, watermark ON) is backup only.
- **Anti-Downgrade Law (Gate 5 v4.3 Enforced):** Static JPEG talking-head fallbacks (`GATE5_STATIC_AVATAR_FORBIDDEN`, `MAD < 2.0`), empty CSS-gradient reels lacking bespoke topic visuals in `05_assets/` (`GATE5_MISSING_TOPIC_VISUALS`), and excessive dead-air pauses between clips (`GATE5_EXCESSIVE_DEAD_AIR_PAUSE`, `lead > 0.65s`, `trail > 0.75s` / `0.85s` final) are **hard-blocked** unless `--allow-preview` is passed for drafts. Always match or beat `Gemini Helium` (live Flow Omni avatars + `lemo-opuscar` animated data charts + bespoke 3D Nano Banana 3 ULTRA art + deep primary-sourced scripts + tight pause-free cuts + optical transitions & SFX)!
- **v6.2 Zero-Pause Trimmer, Optical Transitions, Eyeline-Locked Punch-Ins & Micro-SFX (`trim_and_sfx_studio.py` + `AegisTalkingDuoReel.tsx`):**
  - **Gate 2.9 Auto-Trimmer (`trim_and_sfx_studio.py --run-dir <run_dir>`):** Always runs after Flow Omni clips download (and automatically inside `flow_9x16_reel_engine.py`), backing up untrimmed originals to `clips/raw_untrimmed/`, trimming talking clips cleanly to exact `faster-whisper` word bounds (`lead_pad=0.14s` if `>0.20s`, `trail_pad=0.18s` / `0.32s` final), updating `reel_manifest.json` durations, and synthesizing 4 broadcast-clean `48 kHz` stereo WAV micro-SFX into `assets/sfx/` (`whip_whoosh.wav`, `scene_wipe.wav`, `pop_card.wav`, `sub_hit.wav`).
  - **Manifest Transition/Effect Fields (`ReelClipSpec`):** Supports `transition_in` (`"whip_zoom" | "whip_left" | "whip_up" | "iris_flash"`), `punch_in_at_sec` (strictly `<= 3`/Reel, eyeline-locked `transformOrigin: "50% 40%"`, `1.0 → 1.092×` scale-only per §19 Rule 6!), `world_switches` (`{ at_sec, world }` so `KineticCaptions` & chrome flip cleanly mid-clip from `lab_ivory` → `sentinel_dark` on dark 3D reveals!), and `sfx_cues` (`{ at_sec, sfx, volume }`). `render_composite.py` stages `assets/sfx/*.wav` into `public/active_run/sfx/` automatically!
- **Wise 10,050 Google Flow Credit Budget & Daily 4-Reel Slate (`07:30` · `13:30` · `17:00 DUO` · `19:45 IST` + Tue/Thu/Sat `11:00` Carousel):**
  - **Standard Reel 1 (`07:30 IST`, `0 cr`):** Indian Lab-Report / Medical AI Literacy (`AegisThreeWorldReel` v6.2 with `>= 2` bespoke topic visuals in `05_assets/`).
  - **Tue/Thu/Sat Carousel (`11:00 IST`, `0 cr`):** 5-slide `1080×1350` Carousel (`IG + FB`, auto-scheduled via `scheduled_reel_publisher.py --schedule-carousel`).
  - **Standard Reel 2 (`13:30 IST`, `0 cr`):** Live Trending AI Update / Tool Swap / GitHub Repo (`live_tech_reel_compiler.py --compile-top --slot-ist 13:30` → `AegisThreeWorldReel` v6.2).
  - **Dedicated Daily AI Avatar Talking Duo (`17:00 IST`, `72 cr` raw / `160 cr/day` cap — ALWAYS separate from & in addition to the 3 standard Reels!):** `AegisTalkingDuoReel` (`ACT01` Aniket `8s` Omni `24 cr` → `ACT02` `0-cr` Lemo-Opuscar / Remotion Proof → `ACT03` **Meera, Aegis AI Guide** `8s` Omni `24 cr` → `ACT04` Duo Two-Shot `8s` Omni `24 cr`). Runs via `flow_9x16_reel_engine.py --flow-account ultra --strict-account` (Desktop Chrome `/u/2/` default, auto-scanning `/u/2/`, `/u/1/`, `/u/0/`, `/u/3/`, `/u/4/` for `<your-google-account>`). Auto-approved into `17:00 IST` once Gate 5 v4.3 passes!
  - **Standard Reel 3 (`19:45 IST`, `0 cr`):** Deep AI Concept Analogy / Explainer (`hinglish_script_engine.py --compile-slug ... --slot-ist 19:45` → `AegisThreeWorldReel` v6.2).
- **v6.0 Creator Remotion Components (`remotion-engine/src/components/creator/`):** `StepProgressBar` (`[1][2][3]`), `BeforeAfterSplitCard`, `LiveNumberedStepsCard`, `SimulatedUiProofCard` (`github_repo`, `terminal`, `dm_preview`), `ToggleChecklistCard` (iOS switches), plus optional `@anubhavbuildsai`-style `corner_avatar_src` badge.
- **Audio & Pacing Law (31-Creator Verified):** **`0.00s` audio onset** (zero logo intro!), **`-14.0 LUFS`** master with ducked Flow Music (`0.14`), **`2.8–3.3 WPS`** on 3-World Reels (`<= 19w / 8s` hard cap on Flow Omni speaking acts), pure Devanagari `spoken_text_hi` using Regional Indian Hindi **`voice_87xrikr5t3n2`** (Male) + **`voice_3ww4m8spye0a`** (Female) — `Puck`/`Kore` (`en-US`) permanently banned!
- **Captions & Compliance (Gate 5 v4.1 Enforced):** Short high-breakout captions **`20–115` words** (searchable hook Line 1, source, disclaimer, AI disclosure), **STRICT `3–5` IG hashtags**, `0–3` native FB tags, bonus-only keyword DM (never follow-gating health answers), and **NEVER** `"Dr. Meera"` — always **`Meera, Aegis AI Guide`**.
- **Headless Sidecar Safety & v6.4 Automation Upgrades:**
  - **Dedicated Daily AI Avatar Talking Duo (`17:00 IST`, Pre-Authorized 72–160 cr/day ULTRA):** Always runs **in addition to** the 3 standard `0-cr` Reels (`07:30`, `13:30`, `19:45 IST`). Executes `flow_9x16_reel_engine.py --flow-account ultra --strict-account`, which defaults to Desktop Chrome `/u/2/` and auto-scans `/u/2/`, `/u/1/`, `/u/0/`, `/u/3/`, `/u/4/` for `<your-google-account>` (`10,050` cr pool, reserve floor `1,500` cr). Always run `trim_and_sfx_studio.py --language hi` AND `whisper_sync_qa.py --manifest ... --language hi` before `render_composite.py`. Auto-scheduled into `17:00 IST` once Gate 5 v4.3 passes!
  - **Auto-Scheduled Tue/Thu/Sat Carousels (IG + FB):** `carousel_studio.py` now supports multiplatform publishing (`--publish-bundle ... --platforms instagram,facebook`) with atomic state persistence (`status`, `published_at_ist`, `published`, `errors`) and native Facebook hashtag trimming (`<= 3`). After rendering and visually checking `carousel_qa_strip.jpg`, schedule directly via `scheduled_reel_publisher.py --schedule-carousel <bundle_path> --at <YYYY-MM-DDT11:00:00+05:30>` so the 15-min LaunchAgent publishes Carousels alongside Reels.
  - **Queue Hygiene:** Run `scheduled_reel_publisher.py --prune-stale-planned` daily to remove unrendered past `PLANNED` placeholder rows. Reels pause in `AWAITING_APPROVAL` until reviewed unless explicitly approved.
- **v7.0 Smart Motion & 3D Reel Director (`aegis-motion-3d-director`):**
  - **Procedural Three.js PBR 3D (`0 Flow Credits`):** `@remotion/three` + `MeshPhysicalMaterial` + `RoomEnvironment` PMREM + `ACESFilmicToneMapping` + 3-point lighting via `Aegis3DStage.tsx` & 4 presets in `Aegis3DHeroScenes.tsx` (`neural_pipeline`, `biomarker_helix`, `kinetic_card_wall`, `bar_tower_3d`), rendered with `--gl=angle` (`--gl=swangle` auto-fallback).
  - **Pro Transition Craft & Anti-AI-Slop Law (`ProTransitionCraft.tsx`):** Rotates `log_zoom_whip`, `decay_shake_cut`, `iris_aperture_wipe`, `card_flip_3d`, `shared_accent_morph`, and `focus_rack_pull` with restrained optical sheen (`<= 0.16`), exits-before-entries, non-uniform staggers (`getOrganicStaggerFrames`), and `@remotion/paths` (`AnimatedFlowConnector`, `RestrainedBeatPulseBar`).
  - **Audio Beat-Sync Director (`beat_sync_director.py`):** Pure `numpy` + `scipy.signal` + `ffmpeg` STFT spectral flux beat detector (`beat_grid.json` + `--snap-manifest` ±0.18s + Prompt-Motion pre-render `04_storyboard/beat_table.md`).
  - **Gate 5 `v5.0` Self-Critique QA (`verify_reel_edit_qa.py`):** Adds full-FPS OpenCV single-frame pop detector (`single_frame_pops_ok`), 7-frame cut strips (`qa_transition_strips.jpg`), and `motion_craft_audit` alongside all v4.3 checks & §19 geometry rules.
  - **Registered Remotion `4.0.550` Element Libraries (`remotion.config.ts`):** `remotion.dev/elements`, `remocn.dev`, `snapcn.dev`, `banger-elements.dev`.
  - **Script Writer Agent `v3.0` (`aegis-script-writer`):** Value-First Follow Engine — `1 topic deep OR 1 cohesive stealable stack`, 3 mandatory actionable nuggets (named repo/URL + Indian `₹`/`$` math + non-obvious insider catch), 6-check `--audit-manifest` (`actionable_value_score`), and natural Indian spoken numbers.
  - **Live Interactive UI Cinema Default (`v8.0` — `AegisEditorialCinemaReel`):** Light editorial dot-grid paper (`#f8f9fa`) + persistent `[1][2][3][4]` slot rack + `AnimatedCursor` click-ripple demos (`bill_slash_hook`, `github_repo_live`, `interactive_app_demo`, `benchmark_catch_matrix`, `dark_terminal_flip`, `save_stack_summary`) + dramatic dark-mode terminal polarity flip (`#090d16`) for offline local AI. ZERO irrelevant generic 3D cubes!
  - **Permanent Whisper Caption-Span Guard (`gemini_voice_studio.py`):** Auto-rejects collapsed Whisper spans (`< 65%` coverage of cue duration) and falls back cleanly to proportional weighted timing so no act ever goes caption-blank.
  - **v8.6 — 427-Reel Creator Corpus × Meta TRIBE v2 + Hybrid 3D Anti-Blank Gate (`23 Dec 2026`):**
    - Grounded in [`CREATOR_TRIBE_V2_DECODE.md`]($STUDIO_VOLUME/antigravity%20workspace%20/aniket%20/aegis-reels-studio/research/creator_corpus_2026_12_22/CREATOR_TRIBE_V2_DECODE.md) and `state/tribe_v2_creator_corpus_2026-12-22.json` (`427/427` Whisper transcripts + verified `ffmpeg gt(scene,0.30)` scene cuts + `175/175` A100 `facebook/tribev2` scans covering `20/20` Big Creators & `31/31` Root Outliers, `0` failures).
    - **Google Drive Research Archive:** [Meta TRIBE v2 + 427-Reel Decode (23 Dec 2026)](https://drive.google.com/drive/folders/1oDGCE-5KiLfASs45px9htfcPpccDUA3M) (ID `1oDGCE-5KiLfASs45px9htfcPpccDUA3M`) · [Raw Colab TRIBE v2 & Whisper Outputs](https://drive.google.com/drive/folders/1L9i-kq0LHVpGgYKU-8b9dPAmOrUD1eZr) (ID `1L9i-kq0LHVpGgYKU-8b9dPAmOrUD1eZr`).
    - **Hybrid 3D × Interactive-UI Anti-Blank Gate (`verify_reel_edit_qa.py` v5.2):** Hard-blocks `AegisEditorialCinemaReel` runs missing `>= 2` bespoke image assets in `05_assets/` (`GATE5_MISSING_TOPIC_VISUALS`) or missing `thumbnail.coverBgSrc` (`GATE5_MISSING_COVER_ART`), supports `bg_image_src` dark Ken Burns parallax (`AegisEditorialCinemaReel.tsx` + `aegisTokens.ts` + `render_composite.py`), and enforces 1-to-1 verbatim Whisper-locked caption & beat sync (`±0.05s`).
    - **Auto-Grader (`tribe_neuro_scorer.py v2.0`):** Embedded `CREATOR_CORPUS_BENCHMARKS` (`P50/P75/P90`) + `benchmark-report --report <json>` CLI (`VISUAL_MOTION_BELOW_P50`, `DMN_NEGATIVE`, `HOOK3S_BELOW_P50`, `WPS_BELOW_P25`, `CUTS_BELOW_P50`).
    - **Updated Companion Skills:** `aegis-script-writer v3.6` (`2.9–3.6 WPS`, `40–58s` stack sweet spot, `0.00s` onset, 4 winning hook archetypes, `comment_keyword` `18.4×` comment lift, 1-to-1 verbatim Whisper caption parity) and `aegis-motion-3d-director v8.6` (`3–4` bespoke 3D plates + `coverBgSrc`, `bg_image_src` dark parallax, `3.0–4.5 cuts/10s`, `>= 2` polarity cuts in `0–6s`, speech-locked cuts).

---

## 1. Zero-Waste Credit Architecture & Hard Guardrails (v4.0 — Learned from Dec 17 Post-Mortem)

> [!CAUTION]
> **NEVER WASTE CREDITS ON RECREATIONS AGAIN**: Every single credit leak from v1/v2 is now enforced deterministically in code (`flow_9x16_reel_engine.py` v3.0 + `verify_reel_edit_qa.py` v2.0):
> 1. **ZERO Silent Spoken B-Roll (`PREFLIGHT_SILENT_BROLL`):** Hard-aborts BEFORE submission if any clip with spoken `text` uses `veo_3_1_lite` (which generates silent video). All voiced acts MUST use `omni_1_2_flash` (`24 cr` for 8s, `30 cr` for 10s).
> 2. **Strict Articulation Word Cap (`PREFLIGHT_WORD_OVERFLOW`):** Max **`19 words / 8s`** (`<= 2.38 WPS`) and **`24 words / 10s`** (`<= 2.40 WPS`) — target `2.0–2.3 WPS` so Omni 1.2 Flash NEVER rushes or garbles end-of-clip audio.
> 3. **Pre-Submit Flow Policy & Stutter Linter:** Blocks promo-spam triggers (`code daalo`, `free tokens`, `free try karo`, `join karo`, `link aur code`) inside spoken prompts (display referral links/codes cleanly on Remotion overlays + captions!) and flags Hindi acronym stutter traps (`AI agent`, `ab India`).
> 4. **Persistent Credit Ledger & Hard Per-Reel Ceiling (`state/flow_credit_ledger.json`):** Logs every clip's exact credit spend (`--max-reel-credits 140` default) and aborts runaway retries before draining monthly PRO credits (`1,050 cr/mo` on `<your-google-account>`).
> 5. **Inline Gate 2.5 Raw `faster-whisper` + `volumedetect` Speech Gate:** Runs immediately per clip after download. Catches silent clips (`< -34 dB`), missing/garbled speech (`< 55%` spoken word ratio), or late Act 1 hook onset (`> 1.4s`) and regenerates **only that 1 clip (`24–30 cr`)** instead of recreating an entire Reel (`108+ cr`).
> 6. **Hybrid 78-Credit High-Efficiency Format:** For UI/workflow demos (inspired by `@vaibhavsisinty`), use `2×8s + 1×10s` Omni (`78 cr`) + 1× Remotion animated UI split-screen act (`0 cr`) + Outro (`0 cr`) → stretches `1,050 cr/mo` to **~13 Reels/month** on PRO alone!

| Reel Format | Flow Clips | Visual Engine | Nano Banana 3 Plates | Total Flow Credits | Monthly Yield (`1,050 cr` PRO) |
|---|---|---|---|---|---|
| **Tier A1 — 2.5D Depth-Parallax Nano Banana 3 + Three.js + Gemini 3.8 Flash TTS (`0 Flow cr`)** | `0` | **Nano Banana 3 (`0 cr`) bespoke `2K` 9:16 3D diorama worlds** + **Colab Pro+ L4 `Depth-Anything-V2-Small-hf` (`~6s`) 2.5D depth maps** + **public CC0/ISC SVG assets (`assets/public_library/icons/`: Simple Icons brand logos + Lucide UI icons)** + Three.js GLSL parallax, Radial Iris Punch, Whip-Pan + RGB Chromatic Split, Rack-Focus Blur Pull, 12fps editorial film grain, Hairline glass cards + **`gemini_voice_studio.py` v2.0 (`gemini-3.8-flash-tts` via `v1beta/interactions`, Regional Indian Hindi `hi-IN` Male & Female `voice_...` personas / Aniket's replicated voice clone, pure Devanagari `spoken_text_hi` input — ZERO `en-US` `Puck`/`Kore` voices, ZERO robotic `edge-tts`!)** + **Google Flow Music (`Lyria 4`)** | 3–4 bespoke 3D scenes + 1 non-host cover (`0 cr`) | **`0 cr`** | **UNLIMITED (`30–60` Reels/mo!)** |
| **Tier A2 — Viral 2D/3D Explainer & Character Series (`0 cr`)** | `0` | **`explainer-video`** (`Vox`, `Kurzgesagt`, `Fern`, `3Blue1Brown`, paper collage, 3D parallax) OR **Tobi & Pip Animated Character Series** + optical `xfade` + ASS karaoke + Google Flow Music (`-14 LUFS`, `30–65s`) | 1 cover (`0 cr`) | **`0 cr`** | **UNLIMITED** |
| **Tier A3 — Colab Pro+ A100/H100 GPU Avatars (`0 cr`)** | `0` | Open-source **`Wan-S2V` / `OmniAvatar` / `MuseTalk` / `LongCat-Video-Avatar-1.5` / `LTX-2`** driven by **`gemini_voice_studio.py --say-wav`** (`state/voice_profiles.json` → **Aniket's replicated `voice_...` clone** on `gemini-3.8-flash-tts`, pure Devanagari Hindi — single source of truth shared with ALL Reels & `gemini-4-live` avatars!) + Nano Banana 3 ULTRA plate on Colab Pro+ GPU | 3 plates (`0 cr`) | **`0 cr`** | **UNLIMITED (Colab Pro+)** |
| **Tier B — Hybrid Host + Lemo-Opuscar (`48 cr`)** | `2×8s` Omni Hook+CTA | Lemo-Opuscar 9:16 bespoke visual Acts 2–3 (`20s`, `0 cr`) + Remotion captions | 3 plates (`0 cr`) | **`48 cr`** (cap `72`) | ~21 Host Reels/mo (~2–3/week on `398 cr`) |
| **Tier C — Full 4-Act Omni Flagship (`108 cr`)** | `2×8s + 2×10s` Omni 1.2 Flash | Omni speaking hosts + 3D B-roll + Remotion master | 3 plates (`0 cr`) | **`108 cr`** (cap `140`) | Tentpole launches only (`remaining_credits >= 250`) |

### Mandatory Anti-Duplicate Topic Guard (`topic_dedup_guard.py` — Zero Repeated Reels!)
- Every daily plan, schedule approval, and live Meta upload MUST pass `topic_dedup_guard.py`, which cross-checks **4 live sources** (`live Instagram Graph API`, `live Facebook Page Videos`, `state/content_ledger.json`, and `state/publish_schedule_queue.json`) using exact slug match, primary URL match, named-entity anchor match (`freefall`, `galleri`, `muse`, `bodytwin`, `webgpu`, `titanium`, etc.), and stopword-stripped semantic token overlap (`>= 0.60`).
- Enforced automatically inside `daily_slate_planner.py`, `scheduled_reel_publisher.py` (`--approve`, `--check-due`, and `--cancel`), and `publish_reel_multiplatform.py` (`DUPLICATE_TOPIC_BLOCKED` before any Meta API upload).

```bash
# Reconcile live IG/FB posts into content_ledger.json & audit all queued slots
python3 ~/.gemini/config/plugins/antigravity-workstation/skills/aegis-health-ai-reels-engine/scripts/topic_dedup_guard.py --sync-ledger
python3 ~/.gemini/config/plugins/antigravity-workstation/skills/aegis-health-ai-reels-engine/scripts/topic_dedup_guard.py --audit-queue --refresh-live

# 0A. LIVE Breaking Tech/AI Update & Trending GitHub Radar (v6.0 Creator Cards + optional --as-talking-duo!)
python3 ~/.gemini/config/plugins/antigravity-workstation/skills/aegis-health-ai-reels-engine/scripts/live_tech_reel_compiler.py --date "<YYYY-MM-DD>" --list-candidates
python3 ~/.gemini/config/plugins/antigravity-workstation/skills/aegis-health-ai-reels-engine/scripts/live_tech_reel_compiler.py --date "<YYYY-MM-DD>" --compile-top --slot-ist "13:30"
python3 ~/.gemini/config/plugins/antigravity-workstation/skills/aegis-health-ai-reels-engine/scripts/live_tech_reel_compiler.py --date "<YYYY-MM-DD>" --compile-top --as-talking-duo --slot-ist "07:30"

# 0B. Script Bank (15 Three-World scripts + 6 Daily Talking Avatar Duo scripts!)
python3 ~/.gemini/config/plugins/antigravity-workstation/skills/aegis-health-ai-reels-engine/scripts/hinglish_script_engine.py --audit-bank
python3 ~/.gemini/config/plugins/antigravity-workstation/skills/aegis-health-ai-reels-engine/scripts/hinglish_script_engine.py --compile-duo-slug "<duo_slug>" --date "<YYYY-MM-DD>" --slot-ist "07:30"
python3 ~/.gemini/config/plugins/antigravity-workstation/skills/aegis-health-ai-reels-engine/scripts/hinglish_script_engine.py --compile-slug "<slug>" --date "<YYYY-MM-DD>" --slot-ist "19:45"

# 0C. Export & verify Google Flow Omni prompt pack (0 credits spent)
python3 ~/.gemini/config/plugins/antigravity-workstation/skills/aegis-health-ai-reels-engine/scripts/flow_9x16_reel_engine.py --export-prompt-pack "<run_dir>/reel_manifest.json"

# 1. Synthesize authentic Regional Indian Hindi (`hi-IN`) voices via Gemini 3.8 Flash TTS (`v1beta/interactions`) + pure Devanagari TTS input + faster-whisper alignment
#    Automatically uses `state/voice_profiles.json` (Aniket replicated clone if recorded -> regional hi-IN Male / Female `voice_...` -> Extended Voice Library `hi-in-*`)
python3 ~/.gemini/config/plugins/antigravity-workstation/skills/aegis-health-ai-reels-engine/scripts/gemini_voice_studio.py --run-dir "<run_dir>" --model gemini-3.8-flash-tts

# 2. Generate 3 bespoke 0-cr watermark-free Nano Banana 3 ULTRA 9:16 3D plates (https://flow.google.com/u/1/) from `<run_dir>/05_assets/nb3_prompts.json` -> resize 1080x1920 into `<run_dir>/05_assets/`

# 2.9. Gate 2.9 Zero-Pause Dead-Air Auto-Trimmer & 48kHz Stereo Micro-SFX Studio (idempotent, backs up raw_untrimmed/)
python3 ~/.gemini/config/plugins/antigravity-workstation/skills/aegis-health-ai-reels-engine/scripts/trim_and_sfx_studio.py --run-dir "<run_dir>" --language hi

# 3. Build playable pre-render HTML Storyboard (§10.8) + v7.0 Beat-Sync Director & beat_table.md!
python3 ~/.gemini/config/plugins/antigravity-workstation/skills/aegis-health-ai-reels-engine/scripts/beat_sync_director.py --run-dir "<run_dir>" --snap-manifest
python3 ~/.gemini/config/plugins/antigravity-workstation/skills/aegis-health-ai-reels-engine/scripts/storyboard_builder.py --run-dir "<run_dir>"

# 4A. Flagship LEAN Hybrid 3-World Remotion 4 + curated MIT @remocn + Nano Banana 3 ULTRA 3D Plates (SENTINEL DARK w/ 3D hero art / LAB IVORY editorial contrast / REPORT GLASS w/ warm home bokeh + Sentinel Orb + -14 LUFS Flow Music)
python3 "$STUDIO_VOLUME/antigravity workspace /aniket /aegis-reels-studio/remotion-engine/scripts/render_composite.py" --manifest "<run_dir>/reel_manifest.json"

# 4B. Optional 0-Flow-credit Lemo-Opuscar 2.5D Depth-Parallax Diorama Engine
cd ~/lemo-opuscar && node core/render/video.mjs "<project_dir>" --size 1080x1920 --fps 30 --workers 4 --out "<project_dir>/out/video.mp4"
~/lemo-opuscar/.venv/bin/python ~/.gemini/config/plugins/antigravity-workstation/skills/aegis-health-ai-reels-engine/scripts/tier_a_lemo_master.py --run-dir "<run_dir>"

# 5. Gate 5 v4.0 Self-QA (§19 1fps zone-overlay + brightest-frame contrast >=4.5:1 + punch-in eyeline lock + 0.5s sheet + 10-pt A/V sync + 3-5 hashtag & disclaimer enforcement)
python3 ~/.gemini/config/plugins/antigravity-workstation/skills/aegis-health-ai-reels-engine/scripts/verify_reel_edit_qa.py --run-dir "<run_dir>"

# 6. Stage in AWAITING_APPROVAL (publish_reel_multiplatform.py auto-optimizes >42 MB MP4s to H.264 L4.0 for reliable IG/FB rupload!)
python3 ~/.gemini/config/plugins/antigravity-workstation/skills/aegis-health-ai-reels-engine/scripts/publish_reel_multiplatform.py --manifest "<run_dir>/reel_manifest.json" --mode approval_queue
```
- **Mandatory Approval Gate (§0/§13 — Zero Unreviewed Auto-Publish):** Daily unattended 3:00 PM IST runs stage every Reel in `ready_to_publish/<run_id>/publish_bundle.json` (`AWAITING_APPROVAL`) with its `04_storyboard/index.html` and `qa_frames_0_5s_sheet.jpg` — NEVER auto-approving into `scheduled_reel_publisher.py --approve` until Aniket explicitly approves!
- **Mandatory Regional Indian Hindi (`hi-IN`) Voice & Devanagari Spoken Standard (`gemini_voice_studio.py` v2.0 — US-Accented `Puck`/`Kore` & Robotic `edge-tts` PERMANENTLY BANNED):**
  - **100% Spoken Indian Hindi Mandate:** Every spoken Reel act MUST be natural conversational Indian Hindi — **NEVER** English-only hooks or raw English paragraphs copied from news briefs (`live_tech_reel_compiler.py` translates live updates into conversational Indian Hindi automatically).
  - **Dual-Script Architecture (`spoken_text_hi` vs `text`):** Always send **pure Devanagari Hindi (`देवनागरी`)** in `spoken_text_hi` (with phonetic Devanagari for acronyms/units like `एचबीए-वन-सी`, `सीबीसी`, `एआई`, `सीटी स्कैन`, `फोर-बिट`, `आठ जीबी`) to TTS (`>= 85%` Devanagari alphabetic ratio enforced in Gate 5 QA), while `text` drives crisp on-screen kinetic captions aligned via `faster-whisper` (`language="hi"`).
  - **Regional Male & Female Voices + Official Voice Cloning (`POST /v1beta/voices`):** All Tier A1/A2/Editorial Reels synthesize via **`gemini-3.8-flash-tts`** on `POST /v1beta/interactions` using persistent Regional Indian Hindi (`hi-IN`) Male & Female `voice_...` personas stored in `aegis-reels-studio/state/voice_profiles.json` (fallback: Extended Voice Library `hi-in-podcaster-8` / `hi-in-techagent-5` → Google Cloud TTS `hi-IN-Chirp3-HD-*`). General American `en-US` studio voices (`Puck`, `Kore`, `Zephyr`, `Charon`, `Fenrir`, `Aoede`, etc.) are **strictly forbidden** on Hindi Reels.
  - **Aniket Authentic Voice Replication (`gemini-3.8-flash-tts` Paid Tier 1+ & `gemini-4-live` Paid Tier 3):** Record Aniket's real human sample (`aniket_sample_hi_trimmed.wav`, already clean & saved!) + **7-second English (`en-IN`) consent clip** (`"I am the owner of this voice and I consent to Google using this voice to create a synthetic voice model."` — avoids Google's Hindi `"Google"`/`"गूगल"` consent ASR mismatch!) via `aegis-reels-studio/scripts/record_and_clone_aniket_voice.py --consent-only <file>` (or Google AI Studio `https://aistudio.google.com/generate-speech` + `--set-voice-id voice_...`). `state/voice_profiles.json` (`aniket_replicated_voice_id`) is the **single global source of truth** automatically applied to **ALL Reels (Tier A1/A2/Editorial)**, **ALL Colab GPU Video Avatars (`Wan-S2V`, `OmniAvatar`, `MuseTalk`, `LongCat-Video-Avatar-1.5`, `LTX-2`, `bible-strong-avatar-lab` via `gemini_voice_studio.py --say-wav`)**, and **`gemini-4-live` Live Avatars**. *(Technical note: Google Flow `Omni 1.2 Flash` native video generation produces its own built-in voice and cannot accept Gemini `voice_...` IDs directly — use Colab lip-sync avatars driven by `gemini_voice_studio.py --say-wav` whenever Aniket's exact cloned voice is required on-camera.)*
  - **Google Flow `Omni 1.2 Flash` Speaking Clips:** Dialogue inside quotes MUST be written in Devanagari Hindi (`देवनागरी`) with explicit *"speaks in authentic native Indian Hindi (`hi-IN`) accent, NEVER American/US English accent"* directive.
- **Google Flow Music (`Lyria 4`) Auto-Integration:** Pillar-matched tracks in `assets/music/music_library.json` (`10,515` Plus music credits, `5 cr/track`, separate from Flow video credits) are mixed automatically with voice-ducked sidechain compression into **both** Tier A (`tier_a_lemo_master.py`) and Tier B/C (`render_composite.py`, which auto-disables legacy `aegis-launch-music.wav` to prevent double-music overlap).

---

## 2. Automated Meta TRIBE v2 Neuro-Scoring on Google Colab Pro+ (0 Flow Credits Before Render!)

* **Model & License:** Meta FAIR's trimodal brain-predictive foundation model **TRIBE v2** (`facebook/tribev2`, `arXiv:2605.04326`, `unsloth/Llama-3.2-3B` override, `20,484` `fsaverage5` vertices / 6 HCP-MMP1 networks) on **Google Colab Pro+ GPU** (`colab` MCP server — verified `SUBSCRIPTION_TIER_PRO_PLUS`) strictly for offline non-commercial R&D editorial optimization (`CC-BY-NC-4.0`).
* **TWO-STAGE NEURO LOOP (Saves 100+ Credits/Week!):**
  1. **Stage A — 0-Flow-Credit Pre-Flight Script & Hook A/B (`prepare-preflight-ab`):** Before spending a single Flow credit, write 2–3 candidate hooks/scripts, build `256×456` `12fps` storyboard + local TTS preview MP4s (`0 Flow credits`), execute TRIBE v2 on Colab Pro+ L4/A100 via `colab` MCP (`create_runtime` → `execute_code`), and **lock the highest-BOLD-scoring hook + pacing**!
  2. **Stage B — Post-Render Master Audit (`prepare-bundle` → `ingest-results`):** Score finished Reels on Colab Pro+ and ingest into `daily_runs/<run_id>/tribe_neuro_report.json` (surfaced automatically by Gate 5 `verify_reel_edit_qa.py`).
* **Empirical Neuro-Pacing Rules (Colab A100 Verified):**
  1. Act 1 first spoken word **`<= 0.6s`** (`> 1.2s` warning, `> 1.4s` Gate 2.5 regen).
  2. Winning opening hook (**`+0.0865z` lift**): *Concrete Specificity + Real Outcome/Scale + One Clear Twist/Catch*.
  3. **Act 3 Visual Pattern Interrupt (`t = 18–22s`)**: Kinetic `comparison_split` or UI split-screen card countering the universal `21–25s` attention dip.
  4. **Cognitive Load Sweet Spot (`2.0–2.6 WPS`)**: Zero rushed sentences, zero executive overload.

```bash
# 1. ZERO-FLOW-CREDIT Pre-Flight A/B Staging (2-3 candidate hooks/scripts -> 256x456 TTS proxies)
python3 \
  ~/.gemini/config/plugins/antigravity-workstation/skills/aegis-health-ai-reels-engine/scripts/tribe_neuro_scorer.py \
  prepare-preflight-ab --candidates-json /tmp/hook_candidates.json --out-dir /tmp/tribe_preflight_stage

# 2. Emit standalone Colab Pro+ TRIBE v2 scoring script (run via `colab` MCP execute_code)
python3 \
  ~/.gemini/config/plugins/antigravity-workstation/skills/aegis-health-ai-reels-engine/scripts/tribe_neuro_scorer.py \
  emit-colab-runner --out /tmp/aegis_tribev2_colab_runner.py

# 3. Post-render bundle staging & ingestion
python3 \
  ~/.gemini/config/plugins/antigravity-workstation/skills/aegis-health-ai-reels-engine/scripts/tribe_neuro_scorer.py \
  prepare-bundle <run_id> --out-dir /tmp/tribe_colab_stage
```

---

## 3. Top-6 Indian Creator Viral Playbook & Rising Formats (Verified Dec 2026)

Stored in `config/curriculum_banks.json` (`creator_viral_blueprints_v4`):
* **`@vaibhavsisinty` (2.2M IG):** *3-Second Test* (plainly explain a curiosity gap), *Human Anchor Rule* (real human beside tactile 3D mascot/object kills AI skepticism), 50/50 split-screen live UI proof + Allow/Deny trust beat, 1 crisp Comment-to-DM CTA, warm cozy studio → dark CTA cut.
* **`@thevarunmayya` (1.3M IG · 250.4K avg views):** High-specificity counter-intuitive mechanism hooks (*ASD-STE100 aerospace trick*, *120B offline chip*, *Whoop competitor*) + driving beat. We beat his `20/100` lead-conversion gap with a sharp 1-word Comment CTA + free `aegishealthai.co.in` tool.
* **`@divy.kairoth` (283K–335K IG in ~26 posts):** Extreme quality-over-quantity (~12K followers/post); every Reel delivers 1 immediately usable workflow — zero filler.
* **`@techburner` (4.2M IG):** Conversational zero-corporate Hindi-first Hinglish, playful energy, honest real-world verdicts.
* **`@dhananjay_tech` (702K+ IG, linked to `@techy_marathi` 721.6K):** Hidden settings & practical utility explainers + proven **Hindi → Marathi twin-channel playbook**.
* **`@trakin.ai` (0 → 1M IG in 10 months):** 100% AI-powered execution pipeline on fast breaking AI models guided by human taste & audience strategy.
* **Rising Formats (`virlo.ai` / `tryvolume.app` Dec 2026):** *Show finished result in second 1* (`9–15×`), *ML/AI mechanism explainers* (`+116%..+1,153%`), *Hidden settings on new apps/devices* (`13×`), *Name exact daily Indian annoyance first* (`13×`).
* **BANNED Dying Formats:** Generic "Top 5 AI tools" listicles (`-17.7%`), course roundups (`-34.4%`), outdated VPN workarounds, silent B-roll, stiff press-release tone.

---

## 4. Regional Dominance: Hindi-First Hinglish + Marathi Expansion Playbook

* **Default Primary Channel (`hindi_hi_in` — 100% Spoken Regional Indian Hindi):** Spoken audio MUST be **100% natural conversational Indian Hindi** delivered by native `hi-IN` Regional Male & Female voices (or Aniket's replicated voice clone) fed pure **Devanagari (`देवनागरी`)** `spoken_text_hi` so pronunciation is authentically Indian with **zero American/US English accent** (normal Indian-spoken tech/lab nouns like `ब्लड रिपोर्ट`, `एचबीए-वन-सी`, `एआई`, `लैपटॉप` written phonetically in Devanagari; **zero full-English spoken sentences**). On-screen kinetic captions stay clean, readable Roman Hinglish or Hindi.
* **Future Maharashtra Vertical (`marathi_natural`):** Mirrors `@techy_marathi` (`721.6K` followers, `181K` avg views, `48.7%` eng — 10× lower competition than English). Uses ~75% natural Mumbai/Pune Marathi + 25% English tech terms, reuses `cinematic-marathi-podcast-production` phonetic rules (`<= 17` words/8s, `<= 21` words/10s), clean Devanagari/hybrid cards, and Instagram's 2026 native AI Marathi voice dubbing for cross-publishing top winners.

---

## 5. Gate 0/0b Fact-Checking, Face-Locked Plates (`18` Outfits), Remotion Transitions & Gate 5 QA

1. **Gate 0 + 0b Multi-Engine Fact-Check (`multi_search.py`):** Cross-verify every claim across **Exa (`type="auto"`, `highlights=True`) + Tavily (`advanced`) + Serper + GitHub REST API** (`>= 2` independent primary domains) + **India Telemedicine Practice Guidelines 2020 (cl. 5.4)** disclaimer (`fact_check_report.json` `all_claims_verified == true`).
2. **Nano Banana 3 Image Generation — ALWAYS Use Google AI ULTRA (`https://flow.google.com/u/1/`, `<your-google-account>`, `0 Credits`, ZERO Visible Watermark!):** Both `pro` (`<your-google-account>`, `/u/0/`, holds `398 / 1,050` video credits) and `ultra` (`<your-google-account>`, `/u/1/`, `Visible watermarking: OFF`) are signed into the internal browser. **MANDATORY:** Always open **`https://flow.google.com/u/1/`** (ULTRA) before generating ANY Nano Banana 3 (`0 cr`) image — both face-locked host plates (anchored to the 5 canonical refs, rotating across 18 outfits) AND non-host animated 3D worlds/covers — so outputs have **zero visible Gemini sparkle watermark** without needing post-crop or watermark tools. Always delegate Flow Image generation to the Antigravity **`browser` subagent** (real CDP trusted clicks; never AppleScript `--generate-plates-for-manifest`). Resize cleanly to `1080×1920` and visually inspect before mastering.
   - **Auto-Shutdown Colab Pro+ GPU Rule:** Whenever a Colab Pro+ GPU runtime (`aegis-voice-clone-l4` or A100) is created for Chatterbox Multilingual V3 voice cloning, `Depth-Anything-V2` depth maps, or Meta TRIBE v2 scoring, **ALWAYS call `colab.delete_runtime`** immediately after downloading outputs so idle compute units are never wasted!
3. **STRICT Animated Thumbnail Rule (Zero Host Faces on Pure-Animated Reels!):** For any animated, 2.5D depth-parallax, or 3D explainer Reel where Aniket or Dr. Meera do **NOT** appear on screen (`Tier A1 / A2`), **NEVER** put Aniket or Dr. Meera's faces on `cover_thumbnail_1080x1920.jpg` or `cover_grid_1080x1080.jpg`! Always generate a bespoke `0-cr` Nano Banana 3 3D animated hero cover (zero people/faces/text) and overlay crisp Hairline editorial cover typography (`tier_a_lemo_master.py` enforces this automatically).
4. **Remotion v6.2 Smooth Optical Mastering (`AegisTalkingDuoReel.tsx` / `AegisDailyReel.tsx`):** `8f` optical whip/iris transitions (`whip_zoom`, `whip_left`, `whip_up`, `iris_flash`) with `5f` outgoing momentum push, luminous cyan-white flares, chromatic inset rim glow, `<= 3` §19 Rule 6 eyeline-locked punch-ins (`transformOrigin: "50% 40%"`, `1.0 → 1.092×` scale-only), mid-clip `world_switches` auto-contrast caption flips, spring-animated stat banners & staggered checklists, `48 kHz` stereo micro-SFX (`assets/sfx/`), `1080×1920` Viral Cover + `1080×1080` IG Grid Crop, `-14 LUFS` sidechain-ducked Flow Music master.
5. **Gate 5 v4.3 Pre-Publish Edit, Dead-Air, Audio, Screen-Geometry (§19) & Fact QA (`verify_reel_edit_qa.py` v4.3):** Enforces **Zero-Pause Dead-Air Gate (`dead_air_pauses_ok`, `lead <= 0.65s`, `trail <= 0.75s` / `0.85s` final)**, **Live Motion & Topic Visual Richness (`live_visual_richness_ok`, `MAD >= 2.0`)**, **Per-Act Audio Energy (`>= -30 dB`)**, bans silent spoken `veo_3_1_lite`, checks `ffprobe` (`1080×1920`, `h264 yuv420p bt709`), `-20..-10.5 LUFS`, `blackdetect`, `freezedetect`, `captions_words.json`, `1080×1920` & `1080×1080` thumbnails, `qa_review_grid.jpg`, `qa_frames_0_5s_sheet.jpg`, **§19 Delivery Check (`qa_zone_overlay_1fps.jpg`, `qa_brightest_frame_contrast.jpg` >= `4.5:1`, `zone_check_report.json` rules 1–8 + talking-clip Punch-In eyeline-lock list)**, and TRIBE v2 diagnostics before `publish_reel_multiplatform.py` (which routes native `facebook_caption` to FB and `instagram_caption` to IG!) or `scheduled_reel_publisher.py` can post live.

---

## 6. Hard Screen-Geometry Law (§19 — `1080×1920` 9:16 Enforced in Remotion + Gate 5 v4.0)

Enforced automatically by `.agents/rules/aegis-reel-screen-geometry.md`, `aegis-reels-studio/REEL_SCREEN_GEOMETRY.md`, `remotion-engine/src/theme/aegisTokens.ts` (`SCREEN_GEOMETRY`), `AegisThreeWorldReel.tsx`, `KineticCaptions.tsx`, `storyboard_builder.py`, and `verify_reel_edit_qa.py` (v4.0):
- **Rule 1 (Eyes / Focal Zone):** Lock presenter eyes / primary 3D focal point in **`35–45%` height (`672–864px`), `45–55%` width** (never top `25%` or below `55%`).
- **Rule 2 (Title Hook Pill):** Rounded solid-accent pill in **`7–18%` height (`134–346px`)**, bold white text, **max 5 words**, 1 line, full opacity **first `3.0s` ONLY**, then fades out cleanly. Top **`0–7%` (`0–134px`)** 100% empty.
- **Rule 3 (Caption Zone — Chest Level):** Kinetic karaoke captions strictly inside **`68–78%` height (`1306–1498px`)**, **max 4 words**, **min `54px` font**, bold word-by-word highlight. Never in bottom `18%`.
- **Rule 4 (Safe Zone):** All critical info inside **`x: 8–92%` (`left >= 86px`, clearing `88–100%` right rail `x >= 950px`), `y: 7–82%` (`134–1574px`)**; diagram/checklist cards sit strictly in `19–66%` (`y <= 1272px`) above captions.
- **Rule 5 (Danger Zones Clear):** **Top `0–7%`**, **Bottom `82–100%` (`1574–1920px`)**, and **Right Rail (`88–100%` width × `45–80%` height)** allow ambient visuals only — ZERO text, progress bars, UI, or disclaimers.
- **Rule 6 (Punch-In Eyeline Lock):** Scale-only zooms (`transformOrigin: "50% 40%"`, `ty = 0`), identical eyeline before & after, **max 3 punch-ins per Reel**.
- **Rule 7 (Busy Background Contrast):** Dark `6–8px` stroke + soft shadow OR `>= 60%` dark backing plate (dark ink + `>= 94%` ivory plate on light scenes), auto-verified at **`>= 4.5:1` WCAG contrast** on the **brightest frame** (`qa_brightest_frame_contrast.jpg`).
- **Rule 8 (One Loud Idea + End Disclaimer):** Never stack title hook + big stat + checklist simultaneously; end-card disclaimer sits inside Safe Zone (`y <= 82%`) readable for **`>= 2.0s`**.
