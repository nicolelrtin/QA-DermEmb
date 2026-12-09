# Version 3 re-reading: what to look at

Written 2026-12-04 by Claude, after Nicole's hand review of the same day (`2026-12-04_feedback_on_beta1.md`).

**The question.** Do the new written instructions (`skill/lesion-record-annotation/SKILL.md`), a second reviewing agent (`REVIEWER.md`) and the mechanical checks remove the false and unsupported records Nicole found, on the same four papers?

**What was run.** Each paper was read afresh by one reader agent that saw only the skill and the paper's text, then checked by one reviewer agent whose job was to find the passage behind each record and reject what it could not support. The results are in `annotations/<paper>/2026-12-04_reading_skill_v3/` (`records.csv`, `notes.csv`, `vectors.csv`), beside the untouched tables of 2026-12-01. Ids below are the new version 3 ids unless they say "old".

**Short answer.** **Every specific correction in the feedback is now met or partly met; two are only partly met (both in Menzies 1996), and two of the Garbe 2025 corrections were met only on a second round**, after the skill was made to name the wording in question. All four papers pass the mechanical checks with no problems. You do not need to re-read the notes: the items that need your eye are listed at the end, 16 in all.

## Record counts, before and after

| Paper | Records 2026-12-01 | Records version 3 | Notes 2026-12-01 | Notes version 3 |
|---|---|---|---|---|
| Mahmood 2026 (case report) | 11 | 3 (1 case, 2 typical presentations) | 133 | 23 |
| Fried 2021 (Delphi survey) | 36 | 31 (all typical presentations) | 146 | 112 |
| Garbe 2025 (guideline) | 18 | 16 (9 typical presentations, 6 cases, 1 rule) | 120 | 115 |
| Menzies 1996 (frequency study) | 17 | 13 (1 rule, 3 study groups, 6 cases, 3 typical presentations) | 55 | 79 |

Menzies has more notes than before because "this lesion has none of the positive criteria" is now written out as nine absent features on each of five pictured lesions (45 notes).

## Feedback points, paper by paper

**Fried 2021.**

| Feedback | Now | Where |
|---|---|---|
| Old R35, the rejected comma-vessel image, does not belong | Fixed | No record comes from Figure 2 at all |

The 31 records hold the 112 consensus features; the 26 rejected features of the first reading are gone.

**Garbe 2025.**

| Feedback | Now | Where |
|---|---|---|
| Missing nodular melanoma record | Fixed | R8; "may lack the previously mentioned diagnostic features" is written out as four absent, hedged features, N70 to N73 |
| Missing EFG rule | Fixed | R9, a rule record with Elevated, Firm, Growing (N74 to N76) |
| Invasive melanoma should carry the general melanoma features as well | Fixed on the second round | R2: N21 to N26 copied from melanoma, N19 and N20 its own |
| Old N35, "lacks most of the mentioned criteria" read the wrong way | Fixed on the second round | R3: N29 to N34 absent, hedged; white shiny streaks stays present (N28) because the same sentence asserts it |
| Hedged is not the same as optional | Fixed | Two columns; the "additional features" of lentigo maligna melanoma are optional and stated (N52, N53) |
| Old N60, "previously mentioned diagnostic features" not spelled out | Fixed | N70 to N73; a check now fails any feature text that is a pointer |
| Duplicate records where features are optional | Fixed by script | `build_vectors.py` writes `vectors.csv`, one row per feature with the diagnosis on every row |

**Mahmood 2026.**

| Feedback | Now | Where |
|---|---|---|
| No molecular notes (old N37 to N57) | Fixed | None remain |
| No histology or cellular notes (old N67, N71 to N101) | Fixed | None remain |
| Dermis and subdermis may stay, marked as not morphological | Fixed | N5 and N21, marked as depth location and left out of the vectors |
| "Solitary" hedged, from Table 1 | Fixed | N22, required and hedged |
| Old R4 (typical presentation) was good | Kept | R2, seven notes from the clinical rows of Table 1 |
| Old R2 and R3, back naevi only mentioned | Fixed | No record |
| Old R5 to R11 probably not needed | Fixed, with one survivor | Six are gone; dermatofibroma survives as R3 with a single note (item 9 below) |

**Menzies 1996.**

| Feedback | Now | Where |
|---|---|---|
| The rule "neither of 2 negative features and 1 or more of 9 positive" is the key passage; Table 2 has priority | Fixed | R1, one rule record: N1 and N2 must be absent, N3 to N11 counted, at least one |
| No record for the training set | Fixed | None |
| Old N1 and R1 (the 107 melanomas) excluded | Fixed | None; see item 12 for the group of nine |
| Featureless pigmented melanomas is a real record | Kept | R3: pigmented network in 6 of 6 (N15), gross asymmetry absent (N16) |
| Basal cell carcinoma against melanoma on maple leaf-like areas | Fixed | R12 (N77, N78) and R11 (N75, N76, absent and hedged) |
| Superficial spreading melanoma record was weak | Fixed | No such typical presentation |
| The "featureless pigmented melanomas were thinner" passage | **Partly** | N15 and N16 recorded; "41% of invasive melanomas lacked a network" is not (item 14) |
| The telangiectases passage | **Partly** | Invasive melanoma, optional, 50% (N74); common dermal naevi (N79); the hypomelanotic side is not recorded (item 13) |

## How far to trust this

- **The Garbe second round is not an independent test.** On the first round the reader made both records as you asked and the reviewer deleted them as unsupported. The skill and the reviewer page were then changed to name those two wordings, so the second round only shows that the instruction is followed.
- **Fried needed a better text file, not a better rule.** The first round lost four diagnoses because the two-column tables were mixed in the text. The tables were re-extracted one column at a time (`text/fried2021_dermoscopy_delphi.tables.txt`) and the paper was read again.
- **Mahmood and Menzies were read once,** with the skill as it stood before those changes; the changes do not touch the rules those two papers use.
- **The reviewer is an agent, not a person.** Every quote is in the paper's text, by script. That a quote means what the note says has been checked by the reviewer and, for the rows in the tables above, by Claude; no person has checked the rest.

## Items that need your eye

**Rules that may need revising (five).**

1. **"Often" and "common" are recorded as optional.** Menzies R12, N77 and N78: "the former often have maple leaf-like areas and multiple blue/ gray globules, which are rarely seen in melanoma". You wrote these as present for basal cell carcinoma. Should "often" be required and hedged instead?
2. **"Lacks most of" a list becomes absent and hedged on every member.** Garbe R3, N29 to N34: "Amelanotic melanoma lacks most of the mentioned dermatoscopic criteria and is characterized by a polymorphic vascular pattern and white shiny streaks/lines." The paper does not say which ones. Is hedged absent on each right, and should "asymmetry of structures and multiple colors" from the sentence before be on the list too?
3. **A list of characteristic features is recorded as required,** so the built vector shows all of them at once. Fried R20, N67 to N70 (Spitz naevi: vascular pattern, starburst pattern, negative network, white shiny lines) and R22, N72 to N82 (eleven melanoma features). Should consensus lists default to optional?
4. **Three Fried rows are marked "did not reach consensus" although their final share is 70% or more:** "Short fine telangiectasias (superficial BCC)" 88%, "Surface scale" under pigmented actinic keratosis 100%, "Sharp, cut off borders (scalloped/moth-eaten)" 84%. They were left out, as was "Pseudonetwork pattern" under the heading "Dermoscopic features of the face" (a site, not a diagnosis). The paper's count of 116 consensus features is reached only with these four. Should the share decide?
5. **Four records are too large to expand and are kept as one row each:** the Menzies rule R1 (511 combinations), Garbe acral melanoma R4 (2,048), Garbe mucosal melanoma R7 (64), Fried benign naevi R16 (1,024). The limit is 32 per record. Is leaving these unexpanded what you want?

**Uncertain readings (eleven).**

6. **Garbe R2, N21 to N26.** "Additional criteria e.g., blue-white veil and polymorphic vessels are common in invasive melanoma." The six general features are copied in as required. Is that the duplication you meant?
7. **Garbe R8, N70 to N73.** "Nodular melanoma (NM) may lack the previously mentioned diagnostic features." Read as the four ABCD features only, not ulceration, growth or change. Agreed?
8. **Garbe R9.** "In this case, the EFG rule, standing for Elevated, Firm and Growing, is relevant for prompting the excision of a potentially aggressive melanoma". The rule is filed under nodular melanoma, from the sentence before. Right diagnosis?
9. **Mahmood R3, N24.** "While a peripheral pigment network can be seen at the edge of a dermatofibroma, the absence of a central white, scar-like patch on dermoscopy ... argues against this diagnosis." A dermatofibroma record with this one optional feature. Keep or drop?
10. **Mahmood R2, N17 to N21.** "Usually longstanding, non-tender, papulonodular, dome-shaped, deep extension, appears dermal and subcutaneous". "Usually" was taken to cover the whole list, so all are hedged. Agreed?
11. **Mahmood R1, the reader's note N10, deleted by the reviewer.** "Dermoscopy revealed white scale secondary to background xerosis". The scale is blamed on dry skin, not the lesion, so it was removed. Agreed?
12. **Menzies R2, N12 and N13.** The nine featureless melanomas as a group, with only "7 of the 9 featureless melanomas had changed in color, size, or shape" and "Five of the 9 featureless melanomas had a diameter less than 6 mm". Is this a record, or should only the groups of six and three stand?
13. **Menzies R13, N79.** "Telangiectases are usually inconspicuous in com¬ mon dermal nevi and thus may be distinguished from hypomelanotic nodular melanomas in some cases." Written as "inconspicuous telangiectases", required and hedged, for common dermal naevi; nothing was written for hypomelanotic nodular melanoma because the sentence does not state its value, nor for "in hypomela¬ notic lesions, they may be an important clue to malig¬ nancy". Do you want the melanoma side recorded as optional and hedged?
14. **Menzies, not recorded.** "In a previous report that used the magnification of hand-held surface microscopes, 41% of invasive melanomas lacked a net¬ work." Left out as another paper's finding. Should it be a note on invasive melanoma (pigment network optional)?
15. **Menzies R11, N75 and N76.** The sentence in item 1 says "melanoma"; the notes sit under "invasive melanoma" with the telangiectases note. One record or two?
16. **Fried R6, N23 and N24; R23, N86.** "Glomerular (coiled) blood vessels" and "Hairpin vessels, usually with whitish halo" open the continued Table 1 with no heading and were placed under squamous cell carcinoma; "Atypical fibrillar pattern" is printed like a heading and was placed under acral lentiginous melanoma. A glance at the printed table settles both.

The reviewers' fuller lists, with smaller points left out here, are in `annotations/<paper>/2026-12-04_reading_skill_v3/review/for_nicole.md`.
