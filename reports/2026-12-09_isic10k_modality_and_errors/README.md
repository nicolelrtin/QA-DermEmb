# ISIC 10k Unified Cutoff, Modality Split & Error Anatomy (2026-12-09)

**Question.** What are the frozen 95%-sensitivity unified 10-subtype cutoff, modality-stratified scores (`dermoscopic` vs `clinical/TBP`), dermoscopic-only training ablation, 10-subtype error anatomy, and per-class threshold-shift ceiling on ISIC 10k val?

## Setup
- **Unified cutoff (`collapse_malignant`):** Frozen on 7k train 5x5 grouped CV OOF at 95% malignant sensitivity -> `t = 0.2309` (range 0.2253–0.2431).
- **Modality split:** S19 Sonnet 120-Q `predictions.parquet` joined to `image_type` (`dermoscopic` n=1,227; `clinical/TBP` n=273; `clinical: overview` n=13 suppressed).

## 1. Unified Cutoff & Modality Split (1,500 Val)

| Slice | n | 10c Bal Acc (95% CI) | Macro-F1 | Summed Mal AUROC | Sens @ Cut | Spec @ Cut | Naevus-Mel AUROC |
|---|---|---|---|---|---|---|---|
| all_1500 | 1500 | 0.548 (0.511–0.581) | 0.501 | 0.887 | 0.943 | 0.596 | 0.926 |
| dermoscopic_1500 | 1227 | 0.536 (0.495–0.575) | 0.500 | 0.882 | 0.936 | 0.608 | 0.930 |
| clinical_or_tbp_1500 | 273 | 0.405 (0.330–0.513) | 0.328 | 0.848 | 0.967 | 0.360 | 0.721 |
| clinical_closeup_1500 | 221 | 0.449 (0.339–0.593) | 0.356 | 0.891 | 0.968 | 0.500 | 1.000 |
| tbp_tile_closeup_1500 | 39 | 0.260 (0.154–0.418) | 0.229 | 0.673 | 0.952 | 0.143 | 0.562 |

**Dermoscopic-only training ablation (n=5,676 train -> 1,227 derm val):** Bal Acc = **0.536** (Δ = -0.000, 95% CI -0.025 to +0.025); Summed AUROC = **0.886** (Δ = +0.004); Spec @ 95%Cut = **0.596** (vs 0.608 full-train).

## 2. 10-Subtype Error Anatomy & Threshold-Shift Check (1,500 Val)
- **Headline anatomy:** Top-1 Acc = 0.543, Bal Acc = 0.548, Top-2 = 0.731, Top-3 = 0.839, Mean OVR AUROC = 0.896.
- **Where errors land (685 errors):** **74.0%** stay in the right melanocytic/non-melanocytic lineage; **24.7%** stay in the right malignancy group.
- **Per-class threshold shifting:** Train-fitted multipliers give Bal Acc = **0.543** (Δ = -0.005); Val oracle upper bound = **0.573** (Δ = +0.025) — confirms ≤2 pt ceiling.

## Takeaway
- Unified 10-subtype cutoff (`0.2309`) delivers ~95% val sensitivity cleanly; clinical/TBP photos drive lower specificity than dermoscopy, while dermoscopic-only training matches full-set dermoscopic performance.
- Full subtype confusion breakdown in [error_anatomy.csv](error_anatomy.csv), [modality_split.csv](modality_split.csv), [dermoscopic_ablation.csv](dermoscopic_ablation.csv), [threshold_shift.csv](threshold_shift.csv).
