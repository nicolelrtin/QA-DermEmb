# Review report: menzies1996_featureless_melanoma (skill version 5)

**Paper.** Menzies et al., Arch Dermatol 1996: invasive melanomas without specific surface microscopic features. A 1996 scan; I checked all five PDF pages against the text.

**Counts.** There were 100 reader rows (14 records and 86 notes). I kept 95, fixed 4 and deleted 1. Nothing was escalated. I added 9 rows: 4 records and 5 notes.

**Fixes, one line per kind**
- **Duplicate note merged.** N18 ("some pigment") and N21 ("only small areas of pigment") describe the same feature of the three hypomelanotic melanomas. I deleted N18 and kept N21, corrected N21's location to the abstract and named the Results wording in its comment.
- **Evidence type.** N15, the pigmented network on all 6 pigmented featureless melanomas, is now `mechanistic`, with the reason "indicative of their melanocytic origin".
- **Doubtful comments replaced by the default.** N14 keeps `dermoscopy` under the two-modality default, and its comment now names the naked eye as the other modality. N48, the large nodular component, keeps `naked_eye` because the legend calls these lesions "hypomelanotic nodules".

**Additions (all from the Comment section)**
- R101 (primary melanomas) has one note: true amelanotic, `absent`, hedged ("rare").
- R102 (locally recurrent cutaneous melanoma) has one note: true amelanotic, `present`, hedged. It is the second half of the paper's contrast with R101 (rule 5).
- R103 (hypomelanotic nodular melanomas) has one note: telangiectases, `present`, hedged. It pairs with the reader's R14, common dermal nevi (rule 5).
- R104 (superficial spreading melanoma, the passage on regression) has two notes:
  - multiple blue/gray dots in the early stage of regression: `optional`, `mechanistic`, with the reason "melanophages are seen as multiple blue/gray dots";
  - scarlike depigmentation in the late stage: `optional`, hedged.

**What I swept**
- **Table 1** gives diagnosis counts only, so it has nothing to record.
- **Table 2** is the rule (R1). The researcher had already locked it, and its rows match the PDF.
- **Table 3** gives counts and Breslow thickness only, so it has nothing to record.
- **Figure 1 and Figure 2:** I checked every panel legend against R5 to R10. None gives a body site or patient.
- **Text:**
  - the abstract's Results;
  - the Methods definitions of the 11 features (definitions of terms, not descriptions of lesions, so not recorded);
  - every Results paragraph (the two groups, the ABCD rule analysis and the patient histories);
  - every Comment paragraph (pigmented and hypomelanotic melanomas, amelanotic melanoma, telangiectases, the basal cell carcinoma differential, regression and history).

**Left out on purpose**
- The ABCD rule results are scores, not features.
- "The only example we saw ... with symmetrical pigmentation" has no defined group size, and N34 already records the case.
- "In hypomelanotic featureless melanomas, a history of rapid change, the presence of some pigment, and, in some cases, abundant telangiectases ..." only restates the counts already recorded on R4 and R2.
- I did not add the locked omissions (the "41% lacked" sentence and the Table 2 footnote).

**Mechanical check.** `apply_review.py` accepted the verdicts and additions, giving 18 records and 90 notes. `check_records.py` reports 0 problems and 0 warnings.
