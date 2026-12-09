# Reading report: menzies1996_featureless_melanoma

Read on 2026-12-08 with skill version 4, from the text file only (603 lines, no tables file).

**What kind of paper.** A diagnostic-accuracy study of surface microscopy (dermoscopy) for invasive melanoma. It states one decision rule (Table 2) and describes the 9 invasive melanomas the rule missed, in prose and in two figure legends. The Comment adds a few general statements about other diagnoses.

**What was recorded.** 14 records and 86 notes.

- 1 diagnostic rule (R1): Table 2, invasive melanoma, 2 features that must be absent and 9 counted features with a minimum count of 1.
- 3 study groups: the 9 melanomas the rule missed (R2), the 6 pigmented ones (R3) and the 3 hypomelanotic ones (R4), the last two marked as part of R2.
- 6 cases (R5 to R10): the three lesions of Figure 1 and the three of Figure 2, each marked as part of its group.
- 4 typical presentations: pigmented basal cell carcinomas (R11), melanoma (R12), invasive melanomas (R13), common dermal nevi (R14).

Of the 86 notes, 45 are the nine positive criteria written as absent on the five pictured lesions whose legend says "none of the positive criteria".

**Passages considered and left out.**

- Table 1 (diagnosis counts) and the training and test sets: counts only.
- Table 3: incidence and Breslow thickness only.
- The definitions of the eleven features in Materials and Methods ("Blue-white veil is an irregular, indistinct, confluent blue pigment ..."): they define features, they do not describe a diagnosis. They were not used as feature text in the rule either; the Table 2 row labels were.
- Table 2 footnote "These features were absent in all invasive melanomas in the training set": it would turn the rule's features into a lesion record, which rule 9 forbids.
- "8% had none of the classic surface microscopic features usually associated with the diagnosis" and "negative by surface microscopy for the morphological characteristics of melanoma": no absent notes on the group of 9, because the Figure 1 centre lesion has pseudopods, so the list pointed to cannot be the nine positive criteria for every lesion.
- "41% of invasive melanomas lacked a network" (an earlier report by the same authors): a percentage of lesions lacking a feature. Left out because the columns cannot hold it without rewording (see below).
- "a history of rapid change, the presence of some pigment, and, in some cases, abundant telangiectases are all important in making a confident diagnosis": pigment and telangiectases are already counted in R4; the history of rapid change is implied by an argument and not given as a count for the 3 lesions.
- "Of those featureless melanomas visible to the patient, all had a recent history of change": the same fact as the 7 of 9 note in R2.
- "true 'amelanotic' primary melanomas are rare" and "locally recurrent cutaneous melanoma, where we have found many examples of true amelanotic lesions": an inference and an uncounted aside.
- "in hypomelanotic lesions, they [telangiectases] may be an important clue to malignancy" and the Figure 2 remark that telangiectases "can discriminate these hypomelanotic nodules from dermal nevi": arguments, not descriptions; no note for hypomelanotic nodular melanomas or dermal nevi was drawn from them.
- Regression seen as multiple blue/gray dots (early) and scarlike depigmentation (late): regression is a process, not a diagnosis with a record.
- The ABCD rule of dermatoscopy and the clinical ABCD method: named, features not given.
- All Breslow thicknesses and the word "thin"/"thicker".

**Where the instructions did not fit or left me unsure.**

1. **evidence_type for the rule's features.** "consensus" is defined as "a panel, guideline or named rule agreed on it". Table 2 is a named rule, but it is the authors' own model built from frequencies, not an agreement. I used `consensus` for the 11 rule notes; `observational` is as defensible.
2. **A percentage of lesions that lack a feature** ("41% lacked a network"). `optional` with `percent` reads as the share that has the feature; the skill does not say whether to write the feature as "lacked a network" or to invert the number. Left out.
3. **Percentage together with a hedge** ("telangiectases can be seen in 50%"). The table gives `optional`, `stated` for a percentage and `hedged` for "can". I wrote `optional`, `hedged`.
4. **"All had" without a number.** I filled k and n as 6 of 6 and 3 of 3 from the group size, following the rule 8 example. "Not found in these pigmented featureless melanomas" I left without k and n.
5. **A group with no single name.** The 9 missed melanomas are called "featureless", "lacking surface microscopic features" and "negative by surface microscopy"; `diagnosis_as_written` for R2 is assembled from the paper's words.
6. **Features carried by a figure title.** "Pigmented" and "Hypomelanotic" come from the title of each figure, which covers three lesions. I wrote them as a note on each case with the title as quote; the skill does not say whether a shared title counts as "the passage about this record".
7. **Diagnosis words that are also a look.** In the cases, "superficial spreading" and "arising in a dysplastic compound nevus" are histological and stayed in the diagnosis; "large nodular component" I also wrote as a note (naked eye), unsure.
8. **Repeated pointer sentence.** "This lesion has none of the positive criteria required for diagnosis" occurs four times; each quote is extended with the neighbouring sentence to tell them apart, which in Figure 1 right takes in "(Breslow thickness. 0.75 mm)" with its scanning full stop. The pointer in four legends does not say "9"; I read it as the same nine criteria.
9. **how_seen for size and history-free features.** Diameters are given in legends of surface microscopy pictures; I used `naked_eye`. "Pigmented" for the group of 6 I left as `dermoscopy`.
10. **Quotes across a line break.** "multiple blue/gray globules" is broken in the text file after the slash, so the quote reads "blue/ gray"; the feature text keeps "blue/gray". The rule sentence prints "J or more" for "1 or more"; I used the table title as the record quote and gave the sentence in the comment.
11. **location.** The text file carries no page marks, so locations give the section, table or figure only.
