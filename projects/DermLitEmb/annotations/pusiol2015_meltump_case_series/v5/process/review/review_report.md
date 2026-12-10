# Review of pusiol2015_meltump_case_series (skill version 5)

**Paper.** Pusiol et al., Acta Dermatovenerol Croat 2015;23(3):185-194: a series of 14 melanocytic tumours of uncertain malignant potential (MELTUMP), 8 with clinical pictures and 5 with dermoscopy, plus a Discussion with the AFIP MELTUMP definition and dermoscopic clues to melanoma.

**Result.** Reader tables: 12 records, 88 notes. Records: 12 kept, 0 fixed, 0 deleted. Notes: 76 kept, 12 fixed, 0 deleted, 0 escalated. Added: 4 notes, 0 records. Final tables: 12 records, 92 notes. `check_records.py`: 0 problems, 0 warnings.

## Kinds of fix

- **Broken-sentence quotes (N7 to N10).** The dermoscopy count sentence in Results is cut by figure legends; each quote now carries the whole unbroken part after the cut.
- **Non-exclusive pair (N75, added N501).** "black or brown dots irregularly distributed" on the melanoma presentation became two present, hedged notes (black dots, brown dots).
- **Shared adjective distributed (N85, added N502).** The checklist item "irregular dots and globules" became "irregular dots" and "irregular globules", both optional and stated.
- **One vessel type per note (N89, added N503 and N504).** Case 7's "irregular vessels (glomerular, linear and hairpin) throughout the lesion" became three notes: glomerular, linear and hairpin vessels.
- **Checklist comment wording (N80, N81, N83, N84, N85, N86).** Changed to the default "From cited Argenziano 7-point checklist; combining logic not stated in paper."

The decisions the researcher had already locked (R11, N49, the 7-point checklist on R12, the excluded "Dimension more than 6 mm" count, N1, N64, N77) were checked and left as they are.

## Swept for omissions

- **Table 1, all 14 rows and all columns.** SITE and SEX AGE match every case record. Every CLINICAL FEATURES and DERMOSCOPY cell (cases 1, 3, 4, 6, 7, 12, 13, 14) is carried. Cases 2, 5, 8, 9, 10 and 11 have no clinical or dermoscopic description, so they have no record. ASSESSMENT, MITOGENICITY/THICKNESS/TIL and COMMENT are histology or management. The PDF pages 5 to 8 were checked against the grid and agree.
- **Figures 1 to 8.** Every macroscopy panel A, every dermoscopy panel B (Figures 3, 5, 6, 7) and the Figure 8 legend are carried. The microscopy panels are not recorded.
- **Results paragraphs and the Discussion.** These were read in full. Left out on purpose:
  - "No patients presented with ulceration" sits among the histological microstaging attributes (thickness, mitoses, TIL), so it cannot be read as clinical without guessing.
  - The counts of lesions per body region give no appearance.
  - "suggestive of malignant melanoma" and "features of malignancy" are impressions, not features.
  - The SAMPUS definition gives only histology and depth, with no clinic-visible feature.
  - The Discussion's repeat of the ABCD counts duplicates R1.
- **Note on R12.** The melanoma clues on R12 ("Of particular value ...", present) and the cited 7-point checklist items (optional) partly overlap in meaning, for example "irregular pigment network" and "atypical pigment network". Both lists are kept because each is stated in the paper and the default never omits checklist items. Only the verbatim duplicate, "atypical vascular pattern", is merged (N78).
