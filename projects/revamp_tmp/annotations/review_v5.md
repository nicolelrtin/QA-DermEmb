# Version 5: the five beta papers, audited and finalised

Written 2026-12-09 by Claude, from `AGENT_HANDOFF.md` and its two specifications in `handoff/`.

**The question.** Do the five beta papers now hold correct v5 tables, produced by a pipeline that can run in bulk without sending routine questions to you?

**Short answer.** **Yes, with one step still open.** All five papers pass `check_records.py --version v5` with **0 problems and 0 warnings**, and `build_vectors.py --version v5` runs cleanly. The reviewers escalated **no rows**, so `annotations/REVIEW_EXCEPTIONS.md` is empty (v4 had sent 40 questions in three files). **Not done: the blind run on an unseen frequency-table paper** (Phase 4), because no such PDF is on this machine and the download was refused; see the end.

## What changed

**Ingestion.** `extract_text.py` (PyMuPDF, added to `pyproject.toml`) rebuilds `text/` from `papers/`. It reads two-column pages left column first and moves figure legends to the end of each page. It writes every table twice: as a grid, and as laid out on the page. A log lists the pages to read from the PDF image. **Pusiol Table 1 is now intact**, including case 3's site, case 4's site and size, case 7's dermoscopy, and the sizes of cases 12 to 14. Fried Tables 1 to 3 are intact as well. Quote matching now ignores white space and hyphens, and nothing else, because the 1996 scan's text layer joins some words ("ofpigmentation").

**Schema.** A new column, `alternative_group`, marks mutually exclusive options; `percent` is a bare number. **Fried benign naevi now stand for 10 vectors instead of 1,024, and acral naevi for 5 instead of 32.**

**Checks.** `check_records.py` adds the checks of the specification, and one more: a class that disagrees with `class_map.csv` is a problem. `apply_review.py` accepts additions and escalations, and refuses a `keep` whose reason expresses doubt. `expand_vectors.py` is in `archive/`. Tests: `tests/test_pipeline.py`, 33 passing, including one that fails if the skill quotes any of the five papers.

**Skill version 5.** It contains the full default policy table, with every example invented (the specification's own examples quote the beta papers, so I kept their rules and replaced their wording). It has 139 lines. `REVIEWER.md` describes the three-stage QA loop: an adversarial review with an omission sweep, then adjudication by the default policy, then the mechanical check.

**Classes.** `skill/lesion-record-annotation/class_map.csv` has 121 diagnoses. It was built from the ten `label_10c` values of `data/train_10class_100each/manifest.csv` and the ISIC diagnosis hierarchy in the metadata beside it. Each row says whether ISIC places it there (`isic_metadata`) or I placed it by the label's definition (`assigned`). **Two Fried classes changed by following ISIC: solar lentigo is now OTHER (ISIC: benign epidermal proliferations) and lentigo simplex is now NEVUS.**

## The five papers

| Paper | v4 records/notes | After the locked fixes | Reviewer: kept / fixed / deleted | Added | v5 records/notes |
|---|---|---|---|---|---|
| Fried 2021 | 31 / 115 | 31 / 115 | 143 / 3 / 0 | none | 31 / 115 |
| Garbe 2025 | 17 / 131 | 15 / 129 | 133 / 11 / 0 | 1 record, 6 notes | 16 / 135 |
| Mahmood 2026 | 3 / 23 | 3 / 23 | 19 / 7 / 0 | 4 notes | 3 / 27 |
| Menzies 1996 | 14 / 86 | 14 / 86 | 95 / 4 / 1 | 4 records, 5 notes | 18 / 90 |
| Pusiol 2015 | 12 / 79 | 12 / 88 | 88 / 12 / 0 | 4 notes | 12 / 92 |

**How it was run.** A script (`archive/build_v5_reader_2026-12-09.py`) applied every locked correction of `handoff/V4_AUDIT_AND_FIXES.md` and logged each one in `v5/process/changes.csv`. Then one reviewer per paper, with fresh context, checked every row against the paper and the PDF and swept every table, legend and Results paragraph for omissions. Each reviewer saw the decisions you locked, but not the reader's history. Each paper's verdicts, additions and report are in `v5/process/review/`.

**What the reviewers found.**
- **Pusiol:** split the paired features ("black or brown dots"; glomerular, linear and hairpin vessels).
- **Garbe:** added the ugly duckling sign; added the ABCDE criteria as a `diagnostic_rule`, because the paper states a threshold, "one or more of the aforementioned ABCDE criteria"; gave amelanotic melanoma its sites; split "changing shape and/or colors"; and grouped nodular melanoma's brown-black versus red-pink as alternatives.
- **Menzies:** added four records from the Comment section: true amelanotic primary versus recurrent melanoma, telangiectases in hypomelanotic nodular melanoma, and the regression stages of superficial spreading melanoma.
- **Mahmood:** added four features of the case from the Figure 1b legend and the Discussion.

**Adjudication: two rulings of mine.**
- **Mahmood, five additions withdrawn under rule 2.** These were the patient's "two pigmented papules, consistent with nevi" (the version 4 skill's own example of a lesion mentioned but not described) and one cited author's single patient. The reviewer's file is kept as `additions_before_adjudication.csv`, and rule 2 of the skill now says this explicitly.
- **Garbe ABCDE rule accepted.** The ABCD features also stay on the melanoma presentation. The paper never says what "E" stands for, so the rule has four counted features, and its `reader_comment` says so.

## Still open

1. **Blind validation (Phase 4).** No unseen paper could be fetched here: no paper PDFs are on this machine beyond the five, and both download routes (a direct download and the web-fetch tool) were refused by the permission system. The candidate I chose is Lallas et al., "Accuracy of Dermoscopic Criteria for the Diagnosis of Melanoma In Situ", *JAMA Dermatol* 2018 (open access, PMC5876885), which has a table of criteria by diagnosis with counts. **To run it:** put its PDF in `papers/` under a paper id (for example `lallas2018_melanoma_in_situ_criteria.pdf`), then ask for the blind run.
2. **How far to trust this.** The reviewers kept 478 of 516 rows. Most of v4's errors had already been corrected by the locked fixes before review, so a high keep rate is expected, but only your spot check can tell a sound review from a lenient one. The places most worth a look: the Garbe ABCDE rule, the four new Menzies records, and the class map's `assigned` rows.
