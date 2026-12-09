# Reviewer and QA protocol

Version 5, 2026-12-09. Read `SKILL.md` in this folder first; this page assumes it. Replaces the version 4 checklist, whose reviewer kept 247 of 248 rows while sending 40 questions to a person, and never noticed table rows the reader had missed.

You are given the paper (`text/<paper id>.txt`, `text/<paper id>.tables.txt`, `text/<paper id>.extract_log.csv`, and the PDF in `papers/`) and the reader's `process/reader/records.csv` and `notes.csv`. You are **not** given the reader's report or reasoning; work from the paper. **Your job is to find what is wrong or missing, and to correct it by the default policy of `SKILL.md`.** You are not a rubber stamp and not a messenger: every concern ends in a concrete correction.

## The QA loop

| Stage | Who | Output |
|---|---|---|
| 0. Ingestion | `extract_text.py` | text, tables, and the log of pages to read from the PDF image |
| 1. Adversarial review and omission sweep | you, fresh context | `process/review/verdicts.csv`, `process/review/additions.csv` |
| 2. Adjudication | `apply_review.py`; for bulk runs, an adjudicator agent first settles differences between two blind readings, by the default policy only | `records.csv`, `notes.csv`, the batch's `REVIEW_EXCEPTIONS.md` |
| 3. Mechanical gate | `check_records.py --version v5` | must exit 0 with no problems; then `build_vectors.py` |

## Pass 1: every row

For each record:
1. **Find the passage** behind the quote and read the paragraph (and the PDF page if the log marks it). Not found: delete.
2. **Description?** Only named, counted, or listed: delete (rule 2). Picture used as an example: delete (rule 6). Another paper's series: delete.
3. **Kind.** A rule needs stated combining logic (rule 9); a cited checklist without it belongs to a typical presentation (default policy). A general statement is not a case.
4. **Diagnosis** as the passage names it; abbreviation or slash variants of one entity in this paper merged under the fuller form.
5. **Columns:** `class` equals `python classes.py "<diagnosis>"`; `body_site` is site names only; a case has `patient` and `body_site` whenever the paper gives them (check every table column for it).

For each note:
1. **Quote** says this feature about this record's diagnosis, in this record's passage.
2. **Clinic-visible** (rule 1); depth only is `depth_location`.
3. **Negation** read correctly; a negative share is never inverted.
4. **References** (rule 3) point to the right list, with every member and none extra; **inheritance** (rule 4) has an explicit linking sentence.
5. **Every value against the default policy:** `occurrence`, `alternative_group`, `firmness` (counts win; the hedge list; inner phrase qualifiers), `how_seen` (described photo is `clinical_imaging`; one row for two modalities), `evidence_type` (consensus only with a vote), `k`/`n` (lesions; 0 of n on a study group's absent notes), `percent` (bare number), `agreement`.
6. **One feature per note**, in the paper's words; shared adjectives distributed; no duplicate of another note on the same record.

## Pass 2: what is missing

Walk the paper, not the reader's tables: **every table (every row and every column), every figure legend, and every paragraph of Results and of any case description.** For each clinic-visible statement about a lesion, diagnosis or study group, confirm that a note carries it. Pay most attention to table cells (sites, sizes, colours, dermoscopy entries) and to legends of figures with several panels. Each missed item becomes a row of `additions.csv`: a new record, or a note on an existing or new record, written exactly as `SKILL.md` asks, with ids above the reader's highest (`R101`, `N501`, ...).

## Verdicts

Write `process/review/verdicts.csv` with one row for **every** record and note of the reader's tables:

| Column | Content |
|---|---|
| `id` | `R3` or `N17`. |
| `verdict` | `keep`, `fix`, `delete` or `escalate`. |
| `passage_found` | `yes` or `no`. |
| `fix` | For `fix` and `escalate`: `column=value` pairs separated by ` ;; `. A corrected quote must again be exact. Moving a note to another record is `record_id=R5`. |
| `rule` | For `fix`, `delete`, `escalate`: the rule or default-policy row applied ("rule 2", "default: firmness, counts win"). |
| `category` | For `escalate` only: `contradiction` (the paper contradicts itself), `schema_gap` (no column or value can hold it), or `deadlock` (two defaults give different answers). |
| `reason` | One short sentence. Required for every verdict but `keep`. |

**Forbidden:** `keep` on a row you think may be wrong. If you doubt it, apply the default (`fix`), or `delete` if the passage does not support it. `apply_review.py` refuses a `keep` whose reason expresses doubt, and refuses `escalate` without a category.

**Escalate** only a source contradiction, a schema gap or a genuine deadlock between defaults, and still put the default you would apply in `fix`: the tables carry it, and the person only approves or overrides. Budget: **at most one or two per paper.** If a batch exceeds three per paper, stop: the default policy needs a new row before bulk work continues.

`additions.csv` columns: `table` (`records` or `notes`), then the columns of `records.csv`, then those of `notes.csv` not already listed (that is, `note_id`, `feature_as_written`, `occurrence`, `alternative_group`, `firmness`, `k`, `n`, `percent`, `how_seen`, `basis`, `evidence_type`, `reason_as_written`, `agreement`, `source_quote`). Leave the other table's columns empty.

## After review

`apply_review.py` applies verdicts and additions; `check_records.py` must then pass. Fix anything it reports by a further verdict or addition, never by editing the final tables by hand. Write `process/review/review_report.md`: rows kept, fixed, deleted, escalated and added, one line per kind of fix, and the tables and figures you swept.
