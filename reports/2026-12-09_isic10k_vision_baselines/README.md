# ISIC 10k Vision Baselines & Hybrid Fusion (2026-12-09)

**Question.** How does the frozen Sonnet 120-Q 10-subtype Ridge compare against zero-cost dermatology/VLM vision baselines (PanDerm/DermLIP linear probe, DermLIP 120-Q Concept Bottleneck, Qwen2.5-VL-7B, SkinGPT-R1) and Sonnet+PanDerm hybrid fusion on ISIC 10k?

## Setup
- **Train / Val:** `D3_isic10k_train` (7,000 imgs, patient+dhash grouped 5-fold inner log-loss CV + 5-fold grouped CV for frozen 95%-sens `collapse_malignant` cutoff) -> `D4 + D4b` (1,500 val; 1,104 patient-disjoint), 1,000 patient-bootstrap CIs. 0 test IDs touched.
- **Taxonomy alignment:** `conf/base.yaml` updated (`Solar lentigo` -> `null`, added `Lentigo NOS` -> `flat melanotic pigmentation`).
- **Hybrid fusion weighting:** Selected `block_norm` (`block-var equalized`) strictly via 5-fold train CV log-loss (1.0089).

## Results — All 1,500 Validation Images

| Model | 10c Bal Acc (95% CI) | Macro-F1 | Top-3 | Summed Mal AUROC (95% CI) | Spec @ 95%Cut | Sens @ Cut | Naevus-Mel AUROC | Δ Bal Acc vs Sonnet |
|---|---|---|---|---|---|---|---|---|
| Sonnet 120-Q Directional (10c Ridge) | 0.548 (0.511–0.581) | 0.501 | 0.840 | 0.887 (0.867–0.904) | 0.594 | 0.943 | 0.926 | reference |
| PanDerm/DermLIP Image Emb (512-D Ridge) | 0.678 (0.644–0.709) | 0.626 | 0.911 | 0.930 (0.915–0.944) | 0.687 | 0.944 | 0.938 | +0.130 (+0.089, +0.170) |
| DermLIP 120-Q Concept Bottleneck (Plan E(c)) | 0.656 (0.620–0.691) | 0.600 | 0.899 | 0.926 (0.911–0.941) | 0.668 | 0.949 | 0.938 | +0.108 (+0.063, +0.152) |
| Hybrid Fusion: Sonnet 120-Q + PanDerm (block-var equalized) | 0.685 (0.651–0.717) | 0.629 | 0.914 | 0.935 (0.920–0.947) | 0.708 | 0.947 | 0.946 | +0.137 (+0.100, +0.173) |
| Qwen2.5-VL-7B img_L0 (3584-D Ridge) | 0.603 (0.568–0.637) | 0.552 | 0.870 | 0.892 (0.873–0.909) | 0.577 | 0.954 | 0.930 | +0.054 (+0.014, +0.094) |
| Qwen2.5-VL-7B img_L28 (3584-D Ridge) | 0.587 (0.552–0.622) | 0.549 | 0.865 | 0.895 (0.875–0.913) | 0.590 | 0.956 | 0.936 | +0.039 (-0.006, +0.088) |
| SkinGPT-R1 img_L0 (3584-D Ridge) | 0.603 (0.570–0.638) | 0.552 | 0.874 | 0.892 (0.874–0.909) | 0.575 | 0.956 | 0.931 | +0.055 (+0.015, +0.096) |
| SkinGPT-R1 img_L28 (3584-D Ridge) | 0.571 (0.536–0.605) | 0.541 | 0.869 | 0.891 (0.870–0.909) | 0.583 | 0.949 | 0.929 | +0.023 (-0.022, +0.068) |

## Results — 1,104 Patient-Disjoint Validation Images

| Model | 10c Bal Acc (95% CI) | Summed Mal AUROC (95% CI) | Naevus-Mel AUROC | Δ Bal Acc vs Sonnet |
|---|---|---|---|---|
| Sonnet 120-Q Directional (10c Ridge) | 0.535 (0.495–0.572) | 0.882 (0.859–0.903) | 0.918 | reference |
| PanDerm/DermLIP Image Emb (512-D Ridge) | 0.671 (0.633–0.707) | 0.918 (0.899–0.938) | 0.933 | +0.136 (+0.091, +0.184) |
| DermLIP 120-Q Concept Bottleneck (Plan E(c)) | 0.653 (0.617–0.687) | 0.916 (0.897–0.934) | 0.933 | +0.117 (+0.072, +0.163) |
| Hybrid Fusion: Sonnet 120-Q + PanDerm (block-var equalized) | 0.671 (0.635–0.707) | 0.923 (0.905–0.941) | 0.939 | +0.136 (+0.096, +0.179) |
| Qwen2.5-VL-7B img_L0 (3584-D Ridge) | 0.604 (0.568–0.643) | 0.889 (0.866–0.910) | 0.918 | +0.069 (+0.028, +0.111) |
| Qwen2.5-VL-7B img_L28 (3584-D Ridge) | 0.591 (0.551–0.633) | 0.893 (0.873–0.914) | 0.925 | +0.056 (+0.007, +0.104) |
| SkinGPT-R1 img_L0 (3584-D Ridge) | 0.605 (0.568–0.644) | 0.888 (0.865–0.909) | 0.918 | +0.070 (+0.027, +0.114) |
| SkinGPT-R1 img_L28 (3584-D Ridge) | 0.566 (0.527–0.605) | 0.888 (0.867–0.910) | 0.916 | +0.030 (-0.015, +0.076) |

## Takeaway & Caveats
- **0.90 AUROC target check:** Hybrid Sonnet 120-Q + PanDerm summed malignancy AUROC = **0.935** (1,500 val) / **0.923** (1,104 unshared) — crossed 0.90: **YES**.
- Full tables and C-grid warnings (if any) are in [summary.csv](summary.csv) and [paired.csv](paired.csv).
