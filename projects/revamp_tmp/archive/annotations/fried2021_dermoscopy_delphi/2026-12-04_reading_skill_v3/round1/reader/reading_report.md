# Reading report: fried2021_dermoscopy_delphi

Date: 2026-12-04. Skill: lesion-record-annotation, version 3.

**Kind of paper.** A modified Delphi survey in which 26 experts voted on which dermoscopic diagnoses and features dermatology residents should know. It describes no patients and no lesions of its own. All usable content is in Tables 1 to 3, which list features under each diagnosis with the share of positive votes in two rounds.

**What was written.** 28 records, all `typical_presentation`; no case, study group or rule. 100 notes, all dermoscopy, `direct`, `consensus`. 97 are `required`/`stated`; 3 are `optional`/`hedged` because the row itself limits the feature ("when thrombosed", "pigmented SCCIS", "congenital nevi"). `agreement` (the round 2 share) is filled on 76 notes and left empty on 24.

**Passages considered and left out.**

- Table 1 rows carrying superscript a or b (for example "Short fine telangiectasias (superficial BCC)", "Surface scale" under pigmented actinic keratosis, "Sharp, cut off borders"): the footnote letters and the percentages contradict each other in the text file, so I could not tell which of these reached consensus.
- Rows that are clearly rejected (round 2 below 70%, or marked as not reaching consensus in Tables 2 and 3): rejected consensus items.
- "Glomerular (coiled) blood vessels" and "Hairpin vessels, usually with whitish halo" at the top of the continued column of Table 1: probably squamous cell carcinoma, but the text does not show which diagnosis they continue.
- "Red/purple/black ("dark") lacunae": displaced to the page foot; probably angiokeratoma, not certain.
- Sebaceous hyperplasia ("Crown vessels", "Pale yellow lobules around a central follicular opening"): its two rows are scattered among Table 2 rows, so no record.
- Amelanotic/hypomelanotic melanoma: the heading is displaced far from the four rows that probably belong to it (scarlike depigmentation, milky red areas, white shiny lines, atypical vascular pattern), which sit directly after the lentigo maligna melanoma rows. No record.
- "Irregular streaks (radial streaming, pseudopods)" and a second "Annular-granular pattern" row: displaced, diagnosis not determinable.
- Scabies and "Delta-wing jet with contrail sign": the row is displaced from the heading; the Discussion says only that scabies has "highly characteristic dermoscopic findings" without naming them.
- "Dermoscopic features of the face: Pseudonetwork pattern": a body site, not a diagnosis.
- Desmoplastic melanoma, nevoid melanoma, melanoma arising within a nevus, halo nevus, poroma, onychomatricoma, onychopapilloma, lichen planus, psoriasis, vasculitis, Merkel cell carcinoma: rejected or named without features.
- Figure 2 (comma-shaped vessels in intradermal nevi): pictures without description (rule 6).

**Where the instructions did not fit.**

- The consensus-list rule sets `required` for every agreed feature. For "Overview of benign nevi patterns" and "Benign patterns of acral nevi" the rows are alternative patterns (diffuse reticular, patchy reticular, globular, and so on) that cannot all hold at once. I kept `required` as instructed and flagged each note; `optional` would describe them better.
- `agreement` asks for the final share, but the two-column tables are interleaved in the text file. I filled it only where a label is followed by exactly two numbers before the next label, and left it empty otherwise. Some filled values may still be mispaired; they should be checked against the PDF.
- "One feature per note" against compound rows such as "Ulceration/erosion" or the strawberry pattern with its "+/–" components: I kept each table row as one note in the paper's words, since splitting would require deciding which parts the panel voted on.
- The skill gives no guidance on choosing a class for benign epidermal lesions (seborrheic keratosis, clear cell acanthoma, lichenoid keratosis); these went to `OTHER`. Actinic keratosis (`INDET_EPI`), keratoacanthoma (`SCC`) and lentigo simplex (`FLAT_PIG`) are marked as uncertain.
- Row labels broken over lines are quoted with the line breaks as they stand in the text file; the text "Lichen planuswlike" is extraction damage copied as found.
