---
name: aegis-blog-autopublisher
description: Research, Gate-0/Gate-1 audit, generate, and deploy source-audited Medical AI, AI & Tech, AI Concepts, India Health, and Daily Briefs to https://blog.aegishealthai.co.in (Cloudflare Workers + Static Assets).
---

# Aegis Health AI Blog & News Auto-Publisher (`blog.aegishealthai.co.in`) — v2.0

Use this skill whenever the user wants to research and publish a new public article, AI concept explainer, FDA/medical AI update, India digital health piece, or Daily Brief on **`https://blog.aegishealthai.co.in`**.

## Architecture & Invariants
- **Worker Root:** `$STUDIO_VOLUME/antigravity workspace /aniket /Aegis-health-ai-/workers/aegishealthai-blog`
- **Zero-Dependency Static Builder:** `scripts/build-blog.mjs` (Node 22 ESM, outputs `dist/`, strips exFAT `._*` AppleDouble files)
- **Content Sources:**
  - Deep-dive articles: `workers/aegishealthai-blog/content/posts/<slug>.json`
  - Daily Briefs: `workers/aegishealthai-blog/content/briefs/<YYYY-MM-DD>.json`
- **Unified Category Labels (must match identically across nav, filters, cards, breadcrumbs, category pages & footer; NEVER change URLs):**
  - `medical-ai` → **Medical AI**
  - `ai-tech` → **AI & Tech**
  - `ai-explained` → **AI Concepts**
  - `india-healthtech` → **India Health**
  - `daily-brief` → **Daily Briefs**
- **Dual-Theme & Contrast Discipline (P0 Invariant):** Solid `#050B1F` dark default + solid `#F6F8FC` light toggle, zero radial gradients or decorative shapes behind text columns, WCAG AA+ (≥ 4.5:1) contrast on all badges/breadcrumbs/text, non-overlapping top reading progress ribbon (no fixed bottom overlay pill covering body text), single-row mobile header at 390px.
- **Daily Hermes Automation (`v2.0`):** Runs automatically every day at ~14:40 IST via Step 5c of Hermes Cron Job `13314251cc19` (`~/.hermes/scripts/sync_brief_to_blog.py`), generating up to **2 standalone 4-section deep-dives/day** (1 Medical/India Health + 1 AI & Tech) strictly isolated to each story's own ledger citations, plus bespoke `16:9` news visuals via **Google AI ULTRA (`/u/1/`, `<your-google-account>`) Flow `Nano Banana 3` (`0` Flow credits, `0` GCP credits, Watermark OFF)** primary with headless `$0`-GCP Cloudflare Workers AI `@cf/black-forest-labs/flux-1-schnell` fallback (paid Vertex AI `gemini-2.5-flash-image` is disabled by default; opt-in only via `--allow-vertex-fallback` / `--provider vertex` with `--max-vertex-images 2`).

## Mandatory Gate 0 & Gate 1 Editorial Rules
Every post and brief MUST pass `validateBlogPost()` / `validateDailyBrief()` before `build-blog.mjs` succeeds:
1. **≥ 2 Cited `https://` Sources & Primary/Secondary Honesty:** Every ledger entry is labeled **Primary** (regulator, government, journal/preprint, official release, repository) or **Secondary** (news, trade press, aggregator). Direct headline claims require ≥ 1 Primary source; secondary-only stories must use `"Reported: ..."` attribution.
2. **Zero Absolute Process Claims:** Forbidden in copy/meta/templates: `"zero hallucination"`, `"never publishes"`, `"100% private"`, `"100% grounded"`, `"100% ledger"`, `"100% verified"`, `"every claim grounded"`. Use `"3-layer source audit"` and link `/about#corrections`.
3. **Claim-to-Ledger Pre-Publish Gate:** Every factual claim in `keyTakeaways`, `hinglishTldr`, and `faqs` MUST cite a valid `[1..N]` entry in that post's own ledger. Never mix unrelated stories from a brief's executive summary into a single-topic post.
4. **Event Date vs. Publish Date:** When an event (such as an FDA approval) happened on an earlier date than `publishedAt`, set `"eventDate": "YYYY-MM-DD"` and include the event date in the headline/excerpt. Name specific drugs/models explicitly in titles (never alter existing slugs!).
5. **India Telemedicine Practice Guidelines 2020 (cl. 5.4):** Every `medical-ai` and `india-healthtech` post MUST set `"medicalDisclaimerRequired": true` and stay strictly educational and non-diagnostic. Never weaken disclaimer banners or `/about` editorial policy.
6. **Never commit secrets or run `git commit --no-verify`.**

## Quick CLI Commands

### 1. Rebuild & Validate All Posts + Briefs (Gate 0 + Gate 1)
```bash
$STUDIO_VOLUME/node/bin/node \
  "$STUDIO_VOLUME/antigravity workspace /aniket /Aegis-health-ai-/workers/aegishealthai-blog/scripts/build-blog.mjs"
```

### 2. Sync Any Hermes Daily Brief Manually (Dry-Run or Live)
```bash
python3 \
  ~/.hermes/scripts/sync_brief_to_blog.py --date 2026-12-18 --dry-run
```

### 3. Validate All Committed Posts, Briefs & Built `dist/` (Gate 0 + Gate 1)
```bash
python3 \
  ~/.gemini/config/plugins/antigravity-workstation/skills/aegis-blog-autopublisher/scripts/publish_blog_post.py \
  --validate-all
```

### 4. Validate, Publish & Deploy a Drafted Article JSON
```bash
python3 \
  ~/.gemini/config/plugins/antigravity-workstation/skills/aegis-blog-autopublisher/scripts/publish_blog_post.py \
  --from-json /path/to/new-article.json \
  --deploy
```

## Separate Visual Research & Nano Banana 3 Automation (`aegis-blog-visual-nb3`)
The **2:30 PM IST** Hermes publish generates **0-credit Google AI ULTRA (`/u/1/`) Flow Nano Banana 3** covers (headless `$0`-GCP Cloudflare FLUX.1-schnell fallback, zero paid Vertex AI spend) so editions ship on time. A separate daily Antigravity scheduled automation (**`Aegis Blog Visual Research & Nano Banana 3 Studio`**, `aegis-blog-visual-nb3`, **3:15 PM IST**) upgrades covers with deep source-document research and adds inline Nano Banana 3 editorial visual reconstructions (`0` GCP credits) grounded in each article's actual cited primary sources:

- **Helper Script:** `~/.gemini/config/plugins/antigravity-workstation/skills/aegis-blog-autopublisher/scripts/blog_visual_research_nb3.py`
- **Idempotent Ledger:** `workers/aegishealthai-blog/state/visual_upgrade_ledger.json`
- **Research Dossiers:** `workers/aegishealthai-blog/state/visual_research/<id>.json`
- **Workflow:**
  1. `--list-pending --limit 3` picks the newest un-upgraded posts/briefs.
  2. `--inspect-sources <id> --kind <post|brief>` fetches cited `https://` URLs (`og:image`, `twitter:image`, `<figure>/<figcaption>`, non-icon `<img>`, headings); supplement blocked or sparse sources with `search_web`.
  3. Generate accurate, watermark-free `16:9` artwork via the built-in **`image-generator` subagent (Nano Banana 3)** — **at most 2 concurrent calls** (never fan out 6 at once!). On `HTTP 503 UNAVAILABLE`, wait 20s and retry once sequentially; if still unavailable, immediately fall back to `$0`-GCP Cloudflare FLUX via `generate_news_images.py --post-slug <slug> --provider cf --force` (which auto-refreshes Wrangler's OAuth token via `wrangler whoami`) and record `"status": "cf_flux_fallback"` so the next run retries Nano Banana 3. Zero Flow credits, zero baked text/logos/unconsented faces, and zero hotlinking or copying of copyrighted third-party press images.
  4. Visually inspect every generated image with `read_file` before installing; regenerate once on any artifact, text bleed, or inaccuracy.
  5. Install `1200×675` WebP/JPG assets via `--install-cover`, `--install-brief`, or `--install-document-visual` (writes `assets/figures/<slug>-doc.webp` + `post.documentVisual` with an honest caption such as `"Editorial visual reconstruction inspired by cited source documentation [1]."`), then record completion with `--mark-upgraded`.
  6. Rebuild (`build-blog.mjs`), validate (`publish_blog_post.py --validate-all`), deploy via cached Wrangler, scan secrets with `ggshield`, and push to `origin/main` (`[skip ci]`).

### Optional `post.documentVisual` Schema (`build-blog.mjs`)
`build-blog.mjs` renders `post.documentVisual` inside the article body (after Section 2, or Section 1 if single-section), validates its text fields under Gate 0/1 (no banned claims, valid `[N]` citations), and skips rendering safely if the referenced file is absent:
```json
"documentVisual": {
  "image": "/assets/figures/<slug>-doc.webp",
  "kicker": "SOURCE-DOCUMENT VISUAL RECONSTRUCTION",
  "title": "Concise descriptive figure title",
  "alt": "Accessible description of the editorial visual reconstruction",
  "caption": "Editorial visual reconstruction inspired by cited source documentation [1].",
  "sourceIndex": 1
}
```

### 5. Blog Visual Research Helper Quick Commands
```bash
# Find newest pending posts/briefs
python3 \
  ~/.gemini/config/plugins/antigravity-workstation/skills/aegis-blog-autopublisher/scripts/blog_visual_research_nb3.py \
  --list-pending --limit 4

# Inspect cited source documents for visual metadata
python3 \
  ~/.gemini/config/plugins/antigravity-workstation/skills/aegis-blog-autopublisher/scripts/blog_visual_research_nb3.py \
  --inspect-sources <slug> --kind post

# Install upgraded cover & inline visual reconstruction
python3 \
  ~/.gemini/config/plugins/antigravity-workstation/skills/aegis-blog-autopublisher/scripts/blog_visual_research_nb3.py \
  --install-cover <slug> --src /path/to/nb3-cover.png
python3 \
  ~/.gemini/config/plugins/antigravity-workstation/skills/aegis-blog-autopublisher/scripts/blog_visual_research_nb3.py \
  --install-document-visual <slug> --src /path/to/nb3-doc.png \
  --kicker "SOURCE-DOCUMENT VISUAL RECONSTRUCTION" \
  --title "Figure Title" \
  --caption "Editorial visual reconstruction inspired by cited source documentation [1]." \
  --source-index 1
```
