# Reading report: garbe2025_melanoma_guideline

Read on 2026-12-04 under version 3 of the lesion-record annotation instructions.

**Kind of paper.** A European consensus guideline on melanoma diagnostics (Garbe et al., 2025). Most of it is out of scope: epidemiology, prevention, staging tables, imaging, histopathology reporting, molecular testing, familial melanoma, pregnancy and follow-up. The in-scope material is section 7.1 (clinical and dermatoscopic diagnosis), the legends of Figures 2 and 3, and a few sentences of section 7.3 (subtypes).

**What was written.** 16 records and 122 notes.

- 9 typical presentations: melanoma, invasive melanoma, amelanotic melanoma, acral melanoma (ALM), lentigo maligna melanoma on the face, subungual melanoma, mucosal melanoma, SSM, nodular melanoma (NM).
- 6 cases: the six lesions whose legends in Figures 2 and 3 describe them in words.
- 1 diagnostic rule: the EFG rule (Elevated, Firm, Growing).
- No study groups.

All records are class MEL. The mechanical check reported 0 problems.

**Passages considered and left out.**

- "lesions displaying one or more of the aforementioned ABCDE criteria" (7.1): no ABCD rule record, because the paper presents ABCD as "typical macroscopic features" and never says what E is. The four features are in the melanoma record.
- "ugly duckling sign" (7.1): a comparison between lesions of one patient, not a description of a lesion.
- The clinical differential diagnosis list (naevi, seborrheic keratosis, dermatofibroma, basal cell carcinoma and others): named only.
- "slow growing lentigo maligna (melanoma in situ)" and LMM "located predominantly on the sun-damaged body-areas of elderly individuals" (7.3): growth rate and site only, no appearance.
- Desmoplastic melanoma, Spitzoid melanoma, paediatric melanoma, melanoma in congenital or blue naevus: histology, genetics or names only.
- Amelanotic melanoma "more frequently localized on the ear, nose, and face": a site distribution.
- Satellite, in-transit and nodal metastases, and "newly developing subcutaneous nodule(s), pigmentation changes, new palpable nodes" (11.2): definitions by distance and warning signs, not descriptions.
- "newly developing repigmentation at the border of the scar" (11.2): a reason to consult, and the feature of local recurrence is only implied.
- Histological ulceration, pagetoid spread, rete ridges, Breslow thickness, immunohistochemistry markers, Table 7: histology and genetics.
- "confined within the epidermis" and "intraepidermal" phases (7.3): layer statements derived from histology; no depth note was written.
- Reflectance confocal microscopy, electrical impedance, tape stripping, artificial intelligence: methods and accuracy figures.

**Where the instructions did not fit.**

- **"Mentioned criteria" and "previous melanoma criteria" have no fixed extent.** For amelanotic melanoma ("lacks most of the mentioned dermatoscopic criteria") I resolved to the six "characteristic dermatoscopic features" minus white shiny streaks (asserted present in the same sentence), plus blue-white veil, each absent and hedged; "most of" does not say which. For acral melanoma I inherited the six features and the two "additional criteria". "Asymmetry of structures" and "multiple colors" were inherited nowhere, since the paper does not call them criteria.
- **Invasive melanoma.** "Additional criteria e.g., blue-white veil and polymorphic vessels are common in invasive melanoma" uses a linking phrase listed in rule 4, but the sentence gives no occurrence for the inherited features. I kept the parent sentence's wording (required, stated) and flagged it; a reviewer may prefer to drop those six notes.
- **Evidence type in a guideline.** The descriptive prose is not voted on (only the numbered recommendations carry consensus rates, none about appearance), so I used `consensus` only for the named ABCD and EFG rules, left `agreement` empty, and used `observational` elsewhere.
- **Stage-dependent features** ("appearing first as a macular lesion that slowly evolves into a plaque"; "later a vertical growth leads to a nodular component"; the sequential patterns of LMM, of which the sentence announces four and names three) do not map onto required, optional or absent. They are marked with a comment.
- **Named rule versus typical features.** EFG became a rule record with all three features required because the paper gives no combining logic; ABCD stayed a typical presentation. The nodular melanoma record takes its four hedged absences from "may lack the previously mentioned diagnostic features", read as ABCD (section 7.3 supports this reading).
