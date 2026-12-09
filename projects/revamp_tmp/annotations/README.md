# Annotation folders

Every set of tables is in a dated folder, `<paper id>/<date>_<short description>/`. **The last date is the current set.** Nothing lies loose in a paper's folder.

| Folder | What it holds | Status |
|---|---|---|
| `2026-12-01_reading_beta1` | First reading, 2026-12-01, with the first instructions (`READER_INSTRUCTIONS.md`). Tables are `lesion_records.csv` and `notes.csv`. | Superseded. Nicole's hand review of it is `2026-12-04_feedback_on_beta1.md`. |
| `2026-12-04_reading_skill_v3` | Second reading, 2026-12-04, with skill version 3: `reader/`, `review/`, then the final `records.csv`, `notes.csv`. | Superseded. Summarised in `2026-12-04_review_skill_v3.md`. |
| `2026-12-08_rulings_skill_v4` | The second reading corrected by script after Nicole's rulings of 2026-12-08 (`changes.csv` lists every change). Not re-read. | **Current** for Fried, Garbe, Mahmood and Menzies. Summarised in `2026-12-08_review_skill_v4.md`. |
| `2026-12-08_reading_skill_v4` | First reading from scratch with skill version 4. | **Current** for Pusiol 2016, the only paper that has it. |

In a current folder: `records.csv` (one row per lesion record), `notes.csv` (one row per feature), `vectors.csv` (the two joined, one sparse vector per record). `reader/` and `review/` hold the reading as it was before the reviewer's verdicts were applied.

Pusiol 2016 was read on 2026-12-08 by one reader agent and checked by one reviewer agent: 13 records and 86 notes as read, 12 records and 79 notes after review. The reviewer's questions for Nicole are in `pusiol2016_meltump_case_series/2026-12-08_reading_skill_v4/review/for_nicole.md`.
