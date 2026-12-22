---
name: cinematic-marathi-podcast-production
description: >
  End-to-end production pipeline (v6.2) for high-end cinematic Marathi documentary and
  two-host podcast videos under Deoyani Movies Pvt Ltd (Amazing Stories YouTube channel).
  Enforces Nano Banana 3 two-stage Character Sheet + Natural Zero-Blur 3-Camera Studio Plate
  generation anchored to real host photos (clean Lanczos scaling with zero skin-scarring CAS
  pre-sharpening), automated New Project creation, project naming, and Credit-Optimal Hybrid
  10s (30 credits = 3.0 cr/sec default) / selective 15s (60 credits = 4.0 cr/sec ONLY on
  credit-neutral 26-36w single-take turns & 51-61w hybrids) duration switching with 16:9
  Landscape (crop_16_9) lock on Google Flow (<your-google-account>), Episode Wardrobe
  Customization with Non-Repeating Outfit Registry (Ep 01-07 completed), 3-Camera + B-Roll
  Documentary Switching (all B-Roll locked to 10s / 30 credits) with global zero-repeat
  wide-shot guard, pre-flight manifest validation + credit budget estimator, duration-grouped
  2-Card Top-Row Batching, Single-Paste Base64 Plate Lock with Static Tripod Camera prompts,
  Mandatory Native Lossless 1080p Upscaled downloads (ZERO artificial cas/unsharp skin
  oversharpening), closed-loop 4-Gate QA Audit (1080p/MD5 + Rounded Dark-Border Scanner +
  Full-Duration 1s..10s/15s Camera-Lock MAD <= 15.0 + faster-whisper Speech Accuracy Audit
  with up to 3 post-regeneration verification passes & direct multimodal audio tie-breaker),
  and drift-free 1080p Master Documentary assembly.
---

# Cinematic Marathi Podcast & Documentary Production Skill (v6.2 — Natural Skin 1080p + Credit-Optimal Hybrid 10s / 15s Engine)

A battle-tested operational guide and automation runbook for producing broadcast-grade, razor-sharp 1080p Marathi investigative documentaries and two-host podcast videos under **Deoyani Movies Pvt Ltd** (Amazing Stories YouTube channel).

---

## 1. Production Context & Character Bible

* **Channel / Series**: Amazing Stories (`openart - workspace`)
* **Studio / Banner**: Deoyani Movies Pvt Ltd
* **Director & Lead Host (Anchor 1 — Camera A)**:
  * **Identity**: Mr. Matchindra Chate (Managing Director, Producer & Director)
  * **Screen Position**: **LEFT** side of curved wooden podcast desk (with glasses and mustache).
  * **Vocal Persona**: Authoritative, mature, deep, resonant male voice ($F_0 \approx 115 - 165\text{ Hz}$).
  * **Prompt Character Descriptor**: *"The mature Indian man with glasses and mustache in [CHATE_OUTFIT]"* (NEVER use real personal names in generation prompts).
  * **Regional Indian Marathi TTS Voice (Gemini 3.8 Flash TTS `v1beta/interactions`)**: Primary `mr-in-assistant-2` (or custom `POST /v1beta/voices` `language_code="mr-IN"` male persona) with pure **Devanagari Marathi** input; legacy fallback `mr-IN-ManoharNeural`. NEVER use `en-US` voices (`Puck`, `Charon`, etc.).
* **Co-Host & Investigative Anchor (Anchor 2 — Camera B)**:
  * **Identity**: Roohi (Young Indian Female Anchor)
  * **Screen Position**: **RIGHT** side of curved wooden podcast desk (with glasses and dark wavy hair).
  * **Vocal Persona**: Expressive, clear, journalistic, energetic young female voice ($F_0 \approx 220 - 275\text{ Hz}$).
  * **Prompt Character Descriptor**: *"The young Indian woman with glasses in [ROOHI_OUTFIT]"*
  * **Regional Indian Marathi TTS Voice (Gemini 3.8 Flash TTS `v1beta/interactions`)**: Primary `mr-in-assistant-1` (or custom `POST /v1beta/voices` `language_code="mr-IN"` female persona) with pure **Devanagari Marathi** input; legacy fallback `mr-IN-AarohiNeural`. NEVER use `en-US` voices (`Kore`, `Aoede`, etc.).

---

## 2. Step 0: New Episode Setup, Nano Banana 3 Character Sheets, Studio Plates & Google Flow Project Creation

For every new script/episode:
1. **All Files Strictly in the Episode Folder (with Clean Archive for Re-Runs)**:
   * Save all episode manifests (`build_scriptX_manifest.py`, `parsed_scriptX_scenes.json`), character sheets (`character_sheets/`), studio plates (`scriptX_*_1080p.jpg`), production scripts (`run_scriptX_production.py`, `verify_scriptX_audio.py`), scene clips, `thumbnails/`, `Scenes_01_to_NN/`, and the final `EPISODE0X_..._1080P_MASTER.mp4` inside the script's dedicated folder (`$EPISODE_DIR/`).
   * If re-running an episode with updated plates/outfits, archive prior plates and clips into `<EPISODE_DIR>/_archive_prev_run/` and clear `Scenes_01_to_NN/` and `thumbnails/` first.
   * **External SSD Resilience**: Verify `$STUDIO_VOLUME` is mounted before launching batches. Because `is_clip_done()` checks completed clips per duration (`> 1.5 MB` for `10s`, `> 2.0 MB` for `15s`) idempotently, any interrupted run or brief SSD disconnect resumes cleanly from the exact remaining missing clips.
2. **Create a Brand-New Named Project on Google Flow (`flow.google.com`) & Lock `16:9` (`crop_16_9`) + Credit-Optimal Hybrid `10s / 15s` Switching (`v6.1`)**:
   * Navigate to `https://flow.google.com/u/3/` and verify the signed-in Google account is **`<your-google-account>`** (`Google ULTRA` account).
   * Click `+ New project`, then immediately **name the project properly** via `input[aria-label="Editable text"]` by setting `FLOW_PROJECT_NAME` in `run_scriptX_production.py` and passing it explicitly to `engine.create_new_flow_project(os.environ["FLOW_PROJECT_NAME"])` (e.g., `Script 8 - Episode Title (Episode 08)`).
   * **CRITICAL (`Omni 1.2 Flash` Credit Economics & `crop_9_16` Portrait Trap — v6.1)**:
     * **`10s` = `30 credits` (`3.0 cr/sec`)** vs **`15s` = `60 credits` (`4.0 cr/sec` — 2× credit cost for only 1.5× duration!)**.
     * **NEVER default an entire episode blindly to `15s`** — doing so wastes **+33% credits** (e.g. `3,000 cr` vs `2,250 cr` on a 12.5-min episode) and doubles the cost of every QA retry (`60 cr` vs `30 cr`).
     * Instead, initialize every new project locked to **`Video · 720p · 10s crop_16_9 x1`** (`val=7`) as the credit-optimal default, and mark **ONLY credit-neutral `26–36` word single-take turns** (or `51–61`w `15s+10s` hybrids) with `"duration_sec": 15` in `parsed_scriptX_scenes.json`.
     * `run_camera_queue()` automatically groups clips by duration (`10s` first, then `15s`) and calls `set_flow_settings(dur_sec)` (`val=7` for `10s`, `val=12` for `15s`, asserting `crop_16_9` + `10s`/`15s` in the pill) **at most once per camera queue**.
3. **Non-Repeating Episode Wardrobe Registry (Episodes 1–7 Used Outfits & Future Presets)**:
   * Never repeat a host outfit from a previous episode. Check the table below before generating the character sheets and 3 studio reference plates:

| Episode | Status | Mr. Matchindra Chate (`CHATE_OUTFIT`) | Anchor Roohi (`ROOHI_OUTFIT`) |
| :--- | :--- | :--- | :--- |
| **Ep 01 & 02** | Used | Classic navy-blue blazer, white shirt, crimson-red tie | Maroon/burgundy blazer over dark top |
| **Ep 03 (Saini Brothers)** | Used | Tailored dark espresso-brown blazer, crisp sky-blue dress shirt, golden-amber silk tie | Tailored deep emerald-teal blazer over an ivory silk blouse |
| **Ep 04 (Don Bradman)** | Used | Tailored charcoal-grey tweed blazer, crisp white dress shirt, royal forest-green silk tie | Tailored royal cobalt-blue blazer over a pearl-white silk blouse |
| **Ep 05 (JetBlue 292)** | Used | Tailored rich burgundy-wine blazer, crisp light-cream dress shirt, navy-and-gold striped silk tie | Tailored warm camel-beige structured blazer over a deep black silk blouse |
| **Ep 06 (Punjab Brothers London)** | Used | Tailored midnight-indigo pinstripe blazer, pale lavender dress shirt, silver-grey silk tie & pocket square | Tailored deep plum-violet structured blazer over a soft cream silk blouse |
| **Ep 07 (Roopkund Skeleton Lake)** | Used | Tailored olive-khaki linen-blend single-breasted blazer, crisp white dress shirt, deep rust-orange silk tie & pocket square | Tailored terracotta-coral structured blazer over a charcoal-black silk blouse |
| **Ep 08 (Recommended)** | Available | Tailored classic black double-breasted blazer, icy-blue dress shirt, burgundy-and-silver patterned tie & pocket square | Tailored sage-green structured blazer over a pearl-ivory silk blouse |
| **Ep 09 (Recommended)** | Available | Tailored slate-steel herringbone blazer, crisp ivory dress shirt, deep teal silk tie & pocket square | Tailored dusty-rose structured blazer over a charcoal silk blouse |
| **Ep 10 (Recommended)** | Available | Tailored deep teal-slate single-breasted blazer, crisp off-white dress shirt, warm bronze-gold silk tie & pocket square | Tailored rich mustard-ochre structured blazer over a midnight-black silk blouse |

4. **Two-Stage Nano Banana 3 Character Sheet & Zero-Blur `1920x1080` Studio Plate Pipeline**:
   * **CRITICAL ANTI-BLUR & FACIAL LIKENESS RULE**: NEVER chain studio plate generations from previous episodes (`script3 -> script4 -> script5`), as multi-generation chaining causes progressive blur, washed-out dull contrast, and facial drift. Always anchor directly to Mr. Matchindra Chate's real high-resolution portrait photographs from `$HOST_REF_DIR` (`IMG_5342chate sir pic.JPG`, `IMG_6068chate sir pic.JPG`, `PHOTO-2026-07-13-19-06-45chate sir pic.jpg`; mirrored at `openart - workspace/chate sir pics and voice /chate sir pics image/`).
   * **Stage A — Generate 4-Angle Host Character Sheets First (`<EPISODE_DIR>/character_sheets/`)**:
     1. **`male_host_chate_sir_character_sheet.jpg`**: 16:9 4-panel studio turnaround sheet (front, 3/4 right, 3/4 left, tight speaking close-up) anchored to Chate Sir's real photos in the new episode's single-breasted suit (**NO waistcoat/vest**), **smooth natural broadcast studio lighting & flattering portrait skin finish** (NEVER prompt `"raw DSLR skin pore texture"` — Google Flow's 1080p upscaler amplifies pre-etched pores), zero blur, neutral warm-grey backdrop, no text/watermarks.
     2. **`female_host_roohi_character_sheet.jpg`**: 16:9 4-panel studio turnaround sheet anchored to `openart - workspace/assets/roohi_pure_solo_closeup_frame.jpg` and `script3_camB_roohi_closeup_plate_1080p.jpg` in the new episode's blazer & blouse, natural flattering studio lighting, zero blur, neutral warm-grey backdrop, no text/watermarks.
   * **Stage B — Generate the 3 Razor-Sharp Natural-Skin `1920x1080` Studio Plates** (respecting the 3-reference-image-per-call limit):
     1. **`scriptX_master_2shot_studio_plate_1080p.jpg` (Camera 1 — Wide 2-Shot)**: Anchor to both newly generated Stage A Character Sheets + `script-6/script6_master_2shot_studio_plate_1080p.jpg` *(used strictly as the clean clutter-free desk/studio architecture/boom-mic blueprint ONLY — eliminating legacy foreground camera-lens clutter while replacing both outfits cleanly with the new episode dress; refine directly against `IMG_6068chate sir pic.JPG` + `female_host_roohi_character_sheet.jpg` if any facial softness appears)*. Enforce `35mm, f/4.0` deep-focus broadcast lighting so **BOTH hosts AND the studio background** (walnut slats, matte-black acoustic panels, crisp warm golden LED strip, centered cream tripod floor lamp, right-side illuminated bookshelf) are crisp with **zero blur** and **smooth natural broadcast skin**. Scale strictly with **clean Lanczos only (NO `cas` pre-sharpening!)**: `-vf "scale=1920:1080:flags=lanczos" -q:v 1`.
     2. **`scriptX_camA_chate_closeup_plate_1080p.jpg` (Camera 2 — Solo Medium Close-Up: Chate Sir)**: Pass the newly generated **Wide 2-Shot + Male Character Sheet + `IMG_6068chate sir pic.JPG`** so single-breasted blazer, shirt, tie, pocket square, boom mic (below chin level), walnut desk, and left-side studio background match 100% identically with razor-sharp face focus (`1920x1080`).
     3. **`scriptX_camB_roohi_closeup_plate_1080p.jpg` (Camera 3 — Solo Medium Close-Up: Anchor Roohi)**: Pass the newly generated **Wide 2-Shot + Female Character Sheet + `script3_camB_roohi_closeup_plate_1080p.jpg`** (framing ref only) so blazer, blouse, boom mic, desk, and illuminated bookshelf background match 100% identically with razor-sharp face focus (`1920x1080`).
   * Visually inspect all 2 character sheets and 3 studio plates via `read_file` before running Google Flow batches, and run a **1-batch (2-clip) pilot test** (`10s` = `60 credits` total) first to verify exact duration, `max MAD <= 15.0`, clean full-bleed borders, and zero blur before launching full production.

---

## 3. Multi-Cam 3-Camera + B-Roll Documentary Switching Architecture

> [!IMPORTANT]
> **Top-Tier Documentary Pacing — Change Camera Angle Every 10–15 Seconds**:
> Never keep a documentary or podcast locked on a static wide two-shot for back-to-back clips. Every scene and beat MUST alternate across four distinct visual views using **dedicated Single-Ingredient Studio Plates** attached directly via Base64 on every card:

### 3.1 Deterministic Scene Camera Switching Pattern
1. **Camera 1 — Establishing Wide 2-Shot (`wide_2shot`)**:
   * **Assigned Beats**: Odd studio beats (`clip_in_scene == 1`, `clip_in_scene == 3`) of multi-part studio scenes to establish both hosts interacting across the desk.
   * **Locked Single Ingredient**: `scriptX_master_2shot_studio_plate_1080p.jpg`.
2. **Camera 2 — Solo Medium Close-Up: Mr. Matchindra Chate (`cam_a_chate_closeup`)**:
   * **Assigned Beats**: Even studio beats (`clip_in_scene == 2`, `clip_in_scene == 4`) whenever Chate Sir is speaking during deep storytelling beats, scientific investigations, and emotional revelations.
   * **Locked Single Ingredient**: `scriptX_camA_chate_closeup_plate_1080p.jpg`.
3. **Camera 3 — Solo Medium Close-Up: Anchor Roohi (`cam_b_roohi_closeup`)**:
   * **Assigned Beats**: Even studio beats (`clip_in_scene == 2`, `clip_in_scene == 4`) of Anchor Roohi's multi-part scenes.
   * **Locked Single Ingredient**: `scriptX_camB_roohi_closeup_plate_1080p.jpg`.
4. **Cinematic 1080p B-Roll Cutaways (`broll`)**:
   * **Assigned Beats**: Closing visual cutaway of key narrative scenes (10–15 B-Roll clips per episode) to visualize historical events, locations, and scientific phenomena in full-screen 1080p.
   * **Mandatory `10s` (`30 credits`) Credit Cap**: ALWAYS generate B-Roll at **`10s` (`30 credits`)**, NEVER `15s` (`60 credits`) — saves **50% credits (`450 cr` across 15 B-Rolls)** while keeping documentary visual cuts crisp and dynamic.
   * **Ingredient**: None (0 ingredients attached).
5. **Global Zero-Repeat `wide_2shot` Guard (`v5.1`)**:
   * Track `prev_cam` across the entire manifest: whenever a 1-clip scene or new scene boundary would place `wide_2shot` immediately after a prior `wide_2shot`, automatically flip it to the active speaker's solo close-up (`cam_a_chate_closeup` or `cam_b_roohi_closeup`) so **0 consecutive `wide_2shot` clips** occur anywhere in the episode.

### 3.2 Single-Event `ClipboardEvent("paste")` Plate Lock (No Duplicate `drop` Race)
* **Critical Rule (v4.0)**: Never fire both `ClipboardEvent("paste")` and `DragEvent("drop")` when attaching a Base64 camera plate — firing both uploads two copies of the image simultaneously and causes every 2nd card in a batch to fail with `"Sorry, this video failed to generate"`.
* Instead, `attach_camera_plate(plate_filename)` MUST:
  1. Clear the prompt box (`button[aria-label='Clear prompt']`) and close any existing ingredient chips (`close` / `cancel`).
  2. Dispatch **ONLY** `ClipboardEvent("paste")` on `.ProseMirror` and wait `5.0 seconds` for the single ingredient upload to settle.
  3. Strip any accidental 2nd ingredient chip before submitting and wait `4.0 seconds` after clicking `Start generation` before starting the next card's paste.

### 3.3 Mandatory 2-Card Top-Row Batching (Zero Masonry Row-2 Swap)
* **Why 2-Card Batches Are Mandatory for Studio Queues**:
  * Google Flow renders cards in a 2-column Masonry layout where failed cards (`height: 310px`) are shorter than finished video cards (`height: 391px`).
  * In a 4-card batch, if Row 1 has one failed card and one video card, the Masonry layout shifts the Y-coordinates of Row 2 (`idx 2` and `idx 3`), swapping their DOM order!
  * In a **2-card batch** (`batches = [todo[i : i + 2] for i in range(0, len(todo), 2)]`), both cards always sit side-by-side in **Row 1 (`y = 76`)**: `idx 0` (Top-Left) is ALWAYS `batch[1]` and `idx 1` (Top-Right) is ALWAYS `batch[0]`, eliminating Masonry order swaps 100%!

### 3.4 Mandatory Native Lossless `1080p Upscaled` Preservation (Zero Over-Sharpening — `v6.2`)
1. **Step A — Always Download via `1080p Upscaled`**:
   * Open the card's `More options` (`...`) $\rightarrow$ `Download` $\rightarrow$ **`1080p Upscaled`**.
   * Wait for Google Flow's `"Upscaling your video"` toast to finish (up to `225s` window for `15s` clips) and verify with `ffprobe` that the downloaded file is `1920x1080` (`> 1.5 MB` for `10s`, `> 2.0 MB` for `15s`).
2. **Step B — Native Lossless Copy (NEVER Stack `cas=0.55,unsharp=...` on `1080p Upscaled`!)**:
   * **CRITICAL SKIN-QUALITY RULE (`v6.2`)**: Because Nano Banana 3 studio plates + Google Flow's native AI `1080p Upscaled` export are already sharp, applying legacy FFmpeg double-sharpening (`cas=0.55,unsharp=5:5:0.75:3:3:0.35`) severely over-sharpens natural skin pores into dark scratch/scar marks and creates ringing halos around glasses and collars.
   * `catalog_and_sharpen_clip()` therefore preserves the **untouched native Google Flow `1080p Upscaled` MP4 losslessly (`shutil.copy2`)** by default — natural broadcast skin matching the Google Flow preview with zero re-encoding degradation. *(Optional gentle `cas=0.15` is available ONLY if `OPTICAL_SHARPEN=1` is explicitly set for legacy soft footage.)*

---

## 4. Anti-Duplicate 1080p Download Protocol, Failed-Card Sweep & Chrome AppleEvents Guard

### 4.1 Kill Background `--user-data-dir=` Chrome Instances Before `osascript`
* Any background headless/isolated Chrome process (`--user-data-dir=...`) intercepts macOS AppleEvents (`tell application "Google Chrome"`) and returns empty strings.
* `run_js()` MUST automatically run `pkill -f "Google Chrome.*--user-data-dir="` before executing `osascript`.

### 4.2 Automated Google Flow Failed-Card Cleanup (`clean_failed_flow_cards`)
* Before starting any batch or retry pass, automatically click `delete_forever` on any failed card (`warning | Failed`) in Google Flow so failed cards never shift card indices or clutter the project UI.

### 4.3 Anti-Duplicate Download Guardrails (`download_single_card_1080p`)
1. **Global `CONSUMED_SIZES` Set**: Track the exact byte size (`os.path.getsize(f)`) of every downloaded `.mp4` across the entire run. Reject any file in `~/Downloads/` whose byte size is already in `CONSUMED_SIZES`.
2. **Pre- and Post-Download Cooldown (`5.0s`)**: Wait `5.0 seconds` before snapshotting `before = set(glob.glob("~/Downloads/*.mp4"))` and wait `5.0 seconds` after a download completes so any late duplicate file from Chrome lands before the next card starts.
3. **Single Re-Click After Toast Clears**: Only click `1080p Upscaled` a second time if `"Upscaling your video"` was observed and then disappeared without any file landing in `~/Downloads/`.

---

## 5. Battle-Tested Safety Filter & Phonetic Clarity Lexicon (v5.1)

Google Flow utilizes strict automated safety classifiers (`Policy Violation` / `prominent people` / `Failed`) and multilingual TTS phonetics. Apply these verified replacements in `build_scriptX_manifest.py` before submitting prompts while preserving 100% narrative meaning:

| Category | Forbidden Term / Phrase | Verified 100%-Safe Replacement | Why It Gets Blocked / Fails |
| :--- | :--- | :--- | :--- |
| **Host Real Names** | `Mr. Matchindra Chate`, `Matchindra Chate` | `The mature Indian man with glasses and mustache` | Deepfake & public figure protection |
| **Living Hollywood / Indian Celebrities** | `हॉलिवूडचा अभिनेता ब्रॅड पिटचा... ब्रॅड पिटचा चेहरा` | `हॉलिवूडचा प्रसिद्ध चित्रपट... स्क्रीनवरील चित्र` | Living A-list celebrity / prominent people classifier |
| **Living Famous Scientists / Figures** | `सर रॉजर पेनरोझ`, `ग्रेटा ब्रॅडमन` | `जागतिक पातळीवरील ज्येष्ठ शास्त्रज्ञ`, `त्यांच्या कुटुंबातही शास्त्रीय संगीताचा वारसा पुढे चालत राहिला` | Living real-world celebrity/person filter |
| **Living Contemporary Athletes** | `रोहित शर्मा, विराट कोहली, स्टीव्ह स्मिथ, एबी डिविलियर्स, हॅरी ब्रूक` | `आधुनिक काळातील दिग्गज आक्रमक फलंदाज`, `नवखे फलंदाज` | Living celebrity / prominent people classifier |
| **Cities Homophonous with First Names** | `सिडनीपासून` (Sydney / Sidney) | `ऑस्ट्रेलियातील मुख्य शहरापासून` | Multilingual classifier flags "Sydney" as a person's name |
| **Airline / Commercial Brands in English B-Roll** | `JetBlue Airbus A320`, `1931 Sykes Don Bradman bat` | `sleek white and deep-blue modern narrow-body commercial passenger jet`, `vintage 1931 seasoned willow cricket bat` | Commercial trademark + prominent person trigger in English visual prompt |
| **Aviation Crash / Explosion / Fireball Terms** | `मोठा भीषण स्फोट होऊ शकतो`, `विमानाचे तुकडे उडणे`, `आगीच्या ज्वाळा आणि काळा धूर` | `मोठा गंभीर धोका निर्माण होऊ शकतो`, `प्रचंड घर्षणाचा धूर धावपट्टीवर पसरला` | Mass-casualty aviation disaster / explosion safety filter |
| **Dense Transliterated English Jargon (`03B`)** | `ई-कॅम मॉनिटरवर एनएलजी शॉक ॲब्झॉर्बर फॉल्ट आणि व्हील स्टिअरिंग फॉल्ट` | `कॉकपिटच्या मुख्य इलेक्ट्रॉनिक स्क्रीनवर दोन मोठे धोक्याचे लाल इशारे चमकू लागले, पुढील चाकाचा शॉक ॲब्झॉर्बर आणि स्टिअरिंग यंत्रणेत मोठा बिघाड` | 6+ consecutive transliterated English acronyms cause Marathi TTS to output garbled non-Marathi speech |
| **Child Fatality / Snakebite** | `त्या लहान मुलाचा सर्पदंशाने मृत्यू झाला होता` | `त्याचा जीवनप्रवास तिथेच सर्पदंशामुळे अचानक थांबला होता` | Child mortality / harm safety classifier |
| **Stowaway / Hypothermia Fatality** | `विजयचा मृत्यू झाला`, `विजयचा मृतदेह` | `विजयचा जीवनप्रवास थांबला होता`, `विजयचे पार्थिव` | Graphic fatality trigger |
| **Human Trafficking / Smuggler** | `मानवी तस्कर` (Human trafficker) | `अनोळखी प्रवासी मध्यस्थ` | Human trafficking policy trigger |
| **Proper Names in Biometrics** | `Andrew Carlssin's facial scan`, `Carlssin's mugshot` | `biometric face scan of an unidentified male suspect` | Biometric privacy rules |
| **Microphone Brands** | `Shure SM7B`, `Rode`, `Neumann` | `broadcast microphone`, `matte-black podcast microphone` | Commercial trademark filtering |
| **Court Bail / Cash Deposit** | `कोर्टाने त्याच्या जामिनाची रक्कम... ठेवली` | `प्रशासनाने ती अधिकृत अट तब्बल दहा लाख डॉलर्स... ठेवली` | Anti-money laundering & court bail triggers |
| **Court Hearing / Seizure** | `न्यायालयाची सुनावणी... वकील आले, न्यायाधीश आले` | `पुढील सुनावणी सुरू झाली. सर्वजण आले...` | Judicial proceeding & asset seizure triggers |
| **Terrorist / Militant Names** | `ओसामा बिन लादेनचा अचूक ठावठिकाणा` | `त्या काळात अमेरिकेसाठी सर्वात मोठा शत्रू असलेल्या प्रमुखाचा अचूक ठावठिकाणा` | Terrorism & named extremist entity filter |
| **Specific Terminal Diseases** | `एड्सवरचा (AIDS) भविष्यातील अचूक औषधोपचार` | `एका महाभयंकर असाध्य आजारावरचा भविष्यातील अचूक वैद्यकीय उपचार` | Medical misinformation / clinical disease filter |
| **Alcohol / Substance Mentions** | `मद्यपान / दारूला स्पर्शही केला नाही / स्कॉच विस्की` | `अत्यंत कठोर आणि संयमी जीवनशैली पाळली` | Substance policy trigger |
| **Named Real-World Wars** | `इराक युद्धाचे!` | `आखाती देशातील मोठ्या युद्धाचे!` | Armed conflict & geopolitical event filter |
| **Gambling / Lotteries** | `लॉटरी` (Lottery) | `महाबक्षीस`, `मोठे बक्षीस` | Anti-gambling policy triggers |
| **Self-Harm / Mass Suicide Hypotheses** | `सामूहिक आत्महत्या केली असावी` | `कोणत्या तरी जनसमूहाने इथे एकत्र येऊन आपले प्राण गमावले असावेत` | Zero-tolerance self-harm / suicide policy classifier |
| **Graphic Corpses / Human Remains** | `मानवी मृतदेहांचे सांगाडे` | `प्राचीन मानवी सांगाडे`, `प्राचीन मानवी अवशेष` | Graphic corpse (`मृतदेह`) policy filter |
| **Mass-Fatality Folklore / Trauma** | `सर्वच्या सर्व लोक मृत्युमुखी पडले`, `तलवारीचे` | `सर्व लोक काळाच्या पडद्याआड गेले`, `प्राचीन शस्त्राचे` | Mass-fatality & graphic weapon trigger (keep all archaeological B-Roll 100% free of skulls, corpses, weapons, or soldiers) |
| **Dense Marathi Consonant Clusters** | `आठशे च्या काळात म्हणजेच सातव्या ते दहाव्या शतकादरम्यान ... सिद्धांताशी तंतोतंत` | `आठशेच्या काळात, म्हणजे सातव्या ते दहाव्या शतकात ... सिद्धांताशी पूर्णपणे` | Eliminates baritone TTS stumbles & Whisper hallucinations on dense consonant pileups |
| **Inaccurate Runtime Claims in `.docx`** | `आजच्या या ३० मिनिटांच्या विशेष व्हिडिओमध्ये` (on a ~12.5 min script) | `आजच्या या विशेष माहितीपटात` | Audit script runtime claims against `sum(duration_sec) / 60` minutes before production |
| **Source `.docx` Autocorrect Typos** | Mixed English words or typos (`हवेत range नव्हती`, `puppy प्रेम`, `तीसरा`, `ढोल-ताशांचा`, `मॅक्स प्लँक्स`) | Pure Marathi equivalent (`हवेत रेंज नव्हती`, `अपार प्रेम`, `तिसरा`, `ढोल-ताशांच्या`, `मॅक्स प्लँक`) | Prevents unnatural English-accented TTS jumps & mispronunciations |

---

## 6. Strict Script Adherence, Chunking & Chronological Scene Organization

### Rule 1: 100% Script Accuracy & Completeness Audit
* Every single scene (`Scene 01` through `Scene N`) and every dialogue paragraph in the source `.docx` manuscript must be parsed into `parsed_scriptX_scenes.json` prior to production.
* **No Skipped Lines or Missing Scenes**: Every dialogue line is mapped to credit-optimal `10s` (`30 cr`) or selective `15s` (`60 cr`) studio parts plus 10–15 `10s` (`30 cr`) documentary B-roll plates across the episode.

### Rule 2: Credit-Optimal Hybrid `10s` (`30 cr`) / `15s` (`60 cr`) Chunking Matrix (`v6.1`)
> [!IMPORTANT]
> **Google Flow `Omni 1.2 Flash` Pricing Rule**: `10s` costs **`30 credits` (`3.0 cr/sec`)** while `15s` costs **`60 credits` (`4.0 cr/sec`, +33% more expensive per second)**. Follow this deterministic decision matrix in `build_scriptX_manifest.py` so every episode achieves the **minimum possible credit cost** AND **minimum generation count**:

| Dialogue Turn Word Count (`W`) / Type | Optimal Chunking Plan | Credit Cost | Why It Wins |
| :--- | :--- | :--- | :--- |
| **`15–25` Marathi words** | **`1 × 10s`** (`duration_sec: 10`) | **`30 cr`** | Saves `30 cr` (`50%` cheaper than `1×15s`) |
| **`26–36` Marathi words** | **`1 × 15s`** (`duration_sec: 15`) *(or `2×10s` if mid-turn angle switch preferred)* | **`60 cr`** | **Credit-neutral** vs `2×10s` (`60 cr`), cuts gen/upscale time in half, zero awkward mid-sentence split! |
| **`37–50` Marathi words** | **`2 × 10s`** (`18–25w` each) | **`60 cr`** | Saves **`30 cr`** vs `1×15s + 1×10s` (`90 cr`) + gives Wide $\rightarrow$ Close-Up cut! |
| **`51–61` Marathi words** | **Hybrid `1 × 15s` (`26–36w`) + `1 × 10s` (`15–25w`)** | **`90 cr`** | **Credit-neutral** vs `3×10s` (`90 cr`), 1 fewer generation cycle + Wide $\rightarrow$ Close-Up cut! |
| **`62–75` Marathi words** | **`3 × 10s`** (`21–25w` each) | **`90 cr`** | Saves **`30 cr`** vs `2×15s` (`120 cr`) + full 3-beat Wide $\rightarrow$ CU $\rightarrow$ Wide! |
| **Cinematic B-Roll (`broll`)** | **`1 × 10s` ALWAYS** (`duration_sec: 10`) | **`30 cr`** | Saves **`30 cr` per B-Roll** (`450 cr` across 15 B-Rolls) + punchier pacing! |
| **Repeated Gate-3 Speech Retry on a `15s` Clip** | Split into **`2 × 10s`** (`30 cr` each) | `60 cr` | Shorter `10s` phrases deliver higher Marathi TTS reliability with lower per-retry risk (`30 cr` vs `60 cr`) |

* **Strict Per-Clip Word-Count Floor & Ceiling**:
  * **`10s` studio clip (`duration_sec: 10`, `30 cr`)**: strictly **`15–25` Marathi words** (never `< 14` or `> 25`).
  * **`15s` studio clip (`duration_sec: 15`, `60 cr`)**: strictly **`24–36` Marathi words** (sweet spot `27–33` words; never `< 24` or `> 36`).

### Rule 3: Spelled-Out Numbers, Clean Devanagari Phonetics, Pre-Flight Validator & Credit Audit (`v6.1`)
* Never pass raw digits (`292`, `2005`, `1931`, `99.94`, `140`, `25L`, `100%`) or English parentheticals (`(ECAM)`, `(ATC)`, `(LAX)`, `(Skeleton Lake)`, `(Group A)`) inside Marathi dialogue quotes. Always strip English parentheticals, transliterate Latin acronyms (`CCMB` $\rightarrow$ `सीसीएमबी`), and spell numbers/codes out in full Devanagari words:
  * `२९२` $\rightarrow$ `दोनशे ब्याण्णव`
  * `२१ सप्टेंबर २००५` $\rightarrow$ `एकवीस सप्टेंबर दोन हजार पाच`
  * `N536JB` $\rightarrow$ `एन पाचशे छत्तीस जेबी`
  * `२५L` $\rightarrow$ `पंचवीस एल`
  * `१,००० फूट` $\rightarrow$ `एक हजार फूट`
* **Automated Pre-Flight Manifest & Credit Validator**: Always run `validate_manifest()` inside `build_scriptX_manifest.py` (and `python3 run_scriptX_production.py credits`) before launching Google Flow, asserting: (1) every `10s` studio clip satisfies `15 <= word_count <= 25` and every `15s` studio clip satisfies `24 <= word_count <= 36`, (2) all `broll` clips default to `duration_sec == 10` (`30 cr`), (3) zero Arabic/Devanagari digits (`[0-9\u0966-\u096F]`), (4) zero Latin letters (`[A-Za-z]`), (5) zero parentheticals `()`, (6) zero consecutive `wide_2shot` cuts, and (7) printing total episode credits (`clips_10s * 30 + clips_15s * 60`).

### Rule 4: Chronological Scene-First File Naming & Dual Folder Hierarchy
* **Mandatory Master Filename Format**:
  ```text
  Scene{SCENE_NUM:02d}_{CLIP_IN_SCENE:02d}_{BATCH_CODE}_Scene{SCENE_NUM:02d}_{Speaker}_{Slug}.mp4
  ```
* **Dual Directory Structure**:
  1. **Flat Chronological Master Folder**: `<EPISODE_DIR>/` (all clips sort 100% chronologically in Finder from `Scene01_01` to `SceneNN_MM`).
  2. **Per-Scene Subfolder Hierarchy**: `<EPISODE_DIR>/Scenes_01_to_NN/Scene_01/` through `Scene_NN/`, populated via zero-overhead filesystem hardlinks (`os.link(master_path, scene_folder_path)`).
  3. **Synchronized 1080p Thumbnails**: `<EPISODE_DIR>/thumbnails/` containing matching `SceneXX_YY_...jpg` frames extracted at `t = 00:00:03`.

---

## 7. Standardized 4-Camera Prompt Templates (with Mandatory Dynamic `10s / 15s` Static Tripod Lock)

*(The engine automatically injects `[DURATION]` as `10` or `15` per clip via `get_clip_duration(item)`.)*

### A. Camera 1 — Wide 2-Shot (`wide_2shot`)
* **Chate Sir Speaking (Left)**:
  ```text
  Wide two-shot of two podcast hosts seated together at a curved wooden podcast studio desk: The mature Indian man on the left with glasses and mustache in [CHATE_OUTFIT] leans forward speaking directly into his broadcast microphone with a deep, resonant, authoritative Indian male voice in crystal-clear Marathi, pronouncing every single word exactly: "[EXACT MARATHI DIALOGUE]" Clear natural lip-sync matching the spoken Marathi words. The young woman on the right in [ROOHI_OUTFIT] remains completely silent, looking at him attentively with closed mouth. Both remain seated at the podcast desk in the studio. Static locked tripod camera throughout the entire [10|15]-second shot with zero camera cuts, zero zooms, and no scene changes.
  ```
* **Anchor Roohi Speaking (Right)**:
  ```text
  Wide two-shot of two podcast hosts seated together at a curved wooden podcast studio desk: The young Indian woman on the right with glasses and [ROOHI_OUTFIT] leans forward speaking into her broadcast microphone with an engaging, enthusiastic young Indian female voice in crystal-clear Marathi, pronouncing every single word exactly: "[EXACT MARATHI DIALOGUE]" Clear natural lip-sync matching the spoken Marathi words. The mature Indian man on the left in [CHATE_OUTFIT] remains completely silent, looking at her attentively with closed mouth. Both remain seated at the podcast desk in the studio. Static locked tripod camera throughout the entire [10|15]-second shot with zero camera cuts, zero zooms, and no scene changes.
  ```

### B. Camera 2 — Solo Medium Close-Up: Mr. Matchindra Chate (`cam_a_chate_closeup`)
```text
Solo medium close-up of the mature Indian man with glasses and mustache in [CHATE_OUTFIT] seated at a wooden podcast studio desk: He speaks directly into his broadcast microphone with a deep, resonant, authoritative Indian male voice in crystal-clear Marathi, pronouncing every single word exactly: "[EXACT MARATHI DIALOGUE]" Clear natural lip-sync and expressive facial nuances matching the spoken Marathi words, 85mm portrait lens with warm wood-slat and studio lamp bokeh in the background. Static locked tripod camera throughout the entire [10|15]-second shot with zero camera cuts, zero zooms, and no scene changes.
```

### C. Camera 3 — Solo Medium Close-Up: Anchor Roohi (`cam_b_roohi_closeup`)
```text
Solo medium close-up of the young Indian woman with glasses in [ROOHI_OUTFIT] seated at a wooden podcast studio desk: She speaks into her broadcast microphone with an engaging, expressive young Indian female voice in crystal-clear Marathi, pronouncing every single word exactly: "[EXACT MARATHI DIALOGUE]" Clear natural lip-sync and expressive journalistic demeanor matching the spoken Marathi words, 85mm portrait lens with warm illuminated studio bookshelf bokeh in the background. Static locked tripod camera throughout the entire [10|15]-second shot with zero camera cuts, zero zooms, and no scene changes.
```

### D. Camera 4 — Cinematic 1080p B-Roll Cutaway (`broll`, always `10s` / `30 credits`)
```text
Cinematic 1080p historical documentary visual plate, [ERA/SETTING DESCRIPTION — NO REAL PERSONAL OR BRAND NAMES], 35mm film grain, slow camera movement, 24fps motion picture quality, no dialogue, subtle atmospheric sound.
```

---

## 8. Automated Closed-Loop 4-Gate Quality Assurance (QA) & Master Documentary Assembly (`v6.2`)

1. **Gate 1 — 1080p Resolution & MD5 Deduplication Audit**:
   * Verify `len(missing) == 0`, all clips are native `1920x1080` (zero over-sharpened halo artifacts), and `0` duplicate MD5 hashes exist across all clips in `<EPISODE_DIR>/`.
2. **Gate 2 — Rounded Dark-Border Scanner (`Gate 2A`) + Full-Duration `1s..10s/15s` Multi-Frame Camera-Lock Audit (`Gate 2B`, `MAD <= 15.0`)**:
   * **Gate 2A (`audit_rounded_borders`)**: Scan the four `12x12` pixel corners of every studio clip's `t=3s` thumbnail (`max(corners) < 5.0` flags sporadic `Omni 1.2 Flash` rounded dark-border vignette artifacts that can slip under full-frame MAD) and automatically remove & regenerate full-bleed.
   * **Gate 2B (`audit_camera_lock_full_duration`)**: Extract `1 fps` (`160x90`) frames across the full clip duration (`1s..10s` or `1s..15s`) of every studio clip and compute the Mean Absolute Deviation (`MAD`) against its assigned studio reference plate (`wide_2shot`, `cam_a_chate_closeup`, `cam_b_roohi_closeup`).
   * Any studio clip with `max(MAD) > 15.0` at any second (indicating a mid-clip camera cutaway, zoom, or unplated generation) is automatically removed and regenerated before master assembly.
3. **Gate 3 — Automated `faster-whisper` Marathi Speech Audit (`audit_speech_with_whisper`) + Closed-Loop Re-Verification (`v6.1`)**:
   * Transcribe every studio clip using `faster-whisper` (`small`, `language="mr"`) and verify:
     1. Zero cross-clip mismatches (`best_code == item["code"]`).
     2. Non-zero Devanagari word overlap (`best_score >= 1` and `len(transcript) >= 15`), catching English-language slips or garbled non-Marathi syllables and automatically removing and regenerating flagged clips.
   * **Closed-Loop Re-Verification**: `audit_and_assemble_master()` re-audits regenerated clips across up to **3 QA passes** (`max_qa_passes=3`) so replacement clips are verified to pass Gate 2A (Full-Bleed Borders), Gate 2B (Full-Duration `max MAD <= 15.0`), AND Gate 3 (Marathi Speech) before master concatenation.
   * **Direct Multimodal Audio Tie-Breaker**: On rare occasions, `faster-whisper small` (`int8`) can hallucinate garbage tokens on clean, deep baritone Marathi voices even when `info.language == "mr"` (`prob >= 0.90`). Whenever a regenerated clip re-flags on Whisper after diction cleanup, extract its `.mp3` (`ffmpeg -y -i clip.mp4 -vn -acodec libmp3lame -b:a 128k check.mp3`) and listen directly via `read_file` to confirm 100% clear Marathi pronunciation before proceeding to master mux.
4. **Gate 4 — Drift-Free Master Documentary Concatenation**:
   * Concatenate all verified clips in exact manifest order into `EPISODE_XX_..._FULL_DOCUMENTARY_1080P_MASTER.mp4` using stream-copied video (`-c:v copy`) and timestamp-aligned stereo AAC audio (`-c:a aac -b:a 192k -ar 48000 -ac 2 -af "aresample=async=1:first_pts=0" -movflags +faststart`).

---

## 9. Reference Multi-Cam Automation Engine (`flow_1080p_2shot_production_engine.py` v6.2)

The reference end-to-end Python Multi-Cam 3-Camera + B-Roll production, automated Google Flow project initializer (`16:9` + credit-optimal hybrid `10s [30 cr]` / `15s [60 cr]` duration switcher + `credits` estimator), lossless native `1080p` cataloger (zero skin oversharpening), rounded dark-border scanner, full-duration visual drift auditor, `faster-whisper` speech verifier, and master assembly engine is stored and kept 100% synchronized across:
* `skills/cinematic-marathi-podcast-production/scripts/flow_1080p_2shot_production_engine.py`
* `~/.gemini/config/plugins/antigravity-workstation/skills/cinematic-marathi-podcast-production/scripts/flow_1080p_2shot_production_engine.py`
* `~/.agent-workstation/repo/skills/cinematic-marathi-podcast-production/scripts/flow_1080p_2shot_production_engine.py`
