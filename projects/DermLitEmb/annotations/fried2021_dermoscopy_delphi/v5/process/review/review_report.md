# Review report: fried2021_dermoscopy_delphi (skill version 5)

**Paper.** Fried et al., JAMA Dermatology 2021: a modified Delphi survey of 26 experts. It agreed on 32 diagnoses and their dermoscopic features. Consensus needed at least 70% in the final round. The core is Tables 1 to 3 on PDF pages 4 to 6 (journal pages 192 to 194).

**Verdicts on the reader's 146 rows (31 records, 115 notes):** 143 kept, 3 fixed, 0 deleted, 0 escalated. **Additions:** none, so there is no additions.csv.

## Fixes, one line per kind

- **Quote cut short (N107, melanoma of the nail).** The quote stopped at "or" and left out the last word of the row label, "parallelism". It now quotes the whole label.
- **Quote spanning two rows (N94, amelanotic/hypomelanotic melanoma, White shiny lines).** The quote now gives only this row. The identical row under the melanoma overview (N74) is told apart by the location column, and the reader_comment says so.
- **body_site not a site name (R24, lentigo maligna melanoma).** "chronically sun-damaged skin of head/neck" became "head/neck". The full wording stays in diagnosis_as_written.

## Checks with nothing to correct

- **Class.** Every class equals the output of `classes.py`.
- **Agreement.** Every agreement equals the Round 2 share in its quoted row, checked by script.
- **Occurrence and firmness.** Features limited to a subtype, site or state are optional: superficial BCC, pigmented SCCIS, when thrombosed, and extrafacial. All other rows are present and stated. "Usually" only qualifies a phrase inside the feature (N18, N24, N36), so those rows stay stated.
- **Voted rows kept whole.** Rows such as "Ulceration/blood spots/hemorrhage", the strawberry pattern and "Hairpin (looped) or serpentine ..." each stay one note. Each one is a single voted feature. Footnote f of Table 1 records that the panel voted not to split one of them.
- **Count of features.** The reader's 115 notes plus the face pseudonetwork row make 116. This is the paper's own count of features that reached consensus, which supports the researcher's ruling on N113 to N115.

## Omission sweep (Pass 2)

- **Tables swept, every row and both vote columns:**
  - Table 1, nonmelanocytic lesions (PDF pages 4 and 5, with its continued part)
  - Table 2, melanocytic lesions (PDF pages 5 and 6)
  - Table 3, special sites and other (PDF page 6, right column)
  - The footnotes of all three tables
- **Rows that reached the 70% threshold.** Every row at or above 70% in the final round has a note, except two the researcher ruled out:
  - the face pseudonetwork row, which sits under a site heading;
  - nothing else is missing.
- **Rows below the threshold.** None of these has a note, which is correct: for example Rosette sign under BCC, the Spitz globular pattern, melanoma arising within a nevus, and trichoscopy.
- **Figures.**
  - Figure 1 shows the survey methods and describes no lesion.
  - Figure 2 shows images used as examples of comma-shaped vessels. They are pictures without a description, so they give no record (rule 6).
- **Text.** Results (panelist demographics, survey results, narrative comments) and the Discussion name diagnoses and vote counts. They describe no feature that the tables lack. The phrase "highly characteristic dermoscopic findings" for scabies names no feature.

## Mechanical gate

`apply_review.py` gives 31 records and 115 notes, with 0 exceptions. `check_records.py` gives 0 problems and 0 warnings.
