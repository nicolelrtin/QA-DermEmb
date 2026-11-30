# The six classifier families with folds grouped by patient (2026-11-20)

**Question.** Stage S6 compares the six classifier families (lasso, ridge, elastic net, random forest, gradient-boosted
trees, one-hidden-layer MLP) on all tasks. Until now it grouped its folds by `lesion_id`, which in the beta set is
unique per image and so grouped nothing (FINDINGS 22). S10 already grouped the main ridge model by patient on
2026-11-15 (FINDINGS 23). Here S6 is brought onto the same grouping, so that every model comparison in the project uses
one fold design, before the classifiers are refitted on MILK10k.

## Runs covered

| Run | Experiments (meaning) | Stage hashes |
|---|---|---|
| [20261120-165752_s6-patient-groups](../../outputs/qaemb/runs/20261120-165752_s6-patient-groups/report.md) | `D1_train` (all 1,000 beta images), `I1_claude_max` (images shrunk only, to at most 3.6 MP), `Q0_orig` (500 questions as written plus the control question, no negations), `M_topic` (one prompt per topic), `ANS_claude_sonnet` (Claude Sonnet 5.5 through the Batch API, effort low), `G1` (whole image), `R1` (replicate 1). Stage `classify` (S6), version 4. | embed `6cd6f95ebcbd`, classify `09caf66ce2c7` |
| Compared with: [20261111-174157_s6-sonnet1000](../../outputs/qaemb/runs/20261111-174157_s6-sonnet1000/report.md) | Same experiments, S6 version 3 (folds grouped by lesion). | classify `670746415c57` |

No answers were re-collected and nothing was spent on the API; the run re-analyses the existing Sonnet answers.

**What changed before the run.** The grouping rule of S10 (ISIC `patient_id` where recorded, else `lesion_id`;
pictures whose difference hash is within 12 of 256 bits merged into one group) moved to `qaemb/models/groups.py`, and
S6 and S8 now use it (`classify.group_by: patient`, `classify.dup_hamming: 12` in `conf/base.yaml`). S6 writes the
groups to `groups.csv`. On the beta set this gives 943 groups for 1,000 images, identical image by image to S10's. The
penalty grids were left as they were, so that the comparison shows the effect of the grouping alone; adopting S8's
finer ridge grid (Plan item A) is still to be done.

## Results

Main score per task, Directional Score, mean over the 25 outer folds (5 repeats × 5 folds).

| Task (score) | Model | Grouped by lesion | Grouped by patient | Change |
|---|---|---|---|---|
| Benign against malignant (AUROC) | ridge | 0.839 | 0.840 ± 0.034 | 0.000 |
| | elastic net | 0.838 | 0.835 | −0.002 |
| | MLP | 0.834 | 0.837 | +0.003 |
| | lasso | 0.833 | 0.830 | −0.003 |
| | random forest | 0.823 | 0.824 | +0.001 |
| | gradient-boosted trees | 0.811 | 0.814 | +0.003 |
| Benign / indeterminate / malignant (balanced accuracy) | random forest | 0.584 | 0.586 | +0.002 |
| | MLP | 0.566 | 0.566 | 0.000 |
| | ridge | 0.562 | 0.554 | −0.008 |
| Ten subtypes (balanced accuracy) | ridge | 0.487 | 0.479 ± 0.034 | −0.009 |
| | MLP | 0.499 | 0.479 ± 0.038 | −0.020 |
| | elastic net | 0.482 | 0.471 | −0.011 |
| | lasso | 0.472 | 0.461 | −0.011 |
| | random forest | 0.466 | 0.456 | −0.011 |
| | gradient-boosted trees | 0.464 | 0.453 | −0.010 |

Over all 54 combinations of task, answer score and model, the change averages −0.005 (−0.020 to +0.003).

In words:

1. Benign against malignant does not move: every family stays within 0.003 of its earlier score, far inside the
   fold-to-fold spread of about 0.03. Ridge remains the best family (AUROC 0.840).
2. The ten-subtype task loses about 0.01 in every family, as S10 found for ridge (FINDINGS 23). With 43 groups holding
   more than one image, a patient's other lesion no longer sits in the training folds; some subtype information was
   evidently coming from the patient rather than the lesion.
3. The MLP loses most (0.020), so its small lead over ridge on the ten subtypes (0.499 against 0.487) is gone: both now
   score 0.479. This supports keeping ridge as the main model, which was chosen partly because the two were level.

**Validity checks.** The groups are identical to S10's for every image. The control question, scored on the new
folds as the zero-shot benchmark, gives a fold mean AUROC of 0.786, the same as before (pooled over all images 0.786 in
both runs), as expected for a score that is not fitted.

## Files

Run directory `outputs/qaemb/classify/09caf66ce2c7/`: `groups.csv` (new), `metrics_summary.csv`, `metrics_folds.csv`,
`importance.csv`, `benchmark_summary.csv`, figures and `summary.md`.
