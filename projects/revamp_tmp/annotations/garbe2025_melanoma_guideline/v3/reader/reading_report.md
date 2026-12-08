# Reading report: garbe2025_melanoma_guideline

Read on 2026-12-04 with the lesion-record annotation skill, version 3.

**Kind of paper.** A European consensus guideline on the diagnosis of melanoma (staging, imaging, molecular testing, follow-up). Only section 7.1 (clinical and dermatoscopic diagnosis), the legends of Figures 2 and 3, the opening of section 7.3 (subtypes) and one sentence of the definition say how lesions look. The rest is out of scope.

**What was written.** 16 records and 115 notes.

- 9 typical presentations: melanoma, invasive melanoma, amelanotic melanoma, acral melanoma, lentigo maligna melanoma, subungual melanoma, mucosal melanoma, nodular melanoma, superficial spreading melanoma.
- 6 cases: the six lesions described in words in the legends of Figure 2 (A to C) and Figure 3 (A to C).
- 1 diagnostic rule: the EFG rule (Elevated, Firm, Growing).
- No study groups.

Quotes were copied by program from the text file; a line break inside a sentence is written as a single space.

**Passages considered and left out.**

- "lesions displaying one or more of the aforementioned ABCDE criteria" (section 7.1): reads like a counting rule, but the paper lists only A to D and never names E, and the same four features are already in the melanoma record as typical features. No rule record.
- "ugly duckling sign" (the lesion not alike the others): a way of searching, not a description of the lesion.
- The clinical differential diagnosis list (naevi, seborrheic keratosis, dermatofibroma, basal cell carcinoma and others): named only.
- Satellite, in-transit and nodal metastases: defined by distance and site, not by appearance.
- Desmoplastic melanoma, lentigo maligna melanoma in section 7.3, in situ melanoma: histology, age and site only.
- "more frequently localized on the ear, nose, and face" (amelanotic melanoma) and the body-site statements on sun-damage groups: site distributions.
- "repigmentation at the border of the scar" and "newly developing subcutaneous nodule(s)" (follow-up): warning signs of recurrence, no diagnosis described.
- Nodular melanoma "early clinical features not conforming to the well-established warning signs of ABCD": already covered by the four "may lack" notes.
- Reflectance confocal microscopy, impedance spectroscopy, tape stripping, artificial intelligence: methods and accuracy figures.
- Tables 3 to 8: staging, genes and follow-up schedule.

**Where the instructions did not fit.**

- Which list a pointer means. "Most of the mentioned dermatoscopic criteria" (amelanotic) and "any of the previous melanoma criteria" (acral) were read as the six "characteristic dermatoscopic features" plus the two "additional criteria" (blue-white veil, polymorphic vessels). "Asymmetry of structures" and "multiple colors", stated one sentence earlier with "characterized by", were not copied, because the paper does not call them criteria. For invasive melanoma only the six were copied. For nodular melanoma "the previously mentioned diagnostic features" was read as the four ABCD features only, not ulceration or growth.
- A named rule that the paper also presents as typical features. The ABCD features went to the melanoma typical presentation; the EFG rule became a rule record with all three features `required` because no combining logic is given. Its target diagnosis is written as nodular melanoma although the sentence itself says "a potentially aggressive melanoma".
- `evidence_type` in a guideline. Every statement here is, in a sense, guideline consensus. `consensus` was used only for the two named rules (ABCD, EFG); narrative sentences are `observational`. No agreement shares apply to appearance statements.
- Smaller points: "Typical ... features include" mixes a `hedged` and a `stated` cue (written as `required`, `hedged`); the lentigo maligna melanoma sentence promises four sequential patterns and names three; figure-legend features seen "in the clinical image" were given `clinical_imaging`; "no or little pigment on macroscopic or dermoscopic evaluation" has two ways of being seen and one cell.
