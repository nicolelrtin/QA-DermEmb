# Sonnet's reading of skin tone on the training and validation images (2026-12-07)

**The question.** Nine in ten of our images have no recorded Fitzpatrick skin type. Can Sonnet's answers to eight
direct questions about skin tone stand in for the missing record, so that the frozen models could be scored by skin
tone on our own images? Run on Nicole's go-ahead of 2026-12-07.

**Which images.** The 7,000 training and 1,500 validation images of the 10,000-image ISIC set; the test split was not
read. Of these 8,500, 766 have a recorded type (I 77, II 516, III 154, IV 17, V 2, VI none): they are the check.

**What was asked.** The eight questions of `Q4_skintone8`, in one prompt per image: Monk Skin Tone 1 to 3, 4 to 7,
8 to 10; Fitzpatrick type I to II, III to IV, V to VI; a yellow undertone; lighting that alters the apparent tone.
The answers enter no model, and no model is scored in this report.

## Runs

| Run | Images | Output |
|---|---|---|
| `20261207-163806_skintone-questions-val` (`D4_isic10k_val`: validation, no patient in the training split) | 1,104 | embed `be51ac0c87c3` |
| `20261207-165217_skintone-questions-val-shared` (`D4b_isic10k_val_shared`: validation, patient also has training images) | 396 | embed `f63aa77d0ba1` |
| `20261207-172920_skintone-questions-train` (`D3_isic10k_train`: training) | 7,000 | embed `06e65294bc6c` |
| `20261207-182735_skintone-questions-reading` (new stage S23 toneread) | all 8,500 | toneread `5c01c9ab676d` |

All with Claude Sonnet 5.5 through the batch API ([run.sh](run.sh)).

## Checks that the run is sound

- **Complete.** All 8,500 images have all eight answers; no request failed.
- **Cost.** $33.69 ($0.0040 an image, below the $0.0063 projected). Spent since the reset of 2026-12-01: $52.11 of
  the $500 limit.
- **The answers are coherent with each other.** Exactly one of the three Fitzpatrick questions is affirmed
  (P(yes) at least 0.5) on 8,334 images, two on 140, none on 26. The Monk and the Fitzpatrick questions name the same
  band on 79% of images; nearly all the rest are Monk 1 to 3 with Fitzpatrick III to IV
  ([monk_against_fitzpatrick.csv](monk_against_fitzpatrick.csv)).

## Results

An image is "read as" the band whose Fitzpatrick question has the highest P(yes).

**The reading does not follow the recorded type on our images.** The rank correlation between the recorded type and
the reading (P(V to VI) minus P(I to II)) is 0.13 over the 766 images, 0.07 on the dermoscopic ones and 0.16 on the
clinical photographs; 1 would mean the reading orders the images as the record does, 0 no relation. On the 397
stress-test images of 2026-12-04 the same number was 0.76. The difference is the range: that set ran from type I to
type VI, and the reading separated the dark types from the light ones. Ours is almost entirely types I to III, and
within that range the reading cannot tell the types apart.

| Kind of image | Recorded type | Images | Read as I to II | Read as III to IV | Read as V to VI |
|---|---|---|---|---|---|
| dermoscopic | I | 34 | 82% | 18% | 0% |
| dermoscopic | II | 227 | 66% | 34% | 0% |
| dermoscopic | III | 53 | 70% | 30% | 0% |
| dermoscopic | IV | 7 | 57% | 43% | 0% |
| clinical photograph | I | 43 | 42% | 58% | 0% |
| clinical photograph | II | 289 | 22% | 78% | 0% |
| clinical photograph | III | 101 | 24% | 76% | 0% |
| clinical photograph | IV | 10 | 10% | 90% | 0% |

**The reading follows the kind of image instead.** A type II lesion is read as I to II on 66% of dermoscopic images
but 22% of clinical photographs. Over all 8,500 images ([reading_by_split_kind.csv](reading_by_split_kind.csv)):

| Kind of image | Images | Read as I to II | Read as III to IV | Read as V to VI |
|---|---|---|---|---|
| dermoscopic | 6,903 | 73% | 27% | 2 images |
| clinical photograph | 1,367 | 24% | 76% | 2 images |
| total body photography tile | 230 | 2% | 94% | 8 images |

The total body photography tiles, small crops from a whole-body scan, are almost all read as medium-toned. Training
and validation give the same shares (63% and 64% read as I to II). By subtype the share read as I to II runs from
54% (indeterminate epidermal) to 76% (flat melanotic pigmentation) in training; we have not separated this from each
subtype's mix of image kinds ([reading_by_subtype.csv](reading_by_subtype.csv)).

**Twelve of 8,500 images are read as type V to VI**, three of them validation images; eight are total body
photography tiles and none has a recorded type ([read_as_dark.csv](read_as_dark.csv)). On the stress-test images
this question was affirmed on only 14% of recorded type VI, so twelve is an undercount of unknown size, but it agrees
with the record: the set holds very little dark skin.

## What follows

- **The readings should not be used to score the models by skin tone on our images.** A split by "read as I to II"
  against "read as III to IV" would mostly compare dermoscopic images with clinical photographs, which we already
  know differ (specificity about 60% against about 30%).
- **The answer to whether the model misses cancers on dark skin has to come from a set built for it**, which is the
  Stanford set ([set-up report](../2026-12-07_ddi_blind/README.md)).
- The per-image readings are kept (`outputs/qaemb/toneread/5c01c9ab676d/tone_readings.csv`) should we want to show a
  reading beside an individual image.

Nothing from this report is on the page yet.
