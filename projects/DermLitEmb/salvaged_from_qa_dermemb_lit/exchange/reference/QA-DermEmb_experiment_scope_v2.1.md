# QA-DermEmb literature experiments: scope v2

> **v2 changes v1 in three ways.** It closes gaps that would make the agent guess. It adds code-checkable validation and provenance, so the output can be used as training data. It adds an incremental mode (§14) for papers collected after the 607. The rules, experiments and stop points are unchanged. Every change is listed in §15.

## For the human reader (one-page plan)

**What we are building.** For every paper in a 607-paper dermatology corpus, a text-only record of what the paper says skin lesions *look like* (clinical photo or dermoscopy). From those records, two products:

- **Experiment A — literature answer vectors.** Answers to our fixed 500 yes/no questions (p_yes + confidence), one vector per described lesion or patient group, plus, per paper, which features the text links to which of the 10 ISIC classes.
- **Experiment B — the literature's own vocabulary.** Every descriptor the papers use, merged into a canonical list and turned into yes/no questions. Then a check of which descriptors each paper contains, and a comparison against the 500.

**Ground rules you set.**
- Surface imaging only.
- Histopathology is used **only** to confirm that the diagnosis claim is true. It is never used to infer what the lesion looks like, and histopathology images are never described.
- Each paper produces its own vectors. "Typical presentation" profiles are a separate, later summary.

**How it runs.**
1. You import the RIS into Zotero, fetch PDFs through your proxy, and point the new project at Zotero's storage folder (read-only).
2. Ingest: PDFs are converted to text with page markers. Nothing is uploaded.
3. **Calibration:** 30 sampled questions × 5 papers, plus a blind second reader. We review it together and freeze the rules.
4. **Reading 1 (every paper):** extract all lesion descriptors and define the lesion units.
5. Merge the descriptors into one canonical list (Experiment B list).
6. **Reading 2 (every paper):** answer the 500 questions plus the B list for each described lesion, and record any feature-to-class links the text states.
7. Build frequencies and canonical profiles, then extract figures.
8. Joint review, then a versioned dataset release.

**What you will get.** About 10 result tables (no per-paper files), a data dictionary, a validation report and a methods log. PDFs stay on your disk.

**Stops for your review:**
1. After ingest (coverage report).
2. After calibration.
3. After the canonical B list is drafted.
4. Before the dataset is released (validation report).

---

## Agent specification

### 0. Authority and inputs
This file overrides the AbbasiLab brief v1 (`inputs/AbbasiLab_brief_v1.txt`) wherever they conflict. Overrides are listed in §9. Where this file is silent, the brief applies. **If neither covers a case, do not guess:** log it in `methods_log.md` under "Open questions", handle it in the most conservative way (no row, or needs_review = yes), and raise it at the next stop.

All files are in the bundle:

| file | role |
|---|---|
| `inputs/DermQs_Source-1015FT_Prompt-C_N-500.csv` | The 500 questions (Question ID, Topic, Question, Sources cited, Grounding). Never use `Sources cited` as evidence. |
| `inputs/manifest.csv` | Image manifest. Its `label_10c` / `label_4c` / `label_3c` / `label_2c` strings are the **exact** class spellings (ASCII hyphen " - "). |
| `references/QA-DermEmb_references_607.csv` | Master paper table: paper_id (DL### or LS###), crosswalk (PMID / DOI / arXiv), metadata, priority_tier, in_pmc, old_archive_fulltext, needs_zotero_fetch. |
| `references/QA-DermEmb_all_607.ris` | Zotero import. Each record's ID and CN fields carry paper_id. |
| `inputs/dermal_lesion_sources.csv` | Old review DL001–DL425 (tracks, abstracts, takeaways). |
| `inputs/corpus_candidates.csv` | Phase-1 corpus LS001–LS190. Its target_classes use an en dash; convert to the manifest spelling. |
| `inputs/dermal_lesion_reference_guide.md` | Topic headings for new questions. |
| `inputs/pilot_questions_sampled_30.csv` | Calibration questions (stratified random, seed 20261115). |
| `inputs/methods_log_phase1.md` | Phase-1 search and verification log. |
| `prior_work/` | Earlier pilot outputs under superseded rules. Reference only; do not reuse their answers. |

**Bundle check (first action).** Confirm every file above exists and record its row count and SHA-256 in `methods_log.md`. A missing file is a STOP, not a workaround.

**PDF naming.** Some PDFs are named by PMID or arXiv ID (e.g. `PMID_37746081.pdf`, `arXiv_1703.01365.pdf`), not by paper_id. Always resolve them to paper_id through the crosswalk in references_607.csv. Never use the file name as the ID.

### 1. Classes and targets
- Targets are the 10 `label_10c` classes, spelled exactly as in manifest.csv. Short codes may be used internally only: MEL, BCC, SCC, INDET_MEL, INDET_EPI, NEVUS, FLAT_PIG, DF, VASC, INFLAM.
- At ingest, write `class_map.csv` (short code ↔ exact label_10c ↔ 4c ↔ 3c ↔ 2c), built from manifest.csv. All tables use the exact label_10c string. Validation (§12) rejects any other spelling.
- Coarser groupings (4c, 3c, 2c) are derived **in code** from class_map.csv. They are never annotated separately.
- Mapping notes:
  - Spitz/Reed naevus → BENIGN MELANOCYTIC.
  - Atypical Spitz tumour, MELTUMP, BAP1-inactivated borderline tumours → INDETERMINATE MELANOCYTIC.
  - Bowen disease / SCC in situ / keratoacanthoma → MALIGNANT EPIDERMAL.
  - AK → INDETERMINATE EPIDERMAL.
  - Seborrhoeic keratosis, solar lentigo, LPLK → FLAT MELANOTIC PIGMENTATIONS. Record `sk_morphology` = flat | raised | unknown, because the class is described as flat. *Open ruling: confirm whether raised SK belongs here.*
  - Lesions fitting no class → `OTHER` (kept, never forced into a class).
  - A unit with a differential but no final diagnosis → mapped_class = `UNRESOLVED`, with the differential recorded in `note`.

### 2. Scope rules (hard)
- R1. Only surface imaging: clinical (naked-eye) or dermoscopic appearance. Ignore RCM, OCT, ultrasound, UV and histopathology appearance.
- R2. Histopathology may be read **only** to set `histopath_confirmed` (yes | no | partial) and `histopath_quote` for a lesion unit's diagnosis. It must never be used to infer, add or remove an appearance feature. There is no mechanistic reading.
- R3. Figures: never look at images during Readings 1–2. Figure captions are text and may be used, at reduced confidence (§4).
- R4. Answer only what the text states about the specific lesion unit. Never fill a feature because the diagnosis usually has it. An *implied* answer (§4) must follow from another feature **stated for the same unit**, never from the diagnosis, and the quote must be that stated feature.
- R5. Every row that carries evidence needs a verbatim quote and a location in the §2a format. A paraphrased quote is a defect.
- R6. Independence: never read the image-model answers or classifier results.
- R7. **(new)** Language: read non-English papers in the original language. Quotes stay verbatim in that language. `descriptor_raw` keeps the original wording; `descriptor_key` is in English. Record `language` in paper_status.
- R8. **(new)** Retracted papers: check retraction status at ingest (PubMed publication type or Crossref update-to). Retracted papers get reading_status = excluded_retracted and are not read.

#### 2a. Quotes and locations (new)
- **Quote:** an exact substring of the cached text after this normalisation only: Unicode NFKC, whitespace collapsed to single spaces, and line-break hyphenation removed ("pig-\nment" → "pigment"). Length 3–60 words. No ellipses joining two spans; use two rows or the shorter span.
- **Location:** `p<page>|<section>|<kind>`, where kind is `body`, `caption:Fig <n>` or `table:<n>`, e.g. `p4|Results|caption:Fig 2`. The page comes from the `[[page N]]` markers in the text cache. Section is the nearest heading, or `unknown`.

### 3. Units
- `paper_id` comes from references_607.csv (new papers: §14).
- `unit_id` = `<paper_id>-U<nn>`, one per described lesion or lesion group, numbered in order of first mention.
  - `unit_type` = case (one individually described lesion/patient) or group (a cohort/diagnosis group described in aggregate, e.g. "melanoma in situ, n=120").
  - General textbook statements ("BCC typically shows…") are **not** units. They go to the link table (§7, Reading 2b).
  - One patient with several lesions = one case unit per lesion that is described separately. Lesions described only together = one group unit.
- **Units are created in Reading 1 and frozen.** Reading 2 receives that paper's units table and answers only for those unit_ids. If Reading 2 finds a unit Reading 1 missed, it writes no answers for it. It reports the unit in `deviations` and the paper goes back to Reading 1.
- Unit metadata: diagnosis_as_reported, mapped_class, histopath_confirmed, histopath_quote, n_lesions, age, sex, body_site, skin_tone (as stated), modality_described (clinical | dermoscopic | both), atypical_presentation (yes | no), sk_morphology, **possible_duplicate_of** (unit_id of the same patient or lesion reported in another paper, if the text or metadata suggests it; never merged).

### 4. Answer encoding (frozen unless calibration changes it)

| basis | p_yes | basis confidence |
|---|---|---|
| stated present, unhedged | 1.0 | 1.0 |
| stated absent, unhedged ("no", "absent", "lacked") | 0.0 | 1.0 |
| hedged present ("possible", "subtle", "focal", "suggestive of") | **0.7** (allowed 0.6–0.75) | **0.6** (allowed 0.5–0.7) |
| hedged absent ("not clearly", "barely") | **0.3** (allowed 0.25–0.4) | **0.6** (allowed 0.5–0.7) |
| implied present (follows directly from a stated feature of the same unit) | 0.9 | 0.6 |
| implied absent (e.g. "flat macule" → not raised) | 0.1 | 0.6 |
| frequency (group units) | = reported frequency | 0.9 |
| conflict (new) | 0.5 | 0.3 |
| not mentioned | **no row** (downstream fills p_yes 0.5, confidence 0) | 0 |

- The bold values are the defaults. Moving off a default within the allowed range needs a reason in `note`. This keeps two runs over the same paper reproducible.
- **Source type** is recorded separately from basis: `source_type` = body | table | caption. A caption caps the basis confidence at 0.7 before the match factor is applied.
- **Match quality** between the text's feature and the question's wording, recorded as `match`:
  - exact: factor 1.0
  - close (synonym or equivalent terminology): factor 0.85
  - partial (the text states the feature but not the question's qualifier, threshold, colour or location): factor 0.6
- **Final confidence** = min(basis confidence, 0.7 if source_type = caption) × match factor, rounded to 2 decimals.
- p_yes follows the stated feature. For a partial match, p_yes may move toward 0.5 when the missing qualifier matters, with the reason given in `note`.
- **Group units:** if the text gives a frequency for the feature in the group, p_yes = frequency and confidence = 0.9 × match factor. Record `freq_k` and `freq_n`.
- **One row per unit × question.** If a paper has several pieces of evidence, keep the highest precedence: stated (body/table) > frequency > caption > hedged > implied. Put the other quotes in `note`. If stated present and stated absent conflict for the same unit, write basis = conflict and needs_review = yes, and record both quotes (the second in `note`).

### 5. Reading 1 — descriptor extraction (Experiment B, pass 1)
- One sub-agent call per paper (never batch papers in one call). The input is the paper's text sections and captions, excluding histopathology sections except for setting histopath_confirmed.
- Output `descriptor_mentions` rows: `paper_id, unit_id, modality (clinical|dermoscopic), descriptor_raw (author wording), descriptor_key ("feature | qualifier", lower-case, controlled vocabulary per 2016 IDS terminology where possible), polarity (present|absent), hedge (none|hedged), source_type (body|caption|table), quote, location`.
  - *Gap to close at ingest:* if no IDS 2016 term list is in the bundle, the agent drafts `ids2016_terms.csv` from the reference guide and the prior work and flags it at the ingest stop. The agent does not invent a vocabulary silently.
- Units are created here; their metadata goes to the `units` table.
- Papers with no lesion description get reading_status = no_lesion_description. This is **not** treated as absence of any feature.

### 6. Aggregation → B list (Experiment B)
1. Pool descriptor_key across all papers.
2. Canonicalise with LLM-assigned canonical keys. Merge synonyms, translations and metaphoric↔descriptive pairs; TF-IDF similarity is not sufficient. Record every raw key → canonical key mapping in `descriptor_vocabulary.csv` with a merge reason.
3. Per canonical descriptor, record: n_papers, n_units, classes (by mapped_class of the units), modality, example quotes (≤3).
4. Write one standalone yes/no question per canonical descriptor:
   - answerable from a single image
   - no presupposed structure ("Does the lesion show dots in a linear arrangement?", not "Are the dots linear?")
   - no histopathology, RCM, history or palpation
   - Topic taken from the reference-guide headings
   - IDs B0001…
5. Descriptors that cannot become an image-answerable question (e.g. "itchy", "grew over 3 months") are kept in the vocabulary with `b_question = none` and a reason. They are not dropped silently.
6. `coverage_map.csv`: B question ↔ N-500 question, with relation = same | narrower | broader | none.
7. Freeze the list as **B list v1**. Its IDs are never reused or renumbered; later additions continue the numbering (§14).
8. **STOP for user review of the B list.**

### 7. Reading 2 — answering and links (Experiments A and B, pass 2)
One call per paper. Inputs are the paper text, the paper's frozen units (§3) and the **full question list = N-500 ∪ B list v1**.

**2a. Unit answers.** For each unit and each question with evidence, write a `unit_answers` row:
`unit_id, question_id, p_yes, confidence, basis (stated|stated_absent|hedged|caption|implied_present|implied_absent|frequency|conflict), source_type, match (exact|close|partial), freq_k, freq_n, quote, location, needs_review, note`.
- This gives both the Experiment A vectors (N-500 rows) and the Experiment B containment check (B rows).
- Every descriptor_mentions row from Reading 1 must map to at least one B question for that unit. A code check lists violations; a violation means the paper is re-read, not patched by hand.

**2b. Per-text links.** Where the text states that a feature points towards or away from a class, write a `text_links` row:
`paper_id, question_id, target_class (label_10c), comparator (as stated, e.g. "vs naevi"), direction (+|−), strength (1|0.5), mechanism_stated (verbatim correlate phrase or "association only"), statistic (frequency/OR/sensitivity/LR if given), quote, location, needs_review, note`.
- strength 1: the text itself states the visible feature's biological or tissue correlate for that class (the statement is read as text; no histopathology is interpreted).
- strength 0.5: the text reports an association without a correlate, or the feature concerns patient, body site or surrounding skin.
- One text is sufficient. Links are per text, so each paper yields its own link vector. Cross-text agreement is computed later, not required here.
- Benign-pointing links are recorded with direction −. They may have strength 1 when the correlate is stated, e.g. milia-like cysts in SK.
- Unsure 1 vs 0.5: choose 0.5 and set needs_review = yes with a one-sentence reason.
- A statement citing another paper ("as reported by Smith et al.") is still recorded for this text, with `note` = "cited claim".

**2c. Frequencies.** Group-level statements of how often a feature occurs in a class go to `feature_frequencies`. *Gap to close at ingest:* copy the column list from brief v1 Phase 5 into §11 of this file, add `match`, and confirm it at the ingest stop.

**Token budget check.** Reading 2 sends about 1,000–1,500 questions per call. Before the first wave, estimate tokens per paper (question list + text + output). Then size the batches to stay under the session cap (§13), and log the estimate.

### 8. Downstream
- `canonical_profiles.csv`: per class × question "typical presentation" answers, aggregated from group frequencies and per-text links. It is a separate product and never mixed into the per-text vectors. The aggregation formula is written in `methods_log.md` before it runs.
- Figures (after Reading 2 is frozen): crop clinical and dermoscopic panels from the PDFs into a local folder outside the project. `case_figures.csv` lists them; copy the column list from brief v1 Phase 4 into §11. Histopathology panels are excluded.
- Final deliverables:
  - units.csv
  - unit_answers.csv
  - text_links.csv
  - feature_frequencies.csv
  - canonical_profiles.csv
  - descriptor_mentions.parquet
  - descriptor_vocabulary.csv
  - B_questions.csv
  - coverage_map.csv
  - case_figures.csv
  - paper_status.csv
  - methods_log.md
  - **new:** class_map.csv
  - **new:** data_dictionary.md
  - **new:** validation_report.md
  - **new:** release_manifest.json

### 9. Overrides of brief v1
- Targets are the 10 label_10c classes; the brief's melanoma / bcc / scc / malignant_vs_benign targets are derived in code.
- The mechanistic reading (histopathology → features) is removed (R2), and histopathology figure panels are not listed.
- New anchors (§4): maximum p_yes/confidence 1.0; implied present 0.9/0.6 and implied absent 0.1/0.6; match factors.
- Links are per text; strength 1 may rest on one text.
- Phase-2 "annotate the 500 questions" becomes per-text links (2b) plus later aggregation.

### 10. Calibration (before scale-up) — STOP
- **Papers:** 5 papers with full text: 2 case reports (one malignant, one benign), 1 case series, 1 frequency study, 1 correlation/review. Draw them at random from eligible papers per stratum (seed 20261118) and log the draw.
- **Run:** Reading 1 → a mini B list (from these 5 papers only) → Reading 2 with questions = the 30 sampled N-500 questions ∪ the mini B list.
- **Second reader:** an independent sub-agent runs Readings 1–2 blind on **2** of the 5 papers (one case report, one group-level paper). It gets the same prompt and does not see the first reader's output.
- **Report:**
  - rows per basis, match level and source_type
  - 10 random quotes with location, for spot-checking, plus the validation report (§12) on all calibration output
  - all needs_review links and conflict rows
  - reader agreement: unit matching; Jaccard overlap of answered (unit, question) pairs; share of shared pairs with |Δp_yes| ≤ 0.15; basis agreement; link direction agreement
- **Freeze criteria (proposed; the user sets the final values):** validation pass rate 100% after fixes; Jaccard ≥ 0.7; |Δp_yes| ≤ 0.15 on ≥ 85% of shared pairs. Below that, the rules are revised and calibration is re-run.
- The user rules on the rules. Rulings are appended to §16, and the frozen version is tagged `scope v2.x`.

### 11. Execution, budget and failure handling
- **Ingest (code only):**
  - The user grants Zotero's storage folder read-only. Match PDFs to paper_id via the Zotero export (citation key or CN field), then the crosswalk (PMID/DOI/arXiv), then the title. Log every title-only match for review.
  - Extract text with pymupdf (pypdf as fallback), writing `[[page N]]` markers. Use PMC XML when in_pmc = yes (better structure), mapping it back to PDF pages where possible; otherwise use `p?`.
  - Cache all text in one working-data file.
- **paper_status.csv** has exactly one row per paper, with two status columns:
  - `text_status` = ok | low_text | needs_ocr | no_pdf | unmatched | pmc_xml
  - `reading_status` = not_started | r1_done | r2_done | no_lesion_description | failed:<reason> | excluded_retracted | excluded_other:<reason>
  - Plus language, n_units, and the run_ids of the readings.
- **Coverage report (STOP):**
  - counts per text_status and priority_tier
  - a list of papers needing a Zotero fetch or OCR
  - mismatches
  - an estimate of how many papers Readings 1–2 can cover with the current text
- **Parallelism:**
  - Reading 1: ~30 papers per sub-agent, ~20 sub-agents in waves (≤48 per wave).
  - Reading 2: the question list is ~1,000–1,500 lines, so ~20–25 papers per sub-agent.
  - Each sub-agent works one paper per LLM call (batching papers caused label misalignment before), writes results to disk after each paper, and returns `deviations` listing papers done, failed and skipped.
  - Failed or skipped papers are reported as "not assessed", never as "no descriptors".
  - Re-running a paper replaces its rows for that reading and logs a new run_id. Rows are never duplicated.
- The LLM usage cap is ~2M tokens per agent session; plan batch sizes against it.
- Crossref and NCBI calls are serial only (they throttle parallel use).
- Storage: PDFs and figure crops are never saved as artifacts. Only the deliverable tables (and one text cache, saved as working data) are saved.
- *Brief column lists to be copied here at ingest:* feature_frequencies (brief Phase 5 + match) and case_figures (brief Phase 4).
  - **Copied at ingest 2026-11-19 (pending user confirmation at the ingest stop):**
  - `feature_frequencies` (brief Phase 5, + `match`, + §13 provenance): `question_id, mapped_class, comparison_class, frequency (0–1), n_lesions, image_modality, source_id (= paper_id), quote, quote_location (§2a format), match_quality (exact | close | partial)` → in v2 tables `match_quality` is named `match`, plus `freq_k, freq_n` where the paper gives counts, plus `run_id, reader, model, prompt_version, scope_version, extracted_at`.
  - `case_figures` (brief Phase 4): `case_id (= unit_id), figure_file, figure_label (e.g. "Figure 2B"), modality (dermoscopic | clinical | histopathology), has_overlays (yes | no), approx_resolution (width × height px), same_lesion_as_text (yes | unsure), note`. Under R2/§8 histopathology panels are **not** listed, so `modality` is restricted to dermoscopic | clinical; add `paper_id` and §13 provenance columns.

### 12. Validation (new; code, run after every wave and before every stop)
`validation_report.md` lists every failure by check and paper. Rows that fail are not deleted. They are flagged, and the paper is re-read.

| check | rule |
|---|---|
| V1 quote | Quote is an exact substring of the cached text under the §2a normalisation. |
| V2 location | Location parses; the page in it contains the quote; a caption location falls inside a caption. |
| V3 enums | Every enum column holds an allowed value; class strings appear in class_map.csv. |
| V4 encoding | p_yes and confidence match the §4 table for the row's basis, source_type and match (±0.01), or the row has a note explaining a value within the allowed range. |
| V5 keys | Every unit_id exists in units; every question_id exists in N-500 ∪ B list; no duplicate (unit_id, question_id). |
| V6 coverage | Every descriptor_mentions row maps to ≥ 1 B answer for its unit (§7 2a). |
| V7 histopathology screen | Appearance quotes containing histopathology terms (epidermis, dermis, H&E, nests, mitoses, immunostain…) are flagged for review (R2). |
| V8 status | paper_status has exactly 607 rows (+ new papers); every paper with rows in reading tables is r1_done or r2_done. |
| V9 no imputation | No row has basis "not mentioned" or an empty quote. |

### 13. Provenance (new)
Every row in every reading table carries `run_id, reader (agent id), model, prompt_version, scope_version, extracted_at`. Prompts are saved as working data and versioned. This is what makes the tables usable as training data: any row can be traced to the exact rules and model that produced it, and re-generated.

### 14. Incremental mode (new; for papers collected after the 607)
Applies once the 607-paper run is frozen. See HANDOFF_PROMPT_v2 Part B for collection and PDF retrieval.
- **IDs:** new papers get `NW####`, assigned when they pass screening. The PMID/DOI/arXiv crosswalk goes into references (a new file, `references_new.csv`, with the same columns).
- **Readings:** same rules, same frozen units logic, run with `scope_version` and `B list v1`.
- **New vocabulary:** descriptors from new papers that map to no existing B question go to `B_candidates.csv`. They do not enter the B list automatically. When candidates are reviewed (proposed: quarterly, user STOP), approved ones become B list v2 with new IDs continuing the numbering. Reading 2 is then re-run **only for the new B questions** on papers whose Reading 1 mentions match them.
- **Rule changes:** a scope change bumps scope_version. Affected rows are re-generated, and old rows are kept with their old version until the release is cut.
- **Releases:** `dataset_vYYYY.MM` with `release_manifest.json` (papers, versions, row counts, validation summary, calibration agreement). Train/validation/test splits are made **by paper**, and papers linked by `possible_duplicate_of` stay in the same split.

### 15. Change log v1 → v2
- §0: fallback rule for uncovered cases; bundle checksum check; PDF file names resolved via the crosswalk.
- §1: class_map.csv; UNRESOLVED class for differentials without a final diagnosis.
- §2: R4 tightened (implied answers only from stated features of the same unit); R7 language; R8 retractions; §2a quote normalisation and location format.
- §3: unit numbering; units frozen after Reading 1; multi-lesion rule; possible_duplicate_of.
- §4: fixed default values for hedged answers; source_type separated from basis; explicit confidence formula; one-row-per-pair precedence; conflict basis.
- §5–6: IDS vocabulary gap flagged; non-image descriptors kept with a reason; B list versioned and frozen.
- §7: Reading 2 bound to frozen units; cited-claim note; token budget check.
- §10: seeded paper draw; second reader on 2 papers; agreement metrics and proposed freeze criteria.
- §11: two status columns; page-marked text; re-run semantics; brief column lists to be copied in.
- §12–14: validation checks, provenance columns and incremental mode (all new).

### 16. Rulings log
(append calibration rulings here)

**Defaults taken without an explicit ruling (the user may override):**
- Tracks C–E of the old review (AI, XAI, optics) are included in both readings. They mostly yield no_lesion_description.
- The typical-presentation shortfall in case reports (6 of 129) is accepted and flagged with atypical_presentation.
- "131 sources" in brief v1 is taken to mean dermal_lesion_sources.csv (425 rows).
- (v2) Non-English papers are read in their original language (R7).
- (v2) Hedged answers use the default point values in §4 unless a note justifies otherwise.
- (v2) Raised SK stays in FLAT MELANOTIC PIGMENTATIONS with sk_morphology = raised until ruled.

**Calibration rulings (2026-11-19/20) — frozen as scope v2.1**
- Table evidence: short quote (row label) + verbatim cell value (`table_cell`); code checks both on the cited page.
- B list: one atomic feature per descriptor, at most one qualifier; overlapping features (e.g. blotch / clod / structureless area) merged under the IDS 2016 descriptive name before the B list is frozen.
- Several statements for the same unit × question are combined: same polarity → p_yes pushed to the extreme (present 1−∏(1−p), absent ∏p), confidence 1−∏(1−c); opposite polarity → conflict (0.5 / 0.3, needs_review).
- Group units: a reported number is always basis frequency and is written to both unit_answers and feature_frequencies; a frequency is never combined with yes/no statements.
- Short quotes (1–2 words) are acceptable; code verifies them on the cited page.
- Basis frequency without a number → stated + needs_review.
- Reading 2 receives the paper's Reading-1 descriptors as a checklist, answers every question a statement supports, and is split into question blocks (N-500 block, B block) — still one paper per request.
- histopath_confirmed adds the value not_stated. Page numbers in locations are set by code from the [[page N]] marker that contains the quote.
- Prompt versions frozen for the full run: R1_v4; Reading 2 = R2_v4 + "answer every supported question" (R2_v5); B list = BL_v3 + overlap merge (BL_v4).
