# Reading report: pusiol2016_meltump_case_series

Reading of 2026-12-08 with skill version 4, reader stage. Files: `records.csv`, `notes.csv` in this folder.

**What kind of paper.** A pathology case series of 14 melanocytic tumors of uncertain malignant potential (MELTUMP), mostly about histology, second opinion and sentinel node biopsy. The clinic-visible content is small: eight figure legends that describe the clinical picture (four of them also the dermoscopy), two sentences of counts in the Results, and a short dermoscopy passage in the Discussion.

**Records.** 13 records and 86 notes.

- 8 cases (R3 to R10): paper cases 1, 3, 4, 7, 12, 13, 14 (Figures 1 to 7) and case 6 (Figure 8).
- 2 study groups: R1, the 8 lesions with clinical pictures (diameter and the four ABCD counts); R2, the 5 lesions with dermoscopy (five feature counts).
- 2 typical presentations: R11 MELTUMP ("often quite bulky and frequently exophytic"), R12 melanoma on dermoscopy (six features).
- 1 diagnostic rule: R13, the 7-point checklist (seven features, no combining logic given).

**Passages considered and left out.**

- Cases 2, 5, 8, 9, 10, 11: Table 1 gives no clinical description for them; no record.
- Sizes of cases 4, 12, 13, 14 and the dermoscopy cells of Table 1 for cases 4, 12, 13, 14: the cells are interleaved line by line with other columns and cannot be quoted unbroken; the dermoscopy is taken from the intact figure legends instead, the sizes are dropped.
- Body site of cases 3 and 4: the SITE column cannot be aligned with certainty ("Trunk", "Back", "Right elbow", "Back" for cases 2 to 5); left empty.
- "The clinical features were suggestive of malignant melanoma in 6 of these 8 cases": a judgement, not an appearance.
- The ABCD rule as a rule record: the paper only applies it to count its own lesions and does not say what it decides; the counts are in R1.
- The repeat of the ABCD counts and "all 5 cases studied by dermoscopy showed some features of malignancy" in the Discussion: same content as the Results, which is quoted.
- The list of older names for MELTUMP (atypical Spitz tumors, cellular blue nevi with atypia and so on): names only.
- All microscopy parts of the legends, the ASSESSMENT and COMMENT columns, thickness, mitoses, lymphocytes, ulceration ("No patients presented with ulceration" sits among histological staging items), site and sex distributions, treatment and follow-up.
- Sensitivity and specificity of the 7-point checklist.

**Where the instructions did not fit or left me unsure.**

1. **A scrambled table with no tables file.** The skill says to write no note when the row cannot be told. Here some cells can be matched to a case because their wording repeats a figure legend that carries the case number. I used Table 1 for four sizes (cases 1, 3, 6, 7), for the dermoscopy of case 7 (which has no dermoscopy figure), and for age, sex and most sites. The quotes for case 7's dermoscopy are fragments ("A lesion devoid of evident", "vessels (glomerular, linear") that do not stand alone. The skill does not say whether matching by wording is allowed or how short a quote from a broken cell may be.
2. **`patient` and `body_site` have no quote column.** Age and sex come from Table 1 by column order, which cannot be shown by a quote; this is said in `reader_comment`.
3. **Diagnosis of a case in a paper with one diagnosis.** All cases are named MELTUMP; each also has its own histological assessment ("lentiginous compound dysplastic nevus with severe atypia ..."). I used the paper's common diagnosis for all eight.
4. **`how_seen` for "macroscopy" legends of clinical photographs.** I used `naked_eye`; `clinical_imaging` would also be defensible. The skill does not say which applies to a description of a clinical picture.
5. **`part_of` holds one id.** The dermoscopy cases belong to both groups; I pointed them to R2, which itself points to R1. Case 7 is put under R2 on the strength of its Table 1 dermoscopy cell.
6. **Counts without a stated denominator.** The ABCD sentence gives "4 lesions", "3 lesions" with no n; I took n = 8 from the sentences before. "3 lesions showed a Dimension more than 6 mm" conflicts with a median of 9.25 mm and range 6 to 15 mm; both are recorded as written. A group range ("6 to 15 mm") has no natural place in the occurrence scheme; I wrote it as one present note.
7. **A rule named without logic and deciding a different diagnosis from the paper's lesions.** The 7-point checklist is "for dermoscopic scoring in atypical melanocytic lesions" and "allows diagnosis of melanoma"; I named the record melanoma and marked all seven features present, as rule 9 directs, though that overstates the rule.
8. **R11 is doubtful.** "Bulky" and "exophytic" come from a pathology definition quoted from other authors; they may not be clinical observations, and `how_seen` is a guess. A reviewer may reasonably delete it.
9. **Mechanistic evidence.** "a blue-whitish veil corresponding to infiltrates of melanophages ..." gives a histological correlate; I marked it mechanistic, unsure whether a correlate counts as a reason.
10. **Text damage and a contradiction.** Line-end hyphens are lost in the text file ("bluegrayish", "blueblack"); the quotes keep the damaged form, the feature text restores the hyphen. Case 13 is "hypercromic" in the legend and apparently "hypochromic" in Table 1; the legend is followed.
11. **"reminiscent of"** (case 14, follicular structures reminiscent of comedo-like openings and milia-like cysts) is not in the list of hedging words; kept as one stated note.
