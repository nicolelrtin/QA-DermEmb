---
name: lesion-record-annotation
description: Read one dermatology paper and write down, as lesion records with exact quotes, what it says about how skin lesions look in the clinic (by eye, clinical imaging, dermoscopy or examination). Use when annotating a paper for the literature lesion database, or when reviewing such annotations. Leans towards few, well-supported records; settles routine judgment calls by the default policy below instead of asking a person.
---

# Lesion-record annotation

Version 5, 2026-12-09. Changes from version 4: a default policy table settles routine judgment calls without asking anyone; a new column `alternative_group` marks mutually exclusive options; `percent` is a bare number; `consensus` only for voted items; a cited checklist without combining logic is a typical presentation, not a rule; classes come from `class_map.csv`; all examples are invented (none is taken from a paper used to test this skill).

You read **one paper** and write two tables and a short report. Every feature must be backed by an exact quote. **Sparsity governs:** a missing record costs little, a false one costs trust. Before any record, ask: **does this passage say how this lesion looks, in a way a clinician could see or feel?** If not, there is nothing to record.

## Inputs

- `text/<paper id>.txt`: the running text, page by page, two-column pages read left column first; figure legends are moved to the end of their page.
- `text/<paper id>.tables.txt`: every table twice, as a **grid** (one table row per line, cells separated by ` | `) and **as laid out on the page** (a row's label and its numbers on one line). Quote a cell from the grid, or a row label with its numbers from the layout.
- `text/<paper id>.extract_log.csv`: pages marked `read_from_image` (scans, sparse tables) must also be read in the PDF itself; the PDF wins when it and the text disagree, but quotes still come from the text files.

## Record kinds

| `record_kind` | What it is |
|---|---|
| `case` | One lesion on one patient that the paper itself describes, including a figure legend that describes the pictured lesion in words. |
| `study_group` | A set of the paper's own lesions, one diagnosis, whose appearance the paper reports together ("all 12 had ..."). |
| `typical_presentation` | How a diagnosis looks in general: a guideline, a consensus list, a discussion, a differential diagnosis, a cited checklist. One record per diagnosis. |
| `diagnostic_rule` | A decision rule whose **combining logic the paper states** (a threshold, or explicit "and/or/neither"). One record for the whole rule. Not a lesion. |

## records.csv

| Column | Content |
|---|---|
| `record_id` | `R1`, `R2`, ... |
| `paper_id` | Given to you. |
| `record_kind` | One of the four kinds. |
| `diagnosis_as_written` | The paper's words, as specific as the paper is. Merge within-paper abbreviation or slash variants of one entity into one record under the fuller form (default policy). |
| `class` | From `class_map.csv` (see "Classes"). |
| `n_lesions` | 1 for a case; the count for a study group; otherwise empty. |
| `part_of` | For a case or group drawn from a larger group that has a record: that record's id. |
| `body_site` | Site names only, as written (at most a few words). Never a sentence; a frequency statement goes to `reader_comment`. |
| `patient` | Age and sex as written, for a case. |
| `rule_name`, `rule_min_count` | For a rule only: its name (or a few of the paper's words), and k for "at least k of these". |
| `quote` | The sentence, legend, table title or table cell that introduces the record, copied exactly. |
| `location` | Page and section, or table or figure number. |
| `reader_comment` | Only what you were unsure about, and any default you applied that a reader would not guess. |

## notes.csv

| Column | Content |
|---|---|
| `note_id`, `record_id` | `N1`, `N2`, ...; the record the feature belongs to. |
| `feature_as_written` | The feature in the paper's words, short, able to stand alone. Never a pointer ("the previous criteria"). |
| `occurrence` | `present`, `optional` or `absent` (rule 7); in a rule record also `counted` (rule 9). |
| `alternative_group` | Empty for an independent feature. A shared snake_case label (`global_pattern`, `pigmentation`) on two or more `optional` notes of one record that are **mutually exclusive**: a lesion shows one of them. |
| `firmness` | `stated` or `hedged` (default policy). |
| `k`, `n` | Lesions: k of n showed the feature. Never experts or votes. For an `absent` note on a study group of known size, fill `k` = 0 and `n`. |
| `percent` | A share of the paper's own lesions when no count is given: a **bare number** 0 to 100 (`50`, `33.3`), never with `%`. |
| `how_seen` | `naked_eye`, `clinical_imaging`, `dermoscopy`, `examination`, `history`, `depth_location` (default policy). |
| `basis` | `direct`, `resolved_reference` (rule 3) or `explicit_parent` (rule 4). |
| `evidence_type` | `observational`, `mechanistic`, `causal` or `consensus` (default policy). |
| `reason_as_written` | For `mechanistic` and `causal`: the paper's words for the mechanism. Required. |
| `agreement` | For `consensus`: the panel's final share as a fraction 0 to 1, if given. |
| `quote` | The exact text that states this feature for this record's diagnosis. |
| `source_quote` | For `resolved_reference` and `explicit_parent`: the exact text elsewhere that names the feature. Otherwise empty. |
| `location`, `reader_comment` | As in records.csv. |

**Quotes** are copied character for character, at most two sentences, from the passage about this record (when the same words occur twice, copy the occurrence that belongs here). If the text breaks a sentence, quote the longest unbroken part that carries the statement. For a table, quote the cell or row label as it stands in `tables.txt`. The checker ignores white space and hyphens, nothing else.

**reading_report.md**: at most one page: kind of paper; records of each kind and notes; passages considered and left out, one line of reason each; defaults you applied that changed a value; where the skill did not fit.

## The rules

**1. Clinic-visible features only.** What is seen by eye, on clinical imaging, on dermoscopy, or found by examination. No histology, stains, molecular findings, Breslow thickness, or anything needing a biopsy. The layer a lesion sits in may be one note with `how_seen` = `depth_location` (not clinic-visible).

**2. No description, no record.** A lesion only named, counted or listed gets no record; a record with no clinic-visible note must not exist. A generic label is not a description: "a few brown macules on the back, probably lentigines" gives no record. Other authors' lesions get no record of their own, and neither does one cited patient ("one report describes a woman with ..."); a general statement drawn from several may go to the typical presentation.

**3. Resolve references.** For "the above criteria", "none of the 5 features", write one note per feature pointed to: `basis` = `resolved_reference`, `quote` = the pointing sentence, `source_quote` = the naming text. "Lacks", "none of", "without" give `absent`. A quantified pointer ("lacks most of the mentioned criteria") gives one `absent`, `hedged` note per member, with the quantifier in `reader_comment`. See the default policy for which list is meant.

**4. Inherit only what the paper says is inherited.** Copy a parent diagnosis's features into a subtype only when the paper says so ("in addition to", "any of the previous criteria may be present"): `basis` = `explicit_parent`, the linking sentence's occurrence and firmness. Never copy from your own knowledge.

**5. Differential statements give paired records**, each with the value the sentence gives it. "Its absence argues against X" does not say X has it.

**6. An image is not text evidence.** A legend that describes the pictured lesion in words is text; a picture shown as an example of a named feature, without description, gives nothing. Never describe what you see.

**7. Occurrence.** `present`: the paper describes the lesion or diagnosis as having it, however hedged. `absent`: the paper says it lacks it, however hedged. `optional`: the paper presents it as may-or-may-not: (a) an extra criterion; (b) one of several alternatives (then also `alternative_group` if they exclude each other); (c) limited to a subtype, site or stage, with the limit kept in the feature text; (d) found in some lesions and not others (0 < k < n, or a percent). **A hedging word alone never makes a feature optional.**

**8. Do not expand.** One record with each feature marked; counts in `k`, `n`.

**9. Diagnostic rules need stated combining logic.** `diagnostic_rule` only with a threshold (`rule_min_count`, features `counted`) or explicit boolean logic (`present` = must all be found, `absent` = must not be found). A named checklist the paper cites **without** stating how its items combine is never dropped and never made a rule: see the default policy.

## Default policy (apply it; do not escalate)

| Topic | Default |
|---|---|
| `how_seen` | Figure legend describing a clinical or macroscopic photo: `clinical_imaging`. Dermoscopy exam or dermoscopic image: `dermoscopy`. Appearance or size in prose or a table, modality unstated: `naked_eye`. Palpation, tenderness, consistency, a bedside sign: `examination`. Growth, evolution, duration, symptoms: `history`. Anatomical layer only (dermal, subcutaneous): `depth_location`. **Two modalities for one feature** ("visible by eye or by dermoscopy"): one note, the most specific modality (`dermoscopy` > `clinical_imaging` > `naked_eye`), the other named in `reader_comment`; never two rows. |
| `evidence_type` | `consensus`: **only** explicitly voted Delphi or panel items (with a share) or formally voted recommendations; never a guideline's unvoted prose or the authors' own data-derived model. `mechanistic`: the feature is explained as a result of the condition's biological or histological structure or process (condition, then mechanism, then feature); includes a histological correlate of a clinic-visible feature ("the grey dots correspond to melanin-laden macrophages"). `causal`: a mechanism that causes or drives the condition, with the feature tied to it (mechanism, then condition). Both need `reason_as_written`. `observational`: everything else: cases, study groups, unvoted guideline text, reviews, textbook summaries, the authors' own rules. |
| `firmness` | **Counts win:** with `k`/`n` or `percent`, `stated`, whatever the verb ("can be seen in 40%"). **Hedged** for: typical(ly), primarily, almost always, frequently, generally, usually, often, common(ly), predominantly, may, might, can, sometimes, occasionally, rarely, most, some, suggestive of, tends to. **Stated** for: characteristic(ally), defined as, manifests as, consists of, presents with, always, all, and plain declarative prose. A qualifier inside one feature phrase describes its look, not doubt about it ("dots, often with a pale rim"; "openings reminiscent of pores"): `stated`, unless the outer clause is hedged. |
| `occurrence` and `alternative_group` | `optional`, no group: features that can co-occur but are not obligatory (partial k/n, subtype, site or stage limits, extra criteria). `optional` with a shared group: mutually exclusive options (a list of global patterns, one per lesion; heavily pigmented versus amelanotic). When k/n counts in an `alternative_group` sum to less than n, the group means "at most one" (an implicit none state remains). A non-exclusive pair ("scaly or crusted"): two `present`, `hedged` notes, no group. A cohort summary statistic ("mean diameter 8 mm (range 4 to 12 mm)"): one `present`, `stated` note on the study group, no k/n. |
| Rule 3: which list | "The previously mentioned criteria" means the set the same section names explicitly, starting from the passage's opening sentence. Leave out any member the same passage asserts as present for that diagnosis, matching plain synonyms ("polychromia" matches "multiple colours"). |
| Rule 9: cited checklists | Paper states a threshold or boolean logic: `diagnostic_rule`. Paper names a checklist (any scoring rule or acronym) and lists its items without that logic: record each clinic-visible item under the target diagnosis's `typical_presentation`, `occurrence` = `optional`, `firmness` = `stated` (`present` only if the paper says every item must be found), `reader_comment` = "From cited <name>; combining logic not stated in paper". Never omit the items. |
| Quotes, typos, figures | Copy publisher typos verbatim ("network network") and name the typo in `reader_comment`. A figure's shared title applies to every panel ("Figure 4. Ulcerated basal cell carcinomas": each panel's case inherits "ulcerated"). Cited external studies get no `study_group`. Never invert a negative share ("30% lacked a network" is not "70% had one"); record it, if from the paper's own cohort, as `absent` with `percent` = 30, else omit. |
| Record names | Keep the paper's wording, but merge obvious within-paper variants of one entity ("LM" and "lentigo maligna"; "X melanoma" and "X/Y melanoma" when used interchangeably) into one record under the fuller form, variant named in `reader_comment`, duplicate notes merged. |
| Compounds | Distribute a shared leading adjective when clinically meant ("irregular dots and streaks": "irregular dots" + "irregular streaks"). Do not split an indivisible morphology ("streaks arising from a central blotch" is one feature). |
| Self-contradiction | When the paper contradicts itself (a table versus a legend), record the value with the more specific support (a described photo over a terse table cell), name the conflict in `reader_comment`. This is the one kind of item a reviewer may escalate. |

## Examples (invented)

**A case.** "Figure 3. A firm, dome-shaped violaceous nodule, 7 mm across, on the left calf of a 41-year-old woman; dermoscopy showed a central white patch and a fine peripheral network." One `case` (body_site `left calf`, patient `41-year-old woman`). Notes: firm (`examination`); dome-shaped, violaceous, nodule, 7 mm across (`clinical_imaging`, a described photo); central white patch, fine peripheral network (`dermoscopy`); all `present`, `stated`, `observational`.

**A study group with counts.** "Of the 20 lesions, 14 showed a blue-grey veil, none showed a regular network, and ulceration was seen in 35%." `study_group`, n_lesions 20. Blue-grey veil: `optional`, k 14, n 20, `stated`. Regular network: `absent`, k 0, n 20, `stated`. Ulceration: `optional`, percent `35`, `stated`.

**A voted consensus table with alternatives.** Table 2, "Global patterns of congenital naevi (final round, % agreement)": Reticular 92; Globular 88; Homogeneous 81; Cobblestone 40 (threshold 70%). One `typical_presentation` for congenital naevi; three notes (Cobblestone did not reach consensus), each `optional`, `stated`, `consensus`, `alternative_group` = `global_pattern`, agreement 0.92, 0.88, 0.81. The record stands for 3 vectors, not 8.

**A rule with combining logic.** "We diagnosed the tumour when at least two of the following were present: shiny white lines, arborising vessels, ulceration; and blue-grey ovoid nests were absent." `diagnostic_rule`, `rule_min_count` 2: three `counted` notes, one `absent` note.

**A cited checklist without logic.** "Clinicians may apply the WARN checklist (white areas, asymmetry, red dots, nodularity)." Four notes on the target diagnosis's `typical_presentation`, `optional`, `stated`, comment "From cited WARN checklist; combining logic not stated in paper".

**Mechanistic and causal.** "In these tumours the white streaks reflect dermal fibrosis produced by the lesion" gives white streaks, `mechanistic`, reason "reflect dermal fibrosis produced by the lesion". "Chronic ultraviolet exposure, visible as surrounding solar damage, drives the development of these keratoses" gives surrounding solar damage, `causal`, reason "Chronic ultraviolet exposure ... drives the development of these keratoses".

## Further points

- **The paper's words** for features and diagnoses; one feature per note; several features in one sentence share a quote.
- **Absent means the paper says absent.** An unmentioned feature gets no note.
- **The paper's own lesions** go to cases and study groups; general statements go to typical presentations.
- **Size, colour, shape, number and symmetry are features**; a measurement stays in the feature text ("7 mm across").
- **Consensus lists:** one typical presentation per diagnosis; one note per feature at or above the paper's threshold, by the final share (a footnote that contradicts the share loses; say so in `reader_comment`); `present` unless the heading presents alternatives. A heading that is a body site is not a record.
- **Name each record as its sentence names the diagnosis**; do not move a statement to a broader or narrower diagnosis.
- **Prefer what is set out explicitly** (tables of criteria, stated rules, legends) over ambiguous prose, and **do not fill gaps** from your own knowledge.
- **A paper may be mostly out of scope.** Few records, or none, is a valid result.

**Not recorded:** histology, stains, molecular findings; thickness and staging; treatment, prognosis, epidemiology, age and sex distributions; lesions only mentioned; cohorts and training sets without appearance; diagnosis counts; subgroup percentages without a stated lesion count (`n`) (cannot be recorded as a `study_group`); other authors' series; rejected consensus items; undescribed pictures; sensitivity and specificity; anything you would have to guess.

## Classes

Look the diagnosis up with `python classes.py "<diagnosis_as_written>"`, or by hand in `class_map.csv` in this folder: ignore case, accents, punctuation, plurals and British spelling; ignore anything after "arising in", "arising from" or "associated with" (a melanoma arising in a naevus is a melanoma); an exact entry wins, else the longest entry the diagnosis contains as whole words, else `OTHER`. Never guess and never leave a comment about the class.

The codes and the ten ISIC labels they stand for: `NEVUS` benign melanocytic proliferations; `DF` benign soft tissue proliferations, fibro-histiocytic; `VASC` benign soft tissue proliferations, vascular; `FLAT_PIG` flat melanotic pigmentations, not melanocytic naevus; `INDET_EPI` indeterminate epidermal proliferations; `INDET_MEL` indeterminate melanocytic proliferations; `INFLAM` inflammatory or infectious diseases; `BCC` malignant adnexal epithelial proliferations, follicular; `SCC` malignant epidermal proliferations; `MEL` malignant melanocytic proliferations; `OTHER` anything else. Placements that surprise: seborrhoeic keratosis, solar lentigo, lichen planus-like keratosis and clear cell acanthoma are `OTHER` (ISIC: benign epidermal proliferations); lentigo simplex and Spitz naevus are `NEVUS`; atypical Spitz tumour and MELTUMP are `INDET_MEL`; actinic keratosis is `INDET_EPI`; Bowen disease and keratoacanthoma are `SCC`.

## After reading

A reviewer with fresh context audits your tables under `REVIEWER.md` (every row, then every table, figure legend and Results paragraph for omissions), an adjudicator settles any disagreement by the default policy, and `check_records.py` must then pass with no problems. Rows the reviewer cannot settle go to one batch-level `REVIEW_EXCEPTIONS.md`, at most one or two per paper.
