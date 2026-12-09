# Review report: mahmood2026_perineuriomatous_nevus (skill version 5, Stage 1)

**Paper:** case report of one perineuriomatous melanocytic nevus (PN) on the right mid-forearm of a 73-year-old man, with clinical and dermoscopic images (Figure 1), histology (Figure 2), immunohistochemistry (Figure 3) and a literature summary (Table 1).

**Result:** 26 reader rows (3 records, 23 notes): **19 kept, 7 fixed, 0 deleted, 0 escalated**; **9 added** (1 record, 8 notes). After the review the tables hold 4 records and 31 notes. `check_records.py`: 0 problems, 0 warnings.

## Fixes, one line per kind

- **Wording (N8, N9):** nodule features restored to the paper's word order ("skin colored subcutaneous nodule", "poorly demarcated subcutaneous nodule").
- **Evidence type (N11):** the peripheral pigment network becomes `mechanistic`. The Discussion gives its histological correlate ("corresponds to focal background basal pigmentation at the lesional edge"). The quote is restored with its hyphen ("ill-defined").
- **Comment states the default, not a doubt (N18 to N21):** the leading "Usually" in the Table 1 clinical row is read as governing every item, so these notes stay `hedged`.

## Additions

- **R1, case:** pigment network "more defined along the superior edge and less defined inferiorly" (N501, `dermoscopy`; given only in the Figure 1b legend). "white scale secondary to background xerosis" (N502, `dermoscopy`; the attribution to the background skin stays in the feature text). "discrete papule" (N503, `naked_eye`) and "larger subcutaneous nodule" (N504, `examination`), both from the Discussion.
- **R101, new study group:** banal compound melanocytic nevi. These are the paper's own two lesions on the lower back, described as "Two pigmented papules" (N505 pigmented, N506 papules, `naked_eye`). Class NEVUS from `classes.py`.
- **R2, typical presentation:** "multiple soft, pale papules on the trunk" from one cited report. Recorded as N507 soft papules (`examination`) and N508 pale papules (`naked_eye`), both `optional`, with the limit (the patient with multiple lesions) kept in the feature text.

## Checked and confirmed

- **How each feature was seen:** every feature of the case appears in the case prose, so all are `naked_eye` or `examination` (non-tender, palpable nodule). Dermoscopy findings are `dermoscopy`. The Figure 1a legend adds nothing beyond the prose, so no note is `clinical_imaging`. The only feature that appears in the legend alone (N501) belongs to the dermoscopic panel.
- **Classes:** PN gives NEVUS ("contains melanocytic nevus"); dermatofibroma gives DF (exact match).
- **Dermatofibroma (R3):** holds only the peripheral network the sentence gives it. Under rule 5, the "absence argues against" clauses go to R1 as `absent` (N14, N15).

## What was swept

- **Table 1, every row and column:** Clinical presentation (all four bullets), Synonym, Size, Histopathology, Histopathological differential diagnosis, Immunohistochemistry, Clinical behavior. Checked against the PDF page.
- **Figure legends:** Figure 1a and 1b. Figures 2 and 3 are histology and immunohistochemistry only.
- **Prose:** Simple Summary; Abstract; Introduction; sections 2 (history), 2.1, 2.2, 2.3, 2.4; Discussion 3.1 to 3.4; Conclusions.

## Left out on purpose

- **Lesions only named:** seborrhoeic keratoses, cherry angiomas, blue nevi, basal cell carcinomas, the two earlier melanomas (Breslow thickness only), and the clinical differential (cyst, lipoma, metastasis).
- **Epidemiology:** age, sex, site frequency, and the McAfee site counts (another group's series).
- **Desmoplastic melanoma:** only age and "sun-damaged skin of the head and neck" are given, in a histological differential, with no description of how it looks.
- **Depth:** the Table 1 histology row on dermal or subcutaneous position repeats the depth already held by N21.
- **Global statements:** "predominantly amelanotic, stromal nature" and "rather than a characteristic pigmented melanocytic lesion" are summaries covered by the existing pink and pigment-network notes.

## Adjudication (Stage 2), 2026-12-09

Five additions were withdrawn by the adjudicator under rule 2, so the final tables do not carry them:
- R101 with N505 and N506 ("Two pigmented papules, consistent with nevi, were identified on the lower back"): a lesion given only a generic label is mentioned, not described. This exact passage was the researcher's own worked example of "no record" in skill version 4.
- N507 and N508 ("one report describes a patient with multiple soft, pale papules"): another author's single patient, not a general statement about the diagnosis.
The reviewer's original file is kept as additions_before_adjudication.csv.
