# What was fixed on the training images before the validation images were scored

Written 2026-12-03-18:26:37 by run 20261203-182631_isic10k-validation-sonnet, before any validation label was read by this stage. Decision of 2026-12-03 (Nicole): the validation images of the 10,000-image ISIC set are scored, once, with everything fixed on the training images beforehand; the test images stay untouched.

Everything below comes from the 7000 training images and their 120 questions (stage outputs: manifest `59e05ba38e52`, embed `c92d1c279545`, ridge `19bc6e97b79d`, qclusters `a2588d4e8a0c`, dxclusters `5ebdece63f3e`).

## Final models

Ridge (L2-penalised logistic regression) fitted by S10 on all training images, lambda chosen by grouped cross-validation on those images. The files were written when S10 ran and have not been touched since; their hashes are recorded so that a later change would show.

| answering model | score | task | questions | lambda | training images | S10 output | file written | sha256 (first 16) |
|---|---|---|---|---|---|---|---|---|
| Claude Sonnet 5.5 | Directional Score | benign against malignant | all (120) | 50 | 5631 | `19bc6e97b79d` | 2026-11-30-00:23:17 | `30cd919bb390f73b` |
| Claude Sonnet 5.5 | Directional Score | benign against malignant | lasso27 (27) | 20 | 5631 | `19bc6e97b79d` | 2026-11-30-00:23:25 | `41dd80409d4563a2` |
| Claude Sonnet 5.5 | Directional Score | benign against malignant | lasso60 (60) | 33 | 5631 | `19bc6e97b79d` | 2026-11-30-00:23:32 | `06ad9d10301c9b2b` |
| Claude Sonnet 5.5 | Directional Score | ten subtypes | all (120) | 33 | 7000 | `19bc6e97b79d` | 2026-11-30-00:26:18 | `c07bb52a24607a3d` |
| Claude Sonnet 5.5 | Directional Score | ten subtypes | lasso27 (27) | 20 | 7000 | `19bc6e97b79d` | 2026-11-30-00:26:32 | `b865a2807f12ea19` |
| Claude Sonnet 5.5 | Directional Score | ten subtypes | lasso60 (60) | 33 | 7000 | `19bc6e97b79d` | 2026-11-30-00:27:46 | `62fc438d12571127` |
| Claude Sonnet 5.5 | P(yes) | benign against malignant | all (120) | 50 | 5631 | `1d243a0790dd` | 2026-11-30-03:32:58 | `de37a6f3af77aca1` |
| Claude Sonnet 5.5 | P(yes) | benign against malignant | lasso27 (27) | 20 | 5631 | `1d243a0790dd` | 2026-11-30-03:33:05 | `086e933385b43539` |
| Claude Sonnet 5.5 | P(yes) | benign against malignant | lasso60 (60) | 50 | 5631 | `1d243a0790dd` | 2026-11-30-03:33:14 | `f74ed35c583def13` |
| Claude Sonnet 5.5 | P(yes) | ten subtypes | all (120) | 50 | 7000 | `1d243a0790dd` | 2026-11-30-03:39:03 | `911da67894426d0c` |
| Claude Sonnet 5.5 | P(yes) | ten subtypes | lasso27 (27) | 20 | 7000 | `1d243a0790dd` | 2026-11-30-03:39:51 | `5617d89c4f622914` |
| Claude Sonnet 5.5 | P(yes) | ten subtypes | lasso60 (60) | 33 | 7000 | `1d243a0790dd` | 2026-11-30-03:43:07 | `9a73ae41e9ceb132` |
| Qwen2.5-VL-7B | P(yes) | benign against malignant | all (120) | 50 | 5631 | `c5245eb1e07a` | 2026-11-23-02:41:38 | `bb7cfb7deb499712` |
| Qwen2.5-VL-7B | P(yes) | ten subtypes | all (120) | 50 | 7000 | `c5245eb1e07a` | 2026-11-23-02:43:30 | `daddd73b271ee9c3` |
| SkinGPT-R1 | P(yes) | benign against malignant | all (120) | 100 | 5631 | `6b4c40df7d09` | 2026-11-30-01:12:54 | `42bc8f1b0c4563e2` |
| SkinGPT-R1 | P(yes) | benign against malignant | lasso27 (27) | 50 | 5631 | `6b4c40df7d09` | 2026-11-30-01:13:02 | `a1d81549fc2b594a` |
| SkinGPT-R1 | P(yes) | benign against malignant | lasso60 (60) | 100 | 5631 | `6b4c40df7d09` | 2026-11-30-01:13:11 | `c40e93532b7f3843` |
| SkinGPT-R1 | P(yes) | ten subtypes | all (120) | 100 | 7000 | `6b4c40df7d09` | 2026-11-30-01:13:41 | `b5bfdd2534320684` |
| SkinGPT-R1 | P(yes) | ten subtypes | lasso27 (27) | 33 | 7000 | `6b4c40df7d09` | 2026-11-30-01:14:04 | `77ee7f5a1f9499e1` |
| SkinGPT-R1 | P(yes) | ten subtypes | lasso60 (60) | 50 | 7000 | `6b4c40df7d09` | 2026-11-30-01:14:42 | `268220b821a928d4` |

## Cutoffs

P(malignant) at which 95% of malignant training images are called malignant, read from S10's out-of-fold predictions (one value per repeat of the cross-validation; the mean is the frozen cutoff):

- Claude Sonnet 5.5, Directional Score: 0.2186 (per repeat 0.2176, 0.2148, 0.2192, 0.2173, 0.2239)
- Claude Sonnet 5.5, P(yes): 0.2166 (per repeat 0.2199, 0.2149, 0.2148, 0.2117, 0.2215)
- Qwen2.5-VL-7B, P(yes): 0.2292 (per repeat 0.2283, 0.2292, 0.2234, 0.2317, 0.2335)
- SkinGPT-R1, P(yes): 0.2263 (per repeat 0.2281, 0.2297, 0.2218, 0.2248, 0.2272)
- The direct question of this run (stated P(yes), training answers): 0.120

## Clusters

Spearman's rho on P(yes) across the training images, complete linkage on 1 - |rho|; members reversed where they move against the central question; a cluster is named after the subtype with the highest one-versus-rest AUROC. Main cut |rho| = 0.6 (33 clusters, 28 single questions); also computed at 0.4, 0.5, 0.6, 0.7, 0.8. Members, directions and names are those in S17's payload (sha256 `78d0f4a25f94cd24`).

Shortened list: AUROC for the named subtype at least 0.65; two members each affirmed on at least 2% of the images; yes/no overlap at least 0.25 above that of unrelated questions; summed ridge weight at least 1.5. On the training images: clusters 4, 10, 13, 14, 22, 27, 30.

Rarely affirmed: affirmed on at least 30 training images and on fewer than 5% of them; 47 items, 30 strongly associated on training (at least 60% of the "yes" images are images on which a common cluster is also affirmed, 40 points above that cluster's share of all images, or one subtype with at least 40% of them and 3 times its share). Each finding keeps the cluster and the subtype it was tied to on the training images.

## Rules for the validation numbers

- No AUROC for a subtype with fewer than 20 validation images, no share with a denominator below 20; overlap measured from members affirmed on at least max(0.01 of the images, 20) images.
- Uncertainty: 1000 bootstrap resamples of the validation images by patient (ISIC patient_id where recorded, else lesion); intervals are the 2.5th to 97.5th percentile.
- Nothing is refitted, retuned or reselected on the validation images.
