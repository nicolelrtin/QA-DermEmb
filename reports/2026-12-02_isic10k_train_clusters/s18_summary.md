# S18 Trainpage: Questions as a Representation: the training images (Second page (ISIC 10,000-image set, training split))

Page built 2026-12-02-22:05:00 from 7000 training images and 120 questions: [the page](../../project_narrative/index_v2_isic10k_train.html) (1.52 MB, self-contained). All scores are cross-validated on the training images (nested, 5 repeats of 5 folds grouped by patient, S10). The validation images are answered but not scored, and no number from them appears here.

## Checks that the page holds what the stages computed

- Clusters at the main cut: 33 on the page, 33 in S17's clusters.csv.
- Rarely affirmed questions and clusters: 47 on the page, 47 in rare_yes.csv.
- Questions that join no cluster: 28 on the page, 28 in single_questions.csv.
- Template placeholders left unfilled: 0. Example thumbnails embedded: 301.
- Every answering model in the comparison was scored on the same outer folds (the fold sizes were compared and are equal).

## Results shown on the page

Ten subtypes, ridge on the Directional Score: balanced accuracy 0.524 (sd over the 25 folds 0.018; chance is 0.100), macro-F1 0.489, the true subtype among the first three in 84% of images.

| subtype | images | sensitivity | precision | AUROC against the rest | most often taken for |
|---|---|---|---|---|---|
| benign fibro-histiocytic | 666 | 0.42 | 0.44 | 0.826 | malignant adnexal follicular (10%) |
| benign melanocytic | 1056 | 0.71 | 0.76 | 0.951 | indeterminate melanocytic (8%) |
| benign vascular | 429 | 0.81 | 0.75 | 0.974 | malignant adnexal follicular (5%) |
| flat melanotic pigmentation | 209 | 0.46 | 0.20 | 0.876 | indeterminate melanocytic (20%) |
| inflammatory or infectious | 105 | 0.42 | 0.12 | 0.833 | malignant epidermal (14%) |
| indeterminate epidermal | 1055 | 0.48 | 0.58 | 0.861 | malignant epidermal (14%) |
| indeterminate melanocytic | 314 | 0.46 | 0.29 | 0.897 | flat melanotic pigmentation (20%) |
| malignant adnexal follicular | 1056 | 0.54 | 0.58 | 0.889 | malignant epidermal (13%) |
| malignant epidermal | 1055 | 0.51 | 0.57 | 0.881 | indeterminate epidermal (13%) |
| malignant melanocytic | 1055 | 0.44 | 0.61 | 0.868 | indeterminate melanocytic (12%) |

Benign against malignant (secondary; 2465 benign and 3166 malignant images): AUROC 0.873 for the two-class ridge, 0.876 for the ten-subtype model read as benign against malignant, 0.818 for the direct question. benign melanocytic against malignant melanocytic, read from the ten-subtype model: AUROC 0.915.

The answering models on the same images and folds:

| answering model | how asked | score | balanced accuracy, ten subtypes | macro-F1 | AUROC, benign against malignant | difference in balanced accuracy from this run (folds higher) |
|---|---|---|---|---|---|---|
| Claude Sonnet 5.5 | one prompt per topic | Directional Score | 0.524 ± 0.018 | 0.489 ± 0.013 | 0.873 ± 0.009 | this run |
| Claude Sonnet 5.5 | one prompt per topic | P(yes) | 0.518 ± 0.019 | 0.484 ± 0.014 | 0.871 ± 0.010 | -0.006 (11 of 25) |
| Qwen2.5-VL-7B | one question per prompt | P(yes) | 0.482 ± 0.014 | 0.446 ± 0.011 | 0.845 ± 0.012 | -0.042 (1 of 25) |
| SkinGPT-R1 | one question per prompt | P(yes) | 0.451 ± 0.017 | 0.412 ± 0.013 | 0.834 ± 0.011 | -0.073 (0 of 25) |

## Files

- page.html; tenclass_per_subtype.csv; tenclass_confusion.csv; answerers_compared.csv; payload_check.json.
