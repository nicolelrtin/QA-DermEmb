# QA-DermEmb: handoff v3 for Claude Science (supersedes the HANDOFF v2 Part B; Part A rules stay)

Paste this as a message in the existing Claude Science project, and save `RELEASE_SPEC.md` next to it in `reference/`.

## What changes
You remain the **literature-evidence producer** for QA-DermEmb. Scope v2.1 still governs how papers are read. From now on, your output stops at the **evidence layer**:

- **You do:** ingest, Readings 1–2, B-list maintenance, validation, re-reads, `methods_log.md`, and **releases** in the format of `reference/RELEASE_SPEC.md`.
- **You don't:** pool across papers, rank, grade evidence, build "typical presentation" profiles, choose features for the dermatologist, or make figures or pages. **Claude Code** (the lab's analysis repo) does all of that from your releases. If you think an analysis is needed, write it as a suggestion in `methods_log.md` under "Suggestions for analysis". Do not build it.
- `6_profiles/` and the root copies of `canonical_profiles.csv` and `profiles_summary.md` are **retired**. Move them to `working/archive/2026-11-26_profiles/` and note that in the log. They must not appear in any release.

## Keep the folder small
**Top level:** `README.md` (one screen), `methods_log.md`, `reference/`, `releases/`, `requests/`, `working/`.

- Folders `1_…` to `5_…` may stay until release v1 is written. Afterwards, **releases are the only deliverable**; the numbered folders move to `working/archive/`.
- No new top-level folders or files. Scratch goes in `working/`.
- The README lists only: the current release, open requests, and what you need from the user.

## Inbox
At the start of every session, read `requests/` for files with `status: open`. Answer each one with a `.response.md` and a new release, as RELEASE_SPEC describes. If a request conflicts with scope v2.1, say so in the response and wait for the user; do not improvise.

## Request 001 (from the user, via review on 2026-11-25/26): needed for release v1

### Context
The analysis grades each piece of evidence as **strong / supporting / not supporting** (definition below, so you know which fields it needs). That grading, and the subtype facets, need fields the current tables do not have.

**For your information only: Claude Code applies this grading, you don't.** Per (class × feature × paper) evidence item:
- **Strong:** either of these.
  - A group frequency **with counts** (n ≥ 20), feature present in ≥ 25% of lesions, exact/close match, from the paper's own data (not a cited claim).
  - A **towards** link with a stated tissue explanation (strength 1), exact/close match, not a cited claim.
- **Supporting:** association-only towards links; frequencies without counts or with n < 20; partial matches; cited claims; frequencies of 10–25%; individually described cases stating the feature.
- **Not supporting:** frequency < 10% or 0, statements of absence, away links (counted separately as contrary evidence), duplicate rows, rows that fail validation.

One strong paper is enough to put a feature on the shortlist. Thresholds are analysis parameters, so the extraction must not pre-filter on them.

### Asked changes
Add these columns to `feature_frequencies.csv` and `text_links.csv` unless stated otherwise:

1. **`diagnosis_as_reported`** on every row: the subtype or diagnosis wording that the statement is about, verbatim from the text (e.g. "acral lentiginous melanoma", "superficial BCC", "Spitz nevus"). Use the paper's own wording; Claude Code normalizes subtypes, so you don't. If the statement is about the whole class, give the class wording used in the text.
2. **`unit_id`** on `feature_frequencies.csv` rows that come from a Reading-1 group unit (empty otherwise). This lets the analysis show histopathology confirmation.
3. **`cited_claim`** (true/false) as its own column. Today it lives only in free-text notes.
4. **`has_counts`** (true/false) on `feature_frequencies.csv`: true only if freq_k and freq_n (or an explicit n) are stated. Rows that are qualitative statements without a number, currently stored as frequency 0 or with "no numeric frequency" notes, move to `text_links.csv` as association-only links, or are dropped with a log line.
5. **De-duplicate** exact duplicate evidence rows (same paper, question, class, quote) that come from different question blocks: 263 frequency rows and 87 link rows in the current tables.
6. **`unit_kind`** on `units.csv`: `described_lesion` (a specific case or a studied group with data) or `literature_summary` (a general or review statement grouped as a unit, e.g. "BCC, general/common presentation", a table row, a single feature). Rule: a group unit from a review, guideline or meta-analysis paper with no n is `literature_summary` unless the text gives its own data. Hand-check the borderline cases and log the counts. (This settles the open finding from the Reading-1 review: about 363 such units.)
7. **DL016:** set identity_check = `wrong_document` (the PDF is the JAMA Dermatol supplement) and reading_status = `excluded_other:wrong_document`, and remove its rows. LS131/LS138/DL359: record which language version was read.

### Method
Items 1–4 need the paper text. Use one request per paper over the paper's existing rows plus its text: annotate the rows, **do not re-extract them**. Batch papers as before (one paper per request), write results to disk after each paper, and keep quotes unchanged. Items 5–7 are code.

### Acceptance (Claude Code will check)
- Every frequency and link row has a non-empty `diagnosis_as_reported` and a boolean `cited_claim`.
- Frequency rows have `has_counts`, and no row with `has_counts = false` has frequency 0.
- There are no exact duplicates.
- `units.csv` has `unit_kind` for all units.
- The release manifest lists `requests_resolved: ["001"]`.

## Open decisions for the user (list in the README; don't decide them yourself)
- Re-read the 137 papers with flagged second-pass rows (cost), or ship v1 with the flags.
- Single-paper B list (395 questions): leave it unanswered in Reading 2 (the current state), or answer it later.
- Full-text gap: 253 papers have no text (148 paywalled, 87 open-access copies not in Zotero). When the user adds PDFs, they arrive as a new ingest batch and a new release.

## Rules of the road (unchanged)
- One model request per paper; write to disk after every paper.
- Verbatim quotes, checked in code.
- Failed papers are "not assessed", never "no descriptors".
- No PDFs or per-paper files as artifacts.
- Keep `methods_log.md` current.
- When you stop for review, report in plain prose: what you did, the counts, the uncertainties, and what you need.
