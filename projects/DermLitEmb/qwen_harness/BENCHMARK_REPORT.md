# Benchmark Report: `qwen_v5` vs Gold `v5`

| Paper | Recs (G/C) | Notes (G/C) | Kind+Class F1 | Feat P | Feat R | Feat F1 | k/n Match | Occ Agr | HowSeen Agr |
|---|---|---|---|---|---|---|---|---|---|
| `fried2021_dermoscopy_delphi` | 31/0 | 115/0 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| `garbe2025_melanoma_guideline` | 15/0 | 131/0 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| `lallas2018_melanoma_in_situ_criteria` | 13/0 | 253/0 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| `mahmood2026_perineuriomatous_nevus` | 3/0 | 27/0 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| `menzies1996_featureless_melanoma` | 17/0 | 89/0 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| `pusiol2015_meltump_case_series` | 12/0 | 92/0 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| **Macro Avg** | - | - | **0.0000** | **0.0000** | **0.0000** | **0.0000** | **0.0000** | **0.0000** | **0.0000** |

## Go / No-Go Verdict & Diagnostics

- **Verdict: NO-GO** for bulk scaling with `qwen2.5-32b-32k` on raw CSV output (`0/6` mechanical pass rate vs `100%` Go bar; `0.0000` across candidate metrics because candidate tables were rejected before promotion).
- **Root Causes (from [run_log.json](run_log.json) and `annotations/*/qwen_v5/process/reader/raw_attempt_*.txt`):**
  1. **Fragile 14/18-column CSV formatting:** Even with header-fallback extraction, `lallas2018`, `menzies1996`, and `pusiol2015` failed RFC 4180 CSV validation (`11–17` columns vs exact `14`/`18` due to omitted trailing empty commas or unescaped commas/quotes in verbatim quotes).
  2. **32k context overflow on long guidelines:** `garbe2025` (~45k tokens + ~4k `SKILL.md`) exceeds Ollama `qwen2.5:32b`'s `32768` context window.
  3. **Timeouts on long outputs:** `fried2021`, `garbe2025`, and `mahmood2026` hit the `600 s` HTTP timeout during retries.
- **Recommended Next Fix Before Re-Benchmarking:** Switch `run_qwen_pipeline.py` from raw CSV generation to structured JSON (`response_format` / schema-constrained JSON records & notes converted deterministically to CSV in Python) and serve `Qwen2.5-72B-Instruct-AWQ` or `Qwen3-32B` with `--max-model-len 65536`.
