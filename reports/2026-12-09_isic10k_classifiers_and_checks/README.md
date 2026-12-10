# ISIC 10k Non-Linear Classifiers & SkinGPT-R1 Checks (2026-12-09)

**Question.** (1) Do non-linear classifiers (MLP, HGB, RF, Elastic Net, Lasso) beat Ridge on 7,000 x 120 Sonnet answers? (2) Why did SkinGPT-R1 drop on the 396 shared-patient val images (`0.485 -> 0.458`), and how often is `yesno_mass < 0.90`? (3) Can SkinGPT-R1's ~1 tok/s reasoning slowdown be fixed?

## 1. Non-Linear Classifier Check (7k Train -> 1,500 Val)

| Model | 10c Bal Acc (95% CI) | Macro-F1 | Top-3 | Summed Mal AUROC (95% CI) | Spec @ 95%Cut | Δ Bal Acc vs Ridge |
|---|---|---|---|---|---|---|
| Sonnet 120-Q (l2) | 0.548 (0.511–0.581) | 0.501 | 0.840 | 0.887 (0.867–0.904) | 0.594 | reference |
| Sonnet 120-Q (l1) | 0.556 (0.521–0.589) | 0.504 | 0.841 | 0.886 (0.865–0.903) | 0.592 | +0.008 (-0.008, +0.026) |
| Sonnet 120-Q (enet) | 0.555 (0.518–0.588) | 0.508 | 0.845 | 0.886 (0.866–0.904) | 0.584 | +0.007 (-0.005, +0.018) |
| Sonnet 120-Q (hgb) | 0.527 (0.497–0.556) | 0.516 | 0.866 | 0.891 (0.870–0.909) | 0.581 | -0.021 (-0.052, +0.012) |
| Sonnet 120-Q (rf) | 0.522 (0.487–0.555) | 0.474 | 0.847 | 0.884 (0.864–0.903) | 0.577 | -0.026 (-0.060, +0.007) |
| Sonnet 120-Q (mlp) | 0.556 (0.520–0.588) | 0.508 | 0.849 | 0.889 (0.869–0.908) | 0.615 | +0.008 (-0.021, +0.034) |

## 2. SkinGPT-R1 Anomaly Audit
- **396 shared-patient drop (`0.485 -> 0.458`):** On the 396 shared-patient val images alone, SkinGPT-R1 bal acc = **0.383** (vs **0.485** unshared, **0.458** all 1,500). Driven by `0/3` (`0.0%`) on `inflammatory or infectious` (vs `36.8%` on `n=19` unshared; Qwen got `2/3`, Sonnet `3/3`), plus drops on `benign vascular` (`88.2% -> 65.5%`), `indeterminate melanocytic` (`58.0% -> 41.2%`), and `malignant epidermal` (`40.5% -> 26.4%`) despite higher dermoscopic share (88.6% vs 79.3%). See [skingpt_anomalies.csv](skingpt_anomalies.csv).
- **Yes+No mass < 0.90:** Train `1544/840000` (0.18%); Val unshared `228/132480` (0.17%); Val shared `99/47520` (0.21%). **100% of low-mass answers occur on a single question (`DQ043`: ~21–25% of images)**, vs `0` for Qwen2.5-VL-7B. See [skingpt_yesno_mass.csv](skingpt_yesno_mass.csv).

## 3. SkinGPT-R1 Reasoning Speed Check
- **Speed profiling (GPU 0, `sdpa`, `</answer>` stopping criteria):** Fixed generation throughput to **32.46 tok/s** (`12.81 s` on `ISIC_0000049`, `8.99 s` on `ISIC_0000032` vs ~1 tok/s unstopped baseline).
- **100-image balanced val run (`mean 14.93 s/img`, seed 0):** Even with full reasoning, SkinGPT-R1 parsed on `75%` of images (`25%` truncated at 512 tokens) and scored **0.164** 10-subtype bal acc (`0.130` acc, `53.3%` mal sens, `12.0%` ben spec; over-predicting Melanoma/BCC on 53/75 parsed outputs). Confirms dropping the zero-shot row from main paper tables (Locked Decision #5). See [skingpt_reasoning_summary.json](skingpt_reasoning_summary.json) and [skingpt_reasoning_100val.csv](skingpt_reasoning_100val.csv).
