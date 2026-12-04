# Clusters of questions that distinguish the ten subtypes, on the 7,000 training images (2026-12-02)

## Purpose

The cluster analysis of 2026-11-19 was done on the 1,000 beta images and 500 questions, and it selected clusters by how
often their questions are affirmed and by whether their correlation survives inside a subtype. Nicole asked for it to be
redone on the larger training set, with filters that shorten the list to the clusters that tell diagnoses apart, and for a
new page that reports the training-set results throughout. This report covers that work: stage S15 with its tier lines
restated as shares of the images, a new stage S17 that scores every cluster against the ten subtypes, and a new stage S18
that builds the page.

The page: [project_narrative/index_v2_isic10k_train.html](../../project_narrative/index_v2_isic10k_train.html). It stands
beside the first page ([index.html](../../project_narrative/index.html)), which is unchanged.

Only the training images were read. The validation images of the same set are answered but, by decision of the project,
are scored once after the models are fixed; no validation or test number appears here or on the page.

## Runs

All three runs use the same seven experiments. In words: the training split of the laboratory's 10,000-image ISIC set,
7,000 images, one per lesion, in ten subtypes (`D3_isic10k_train`); whole images shrunk only if larger than 3.6 megapixels
(`I1_claude_max`); the 120 questions that a lasso kept for the ten-subtype model on the 1,000 beta images, plus the direct
question "Is this a malignant lesion?" in a prompt of its own (`Q3_lasso120_10c`); one prompt per topic (`M_topic`);
answered by Claude Sonnet 5.5 through the API, which states P(yes) and a confidence for each question
(`ANS_claude_sonnet`); the whole image, not patches (`G1`); first replicate (`R1`).

| Run | Stage | Output | What it did |
|---|---|---|---|
| [20261202-214413_isic10k-qclusters-sonnet](../../outputs/qaemb/runs/20261202-214413_isic10k-qclusters-sonnet/report.md) | S15 qclusters, version 5 | qclusters `a2588d4e8a0c` | Clustered the 120 questions on the 7,000 images; tier lines as shares ([s15_summary.md](s15_summary.md)) |
| [20261202-220433_isic10k-dxclusters-sonnet](../../outputs/qaemb/runs/20261202-220433_isic10k-dxclusters-sonnet/report.md) | S17 dxclusters, version 1 (new) | dxclusters `04d7a6177742` | Scored each cluster against the ten subtypes, built the shortened list and the list of rarely affirmed questions ([s17_summary.md](s17_summary.md)) |
| [20261202-220456_isic10k-trainpage-sonnet](../../outputs/qaemb/runs/20261202-220456_isic10k-trainpage-sonnet/report.md) | S18 trainpage, version 1 (new) | trainpage `f5022fc24949` | Built the page ([s18_summary.md](s18_summary.md)) |

They read existing outputs and requested no answer from any model: the answers of run
`20261125-110702_isic10k-train-sonnet` (answer `d7e590460fa2`, embed `c92d1c279545`) and the ridge of run
`20261129-225229_isic10k-ridge-sonnet-dir` (ridge `19bc6e97b79d`). The comparison of answering models on the page also
reads three earlier ridge outputs on the same images and folds: Sonnet's P(yes) without its confidence (run
`20261130-011454_isic10k-ridge-sonnet-pyes`, ridge `1d243a0790dd`), Qwen2.5-VL-7B (`ANS_qwen7b`, asked one question per
prompt, `M_stateless`; run `20261123-015041_isic10k-ridge-qwen-pyes`, ridge `c5245eb1e07a`) and SkinGPT-R1, a dermatology
fine-tune of Qwen2.5-VL-7B (`ANS_skingpt_r1`, also one question per prompt; run
`20261130-005121_isic10k-ridge-skingpt-pyes`, ridge `6b4c40df7d09`). [run.sh](run.sh) repeats the three runs.

## What was computed

**Clustering (S15).** As before: Spearman's ρ between questions across images on the stated P(yes), complete linkage on
1 − |ρ|, main cut at |ρ| = 0.6. Two questions that move in opposite directions share a cluster, and the member that
moves against the cluster's central question is marked as reversed. The tier lines were counts on 1,000 images (20 and
10). They are now shares of the images, 2% and 1%, which are the same counts on 1,000 images and 140 and 70 on 7,000. We
chose shares over fixed counts because the question behind the tiers is whether a question is affirmed often enough to
matter in practice, and that is a matter of proportion; a fixed count of 20 would be 0.3% of this set.

**Per cluster (S17).** A cluster's score for an image is the mean of its members' standardised P(yes), with reversed
members turned. From it:

1. *One-versus-rest AUROC for each subtype.* 0.5 means the score does not separate the subtype from the other nine; above
   0.5 the cluster is higher in the subtype, below 0.5 lower. We keep the direction and rank by distance from 0.5. The
   best subtype is the one furthest from 0.5, and the gap to the second subtype says how exclusively the cluster belongs
   to one subtype.
2. *Ridge weight.* The standardised coefficients of the ten-subtype ridge on the Directional Score, summed over the
   cluster's members per subtype (reversed members turned), and the total of the absolute sums over the ten subtypes.
   Ridge divides its weight among correlated questions, so the sum is the fair measure of a cluster. The coefficients are
   those of the model fitted on all 7,000 training images (λ = 33); S10 does not keep the coefficients of its
   cross-validation fits. For scale, a single question has a median total of 1.09.
3. *Yes rates and agreement in plain yes and no.* The share of images on which each member is answered "yes"
   (P(yes) ≥ 0.5). The overlap: of the images where one member is affirmed, the share where another member is affirmed
   too (for a reversed member, the share where it is not), averaged over the ordered pairs whose first member is affirmed
   on at least 1% of the images. Beside it, the value unrelated questions would give, and φ, the correlation of the two
   yes/no columns. Clusters in which no member reaches 1% of the images are set aside: their agreement can only lie in
   how firmly the model says "no".
4. *Rarely affirmed questions.* Questions and clusters answered "yes" on at least 30 images but on fewer than 5% (at most
   349 of 7,000). For each: the often-affirmed cluster or question that holds most of its "yes" images beyond that
   partner's own share of the images, and the subtype make-up of its "yes" images against the subtypes' shares of all
   images.

**The shortened list.** A cluster is on it when the best subtype's AUROC is at least 0.15 from 0.5, at least two members
are each affirmed on 2% of the images or more, the overlap is at least 0.5, and the summed ridge weight is at least 1.5.
These lines are a starting point, set in `conf/base.yaml` under `dxclusters`, and the page has a slider for each. Whether
a correlation survives inside a subtype is no longer a criterion, since the aim is now clusters that separate diagnoses.

## Results

**There are 33 clusters, holding 92 of the 120 questions; 28 questions join no cluster.** The first analysis found 92
clusters, but among 500 questions. With 120 questions that a lasso has already thinned, far fewer can be expected: the
lasso tends to keep one or two questions from each correlated group. Six clusters are set aside because none of their
questions is affirmed on 70 images. In 20 clusters at least two members reach that line. By the tiers of S15, 11 clusters
are in tier 1, 16 in tier 2 and 6 in tier 3, and 25 join questions from separate prompts.

**Seven clusters pass all four lines at the default setting** ([shortlist.csv](shortlist.csv), every member question in
full):

| Cluster | Questions | Best subtype | AUROC | Overlap (expected if unrelated) | Summed ridge weight |
|---|---|---|---|---|---|
| 27 | resembles a vascular lesion; looks like a vascular neoplasm; redder than the surrounding skin | benign vascular, higher | 0.926 | 0.63 (0.22) | 2.85 |
| 14 | rough surface; whitish scales; prominent hyperkeratosis; thick keratin layer | benign melanocytic, lower | 0.122 | 0.57 (0.15) | 1.97 |
| 13 | citrine skin; yellow or yellow-white structureless area | benign melanocytic, lower | 0.136 | 0.52 (0.07) | 2.00 |
| 22 | plaque; white scales on an inflamed plaque; well-demarcated scaly erythematous plaques; pink-red keratinising lesion; erythematous plaque or patch | benign melanocytic, lower | 0.142 | 0.56 (0.12) | 2.30 |
| 10 | chronic sun damage around the lesion; visible demographic cues such as age-related skin changes; heterogeneous pigmentation of the normal skin | benign melanocytic, lower | 0.182 | 0.71 (0.33) | 3.28 |
| 4 | 3 or more on the revised 7-point checklist; describable by asymmetry, irregular border or multiple colours; high colour variance | malignant melanocytic, higher | 0.810 | 0.64 (0.28) | 2.22 |
| 30 | scalloped border; notches or indentations in the border | malignant melanocytic, higher | 0.762 | 0.52 (0.27) | 1.55 |

Cluster numbers follow the clustering tree at |ρ| = 0.6 and have no other meaning.

Four of the seven have their largest distance from 0.5 on the low side of benign melanocytic lesions. These are features
of keratinising and sun-damaged lesions (their highest AUROC is 0.74 to 0.81, in malignant epidermal or indeterminate
epidermal lesions), and the clearest thing the score says is that naevi lack them. A reader who wants the subtype in which
a cluster is present, not the one in which it is most clearly absent, should read the columns `highest_subtype` and
`highest_auroc` of [clusters.csv](clusters.csv), or the matrix on the page. Whether the list should rank by presence only
is a decision we leave open (below).

**How the list depends on the lines** ([survivors_grid.csv](survivors_grid.csv), 324 settings): between 1 and 15 clusters
survive, 6 at the median. Moving one line with the others at their default: the cut on |ρ| at 0.5, 0.6, 0.7 gives 5, 7, 8
clusters; the AUROC distance at 0.10, 0.15, 0.20, 0.25 gives 7 each time; the yes rate at 1%, 2%, 5% gives 7, 7, 5; the
overlap at 0.3, 0.5, 0.7 gives 11, 7, 1; the ridge weight at 0, 1.5, 2 gives 9, 7, 5. So the AUROC line does not bind at
these values, because almost every cluster separates some subtype by more than 0.15 (the questions were chosen for that),
and the overlap line decides the list. Most clusters join one often-affirmed question to others that are almost never
affirmed.

**Rarely affirmed questions** ([rare_yes.csv](rare_yes.csv)): 35 questions and 12 clusters fall in the band. We call an
association strong when at least 60% of the "yes" images lie inside the partner's and that is at least 40 percentage
points above the partner's own share of all images, or when one subtype holds at least 40% of the "yes" images and at
least three times its share of all images. Thirty of the 47 are strong by one or both rules (25 by partner, 15 by
subtype, 10 by both). Examples:

- "Does the lesion look like a vascular neoplasm (uniform red to purple colour)?" is affirmed on 330 images; 92% of them
  are images on which the other members of the vascular cluster are affirmed, and 84% are benign vascular lesions, which
  are 6.1% of the set.
- "Is a grey-white structureless zone present in the lesion?": 118 images, 91% inside the 7-point-checklist cluster, 58%
  melanoma (15.1% of the set).
- "Is prominent hyperkeratosis present?": 233 images, 94% inside its own cluster's other members, 55% malignant
  epidermal.
- "Are regression structures present?": 334 images, 80% inside the 7-point-checklist cluster, 49% melanoma.
- "Are angulated lines present?": 94 images, 69% inside the same cluster, 48% melanoma.
- "Does the lesion appear as a pigmented nodule?": 52 images, 54% benign vascular.

These are the named structures that the model reports on few images but in the right company. They are a list to review
one by one, not a set chosen by a threshold.

**The classifier on these images (on the page, from the existing ridge run).** Ridge on the 120 answers names the correct
one of ten subtypes with a cross-validated balanced accuracy of 0.524 (standard deviation over the 25 folds 0.018; chance
0.10) and a macro-F1 of 0.489; the true subtype is among the first three choices in 84% of images. Benign against
malignant: AUROC 0.873, against 0.818 for asking Sonnet directly. Naevus against melanoma, read from the ten-subtype
model: 0.915. Per subtype in [tenclass_per_subtype.csv](tenclass_per_subtype.csv).

**Three answering models on the same images, questions and folds** ([answerers_compared.csv](answerers_compared.csv)):

| Answering model | How asked | Score used | Balanced accuracy, ten subtypes | Macro-F1 | AUROC, benign against malignant | AUROC of its direct question |
|---|---|---|---|---|---|---|
| Claude Sonnet 5.5 | one prompt per topic | Directional Score | 0.524 ± 0.018 | 0.489 | 0.873 | 0.818 |
| Claude Sonnet 5.5 | one prompt per topic | P(yes) | 0.518 ± 0.019 | 0.484 | 0.871 | 0.818 |
| Qwen2.5-VL-7B | one question per prompt | P(yes) | 0.482 ± 0.014 | 0.446 | 0.845 | 0.540 |
| SkinGPT-R1 | one question per prompt | P(yes) | 0.451 ± 0.017 | 0.412 | 0.834 | 0.607 |

These are cross-validation scores on the training images; the validation images are answered by all three models and
not yet scored. Qwen's answers score higher than Sonnet's in 1 of the 25 folds and SkinGPT-R1's in none. Using Sonnet's
P(yes) without its confidence changes little, so the difference is not a matter of the score. The models were not asked
in the same way (one prompt per topic against one question per prompt), so the table compares answering pipelines.

## Checks that the analysis did what it should

These are checks on the method, separate from the results.

- The clusters S17 computes at |ρ| = 0.6 are identical to S15's, member for member and direction for direction.
- After the reversed members are turned, no pair inside any cluster keeps a negative correlation, at any of the five cuts
  (0.4 to 0.8).
- With each question's answers shuffled across images, the largest |ρ| between two questions is 0.05, far below the cut.
- Two disjoint halves of the images give clusterings that agree with an adjusted Rand index of 0.79 on average (0.60 to
  0.99 over 50 splits; 1 is identical, 0 is chance).
- 18% of the question pairs at ρ ≥ 0.6 were asked in the same prompt, against 4% of all pairs. Sharing a prompt raises
  agreement, so each cluster's share of same-prompt pairs is in [clusters.csv](clusters.csv).
- With the subtype labels shuffled across images (200 times) the AUROCs average 0.500 and lie 0.011 from 0.5 on average;
  a cluster's best subtype reaches 0.054 from 0.5 in 5% of shuffles. The largest value in any cell, 0.115, occurs in the
  smallest subtype (105 images). The line of 0.15 is beyond all of these.
- Our AUROC routine agrees with scikit-learn's to within 2 × 10⁻¹⁶.
- All 120 questions have ridge coefficients, and each question's ten coefficients sum to zero (to within 2 × 10⁻¹³), as
  they should for a multinomial model.
- Across 50 splits of the images into disjoint halves, the median cluster names the same best subtype in both halves in
  every split.
- S17 stops if the manifest holds any split other than "train"; it read "train" only.
- The page holds what the stages computed: 33 clusters, 28 single questions and 47 rarely affirmed items on the page and
  in the CSV files; no template placeholder left unfilled. We opened the page in headless Firefox, displayed every tab,
  pressed every toggle and moved every slider to both ends: no script error, 0 clusters with every line at its maximum, 7
  at the default, and 4, 5, 7, 8, 6 at the cuts 0.4 to 0.8.

## What limits these results

- The AUROC and ridge lines select clusters by the diagnosis on the same 7,000 images on which those quantities were
  computed, and the 120 questions were themselves chosen by a lasso for the ten subtypes on the beta images, which are
  part of this training split. The shortened list is a proposal to be confirmed on the validation images.
- The ridge coefficients come from the fit on all training images, not from the cross-validation fits.
- A high overlap can be arithmetic. The pair "sharply demarcated border" and its reversed partner "border impossible to
  delineate" overlaps at 0.99, but 0.78 would be expected of unrelated questions, because "not impossible to delineate"
  holds on most images. The expected value and φ are given beside every overlap for this reason.
- One replicate of the answers, and questions of one topic share a prompt.
- The 7,000 images are unbalanced over the subtypes (105 to 1,056 images), unlike the beta set.

## Chapters of the first page that the new page does not rebuild

The six classifier families, the comparison with SkinGPT-R1's image embeddings and its own diagnosis, the choice of the
P(malignant) cutoff, the two worked cases with the consensus ranking of questions, the supplement on naevus against
melanoma, and the dimensions and wording of the answers. The stages behind them (S6, S7, S11 to S14) were not run on these
images. The new page says so in its Methods tab, and its chapter on question importance reads the ten-subtype ridge alone.

## For Nicole to decide

1. Whether the default lines are the right ones, in particular the overlap of 0.5, which decides the list.
2. Whether a cluster's best subtype should be the one furthest from 0.5 in either direction (as now) or only the one in
   which the cluster is present. With the present rule four of seven clusters are listed as "lower in benign melanocytic".
3. Whether overlap should be replaced by its excess over the expected value, or by φ, as the selection criterion.
4. S15's change of version and of its tier settings gives the beta set a new qclusters hash. The earlier outputs are
   untouched, but the next run of S9 on the beta set will recompute S15 (about five minutes) and report tiers at 2% and
   1%, which on 1,000 images are the same 20 and 10 images.

## Files

- [shortlist.csv](shortlist.csv), [clusters.csv](clusters.csv), [cluster_members.csv](cluster_members.csv),
  [single_questions.csv](single_questions.csv), [clusters_all_cuts.csv](clusters_all_cuts.csv),
  [survivors_grid.csv](survivors_grid.csv), [rare_yes.csv](rare_yes.csv), [checks.json](checks.json): copies from
  `outputs/qaemb/dxclusters/04d7a6177742/`.
- [answerers_compared.csv](answerers_compared.csv), [tenclass_per_subtype.csv](tenclass_per_subtype.csv),
  [tenclass_confusion.csv](tenclass_confusion.csv): copies from `outputs/qaemb/trainpage/f5022fc24949/`.
- [s15_summary.md](s15_summary.md), [s17_summary.md](s17_summary.md), [s18_summary.md](s18_summary.md): the stages' own
  summaries.
- Code: `qaemb/stages/s15_qclusters.py` (version 5), `qaemb/stages/s17_dxclusters.py` with `qaemb/models/dxclusters.py`,
  `qaemb/stages/s18_trainpage.py` with `qaemb/models/trainpage.py`, and the template
  `qaemb/templates/train_narrative.html`.
