# Review of lallas2018_melanoma_in_situ_criteria (skill version 5)

Stage 1 adversarial review, 2026-12-09. Paper: Lallas et al., "Accuracy of Dermoscopic Criteria for the Diagnosis of Melanoma In Situ", JAMA Dermatology 2018.

**Rows:** 13 records and 247 notes reviewed. 257 kept, 3 fixed (R8, N234, N244), 0 deleted, 0 escalated, 6 notes added (N501 to N506). After applying the review: 13 records, 253 notes. `check_records.py` reports 0 problems and 0 warnings.

**Table 2 check:** a script read every k and n of the 216 Table 2 notes (eight study groups R1 to R8, 27 criterion rows each) from the grid view, which matches the PDF page. All 216 agree with the grid, the occurrence matches the count every time (0 gives absent, k < n gives optional), and every non-empty cell is covered apart from the "Regression type: No" and "Regression quantity: 0" rows, which are the complement of "Regression (any type)" and would only repeat it. All 13 classes agree with `classes.py`.

## Fixes, one line per kind

- **Occurrence and firmness (rule 7, hedge list):** N234. The Introduction says atypical network is "frequently seen in MIS", so on the melanoma in situ typical presentation it is now present and hedged, quoting that sentence, not an optional indicator.
- **Merged notes split (rules 7c and 8):** N244. The note limited to the extremities had also absorbed the Table 3 indicator for all melanomas, which has no site limit. The comment now says so, and the Table 3 indicator is its own note (N501).
- **Comment corrected:** R8. The comment said the paper gives no "flat" statement for the invasive melanomas. The Abstract counts them among the 1285 "flat, pigmented skin tumors", so a flat note is added (N506).

## Additions

- N501 (melanoma, R11): prominent skin markings, the Table 3 indicator for all melanomas.
- N502 (melanoma, R11): extensive regression of both types (blue-gray and white). From the Discussion, citing Zalaudek et al. Present, hedged ("more often").
- N503 (melanoma, R11): white shiny lines, an additional melanoma-specific criterion cited in the Limitations (polarized dermoscopy only). Optional.
- N504 (melanoma, R11): asymmetry. The Introduction says dermoscopy shows it before it is clinically evident. Present, dermoscopy.
- N505 (melanoma in situ, R9): regression, "frequently seen in MIS" (Introduction). Present, hedged. It sits beside the separate note for extensive regression (more than 50% of the surface).
- N506 (invasive melanoma, R8): flat, from the Abstract.

## Swept

- **Tables:** Table 1, every row (the sites, age and sex are pooled over all 1285 lesions, so they give nothing per group). Table 2, every row and all eight columns, checked by script and on the PDF page. Table 3, all four sections: melanoma in situ against all others, all melanomas against all others, melanoma in situ against atypical nevi, and melanoma in situ against invasive melanoma.
- **Figure legends:**
  - Figure 1 A and B, and Figure 2 A to C, show named features as examples and name no diagnosis for the pictured lesion, so they give nothing (rule 6).
  - Figure 2D names a melanoma and the features it shows. It is R13, kept.
- **Paragraphs:**
  - Abstract and Key Points.
  - Introduction (two statements added).
  - Methods inclusion and exclusion criteria.
  - Every Results paragraph: Results opening, Intraobserver Agreement, Univariate and Multivariable Analyses, MIS vs Atypical Nevi, MIS vs Invasive Melanoma, Sun Exposed vs Non–Sun-Exposed Skin.
  - Discussion, Limitations and Conclusions.

## Left out, with reason

- **Melanomas on sun-damaged against non–sun-damaged skin (Results).** These give percentages for angulated lines, prominent skin markings and irregular hyperpigmented areas, for subgroups of the paper's own melanomas whose size is never stated. A study group needs `n_lesions`, so the schema cannot hold them. They are not added. The differences were not significant.
- **Prominent skin markings "more frequently seen on the lower extremities" (Discussion).** No diagnosis is named, no figures are given, and the difference was not significant.
- **Definitions that name no diagnosis.** The Discussion definitions of a blotch and of the two types of regression, and the blotch legend of Figure 2C.
- **Table 3 heading against the text.** The heading over the last section reads "Indicators of melanoma in situ vs invasive melanoma". The text assigns multicomponent pattern and blue-white veil to invasive melanoma, and the Table 2 frequencies agree with the text. R10 follows the text and names the heading in its comment. Not escalated: the default for a self-contradiction settles it.
