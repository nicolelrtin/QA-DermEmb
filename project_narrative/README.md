# Project narrative

Four pages, each kept under a versioned name. `index.html` is always a copy of the current one.

| Page | What it reports | Built by |
|---|---|---|
| [index.html](index.html) = [index_v4_isic10k_val_cases.html](index_v4_isic10k_val_cases.html) (2026-12-04) | The validation page with a new chapter VI, Case studies; case study 1 is model performance by skin tone | S19 valscore, S21 skintone and S20 valpage |
| [index_v3_isic10k_val.html](index_v3_isic10k_val.html) (2026-12-03) | The 10,000-image ISIC set: models and clusters fixed on the 7,000 training images and scored once on the 1,500 validation images, 120 questions, the ten subtypes first | S19 valscore and S20 valpage |
| [index_v2_isic10k_train.html](index_v2_isic10k_train.html) (2026-12-02) | The 7,000 training images of the same set, cross-validation scores, the earlier cluster definitions | S18 trainpage |
| [index_v1_beta1000.html](index_v1_beta1000.html) (2026-11-16, revised 2026-11-19) | The 1,000 beta images and 500 questions, in the five chapters first intended for the paper | S9 explore |

[literature.html](literature.html) is a companion page; its link "Project narrative" leads to `index.html`, the current page.

## Fourth page: the validation page with case studies (2026-12-04)

[index_v4_isic10k_val_cases.html](index_v4_isic10k_val_cases.html), also served as [index.html](index.html), is the
third page with one chapter added and is self-contained (about 2.3 MB). Run
[20261204-184223_isic10k-skintone-case-study-rev4](../outputs/qaemb/runs/20261204-184223_isic10k-skintone-case-study-rev4/report.md)
(the experiment labels of the third page, below; skintone `999fdacb1e09`, valpage `a7a1d25916d8`; revised on 2026-12-04 after Nicole's review). Report:
[reports/2026-12-03_skintone_case_study](../reports/2026-12-03_skintone_case_study/README.md).

What changed against the third page:

- **VI Case studies**, a new tab after Clusters and before Methods. It opens with an index of the case studies and
  holds one `<article class="cs">` for each; a further case study is added as another article, an entry in `CASES` and
  a render function in `qaemb/templates/val_narrative.html`, with its data under a new key of the page data in S20.
- **Case study 1, model performance by skin tone** (data from S21 skintone, post hoc on the frozen models; Sonnet's
  answers only). It opens with the question and Table 6.1, the three sets of images it uses. Section i: Table 6.2
  recorded Fitzpatrick type in the training and validation images; Fig. 6.3 validation scores by recorded type, with a
  toggle of five measures and of all or dermoscopic images, and subtype by type folded away beneath it. Section ii:
  specificity on 397 benign lesions of type IV to VI and controls from outside the set, always beside the benign
  validation images (Figs. 6.4 and 6.5 with a toggle of the kind of image; Table 6.6 by skin type and kind of image), and
  Table 6.6 a, a check on answering: yes rates by skin type and the direct question on dark skin by kind of image.
  Section iii: Table 6.7, the subtype the ten-subtype model names first, by skin type. Section iv: Fig. 6.8
  (highlighted), the questions whose answers drove the false alarms within types IV to VI, as evidence for and against
  with no running total, and Fig. 6.9 for type VI dermoscopic images and for the ten-subtype model. Section v: a short
  note on the tone estimate (Fig. 6.10, Table 6.11) and Table 6.12, Sonnet's answers to eight skin tone questions
  against the recorded type. Section vi: checks. Colour stands for the recorded skin type; no
  marker shapes are used.
- **Overview.** The diagram has a Case studies box in the fourth column under Clusters, with a line from the
  ten-subtype model and a second from the reference model, which moved beside the appendix; the legend moved under the
  first column. A sixth summary line opens the chapter.
- **Methods.** A paragraph on the case studies; the sentence on the frozen models now says that Qwen2.5-VL-7B has only
  the two models on all 120 questions.

The third page is kept unchanged as `index_v3_isic10k_val.html`.

## Third page: validation scores of the 10,000-image ISIC set (2026-12-03)

[index_v3_isic10k_val.html](index_v3_isic10k_val.html), served as index.html until 2026-12-04, is self-contained (about
2 MB). Every score on it is computed on the validation images; cross-validation scores from the training images appear
in one table under Methods and nowhere else. The test images are untouched.

| Run | Experiments | Hashes |
|---|---|---|
| [20261203-182740_isic10k-valpage-sonnet](../outputs/qaemb/runs/20261203-182740_isic10k-valpage-sonnet/report.md) (the page; scores from [20261203-182631_isic10k-validation-sonnet](../outputs/qaemb/runs/20261203-182631_isic10k-validation-sonnet/report.md)) | `D3_isic10k_train` (the 7,000 training images, on which everything is fixed), `I1_claude_max` (images shrunk only, to at most 3.6 megapixels), `Q3_lasso120_10c` (the 120 lasso-chosen questions plus the direct question), `M_topic` (one prompt per topic), `ANS_claude_sonnet` (Claude Sonnet 5.5), `G1` (whole image), `R1` (one replicate); the validation images are `D4_isic10k_val` (1,104 with no patient in training) and `D4b_isic10k_val_shared` (396 whose patient also has training images) | valscore `a1b8317b3190`, valpage `7af201a4cfec`, dxclusters `5ebdece63f3e`, qclusters `a2588d4e8a0c`, ridge `19bc6e97b79d` |

Structure of the page (order set by Nicole on 2026-12-03):

- **Overview.** Abstract, a note on what "validation" means here, the graphical abstract, and one line per chapter.
  The graphical abstract is a diagram of what each step is computed from, and each box opens its chapter and shows its
  headline validation number. Its lines: questions and images lead to the answers; the answers lead to the ten-subtype
  model, to the appendix on answering models (a side branch that ends there) and to the benign-against-malignant
  reference model (a second ridge fitted on the same answers, which feeds nothing further); the ten-subtype model leads
  to Importance and to Clusters; a lighter dashed line from the answers to Clusters says that which questions group
  together comes from the answers alone, while which clusters are kept and how they are named uses the diagnoses and
  the model's coefficients.
- **I Answers.** Figs. 1.1 to 1.3: the stated P(yes), how often each question is affirmed, the direct question.
- **Appendix to I: answering models** (its own tab). Fig. A.1 and Table A.2: Sonnet, Qwen2.5-VL-7B and SkinGPT-R1 on
  the same validation images, on all 1,500 or on the 1,104 with no patient in training, with each model's difference
  from Sonnet over the same bootstrap resamples.
- **II The model: ten subtypes.** Fig. 2.1 performance by subtype, Fig. 2.2 confusion matrix, Table 2.3 fewer questions
  and the images without a shared patient.
- **III Reference model: benign against malignant.** Fig. 3.1 ROC with the cutoff fixed on training, Table 3.2; naevus
  against melanoma is a row of that table, read from the ten-subtype model.
- **IV Importance.** Fig. 4.1 and Table 4.2: the coefficients of the ten-subtype model (fitted on training, labelled
  so), beside validation yes rates.
- **V Clusters.** Fig. 5.1 (clusters by validation AUROC for the subtype they are named after and by agreement above
  chance, with a slider per threshold and a view of the rarely affirmed findings; a point opens its cluster), Fig. 5.2
  (cluster by subtype, with the questions and example images of a selected cluster), Table 5.3 (rarely affirmed
  findings), and the checks. The grid of thresholds and the table of tiers of the second page are not carried over;
  the grid is in the report folder.
- **Methods.** What was fixed on the training images, the one table of training cross-validation beside validation,
  checks on the scoring, limits, what is not rebuilt from the first page, provenance.

To rebuild (everything upstream is cached; see [run.sh](../reports/2026-12-03_isic10k_validation/run.sh)):

```
python -m qaemb.run stage=valpage +exp=[D3_isic10k_train,I1_claude_max,Q3_lasso120_10c,M_topic,ANS_claude_sonnet,G1,R1] tag=<text> <ridge settings>
cp outputs/qaemb/valpage/<hash>/page.html project_narrative/index_v3_isic10k_val.html
cp outputs/qaemb/valpage/<hash>/page.html project_narrative/index.html
```

Stage S20 (`qaemb/stages/s20_valpage.py`) fills `qaemb/templates/val_narrative.html` with S19's page data and takes
its typography from the style block of `narrative.html`. Report:
[2026-12-03_isic10k_validation](../reports/2026-12-03_isic10k_validation/README.md).

Edits made by hand on 2026-12-03, outside any stage: the first page was copied to `index_v1_beta1000.html` before
`index.html` was replaced, and in `index_v2_isic10k_train.html` the link to the first page was changed from
`index.html` to `index_v1_beta1000.html` (`trainpage.old_page` in `conf/base.yaml` was changed to match).

## First page: the 1,000 beta images (2026-11-16)

[index_v1_beta1000.html](index_v1_beta1000.html) (until 2026-12-03 this was `index.html`) is the project told in the order we intend for the paper: what Sonnet was asked and how it
answered, what the questions measure, the classifier and how it compares with other models, the ten subtypes, and the
questions that carry the decision. It is a self-contained page of about 6.5 MB; open it in any browser. The reports in
[reports/](../reports/README.md), and above all the full [Answer Structure Explorer](../reports/2026-11-15_answer_structure/explorer.html),
are its supplement. The page links to them from its Methods tab.

The structure follows Nicole's notes of 2026-11-16 (tabs and the figures kept under each). The overview carries a
data-driven version of her graphical abstract (`graphical abstract.png` at the repository root), in which each panel opens
the chapter that develops it.

## Second page: the training images of the 10,000-image ISIC set (2026-12-02)

[index_v2_isic10k_train.html](index_v2_isic10k_train.html) reports Sonnet's answers to the 120 lasso-chosen questions on
the 7,000 training images, with the ten subtypes first. It stands beside [the first page](index_v1_beta1000.html), which is unchanged and
remains the page for the 1,000 beta images and 500 questions. It is self-contained (about 1.5 MB) and has its own stage and
template, since stage S9 needs outputs (the six classifier families, SkinGPT-R1's embeddings, the cutoffs) that do not
exist for these images.

| Run | Experiments | Hashes |
|---|---|---|
| [20261202-220456_isic10k-trainpage-sonnet](../outputs/qaemb/runs/20261202-220456_isic10k-trainpage-sonnet/report.md) | `D3_isic10k_train` (the 7,000 training images of the lab's 10,000-image ISIC set), `I1_claude_max` (images shrunk only, to at most 3.6 MP), `Q3_lasso120_10c` (the 120 questions the lasso kept for the ten subtypes on the beta images, plus the control question), `M_topic` (one prompt per topic), `ANS_claude_sonnet` (Claude Sonnet 5.5 through the Batch API), `G1` (whole image), `R1` (replicate 1). Stage `trainpage`. | trainpage `f5022fc24949`, reading dxclusters `04d7a6177742`, qclusters `a2588d4e8a0c`, ridge `19bc6e97b79d`, embed `c92d1c279545` |

Tabs: Overview (flow diagram); I Answers; II Clusters (Fig. 2.1, the clusters by how well they single out one subtype and
how far their members agree in yes and no, with a slider for each threshold and a view of the rarely affirmed questions;
Fig. 2.2, cluster by subtype, showing AUROC, summed ridge coefficient or the share of the subtype's images affirming the
cluster, with the questions and example images of a selected cluster; the grid of thresholds; the rarely affirmed
questions; the checks); III Ten subtypes; IV Importance (the ten-subtype ridge); V Benign against malignant and naevus
against melanoma, as secondary readings; VI Three answering models (Sonnet, Qwen2.5-VL-7B, SkinGPT-R1 on the same folds);
Methods. Every score is a cross-validation score on the training images. The validation images are answered but not
scored, and the page says so on its first tab.

Not rebuilt from the first page, and listed as such in the Methods tab: the six classifier families, the comparison with
SkinGPT-R1's embeddings and diagnosis, the choice of the P(malignant) cutoff, the two worked cases and the consensus
ranking, the supplement on naevus against melanoma, and the dimensions and wording of the answers.

To rebuild (everything upstream is cached, so no model is asked anything; see
[run.sh](../reports/2026-12-02_isic10k_train_clusters/run.sh) for the ridge settings that must be passed):

```
python -m qaemb.run stage=trainpage +exp=[D3_isic10k_train,I1_claude_max,Q3_lasso120_10c,M_topic,ANS_claude_sonnet,G1,R1] tag=<text> <ridge settings>
cp outputs/qaemb/trainpage/<hash>/page.html project_narrative/index_v2_isic10k_train.html
```

Stage S18 (`qaemb/stages/s18_trainpage.py`) fills `qaemb/templates/train_narrative.html`; it takes its typography from the
style block of `narrative.html`, so a change of style there carries over at the next build. Report:
[2026-12-02_isic10k_train_clusters](../reports/2026-12-02_isic10k_train_clusters/README.md).

## Run covered (first page)

| Run | Experiments | Hashes |
|---|---|---|
| [20261116-220131_s9-explore-narrative](../outputs/qaemb/runs/20261116-220131_s9-explore-narrative/report.md) | `D1_train` (all 1,000 beta images), `I1_claude_max` (images shrunk only, to at most 3.6 MP), `Q0_orig` (500 questions as written plus the control question, no negations), `M_topic` (one prompt per topic), `ANS_claude_sonnet` (Claude Sonnet 5.5 through the Batch API, effort low), `G1` (whole image), `R1` (replicate 1). Stage `explore`. | explore `81acb51f0bca` |
| [20261119-152941_s9-narrative-nm-expand2](../outputs/qaemb/runs/20261119-152941_s9-narrative-nm-expand2/report.md) (current page; first built in `20261119-151359_s9-narrative-bench`) | the same seven experiments. Stage `explore`, version 7, now also reading S13 bench `84d7b6fd7f04` directly. | explore `05542ab46676` |

The data on the page are identical to those of the explorer built in run `20261116-211352_s9-explore-cutoffs` (explore
`a887c4d68972`); we checked that the embedded payloads match apart from the run hash. Nothing was recomputed: the page
reads the same S7 importance, S10 ridge, S11 subtypes and S13 benchmark outputs as the explorer.

## Companion page: the subtypes in the literature (2026-11-25)

[literature.html](literature.html) presents the literature agent's feature profiles of the ten subtypes: every feature reported in at least two papers, the short list sent to the dermatologist, and the overlap between subtypes (matrix and Venn diagram). It is written by stage S16 (`python -m qaemb.run stage=litprofiles tag=<text>`, then `cp outputs/qaemb/litprofiles/<hash>/literature.html project_narrative/literature.html`) from its own template, `qaemb/templates/literature.html`, and is linked from the Methods tab of the narrative. Current build: run `20261125-213921_s16-litprofiles`, litprofiles `7fdf935db8ed` ([report](../reports/2026-11-25_literature_profiles/README.md)). The link was added to `narrative.html` and, by hand, to the built `index.html`; the narrative template's hash therefore changed, and the next S9 run will rebuild the explore stage.

## How it is built

Stage S9 (`qaemb/stages/s9_explore.py`, version 7) fills two templates with the same data:
`qaemb/templates/explore.html` gives `explorer.html` and `qaemb/templates/narrative.html` gives `narrative.html`. To
rebuild after an upstream change:

```
python -m qaemb.run stage=explore +exp=[D1_train,I1_claude_max,Q0_orig,M_topic,ANS_claude_sonnet,G1,R1] tag=<text>
cp outputs/qaemb/explore/<hash>/narrative.html project_narrative/index_v1_beta1000.html
```

The narrative template was assembled once from the explorer's (the chart code is shared verbatim) and is now maintained
as its own file; a change to a chart in one template is not carried to the other.

## Chapters and figure concordance

| Narrative | Content | Explorer |
|---|---|---|
| Overview | Abstract, graphical abstract, one line per chapter | Overview (flow diagram replaced) |
| I Answers | Fig. 1.1 distribution of stated P(yes); Box 1.1 the Directional Score | Fig. 1.1; Fig. 1.3 |
| II Questions | Fig. 2.1 variance per component against parallel analysis; Fig. 2.2 agglomerative (Ward) clustering with the correlation matrix and dendrogram; Fig. 2.3 the clusters and their subtype profiles | Fig. 3.1; the correlation-matrix panel of Ch. II; Fig. 3.3 |
| III Modeling, part i | Fig. 3.1 ROC; Box 3.1 controls against leakage; Fig. 3.2 out-of-fold P(malignant) by subtype | Fig. 5.1; the leakage list of Ch. V; Fig. 5.3 |
| III Modeling, part ii | Fig. 3.3 ten-subtype models over the 25 test folds (new; the SkinGPT-R1 benchmark figure); Table 3.4 the same models pooled (two tasks); Table 3.5 two, three or ten classes | (new); Tables 9.1; 9.2 and 9.3 |
| III Modeling, part iii | Table 3.6 and Fig. 3.7 the P(malignant) cutoff; Table 3.8 threshold metrics by model | Table 9.10, Fig. 9.11; Table 9.9 |
| IV Classification, part i | Figs. 4.1 to 4.3: performance by subtype, confusion matrix, nature of the errors | Figs. 7.1 to 7.3 |
| IV Classification, supplement (closed by default) | Figs. 4.4 to 4.8: naevus against melanoma | Figs. 8.1 to 8.5 |
| V Importance | Fig. 5.1 the twenty highest-ranked questions; Fig. 5.2 subtype markers (ten-subtype ridge); Fig. 5.3 ranking of all 446 clinical questions (new); Figs. 5.4 and 5.5 the two worked cases (new visual) | Figs. 6.1, 6.2; Ch. X |
| Methods | Methods, limitations and links to the supplement | Ch. XI |

Left in the explorer only: topic coherence (Ch. II), the component–covariate table (Fig. 3.2), the question and image
maps, image structure (Ch. IV), the paired-fold comparison (Fig. 5.2), questionnaire size (Fig. 5.4), the 27-question
lasso model (Fig. 6.3), the further comparison tables (9.4 onward) and the choice of P(malignant) cutoff (Table 9.10,
Fig. 9.11). Selecting a question or an image anywhere on the narrative page opens a card with its details, in place of
the explorer's maps.

## Changes beyond moving figures

- **Naevus against melanoma** now leads with the ten-subtype model (AUROC 0.910) rather than the pair model (0.901),
  following the decision that the paper reports this distinction as read from the ten-subtype model. Figs. 4.6 and 4.7
  still show the pair model, since only its per-image scores are in the S11 outputs.
- **Worked cases.** The waterfall (a running total in log-odds) is replaced by three readings of the same arithmetic:
  where the prediction starts and ends on the probability scale; the total evidence toward each side as a tug of war,
  with the net shift; and the six strongest questions on each side, each with the image's answer placed beside the average
  benign and the average malignant answer. The numbers are those of the explorer's Ch. X.
- **Question ranking.** Fig. 5.3 lists every clinical question by consensus rank, searchable and sortable, with a CSV
  download.

## Open points on the structure, for discussion

1. "Replace with agglomerative clustering": we read this as making the question clustering the figure for this chapter.
   Ward clustering, which the explorer already used, is agglomerative, so Fig. 2.2 shows it directly. If something else
   was meant (another linkage, clustering on the wording, or a dendrogram labelled by cluster theme), it can be added.
2. "6.1, 6.2 (Ridge 10 only)": we kept Fig. 6.1 as is (consensus over six families, two-class task) and Fig. 6.2 (ten-
   subtype ridge), and dropped the lasso views. If the intent is that every importance figure come from the ten-subtype
   ridge, Fig. 5.1 and the ranking need a ten-subtype importance measure computed in a stage.
3. "9.3 How many classes": the page shows Table 9.2 and 9.3 together as Table 3.4. Table 9.2 is the comparable one
   (patient-grouped folds, as everywhere else); 9.3 uses lesion-grouped folds and adds three classes.
4. The classifier in Ch. III and the cases in Ch. V are the two-class model, while Ch. IV and the paper's emphasis are
   the ten subtypes. Table 3.4 shows the ten-subtype model does at least as well on benign against malignant, so a single
   model throughout is possible. It would need the ROC, the strip plot and the cases recomputed from the ten-subtype
   model.
5. The choice of P(malignant) cutoff (explorer Table 9.10, Fig. 9.11) is not in the notes. Table 3.5's "95%
   sensitivity" setting reads the cutoff on the test fold itself, which is slightly optimistic (its P ≥ 0.5 setting is
   fixed in advance and is fine). For the paper the cutoff chosen in the training split is the honest figure; we suggest
   bringing Table 9.10 into Ch. III.
6. The title, "Questions as a Representation", is a working title.

## Revision of 2026-11-19

- **Benchmark figure (Fig. 3.3).** The figure of the SkinGPT-R1 report
  ([benchmarks.png](../reports/2026-11-16_skingpt_benchmark/benchmarks.png)) redrawn on the page, beside the table of
  the same models: AUROC for benign against malignant on all and on dermoscopic images, and balanced accuracy over the
  ten subtypes, mean ± SD over the 25 outer test folds. It differs from the report's figure in one respect: every model
  here is the **ten-subtype** model of Table 3.4, read as benign against malignant, whereas the report's left two panels
  used models trained on the two classes. So the question model reads 0.843 here and 0.839 in the report. S9 computes
  these fold scores from S13's out-of-fold predictions (`bench_payload`, payload key `bench`, `bench_folds.csv`). S13
  stores no fold index, so the folds are rebuilt with S10's splitter. The rebuilt balanced accuracies equal S13's stored
  fold metrics exactly, and the pooled AUROCs equal S11's model comparison, which confirms both the folds and the model
  numbers.
- **Key models.** Fig. 3.3 and Tables 3.4, 3.5 and 3.8 show by default only the ridge on the 446 question answers,
  SkinGPT-R1's prespecified last layer (layer 28, image tokens) and its vision encoder, each with ridge, SkinGPT-R1's
  zero-shot diagnosis, and the direct question. A button at the top right of each figure (outside the table, so a
  screenshot of the table can leave it out) shows the rest: layers 21 and 14, the last-token embedding, the diagnosis
  readout and, in Table 3.8, the lasso models. The same button adds naevus against melanoma as a task: a fourth panel in
  Fig. 3.3 (fold scores in `bench_folds.csv`, column `auroc_nm`, checked against S11), its table in Tables 3.4 and 3.5,
  and its option in Table 3.8. Bold best values are recomputed over the rows shown.
- **Sub-navigation.** A second row under the tab bar lists the open chapter's sections, figures, tables and supplements;
  it marks the one in view.
- **Naevus against melanoma** is no longer shown by default in Ch. III; it appears only in the expanded view (above). In Ch. IV it is a closed
  supplement rather than part ii, and the overview no longer quotes it. This follows the decision that it was a
  differentiation check for the dermatologist, not a result of the paper. The figures themselves are unchanged.
- Ch. III renumbered: Fig. 3.3 is new, and the old Tables 3.3 to 3.7 are now 3.4 to 3.8.
