# Instructions for reading one paper

> **Superseded on 2026-12-04.** The current instructions are the skill in `skill/lesion-record-annotation/SKILL.md` (reader) and `skill/lesion-record-annotation/REVIEWER.md` (reviewer). The text below is beta 1 of 2026-12-01, kept unchanged as the record of what the first reading was made from. Do not read new papers from it.

Version: beta 1, 2026-12-01. Drafted by Claude from the discussion with Nicole; not yet reviewed against any annotations.

You read **one paper** and write down what it says about how skin lesions look. You produce two tables and a short report. You do not pool, grade, rank, or rewrite the paper's words into standard terms. Someone else does that later, from your tables.

## What to record, and what to leave out

Record statements about the **appearance or tissue of a lesion**: what is seen with the naked eye, on dermoscopy, on histopathology, or with another imaging or staining method.

Leave out treatment, staging, prognosis, epidemiology, genetics without a visible feature, and study logistics. If most of the paper is out of scope (a guideline, for example), that is expected; say so in the report.

## Table 1: `lesion_records.csv`

One row for each lesion, or group of lesions, that the paper says something about. There are three kinds.

| Kind | What it is |
|---|---|
| `case` | One lesion on one patient. Three cases in a paper give three rows. Two lesions on one patient give two rows. |
| `study_group` | A set of real lesions with one diagnosis that the paper reports on together, such as "120 BCCs". |
| `typical_presentation` | A statement about how a diagnosis looks in general, with no particular lesions behind it: an introduction, a discussion, a guideline, a consensus list, a differential diagnosis. One row per diagnosis that the paper describes in this way. |

Columns:

| Column | Content |
|---|---|
| `record_id` | `R1`, `R2`, … within the paper. |
| `paper_id` | Given to you. |
| `record_kind` | `case`, `study_group` or `typical_presentation`. |
| `diagnosis_as_written` | The diagnosis in the paper's own words, as specific as the paper is ("acral lentiginous melanoma", not "melanoma"). |
| `class` | One of the ten classes below, or `OTHER`. If unsure, choose `OTHER` and explain in `reader_comment`. |
| `n_lesions` | 1 for a case; the number of lesions for a study group; empty for a typical presentation. |
| `body_site` | As written; empty if not stated. |
| `patient` | Age and sex as written, for cases; otherwise empty. |
| `histopathology_confirmed` | `yes`, `no`, `not_stated`, or `not_applicable` (typical presentations). |
| `quote` | The sentence that introduces the lesion or group, copied exactly. |
| `location` | Page and section, or table or figure number. |
| `reader_comment` | Anything you were unsure about. Empty otherwise. |

The ten classes: `NEVUS` (benign melanocytic proliferations), `DF` (benign fibro-histiocytic soft tissue proliferations), `VASC` (benign vascular proliferations), `FLAT_PIG` (flat melanotic pigmentations that are not melanocytic naevi), `INDET_EPI` (indeterminate epidermal proliferations), `INDET_MEL` (indeterminate melanocytic proliferations), `INFLAM` (inflammatory or infectious diseases), `BCC` (basal cell carcinoma and other malignant follicular adnexal proliferations), `SCC` (malignant epidermal proliferations), `MEL` (malignant melanocytic proliferations).

## Table 2: `notes.csv`

One row for each feature the paper states about a lesion record.

| Column | Content |
|---|---|
| `note_id` | `N1`, `N2`, … within the paper. |
| `record_id` | The lesion record the statement is about. |
| `feature_as_written` | The feature in the paper's own words, short ("arborizing vessels", "blue-white veil"). |
| `value` | `present`, `absent`, or `k_of_n`. |
| `k`, `n` | For `k_of_n` only: k lesions of n showed the feature. These count **lesions**, never experts or votes. If only a percentage is given, put it in `percent` and leave `k` empty. |
| `percent` | The percentage as written, if any. |
| `firmness` | `plain` if the paper states it outright; `hedged` if it qualifies it ("may show", "can be seen", "suggestive of", "occasionally"). |
| `evidence_type` | `observational`, `mechanistic`, `causal` or `consensus` (defined below). |
| `reason_as_written` | For `mechanistic` and `causal` only: the mechanism, in the paper's words. |
| `cited` | `yes` if the paper is repeating another source (the sentence carries a reference and is not the paper's own data); otherwise `no`. |
| `how_seen` | `naked_eye`, `dermoscopy`, `histopathology`, or `other` (name the method in `reader_comment`). |
| `quote` | The exact text the note comes from. |
| `location` | Page and section, or table or figure number. |
| `reader_comment` | Anything you were unsure about. For consensus statements, the level of agreement if the paper gives one. |

Evidence types:

| Type | When |
|---|---|
| `observational` | The paper reports that the feature is there (or is not), with no reason given. |
| `mechanistic` | The paper says the feature is a **result of** a biological process that comes from the condition. The condition comes first, the feature follows. Example: "arborizing vessels, because the tumour nests displace the dermal vessels". |
| `causal` | The paper says the feature goes with a biological process that **causes** the condition. The process comes first, the condition follows. Example: "surrounding solar elastosis, reflecting the chronic ultraviolet damage that drives the tumour". |
| `consensus` | The feature is listed because a panel or guideline agreed on it (a Delphi round, a named dermoscopy rule), not because this paper observed or explained it. |

If a statement is both consensus and explained, choose `mechanistic` or `causal` and say "also consensus" in `reader_comment`.

## Rules

1. **Use the paper's words.** There is no list of features to look for. Do not translate into standard terms.
2. **One feature per note.** Split a sentence that lists several features into several notes; they may share the same quote.
3. **Quotes are exact.** Copy from the text file you are given, character for character, long enough to stand alone and no longer than two sentences. For a table, quote the row label, put the cell in `k`, `n` or `percent`, and give the table number in `location`.
4. **Absent means stated absent.** Write `absent` only when the paper says the feature was not there. A feature the paper does not mention gets no note.
5. **Keep the case apart from the general.** What the authors saw in their own lesion goes to the case or study group. What they say about the diagnosis in general goes to a `typical_presentation` record, even in a case report.
6. **Differential diagnoses get their own records.** If the paper says how a different diagnosis looks ("unlike desmoplastic melanoma, which shows …"), make a `typical_presentation` record for that diagnosis and put the feature there.
7. **Figures count.** A figure legend that describes a lesion is text like any other. Do not describe what you see in an image yourself.
8. **Do not fill gaps.** If the paper does not say it, leave the cell empty. Do not use what you know about dermatology to complete a record.
9. **When unsure, record it and say why** in `reader_comment`. Do not silently drop it.

## Report: `reading_report.md`

In plain prose, at most one page:
- what kind of paper this is, and roughly how much of it was in scope;
- how many lesion records of each kind, and how many notes;
- every place where these instructions were unclear, did not fit, or forced an awkward choice, with the passage concerned. This is the most useful part: the instructions are being tested, not you.
