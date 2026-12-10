# QA-DermEmb methods log (scope v2)

## Open questions
1. Raised SK in FLAT MELANOTIC PIGMENTATIONS (scope §1 open ruling).
2. Text source when both PDF and PMC XML exist: PDF primary (see coverage report). Confirm.
3. Clinical-morphology controlled vocabulary: IDS 2016 covers dermoscopy only. Propose drafting clinical keys from the reference guide "Morphology vocabulary and lesion description" section, flagged for review.
4. class_map: manifest gives no label_4c / label_2c for the two INDETERMINATE classes; left blank (label_3c = indeterminate). Confirm.
5. Identity flags DL238, DL261, LS038 (coverage report).
6. Whether the agent may download the 106 open-access copies directly (not via Zotero) into a local, non-artifact folder.

## 2026-11-19 — Bundle check (scope v2 §0)
Bundle `QA-DermEmb_handoff_bundle.zip` + `QA-DermEmb_experiment_scope_v2.md` + `HANDOFF_PROMPT_v2.md`. All listed files present.

| file | present | count | SHA-256 |
|---|---|---|---|
| `inputs/DermQs_Source-1015FT_Prompt-C_N-500.csv` | yes | 500 rows | `55d003c1de2704f23dd67fae0166c23bb272744d8bdc491a2233af06d0158431` |
| `inputs/manifest.csv` | yes | 1000 rows | `9ea6afd622db3c0932e3569ea62e87cd73eb5a556a161f609f1ebaa8e821cf31` |
| `references/QA-DermEmb_references_607.csv` | yes | 607 rows | `8e2f6a3ec5567c2705b2410cd5b2d721878d9fbd29395c72e5cb4cd3c88e8e60` |
| `references/QA-DermEmb_all_607.ris` | yes | 607 records | `30b0efedfb71a9b056eecbf563831da441622e7d333c9bf6b81f832ca4dddf81` |
| `inputs/dermal_lesion_sources.csv` | yes | 425 rows | `3a98d3d3c0745679fcba3e99f24b527755457f8995e786801d148906142ce975` |
| `inputs/corpus_candidates.csv` | yes | 190 rows | `23e53c92d693772bbc34494844c9b5ee5051769cdd900d3cbe305d5b62d249c4` |
| `inputs/dermal_lesion_reference_guide.md` | yes | 1147 lines | `9fe8ff571591425b90495a6abb144cfab1100a095ce92011308ee20f323a9d64` |
| `inputs/pilot_questions_sampled_30.csv` | yes | 30 rows | `ae419e422b09fe3515c5d0ea87e897542458c026d262be0e5ca516dd8d5b8bd7` |
| `inputs/methods_log_phase1.md` | yes | 124 lines | `a4be37777cd60e2115dced76999877590c41a75363553e76a0adf1501dad6baa` |
| `prior_work/pilot_case_answers.csv` | yes | 148 rows | `5e4850a4f5948eb1e9c67dfe5ca68b26c63f2f186bba2e79e03a44f398b90f27` |
| `prior_work/pilot_cases.csv` | yes | 3 rows | `e594dc51d5f5e0234f9119afedb45ff5360667fdc406958a2d47cf6f5d912e95` |
| `prior_work/pilot_question_annotations.csv` | yes | 120 rows | `eccb1a6e8dbcdfdda848706122518c238745efae5f04790069895d24fb589f83` |
| `inputs/AbbasiLab_brief_v1.txt` | yes | 141 lines | `51182d86bcafcabe15863cf02ba7c030272f1175abc30190438255459f3f5ef5` |

## 2026-11-19 — Ingest (scope v2 §11), run ingest_20261119_01
- **Zotero:** `/Users/ntin/Zotero` granted read-only; `zotero.sqlite` (+WAL) copied to the workspace and queried there. Collection `QA-DermEmb_all_607` = 607 items; PDFs also sit on items of earlier imports (`QA-DermEmb_corpus_190`, `dermal_lesion_paywalled_247`).
- **Matching cascade** (all PDF attachments in the library): parent item `callNumber` (RIS CN) → paper_id/DL/LS id; then `archiveLocation` PMID, PMID field, DOI, arXiv URL against references_607 crosswalk; then title (rapidfuzz ratio ≥ 92). Result: 250 PDFs → 230 papers (CN 203 files, PMID 42, DOI 5, title 0). 82 PDFs unmatched — all in unrelated collections.
- **Identity check:** title fuzzy partial ratio vs first two pages (≥ 85) or DOI string in text. 3 weak; resolved manually (DL238 wrong document, DL261 preprint, LS038 probable accepted manuscript). DL359 (German) verified by DOI.
- **Duplicates:** 20 papers with 2 PDFs (13 identical by MD5). Primary = most pages, then title score.
- **Extraction:** pymupdf 2.1, `get_text('text')` per page, `[[page N]]` markers. All 250 extracted; 1,332–7,371 chars/page; no scanned PDFs.
- **PMC XML:** NCBI efetch db=pmc, serial batches of 20 (0.4 s spacing), 268/268 retrieved. Parsed: title, abstract, body sections (`##` headings), figure captions `[caption:Fig n]`, tables `[table:n]` with rows. 26 records have no body (publisher-restricted/scanned in PMC).
- **Text-quality rule:** PDF → `ok` (low_text if < 2,500 chars; none); PMC-only → `pmc_xml` if body present else `low_text` (16).
- **Language:** langdetect (seed 0) on first 5,000 chars.
- **Retractions (R8):** PubMed esummary publication types for 576 PMIDs — none contain "Retract"; Crossref `filter=updates:<doi>` for 31 non-PMID DOIs — no update notices. 0 excluded.
- **Missing-text reasons:** Unpaywall v2 by DOI for 272 no_pdf/low_text papers: 148 closed, 90 OA (hybrid 33, green 31, bronze 16, gold 10), 17 DOIs not indexed by Unpaywall — 16 arXiv DOIs (arXiv = OA, reason oa_arxiv_not_in_zotero) and DL100 (J Drugs Dermatol, 10.36849/JDD.5086; reason doi_not_in_unpaywall, OA unknown; corrected 2026-11-19 after review — it had been mislabelled as arXiv), 17 no DOI.
- **Text cache:** `QA-DermEmb_text_cache.parquet` — 351 rows (229 pdf, 122 pmc_xml), 14.8 M chars, with sha256 per text.
- **class_map.csv:** 10 label_10c classes from manifest.csv + short codes (scope §1) + OTHER, UNRESOLVED (non-target).
- **ids2016_terms.csv:** 90 draft terms from DL004 Tables I (54), II (21 definitions without Table I counterpart), III (15 vessel terms); draft descriptor_key = "feature | qualifier" from the descriptive term; status draft_unreviewed.
- **Note:** references_607.csv `arxiv_id` is parsed as float by pandas; read it with dtype=str downstream (trailing zeros otherwise lost).

## 2026-11-19 — Ingest addendum, run ingest_20261119_02 (user ruling: add legal OA copies)
- Ruling (user, ingest stop): ingest approved; agent judgements on all ingest uncertainties accepted; legal OA copies not in Zotero to be added.
- Unpaywall `oa_locations` re-queried for 90 OA papers; 61 host domains, 54 outside the sandbox allowlist.
- Downloaded from arXiv (serial, 3 s spacing): 19 PDFs to a local, non-artifact folder; pymupdf extraction with page markers; identity title score 100 for all 19. Added to text cache (text_source = pdf_oa).
- PMC `/articles/<PMCID>/pdf/` returned HTML (bot-protection page) and Europe PMC `?pdf=render` returned 403 for the 16 low_text papers; not circumvented.
- Remaining 87 OA papers exported as `QA-DermEmb_OA_to_fetch_87.ris` for Zotero *Find Available PDF*.

## 2026-11-19 — Calibration (scope v2 §10)
- Draw: seed 20261118, numpy default_rng, eligible = LS corpus with text_status ok|pmc_xml; strata pools: case_report_malignant 32, case_report_benign 42, case_series 14, frequency 13, correlation_review 15 → LS066, LS147, LS152, LS045, LS020. Second reader: LS147 (case report) + LS045 (group-level).
- Prompt history: R1_v1 (BCC mis-mapped, malformed caption locations, 1–2-word table quotes) → R1_v2 (class key, location examples, literature-only groups excluded) → R1_v3 (table evidence = row label + table_cell, user ruling). BL_v1 → BL_v2 (atomic features, user ruling). R2_v1 → R2_v2 (table rule, frequency value required, 64k cap).
- Code-side rules: §4 encoding computed in code; location page set from the [[page N]] marker containing the quote (tables: page where label and cell co-occur); quotes matching only whitespace/hyphen-insensitively pass as INFO_relaxed (PDF text-layer defects, e.g. LS045).
- Rulings (user): table evidence = short quote + code check of label and value on the cited page; one atomic feature per B descriptor.
- Results (reader A): 20 units, 183 descriptor mentions, 211 unit answers, 46 links, 44 frequency rows; validation pass 84.9%. Agreement: LS147 Jaccard 0.80, |Δp|≤0.15 on 91.7%; LS045 Jaccard 0.133 (frequency-routing ambiguity). Proposals P1–P8 in calibration_report.md.
- Ops note: model throughput was slow at times (one 14k-token call took 905 s); one B-list call hung and was interrupted and retried.

## 2026-11-20 — Calibration rounds 3–4
- Rulings (user): P2 combine multiple statements (same polarity → p_yes to the extreme, confidence 1−∏(1−c)); P3 short quotes acceptable where sensible (1–2-word quotes verified on page; non-unique ones logged INFO); P6 independent single-qualifier descriptors. P1, P4, P5, P7, P8 accepted without objection.
- Round 3 (R1_v4/R2_v3/BL_v3): reader A 21 units, 193 descriptors, 230 answers; pass 95.2%; LS147 Jaccard 0.889 / Δp≤0.15 93.8%; LS045 0.509 / 69.0% — one reader wrote 'stated' (1.0) where the other wrote group frequencies; noisy-OR combination also mixed frequencies with statements.
- P9 (agent, calibration finding): group numbers are always basis frequency; frequency is never combined (frequency_precedence); disallowed overrides ignored. Short non-unique quotes logged as INFO.
- Round 4 (R2_v4; R1 and B list unchanged): reader A 229 answers, 65 links, 84 freqs; validation pass 97.5%; LS147 Jaccard 0.737, Δp≤0.15 1.0; LS045 Jaccard 0.377, Δp≤0.15 0.913. LS045 Jaccard gap traced to overlapping B questions (shiny-white cluster: 22 of 38 unshared pairs). Proposed P10 (B-list overlap merge) and P11 (answer every supported question).
- Manual P6 code splits (logged): 'colour | pink and brown' → colour|pink + colour|brown; 'lines | reticular and thick or reticular lines that vary in color' was mis-canonicalised as pseudopods → lines reticular|thick + lines reticular|varying colour.

## 2026-11-20 — Rules frozen (scope v2.1) and first pass started
- User: the B-list overlap merge is sound (accepted); Reading 2 answers every question a statement supports (accepted by default). Rulings appended to scope §16 as v2.1.
- Project folder: /Users/ntin/Documents/A - Programming/QA-DermEmb_Literature (README.md explains the layout). Session workspace is swept when idle; durable working files now live in this folder.
- fulltext_fetch_list.csv regenerated from current paper_status (253 papers without usable full text: 148 paywalled, 87 open-access not in Zotero, 17 no DOI, 1 DOI not in Unpaywall).
- Reading 1 (R1_v4, model host.reasoning_model()) on 353 full-text papers in 15 size-balanced batches (one sub-agent per batch, one model request per paper). DL006 (255-page review, 1.22 M characters) exceeds one request and is held out for separate handling.

## 2026-11-20 — First pass (Reading 1) complete
- 354 full-text papers: 353 in 15 sub-agent batches (one request per paper; per-paper JSON in working/reading1/), DL006 in 7 page windows (no lesion units).
- Result: 208 papers with lesion units (1286 units: 488 individual cases, 798 groups), 6526 descriptor mentions, 3013 distinct raw descriptor keys; 145 papers no_lesion_description.
- Re-reads: 9 inconsistent outputs re-read (8 fixed; DL340 0 units, flagged); 48 papers with quote/location failures re-read once, better attempt kept (27 new / 15 old / 6 errors): failures 203 → 128.
- Code-side additions (mechanical, logged): missing/malformed histopath locations filled from the page containing the quote; table cells reformatted across columns accepted when every number is on the cited page (INFO_cell_numbers).
- Validation: 98.4% of unit + descriptor rows pass V1/V2; remaining failures flagged in validation_flags; 223 V7 review flags.
- Provenance note: per-paper meta stamps scope_version 'v2' (module constant); tables carry scope_version 'v2.1' (rules frozen 2026-11-20; prompt R1_v4 unchanged).

## 2026-11-22 — Question list (B list) built, prompt BL_v4 — STOP for review
- Input: 6,526 descriptor mentions, 3,013 distinct raw keys (first pass).
- Step 1: keys assigned to 10 feature families by regex on the feature word; 14 chunks (≤ 350 keys) canonicalised in parallel (BL_v4: atomic features, IDS 2016 naming, overlap merge, one question each) → 1,260 items.
- Step 2: atomic split pass per family (one qualifier per key; controlled feature nouns), second strict pass on 106 residual compounds, 22 remaining compounds split in code (log: working/blist/code_split_log.csv); 'other' family retried after an empty response.
- Step 3: global merge call over all ~1,040 atomic features (50 groups proposing 107 merges; 105 applied — 2 named keys not in the list) + code-found near-duplicate questions (token-set ratio ≥ 88; 192 pairs) judged by the model (15 same, 16 opposite, 161 different); accepted conservatively: 13 same + 6 opposite applied (2 'same' and 10 'opposite' verdicts rejected as not true equivalents/complements). Total merges: 124.
- Result: 759 image-answerable B questions (B0001–B0759); 156 not image-answerable (kept with reasons). Support: 364 questions from ≥ 2 papers, 395 from 1 paper.
- Coverage vs N-500 (model, chunks of 60 B questions, missing chunks re-run; 5 rows with invalid N-500 ids dropped): same 236, narrower 212, broader 65, none 246; 258 N-500 questions touched.
- Open for user: keep single-paper questions?; keep body-site/distribution and size questions?; move 5 histology-worded questions out.

## 2026-11-23 — B list v1 frozen (user decisions)
- Split by support: main list (≥ 2 papers) 363, single-paper list 395; IDs unchanged (column `list`).
- Body-site / body-distribution questions kept and tagged answer_source = text (27); within-lesion distribution remains image.
- Size questions: 7 rewritten in relative terms; 3 absolute-size questions answered from text; B0580 moved to not_image_answerable (asks about the image).
- Histology: the 5 flagged questions used 'epidermis' wording for visible surface features; reworded visually; B0445 histological pattern name replaced by visual description. No question asks about histology.
- Totals: 758 B questions (728 image, 30 text-answered); 157 not image-answerable.

## 2026-11-24/25 — Second pass (Reading 2, R2_v5) complete
- Question set: N-500 + B main list (363) = 863 (user choice; single-paper B list not answered). Body-site and absolute-size B questions marked "answer from what the text states".
- R2_v5 = R2_v4 + rule "a statement answers every question it supports" + Reading-1 checklist annotated with each description's B question.
- Blocks per paper: 3 (N-500 ×2, B main) or 7 for long papers (≥ 80k characters or > 60 descriptions); one paper per request. DL006 read in 7 page windows (no links found).
- Run: 30 sub-agent batches (packed to ≤ 1.1 M estimated tokens each). The Claude plan usage limit was reached during the run and there were API connection errors; 6 batch agents crashed and 5 stalled (stopped). One crash came from a code bug (empty note in the evidence-combining step), fixed and unit-tested. Unfinished papers re-run in 15 + 4 smaller batches; all 354 completed.
- Result: 25760 unit answers for 1273 of 1286 units (median 15 per unit; N-500 14118, B main 11601, invalid question id 41); 4591 feature-class links (4030 towards, 561 away; strength 1: 1542); 3993 frequency rows. 432 of the 500 N-500 questions and all 363 B-main questions received ≥ 1 answer.
- Papers without lesion units: almost all produced no links; spot-checked (DL010 terminology consensus, DL009/DL011/DL020 guidelines) — genuinely no feature-class statements.
- Validation: 97.0% of rows pass; failures flagged in 137 papers (V1 quote not found 830, V2 page 211, V5 invalid question/unit id 47, V4 invalid basis value 25, V9 empty quote 15); V6 278; V7 review flags 447. Re-reading the 137 papers (scope §12) awaits the user's decision on cost.

## 2026-11-26 — Typical-presentation profiles (canonical_profiles.csv): rule written before running
User decision: a feature-frequency summary per diagnosis plus the strength of feature–diagnosis links; no extra re-grading pass. Show up to 20 features per diagnosis, unless more than 20 have both a stated tissue explanation and frequency data, in which case show all of those.
- Diagnoses: the 10 target classes in class_map.csv (OTHER and UNRESOLVED excluded). Only rows that pass validation are used.
- Feature = question. A B question whose coverage map says it is the "same" as an N-500 question is pooled under that N-500 id, so the same feature is not counted twice.
- Frequency (from feature_frequencies.csv): per paper × diagnosis × feature keep one row — the row with the largest group size (freq_n, else n_lesions) — so overlapping subgroups in one paper are not double-counted. Pooled frequency = Σk / Σn over papers that give counts. Also reported: number of papers, total lesions, median and range of per-paper frequencies (includes papers that give a percentage without counts).
- Links (from text_links.csv): count distinct papers linking the feature towards (+) and away from (−) the diagnosis, and how many of those state a tissue explanation (strength 1). Mechanical fix: strength-1 rows whose explanation reads "association only" are counted as strength 0.5. Cited claims are counted for the citing paper (scope §7) and their number is shown.
- Case reports (supplementary): number of individual-case lesions of the diagnosis for which the text states the feature is present (p_yes ≥ 0.5). Not used as a frequency.
- Tiers: A = ≥1 paper gives a tissue explanation towards the diagnosis AND ≥1 paper gives a frequency; B = frequency or towards-link evidence but not both of A's conditions; features with only away-links or only case reports are kept in the table but not shown in the top list.
- Ranking within a diagnosis: tier A first, then tier B; within a tier by number of distinct supporting papers (frequency or towards-link), then pooled frequency. Shown list = top 20, or all tier-A features if there are more than 20.
- These profiles are a separate product and never written back into the per-paper answers.
- Result (2026-11-26): 1,539 diagnosis × feature rows (4 rows with invalid question ids dropped). 27 "association only" strength-1 links counted as 0.5. Review flags (V7) count as passing, as in the validation report. Features shown per diagnosis (rule above): MEL 87, INFLAM 69, BCC 60, SCC 56, DF 41, NEVUS 32, INDET_EPI 21, FLAT_PIG 20, INDET_MEL 20, VASC 20. Files: 6_profiles/canonical_profiles.csv, 6_profiles/profiles_summary.md.
- Revision (2026-11-26, user): only features reported in at least two papers (frequency or towards-link; column reported_2plus_papers) are eligible for the shown list; display rule otherwise unchanged. Shown: BCC 58, DF 32, FLAT_PIG 20, INDET_EPI 20, INDET_MEL 14, INFLAM 60, MEL 85, NEVUS 29, SCC 53, VASC 20.
- Added feature_name (short plain name per feature, generated by the utility model from the question text and IDS term, checked for duplicates; B0590/B0603 are near-duplicate wordings that escaped the merge) to canonical_profiles.csv and the summary. New file 4_question_list/descriptions_not_answered.csv lists every first-pass description whose feature is not in the answered question set (single-paper list or not image-answerable), with quote and diagnosis.
