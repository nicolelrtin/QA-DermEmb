# Reading report: menzies1996_featureless_melanoma

Read on 2026-12-04 under the lesion-record annotation instructions, version 3.

**What kind of paper.** A diagnostic accuracy study (Arch Dermatol 1996;132:1178-1182). The authors build a surface microscopy (dermoscopy) rule for invasive melanoma from 107 melanomas and 278 atypical non-melanomas, then describe the 9 melanomas the rule missed. The text comes from a scan with interleaved columns; quotes keep the scan's errors and soft-hyphen marks, with line breaks written as single spaces.

**What was recorded.** 13 records and 79 notes.

- **1 diagnostic rule** (R1): the Table 2 method, two features that must be absent and nine of which at least one must be found (11 notes).
- **3 study groups**: the 9 featureless melanomas (R2, 2 notes), the 6 pigmented ones (R3, 3 notes) and the 3 hypomelanotic ones (R4, 4 notes).
- **6 cases**: the three lesions of Figure 1 (R5 to R7) and the three of Figure 2 (R8 to R10), taken from the legends only. Five of them carry nine absent notes each, resolved from "none of the positive criteria" to the Table 2 row labels (45 of the 79 notes).
- **3 typical presentations**: invasive melanoma (R11), pigmented basal cell carcinoma (R12), common dermal nevi (R13), all from the third paragraph of the Comment.

**Passages considered and left out.**

- The definitions of the eleven rule features in Methods ("Blue-white veil is an irregular, indistinct, confluent blue pigment ..."): they define features, they do not describe a lesion or a diagnosis.
- "These features were absent in all invasive melanomas in the training set" (Table 2 footnote): a training set, and already carried by the rule record.
- "negative by surface microscopy for the morphological characteristics of melanoma", said of the 9 featureless melanomas: cannot be resolved feature by feature, because a lesion fails the rule either by having a negative feature or by having no positive one. The Figure 1 centre lesion shows the first route.
- "In hypomelanotic featureless melanomas, a history of rapid change, the presence of some pigment, and, in some cases, abundant telangiectases are all important in making a confident diagnosis": the pigment and telangiectases are already counted in R4; "rapid change" is advice on diagnosis, and the only count of change (7 of 9) is not split by group.
- "41% of invasive melanomas lacked a network": from an earlier report, and stated as a share lacking the feature; recording it would mean computing 59%.
- "This is the only example we saw of an invasive melanoma with symmetrical pigmentation": a remark about frequency, with no lesion count to attach.
- "true 'amelanotic' primary melanomas are rare" and "locally recurrent cutaneous melanoma, where we have found many examples of true amelanotic lesions": an argument and a passing mention, not a description.
- Telangiectases as "an important clue to malignancy" in hypomelanotic lesions, and the hypomelanotic nodular melanoma side of the dermal nevus sentence: the sentence gives no value for melanoma, so only the nevus side was recorded.
- Regression seen as multiple blue/gray dots (early) and scarlike depigmentation (late): regression is a process, not a diagnosis.
- Breslow thicknesses, "thin" and "thicker", Table 1 diagnosis counts, Table 3, sensitivity and specificity, the ABCD rule scores (3 of 9 positive): out of scope.
- "Six of 9 featureless melanomas ... could not be diagnosed by the ABCD method": a rule outcome, not an appearance.

**Where the instructions did not fit.**

- **Evidence type for a data-derived rule.** "Consensus" covers "a panel, guideline or named rule", but this rule was built by the authors from their own training set and no panel agreed on it. All rule notes are marked observational, with a comment on the first.
- **How a feature was seen, when the paper does not say.** Diameters (4.5 mm, 5.5 mm, "less than 6 mm") and the words "pigmented" and "hypomelanotic" are given without saying whether they were judged by eye or under the microscope. Diameters were marked naked_eye, the other two dermoscopy, each with a comment.
- **One diagnosis under two wordings.** The differential sentence compares pigmented basal cell carcinoma with "hypomelanotic melanomas" but states the feature frequency for "melanoma"; the telangiectases sentence says "all invasive melanomas". These were put in one "invasive melanoma" record rather than two.
- **Words that may or may not be visible.** "With large nodular component" (Figure 2, left) could be a visible or a histological finding; it was kept in the diagnosis text and given no note.
- **Counts for an absent feature.** "gross asymmetry of pigmentation pattern was not found in these pigmented featureless melanomas" implies 0 of 6, but the sentence gives no count, so k and n were left empty.
