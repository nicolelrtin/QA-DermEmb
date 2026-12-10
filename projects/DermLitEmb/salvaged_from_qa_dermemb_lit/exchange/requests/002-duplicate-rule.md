status: open
priority: high, needed before item 5 of request 001 is carried out
needed_for: release 1 (request 001); grading and the dermatologist's list
amends: request 001, item 5 and its duplicate acceptance check
approved: Nicole, 2026-11-30

# 002: the rule for duplicate evidence rows (replaces item 5 of request 001)

## Why
Request 001 item 5 defines a duplicate as two rows with the same paper, question, class and quote. On lit_v0 that rule catches 900 extra rows in `feature_frequencies.csv`, not the 263 the request quotes. Most of those 900 are not duplicates:
- **Different cells of one table.** For a table, the quote is only the row label, so the cells of one row look identical, as in DL034 "Branched vessels": 1/8, 4/4 and 1/26.
- **Different subgroups in one sentence**, as in DL099 "arborizing vessels … pigmented (74%) rather than non-pigmented (31%) BCCs".

Applying item 5 as written would delete these. Please use the rule below instead.

## The rule
**`feature_frequencies.csv`.** Two rows are duplicates when they share paper_id, question_id, mapped_class and quote, **and** the same numbers:
- the same freq_k and freq_n, where both are given;
- otherwise, the same frequency rounded to 2 decimals and the same freq_n (empty counts as equal to empty).

Keep the first and remove the others. Rounding catches the same table cell read twice with different precision, as in DL036 (0.581395 and 0.581).

**`text_links.csv`.** Two rows are duplicates when they share paper_id, question_id, target_class and quote, **and** the same direction and strength.

**Same quote, different numbers.** Rows that share paper, question, class and quote but differ in their numbers (or, for links, in direction or strength) are **kept**. If they are not from different table cells (different non-empty `table_cell`), set `needs_review = yes` and add a note saying why.

Log the counts removed and flagged in `methods_log.md`. On lit_v0 this rule removes 293 frequency rows and 86 link rows, and flags 116 frequency rows and 6 link rows for review. Release 1 will differ, since request 001 also changes rows.

## Acceptance (Claude Code will check, in place of the duplicate check in request 001)
- No two frequency rows share paper_id, question_id, mapped_class, quote and the numbers defined above.
- No two link rows share paper_id, question_id, target_class, quote, direction and strength.
- Every other group of rows sharing paper, question, class and quote either has distinct `table_cell` values or has `needs_review = yes`.
- `manifest.requests_resolved` contains "002".
