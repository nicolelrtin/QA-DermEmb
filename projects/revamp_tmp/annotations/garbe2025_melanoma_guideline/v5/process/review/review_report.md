# Review of garbe2025_melanoma_guideline (skill version 5, Stage 1)

**Paper:** European consensus-based interdisciplinary guideline for melanoma, Part 1: Diagnostics (Garbe et al., 2025). Appearance text is confined to section 2 (Definition), section 7.1 (Clinical and dermatoscopic diagnosis), section 7.3 (Subtypes of melanoma) and the legends of Figs. 2 and 3.

**Counts.** 144 reader rows (15 records, 129 notes): 133 kept, 11 fixed, 0 deleted, 0 escalated. Added 1 record and 6 notes. Final tables: 16 records, 135 notes. `check_records.py`: 0 problems, 0 warnings.

## Fixes, one line per kind

- **Body sites from section 7.3.** R4 (amelanotic/hypomelanotic melanoma) gets `ear, nose, and face` ("more frequently localized", noted in the comment). R6 (lentigo maligna melanoma) gets `sun-damaged body-areas; face`, because section 7.3 says LMM is "located predominantly on the sun-damaged body-areas" and "on the face" only applies to the dermatoscopic progression model.
- **Record name under the fuller form.** R9 changes from `SSM` to `superficial spreading melanoma (SSM)`, the form the paper spells out in section 6 and the Table 7 footnote.
- **Non-exclusive pair split.** N10 "changing shape and/or colors" becomes "changing shape", and "changing colors" is added as N501 (both present and hedged, as "almost always" requires).
- **Stage limit kept in the feature text (rule 7c).** N57 to N59, the sequential patterns of the LMM progression model, now carry "(one of four sequential patterns, LMM on the face)" in the feature itself.
- **Mutually exclusive colours.** N82 "brown-black" and N83 "red-pink in amelanotic tumors" (nodular melanoma) now share `alternative_group = pigmentation`.
- **Doubt removed from comments.** N60 and N61 now state the default that settles them: "have been linked to" is not on the hedge list, so `stated`. Their mechanistic evidence type is unchanged.

## Additions

- **R101, a `diagnostic_rule` for melanoma, "ABCDE criteria", with `rule_min_count` 1.** It comes from section 7.1: "detection of lesions displaying one or more of the aforementioned ABCDE criteria". This states a threshold, so it is not a cited checklist without logic. Its four `counted` notes (N503 to N506) are resolved from the ABCD sentence. The paper never spells out E, so E is left out and the omission is noted in `reader_comment`. The ABCD typical-feature notes on R1 (N3 to N6) are unchanged.
- **N502 on R1: the ugly duckling sign.** The note reads "lesion not alike the other lesions of the patient (ugly duckling sign)". It is `optional` and `stated`, because it is named as a basis of clinical diagnosis but not as present in every melanoma.
- **N501 on R1: "changing colors".** This is the second half of the split N10 (see above).

## Swept, and left out

- **Tables.** All tables on pp. 2, 3, 5, 6, 8, 9, 12, 14 and 15 were swept: evidence levels, TNM/AJCC staging (Tables 3 to 6), Table 7 (subtype by UV exposure and genes), the recommendation boxes and the follow-up schedule (Table 8). None describes how a lesion looks.
- **Figures.** Fig. 1 shows epidemiology only. The legends of Figs. 2A to C and 3A to C were checked against the PDF (pp. 7 and 8), and every described feature has a note.
- **Text.** Sections 2, 5, 6, 7.1, 7.2, 7.3, 8 to 11.2 were read in full. The following were considered and left out:
  - "Slow growing lentigo maligna": the only feature is history, so a record would have no clinic-visible note.
  - Desmoplastic melanoma: defined only by histology.
  - Satellite and in-transit metastases: defined by distance, not by appearance.
  - NM "early clinical features not conforming to ... ABCD": already carried by N76 to N79.
  - "Re-pigmentation at the border of the scar" (follow-up advice for melanoma in situ): patient advice, not a description of the lesion.
  - The differential-diagnosis list: names only.
  - RCM and immunohistochemistry: not clinic-visible.
- **Locked researcher decisions.** These were all respected and kept: guideline prose is observational; R4 merged; EFG as notes on R10; the pigmentation group on R1; ABCD and "primarily nodular" hedged; N102; the N118 typo; and Nicole's rulings on N22-N23, N52-N53, N76-N79, N84-N85 and N124-N125.
