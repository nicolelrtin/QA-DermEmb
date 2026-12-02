# Reading report: menzies1996_featureless_melanoma

Read 2026-12-01 against READER_INSTRUCTIONS.md beta 1.

**Kind of paper.** A diagnostic accuracy study from 1996 (Sydney Melanoma Unit). The authors build a simple dermoscopy rule for invasive melanoma (two negative and nine positive features) from 385 excised pigmented lesions, then describe the nine melanomas the rule missed. Roughly a third of the text is in scope: the feature definitions, the description of the nine "featureless" melanomas, two figure legends and one paragraph of the Comment. The rest (sensitivity and specificity, comparison with the ABCD rule, instruments, statistics) was left out.

**Counts.** 17 lesion records: 5 study groups, 6 cases (the six figure panels), 6 typical presentations. 55 notes. All 72 quotes (17 in the records, 55 in the notes) were found in the text file after collapsing whitespace; the project's check_quotes.py also reports 0 problems. No number I used differed between the text file and the scanned page. One quote (note N43) starts mid-sentence because the text file puts Table 3 between "The observation that all" and "melanomas showed some pigment".

**Where the instructions were unclear or did not fit.**

1. *Nested groups.* The paper reports on 107 melanomas, a training subset of 62, the 9 featureless ones, and those split into 6 and 3; the six figure panels are individual lesions from the 6 and the 3. I made a record for each level, so the same lesion is counted in up to four records. The table has no column to say "R4 is a subset of R3"; I wrote it in reader_comment. Anyone summing n_lesions will count twice.

2. *Groups with a count but no feature.* Table 1 lists 15 diagnoses with counts (for example "Dysplastic nevi, Compound, 61", "Seborrheic keratosis, 23") and says nothing about how they look. "One row for each ... group of lesions that the paper says something about" could be read either way. I made no records for them.

3. *A diagnostic rule the paper itself builds.* The nine positive features ("Blue-white veil is an irregular, indistinct, confluent blue pigment ...") are stated as features of melanoma with a specificity above 85%, but no frequency in melanoma. They are neither an observation with a count nor a consensus of a panel. I put them on a typical-presentation record for invasive melanoma as present, plain, observational; they could equally be attached to the training-set study group. The instructions also have no place for the definition of a feature, which is the most useful thing these sentences contain; it survives only in the quote.

4. *"All" and "none".* "All had a pigmented network" (6 of 6) I entered as k_of_n 6/6. "none had a pigment network visible" (0 of 3) and "absent in all invasive melanomas in the training set" (0 of 62) I entered as absent because of rule 4, which leaves k and n empty and loses the denominator. Please say whether a group-level "none" is absent or k_of_n with k = 0.

5. *A percentage of lesions without the feature.* "41% of invasive melanomas lacked a network": I wrote the feature as "lacked a network", k_of_n, percent 41, which reverses the usual sense of the columns. Similarly "Telangiectases are usually inconspicuous in common dermal nevi" is neither present nor absent.

6. *Frequency words and firmness.* The only frequency word in the hedged examples is "occasionally". I treated "often", "usually", "rarely" and "may be" as hedged, but left "a common histopathological finding" as plain, which is not consistent. "rarely seen in melanoma" is entered as present and hedged, though it reads closer to absent.

7. *Measurements.* Breslow thickness (medians in Table 3, one value per figure panel) and diameters ("maximum diameter of 4.5 mm", "Five of the 9 ... had a diameter less than 6 mm") do not fit present, absent or k_of_n. I entered diameters as features in the paper's words, and for thickness only the words "thin" and "thicker" with the medians in reader_comment. It is unclear whether thickness counts as tissue (in scope) or staging (out). how_seen for a diameter is also unclear; I used naked_eye.

8. *History of change.* "7 of the 9 featureless melanomas had changed in color, size, or shape" is the paper's main clinical message and concerns appearance over time, but it comes from the patient, not from looking. I recorded it with how_seen = other and a comment.

9. *"cited" when the authors cite themselves.* The footnote "These features were absent in all invasive melanomas in the training set.9" carries a reference, but reference 9 is the same authors' report on the same lesions. I put yes; "not the paper's own data" is arguable here. The same holds for "telangiectases can be seen in 50% of all invasive melanomas ... 9".

10. *Mechanistic or not.* "All had a pigmented network indicative of their melanocytic origin" gives a reason, but it is an inference about the lesion's cell type, not a process that follows from or causes melanoma; I left it observational. "the early stage of regression (where melanophages are seen as multiple blue/gray dots)" I entered as mechanistic, though the paper does not state the direction between regression and melanoma.

11. *"None of the positive criteria".* Five figure legends say the lesion had none of the nine positive criteria. Rule 2 would ask for nine absent notes per lesion, but the legend does not name them; I wrote one absent note per lesion.

12. *"arising in a dysplastic compound nevus".* This is part of the diagnosis line and also a tissue finding. I kept it in diagnosis_as_written and also made a histopathology note; I was not sure which was intended.

13. *Results of other rules.* "Only 3 of these were positively diagnosed by the ABCD rule" is a score, not a feature; left out.
