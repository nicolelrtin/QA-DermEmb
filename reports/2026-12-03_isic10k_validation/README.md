# The validation images scored once, with everything fixed on the training images (2026-12-03)

## Purpose

Until now every number for the 10,000-image ISIC set came from cross-validation on its 7,000 training images. On
2026-12-03 Nicole decided that the 1,500 validation images are scored: once, with the models, the cutoff and the
clusters fixed on the training images beforehand. The test images stay untouched. This report covers three things.

1. Two changes to how the clusters of questions are described, made on the training images before any validation
   image was scored (stage S17 dxclusters, version 2).
2. The scoring itself (new stage S19 valscore): what was fixed, the validation scores with bootstrap intervals over
   patients, and how the training clusters behave on the validation answers.
3. The page that reports it (new stage S20 valpage), now
   [project_narrative/index.html](../../project_narrative/index.html) and, under its versioned name,
   [index_v3_isic10k_val.html](../../project_narrative/index_v3_isic10k_val.html).

## Runs

| Run | What it did | Experiments | Hashes |
|---|---|---|---|
| [20261203-180721_isic10k-dxclusters-presence](../../outputs/qaemb/runs/20261203-180721_isic10k-dxclusters-presence/report.md) | S17 with the new cluster definitions, training images only | `D3_isic10k_train` (the 7,000 training images of the lab's 10,000-image ISIC set), `I1_claude_max` (images shrunk only, to at most 3.6 megapixels), `Q3_lasso120_10c` (the 120 questions the lasso kept for the ten subtypes on the beta images, plus the direct question), `M_topic` (one prompt per topic), `ANS_claude_sonnet` (Claude Sonnet 5.5), `G1` (whole image), `R1` (one replicate) | dxclusters `5ebdece63f3e`; upstream manifest `59e05ba38e52`, embed `c92d1c279545`, ridge `19bc6e97b79d`, qclusters `a2588d4e8a0c`, all cached |
| [20261203-175903_isic10k-val-shared-qwen](../../outputs/qaemb/runs/20261203-175903_isic10k-val-shared-qwen/report.md) | Qwen2.5-VL-7B answers the 396 validation images whose patient also has training images (local GPU) | `D4b_isic10k_val_shared` (those 396 validation images), `Q3_lasso120_10c`, `M_stateless` (one question per prompt), `ANS_qwen7b` (Qwen2.5-VL-7B, local), `G1`, `R1` | embed `224949ccbd62` |
| [20261203-181124_isic10k-val-shared-skingpt](../../outputs/qaemb/runs/20261203-181124_isic10k-val-shared-skingpt/report.md) | SkinGPT-R1 answers the same 396 images (local GPU) | as above with `ANS_skingpt_r1` (SkinGPT-R1, local) | embed `dec7bf1dd12d` |
| [20261203-182631_isic10k-validation-sonnet](../../outputs/qaemb/runs/20261203-182631_isic10k-validation-sonnet/report.md) | S19: the specification written, then the validation images scored; S20: first build of the page | the seven training experiments of the first row; the validation images enter through the manifests named in `valscore.parts` | valscore `a1b8317b3190`; valpage `a211bf3cc0a6` |
| [20261203-182740_isic10k-valpage-sonnet](../../outputs/qaemb/runs/20261203-182740_isic10k-valpage-sonnet/report.md) | S20 again after two sentences of the appendix were reworded; no score recomputed (S19 cached) | the same | valpage `7af201a4cfec` (the page in `project_narrative/`) |

The validation answers that S19 reads already existed, except the two local models' answers to the 396 images above:
Sonnet on `D4_isic10k_val` (the 1,104 validation images with no patient in the training split; embed `fc9b83e7d5c8`)
and on `D4b_isic10k_val_shared` (embed `4e8b772afe0a`); Qwen2.5-VL-7B and SkinGPT-R1 on `D4_isic10k_val` (embeds
`765922e1d9a5` and `60ba90c53c03`). No request was sent to the Anthropic API for this report.

[run.sh](run.sh) repeats the runs.

## 1. The two changes to the cluster definitions (training images)

**Named by presence.** A cluster used to be labelled by the subtype whose one-versus-rest AUROC lay furthest from
0.5, in either direction. Clusters of keratinising and sun-damaged skin were therefore labelled "benign melanocytic",
because naevi lack those features. A cluster is now named after the subtype in which it is most present, the one with
the highest AUROC; the subtype in which it is most absent is kept beside it as a second column and in the colours of
the matrix.

**Agreement above chance.** The share of images on which a second member agrees, given that one member is answered
"yes" (the raw overlap), is high for any two questions that are often affirmed. It is replaced, as the filter and as
the vertical axis of the scatter, by the overlap minus the value that unrelated questions with the same yes rates
would give. The raw overlap and the phi coefficient remain in the cluster details.

**The threshold, chosen on the training images.** The values of the agreement above chance on the training images,
largest first, are 0.45, 0.44, 0.42, 0.41, 0.38, 0.36, 0.31, 0.30, 0.25, 0.25, 0.23, 0.21 and smaller. We set the
threshold at 0.25: members agree a quarter more often than chance would have it. The other three thresholds are
unchanged (AUROC for the named subtype at least 0.65; two members each affirmed on at least 2% of the images; summed
ridge weight at least 1.5).

The shortlist on the training images is the same seven clusters as on 2026-12-02, with new names:

| Cluster | Central question | Named after | AUROC | Most absent in (AUROC) | Agreement above chance (overlap, expected) | Summed ridge weight |
|---|---|---|---|---|---|---|
| 27 | Does the lesion look like a vascular neoplasm? | benign vascular | 0.926 | flat melanotic pigmentation (0.202) | 0.41 (0.63, 0.22) | 2.85 |
| 14 | Is prominent hyperkeratosis present? | malignant epidermal | 0.814 | benign melanocytic (0.122) | 0.42 (0.57, 0.15) | 1.97 |
| 22 | Are well-demarcated, scaly erythematous plaques present? | malignant epidermal | 0.814 | benign melanocytic (0.142) | 0.44 (0.56, 0.12) | 2.30 |
| 4 | Can the lesion be described by asymmetry, irregular border or multiple colours? | malignant melanocytic | 0.810 | indeterminate epidermal (0.365) | 0.36 (0.64, 0.28) | 2.22 |
| 30 | Does the lesion have a scalloped border? | malignant melanocytic | 0.762 | malignant adnexal follicular (0.326) | 0.25 (0.52, 0.27) | 1.55 |
| 13 | Is citrine (yellowish, thickened) skin visible? | malignant epidermal | 0.750 | benign melanocytic (0.136) | 0.45 (0.52, 0.07) | 2.00 |
| 10 | Does the image contain visible demographic cues such as age-related skin changes? | indeterminate epidermal | 0.742 | benign melanocytic (0.182) | 0.38 (0.71, 0.33) | 3.28 |

How much this depends on the thresholds ([survivors_grid.csv](survivors_grid.csv), training images): over the grid
between 2 and 16 clusters survive; moving only the agreement threshold to 0.15, 0.25 or 0.35 gives 12, 7 or 6; moving
only the AUROC threshold between 0.60 and 0.75 gives 7, 7, 7 and 6. Cluster 30 sits exactly on the agreement
threshold, which matters below. The grid is no longer shown on the page; the table stays here.

Tables: [clusters_training.csv](clusters_training.csv), [shortlist_training.csv](shortlist_training.csv),
[rare_yes_training.csv](rare_yes_training.csv), [s17_summary.md](s17_summary.md).

## 2. What was fixed before the validation images were scored

S19 writes this specification from the training outputs before it reads a validation label; the full text, with the
hash of every model file, is [frozen_spec.md](frozen_spec.md).

- **Models.** The ridge models that S10 fitted on all training images (penalty chosen by grouped cross-validation
  there): for Sonnet's Directional Score, Sonnet's P(yes) and SkinGPT-R1's P(yes), benign against malignant and ten
  subtypes on all 120 questions and on the 27 and 60 a lasso keeps first; for Qwen's P(yes), the two models on all
  questions. Twenty files, written between 2026-11-23 and 2026-11-30.
- **Cutoff.** P(malignant) at least 0.219 for the ridge on Sonnet's Directional Score: the mean, over the five repeats
  of the training cross-validation, of the value at which 95% of malignant images were called malignant (0.215 to
  0.224 over the repeats). For the direct question, 0.12.
- **Clusters.** The 33 clusters and 28 single questions at the cut of 0.6, with members, directions and names.
- **Shortlist.** The four thresholds above and the seven clusters they keep.
- **Rarely affirmed findings.** The band (at least 30 training images, fewer than 5% of them), its 47 findings, and
  for each the subtype it points to and the cluster it occurs with.
- **Rules.** No AUROC for a subtype with fewer than 20 validation images and no share with a denominator below 20;
  1,000 bootstrap resamples of the validation images by patient, intervals from the 2.5th to the 97.5th percentile.

**A plain statement about "scored once".** While the scoring stage was being written it was executed three times in a
scratch folder to find programming errors, so validation numbers were seen before the run recorded here. Nothing was
changed in response to them: the threshold of 0.25 had been fixed and run on the training images before (run
`20261203-180721`), the models are files from November, and the numbers of the recorded run equal the scratch
numbers to the last digit. After the recorded run we reworded two sentences of the appendix's interpretation on the
page; no score, threshold or selection was touched.

## 3. Checks that the scoring did what it should

These are checks on the method; the results follow in the next section.

- No image and no lesion occurs in both the training and the validation split; no validation image is duplicated.
  396 validation images come from patients who also have training images, and all of them are in the part of the
  validation set kept for that.
- For each of the four sets of answers, the validation answers hold the same 120 questions and the direct question,
  with the same identifiers, wording and order as the training answers, and no missing value. The Directional Score
  is computed in the same way in both.
- Validation images per subtype: benign fibro-histiocytic 142, benign melanocytic 227, benign vascular 92, flat
  melanotic pigmentation 44, inflammatory or infectious 22, indeterminate epidermal 226, indeterminate melanocytic 67,
  malignant adnexal follicular 227, malignant epidermal 226, malignant melanocytic 227.
- With the validation labels shuffled across images (200 times) the balanced accuracy is 0.099 on average (chance
  0.100) and the benign-against-malignant AUROC 0.499 (chance 0.500).
- The cutoff fixed on training gives a validation sensitivity of 95.4% against the target of 95%.
- The page holds what S19 computed: image counts, counts per subtype, 33 clusters, 47 rarely affirmed findings and
  ten subtype rows agree with the tables ([s20_summary.md](s20_summary.md)).

## 4. Results on the validation images (Sonnet, Directional Score)

Balanced accuracy is the mean of the ten sensitivities, so each subtype counts equally; chance is 0.10. Intervals are
95% bootstrap intervals over patients.

| Score | All 1,500 | The 1,104 with no patient in training |
|---|---|---|
| Balanced accuracy, ten subtypes | 0.548 (0.511 to 0.581) | 0.536 (0.496 to 0.574) |
| Macro-F1, ten subtypes | 0.501 (0.472 to 0.527) | 0.486 (0.454 to 0.514) |
| True subtype among the first three choices | 83.9% (82.0 to 85.8) | 85.5% (83.4 to 87.5) |
| AUROC, benign against malignant | 0.879 (0.859 to 0.899) | 0.879 (0.857 to 0.902) |
| Sensitivity at the training cutoff | 95.4% (93.8 to 97.0) | 95.8% |
| Specificity at the training cutoff | 55.0% (50.5 to 59.3) | 51.3% |
| AUROC, ten-subtype model read as benign against malignant | 0.887 (0.867 to 0.904) | 0.882 |
| AUROC, naevus against melanoma from the ten-subtype model | 0.926 (0.900 to 0.947) | 0.918 |
| AUROC of the direct question to Sonnet | 0.831 (0.808 to 0.854) | 0.839 |

Per subtype, sensitivity runs from 0.42 (indeterminate melanocytic, 67 images, most often taken for flat melanotic
pigmentation) to 0.85 (benign vascular), and every subtype is ranked well against the rest (AUROC 0.845 to 0.979).
Inflammatory or infectious has 22 validation images, so its sensitivity of 0.50 carries an interval of 0.28 to 0.71.
With 27 questions the balanced accuracy is 0.479 and with 60 it is 0.517, against 0.548 with all 120
([question_sets.csv](question_sets.csv), [tenclass_per_subtype.csv](tenclass_per_subtype.csv),
[tenclass_confusion.csv](tenclass_confusion.csv), [headline.csv](headline.csv)).

**Cross-validation on the training images beside validation** ([cv_against_validation.csv](cv_against_validation.csv)).
The cross-validation predicted the validation scores well, and if anything was slightly pessimistic.

| Score | Training cross-validation (SD over 25 folds) | Validation |
|---|---|---|
| Balanced accuracy, ten subtypes | 0.524 (0.018) | 0.548 (0.511 to 0.581) |
| Macro-F1, ten subtypes | 0.489 (0.013) | 0.501 (0.472 to 0.527) |
| True subtype among the first three | 0.840 | 0.839 (0.820 to 0.858) |
| AUROC, benign against malignant | 0.873 (0.009) | 0.879 (0.859 to 0.899) |
| Specificity at 95% sensitivity (validation: at the training cutoff) | 0.524 (0.029) | 0.550 (0.505 to 0.593) |
| AUROC, naevus against melanoma | 0.915 | 0.926 (0.900 to 0.947) |
| AUROC of the direct question | 0.818 (0.009) | 0.831 (0.808 to 0.854) |

## 5. The three answering models on validation

Each model's own ridge, fitted on its own training answers, applied to its own validation answers. The local models
answered the 396 shared-patient images for this report (about 25 minutes of one GPU), so all three are compared on
all 1,500 images as well as on the 1,104. The difference is each model's balanced accuracy minus that of Sonnet's
Directional Score over the same bootstrap resamples ([answerers_validation.csv](answerers_validation.csv)).

| Answering model, score | Images | Balanced accuracy, ten subtypes | Macro-F1 | AUROC, benign against malignant | Difference from Sonnet's Directional Score |
|---|---|---|---|---|---|
| Sonnet, Directional Score | 1,500 | 0.548 (0.511 to 0.581) | 0.501 | 0.879 (0.859 to 0.899) | reference |
| | 1,104 | 0.536 (0.496 to 0.574) | 0.486 | 0.879 (0.857 to 0.902) | reference |
| Sonnet, P(yes) | 1,500 | 0.541 (0.505 to 0.576) | 0.497 | 0.877 (0.855 to 0.896) | -0.007 (-0.028 to +0.013) |
| | 1,104 | 0.526 (0.487 to 0.564) | 0.480 | 0.874 (0.850 to 0.897) | -0.010 (-0.035 to +0.014) |
| Qwen2.5-VL-7B, P(yes) | 1,500 | 0.511 (0.474 to 0.543) | 0.461 | 0.848 (0.826 to 0.870) | -0.038 (-0.075 to -0.003) |
| | 1,104 | 0.516 (0.476 to 0.557) | 0.456 | 0.841 (0.815 to 0.866) | -0.021 (-0.060 to +0.021) |
| SkinGPT-R1, P(yes) | 1,500 | 0.458 (0.425 to 0.489) | 0.411 | 0.836 (0.812 to 0.859) | -0.091 (-0.131 to -0.050) |
| | 1,104 | 0.485 (0.448 to 0.522) | 0.415 | 0.828 (0.800 to 0.855) | -0.051 (-0.090 to -0.010) |

The order is the one seen in cross-validation: Sonnet, Qwen, SkinGPT-R1. On all 1,500 images both local models are
below Sonnet with intervals that exclude zero; on the 1,104 alone Qwen's interval includes zero. The models were
asked differently (one prompt per topic for Sonnet, one question per prompt for the local models), so this compares
answering pipelines.

## 6. The training clusters on the validation answers

The clusters, their directions and their names are those of the training images; the statistics below are computed
on the validation answers ([clusters_validation.csv](clusters_validation.csv),
[shortlist_validation.csv](shortlist_validation.csv)).

| Cluster | Named after | AUROC, training | AUROC, validation | Agreement above chance, training | validation | Passes on validation |
|---|---|---|---|---|---|---|
| 27 | benign vascular | 0.926 | 0.951 | 0.41 | 0.42 | yes |
| 14 | malignant epidermal | 0.814 | 0.797 | 0.42 | 0.45 | yes |
| 22 | malignant epidermal | 0.814 | 0.809 | 0.44 | 0.42 | yes |
| 4 | malignant melanocytic | 0.810 | 0.806 | 0.36 | 0.34 | yes |
| 30 | malignant melanocytic | 0.762 | 0.752 | 0.25 | 0.24 | no |
| 13 | malignant epidermal | 0.750 | 0.730 | 0.45 | 0.45 | yes |
| 10 | indeterminate epidermal | 0.742 | 0.722 | 0.38 | 0.37 | yes |
| 24 (not on the training list) | benign vascular | 0.751 | 0.741 | 0.23 | 0.27 | yes |

Six of the seven shortlisted clusters pass the same thresholds on validation. Cluster 30 (scalloped border, notches)
misses by 0.01 on the agreement threshold, on which it sat exactly on the training images. Cluster 24 (dotted
vessels, red dots, punctate haemorrhages) passes on validation only, by a similar margin from the other side. Over
all 33 clusters the AUROC for the named subtype changes by -0.003 on average, with a rank correlation of 0.88 between
the two sets, and in 29 clusters the named subtype again has the highest AUROC.

Checks specific to the clusters:

- None of the 99 pairs of questions inside a cluster correlates against the cluster's direction on validation.
- Clustering the validation answers afresh agrees with the training clusters at an adjusted Rand index of 0.66
  (1 is identical, 0 chance). The yardstick, a random 1,500 of the training images clustered the same way, gives 0.86
  on average (0.62 to 0.99 over 20 draws). Of the 99 pairs that share a training cluster, 68 share one on validation,
  where training subsamples keep 86%. The validation clustering is therefore somewhat less alike than sample size
  alone explains, although within the range of the draws.
- With the validation labels shuffled, a cluster's largest distance from 0.5 over the ten subtypes reaches 0.126 in
  5% of shuffles (0.054 on the training images), because the smallest subtype has 22 images. The threshold applies to
  the named subtype only, which is fixed beforehand.

**Rarely affirmed findings** ([rare_yes_validation.csv](rare_yes_validation.csv)). Of the 47 findings in the band, 30
are reported on at least 20 validation images; for the others no percentage is given. Of the 18 that were strongly
associated on the training images and have enough validation images, 16 are strongly associated again. The table on
the page and the file use the same columns: the finding; the subtype it points to; its frequency in that subtype
against all images; the share of images with the finding that are that subtype, against the subtype's share of the
set; the cluster it occurs with; its frequency when that cluster is present; and the share of the finding's images
on which the cluster is also present, against the cluster's share of all images.

## 7. The page

Order of the page, as asked on 2026-12-03: Overview; I Answers; an appendix to I on the three answering models (its
own tab, directly after Answers); II the model, ten subtypes; III the reference model, benign against malignant, with
naevus against melanoma inside it; IV Importance; V Clusters; Methods. Figures and tables are numbered by chapter
(Fig. A.1 and Table A.2 in the appendix).

The Overview carries the graphical abstract of the first page redrawn as a diagram of what each step is computed
from: questions and images lead to the answers; the answers lead to the ten-subtype model, to the appendix (which
ends there) and to the benign-against-malignant reference model (a second ridge fitted on the same answers, which
feeds nothing further); the ten-subtype model leads to Importance and to Clusters; a lighter dashed line from the
answers to Clusters marks that which questions group together comes from the answers alone, while which clusters are
kept and how they are named uses the diagnoses and the model's coefficients. Each box opens its chapter. The
literature panel of the first page is dropped, since this page has no such chapter.

Removed from the cluster chapter: the grid of thresholds and the table of tiers. Cross-validation scores appear in
one table under Methods and nowhere else.

Checked in headless Firefox on the installed page: all eight tabs render without a script error; every box of the
diagram and every line of the chapter list opens its tab; the eight lines of the diagram are drawn; every toggle,
slider, selector and the search field respond; a simulated pointer over the histograms, the bars, the ROC, the
interval plot and the scatter shows the tooltip; a click on a scatter point selects the cluster and opens its detail
with example images, and switches the matrix to all clusters when the point does not pass the thresholds.
Not checked: a real pointer in a windowed browser, narrow screens, and the colours against a palette validator.

## What to take from this

- The ten-subtype result holds on images the model had not seen: 0.548 against 0.524 in cross-validation.
- The benign-against-malignant AUROC is 0.879, still below the clinical target of 0.9, and the cutoff chosen on
  training delivers the 95% sensitivity it was chosen for.
- The shortlist of clusters is stable where it is clear of the thresholds, and changes at the margin (clusters 30
  and 24), which is what a hard threshold does. The names and directions hold.
- The validation set is now used. Any further choice made after looking at these numbers would need the test images
  to be confirmed.
