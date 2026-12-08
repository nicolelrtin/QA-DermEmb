# Answering the 10,000-image ISIC set and fitting the first models on its training images (2026-11-22 to 2026-11-30)

Written 2026-12-03 from the run reports and the experiments log, after the fact. No run was repeated and no request
was sent to any model to write it.

## What this batch was

Between 2026-11-22 and 2026-11-30 we had three models answer the laboratory's 10,000-image ISIC set: first its 7,000
training images, then its 1,500 validation images in two parts (1,104 images whose patient has no image among the
training images, and 396 whose patient does). Claude Sonnet 5.5 answered through the Anthropic API, with the 120
questions and the direct question "Is this a malignant lesion?" grouped into one prompt per topic, 34 prompts per
image. Two models on our own GPU, Qwen2.5-VL-7B and SkinGPT-R1, answered the same 121 items one question per prompt.
On the training answers we then fitted ridge logistic regressions for each model, and one lasso for Sonnet, and
scored them by cross-validation within the training images. The validation images were only answered in this batch;
they were scored later (see [../2026-12-03_isic10k_validation/](../2026-12-03_isic10k_validation/README.md)). The
test split was not answered by any model.

## Runs

The experiment labels, in words (from `conf/exp/glossary.yaml`):

- `D3_isic10k_train`: the training split of the laboratory's 10,000-image ISIC set, 7,000 images, one per lesion, in
  ten subtypes of unequal size. The 1,000 beta images are part of it.
- `D4_isic10k_val`: the validation split of that set without the images whose patient also has training images,
  1,104 images.
- `D4b_isic10k_val_shared`: the 396 validation images whose patient also has other lesions among the training
  images. With the 1,104 they make the 1,500 validation images.
- `D1_train`: the earlier 1,000 beta images (100 per subtype), split grouped by lesion.
- `Q3_lasso120_10c`: the 120 questions that a lasso kept for the ten-subtype model on the 1,000 beta images, plus the
  direct question in a prompt of its own. The direct question is a benchmark and never a feature.
- `M_topic`: one prompt per topic, listing that topic's questions. `M_stateless`: one question per prompt.
- `ANS_claude_sonnet`: Claude Sonnet 5.5 through the API; it states P(yes) and a confidence for each question.
- `ANS_qwen7b`: Qwen2.5-VL-7B-Instruct on our GPU; P(yes) is read from the probabilities of the words Yes and No.
- `ANS_skingpt_r1`: SkinGPT-R1, a dermatology fine-tune of Qwen2.5-VL-7B, on our GPU; reasoning skipped, P(yes) read
  the same way.
- `I1_claude_max`: whole images for Claude, shrunk only if larger than 3.6 megapixels or 2,576 pixels on the long
  edge. Runs without this label resize images to 0.4 megapixels for the local models.
- `G1`: the whole image, not patches. `R1`: first replicate.

Every run below also carries `Q3_lasso120_10c`, `G1` and `R1`; the table names only the labels that differ. Sonnet
runs carry `I1_claude_max` and `M_topic`; local-model runs carry `M_stateless`. In the ridge and lasso rows, "ten
subtypes" is balanced accuracy and "benign v malignant" is AUROC, both explained under Results.

| Run | Images, model | What it did | Key number |
|---|---|---|---|
| [20261122-202312_isic10k-train-manifest](../../outputs/qaemb/runs/20261122-202312_isic10k-train-manifest/report.md) | `D3_isic10k_train` (the 7,000 training images) | Built the list of training images | 7,000 images |
| [20261122-215338_isic10k-qwen-beta1000](../../outputs/qaemb/runs/20261122-215338_isic10k-qwen-beta1000/report.md) | `D1_train` (the 1,000 beta images), `ANS_qwen7b` (Qwen2.5-VL-7B) | Qwen answered the 121 items on the beta images, as a rehearsal | 121,000 answers, 0.013 s per question |
| [20261122-222356_isic10k-ridge-qwen-pyes](../../outputs/qaemb/runs/20261122-222356_isic10k-ridge-qwen-pyes/report.md) | `D1_train`, `ANS_qwen7b` | Ridge on Qwen's P(yes), beta images, to test the ridge stage on 120-question answers | benign v malignant 0.761; ten subtypes 0.424 |
| [20261122-222346_isic10k-train-qwen](../../outputs/qaemb/runs/20261122-222346_isic10k-train-qwen/report.md) | `D3_isic10k_train`, `ANS_qwen7b` | Qwen answered the 7,000 training images | 847,000 answers in 3 h 27 min |
| [20261123-015039_isic10k-train-skingpt](../../outputs/qaemb/runs/20261123-015039_isic10k-train-skingpt/report.md) | `D3_isic10k_train`, `ANS_skingpt_r1` (SkinGPT-R1) | SkinGPT-R1 answered the 7,000 training images | 847,000 answers in 3 h 47 min |
| [20261123-015041_isic10k-ridge-qwen-pyes](../../outputs/qaemb/runs/20261123-015041_isic10k-ridge-qwen-pyes/report.md) | `D3_isic10k_train`, `ANS_qwen7b` | Ridge on Qwen's P(yes), training images | benign v malignant 0.845; ten subtypes 0.482 |
| [20261125-110702_isic10k-train-sonnet](../../outputs/qaemb/runs/20261125-110702_isic10k-train-sonnet/report.md) | `D3_isic10k_train`, `ANS_claude_sonnet` (Claude Sonnet 5.5) | Sonnet answered the 7,000 training images; this is the third and finishing attempt (see Cost) | 847,000 answers, $224.08 |
| [20261129-225113_isic10k-val-manifest](../../outputs/qaemb/runs/20261129-225113_isic10k-val-manifest/report.md) | `D4_isic10k_val` (the 1,104 validation images with no patient among the training images) | Built the list of those validation images | 1,104 images |
| [20261129-225229_isic10k-val-qwen](../../outputs/qaemb/runs/20261129-225229_isic10k-val-qwen/report.md) | `D4_isic10k_val`, `ANS_qwen7b` | Qwen answered the 1,104 validation images | 133,584 answers |
| [20261129-232947_isic10k-val-skingpt](../../outputs/qaemb/runs/20261129-232947_isic10k-val-skingpt/report.md) | `D4_isic10k_val`, `ANS_skingpt_r1` | SkinGPT-R1 answered the 1,104 validation images | 133,584 answers |
| [20261129-225423_isic10k-val-sonnet](../../outputs/qaemb/runs/20261129-225423_isic10k-val-sonnet/report.md) | `D4_isic10k_val`, `ANS_claude_sonnet` | Sonnet answered the 1,104 validation images with the training prompts | 133,584 answers, $33.72 |
| [20261129-225229_isic10k-ridge-sonnet-dir](../../outputs/qaemb/runs/20261129-225229_isic10k-ridge-sonnet-dir/report.md) | `D3_isic10k_train`, `ANS_claude_sonnet` | Ridge on Sonnet's Directional Score, training images (the main model) | benign v malignant 0.873; ten subtypes 0.524 |
| [20261130-002758_isic10k-lasso-sonnet-dir](../../outputs/qaemb/runs/20261130-002758_isic10k-lasso-sonnet-dir/report.md) | `D3_isic10k_train`, `ANS_claude_sonnet` | Lasso alone on Sonnet's Directional Score, training images | benign v malignant 0.872; ten subtypes 0.519 |
| [20261130-005121_isic10k-ridge-skingpt-pyes](../../outputs/qaemb/runs/20261130-005121_isic10k-ridge-skingpt-pyes/report.md) | `D3_isic10k_train`, `ANS_skingpt_r1` | Ridge on SkinGPT-R1's P(yes), training images | benign v malignant 0.834; ten subtypes 0.451 |
| [20261130-011454_isic10k-ridge-sonnet-pyes](../../outputs/qaemb/runs/20261130-011454_isic10k-ridge-sonnet-pyes/report.md) | `D3_isic10k_train`, `ANS_claude_sonnet` | Ridge on Sonnet's P(yes) without its confidence, training images | benign v malignant 0.871; ten subtypes 0.518 |
| [20261130-153310_isic10k-val-shared-sonnet](../../outputs/qaemb/runs/20261130-153310_isic10k-val-shared-sonnet/report.md) | `D4b_isic10k_val_shared` (the 396 validation images whose patient also has training images), `ANS_claude_sonnet` | Sonnet answered those 396 images with the same prompts; second and finishing attempt | 47,916 answers, $13.74 over both attempts |

Two short readiness runs came first, on 20 images of the earlier 1,000-image set (label `D2b_pilot20`, which the
glossary does not describe): [20261122-215042_isic10k-ready-smoke-ANS_qwen7b](../../outputs/qaemb/runs/20261122-215042_isic10k-ready-smoke-ANS_qwen7b/report.md)
and [20261122-215144_isic10k-ready-smoke-ANS_skingpt_r1](../../outputs/qaemb/runs/20261122-215144_isic10k-ready-smoke-ANS_skingpt_r1/report.md).
Each produced 2,420 answers (20 images times 121 items) and showed that both local models run on the 121 items.

Four attempts spent money or stopped early and left no report and no row in the experiments log. They are known from
the logs in `outputs/qaemb/logs/` and from the spend ledger:

- `20261122-215350_isic10k-train-sonnet`: the first training attempt. It answered the first nine chunks of 400
  images and stopped on 2026-11-23-17:50 with a network error while downloading the results of the tenth chunk's
  first batch.
- `20261124-144440_isic10k-train-sonnet`: relaunched from a shell without the API key; nothing was submitted.
- `20261129-225229_isic10k-val-sonnet`: the same missing key; nothing was submitted.
- `20261130-152252_isic10k-val-shared-sonnet`: sent the first prompt for each of the 396 images, then stopped at the
  spending checkpoint before the rest.

The answer stage keeps what is finished, so each later attempt continued from where the earlier one stopped; no
request was sent twice (the ledger holds no repeated message id).

## Cost

The run reports give tokens but no amounts in dollars. The amounts below are sums of `outputs/qaemb/claude_spend.csv`,
the ledger in which the pipeline records every API response with its cost; the ledger totals "before" are also
printed in the logs and quoted in the scripts, and they agree.

| | Training images | Validation, 1,104 | Validation, 396 |
|---|---|---|---|
| Run ids in the ledger | `20261122-215350` ($119.33) and `20261125-110702` ($104.75) | `20261129-225423` | `20261130-152252` ($2.85) and `20261130-153310` ($10.89) |
| Cost | $224.08 | $33.72 | $13.74 |
| Images | 7,000 | 1,104 | 396 |
| Cost per image | $0.0320 | $0.0305 | $0.0347 |
| Requests (34 per image) | 238,000 | 37,536 | 13,464 |
| Input tokens, all kinds | 661,788,786 | 94,373,418 | 48,762,636 |
| of which read from the cache | 605,799,478 (91.5%) | 86,145,609 (91.3%) | 45,320,286 (92.9%) |
| of which written to the cache | 19,995,512 | 2,610,473 | 1,373,342 |
| Output tokens | 23,560,124 | 3,714,960 | 1,332,540 |
| Later prompts that read the image from the cache | 222,200 of 231,000 (96.2%) | 35,277 of 36,432 (96.8%) | 12,474 of 13,068 (95.5%) |
| Ledger total before | $212.13 | $436.21 | $469.93 |
| Ledger total after | $436.21 | $469.93 | $483.67 |

How to read the rows. Each image is sent in 34 prompts. The first writes the image into the API's one-hour cache; the
other 33 should read it from there at a reduced price. "Later prompts that read the image from the cache" counts how
many of those 33-per-image prompts did, as the logs report chunk by chunk; this is the cache hit rate that the cost
projection assumed to be 95%. The percentage in the "read from the cache" row is a different quantity, the share of
all input tokens that were billed at the cache-read price. Mean image size in tokens differs between the three sets
(2,279, 2,014 and 3,116 per image in the reports), which is why the cost per image differs. Everything went through
the Batch API. The three sets together cost $271.54, and the ledger stood at $483.67 on 2026-11-30, under the hard
limit of $500 set in `conf/base.yaml` and in the Console.

Approvals, as the script comments record them:

- The pipeline stops before any submission that would take the ledger past $400 unless a higher total has been
  approved on the command line. Who approved starting the training run under that checkpoint, with the ledger at
  $212.13, is not recorded in the scripts.
- 2026-11-23: Nicole approved $460 in total, after the first chunks cost $11.70 to $13.90 each and projected about
  $438 at the end ([continue_sonnet.sh](continue_sonnet.sh)). The training run ended at $436.21.
- 2026-11-29, evening: for the 1,104 validation images, about $35 projected; Nicole approved $48 more, so the
  approved total was $484 ([run_overnight_2026-11-29.sh](run_overnight_2026-11-29.sh)). The run cost $33.72.
- 2026-11-30: for the 396 images, about $12 projected; Nicole said to go ahead while the total stays under $500, and
  the approved total was set to $490. After the first prompts ($2.85) the pipeline projected $20.86 with its 10%
  margin for the rest, a total of $493.64, and stopped; it was rerun with the approved total at $494
  ([run_val_shared_sonnet.sh](run_val_shared_sonnet.sh)). The 396 images cost $13.74, and the script does not record
  a separate approval for the step from $490 to $494.

The local models cost nothing through the API. The time per question was 0.013 s for Qwen and 0.016 to 0.017 s for
SkinGPT-R1.

## Checks that the runs did what they should

These say whether the answering worked; they say nothing about how good the answers are.

**Every image answered, every question answered.** Each report gives the number of answers, images and items.

| Answers from | Images expected | Images answered | Items per image | Answers |
|---|---|---|---|---|
| Sonnet, training | 7,000 | 7,000 | 121 | 847,000 |
| Qwen2.5-VL-7B, training | 7,000 | 7,000 | 121 | 847,000 |
| SkinGPT-R1, training | 7,000 | 7,000 | 121 | 847,000 |
| Sonnet, validation 1,104 | 1,104 | 1,104 | 121 | 133,584 |
| Qwen2.5-VL-7B, validation 1,104 | 1,104 | 1,104 | 121 | 133,584 |
| SkinGPT-R1, validation 1,104 | 1,104 | 1,104 | 121 | 133,584 |
| Sonnet, validation 396 | 396 | 396 | 121 | 47,916 |
| Qwen2.5-VL-7B, beta images | 1,000 | 1,000 | 121 | 121,000 |

On 2026-12-03 we also opened the stored answer tables: every image has exactly 121 rows and no P(yes) and no Sonnet
confidence is missing. The two local models' answers to the 396 validation images were not made in this batch; they
were made on 2026-12-03 and belong to the validation report.

**Sonnet requests.** The three Sonnet reports give "requests resent = 0": no prompt had to be sent again because its
reply could not be read. The reports hold no separate count of refusals or of replies that failed to parse, so beyond
that zero and the complete tables these are not recorded. No batch status line in the three Sonnet logs shows an
errored request.

**Same questions for every model.** The sixteen reports that answer or fit (the fourteen in the table and the two readiness runs) name the same question file hash,
`9c4f00132116`, with 121 items (120 questions and the direct question). The way of asking differs by design: Sonnet
one prompt per topic, the local models one question per prompt.

**Same prompts for training and validation (Sonnet).** The three Sonnet runs used the same settings (120 questions
and the direct question, one prompt per topic, full image size, image cache, low effort, Batch API). Sonnet's mean
P(yes) is 0.206 on the training images, 0.206 on the 1,104 and 0.207 on the 396, and its mean stated confidence is
0.627, 0.627 and 0.625, so nothing suggests the validation images were asked differently.

**Local models answer with Yes or No.** For each answer the reports give the share of probability that fell on the
words Yes and No together. The mean is 0.9998 for Qwen and 0.9995 to 0.9996 for SkinGPT-R1. The lowest single value
is 0.953 for Qwen on the training images but 0.234 for SkinGPT-R1 on the training images (0.571 on the 1,104): on at
least one answer SkinGPT-R1 put most of its probability on some other word. The reports do not say how many answers
are that low.

**Local models, reused image.** The local models process the image once per image and reuse it for all 121
questions. Each report compares one question answered with and without the reuse: the two P(yes) differ by 0.0000
for Qwen and by at most 0.0004 for SkinGPT-R1.

**Images of one patient kept together in the scoring.** The ridge reports group the 7,000 training images into 5,940
groups by patient (by lesion where no patient is recorded); 577 groups hold more than one image, the largest 20.
Thirty-three pairs of near-duplicate pictures were found and merged into one group. A whole group is always on one
side of a cross-validation split.

**Splits.** [run_val_shared_sonnet.sh](run_val_shared_sonnet.sh) records the check that no lesion is in more than one
split of the 10,000-image set. Of the 396 images, the log gives 186 benign, 129 malignant and 81 indeterminate.

## Results

All numbers here are cross-validation within the 7,000 training images: five repeats of five folds, images of one
patient kept together, the penalty chosen inside each training part. Each is the mean over the 25 held-out folds,
with the standard deviation over those folds after the plus-minus sign. Benign against malignant uses the 5,631
images with one of those two labels (2,465 benign, 3,166 malignant); the ten subtypes use all 7,000.

- **AUROC, benign against malignant**: the chance that a randomly chosen malignant image gets a higher predicted
  probability of malignancy than a randomly chosen benign one. 0.5 is chance, 1 is perfect.
- **Specificity at 95% sensitivity**: the share of benign images correctly called benign when the cutoff is set to
  catch 95% of the malignant ones.
- **Balanced accuracy, ten subtypes**: the share of each subtype predicted correctly, averaged over the ten
  subtypes. Chance is 0.10.
- **Macro-F1**: the F1 score per subtype, which weighs missed against wrongly assigned images, averaged over the ten.

Ridge on all 120 questions:

| Answers from | AUROC, benign v malignant | Specificity at 95% sensitivity | Balanced accuracy, ten subtypes | Macro-F1 | The direct question alone, AUROC |
|---|---|---|---|---|---|
| Sonnet, Directional Score | 0.873 ± 0.010 | 0.52 | 0.524 ± 0.019 | 0.49 | 0.818 ± 0.009 |
| Sonnet, P(yes) | 0.871 ± 0.011 | 0.52 | 0.518 ± 0.020 | 0.48 | 0.818 ± 0.009 |
| Qwen2.5-VL-7B, P(yes) | 0.845 ± 0.012 | 0.45 | 0.482 ± 0.014 | 0.45 | 0.540 ± 0.018 |
| SkinGPT-R1, P(yes) | 0.834 ± 0.011 | 0.41 | 0.451 ± 0.018 | 0.41 | 0.607 ± 0.016 |

The Directional Score combines Sonnet's stated P(yes) with its stated confidence; the local models give no
confidence, so they are fitted on P(yes) only. In words: with Sonnet's answers the model ranks a malignant image
above a benign one 87 times in 100 and puts about half of the images in the right one of ten subtypes, where guessing
would give one in ten. Using the confidence adds little (0.873 against 0.871; 0.524 against 0.518). The two local
models come 3 to 4 points lower on benign against malignant and 4 to 7 points lower on the ten subtypes. The last
column is the model asked "Is this a malignant lesion?" directly, with no fitting: Sonnet's direct answer is already
informative (0.818) and the 120 questions add 0.055 to it in every one of the 25 folds; the local models' direct
answers are close to chance, so for them nearly all of the signal comes from the 120 questions.

Fewer questions, Sonnet's Directional Score (the questions are chosen again inside every training part):

| Questions | AUROC, benign v malignant | Balanced accuracy, ten subtypes |
|---|---|---|
| all 120 | 0.873 ± 0.010 | 0.524 ± 0.019 |
| 60 chosen by a lasso | 0.872 ± 0.010 | 0.500 ± 0.019 |
| 27 chosen by a lasso | 0.866 ± 0.009 | 0.481 ± 0.021 |
| 60 at random | 0.862 ± 0.009 | 0.501 ± 0.015 |
| 27 at random | 0.842 ± 0.009 | 0.468 ± 0.014 |

Benign against malignant loses almost nothing with 60 chosen questions. The ten subtypes lose 2 to 4 points, and 60
chosen questions do no better there than 60 random ones.

The lasso alone on Sonnet's Directional Score
([20261130-002758_isic10k-lasso-sonnet-dir](../../outputs/qaemb/runs/20261130-002758_isic10k-lasso-sonnet-dir/report.md))
gives AUROC 0.872 ± 0.010 and specificity at 95% sensitivity 0.532 ± 0.032 for benign against malignant, and balanced
accuracy 0.519 ± 0.015 and macro-F1 0.483 ± 0.011 for the ten subtypes: the same as the ridge within the spread over
folds. Its report describes the folds as stratified on the ten subtypes and does not say that they are grouped by
patient, so we do not place its numbers in the ridge table.

For reference, Qwen's ridge on the 1,000 beta images (run `20261122-222356`) gave AUROC 0.761 ± 0.032 and balanced
accuracy 0.424 ± 0.038; the same model and questions on the 7,000 training images give 0.845 and 0.482.

These are scores on the training images. The scores on the 1,500 validation images, obtained once with the models
fixed here, are in [../2026-12-03_isic10k_validation/](../2026-12-03_isic10k_validation/README.md). The clusters of
questions built on the same training answers are in
[../2026-12-02_isic10k_train_clusters/](../2026-12-02_isic10k_train_clusters/README.md).

## Notes on the record

- In the experiments log the key number of the three ridge runs on P(yes) reads "(ridge, dir, patient-grouped)". The
  ridge summaries show that those three were fitted on P(yes); only `20261129-225229_isic10k-ridge-sonnet-dir` was
  fitted on the Directional Score.
- [continue_sonnet.sh](continue_sonnet.sh) was written to rerun the training run after a stop at the $400
  checkpoint. The first attempt stopped on a network error instead, so the script reran nothing (log,
  2026-11-23-17:51:10), and the run was relaunched by hand with the approved total of $460 on 2026-11-24 and, after
  the missing key, on 2026-11-25.
- The wall time in the Sonnet training report (60,891 s, about 17 hours) covers the finishing attempt only.
- [run_ridge.sh](run_ridge.sh) keeps a final model for all 120 questions only; the overnight script also keeps the
  27- and 60-question models. Qwen's ridge ran from the former, so it has no final 27- or 60-question model.

## Files

- [run_sonnet.sh](run_sonnet.sh): Sonnet on the 7,000 training images, in chunks of 400 images, with the spending
  checkpoint at $400.
- [continue_sonnet.sh](continue_sonnet.sh): waits for that process and reruns it with the approved total of $460 if
  it stopped at the checkpoint (it did not; see the notes).
- [run_local.sh](run_local.sh): Qwen2.5-VL-7B on the 1,000 beta images, then Qwen2.5-VL-7B and SkinGPT-R1 on the
  7,000 training images, on GPU 1.
- [run_ridge.sh](run_ridge.sh): ridge for one or all of the three models on a chosen image set; used for Qwen on
  the beta and the training images.
- [run_overnight_2026-11-29.sh](run_overnight_2026-11-29.sh): three lanes side by side: Sonnet on the 1,104
  validation images; Qwen2.5-VL-7B and SkinGPT-R1 on the same images; and on the training images the ridge for
  Sonnet's Directional Score, the lasso, the ridge for SkinGPT-R1 and the ridge for Sonnet's P(yes).
- [run_val_shared_sonnet.sh](run_val_shared_sonnet.sh): Sonnet on the 396 validation images whose patient also has
  training images, with the approved total at $494.
