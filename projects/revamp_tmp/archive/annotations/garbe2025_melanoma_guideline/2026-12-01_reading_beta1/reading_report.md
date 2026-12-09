# Reading report: garbe2025_melanoma_guideline

Reader instructions: beta 1, 2026-12-01. Read on 2026-12-01.

## The paper

A European consensus guideline on the diagnosis of melanoma (Part 1: Diagnostics, update 2024). Most of it is out of scope, as expected for a guideline: epidemiology, prevention, staging tables, imaging, mutation testing, familial melanoma, pregnancy, follow-up, and the reference list. Roughly five per cent of the text is in scope: section 7.1 (clinical and dermatoscopic diagnosis), the legends of Figures 2 and 3, the marker list in section 7.2, the subtype descriptions in section 7.3, and a few isolated sentences in sections 2, 5 and 11.2. The whole text file was read; the reference list and the conflict-of-interest statements were only skimmed.

## Counts

Eighteen lesion records: twelve typical presentations (melanoma in general and eleven named forms of it), six cases (the six pictured lesions of Figures 2 and 3), no study groups. All eighteen are class MEL. There are 120 notes: 110 observational, 7 consensus, 3 mechanistic, none causal; 106 plain and 14 hedged; none with counts or percentages.

Quote check: all 138 quotes (18 in the records table, 120 in the notes table) were found in the text file after collapsing runs of whitespace to one space in both. None needed fixing.

## Where the instructions were unclear or did not fit

1. **Consensus versus observational in a guideline.** The whole paper is a consensus guideline, but its descriptive sentences ("Melanoma is dermatoscopically characterized by…") are not voted recommendations; the ten recommendations with consensus rates are all about what to do, none about how a lesion looks. I used `consensus` only for the two named rules (ABCD, EFG) and `observational` for everything else. A reader who took "a guideline agreed on it" literally would mark all 85 typical-presentation notes as consensus. The instructions need to say which.

2. **`cited` when the reference sits at the end of the paragraph.** In section 7.1 the first two sentences on dermoscopy of melanoma carry no reference, and "[56–60]" follows the third. Following the wording ("the sentence carries a reference") I wrote `no` for the first two and said so in the comment, although the references plainly cover them. More generally, a guideline has no data of its own, so "not the paper's own data" is true of every sentence.

3. **Frequency words and `firmness`.** "Usually", "often", "almost always", "common" qualify a statement but in the opposite direction to the listed examples ("may", "occasionally"). I marked these `plain` and named the word in the comment; "may", "might", "can", "less frequently" I marked `hedged`. The instructions should rule on high-frequency qualifiers.

4. **Figure lesions as cases.** The legends of Figures 2 and 3 describe six pictured lesions with no patient, age, sex or statement of histology. I recorded them as `case` with `not_stated`. The instructions do not say whether an illustrative figure in a review or guideline is a case.

5. **Absence of an unnamed set.** "Amelanotic melanoma lacks most of the mentioned dermatoscopic criteria" and "Nodular melanoma (NM) may lack the previously mentioned diagnostic features" state absence of a list by back-reference, the first only for "most of" it. I wrote one `absent` note for each with the phrase as the feature; splitting into the named features would have meant deciding which ones. Likewise "any of the previous melanoma criteria might be present" for acral melanoma.

6. **Definitions.** Several in-scope sentences define rather than describe: melanoma in situ ("confined within the epidermis"), desmoplastic and amelanotic melanoma, and the definitions of ulceration (section 5) and microsatellites (section 7.2), which say what the feature is when present, not that melanoma has it. I recorded all of them, the last two as `hedged` on the general melanoma record with a comment; I am not sure they belong.

7. **One feature per note, for colours and compound phrases.** "Multiple colors, including various combinations of brown, black, blue, red, white, and gray" was kept as one note because no single colour is asserted; "black, grey, and brown pigmentation" in a figure case was split into three. "Brown flat pigmented lesion" was kept whole. The rule does not say how far to split adjectives.

8. **`how_seen` when the paper does not say.** Section 7.3 mixes clinical and histological description without naming the method ("vertical growth phase", "irregular, poorly circumscribed pigmentation"). I assigned naked eye or histopathology by the sense of the sentence and flagged it, which sits uneasily with rule 8. "Firm" (EFG rule) is felt, not seen; I used `other` (palpation). Immunohistochemistry markers also went to `other`.

9. **History and change over time.** "Growing", "changing shape and/or colors", and staged descriptions ("first as a macular lesion that slowly evolves into a plaque") are about evolution, not appearance at one moment. Recorded, with the stage in the comment; there is no column for it.

10. **Overlapping diagnoses.** Subungual melanoma is described separately from acral melanoma although the paper says acral lentiginous melanoma is palmoplantar or subungual; "amelanotic" and "amelanotic/hypomelanotic" melanoma appear in different sections; one sentence speaks of "invasive SSM and NM" together (one note on each record). The instructions say one row per diagnosis but not how to treat nested or merged ones. Body site for a typical presentation also had to be assembled from more than one passage.

11. **Mechanistic boundary.** Only two passages give a reason outright (tumour-induced neo-vascularisation in lentigo maligna melanoma; "a vertical growth leads to a nodular component" in acral melanoma). The sentence on superficial spreading melanoma links the macular stage to the horizontal growth phase without saying "because"; I left it observational.

12. **Left out, deliberately.** The differential diagnoses in section 7.1 (seborrheic keratosis, dermatofibroma, basal cell carcinoma and others) are only named, with no feature, so no records were made. Body-site statements for the WHO sun-damage groups, the remark that cumulative sun damage is "assessed by the degree of solar elastosis on biopsy specimen" (no statement that any melanoma type shows it), naevus counts and solar lentigines as risk factors, the definitions of satellite and in-transit metastases, and "newly developing subcutaneous nodule(s), pigmentation changes" in the follow-up section were treated as epidemiology, staging or follow-up. The one follow-up sentence that does state an appearance (repigmentation at the border of the scar) was recorded as R12, with a diagnosis label I had to assemble myself.

13. **Class for in situ disease.** I put melanoma in situ and lentigo maligna under MEL; the class list does not say so.
