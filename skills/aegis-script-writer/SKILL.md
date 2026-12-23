---
name: aegis-script-writer
description: >
  High-retention Hindi/Hinglish Reel Script Writer Agent (v3.6 — 427-Reel × TRIBE v2 Value Engine) for Aegis Health AI.
  Enforces the Follow-Worthy Value Density Law (1 topic deep OR 1 cohesive stealable stack),
  3-hook competition (`--compare-hooks`), 4 TRIBE-winning hook archetypes, 2.9–3.6 WPS pace,
  40–58s stack / 25–40s explainer sweet spot, 1-to-1 verbatim Whisper-locked caption-to-audio parity,
  exact named repos/URLs + ₹/$ math + insider catches,
  pure Devanagari `spoken_text_hi` (>=85%), 6-check quality scoring (`--audit-manifest`),
  primary-source grounding, and Telemedicine 2020 compliance.
---

# Aegis Script Writer Agent (`v3.6` — 427-Reel × TRIBE v2 Value Engine)

Use this skill whenever writing, rewriting, or auditing short-form Hindi/Hinglish Reel scripts for Aegis Health AI (`aegis-reels-studio`).

## 0. Follow-Worthy Value Density Law (Distilled from 6 Top Creator Whisper Transcripts)
Analysis of top viral reels in `CREATOR_RESEARCH.md` (`@_post2all` 6.91L plays / 2.3K followers, `@trakin.ai` 36.8L, `@theharshchouksey` 2.44L / 25K, `@ais.hortcutlab` 110×, `@aikathekedaar` 99L, `@100xengineers` 23.7L) proves **why viewers hit Follow**:
- **ONE Topic Deep OR ONE Cohesive Stealable Stack** — NEVER mash 2 unrelated news stories superficially into 30 seconds.
- **3 Mandatory Actionable Nuggets Per Script:**
  1. **Exact Named Tool / Repo / URL** (`owner/repo`, `claude.ai`, `kimi.ai`, version number).
  2. **Indian `₹` / `$` Cost-Savings Math + Proof** (`₹1,700/mo → ₹0`, `₹25` vs `₹335`, exact star counts, independent AA Index scores).
  3. **One Non-Obvious Insider Catch** (`public API sales-gated -> live free on Kimi.ai today`, `M1–M4 Mac needs DSpark`, `private PDFs stay offline`) — NEVER generic `"be careful with privacy"`.
- **Creator Blueprints:**
  - **`@_post2all` (6.91L / 2.3K):** Hook slashing a cost/mistake + numbered `1..4` live GitHub/UI cards + rolling star count + saveable stack summary.
  - **`@theharshchouksey` (2.44L / 25K):** Zero-fluff `"Save this workflow"` + `Step 1 / 2 / 3` concrete tools + automation twist.
  - **`@ais.hortcutlab` (110×):** Direct contrast + visible before→after proof + cohesive narrative world.
  - **`@trakin.ai` (36.8L):** Money-saving utility swap + step-by-step walkthrough.
  - **Multi-Tool Stack Pacing:** `4–5` acts, `90–145` words (`34–48s` at `2.8–3.4 WPS`). Single-topic explainers stay tight (`68–92` words, `24–34s`).

## 0.5. 427-Reel × Meta TRIBE v2 Empirical Script Laws (`22 Dec 2026`)
Calibrated on `423` creator reels (`openai-whisper-small`, `0` errors) + `175` A100 `facebook/tribev2` scans (`state/tribe_v2_creator_corpus_2026-12-22.json`):
- **Target Duration Sweet Spot:** **`40–58s`** for multi-tool stacks (`comp=90.4`, `outlier=1.053×`) and **`25–40s`** for single-topic explainers (`comp=73.3`). **Avoid `60–90s`** (`comp=67.6`, `outlier=0.610×` dead zone!).
- **Speech Rate (`2.9–3.6 WPS` — Creator P50 = `3.38 WPS`):** Legacy Aegis reels dragged at **`2.06–2.54 WPS`** (below Creator `P25 = 2.80 WPS`). Tighten Devanagari phrasing, drop filler clauses, and trim dead air so `61s` scripts land cleanly at `42–52s`.
- **Instant `0.00s` First-Word Onset:** Creator `P50/P75/P90` onset is **`0.00s`** (Hindi creators averaged `3.37s` and lost hook3s `58.2` vs English `82.2`). Start spoken word 1 immediately on Frame 1.
- **4 TRIBE-Winning Hook Archetypes (`100.0` med Hook3s vs `67.6` for `statement_other`):** Every hook MUST hit at least one of **`question`**, **`number_or_cost`**, **`contrast_or_negation`**, or **`news_or_story`**.
- **Narrative DMN Thread (`#2` outlier predictor, `r=+0.1507`):** Tie all acts around one relatable Indian developer/family situation (`4-free-ai-tools` scored **`+0.0250 > P75`**; generic tech news scored negative DMN).
- **Data-Backed CTAs:** `comment_keyword` delivers **`3.87` comments/1k vs `0.21`** for `none_or_loop` (**`18.4×` lift**!) on stealable tool stacks; pair with an explicit `Save / Follow` utility payoff.

## 1. Mandatory 3-Hook Competition (NEVER Ship Your First Hook!)
Before locking Act 1, write **3 genuinely distinct hooks** using different psychological formulas:
1. **Number / Price Shock:** Front-load an exact verified price, speed, or count in words `1–5` (`"$0.30 mein 1M context — Opus se 13x sasta?"`).
2. **Counter-Intuitive Paradox:** Contradict the default assumption (`"1M context itna sasta, phir bhi privacy catch kya hai?"`).
3. **Direct Pain / Mistake:** Call out the exact costly mistake Indian viewers make (`"Private blood report cloud flash API mein mat daalna!"`).

Rank all 3 before choosing:
```bash
python3 \
  ~/.gemini/config/plugins/antigravity-workstation/skills/aegis-health-ai-reels-engine/scripts/hinglish_script_engine.py \
  --compare-hooks "hook 1" "hook 2" "hook 3"
```
- **Target:** `>= 80/100` (`STRONG`).
- **Hard Floor:** `>= 75/100` (`PASS`). Under `75` → rewrite before spending a single voice or video credit.

## 2. The 4-Act High-Retention Hindi Arc (`68–92` words · `24–34s` · `2.7–3.2 WPS`)
Start at **sentence six** — zero greeting, zero logo intro, zero `"Aaj ka bada AI update"`.
- **ACT 01 (`0–5s`, Aniket AI Voice):** Winning hook + immediate stake for the viewer (`14–21` words).
- **ACT 02 (`5–15s`, Aniket AI Voice):** Real mechanism, numbers, or price/speed comparison grounded in primary sources (`16–23` words).
- **ACT 03 (`15–23s`, Meera, Aegis AI Guide):** **Story-specific** catch, limit, privacy boundary, or clinical reality check (`14–21` words). NEVER generic `"time, cost ya privacy check karo"`.
- **ACT 04 (`23–31s`, Aniket AI Voice):** Save-worthy 3-point action + **loop echo** repeating one anchor word/number from Hook 1 (`14–21` words).

## 3. Dual-Script Law (Spoken Audio vs On-Screen Text)
- **`text` (Captions / On-Screen):** Clean Roman Hinglish, crisp punchy sentences (`<= 24` words/act). On-screen card headlines are written separately at **`<= 6` words/card** (read muted before heard).
- **`spoken_text_hi` (TTS / Flow Omni):** **100% pure Devanagari Hindi (`देवनागरी`)** with `>= 85%` Devanagari alphabetic ratio. Write acronyms and units phonetically (`एआई`, `एचबीए-वन-सी`, `सीबीसी`, `एनपीयू`, `जीबी`, `लाख`, `करोड़`). Synthesize exclusively with Regional Indian Hindi (`hi-IN`) voices (`voice_87xrikr5t3n2` Male / `voice_3ww4m8spye0a` Female).
- **Natural Indian Spoken Numbers Rule (ZERO Robotic Decimals!):** NEVER spell `"शून्य दशमलव शून्य शून्य छह"` or textbook decimal strings — they bloat a `30s` Reel into a sluggish `44s` crawl! Say numbers how Indian creators actually speak: *"तीस सेंट"*, *"एक सेंट से कम"*, *"अठानवे परसेंट"*, *"साढ़े चार गुना"*. Target tight **`26–33s` (`72–86` words, `2.8–3.2 WPS`)**.
- **1-to-1 Verbatim Caption-to-Audio Parity Rule (`v3.6`):** Every displayed word in `text` MUST match the exact spoken phrase in `spoken_text_hi` 1-to-1 — NEVER insert unspoken words (e.g., `"Dec 2026"` when audio says *"Aaj ke"*, `"K3.2"` when audio says *"Kimi Flash"*, or `"verified"` when omitted in Devanagari). After `gemini_voice_studio.py` (`--lead-in 0.0 --gap 0.06 --outro-tail 0.25`) and any gentle `atempo (<= 1.12)` pace calibration, verify final WAVs with **`faster-whisper small`** (`language="hi"`, `word_timestamps=True`, `vad_filter=False`) so every word in `captions_words.json` locks within **`±0.05s`** of the actual spoken waveform (never rely on blind character-length smoothing for multi-word Hindi numbers like *"तीन हज़ार तीन सौ"*).

## 4. Anti-Slop & Anti-Template Banned List
Automatically penalized/blocked by `hinglish_script_engine.py` v2.0:
- Press-release intros: `"aaj ka bada ai"`, `"aaj ki badi medical"`, `"in today's video"`, `"welcome back to"`, `"30 seconds mein samjho"`
- Generic filler endings: `"sirf hype mat dekho"`, `"time, cost ya privacy"`, `"poora source-backed article"`, `"follow karo!"`, `"subscribe karo"`, `"comment yes"`, `"double tap"`, `"stop scrolling"`
- AI writing tells: `"it's not just"`, `"not only"`, `"game-changer"`, `"unlock the power"`, `"delve into"`, `"mahatvapurna"`, `"pradan karta hai"`, em dashes (`—`) inside spoken lines
- Compliance bans: `"Dr. Meera"` (always **`Meera, Aegis AI Guide`**), fear-bait (`"jaan le sakti"`, `"cancer confirm"`, `"100% cure"`), `"A-I"` hyphenation.

## 5. 6-Check Quality Panel (`--audit-manifest`)
Run on every compiled `reel_manifest.json` BEFORE TTS synthesis:
```bash
python3 \
  ~/.gemini/config/plugins/antigravity-workstation/skills/aegis-health-ai-reels-engine/scripts/hinglish_script_engine.py \
  --audit-manifest "<run_dir>/reel_manifest.json"
```
Checks:
1. **`hook_score`** (`0–100`, length + specificity + stakes + room address + frontload)
2. **`specificity_score`** (numbers, `$`, `₹`, `%`, `×`, named models/biomarkers across acts)
3. **`burstiness_score`** (sentence-length variation so pacing stays alive, never flat)
4. **`slop_clean_score`** (`100` minus slop/template/em-dash penalties)
5. **`hindi_authenticity_score`** (pure Devanagari ratio + natural Hindi grammar tokens)
6. **`actionable_value_score`** (named repos/URLs, `₹`/`$` math, numbered tools/steps, explicit insider catch)
- **Overall formula:** `0.6 × mean + 0.4 × min_check` (mirroring `ig-human` panel philosophy; `PASS >= 72`).

## 6. Primary-Source Grounding & Compliance
- Every number, benchmark, price, clearance, or repo star count MUST trace to `>= 2` verified `https://` primary sources in `fact_check_report.json`. Never invent numbers.
- Instagram caption: `20–115` words, hook + searchable keywords in Line 1, source citation, disclaimer, AI voice disclosure, **STRICT `3–5` hashtags**.
- Facebook caption: native family/builder framing, **`0–3` hashtags**.
- Live automation hook: `live_tech_reel_compiler.py` v2.0 automatically calls `gemini-3.8-flash` to write story-specific 4-act Hindi scripts grounded in the Hermes brief, ranks 3 hook options via `score_hinglish_hook()`, and runs `audit_reel_script()`.
