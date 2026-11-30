# Question clusters on |ρ|, sorted into tiers by how often the questions are answered "yes" (2026-11-19)

**Question.** Stage S15 groups questions that Sonnet answers alike across the 1,000 beta images. Two things in the
previous version (revision 3, qclusters `176ee3eb2ce1`) made the clusters harder to read than they need be. First, the
clustering only joined questions that rise and fall together; a pair such as "Does the lesion have a hazy border?" and
"Does the lesion have a sharply demarcated border?", which move in opposite directions, was pushed as far apart as the
method allows, although an inverse relationship is just as informative. Second, most questions are almost never
answered "yes" (the median question on 8 of the 1,000 images), and a cluster made of such questions can only agree in
how firmly the model says "no". We wanted to keep those clusters but set them apart, and look more closely at the ones
whose questions are actually affirmed.

## Runs covered

| Run | Experiments (meaning) | Stage hashes |
|---|---|---|
| [20261119-174234_s15-qclusters-abs-tiers](../../outputs/qaemb/runs/20261119-174234_s15-qclusters-abs-tiers/report.md) | `D1_train` (all 1,000 beta images), `I1_claude_max` (images shrunk only, to at most 3.6 MP), `Q0_orig` (500 questions as written plus the control question, no negations), `M_topic` (one prompt per topic), `ANS_claude_sonnet` (Claude Sonnet 5.5 through the Batch API, effort low), `G1` (whole image), `R1` (replicate 1). Stage `qclusters` (S15), revision 4. | embed `6cd6f95ebcbd`, qclusters `abd776e7f0dc` |
| [20261119-174923_s9-narrative-qcl-tiers](../../outputs/qaemb/runs/20261119-174923_s9-narrative-qcl-tiers/report.md) and [20261119-175313_s9-narrative-qcl-tiers2](../../outputs/qaemb/runs/20261119-175313_s9-narrative-qcl-tiers2/report.md) | Same experiments. Stage `explore` (S9): chapter II of the narrative page rebuilt on the new clusters; the second run only corrects the wording of the tier 2 definition. | explore `82c6ed75873f`, then `f244a78f428b` |

No answers were re-collected; everything below re-analyses the existing Sonnet answers (embed `6cd6f95ebcbd`).

**What changed before the run.** In `qaemb/models/qclusters.py` and `qaemb/stages/s15_qclusters.py` (VERSION 4;
settings `qclusters.absolute` and `qclusters.tier_yes` in `conf/base.yaml`):

1. The distance used for clustering is 1 − |ρ| instead of 1 − ρ. Complete linkage cut at |ρ| = 0.6 therefore gives
   clusters in which every pair of questions correlates at least 0.6 in size, in either direction.
2. Within each cluster, every question's direction is taken relative to the cluster's central question (the one with
   the largest summed |ρ| to the others). Questions that move against it are marked "opposite", and every statistic of
   the cluster (mean and minimum ρ, the within-subtype and strict controls, the graded-"no" check, the cluster's mean
   score and its AUROC, the distances on the cluster map) is computed with those questions reversed.
3. Each cluster gets a tier from the number of images on which each of its questions is answered "yes" (P(yes) ≥ 0.5):
   tier 1 if every question is affirmed on at least 20 images; tier 3 if every question is affirmed on fewer than 10;
   tier 2 otherwise. The 20-image line is the one the stage already used for its yes/no comparison.

## Checks that the analysis did what it should

- **No contradictions of direction inside any cluster.** Once each cluster's opposite questions are reversed, every pair
  inside every cluster has a positive correlation (0 of the pairs disagree). Had the |ρ| clustering joined questions
  whose signs are inconsistent (A with B, A against C, but B with C), this count would be above zero.
- **The expected pairs now share a cluster.** "Hazy border", "border low in contrast" and "border impossible to
  delineate" sit in one tier 1 cluster with "sharply demarcated border", "lesion colour distinct from the surrounding
  skin" and "lesion clearly separable from the background", the last three marked opposite. Likewise "Is hair present?"
  with "Is the lesion unobstructed by hair?" (opposite), and "Is the image a crop from a total-body photograph?" with
  "Is the image dermoscopic?" (opposite).
- **The clustering is about as stable as before.** Agreement between the clusterings of two disjoint halves of the
  images (adjusted Rand index, 50 splits) is 0.72 on the judgement, as in revision 3.
- **Chance level unchanged.** After shuffling each question's answers across images the largest |ρ| between any two
  questions is 0.19, far below the 0.6 cut.

## Results

Judgement (P(yes)), |ρ| ≥ 0.6:

| Tier | Clusters | Questions | Clusters joining separate prompts | Clusters with opposite questions | Holding under every check, over the grid of criteria |
|---|---|---|---|---|---|
| 1: every question "yes" on ≥ 20 images | 19 | 69 | 16 | 6 | 11 to 16 |
| 2: the rest | 47 | 249 | 32 | 2 | 6 to 29 |
| 3: every question "yes" on < 10 images | 26 | 103 | 4 | 0 | 0 to 4 |
| All | 92 | 421 of 500 | 52 | 8 | 17 to 49 |

"Holding under every check" means questions from at least two prompts, stable across bootstrap resamples, and still
correlated after removing subtype, image type and the image's mean stated confidence; the range is over the grid of
thresholds in the stage settings. Revision 3 had 94 clusters on signed ρ; 869 strongly negative pairs (ρ ≤ −0.6, against 6,635 at ρ ≥ 0.6) could
not be clustered then and now can.

**Tier 3 is almost entirely questions asked in one prompt.** Only 4 of its 26 clusters join questions from different
topics. Its questions are rarely affirmed, and their agreement lies in graded "no" answers given within one request,
which is where the shared-prompt effect is strongest. These clusters are kept in the output but set aside on the page.

**Tier 1 is dominated by global and photographic properties of the image, not by named dermoscopic structures.** Its
largest clusters are colour variegation and the 7-point checklist (9 questions from 4 topics), how much of the frame the
lesion fills (7), border definition (6, three of them opposite), hair (5), location on the face (4), border
irregularity and asymmetry (4), skin texture, lesion diameter, heavy pigmentation, frames and watermarks, and
polarised lighting. These are the features a model can see in nearly every image, so they are affirmed often.

**Tier 2 holds most of the named dermoscopic structures.** Vessels (telangiectatic around an ulcer, 16 questions;
randomly distributed, 12; on a milky-red background, 11; loop vessels, 8), scales (12), nodules and firm pink papules
(9 and 15), blue-grey dots and globules (9), ulceration (8) and the reticular global pattern (16). In each, a few
questions are affirmed often and the rest almost never: 117 of the 249 tier 2 questions are answered "yes" on fewer than
10 images, and join their cluster through graded "no" answers that rise and fall with the more often affirmed ones.

**Even in tier 1, the agreement is more in degree than in verdict.** Where both questions of a pair are affirmed often
enough to compare plain yes/no answers, the mean yes/no agreement (φ, the correlation of the two yes/no columns) inside
tier 1 clusters is a median 0.47, against a median 0.77 for the correlation of the full graded answers. Across all 5,706
strong pairs from separate prompts, 94% keep |ρ| ≥ 0.6 when only the gradation among "no" answers is kept, and under 1%
when only the yes/no split is kept.

**Few clusters separate benign from malignant on their own.** The AUROC of a cluster's mean score for malignant against
benign, folded so that 0.5 is no separation in either direction, has a median of 0.56 in tier 1 and 0.59 in tier 2.
This agrees with FINDINGS 23: the diagnostic signal is spread across many questions within clusters.

## What this does and does not show

The tiers separate clusters by how often their questions are affirmed; they do not make any cluster more valid. A tier
1 cluster can still reflect the model's overall impression of an image, and the photographic clusters (frame, hair,
lighting, watermarks) describe how the pictures were taken rather than the lesions. This is one replicate of Sonnet's
topic-mode answers; whether the within-prompt agreement is the prompt or the image still needs the one-question-per-
prompt subset (PROJECT.md, Plan item D).

## Where to look

- Chapter II of the narrative page (`outputs/qaemb/explore/<latest>/narrative.html`): a selector for tiers 1 and 2
  (default), tier 1, all tiers or tier 3; Fig. 2.1, the correlation matrix of the questions in the selected tiers, with
  signed ρ, outlines coloured by tier and each question's "yes" count on hover; Fig. 2.2 (new), one row per cluster
  showing how often each of its questions is affirmed; Fig. 2.3, the cluster map coloured by tier.
- [s15_summary.md](s15_summary.md): the stage summary, including the tier counts at |ρ| = 0.5 and 0.7.
- [clusters_judgement.csv](clusters_judgement.csv) and [cluster_members_judgement.csv](cluster_members_judgement.csv):
  every cluster with its tier and checks, and every member with its direction and "yes" count.
