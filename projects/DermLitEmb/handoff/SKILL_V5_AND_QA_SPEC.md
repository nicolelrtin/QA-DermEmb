# Skill v5, Schema, and Automated QA Specification

Exact changes required to upgrade `skill/lesion-record-annotation/` and the pipeline from v4 to v5 so an agent can annotate and QA papers autonomously without bouncing routine judgment calls to Nicole.

---

## 1. Schema Delta (`v4` → `v5`)

- **`notes.csv`**: Add one column, `alternative_group`, directly after `occurrence`.
  - Empty for independent features.
  - Shared snake_case label (e.g., `global_pattern`, `pigmentation`) when ≥2 `optional` features on the same record are **mutually exclusive alternatives** (a lesion exhibits one from the group, not an arbitrary subset).
- **`vectors.csv`**: Carry `alternative_group` directly after `value`.
  - `build_vectors.py` updates `n_combinations()`:
    - Each `alternative_group` of size `m` contributes a factor of `m` (not `2^m`).
    - Independent `optional` features each contribute a factor of `2`.
    - For `diagnostic_rule`: multiply `sum(comb(n_counted, j) for j in range(kmin, n_counted + 1))` by the factors from any `optional` features or `alternative_group`s on the same rule.
- **`percent`**: Always a bare number in `0`–`100` (e.g., `50`, `33.3`) — **never** include `%`.
- **`evidence_type`**: Keep all four values: `observational`, `mechanistic`, `causal`, `consensus`.
- **`expand_vectors.py`**: Archive to `archive/`. Keep stored tables compact; expansion moves to the formalized downstream project.

---

## 2. Zero-Escalation Default Policy Table (Add to `SKILL.md`)

When a paper is ambiguous, apply these defaults deterministically instead of escalating to a human:

| Topic | v5 Deterministic Default |
|---|---|
| **`how_seen` (modality)** | • Described clinical/macroscopic figure photo → `clinical_imaging`<br>• Dermoscopy exam or dermoscopic image → `dermoscopy`<br>• Unstated macroscopic appearance or size in prose/table → `naked_eye`<br>• Palpation, tenderness, dimple sign, consistency → `examination`<br>• Evolution, growth, duration, symptoms → `history`<br>• Anatomical layer only (`dermal`, `subcutaneous`) → `depth_location`<br>• **Two modalities stated for one feature** (e.g., `"macroscopic or dermoscopic"`): record **one** note using the most specific modality (`dermoscopy` > `clinical_imaging` > `naked_eye`) and note the second in `reader_comment`. Do not duplicate rows. |
| **`evidence_type`** | • `consensus`: **ONLY** for explicitly voted Delphi/panel tables (with voting share) or formally voted consensus recommendations. **Never** for unvoted narrative prose in a guideline paper or an authors' own data-derived model.<br>• `mechanistic`: Feature explained as a downstream result of biological/histological structure or process of the condition (condition → mechanism → feature). **Explicitly includes** histological/anatomical correlates of clinic-visible features (e.g., `"blue-whitish veil corresponding to infiltrates of melanophages..."`). Require `reason_as_written`.<br>• `causal`: Biological mechanism causes or drives the condition (mechanism → condition; feature intertwined with mechanism). Keep in schema; require `reason_as_written`.<br>• `observational`: Everything else (cases, study groups, unvoted guideline text, textbook/review summaries, authors' data-derived rules). |
| **`firmness` & hedges** | • **Quantitative override:** If `k`/`n` or `percent` is given, `firmness = stated` even if the prose contains a soft verb (`"can be seen in 50%"`).<br>• **Hedge list → `hedged`:** `typical(ly)`, `primarily`, `almost always`, `frequently`, `generally`, `usually`, `often`, `common(ly)`, `predominantly`, `may`, `might`, `can`, `sometimes`, `occasionally`, `rarely`, `most`, `some`, `suggestive of`, `tends to`.<br>• **Stated words → `stated`:** `characteristic(ally)`, `defined as`, `manifests as`, `consists of`, `presents with`, `always`, `all`, or plain declarative prose.<br>• **Internal phrase modifiers:** Qualifiers strictly inside a single feature phrase (`"globules, usually with whitish halo"`, `"follicular structures reminiscent of comedo-like openings"`) describe morphology, not uncertainty of the feature's presence — keep the note `stated` unless the outer clause is hedged. |
| **`occurrence` vs `alternative_group`** | • `optional` (empty `alternative_group`): Co-occurring non-obligatory features (partial `k/n`, subtype/site/stage-restricted features, extra criteria).<br>• `optional` + shared `alternative_group`: Mutually exclusive options (e.g., benign nevus global patterns; heavily pigmented vs amelanotic).<br>• **Non-exclusive pairs** (`"eroded or bleeding"`): keep as separate `present, hedged` notes without `alternative_group` unless clinically exclusive.<br>• **Cohort summary stats** (`"median diameter 9.25 mm (range: 6 to 15 mm)"`): record as `present, stated` with empty `k`/`n` (one summary feature on the `study_group` record). |
| **Rule 3 (Resolving references)** | • Resolve `"the previously mentioned [diagnostic] criteria"` strictly to the explicitly named set in the same section (e.g., ABCD for `"diagnostic features"`), starting from the passage's opening sentence.<br>• Exclude any referenced item that the same paper explicitly asserts as **present** for that diagnosis in the same passage.<br>• Allow plain synonym matching when excluding asserted features (`"polymorphic vascular pattern"` matches `"atypical vessels"`). |
| **Rule 9 (Diagnostic rules)** | • Create a `diagnostic_rule` record **ONLY** when the paper states combining logic (threshold `rule_min_count` or explicit boolean rule).<br>• **Keep cited checklists without stated combining logic** (e.g., EFG rule, Argenziano 7-point checklist): **do NOT omit them** and **do NOT** force them into an all-`present` `diagnostic_rule` (which falsely implies all criteria must co-occur). Instead, record their clinic-visible features under `typical_presentation` for the target diagnosis with `occurrence = optional`, `firmness = stated` (unless the paper explicitly states all items are required, in which case `present`), and note the checklist name in `reader_comment`. |
| **Quoted text, typos & figures** | • **Exact quotes:** Copy verbatim even for publisher typos (e.g., `"pattern ridge pattern"`, `"planuswlike"`); note the typo in `reader_comment`.<br>• **Shared figure titles:** Panel lesions inherit traits explicitly stated in the figure's shared title (`"Figure 2. Hypomelanotic featureless melanomas"`).<br>• **Other papers' stats & negative percents:** Do not create `study_group` records for cited external studies. Do not invert negative percentages (`"41% lacked X"` ≠ `"59% had X"`); omit or record as `absent` with `percent = 41` only if from the paper's own cohort.<br>• **Record naming & splitting:** Keep diagnosis wording as written, **except** merge obvious within-paper abbreviation/slash variants of the exact same entity (e.g., `Amelanotic melanoma` and `Amelanotic/hypomelanotic melanoma`, or `SSM` and `Superficial spreading melanoma`) into one record using the fuller form and noting the variant in `reader_comment`. |
| **Compounds & modifiers** | • Distribute shared leading adjectives across coordinated nouns when clinically intended (`"atypical globules and pigment network"` → `"atypical globules"` + `"atypical pigment network"`).<br>• Do not split indivisible compound morphologies (`"true pseudopods arising from a network"` stays one feature).<br>• Keep clean values in `body_site` (site names only, never full prose frequency sentences). |

---

## 3. Additional `SKILL.md` Fixes

1. **Eliminate beta-paper data leakage:** Remove every worked example taken from Garbe 2025, Menzies 1996, Fried 2021, or Mahmood 2026. Replace with 4–5 brief **synthetic** examples (one case, one study group with `k/n`, one Delphi consensus table with `alternative_group`, one `diagnostic_rule` with combining logic, one `mechanistic` + one `causal` note).
2. **Add 10-class diagnosis lookup:** Bundle `skill/lesion-record-annotation/class_map.csv` (sourced from `projects/qa-dermemb-lit/`) mapping common dermatology diagnoses (e.g., Seborrheic keratosis, Actinic keratosis, Bowen disease, Keratoacanthoma, Spitz nevus, LPLK, Subungual hemorrhage, Clear cell acanthoma, Sebaceous hyperplasia) to the 10 classes + `OTHER`. Eliminate guesswork comments.
3. **Keep `SKILL.md` concise:** Target ≤250 lines—tables and bullet rules over prose paragraphs.

---

## 4. Automated QA Pipeline (Replacing Rubber-Stamp Review)

Why v4 failed: the reviewer marked `keep` on **148/148** Garbe rows and **99/100** Menzies rows while dumping 40 "Uncertain" items into three separate `for_nicole.md` files, and never noticed missing Pusiol Table 1 data because it only checked existing rows against scrambled text.

Replace with a **4-stage automated pipeline**:

### Stage 0 — Layout-Aware Ingestion (`extract_text.py`)
- Extract PDFs with `pymupdf` (`fitz`) or `pdfplumber` (column-aware reading order + explicit table grid extraction) into `text/<paper>.txt` and `text/<paper>.tables.txt`.
- Log table counts and cell counts per page. If a table has malformed/empty cells or scanned OCR noise, flag the paper for multimodal PDF reading (reading PDF pages visually alongside extracted text).

### Stage 1 — Reader + Independent Adversarial Audit (`REVIEWER.md` v5)
Run a strict two-pass review on `process/reader/` with **fresh context** (reviewer sees `SKILL.md`, source text/tables/PDF, and reader CSVs—never the reader's scratchpad):
1. **Row verification pass:** For every record and note, verify quote, diagnosis, `occurrence`, `firmness`, `how_seen`, `evidence_type`, `k/n`, `percent`, and `alternative_group` against the v5 Default Policy Table.
2. **Omission & table-coverage pass (NEW):** Walk every table, figure legend, and Results paragraph in the paper. Verify every clinic-visible case/site/size/feature was captured. Record missed rows in `process/review/additions.csv` (same schema as `records.csv`/`notes.csv`).
3. **Strict verdict enforcement:**
   - **Forbidden:** Marking `keep` on any row the reviewer calls uncertain or questionable.
   - Every flagged row must receive `fix` (applying the v5 default) or `delete` (if unsupported/out-of-scope/contradicted), with the exact rule cited.
   - Only genuine **source-paper self-contradictions** (e.g., Pusiol Table 1 `"hypochromic"` vs Fig 6A `"hypercromic"`) or **schema gaps** not covered by the v5 table may be tagged `escalate`.

### Stage 2 — Automated Adjudicator (Optional for Beta, Required for Bulk)
- For bulk runs, optionally run **dual blind readers** (or Reader + Adversarial Reviewer) and diff programmatically on `(diagnosis, feature, occurrence, firmness, k, n, percent, how_seen, evidence_type, alternative_group)`.
- Auto-accept exact/canonical matches; send only diffs to an Adjudicator agent bound strictly to the v5 Default Policy Table.

### Stage 3 — Hardened Mechanical Gate (`check_records.py`)
Extend `check_records.py` with these checks (exit non-zero on `problems`; print `warnings`):
- **Problem:** `percent` non-empty and not matching `^\d+(\.\d+)?$` with `0 <= float <= 100`.
- **Problem:** `alternative_group` non-empty on a note whose `occurrence != "optional"`, or a group with `< 2` members in its record.
- **Problem:** `diagnostic_rule` with neither `rule_min_count` nor at least one `counted` feature (prevents empty/logic-free rules like Pusiol `R13` and Garbe `R11`).
- **Warning:** `study_group` `absent` note with empty `k`/`n` when `record.n_lesions` is set.
- **Warning:** Duplicate `(record_id, normalized feature_as_written)` on the same record.
- **Warning:** `evidence_type == "consensus"` when `agreement` is empty and quote lacks vote/panel/Delphi/consensus-recommendation markers.
- **Warning:** `reader_comment` contains stale v3 term `"required"`.
- **Warning:** `body_site` longer than 60 characters (catches prose sentences like Mahmood `R2`).
- **Warning:** `case` record missing `body_site` or `patient` when other `case` records in the same paper have them (would have caught Pusiol `R4`/`R5` immediately).

### Stage 4 — Single Consolidated Escalation File (`REVIEW_EXCEPTIONS.md`)
- Replace per-paper `for_nicole.md` with **one** batch-level `REVIEW_EXCEPTIONS.md` containing a compact markdown table:
  `paper_id | row_id | category (contradiction / deadlock / schema_gap) | concise_issue | default_applied | approve_or_override`
- **Hard budget:** Target ≤1–2 items/paper. If a batch exceeds 3 items/paper, stop and tighten the v5 Default Policy Table before continuing bulk execution.
