# Reading report: fried2021_dermoscopy_delphi

Read on 2026-12-01 with READER_INSTRUCTIONS.md, version beta 1.

## What kind of paper this is

A modified Delphi survey (JAMA Dermatology 2021): 26 pigmented-lesion experts voted on which diagnoses and which dermoscopic features of each diagnosis a dermatology resident should know. The prose (introduction, methods, discussion, limitations) is about dermoscopy teaching and survey logistics and is out of scope. Everything in scope sits in Tables 1 to 3 and the legend of Figure 2, roughly a quarter of the paper by length. The paper reports no lesions of its own, no frequencies, and no reasons for any feature.

## What I recorded

36 lesion records: 32 `typical_presentation` (one for each of the 32 diagnoses that reached consensus) and 4 `case` (the four teaching images in Figure 2). No `study_group`.

146 notes, all dermoscopic, all `consensus`, none cited, none with a mechanism. 116 are table features that reached consensus, which matches the paper's own count. 26 are table features that were proposed but did not reach consensus (116 + 26 = 142, the number the paper says was voted on). 4 are the Figure 2 images, of which one (image C) was rejected. Every rejected item has a `reader_comment` beginning "DID NOT REACH CONSENSUS", so it can be filtered out.

Quote check: all 182 quotes (36 in lesion_records.csv, 146 in notes.csv) were found in the text file after collapsing whitespace in both. I took the round percentages and the assignment of features to diagnoses from the PDF, because the text file scrambles the table columns.

## Where the instructions were unclear or did not fit

1. **Vote percentages have no column.** Rule 3 says to put a table cell in `k`, `n` or `percent`, but the column definitions say these count lesions, "never experts or votes". Every number in this paper is a share of panel votes. I left `k`, `n` and `percent` empty and wrote both rounds in `reader_comment`, as the `reader_comment` definition suggests for consensus statements. This makes the one quantitative thing the paper offers available only as free text. A column for level of agreement would fix it.

2. **Features that failed consensus.** Twenty-six table rows (for example "Rosette sign" under basal cell carcinoma, 42% then 12%) were proposed and rejected. The panel was voting on whether a resident must know the feature, not on whether it occurs, so `absent` would be wrong, and `present` overstates it. Rule 9 says not to drop silently, so I recorded them as `present`, `hedged`, with the flag above. `hedged` is a stretch of its definition. The instructions need a ruling: leave these out, or give them their own value.

3. **Table rows versus "one feature per note".** Many rows join terms with a slash or brackets ("Ulceration/erosion", "Blue structures (blue-white veil, blue-gray structures)", the long "Strawberry pattern" row). The row is what the panel voted on, and in three places the footnotes say the panel chose to merge or to keep apart. I kept one note per row and did not split. Rule 2 does not say what to do when the source itself defines the unit.

4. **Quotes from table rows cannot "stand alone".** A row label such as "Rosette sign" is all there is to quote; it appears under four diagnoses and the quote does not show which. The diagnosis heading and the feature are not adjacent in the text file, so a longer quote is impossible. The record's own quote is likewise only the diagnosis name.

5. **Qualifiers inside a feature name.** "Hairpin vessels, usually with whitish halo" and "Blue-black coloring (when thrombosed)", "Fibrillar pattern (soles only)", "(superficial BCC)", "(pigmented SCCIS)": the hedge or condition applies to part of the feature or to a subtype. `firmness` has no way to say this; I used `plain` and explained in the comment. Subtype-only features were kept under the parent diagnosis rather than given records of their own.

6. **Alternative patterns.** Under "Overview of benign nevi patterns" and "Benign patterns of acral nevi" the rows are alternatives (a naevus shows one of them). `present` on each reads as if all occur together.

7. **Headings that are not diagnoses.** "Overview of benign nevi patterns", "Overview of melanoma characteristics" and "Dermoscopic features of the face" are counted by the paper among its 32 diagnoses. I gave each a record; the face one is class `OTHER` with `body_site` "face". "Atypical fibrillar pattern" is printed at diagnosis indentation but has two voting rounds; I recorded it as a feature of acral lentiginous melanoma.

8. **Classes.** The ten class names are given without member lists. Seborrheic keratosis, lichen planus-like keratosis, clear cell acanthoma, sebaceous hyperplasia and subungual haemorrhage fit none and went to `OTHER`. Solar lentigo could be `FLAT_PIG` or a benign epidermal proliferation; I used `OTHER` as told for unsure cases. I was less strict for actinic keratosis (`INDET_EPI`), Bowen disease and keratoacanthoma (`SCC`), where I chose the class and noted the doubt; "if unsure, choose OTHER" would otherwise empty those classes. A short list of which diagnoses belong to each class is needed.

9. **Teaching images as cases.** Figure 2 shows four dermoscopic images proposed for "comma-shaped (curved) blood vessels" in intradermal naevi; the legend says the panel accepted A, B and D and rejected C. I made four `case` records, with `evidence_type` `consensus` (a panel judged the image; the authors did not report an observation). Whether a teaching image is a case is not covered. For image C the paper says only that it was "not sufficiently representative", not that the vessels were absent.

10. **Diagnoses with nothing said about them.** Twenty diagnoses were proposed and rejected (poroma, halo nevus, nevoid melanoma, desmoplastic melanoma, melanoma arising within a nevus, onychomatricoma, onychopapilloma, lichen planus, psoriasis, vasculitis, Merkel cell carcinoma and others). No feature is stated for any of them, so I made no record. The instructions do not say whether a record without notes is wanted.

11. **An inconsistency in the paper.** Three rows in Table 1 ("Short fine telangiectasias (superficial BCC)", "Surface scale" under pigmented actinic keratosis, "Sharp, cut off borders (scalloped/moth-eaten)") carry the mark for "did not reach consensus" yet scored 84% to 100% in round 2. I counted them as consensus because only then does the total reach the paper's 116; each is flagged. Five other rows score below 70% without the mark and I counted them as rejected. "Lichen planuswlike keratosis" is the paper's own misprint and is copied as printed.

12. **`body_site` for site-defined diagnoses.** For acral and nail diagnoses the site is part of the name; I entered "acral" and "nail", which goes slightly beyond "as written".
