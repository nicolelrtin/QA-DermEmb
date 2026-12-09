# Archive

Earlier sets of tables and the scripts and instructions that went with them. Kept as a record; nothing here is current, and the paths inside the two scripts are those of the time.

- `annotations/<paper id>/2026-12-01_reading_beta1/`: first reading, with `READER_INSTRUCTIONS.md`; checked by `check_quotes.py`; reviewed by hand in `2026-12-04_feedback_on_beta1.md`.
- `annotations/<paper id>/2026-12-04_reading_skill_v3/`: second reading, skill version 3; summarised in `2026-12-04_review_skill_v3.md`.
- `annotations/<paper id>/2026-12-08_rulings_skill_v4/` (Garbe and Menzies only): the second reading corrected by `apply_rulings_2026-12-08.py` after the rulings of 2026-12-08. Used as the comparison for the fresh version 4 reading of these two papers.
- `expand_vectors.py` (archived 2026-12-09, skill v5): generated full vectors from `vectors.csv`. Expansion is deferred to the formalized downstream project; the stored tables stay compact. Kept as a reference with two fixes made before archiving: `percent` written as "50%" no longer crashes it, and the redraw loop of sample mode stops after 1,000 attempts. It reads the v4 layout and ignores `alternative_group`.
- `build_v5_reader_2026-12-09.py`: built each paper's v5 reader tables from v4, applying the locked corrections of `handoff/V4_AUDIT_AND_FIXES.md`; its log is `annotations/<paper id>/v5/process/changes.csv`. It imports from the project folder, so it no longer runs from here.
