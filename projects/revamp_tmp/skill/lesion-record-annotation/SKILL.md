---
name: lesion-record-annotation
description: Read one dermatology paper and write down, as lesion records with exact quotes, what it says about how skin lesions look in the clinic (by eye, clinical imaging, dermoscopy or examination). Use when annotating a paper for the literature lesion database, or when reviewing such annotations. Leans towards few, well-supported records.
---

# Lesion-record annotation

Version 4, 2026-12-08. Version 3 (2026-12-04) with Nicole's rulings of 2026-12-08: any qualifying word makes a statement hedged and never, by itself, optional (rule 7); the occurrence value `required` is renamed `present`; a list of criteria that the paper points back to starts with the opening sentence of its passage (rule 3).

You read **one paper** and produce two tables and a short report. The tables become a database with one row per lesion record. Each feature in a record must be backed by an exact quote from the paper.

**The governing principle is sparsity.** A missing record costs little; a false or unsupported record costs a researcher's time and trust. When in doubt, write no record and mention the passage in your report.

Before writing any record, ask: **does this passage say how this lesion looks, in a way a clinician could see or feel?** If not, there is nothing to record.

## Record kinds

| `record_kind` | What it is | Example |
|---|---|---|
| `case` | One lesion on one patient that the paper itself describes, including a figure legend that describes the pictured lesion in words. | The forearm papule in Mahmood 2026. |
| `study_group` | A set of the paper's own lesions, with one diagnosis, whose appearance the paper reports together ("all 6 had ..."). | The 6 pigmented featureless melanomas in Menzies 1996. |
| `typical_presentation` | How a diagnosis looks in general: a guideline, a consensus list, a discussion, a differential diagnosis. One record per diagnosis, as specific as the paper is. | "Subungual melanoma" in Garbe 2025. |
| `diagnostic_rule` | A decision rule that combines features by count or logic ("neither of these and at least one of those"). One record for the whole rule. It is not a lesion. | Menzies 1996, Table 2. |

## Files to write

`records.csv`, one row per record:

| Column | Content |
|---|---|
| `record_id` | `R1`, `R2`, ... |
| `paper_id` | Given to you. |
| `record_kind` | One of the four kinds above. |
| `diagnosis_as_written` | The paper's own words, as specific as the paper is ("acral melanoma", not "melanoma"). |
| `class` | One of `NEVUS`, `DF`, `VASC`, `FLAT_PIG`, `INDET_EPI`, `INDET_MEL`, `INFLAM`, `BCC`, `SCC`, `MEL`, or `OTHER` (see the end of this file). If unsure, `OTHER`. |
| `n_lesions` | 1 for a case; the count for a study group; otherwise empty. |
| `part_of` | For a study group or case drawn from a larger group that also has a record: that record's id. Otherwise empty. |
| `body_site` | As written, when the paper ties the record to a site; otherwise empty. |
| `patient` | Age and sex as written, for a case; otherwise empty. |
| `rule_name` | For a rule: its name if the paper names it; otherwise a few of the paper's words. Empty for other kinds. |
| `rule_min_count` | For a rule with "at least k of these features": k. Otherwise empty. |
| `quote` | The sentence, legend or table title that introduces the lesion, group, diagnosis or rule, copied exactly. |
| `location` | Page and section, or table or figure number. |
| `reader_comment` | Only what you were unsure about. |

`notes.csv`, one row per feature of a record:

| Column | Content |
|---|---|
| `note_id` | `N1`, `N2`, ... |
| `record_id` | The record this feature belongs to. |
| `feature_as_written` | The feature in the paper's words, short and able to stand alone ("blue-white veil"). Never a pointer such as "the previous criteria". |
| `occurrence` | `present`, `optional` or `absent` (rule 7). In a rule record also `counted` (rule 9). |
| `firmness` | `stated` or `hedged` (rule 7). |
| `k`, `n` | Only when the paper counts lesions: k of n lesions showed the feature. Never experts or votes. |
| `percent` | A percentage of lesions as written, when no count is given. |
| `how_seen` | `naked_eye`, `clinical_imaging`, `dermoscopy`, `examination` (touch, palpation, a bedside manoeuvre), `history` (change over time as reported), or `depth_location` (rule 1). |
| `basis` | `direct` (the quote names the feature for this diagnosis), `resolved_reference` (rule 3) or `explicit_parent` (rule 4). |
| `evidence_type` | `observational` (reported, no reason given), `mechanistic` (the feature is said to result from a process that comes from the condition), `causal` (the feature goes with a process said to cause the condition), `consensus` (a panel, guideline or named rule agreed on it). |
| `reason_as_written` | For `mechanistic` and `causal` only, the paper's words. |
| `agreement` | For `consensus`: the final share of the panel as a fraction from 0 to 1, if the paper gives one. Otherwise empty. |
| `quote` | The exact text that makes the statement about this record's diagnosis. |
| `source_quote` | For `resolved_reference` and `explicit_parent` only: the exact text elsewhere in the paper that names the feature. Otherwise empty. |
| `location` | Page and section, or table or figure number, of `quote`. |
| `reader_comment` | Only what you were unsure about. |

Quotes are copied character for character from the text file, long enough to stand alone, at most two sentences. For a table, quote the row label as it appears in the text file and give the table number in `location`. If the text file breaks a sentence (page break, scanning damage), quote the longest unbroken part that still carries the statement. A quote must come from the passage about this record: when the same words occur twice in the paper, copy the occurrence that belongs to this lesion, with enough around it to tell them apart.

**Tables.** If you are given a second file `text/<paper id>.tables.txt`, it holds the paper's tables one column at a time, with every row under its own diagnosis. Read the tables from that file, not from the main text, and quote a row as it stands there (a label that runs over two lines is quoted with the numbers that sit between its parts, or by its first line alone). If no such file is given and you cannot tell from the text which diagnosis a table row belongs to, write no note for that row and name the table in your report.

`reading_report.md`, at most one page of plain prose: what kind of paper; how many records of each kind and how many notes; **passages you considered and left out, with one line of reason each**; and where these instructions did not fit.

## The rules

Each rule has one worked example from the four trial papers.

**1. Clinic-visible features only.** Record what can be seen by eye, on clinical imaging, on dermoscopy (surface microscopy, epiluminescence microscopy), or found by examination. Do not record histology, immunohistochemistry, molecular or cellular findings, Breslow thickness, or anything needing a biopsy. Where the paper says which layer a lesion sits in, that may be kept as one note with `how_seen` = `depth_location`; it does not count as a clinic-visible feature.

> Mahmood 2026, the case: "a non-tender, 7 mm erythematous pink dermal papule (without epidermal changes), overlying a skin colored, poorly demarcated subcutaneous nodule" gives notes (non-tender by examination; 7 mm, erythematous pink, papule by naked eye; and so on). "Immunohistochemical analysis revealed strong positivity for SOX10" and "slender, stellate spindle cells" give nothing.

**2. No description, no record.** A lesion that is only named, counted, listed in a history, an examination or a differential, or given a generic label, gets no record. A study cohort is not a record unless the paper says how its lesions look. A record with no clinic-visible note must not exist. Lesions from other authors' papers that this paper summarises get no record of their own; a general statement the paper draws from them may go to the typical presentation.

> Mahmood 2026: "Multiple seborrheic keratoses and cherry angiomas were observed on the torso. Two pigmented papules, consistent with nevi, were identified on the lower back." No record for any of these: they are mentioned, not described. Menzies 1996: "a training set of 62 invasive melanomas and 159 nonmelanomas" and the diagnosis counts of its Table 1 give no record.

**3. Resolve references.** When the paper points back ("the previously mentioned features", "the above criteria", "none of the 9 positive criteria"), find the features it points to and write one note per feature, with `basis` = `resolved_reference`, `quote` = the pointing sentence and `source_quote` = the text that names the feature. "Lacks", "none of", "without" give `absent` on each. If the same sentence then asserts one of those features as present, the assertion wins for that feature. When the pointer carries a quantifier over a list you can identify ("lacks most of the mentioned criteria", "may lack the previous features"), write one note per member of the list, `absent` and `hedged`, and say "most of" (or the paper's word) in `reader_comment`. The list is every criterion the passage has named up to that point, beginning with its opening sentence: "the mentioned dermatoscopic criteria" in Garbe 2025 takes in "an asymmetry of structures and multiple colors" as well as the characteristic and the additional features that follow. If you cannot tell which list is meant, write no note and say so in the report.

> Menzies 1996, Figure 1 left: "This lesion had none of the 9 positive criteria required for diagnosis." Nine notes on that case, each `absent`, `stated`, `resolved_reference`: blue-white veil, multiple brown dots, pseudopods, radial streaming, scarlike depigmentation, peripheral black dots/globules, multiple (5-6) colors, multiple blue/gray dots, broadened network, with `source_quote` the Table 2 row label of each.

**4. Records stand alone, but inherit only what the paper says they inherit.** A subtype's record should carry everything the paper attributes to it, so copy the parent diagnosis's features into it **only when the paper explicitly says they apply** ("in addition to", "additional criteria", "any of the previous criteria may be present", "as in other melanomas"). Use `basis` = `explicit_parent` and put the parent's sentence in `source_quote`. Occurrence and firmness are those the linking sentence gives ("any of the previous criteria might be present" gives `optional`, `hedged`); when the linking sentence only adds to the parent's list ("additional criteria ... are common in invasive melanoma"), the copied features keep the occurrence and firmness they have in the parent's record. Copy the list the linking sentence points to and nothing wider. Never copy features because you know the subtype belongs to the parent.

> Garbe 2025: "A parallel ridge pattern and irregular diffuse pigmentation are the main dermatoscopic features of acral melanoma (ALM), although any of the previous melanoma criteria might be present." The acral melanoma record gets the two main features (`present`, `direct`) and one note for each previously listed dermatoscopic melanoma criterion (`optional`, `hedged`, `explicit_parent`). By contrast, "Subungual melanoma manifests as a pigmented nail band ..." says nothing about the general criteria, so the subungual record gets none of them.

**5. Differential statements give paired records.** When one sentence sets two diagnoses against each other on a feature, write the feature in both records, with the value the sentence gives each. Only values the sentence states: do not turn "its absence argues against X" into "X has it".

> Menzies 1996: "Pigmented basal cell carcinomas may prove difficult to differentiate from hypomelanotic melanomas; however, the former often have maple leaf-like areas and multiple blue/gray globules, which are rarely seen in melanoma." Pigmented basal cell carcinoma: maple leaf-like areas and multiple blue/gray globules, each `present`, `hedged` ("often"). Melanoma: the same two features, each `absent`, `hedged` ("rarely"). Each record is named as the sentence names it: the second is "melanoma", not "invasive melanoma" or "hypomelanotic melanoma".

**6. An image is not text evidence.** A figure legend that describes the pictured lesion in words is text and may give a case. A picture shown as an example or a counterexample of a named feature, with no description of that lesion, gives nothing. Never describe what you see in an image.

> Fried 2021: "Figure 2C gives an example of an image that was rejected by the panel as not sufficiently representative of the designated feature, in this case comma vessels." No record and no note.

**7. Occurrence and firmness are different columns, and a hedge is never an option.**

`firmness` is about the wording only. It is `hedged` whenever the sentence qualifies the statement with any word of frequency or doubt: "usually", "typically", "generally", "often", "common", "frequently", "may", "might", "can", "sometimes", "occasionally", "rarely". All of these are one category. It is `stated` when there is no qualifier, or when the paper gives an exact count.

`occurrence` says whether the feature belongs to the picture.

- `present`: the paper describes the lesion or diagnosis as having the feature, however hedged. This is the value for any descriptive statement.
- `absent`: the paper says the lesion or diagnosis does not have it, however hedged.
- `optional`: the paper itself presents the feature as one that a lesion of this diagnosis may or may not have. **A hedging word alone never makes a feature optional.** There are four situations:
  1. the paper calls it an extra criterion, not needed for the diagnosis ("additional criteria", "additional features such as", "any of the previous criteria might be present");
  2. it is one of several alternatives of which a lesion shows one or some ("brown-black, or red-pink", "various combinations of", a heading such as "patterns of benign nevi"), or it excludes another feature of the same record ("usually heavily pigmented ... can be also amelanotic");
  3. the paper limits it to a subtype, a site or a stage ("(pigmented SCCIS)", "soles only", "first ... later ...", "with the evolution of the tumor");
  4. the paper counts it in some lesions and not in others (k of n with 0 < k < n, or a percentage of lesions).

| The paper's wording | occurrence | firmness |
|---|---|---|
| "is characterized by", "shows", "features include", "main features", all n of n | `present` | `stated` |
| a description with any qualifier: "usually", "typically", "often", "common", "may show", "can be seen", "sometimes" | `present` | `hedged` |
| an extra criterion, an alternative, or a feature limited to a subtype, site or stage | `optional` | `stated`, or `hedged` if the sentence also qualifies it |
| k of n with 0 < k < n, a percentage of lesions | `optional` | `stated` |
| "rarely", "may lack", "usually absent", "lacks most of" | `absent` | `hedged` |
| "no", "lacks", "without", "none", 0 of n | `absent` | `stated` |

> Menzies 1996: "the former often have maple leaf-like areas" gives `present`, `hedged`: a description with a qualifier. Garbe 2025: "Additional criteria e.g., blue-white veil and polymorphic vessels are common in invasive melanoma" gives `optional` (extra criteria), `hedged` ("common"). "Ulceration and a nodular component might develop with the evolution of the tumor" gives `optional` (a stage), `hedged` ("might"). "Melanoma is almost always growing" gives `present`, `hedged`, `how_seen` = `history`.

**8. Do not expand optional features.** Write one record with each feature marked. A script later builds the combinations. Counts go in `k` and `n`.

> Menzies 1996: "Of these hypomelanotic featureless melanomas, all showed some pigment under surface microscopy, none had a pigment network visible, and abundant telangiectases were present in 2 of 3." One study group of 3 with three notes: some pigment (`present`, 3 of 3), pigment network (`absent`, 0 of 3), abundant telangiectases (`optional`, 2 of 3).

**9. A diagnostic rule is one rule record.** Give it `record_kind` = `diagnostic_rule`, the diagnosis it decides, and one note per feature: `absent` for features that must not be found, `present` for features that must all be found, `counted` for features of which at least `rule_min_count` must be found. If the paper names a rule and its features without saying how they combine, mark the features `present` and say so in `reader_comment`. Do not also make a lesion record out of the rule's features, and do not write the combinations out. A list of typical features with no combining logic is a typical presentation, not a rule.

> Menzies 1996, Table 2, with "for an invasive melanoma to be diagnosed, it must have neither of the 2 morphological negative features and 1 or more of the 9 positive morphological features": one rule record for invasive melanoma, `rule_min_count` = 1, two `absent` notes (point and axial symmetry of pigmentation; presence of only a single color) and nine `counted` notes.

## Further points

- **Use the paper's words** for features and diagnoses. No translation into standard terms. One feature per note; a sentence listing several features gives several notes that share a quote.
- **Absent means the paper says absent.** A feature the paper does not mention gets no note.
- **Keep the paper's own lesions apart from general statements.** What the authors saw goes to the case or study group; what they say about the diagnosis in general goes to a typical presentation.
- **Size, colour, shape, number and symmetry are features.** Put a measurement in the feature text ("7 mm", "diameter larger than 5 mm").
- **Consensus lists** (Delphi tables, guideline criteria): one typical presentation per diagnosis, one note per feature that reached consensus, `occurrence` = `present`, `agreement` filled; `firmness` is `hedged` only if the row itself carries a qualifier. `agreement` is the share of the expert panel, never a count of lesions, so it does not go in `k` and `n`. The final share decides whether a feature reached consensus: at or above the paper's stated threshold (70% in Fried 2021) it gets a note, below it gets none. Where a footnote or mark contradicts the share (a row printed as "did not reach consensus" at 88%), follow the share and say so in `reader_comment`. Where the heading presents the rows as alternatives ("patterns of benign nevi"), each is `optional`, `stated`. A heading that is a body site and not a diagnosis gets no record.
- **A feature limited by the paper to a subtype, a site or a stage** ("(pigmented SCCIS)", "soles only", "first ... later ...") keeps that limit in the feature text and is `optional`, `stated`.
- **Name each record as its sentence names the diagnosis.** Do not move a statement to a more specific or a more general diagnosis than the one the sentence is about.
- **When the prose is hard to pin down, give priority to what the paper sets out explicitly:** a table of criteria, a stated rule, a figure legend. In Menzies 1996 that is Table 2 and the sentence that says how its features combine. Leave ambiguous prose out and name it in the report.
- **Do not fill gaps** from your own knowledge of dermatology.
- **A paper may be mostly out of scope** (staging, treatment, genetics). Few records, or none, is a valid result.

## What not to record

Histology, stains and molecular findings; thickness and staging; treatment, prognosis, epidemiology, age and sex distributions; lesions only mentioned; cohorts and training sets; diagnosis counts; other authors' case series as records; rejected consensus items; pictures without a description; features implied by an argument; sensitivity and specificity figures; anything you would have to guess.

## The ten classes

`NEVUS` benign melanocytic proliferations; `DF` benign fibro-histiocytic soft tissue proliferations; `VASC` benign vascular proliferations; `FLAT_PIG` flat melanotic pigmentations that are not melanocytic naevi; `INDET_EPI` indeterminate epidermal proliferations; `INDET_MEL` indeterminate melanocytic proliferations; `INFLAM` inflammatory or infectious diseases; `BCC` basal cell carcinoma and other malignant follicular adnexal proliferations; `SCC` malignant epidermal proliferations; `MEL` malignant melanocytic proliferations. Anything else, or anything you are unsure of: `OTHER`.

## After reading

A second agent reviews your tables against `REVIEWER.md` in this folder: for each record it looks for the passage and tries to reject it. Records it cannot support are deleted. Then mechanical checks run (`check_records.py`): every quote must be found in the text, every record must have a diagnosis and at least one clinic-visible note, no feature text may be a pointer, and every cell must hold an allowed value.
