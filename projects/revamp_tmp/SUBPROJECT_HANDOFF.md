# Subproject Handoff: DermLitEmb Vector Database & Scaling Guide

**Status:** Ready to graduate `revamp_tmp/` -> `projects/DermLitEmb/` and begin the clinical literature case study.  
**Database Summary:** [database/DATABASE_SUMMARY.md](database/DATABASE_SUMMARY.md) · **Schema:** [database/schema.json](database/schema.json) · **Remote Qwen Guide:** [qwen_harness/README_REMOTE_QWEN.md](qwen_harness/README_REMOTE_QWEN.md)

---

## 1. What Was Built for the Case Study (`database/`)

From **6 validated papers** (`fried2021`, `garbe2025`, `lallas2018`, `mahmood2026`, `menzies1996`, `pusiol2015`):
- **93 canonical records** representing **1,302 top-level study-group lesions** + **22 individual case lesions** + **56 typical presentations** + **2 diagnostic rules**.
- **712 verbatim notes** normalized with **100% coverage** (`351` unique raw strings -> **`196` active aligned morphological features** across **`198` ontology concepts** in [database/feature_synonyms.json](database/feature_synonyms.json)).
- **Three cleanly separated, column-aligned vector matrices** (all sharing the same `196` `canonical_id` columns):
  1. **`database/matrix_study_groups_wide.csv`** (and `vectors_study_groups.csv`) — Empirical lesion frequencies $p \in [0, 1]$ (`13` study groups). Non-exhaustive `alternative_group`s ($\sum k < n$, e.g., Lallas regression type/quantity) carry `group_exhaustive=false` and explicit `residual_none_prob`.
  2. **`database/matrix_cases_wide.csv`** (and `vectors_cases.csv`) — Binary patient-level lesion vectors (`1` / `0` / empty for unmentioned; `22` cases).
  3. **`database/matrix_priors_wide.csv`** (and `vectors_priors.csv`) — Symbolic consensus/textbook/rule priors (`present:stated`, `present:hedged`, `optional`, `counted`, `absent:stated`, `absent:hedged`; `58` records).

### Verified Class & Schema Decisions
- **`solar lentigo -> OTHER` & `lentigo simplex -> NEVUS`:** Confirmed via ISIC-DX metadata and dermatopathology terminology (`solar lentigo` is a UV-driven benign epidermal/keratinocytic proliferation related to seborrheic keratosis; `lentigo simplex` is a benign melanocytic proliferation precursor to junctional nevus).
- **Subgroup percentages without `n`:** Excluded from `study_group` tables so empirical frequency matrices never mix unanchored subgroup percentages with known-$n$ cohorts.
- **Keep case study clean against double-counting:** Never pool `vectors_priors.csv` directly into `vectors_study_groups.csv` empirical counts; evaluate Lallas Table 3 (`R9–R11`, statistical OR priors) separately from Lallas Table 2 (`R1–R8`, 1,285 empirical lesions).

---

## 2. How to Use `database/` in the Main Project (Case Study)

```python
import json
import pandas as pd

schema = json.loads(open("database/schema.json").read())
sg = pd.read_csv("database/matrix_study_groups_wide.csv")
cases = pd.read_csv("database/matrix_cases_wide.csv")
priors = pd.read_csv("database/matrix_priors_wide.csv")

feature_cols = [c for c in sg.columns if c not in {
    "global_record_id", "paper_id", "diagnosis_as_written", "class", "n_lesions"
}]
```

- **Rebuild after adding any new annotated paper:**
  1. Add unseen raw strings using [skill/feature-canonicalization/SKILL.md](skill/feature-canonicalization/SKILL.md) into `database/feature_synonyms.json`.
  2. Run `python3 build_database.py` (fails fast if any raw feature is unmapped or causes a study-group count conflict).

---

## 3. Scaling Beyond the 6 Papers (Open-Source Qwen Workflow)

See [qwen_harness/README_REMOTE_QWEN.md](qwen_harness/README_REMOTE_QWEN.md) for full `vllm serve` / Ollama + VS Code Remote Tunnel instructions. Summary:
- **Drop Claude Science** as an annotation harness; local `SKILL.md` + `REVIEWER.md` + `check_records.py` + `qwen_harness/` replaces multi-day async syncs.
- **Step 1 (Benchmark first):** Serve `Qwen2.5-72B-Instruct-AWQ` (or `Qwen3-32B`) on your remote GPU machine and run:
  ```bash
  python3 qwen_harness/run_qwen_pipeline.py --base-url http://localhost:8000/v1 --reader-model Qwen/Qwen2.5-72B-Instruct-AWQ --out-version qwen_v5
  python3 qwen_harness/benchmark_qwen.py --gold v5 --candidate qwen_v5 --out qwen_harness/BENCHMARK_REPORT.md
  ```
- **Go/No-Go Bar:** `100%` mechanical pass, `>= 90%` `k/n` exact match, `>= 80%` canonical feature F1 before scaling to the salvaged 607-paper list.

---

## 4. Migration Checklist: Spin Up `projects/DermLitEmb` & Retire Old Folders

Run these commands from `projects/` (one directory above `revamp_tmp/`) after verifying your git status:

```bash
# 1. Salvage valuable assets from qa-dermemb-lit BEFORE removing it
mkdir -p revamp_tmp/salvaged_from_qa_dermemb_lit
# Copy paper list, any downloaded PDFs/texts, and consensus/class files if present:
cp -rn qa-dermemb-lit/data/ revamp_tmp/salvaged_from_qa_dermemb_lit/ 2>/dev/null || true
find qa-dermemb-lit -maxdepth 3 \( -name "*paper*" -o -name "*consensus*" -o -name "*class_map*" \) -exec cp -n {} revamp_tmp/salvaged_from_qa_dermemb_lit/ \; 2>/dev/null || true

# 2. Spin revamp_tmp into the formal project folder DermLitEmb
mv revamp_tmp DermLitEmb
cd DermLitEmb

# 3. Verify everything passes in the renamed folder
python3 build_vectors.py --version v5
python3 build_database.py --version v5
python3 -m unittest tests/test_database.py -v

# 4. Once satisfied, archive or delete outdated qa-dermemb-lit (recommended: tar backup first)
cd ..
tar -czf qa-dermemb-lit_archive_2026-12-09.tar.gz qa-dermemb-lit && rm -rf qa-dermemb-lit
```

---

## 5. Three Minor Optional v5 Nits (Not Blocking Case Study)
- `garbe2025` `R101` (ABCDE rule): kept as `1 of 4` counted features (paper omits defining E); drop or keep depending on whether you want partial-acronym rules in `vectors_priors.csv`.
- `menzies1996` `R103` (`hypomelanotic nodular melanomas`: telangiectases): inferred from contrast with dermal nevi (slightly stretches Rule 5).
- `menzies1996` `N15` (`pigmented network`): labeled `mechanistic` for `"indicative of their melanocytic origin"`; `observational` is slightly cleaner.
