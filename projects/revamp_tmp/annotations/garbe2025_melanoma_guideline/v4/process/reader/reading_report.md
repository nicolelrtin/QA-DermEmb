# Reading report: garbe2025_melanoma_guideline

Read on 2026-12-08 with the skill file, version 4. Text file only (2685 lines); no tables file was given. Lines 2130 to 2685 are the reference list and hold no statements of the paper's own.

**Kind of paper.** A European consensus guideline on the diagnosis of melanoma. Most of it is out of scope (epidemiology, prevention, staging, imaging, histology, molecular tests, familial melanoma, pregnancy, follow-up). The in-scope text is section 7.1 (clinical and dermatoscopic diagnosis), a few sentences of section 7.3 (subtypes), one sentence of section 2, and the legends of Figures 2 and 3.

**Records.** 17 records and 131 notes. All are class MEL.

- 10 typical presentations: melanoma (R1), invasive melanoma (R2), Amelanotic melanoma (R3), Amelanotic/hypomelanotic melanoma (R4), acral melanoma (ALM) (R5), lentigo maligna melanoma (LMM) (R6), Subungual melanoma (R7), Mucosal melanoma (R8), SSM (R9), Nodular melanoma (NM) (R10).
- 1 diagnostic rule: the EFG rule (R11).
- 6 cases, one per panel of Figures 2 and 3 (R12 to R17), each from a legend that describes the pictured lesion in words.
- No study groups.

**Passages considered and left out.**

- "lesions displaying one or more of the aforementioned ABCDE criteria" (7.1): this reads like a rule with a minimum count of 1, but the paper never lists an E criterion and earlier presents ABCD as "typical macroscopic features". The four ABCD features are notes of the melanoma record; no rule record.
- "the lesion that is not alike the others in the same patient (ugly duckling sign)": a way of searching, not a description of how the lesion looks.
- The clinical differential diagnosis list (naevi, seborrheic keratosis, actinic lentigo, hemangioma, dermatofibroma, basal and squamous cell carcinoma): named only.
- "slow growing lentigo maligna (melanoma in situ)": one history word inside a definition of another diagnosis; too thin for a record.
- LMM "located predominantly on the sun-damaged body-areas of elderly individuals"; amelanotic melanoma "more frequently localized on the ear, nose, and face"; low and high sun-damage melanomas "mainly located on" trunk, extremities, head and neck: site distributions, not appearance.
- Melanoma in situ "confined within the epidermis", invasive "into the dermis", and the intraepidermal growth phases of SSM and ALM: depth only; no depth notes written, and no record for melanoma in situ since it has no visible feature.
- Desmoplastic melanoma, the histological descriptions of LMM, SSM and NM, the definition of ulceration, Breslow thickness, Tables 3 to 7: histology, staging, genetics.
- Satellite, in-transit and nodal metastases: defined by distance and by palpability, not described.
- Follow-up warnings ("newly developing repigmentation at the border of the scar", "newly developing subcutaneous nodule(s), pigmentation changes, new palpable nodes"): signs of recurrence for patients, not a diagnosis's appearance.
- NM "early clinical features not conforming to the well-established warning signs of ABCD": a feature implied by an argument; used only to decide which list "may lack" points to (below).

**Where the instructions did not fit or left me unsure.**

1. **Nodular melanoma "may lack the previously mentioned diagnostic features".** Rule 3 says the list is every criterion the passage has named so far. Taken literally that would add ulceration, a nodular component, growing and changing shape or colours as absent on nodular melanoma, which contradicts the paper's own "primarily nodular ... often eroded or bleeding" and the Growing of the EFG rule. I limited the list to the four ABCD features, which section 7.3 confirms. This is a judgement the rule does not provide for.
2. **Amelanotic melanoma "lacks most of the mentioned dermatoscopic criteria".** Eight absent, hedged notes. I wrote none for "polymorphic vessels", because the same sentence asserts "a polymorphic vascular pattern" and I took the two as the same feature; that is my reading, not the paper's statement.
3. **ABCD and EFG.** Both are named rules without combining logic. The skill's own examples treat the ABCD sentences as a typical presentation, so I did; the EFG rule became a rule record with three `present` notes. The diagnosis it decides is unclear: the sentence says "a potentially aggressive melanoma" while the context is nodular melanoma. I used the sentence's words.
4. **`evidence_type` in a guideline.** I marked general statements `consensus` because the paper is a guideline, but these sentences are narrative text with literature citations; the paper's consensus rates belong to its numbered recommendations, not to the features, so `agreement` is empty everywhere. The figure cases are `observational`. Two places are `mechanistic` (LMM vascular features "linked to ... neo-vascularization"; ALM "a vertical growth leads to a nodular component").
5. **One diagnosis under two names.** "Amelanotic melanoma" (7.1) and "Amelanotic/hypomelanotic melanoma" (7.3) are kept as two records under the naming rule, while "acral melanoma (ALM)" and "ALM", and "Nodular melanoma (NM)" and "NM", are merged because the abbreviation ties them. The skill does not say when two wordings are one diagnosis. The melanoma record also carries "amelanotic" and "hypo- or amelanotic" as two overlapping notes from two sentences.
6. **Inheritance for invasive melanoma.** "Additional criteria ... are common in invasive melanoma" copies the six characteristic features; I also copied "asymmetry of structures" and "multiple colors" from the opening sentence, by analogy with rule 3, and flagged them. For acral melanoma, "any of the previous melanoma criteria" was taken to include blue-white veil and polymorphic vessels, although the paper names those for invasive melanoma.
7. **LMM.** The sentence announces four sequential patterns and lists three. The three are `optional`, `stated` as stages. "have been linked to" is not in the hedge list; left as `stated`.
8. **Hedge words outside the list.** "Typical ... features include", "primarily nodular" and "has typically a ... localization" were not treated as hedges. "often eroded or bleeding" is `present`, `hedged` for each, though "or" could make them alternatives.
9. **`how_seen` not given by the paper.** Colour, shape and pigmentation statements in sections 2 and 7.3 name no modality; I used `naked_eye`. For the clinical photographs of the figures I used `clinical_imaging`. In Figure 3C the "amelanotic nodule" is named inside the dermatoscopy sentence.
10. **"no or little pigment on macroscopic or dermoscopic evaluation"** gives two notes with the same feature text and different `how_seen`; the skill has no way to put two modalities on one note.
11. **Quotes from figure legends** begin at the panel letter ("A) ...") so that each can be told apart; legends are separated by semicolons, not full stops, so the quoted piece is a part of a sentence.
