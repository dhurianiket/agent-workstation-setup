---
name: indian-litigation-redteam-forensics
description: >-
  Zero-hallucination Indian litigation research, adversarial red-teaming (opposing counsel simulation),
  primary-record OCR verification, Python witness-affidavit diffing, Excel/digital evidence forensics
  under BSA 2023 Section 63(4), and live precedent auditing for arbitrations and commercial IP suits.
---

# Indian Litigation Red-Team Forensics Skill

This skill enforces strict primary-source verification, adversarial red-teaming, Python digital forensics, and live Indian statutory/precedent checking before any legal memo, cross-examination brief, or evidentiary docket is finalized.

---

## Phase 1 — Primary-Source Lockdown ("Never Summarize a Summary")

1. **Full OCR & Direct Extraction First:**
   - Never rely on secondary notes, cover emails, or prior chat summaries. Extract text directly from scanned PDFs, Deeds, Pleadings, Witness Affidavits, Cross-Examination Minutes, Notices, and Excel trackers.
   - On macOS, compile and run Apple Vision `VNRecognizeTextRequest` (`.accurate` recognition level) over rendered PDF pages or inspect native text with `pymupdf`.
2. **Mandatory Citation Anchor Rule:**
   - Every factual assertion, contractual quotation, or admission MUST cite `[Exhibit / Document Name, Date, Page No., Para / Clause / Q.No.]`.
   - Record missing pages, torn/cropped edges, stamps, or handwritten corrections verbatim (never smooth over record defects).
3. **Explicit Uncertainty Tagging:**
   - If a bare-Act subsection, paragraph number of a reporter, or uninspected physical annexure has not been directly opened and read in the current session, mark it explicitly as `[UNVERIFIED — CHECK BARE ACT / REPORTER]` before delivery, or verify it live via `search_web` in Phase 4 before removing the tag.

---

## Phase 2 — Python Forensic Audit of Opponent & Claimant Records

Run deterministic Python checks against every document and digital file:

1. **Substituted Witness Affidavit Copy-Paste & Slip Detection (`difflib` + `regex`):**
   - When an opponent substitutes a witness (`RW-1` -> `RW-2`), extract text from both affidavits and measure exact word-level similarity using `difflib.SequenceMatcher(None, words_w1, words_w2).ratio()`.
   - Scan both affidavits for:
     - Verification slips (e.g., claiming opponent-maintained paragraphs are based on *"records maintained by the Claimant"*);
     - Contradictory internal titles, post-dated/pre-dated notary stamps, and inconsistent delay excuses;
     - Impossible device-origin averments (e.g., claiming the adversary's Gmail was *"sent from the official device of the Respondent's Advocates"*);
     - Swapped exhibit dates/descriptions and misspelled party email addresses.
2. **Spreadsheet & Platform Tracker Verification (`openpyxl`):**
   - Never trust summary claims (`"462 rows"`, `"approx. 1.5 Cr."`). Sum every column mathematically by category (`Platform`, `Account`, `Video Type`, `Print`, `Views`), separate own-channel vs. third-party entries, and cross-link release-group acronyms (`TMB`, `WEB-DL`) against other rows (e.g., matching torrent upload tags to Telegram channels).
3. **Electronic Evidence & Cryptographic Hash Verification (`hashlib`, `Pillow`):**
   - Verify byte counts, native pixel dimensions, `EXIF DateTimeOriginal` sequences, `SHA-256`, and `MD5` hashes across primary captures (`.HEIC`, `.eml`) and convenience copies (`.jpg`, `.pdf`).
   - Check media math directly from statutory censor/delivery records: e.g., `35 mm` cinema rate (`16 frames/ft` = `90 ft/min` = `27.432 m/min` at `24 fps`) vs. `25 fps` PAL telecine speed-up (`duration_pal = duration_24fps * 24 / 25`, ~4.17% faster / 4% shorter runtime).
4. **System-UI Clues Inside Screenshots:**
   - Inspect exported WhatsApp `.txt` headers, screenshot banners (e.g., `"Return calls with the Windows app"` -> proves desktop linked client rather than original mobile phone), and Gmail `"Fwd:"` chains (identifying whose account printed the exhibit vs. whose Section 63 affidavit was filed).

---

## Phase 3 — 3-Role Adversarial Red-Team Simulation

Before writing recommendations, simulate all three courtroom perspectives:

1. **Role A — Opposing Senior Counsel (Adversarial Attack):**
   - Hunt inside *our own* contracts for hidden broad/exclusion clauses (e.g., general exploitation clauses, third-party signal/piracy disclaimers, condition-precedent termination clauses).
   - Hunt inside *our own* pleadings and cross-examination for: unpleaded heads of claim, damaging admissions (`"terms were recorded correctly"`), counter-takedown actions, limitation gaps, acquiescence exhibits, and defective Section 63(4) BSA affidavits (`blank device fields`, `wrong section numbers`, `wrong exhibit dates`).
   - Attack damages methodology under Section 73/74 Contract Act (*Kailash Nath Associates v. DDA*).
2. **Role B — Neutral Tribunal / Judge:**
   - Score each vulnerability `CRITICAL`, `HIGH`, or `MEDIUM` against the actual Framed Issues and procedural stage (pre-cross vs. post-cross vs. final arguments).
   - Separate what fails strict statutory admissibility under BSA 2023 vs. what enters through opposing party's own exhibits/admissions.
3. **Role C — Claimant Senior Counsel (Rebuttal & Pivot):**
   - Draft textual contractual reconciliations (reconciling general boilerplate with specific network/purpose clauses).
   - Build a **3-Tier Monetary Recovery Waterfall**:
     - Tier 1: Statutory Account of Profits / Disgorgement (`Copyright Act s. 55(1)`) backed by Section 17/19 Disclosure Application + Adverse Inference (`BSA s. 109` & `s. 119(1) illus.(g)`).
     - Tier 2: Compensatory Damages & Notional/Reasonable Royalty grounded in opponent's own verified metrics (e.g., struck view counts, Section 60 groundless threats).
     - Tier 3: Aggravated / Exemplary Damages (*Hindustan Unilever*, *Koninlijke Philips v. Amazestore*).

---

## Phase 4 — Adverse & Current Precedent Audit (Indian Courts)

1. **Mandatory Adverse-Authority Search:**
   - Search live (`search_web`) for the **latest adverse Supreme Court and High Court rulings** (especially Bombay HC Commercial IP Division and Delhi HC IPD decisions up to the hearing year) that opposing counsel will cite against you (e.g., *Rupali P. Shah v. Adani Wilmer Ltd.*, `2025:BHC-OS:8516` on technology-neutral assignments and non-retroactivity of the 2012 Copyright Act Section 18(1) second proviso).
   - Prepare exact paragraph-by-paragraph distinctions (*contra* broad `"any and every means whatsoever"` vs. purpose-restricted `"for cable/telco/LAN networks"`).
2. **Old-Code -> New-Code Statutory Mapping Check (Post-July 2024):**
   - `IEA s. 45` -> **BSA 2023 s. 39** (Expert Opinion; read with *Pune Bar Association v. Union of India*, SC, 22.05.2026 on Part B non-79A experts).
   - `IEA s. 62` -> **BSA 2023 s. 57** (Primary Evidence; Explanations covering automated/temporary electronic storage).
   - `IEA s. 65B` -> **BSA 2023 s. 63(4) & Schedule (Part A + Part B)**.
   - `IEA s. 106` -> **BSA 2023 s. 109** (Burden of proving fact especially within knowledge).
   - `IEA s. 114 illus.(g)` -> **BSA 2023 s. 119(1) illus.(g)** (Adverse inference for withholding evidence).
3. **Statutory Trap Guardrails:**
   - Verify exact bare-Act section numbers before citing (e.g., **Copyright Act s. 18(1) 2nd Proviso** governs unforeseen media/modes of exploitation; **s. 19(8)** governs assignments contrary to copyright-society terms — never confuse them).

---

## Phase 5 — Plain Senior-Counsel Podium Prose Standard

- Write crisp, dry, verifiable courtroom sentences.
- Forbidden: dramatic adjectives (*"brazen"*, *"unassailable"*, *"catastrophic"*, *"slam-dunk"*), vague paraphrases, or ungrounded adjectives.
- Structure every oral-hearing brief with: (1) Exact Quoted Clause / Admission, (2) Threat Rating (`CRITICAL`/`HIGH`/`MEDIUM`), (3) Exact Rebuttal, and (4) Pin-Cited Cross-Examination Questions (closed Yes/No format).

---

## Phase 6 — Closed-Loop Output Verification Gate

1. **Regex Integrity Audit:** Scan both Markdown and generated PDF text for forbidden errors, draft placeholders (`TODO`, `TBD`, `[not verified]`), and raw markdown token leaks (`` ` ``, `**`, `###`) in rendered PDF output.
2. **Numerical Cross-Check:** Re-verify every table total, SHA-256 hash, duration conversion, and page citation against primary extracts.
3. **Visual Page-by-Page Audit:** Render PDF pages to PNGs via `pymupdf` (`get_pixmap`) and inspect layout, table wrapping, page headers, and margins visually before delivery.
