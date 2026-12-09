# Agent Handoff: Beta Wrap-Up & v5 Automation Plan

**Date:** 2026-12-09  
**Scope:** (A) Finalize `skill/lesion-record-annotation` (v5), scripts, and automated QA for bulk runs; (B) Fix and finalize all 5 beta papers (`v4` → `v5`).  
**Detailed specs:** [handoff/SKILL_V5_AND_QA_SPEC.md](handoff/SKILL_V5_AND_QA_SPEC.md) · [handoff/V4_AUDIT_AND_FIXES.md](handoff/V4_AUDIT_AND_FIXES.md)

---

## 1. Executive Decisions Locked In (Do Not Re-Ask)

1. **Keep `causal` in `evidence_type`.** Retain all four values (`observational`, `mechanistic`, `causal`, `consensus`).
2. **Adopt zero-escalation defaults** defined in `handoff/SKILL_V5_AND_QA_SPEC.md` (no more 40-question `for_nicole.md` files).
3. **Keep stored tables compact; park vector expansion.** `vectors.csv` remains compact (with a new `alternative_group` column for mutually exclusive patterns). Move/archive `expand_vectors.py` — probabilistic/combinatorial expansion belongs to the formalized downstream project, not this beta repo.
4. **Minimize human review.** Automated QA resolves routine judgment calls via defaults and outputs at most one compact `REVIEW_EXCEPTIONS.md` per batch (target: ≤1–2 genuine edge cases/paper).
5. **Audit all 5 beta papers into `v5/`**, including `pusiol2015_meltump_case_series` (renamed from `pusiol2016_meltump_case_series`; actual publication year 2015; Table 1 dropped data due to scrambled `pdftotext`). **Important provenance note:** Nicole reviewed round 1 (`beta1`), parts of round 2, and **none of `v4`**. Do not treat any v3/v4 table as human-certified ground truth — run the full v5 adversarial QA + omission sweep across all 5 papers.
6. **Keep cited diagnostic checklists without stated thresholds.** Never drop rules like EFG or the 7-point checklist; record them as `typical_presentation` with `occurrence = optional` (preserving all clinic-visible criteria without falsely asserting all must co-occur) and note the rule name in `reader_comment`.
7. **All 6 audit judgment calls are locked in** (see `handoff/V4_AUDIT_AND_FIXES.md` §3). Nicole will provide the canonical 10-class diagnosis list to populate `class_map.csv`.

---

## 2. Must-Fix vs Optional-Fix Plan

### Phase 1 — Pipeline & Script Fixes (Must Fix)
1. **Reproducible PDF + table ingestion (`extract_text.py`):** Replace ad-hoc `pdftotext` / `.tables.txt` with a layout-aware extractor (`pymupdf` or `pdfplumber` table extraction, writing `text/<paper>.txt` + `text/<paper>.tables.txt`). Place `pusiol2015_meltump_case_series.pdf` in `papers/` (verify gitignore rules).
2. **Schema & `build_vectors.py` updates:**
   - Add `alternative_group` column to `notes.csv` and `vectors.csv` (empty when independent; shared label like `global_pattern` or `pigmentation` for mutually exclusive alternatives).
   - Update `build_vectors.py` `n_combinations()` so mutually exclusive groups multiply by `|group|` (not `2^|group|`), and fix `diagnostic_rule` calculation when both `counted` and `optional` notes exist.
3. **Harden `check_records.py`:** Add mechanical checks for:
   - `percent`: bare numeric `0–100` (no `%` sign — fixes the Menzies `N85` `"50%"` crash).
   - `alternative_group`: valid group label (≥2 notes in the same record, all `optional`).
   - `k`/`n` completeness on `study_group` `absent` notes when denominator is known (warning).
   - Duplicate `(record_id, feature_as_written)` within the same record (warning).
   - `consensus` without `agreement` or panel/vote wording in quote (warning).
   - Stale v3 wording (`"required"`) in `reader_comment` (warning).
   - `apply_review.py`: support `add` rows (via `process/review/additions.csv` or `verdict=add`) so reviewers can recover omitted table data without manual CSV edits.
4. **Archive `expand_vectors.py`:** Move to `archive/` (and note in `README.md` that expansion is deferred to the formalized project). If kept as reference, fix `percent.rstrip('%')` and cap its unbounded `while True:` loop first.
5. **Bump `versions.py`:** Set `VERSION = "v5"`.

### Phase 2 — Skill v5 & Automated QA Protocol (Must Fix)
1. **Update `skill/lesion-record-annotation/SKILL.md` → v5:**
   - Embed the full **Zero-Escalation Default Policy Table** from `handoff/SKILL_V5_AND_QA_SPEC.md`.
   - **Remove trial-paper leakage:** Delete all worked examples lifted verbatim from Garbe, Menzies, Fried, and Mahmood; replace with short synthetic examples.
   - Add the canonical 10-class diagnosis lookup table (pull from `projects/qa-dermemb-lit/` or add a single-source `class_map.csv` referenced by the skill).
2. **Replace rubber-stamp review (`skill/lesion-record-annotation/REVIEWER.md` → v5 QA):**
   - Enforce a **3-stage automated QA loop**: (1) Independent Adversarial Review + Omission Sweep (tables & figures), (2) Adjudicator pass resolving disagreements strictly via the v5 Default Policy Table, (3) Hardened `check_records.py` gate.
   - **Ban rubber-stamping:** A reviewer may never mark `keep` on a row it flags as uncertain; every concern must produce a concrete `fix`, `delete`, or `add` under the default table, or a rare deadlock entry in `REVIEW_EXCEPTIONS.md`.

### Phase 3 — Finalize the 5 Beta Papers (`v4` → `v5`) (Must Fix)
1. Rename `annotations/pusiol2016_meltump_case_series/` → `annotations/pusiol2015_meltump_case_series/` (and update `paper_id` in its v5 CSVs and PDF/text filenames).
2. Apply all locked-in row-level corrections in `handoff/V4_AUDIT_AND_FIXES.md` (and re-read all 5 papers cleanly under v5 + adversarial QA).
3. Load Nicole's 10-class diagnosis list into `skill/lesion-record-annotation/class_map.csv` and verify every `class` assignment.
4. Run `check_records.py --version v5` (0 problems) and `build_vectors.py --version v5`.

### Phase 4 — Blind Validation & Repo Hygiene (Must Fix before Bulk Run / Optional Polish)
- **Must Fix (Validation):** Run v5 **blind** on 1–2 unseen papers, specifically including **one real multi-feature frequency-table paper** (Menzies 1996 had almost no feature-by-diagnosis frequency counts), and verify zero mechanical errors and ≤2 escalations/paper.
- **Must Fix (Hygiene):**
  - Fix broken link in `README.md` line 5 (`annotations/2026-12-08_review_skill_v4.md` → `annotations/review_v4.md`) and update top status section for v5.
  - Remove stray empty folder `annotations/menzies1996_featureless_melanoma/v3/`.
  - Deduplicate `annotations/fried2021_dermoscopy_delphi/feedback.md` (identical copy exists in `archive/`).
- **Optional:**
  - Add unit tests (`tests/test_pipeline.py`) covering `check_records.py`, `apply_review.py`, and `build_vectors.py` edge cases (`alternative_group`, `percent`, `counted+optional`, quote matching).

---

## 3. Acceptance Criteria (Definition of Done)

- [ ] `extract_text.py` reproduces `text/*.txt` + `text/*.tables.txt` cleanly from `papers/*.pdf` (Pusiol Table 1 and Fried Tables 1–3 intact).
- [ ] `check_records.py --version v5` exits `0` across all 5 beta papers with `0` problems and `0` stale-comment/percent/schema warnings.
- [ ] `build_vectors.py --version v5` runs cleanly; `n_combinations` respects `alternative_group` (e.g., Fried `R16` drops from `1,024` to `10`, `R26` from `32` to `5`).
- [ ] `SKILL.md` contains zero verbatim examples from the 5 beta papers.
- [ ] Automated QA produces **one** batch-level `REVIEW_EXCEPTIONS.md` with ≤1–2 items/paper (down from 40 items across 3 files in v4).
- [ ] Blind run on 1 unseen frequency-table paper passes `check_records.py` cleanly without manual rule patches.
