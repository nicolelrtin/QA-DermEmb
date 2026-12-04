# S19 Valscore: the frozen models and clusters on the validation images

1500 validation images (1104 without a patient in the training split), 1412 patients or lesions, scored once. Decision of 2026-12-03 (Nicole): the validation images of the 10,000-image ISIC set are scored, once, with everything fixed on the training images beforehand; the test images stay untouched. What was fixed beforehand is in [frozen_spec.md](frozen_spec.md). Intervals are the 2.5th to 97.5th percentiles of 1000 bootstrap resamples by patient.

## Checks that the scoring did what it should

- Images in both the training and the validation split: 0; lesions in both: 0; duplicated validation images: 0.
- Validation images whose patient also has training images: 396 (396 of them in the part set up for that; the rest have no recorded patient or none in training).
- Questions the same (ids, wording, order) in the training and validation answers, and every question of the model present: Claude Sonnet 5.5 (Directional Score): yes, 1500 images, 0 missing values; Claude Sonnet 5.5 (P(yes)): yes, 1500 images, 0 missing values; Qwen2.5-VL-7B (P(yes)): yes, 1500 images, 0 missing values; SkinGPT-R1 (P(yes)): yes, 1500 images, 0 missing values.
- Scores computed the same way in training and validation answers of this run: yes (confidence).
- Validation images per subtype: benign fibro-histiocytic 142, benign melanocytic 227, benign vascular 92, flat melanotic pigmentation 44, inflammatory or infectious 22, indeterminate epidermal 226, indeterminate melanocytic 67, malignant adnexal follicular 227, malignant epidermal 226, malignant melanocytic 227.
- With the validation labels shuffled (200 times): balanced accuracy 0.099 on average (chance 0.100), benign-against-malignant AUROC 0.499 (chance 0.500).
- Clustering the validation answers afresh and comparing with the training clusters: adjusted Rand index 0.66. The yardstick is a random 1500 of the training images clustered the same way: 0.86 on average (0.62 to 0.99 over 20 draws). Of the 99 pairs of questions that share a training cluster, 68 share one on validation (training subsamples keep 86%).
- Reversed members: pairs inside a training cluster that correlate against the cluster's direction on validation, at the main cut: 0 of 99.
- Cluster AUROCs with shuffled validation labels: a cluster's highest distance from 0.5 reaches 0.126 in 5% of shuffles.

## Training cross-validation beside validation

| score | training cross-validation (sd over folds) | validation (interval) |
|---|---|---|
| Balanced accuracy, ten subtypes | 0.524 (0.018) | 0.548 (0.511 to 0.581) |
| Macro-F1, ten subtypes | 0.489 (0.013) | 0.501 (0.472 to 0.527) |
| True subtype among the first three | 0.840 | 0.839 (0.820 to 0.858) |
| AUROC, benign against malignant | 0.873 (0.009) | 0.879 (0.859 to 0.899) |
| Specificity at 95% sensitivity (validation: at the training cutoff) | 0.524 (0.029) | 0.550 (0.505 to 0.593) |
| Sensitivity at the training cutoff (target 0.95) | 0.950 | 0.954 (0.938 to 0.970) |
| AUROC, naevus against melanoma from the ten-subtype model | 0.915 | 0.926 (0.900 to 0.947) |
| AUROC of the direct question | 0.818 (0.009) | 0.831 (0.808 to 0.854) |

## Results on the validation images

### Ten subtypes

| images | balanced accuracy | macro-F1 | accuracy | true subtype in first two | in first three |
|---|---|---|---|---|---|
| all 1500 | 0.548 (0.511 to 0.581) | 0.501 (0.472 to 0.527) | 0.543 (0.516 to 0.570) | 0.731 (0.708 to 0.751) | 0.839 (0.820 to 0.858) |
| 1104 without a patient in training | 0.536 (0.496 to 0.574) | 0.486 (0.454 to 0.514) | 0.533 (0.504 to 0.561) | 0.740 (0.713 to 0.765) | 0.855 (0.834 to 0.875) |

An AUROC is not given for a subtype with fewer than 20 validation images.

| subtype | images | sensitivity (interval) | precision | AUROC against the rest | most often taken for |
|---|---|---|---|---|---|
| benign fibro-histiocytic | 142 | 0.49 (0.39 to 0.57) | 0.50 | 0.853 | malignant adnexal follicular (8%) |
| benign melanocytic | 227 | 0.71 (0.65 to 0.77) | 0.78 | 0.950 | indeterminate melanocytic (10%) |
| benign vascular | 92 | 0.85 (0.76 to 0.92) | 0.70 | 0.979 | malignant epidermal (5%) |
| flat melanotic pigmentation | 44 | 0.57 (0.42 to 0.72) | 0.24 | 0.910 | indeterminate melanocytic (16%) |
| inflammatory or infectious | 22 | 0.50 (0.28 to 0.71) | 0.13 | 0.845 | malignant epidermal (18%) |
| indeterminate epidermal | 226 | 0.46 (0.39 to 0.52) | 0.60 | 0.870 | malignant epidermal (16%) |
| indeterminate melanocytic | 67 | 0.42 (0.30 to 0.53) | 0.27 | 0.919 | flat melanotic pigmentation (25%) |
| malignant adnexal follicular | 227 | 0.54 (0.47 to 0.61) | 0.58 | 0.888 | malignant epidermal (13%) |
| malignant epidermal | 226 | 0.50 (0.43 to 0.57) | 0.55 | 0.878 | malignant adnexal follicular (15%) |
| malignant melanocytic | 227 | 0.46 (0.39 to 0.53) | 0.63 | 0.870 | indeterminate melanocytic (11%) |

Fewer questions (the lasso's choice was made on the training images):

| questions | balanced accuracy | macro-F1 | AUROC, benign against malignant |
|---|---|---|---|
| all (120) | 0.548 (0.511 to 0.581) | 0.501 (0.472 to 0.527) | 0.879 (0.859 to 0.899) |
| lasso27 (27) | 0.479 (0.444 to 0.514) | 0.437 (0.411 to 0.461) | 0.872 (0.850 to 0.891) |
| lasso60 (60) | 0.517 (0.482 to 0.550) | 0.480 (0.452 to 0.505) | 0.877 (0.857 to 0.897) |

### Benign against malignant, and naevus against melanoma

527 benign and 680 malignant validation images. Ridge trained on the two groups: AUROC 0.879 (0.859 to 0.899). At the cutoff fixed on the training images (P(malignant) >= 0.219): sensitivity 0.954 (0.939 to 0.970), specificity 0.550 (0.505 to 0.593). The ten-subtype model read as benign against malignant: 0.887 (0.867 to 0.904). The direct question: AUROC 0.831 (0.808 to 0.854). benign melanocytic against malignant melanocytic (227 and 227 images), from the ten-subtype model: 0.926 (0.900 to 0.947).

### The answering models

Each model's own frozen ridge on its own validation answers.

| answering model | score | images | balanced accuracy, ten subtypes | macro-F1 | AUROC, benign against malignant | balanced accuracy minus this run's |
|---|---|---|---|---|---|---|
| Claude Sonnet 5.5 | Directional Score | 1500 | 0.548 (0.511 to 0.581) | 0.501 (0.472 to 0.527) | 0.879 (0.859 to 0.899) | this run |
| Claude Sonnet 5.5 | Directional Score | 1104 | 0.536 (0.496 to 0.574) | 0.486 (0.454 to 0.514) | 0.879 (0.857 to 0.902) | this run |
| Claude Sonnet 5.5 | P(yes) | 1500 | 0.541 (0.505 to 0.576) | 0.497 (0.468 to 0.525) | 0.877 (0.855 to 0.896) | -0.007 (-0.028 to +0.013) |
| Claude Sonnet 5.5 | P(yes) | 1104 | 0.526 (0.487 to 0.564) | 0.480 (0.447 to 0.509) | 0.874 (0.850 to 0.897) | -0.010 (-0.035 to +0.014) |
| Qwen2.5-VL-7B | P(yes) | 1500 | 0.511 (0.474 to 0.543) | 0.461 (0.434 to 0.484) | 0.848 (0.826 to 0.870) | -0.038 (-0.075 to -0.003) |
| Qwen2.5-VL-7B | P(yes) | 1104 | 0.516 (0.476 to 0.557) | 0.456 (0.423 to 0.489) | 0.841 (0.815 to 0.866) | -0.021 (-0.060 to +0.021) |
| SkinGPT-R1 | P(yes) | 1500 | 0.458 (0.425 to 0.489) | 0.411 (0.385 to 0.434) | 0.836 (0.812 to 0.859) | -0.091 (-0.131 to -0.050) |
| SkinGPT-R1 | P(yes) | 1104 | 0.485 (0.448 to 0.522) | 0.415 (0.384 to 0.444) | 0.828 (0.800 to 0.855) | -0.051 (-0.090 to -0.010) |

### The training clusters on the validation answers

Of the 7 clusters on the training shortlist, 6 pass the same thresholds on the validation images; passing on validation without being on the training list: cluster 24. In 29 of 33 clusters the subtype the cluster was named after on training is also the one with the highest AUROC on validation; the AUROC for the named subtype changes by -0.003 on average (rank correlation between training and validation 0.88).

| cluster | questions | named after | AUROC training | AUROC validation | excess overlap training | validation | two members' yes rate, validation | passes on validation |
|---|---|---|---|---|---|---|---|---|
| 4 | Does the lesion score 3 or more on the revised 7-point checklist?; Can the lesion be described by plain clinical concepts such as asymmetry, irregular border or multiple colours?; Is colour variance inside the lesion high? | malignant melanocytic | 0.810 | 0.806 | 0.36 | 0.34 | 52.7%, 18.4% | yes |
| 10 | Are signs of chronic sun damage visible around the lesions?; Does the image contain visible demographic cues (e.g., age-related skin changes) that a model could exploit?; Is epidermal pigmentation visibly heterogeneous across the normal skin? | indeterminate epidermal | 0.742 | 0.722 | 0.38 | 0.37 | 36.7%, 36.3% | yes |
| 13 | Is citrine (yellowish, thickened) skin visible?; Is a yellow or yellow-white structureless area present in the lesion? | malignant epidermal | 0.750 | 0.730 | 0.45 | 0.45 | 10.3%, 2.9% | yes |
| 14 | Does the skin surface appear rough?; Are whitish scales present (a correlate of hyperkeratosis)?; Is prominent hyperkeratosis present?; Does a thick keratin layer make the lesion surface look white or opaque? | malignant epidermal | 0.814 | 0.797 | 0.42 | 0.45 | 26.8%, 22.8% | yes |
| 22 | Is the lesion a plaque?; Are white scales present on an inflamed plaque?; Are well-demarcated, scaly erythematous plaques present?; Is pink-red the predominant colour of a keratinizing lesion?; Does the lesion appear as an erythematous plaque or patch? | malignant epidermal | 0.814 | 0.809 | 0.44 | 0.42 | 32.3%, 9.5% | yes |
| 27 | Does the lesion resemble a vascular lesion?; Does the lesion look like a vascular neoplasm (uniform red to purple colour)?; Is the lesion redder than the surrounding skin, suggesting higher haemoglobin content? | benign vascular | 0.926 | 0.951 | 0.41 | 0.42 | 54.1%, 7.1% | yes |
| 30 | Does the lesion have a scalloped border?; Does the lesion border contain notches or indentations? | malignant melanocytic | 0.762 | 0.752 | 0.25 | 0.24 | 51.5%, 2.9% | no |
| 24 (not on the training list) | Are dotted vessels present?; Are red dots and globules present?; Are punctate haemorrhages (haemorrhagic dots) present? | benign vascular | 0.751 | 0.741 | 0.23 | 0.27 | 5.5%, 4.5% | yes |

Rarely affirmed questions and clusters: 47 on the training list, 30 affirmed on at least 20 validation images. Of the 18 that were strongly associated on training and have enough validation images, 16 are strongly associated on validation by the same rules.

## Files

- frozen_spec.md, frozen_spec.json; headline.csv; answerers_validation.csv; tenclass_per_subtype.csv; tenclass_confusion.csv; question_sets.csv; clusters_validation.csv; shortlist_validation.csv; rare_yes_validation.csv; cv_against_validation.csv; checks.json; predictions.parquet.
