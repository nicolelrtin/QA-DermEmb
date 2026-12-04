# Plan item G pilot: three ways of asking the 121 questions

Runs of 2026-11-22, written up on 2026-11-30. Plan item G of [PROJECT.md](../../PROJECT.md).

## Purpose

Before scaling up, we wanted to know whether the 121 questions that the lasso chose for the ten-subtype model
(`Q3_lasso120_10c`: 120 questions plus the control question "Is this a malignant lesion?") can be asked on their own,
without the other 380, and in which form. Three forms were tried:

1. One prompt per topic, as in the beta run, but with only the 121 questions (34 topic prompts instead of 41). Run
   twice, to measure how much Sonnet varies from one replicate to the next.
2. All 121 questions in one prompt, with a system prompt asking Sonnet to judge each question on its own
   (`claude_system_independent_v1`).
3. One question per prompt (stateless), on 20 of the 50 images.

Each was compared with Sonnet's answers to the same questions on the same images in the beta run, where they were asked
among all 500 questions in topic prompts (embed `6cd6f95ebcbd`, 2026-11-11). All runs used Sonnet 5.5, effort low, the
Batch API, the image at full size (`I1_claude_max`) and the image cache added on 2026-11-20.

The plan also listed the compact answer format and 20 MILK10k lesions. Neither was run: both topic runs used the verbose
format, and the scale-up went to the lab's 10,000-image ISIC set instead of MILK10k (same day, 2026-11-22).

## Images and runs

The 50 images are 5 per subtype from the beta set (`D2_pilot50`, drawn with `pandas.sample(5, random_state=0)` within
each subtype). The 20 images of the stateless arm are the first 2 of each subtype's 5 (`D2b_pilot20`).

| Arm | Run | Answer stage | Experiments |
|---|---|---|---|
| Topic prompts, replicate 1 | [20261122-200156_pilotG-topic-r1](../../outputs/qaemb/runs/20261122-200156_pilotG-topic-r1/report.md) | `d12449dde8ca` | `D2_pilot50`, `I1_claude_max`, `Q3_lasso120_10c`, `M_topic`, `ANS_claude_sonnet`, `G1`, `R1` |
| Topic prompts, replicate 2 | [20261122-200757_pilotG-topic-r2](../../outputs/qaemb/runs/20261122-200757_pilotG-topic-r2/report.md) | `c5d46af7ff34` | the same with `R2` |
| All in one prompt, judged independently | [20261122-200757_pilotG-all-indep](../../outputs/qaemb/runs/20261122-200757_pilotG-all-indep/report.md) | `4b5a71f1b23f` | `D2_pilot50`, ..., `M_all`, ... |
| One question per prompt | [20261122-202458_pilotG-stateless](../../outputs/qaemb/runs/20261122-202458_pilotG-stateless/report.md) | `eb05954ab710` | `D2b_pilot20`, ..., `M_stateless`, ... |

A first stateless attempt (`20261122-202145_pilotG-stateless`) failed when the second batch was submitted, because
request identifiers repeated within the batch ([log](../../outputs/qaemb/logs/pilotG-stateless.failed-duplicate-ids.log)).
The identifiers were fixed and the run repeated. The warm-up batch of the failed attempt had already been billed ($0.16).

The comparison is [compare.py](compare.py); it writes [per_arm.csv](per_arm.csv), [per_question.csv](per_question.csv)
and [topic_cohesion.csv](topic_cohesion.csv).

## Validity checks

- Every arm returned all 121 answers for every image (6,050 answers for the 50-image arms, 2,420 for the stateless arm);
  nothing had to be resent.
- The image cache worked: after the warm-up prompt, 90% to 100% of the other prompts in each batch (98% to 100% per
  arm) read the image from the cache instead of paying for it again.

## Results

The control question is left out of every comparison below; the numbers are over the 120 feature questions.

### Agreement with the beta answers

"Same verdict" is the share of image and question pairs where both runs say yes (P(yes) at least 0.5) or both say no.
"Correlation" is Pearson's r between the Directional Scores of the two runs over all pairs. "Per question" is the median,
over the questions, of the rank correlation across images: it says how well each question still orders the images,
which is what the classifier uses.

| Arm | Images | Same verdict as beta | Correlation | Per question | Answered yes | Mean confidence | Cost per image |
|---|---|---|---|---|---|---|---|
| Topic prompts, replicate 1 | 50 | 95.4% | 0.92 | 0.85 | 13.1% | 0.63 | $0.029 |
| Topic prompts, replicate 2 | 50 | 95.2% | 0.92 | 0.85 | 13.4% | 0.63 | $0.031 |
| All in one prompt | 50 | 94.8% | 0.85 | 0.73 | 6.9% | 0.59 | $0.025 |
| One question per prompt | 20 | 89.1% | 0.85 | 0.82 | 19.8% | 0.64 | $0.054 |
| Beta answers (reference) | 50 | | | | 10.9% | 0.66 | |

The two topic replicates agree with each other on 98.1% of verdicts (correlation 0.99, per question 0.95). That is the
ceiling: a run can agree with another no better than Sonnet agrees with itself.

In words:

- **Asking the 121 questions alone in their topic prompts keeps the beta answers.** About 1 verdict in 20 changes, and
  each question still orders the images much as before (median rank correlation 0.85). Sonnet says yes a little more
  often (13% against 11%), as if each question gets slightly more attention with fewer neighbours in the prompt.
- **All 121 questions in one prompt is cheaper by only a sixth, and changes the answers more.** Sonnet says yes half as
  often (7%), is less confident, and orders the images less like the beta run (0.73). The saving is small because the
  image is cached in the topic arm, so the 34 topic prompts mostly pay for the question text and the answers, which
  the single prompt pays for too.
- **One question per prompt is the most different, and costs about twice as much.** It says yes almost twice as often
  as the beta run (20%), and 1 verdict in 9 differs. Against the topic replicate on the same 20 images it agrees on
  91.5% of verdicts (correlation 0.91).

### How alike are answers that share a prompt

For each arm, the mean rank correlation across images between the Directional Scores of two questions, for pairs in the
same topic and pairs in different topics (the measure of FINDINGS 21). On the 20 images that every arm shares:

| Arm | Same topic | Different topics | Gap |
|---|---|---|---|
| Beta run (500 questions, topic prompts) | 0.54 | 0.17 | 0.38 |
| 121 questions, topic prompts (replicate 1) | 0.47 | 0.17 | 0.30 |
| 121 questions, topic prompts (replicate 2) | 0.46 | 0.18 | 0.28 |
| All 121 in one prompt | 0.57 | 0.41 | 0.16 |
| One question per prompt | 0.28 | 0.12 | 0.16 |

The 50-image values are in [topic_cohesion.csv](topic_cohesion.csv) and tell the same story.

- In the one-prompt arm the gap shrinks because answers in *different* topics become alike (0.41 against 0.17), not
  because the topics separate less. Once every question shares a prompt, Sonnet answers all of them from one overall
  impression. The system prompt asking for independent judgements did not prevent this.
- With one question per prompt, questions of the same topic still correlate more than questions of different topics
  (0.28 against 0.12), so part of the within-topic likeness reflects related features. But the gap is about half of
  what it is in topic prompts (0.16 against 0.30). So roughly half of the likeness within a topic comes from asking the
  questions together. This is the comparison Plan item D asked for, on 20 images and 120 questions rather than 500.

## What this changed

- The scale-up uses one prompt per topic with the 121 questions, in the verbose format (the 7,000 train images of the
  lab's 10,000-image ISIC set from 2026-11-22, and its val images from 2026-11-29). On the full runs this cost
  $0.030–0.032 per image, as the pilot predicted.
- All questions in one prompt stays dropped, now also for the 121 questions: the saving is small and the answers lose
  their independence across topics.
- The compact answer format was not tested and is not in use.

## Caveats

- 50 images (20 for the stateless arm), 5 (or 2) per subtype; one replicate of each arm except the topic arm.
- The beta answers are themselves one replicate, so agreement with them is bounded by Sonnet's own variation (98% of
  verdicts between the two topic replicates).
- The rank correlations per question are over 50 images on which most questions are almost always answered "no", so
  for rarely affirmed questions they mostly reflect how firmly Sonnet says no.
