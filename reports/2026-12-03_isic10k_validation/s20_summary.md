# S20 Valpage: Questions as a Representation: validation (Third page (ISIC 10,000-image set, scored on the validation split))

Page built 2026-12-03-18:27:42 from S19's validation scores of 1500 validation images (120 questions; models and clusters fixed on 7000 training images): [page.html](page.html) (1.99 MB, self-contained). This stage computes no score.

Order of the page: Overview; I Answers; appendix to I, the three answering models; II the ten-subtype model; III the benign-against-malignant reference model; IV Importance; V Clusters; Methods.

## Checks that the page holds what S19 computed

- Validation images: 1500 on the page, 1500 in tenclass_confusion.csv; images per subtype agree with the table's row totals.
- Clusters at the main cut: 33 on the page, 33 in clusters_validation.csv; 7 on the training shortlist, of which 6 pass the thresholds on validation; 7 clusters pass on validation in all.
- Rarely affirmed findings: 47 on the page, 47 in rare_yes_validation.csv.
- Subtype rows: 10 on the page, 10 in tenclass_per_subtype.csv. Answering models: 4.
- Template placeholders left unfilled: 0. Thumbnails embedded: 441.
- All of the above consistent: yes.

## Headline numbers shown (from S19)

Ten subtypes on validation: balanced accuracy 0.548 (0.511 to 0.581), macro-F1 0.501. Benign against malignant: AUROC 0.879 (0.859 to 0.899).

## Files

- page.html; payload_check.json.
