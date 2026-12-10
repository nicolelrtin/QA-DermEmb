# Reading report: lallas2018_melanoma_in_situ_criteria

Reader, skill version 5, 2026-12-09.

**Kind of paper.** Retrospective diagnostic accuracy study (JAMA Dermatology 2018) of dermoscopic criteria for melanoma in situ, with 1285 flat, pigmented lesions from three centres. Table 2 gives how often 28 dermoscopic criteria appeared in each of eight diagnostic groups. Table 3 and the text give the indicators from the authors' multivariable model.

**Records and notes.** 13 records with 247 notes:

- 8 `study_group` records, one per Table 2 column: melanoma in situ (325), atypical (excised) nevi (312), nonexcised nevi (262), SK/SL/LPLK (67), pigmented superficial basal cell carcinoma (91), pigmented intraepidermal carcinoma (Bowen disease) (26), Reed nevi (100), invasive melanoma (102). Each has 27 dermoscopic notes with k of n, plus "dermoscopic pigmentation" and, for the seven groups chosen as flat lesions, "flat", both taken from the Methods inclusion and exclusion criteria.
- 4 `typical_presentation` records: melanoma in situ (the five indicators, with the paper's descriptions of irregular hyperpigmented areas and prominent skin markings); invasive melanoma (multicomponent pattern and blue-white veil, from the in-situ-versus-invasive comparison); melanoma (Table 3 "all melanomas" indicators, plus prominent skin markings on the extremities); melanomas with a lentiginous growth pattern (angulated lines, from cited studies).
- 1 `case`: Figure 2D, a melanoma with an irregular blotch and irregular hyperpigmented areas.
- No `diagnostic_rule`: the paper gives odds ratios but no threshold or combining logic.

**Passages considered and left out.**

- Table 2 rows "Regression type: No" and "Regression quantity: 0": these only restate the complement of "Regression (any type)".
- Sun-exposed versus non-sun-exposed subgroup percentages (angulated lines 14.5% vs 9.6%, and so on): the subgroup sizes are not given, "melanomas" does not say whether only in situ or all melanomas are meant, photodamage was assumed from age and site rather than seen, and the differences were not significant.
- Figure 1 A and B, and Figure 2 A to C: the pictures illustrate named features, and the legends do not state the pictured lesion's diagnosis. Their descriptions match the Discussion text recorded under melanoma in situ.
- Introduction, "only atypical network and regression are frequently seen in MIS": this repeats features already recorded from the paper's own conclusions.
- Zalaudek et al., "melanoma more often displaying extensive regression of both types": a single cited study, and the present study did not confirm that the type of regression matters.
- The general definition of a blotch (central or eccentric): no diagnosis is attached to it.
- Kappa values, odds ratios, Breslow thickness, age, sex and site distributions: out of scope.

**Defaults that changed a value.**

- Indicators from the multivariable model are recorded as `optional`, `stated` (extra criteria with no combining logic), not `present`. Prominent skin markings on the extremities is `hedged` ("mainly").
- Groups were named by the fuller form, with the variants given in reader_comment: Table 2 "Nevi Excised" is "atypical nevi", and "Seborrheic Keratosis" is the pooled SK/SL/LPLK group.
- A global pattern, regression type or regression quantity class with a count of 0 is `absent` with k = 0; the remaining classes are `optional` in the alternative groups `global_pattern`, `regression_type` and `regression_quantity`.

**Where the skill did not fit well.**

- "Irregular dots or globules" is counted as one category, so the shared adjective is not split, because splitting it would misassign the counts.
- Table 3's last heading reads "Indicators of melanoma in situ vs invasive melanoma", but the text assigns multicomponent pattern and blue-white veil to invasive melanoma. I followed the text and noted this in the record.
- The regression quantity unit (% of the lesion's surface) is not written in Table 2 and was taken from Table 3 and the Discussion.
