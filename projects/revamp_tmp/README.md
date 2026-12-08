# Literature lesion database: restart, beta run

## Status, 2026-12-04

Nicole reviewed the first reading by hand (`annotations/feedback.md`) and found many false or unsupported records. The decisions taken with her that day, and the second reading made from them, are summarised here; the rest of this file is the record of 2026-12-01 and is unchanged apart from this section.

**Decisions of 2026-12-04.** Clinic-visible features only (eye, clinical imaging, dermoscopy, examination; no histology or molecular notes; depth may stay, marked as not morphological). No description, no record. References such as "the previously mentioned features" are written out. A subtype's record carries its parent's features only where the paper says so. Differential statements give paired records. An image used as an example is not text evidence. Firmness (stated, hedged) and occurrence (required, optional, absent) are separate columns. Optional features and diagnostic rules are stored once and expanded by script. Process: a written skill, one reviewing agent per paper, and mechanical checks. The unconfirmed "cited" and "histopathology confirmed" columns of beta 1 were dropped; the study group kind was kept, for the paper's own lesions only.

**What exists now.**

| File | Role |
|---|---|
| `skill/lesion-record-annotation/SKILL.md` | The reader's instructions, version 3. Replaces `READER_INSTRUCTIONS.md`, which is kept as the record of beta 1 with a note at its top. |
| `skill/lesion-record-annotation/REVIEWER.md` | The reviewer's checklist: find the passage, try to reject, verdict keep, fix or delete. |
| `check_records.py` | Mechanical checks on version 3 tables (quotes found, a diagnosis and a clinic-visible note per record, no feature text that is a pointer, allowed values). `check_quotes.py` still checks the first reading. |
| `apply_review.py` | Applies the reviewer's verdicts to the reader's tables. |
| `build_vectors.py` | Expands optional features and rules into vectors, with a limit of 32 per record. |
| `annotations/<paper id>/v3/` | The second reading: `reader/` (as read), `review/` (verdicts and the reviewer's questions), then `records.csv`, `notes.csv`, `vectors.csv` (final). Fried and Garbe also have `round1/`, the first attempt before the skill was revised. |
| `annotations/review_v3.md` | **The one file for Nicole:** counts before and after, each feedback point and whether it is fixed, and the 16 items that need her eye. |
| `text/fried2021_dermoscopy_delphi.tables.txt` | Tables of the Delphi paper re-extracted one column at a time with `pdftotext`, because the main text file mixes the two columns. |

**Result.** All four papers pass the checks. Records went from 82 to 63 and notes from 454 to 329. Every feedback point is met except two in Menzies 1996 that are partly met. To run the checks: `../../.venv/bin/python check_records.py`, then `../../.venv/bin/python build_vectors.py`.

**Next for Nicole.** Read `annotations/review_v3.md` and answer its 16 items; five of them are questions about the rules themselves.

Written 2026-12-01 by Claude, from the conversation with Nicole that day. This file records what we agreed, what Claude proposed and Nicole has not yet confirmed, and what is still open. A new session should read this file first, then `READER_INSTRUCTIONS.md`.

## What this folder is

A small trial of a simpler way to turn dermatology papers into a database of lesions described in the literature. It is a **beta run**: three papers, one reader each, checked by hand by Nicole. Its purpose is to settle the annotation rules and the shape of the database before anything is run in bulk. Nothing here replaces `projects/qa-dermemb-lit/` yet.

## Why a restart

The earlier project (`projects/qa-dermemb-lit/`, with Claude Science reading 607 papers) stalled on annotation and curation rules. Claude's reading of why, which Nicole broadly accepted:

1. **The reader was asked to answer fixed questions.** Each paper was read against the 500 image questions plus 758 literature questions. Nicole: the columns never needed to line up with the questions; that was an exploratory step, and it is where the project went wrong.
2. **The row of the database was never fixed.** Claims were stored per paper and class, frequency results per study group, answers per lesion record. Only 1,416 of 3,993 frequency results could be tied back to their lesion record.
3. **Each rule change took days.** A change meant a written request to Claude Science, a new release, a sync and a review. Request 001 (2026-11-26) is still unanswered.
4. **The product kept changing** (profiles, graded shortlist, observations, two vector sets), and each change added rules downstream of annotations that were not designed for it.
5. **Rules were tried on the whole corpus**, with no small hand-checked set to show whether a change helped.

## The goal, in three parts

1. **Notes.** Read papers and write down what each says about how lesions look, in the paper's own words, with exact quotes.
2. **Database.** Combine the notes into a database of lesions reported or described in the literature.
3. **Automatic collection.** Find and annotate new papers without hand work. This comes last: after the rules are settled, after a batched run, and after that run has been analysed.

## Agreed with Nicole (2026-12-01)

- **One row per lesion record.** A paper with three cases gives three rows.
- **Each row carries the lesion type:** one of the ten QA-DermEmb classes, and the paper's own wording of the diagnosis. Lesions outside the ten classes are kept, as "other", with the paper's wording.
- **No fixed question list.** The reader records what the paper says. Mapping to standard wording, or to the image questions, is a later and separate step.
- **Firmness** is recorded per note: how firmly the paper asserts the feature (stated outright, or hedged).
- **Evidence type** is its own column: observational, mechanistic, causal, consensus (Delphi and similar).
- **Mechanistic and causal are different** (Nicole's definitions):
  - mechanistic: "feature X is a result of biological mechanism Y, which comes from condition Z". The condition comes first; the feature follows from it.
  - causal: "feature X is intertwined with biological mechanism Y, which causes condition Z". The mechanism comes first; the condition follows from it.
- **Start very small.** A handful of hand-picked papers; Nicole evaluates the reader's notes herself.
- **Architecture** (Nicole's sketch, `revamped_architecture_proposal.HEIC`): Claude Science gathers, reads and annotates papers; Claude Code manages the project, develops the annotation rules and curates the database; GitHub sits between them.

## Proposed by Claude, not yet confirmed

- **Combine the two sketched designs.** From design A: one reader per paper, working independently and in parallel, and the original notes are never edited. From design B: the standard wording starts from consensus criteria and grows as new notes fail to match it, but as a curation step over stored notes, not while reading. Reason: reading papers one after another against a growing list makes the result depend on the order of papers, cannot run in parallel, and means re-reading when the list changes.
- **Frequency studies use the same notes, with a different kind of row.** A study group is one row; its features carry "k of n lesions" where a case carries present or absent. Cases and study groups are then built into two separate matrices. No separate gathering pipeline.
- **A third kind of row: the typical-presentation description.** Guidelines, Delphi lists, introductions and differential diagnoses describe a diagnosis in general, with no lesions behind the statement. They are recorded the same way and kept out of both matrices.
- **Three states per cell,** not two: stated present, stated absent, not mentioned.
- **"Cited" is a separate yes/no column,** not an evidence type, because a paper can repeat another paper's mechanistic claim. (Nicole's list of evidence types did not include it; Claude added the column.)
- **"How it was seen" column:** naked eye, dermoscopy, histopathology, other.
- **For the beta, the reading is done here** by agents on this machine, because the rules can be changed and re-run in minutes. Once the instructions hold, Claude Science reads the same papers from the same one-page instructions. If the two sets of notes agree, the instructions are complete enough to hand over for the batched run.

## Claude's comment on mechanistic versus causal

The distinction is sound: it is the direction of the arrow between the condition and the biology. Three cautions to test in the beta:

1. Papers seldom spell out the direction, so a reader may not separate the two reliably. If the readers' choices do not match Nicole's on the hand-check, the fallback is one type, "explained", with the reason kept in the paper's words so the split can be made later.
2. Causal statements are often about the surrounding skin or the patient (sun damage, a scar, chronic inflammation), not the lesion itself. Whether those belong in a lesion's notes is open.
3. The definitions say "malignant condition"; the instructions apply them to benign conditions as well.

## The beta run

**Papers** (in `papers/`, with extracted text in `text/`; both ignored by git):

| Paper id | What it is | Why it is a useful test |
|---|---|---|
| `mahmood2026_perineuriomatous_nevus` | Case report: one rare naevus on a forearm, with dermoscopy, histopathology and immunohistochemistry | One case; keeping the case apart from general statements and from the differential diagnoses |
| `fried2021_dermoscopy_delphi` | Modified Delphi survey: 32 diagnoses and 116 dermoscopic features agreed by 26 experts | Consensus statements with no lesions; many diagnoses in one paper |
| `garbe2025_melanoma_guideline` | European consensus guideline for melanoma diagnostics, 20 pages | Mostly out of scope (staging, imaging, genetics); tests whether the reader keeps to appearance |

| `menzies1996_featureless_melanoma` | Frequency study (Menzies and others, Arch Dermatol 1996): 107 invasive melanomas and 278 atypical non-melanomas scored for surface microscopy features. Added by Nicole after the first three. | Study groups and "k of n"; the PDF is a 1996 scan, so its text has recognition errors |

**Files:**

| File | Role |
|---|---|
| `READER_INSTRUCTIONS.md` | The one page a reader works from. Beta 1. |
| `annotations/<paper id>/lesion_records.csv` | One row per lesion record. |
| `annotations/<paper id>/notes.csv` | One row per feature stated about a lesion record. |
| `annotations/<paper id>/reading_report.md` | The reader's account, including where the instructions were unclear. |
| `check_quotes.py` | Checks that every quote occurs in the paper's text. |

**How it was run.** Three agents, one per paper, each given only `READER_INSTRUCTIONS.md`, the paper's text and its PDF. They did not see this file, each other's work, or the earlier project.

## Results of the first reading

Read on 2026-12-01 with instructions beta 1. The counts below come from `check_quotes.py`, run independently of the readers. No one has yet checked whether the notes are **correct**; the check only shows that every quote occurs in the paper's text and every cell holds an allowed value.

| Paper | Lesion records | Notes | Quotes not found | Evidence types |
|---|---|---|---|---|
| Case report (Mahmood 2026) | 11: 3 cases, 3 study groups, 5 typical presentations | 133 | 0 | 123 observational, 9 mechanistic, 1 causal |
| Delphi survey (Fried 2021) | 36: 32 typical presentations, 4 cases | 146 | 0 | 146 consensus |
| Guideline (Garbe 2025) | 18: 12 typical presentations, 6 cases | 120 | 0 | 110 observational, 7 consensus, 3 mechanistic |
| Frequency study (Menzies 1996) | 17: 5 study groups, 6 cases, 6 typical presentations | 55 | 0 | 53 observational, 2 mechanistic |

Three things stand out before any hand-check.

- **The format held.** Three very different papers each fitted into the same two tables, and each reader separated the paper's own lesions from general statements.
- **"Causal" was used once in 399 notes, "mechanistic" 12 times.** Either such statements are rare in these papers or the readers could not recognise them. Nicole's hand-check of the case report (where 10 of the 13 are) will show which.
- **More than a third of the case report's notes are immunohistochemistry** (53 of 133: one note per stain and tissue component). Whether stains belong in a database about how lesions look is a decision for Nicole.

### Where the instructions failed (from the readers' reports)

Each reader listed 12 or 13 problems; the full lists are in the `reading_report.md` files. The ones that more than one reader hit, or that change the shape of the tables:

1. **Consensus needs more than a label.** The Delphi paper's numbers are shares of expert votes, and there is no column for them (they are in the comment column). Features that were voted on and rejected (26 in the Delphi paper) have no value: they are neither present nor absent. In a guideline it is unclear whether every descriptive sentence is "consensus" or only the named rules; the reader chose the second.
2. **The rule for "cited" does not work.** It turns on whether the sentence carries a reference, but references often sit at the end of a paragraph, and a discussion announced as a literature summary leaves many sentences unreferenced. Two readers made inconsistent choices and said so.
3. **Firmness mixes two things.** "May show" is about how sure the authors are. "Usually", "often", "most cases" are about how often the feature occurs. The readers put the second group under "plain" for want of a better place. A separate column for the paper's frequency word would fix it.
4. **Pictured lesions.** Figures in the guideline and teaching images in the Delphi paper were recorded as cases (10 in all), with no patient and no histopathology. The instructions do not say whether an illustration is a case.
5. **Other authors' lesions.** The case report summarises earlier series ("three of four cases …"). The reader made them study groups marked as cited; they could equally be left to the original papers.
6. **The ten classes need a list of members.** Seborrhoeic keratosis, solar lentigo, actinic keratosis, Bowen disease, melanoma in situ and others were placed by guesswork or sent to "other".
7. **What counts as one feature.** Table rows that join terms ("Ulceration/erosion"), lists of colours, stains by tissue component, and a feature observed in one place and explained in another (recorded twice) were each handled differently.
8. **Things that are not present-or-absent.** Sizes and other measurements, findings by touch, change over time ("growing"), alternatives of which a lesion shows one, and a feature limited to a subtype or body site.

### What the frequency study added

Only 10 of its 55 notes are "k of n". This paper reports how many melanomas its diagnostic method missed and describes those nine; the feature-by-feature frequencies are in the authors' earlier paper. It is therefore a weak test of frequency tables, and a paper with a full table of features by diagnosis should still be tried. It did expose four problems of its own:

1. **Nested groups.** The 107 melanomas contain a training set of 62 and the 9 "featureless" ones, which split into 6 and 3, and the six pictured lesions come from those. Each level became a record, so one lesion is counted in up to four records, and adding up the lesion counts would count it several times. The records need a "part of" column naming the larger group.
2. **"None had it" loses its denominator.** "Absent in all 62" was entered as absent, with no numbers, because the instructions reserve "k of n" for counts. For a study group, none of n should be 0 of n.
3. **Groups with a count and no features.** The paper's table of 15 other diagnoses (61 dysplastic compound naevi, 23 seborrhoeic keratoses, and so on) says nothing about how they look, so the reader made no records for them. The 278 non-melanomas are therefore not in the tables at all.
4. **A diagnostic rule the paper builds itself.** Its nine positive features are given as features of melanoma with a specificity above 85%, and no frequency. That is neither an observation with a count nor a consensus; there is no evidence type for "a rule derived from this paper's data", and no column for sensitivity or specificity.

### Decided after the first reading

- **Level of agreement gets its own column** (Nicole, 2026-12-01): a fraction between 0 and 1, empty when the paper gives none. Claude's proposed additions, not yet confirmed: record the final voting round; add a yes/no column for whether the paper says the item reached consensus, because thresholds differ between papers; keep rejected items, marked "no", so that they stop needing a made-up value. To go into instructions beta 2.

### Decisions these raise for Nicole

- Are histopathology and immunohistochemistry in scope, or only what is seen on the skin and on dermoscopy?
- Is a pictured or teaching lesion a case?
- Are other authors' series recorded, or left to their own papers?
- Are features that a panel rejected recorded at all?
- Which diagnoses belong to each of the ten classes (a list exists in the main project and can be supplied to the reader)?

## What Nicole does next

1. Open one paper's PDF beside its `notes.csv` and `lesion_records.csv`. Mark each row: correct, wrong (and how), or should not be there. Note anything in the paper that should have been recorded and was not.
2. Read the three `reading_report.md` files: each lists where the instructions did not fit.
3. Decide the items under "Proposed by Claude, not yet confirmed".
4. Name a frequency study to add.

## Open questions

- Is the mechanistic and causal split kept, or merged into "explained"? (Decide from the hand-check.)
- Do causal statements about the surrounding skin or the patient belong in a lesion's notes?
- For Delphi and guideline papers, should the level of agreement be its own column? (It is in the comment column for now.)
- How are papers chosen for the first batched run, and how many?
- What happens to `projects/qa-dermemb-lit/`: its 607-paper list, the 354 texts held by Claude Science, and the 38 drafted consensus criteria are worth keeping; its grading and shortlist code is parked.
