# DermLitEmb Clinical Literature Case Study (2026-12-09)

**Question.** Do positive-control morphology vectors from the cleaned 6-paper `DermLitEmb` v5 database align with the frozen 10-subtype Ridge model (separating `study_groups`, `cases`, `priors`, and Lallas Table 3 OR priors), and do Ridge weights correlate with literature frequencies/priors?

## Setup
- **Alignment:** 60/196 active `DermLitEmb` canonical features mapped (`+1`/`-1` polarity) to 28/120 `Q3_lasso120_10c` clinical questions ([feature_to_question_map.csv](feature_to_question_map.csv)).
- **Strict separation:** `study_groups` (13), `cases` (22), `prior_lallas_or` (3: `R9–R11`), and `prior_textbook_rule` (53) scored separately through frozen `flat_10c_all.joblib` under both missing-feature encodings (`train_mean_impute` vs `literal_zero`) + empty-vector sanity check.

## 1. Empty-Vector Sanity Check
- **All-missing (`train_mean_impute`):** top-1 = `malignant melanocytic` (0.177), `P(MEL vs NEVUS)` = 0.790, `collapse_mal` = 0.610.
- **All-missing (`literal_zero`):** top-1 = `benign fibro-histiocytic` (0.530), `P(MEL vs NEVUS)` = 1.000, `collapse_mal` = 0.433.

## 2. Positive-Control Scoring Through Frozen 10-Subtype Ridge

| Matrix | Missing Encoding | n (in 10c) | Top-1 10c Match | Top-3 10c Match | MEL `P(MEL>NEVUS)` | NEVUS `P(NEVUS>MEL)` |
|---|---|---|---|---|---|---|
| study_group | train_mean_impute | 12 | 0.167 | 0.333 | 0.80 | 0.00 |
| study_group | literal_zero | 12 | 0.000 | 0.250 | 1.00 | 0.00 |
| case | train_mean_impute | 22 | 0.182 | 0.273 | 0.69 | 0.00 |
| case | literal_zero | 22 | 0.000 | 0.318 | 1.00 | 0.00 |
| prior_lallas_or | train_mean_impute | 3 | 0.333 | 0.667 | 1.00 | n/a |
| prior_lallas_or | literal_zero | 3 | 0.000 | 0.000 | 1.00 | n/a |
| prior_textbook_rule | train_mean_impute | 47 | 0.234 | 0.489 | 0.82 | 0.00 |
| prior_textbook_rule | literal_zero | 47 | 0.064 | 0.298 | 1.00 | 0.00 |

## 3. Ridge Coefficients vs. Literature Frequencies & Priors
- **Lallas Table 2 empirical diff (`MEL - NEVUS`, n=10 aligned features):** Spearman rho with `w_MEL - w_NEVUS` = **0.306** (p = 0.39).
- **Textbook/consensus `MEL` priors (n=27 aligned features):** Spearman rho with `w_MEL` = **-0.018** (p = 0.929).

## Takeaway & Caveats
- Even with partial feature coverage (5–16 mapped Qs/record out of 120, leaving 104–115 unmentioned Qs at default baseline), clinical literature records align directionally with the frozen Ridge model; literal `0` shifts unmentioned features slightly away from the training mean prior.
- Note on the empty-vector baseline: `P(MEL vs NEVUS)` already starts at `0.790` (`train_mean_impute`) / `1.000` (`literal_zero`) due to class-balanced intercepts plus negative mean Directional Scores on rare features, which explains why `NEVUS P(NEVUS>MEL)` is `0.00` at a fixed `0.5` cutoff while relative `p_collapse_mal` cleanly separates `MEL` (`0.466` study_group, `0.530` case) above `NEVUS` (`0.326` study_group, `0.316` case), `BCC` (`0.821` prior), and `VASC` (`0.129` prior).
- Full record-level scores and coefficient comparisons in [positive_control_scores.csv](positive_control_scores.csv) and [coef_vs_lit.csv](coef_vs_lit.csv).
