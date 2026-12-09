# DermLitEmb Vector Database Summary (v1 / source v5)

**Papers (6):** `fried2021_dermoscopy_delphi`, `garbe2025_melanoma_guideline`, `lallas2018_melanoma_in_situ_criteria`, `mahmood2026_perineuriomatous_nevus`, `menzies1996_featureless_melanoma`, `pusiol2015_meltump_case_series`

## Corpus & Vector Metrics

| Metric | Value |
|---|---|
| Total records | 93 ({'typical_presentation': 56, 'diagnostic_rule': 2, 'case': 22, 'study_group': 13}) |
| Unique top-level study-group lesions | 1302 |
| Individual case lesions | 22 |
| Total notes (morphological / depth) | 712 (709 / 3) |
| Vocabulary compression | **351 raw strings -> 196 active aligned features** (198 ontology concepts) |
| Study-group matrix (`matrix_study_groups_wide.csv`) | 13 rows x 196 aligned features (249 non-empty cells) |
| Case matrix (`matrix_cases_wide.csv`) | 22 rows x 196 aligned features (181 non-empty cells) |
| Knowledge priors matrix (`matrix_priors_wide.csv`) | 58 rows x 196 aligned features (263 non-empty cells) |
| Same-record canonical merges | 13 (0 study-group probability conflicts) |

## Class Distribution (`canonical_records.csv`)

`MEL`: 45, `NEVUS`: 15, `INDET_MEL`: 11, `OTHER`: 7, `SCC`: 4, `BCC`: 3, `VASC`: 2, `DF`: 2, `INDET_EPI`: 2, `FLAT_PIG`: 1, `INFLAM`: 1

> **Verified Class Policy (ISIC-DX + Dermatopathology):** `solar lentigo` stays `OTHER` (UV-driven benign epidermal/keratinocytic proliferation related to seborrheic keratosis), while `lentigo simplex` stays `NEVUS` (benign melanocytic proliferation precursor to junctional nevus).

## Vector Semantics & Usage

- **All 3 wide matrices share the exact same 196 aligned `canonical_id` columns**, sorted alphabetically, so vectors compare directly across study groups, cases, and clinical priors (`Unmentioned` = empty cell `""`).
- **`study_group` vectors (`prob` in `[0, 1]`):** Exact `k/n` frequencies (never combinatorially expanded). Mutually exclusive `alternative_group`s with `sum(k) < n` carry `group_exhaustive=false` and `residual_none_prob = 1 - sum(k)/n` (`"at most one"`).
- **`case` vectors (`value` in `{0, 1}`):** Patient-level observations (`1` = present, `0` = absent, empty = unmentioned).
- **`prior` vectors (`state_code`):** Qualitative clinical consensus/textbook/rule descriptions (`present:stated`, `present:hedged`, `optional`, `counted`, `absent:stated`, `absent:hedged`).

```python
import pandas as pd
sg = pd.read_csv('database/matrix_study_groups_wide.csv')
cases = pd.read_csv('database/matrix_cases_wide.csv')
priors = pd.read_csv('database/matrix_priors_wide.csv')
```
