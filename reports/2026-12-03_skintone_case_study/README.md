# Case study 1: does the model do as well on dark skin as on light skin? (2026-12-03 to 2026-12-04)

Revised on 2026-12-04 after Nicole's review. Page: chapter VI of [project_narrative/index.html](../../project_narrative/index.html)
(the same file as `index_v4_isic10k_val_cases.html`).

**The question.** Does the frozen model behave differently on darker skin? ISIC records no race, ethnicity or Monk skin
tone, only the Fitzpatrick skin type (I, always burns, to VI, never burns) for about one image in ten. Everything here
is post hoc: the ten-subtype model, the benign-against-malignant reference model and its cutoff (P(malignant) ≥ 0.219,
fixed on the training images to catch 95% of malignant lesions) are as frozen on 2026-12-03. Nothing was refitted, and
the test split was not read.

**Three sets of images, each for one purpose.**

| Images | What is known about them | Used for |
|---|---|---|
| 150 validation images with a recorded skin type (of our 1,500) | the true subtype; types I 17, II 108, III 22, IV 3, none of V or VI | scores of the frozen models by skin type |
| 397 extra benign lesions from the ISIC Archive, outside our 10,000-image set | only that the lesion is benign; type IV 100 (12 patients), V 97 (11), VI 100 (10), and 100 controls of type I or II (24 patients) | specificity on darker skin, the subtype the model names, which answers drove the false alarms |
| 12,187 archive images with a recorded skin type | the recorded type; no model answers them | checking an estimate of skin tone made from the image |

## Results

**The validation set cannot answer the question.** It has three images of type IV and none of V or VI. On the types it
does have, first-choice accuracy is 35% (95% interval over patients 16% to 61%) for type I, 44% (35% to 54%) for
type II and 50% (27% to 73%) for type III, against 54% on all 1,500; only type II has enough images for the other
measures (sensitivity 98%, specificity 32%, AUROC 0.834 against 0.879 overall). These 150 images come from four
clinics and 57% are clinical photographs against 18% overall, so here skin type is mixed up with the kind of image. The archive does not help with cancers either: **of its 2,496 images of type IV to VI, 37 are
malignant (32, 5 and 0), so ISIC cannot show whether cancers are missed on dark skin.** Tables:
[validation_by_type.csv](validation_by_type.csv), [validation_subtype_by_type.csv](validation_subtype_by_type.csv)
(subtype by type, counts mostly too small to score), [archive_by_type.csv](archive_by_type.csv).

**Why specificity.** All 397 extra images are benign. Specificity, the share of benign lesions the model correctly
clears, is therefore the only measure available: recall cannot be defined without malignant lesions, and precision is 0
by construction because every lesion called malignant is a false alarm. The controls come from the same
collection as the darker types.

**Specificity is about one half on every skin type, light skin included.** Intervals resample patients.

| Benign lesions | Images (patients) | Clinical photographs | Specificity, all kinds | Dermoscopic | Clinical photographs |
|---|---|---|---|---|---|
| benign validation images (our set) | 527 | 5% | 55% (50% to 59%) | 56% (51% to 61%) of 502 | 32% (16% to 52%) of 25 |
| type I or II (controls) | 100 (24) | 21% | 54% (41% to 68%) | 61% (48% to 73%) of 79 | 29% (8% to 55%) of 21 |
| type IV | 100 (12) | 29% | 53% (39% to 68%) | 62% (48% to 78%) of 71 | 31% (14% to 50%) of 29 |
| type V | 97 (11) | 23% | 60% (43% to 72%) | 68% (50% to 86%) of 75 | 32% (11% to 52%) of 22 |
| type VI | 100 (10) | 17% | 40% (28% to 53%) | **41% (29% to 53%) of 83** | 35% (9% to 62%) of 17 |
| types IV to VI together | 297 (33) | 23% | **51% (43% to 60%)** | 56% (46% to 65%) of 229 | 32% (20% to 44%) of 68 |

Three things to read from it ([stress_specificity.csv](stress_specificity.csv)):

- **No overall loss on darker skin.** 51% on types IV to VI against 54% on controls: a difference of 3 points (interval
  from 19 points lower to 13 higher). Half of benign lesions called malignant is the price of a cutoff fixed
  for 95% sensitivity, on light skin as on dark.
- **The kind of image matters far more than skin type.** Clinical photographs are cleared about 30% of the time
  (about 70% false alarms) and dermoscopic images about 60% (about 40% false alarms), on validation, controls and
  darker skin alike. This is a general property of the model. In the extra images skin type is not mixed up with it
  (17% to 29% clinical photographs per group), unlike in the validation images with a recorded type.
- **One signal: dermoscopic images of type VI.** 59% false alarms (83 images, 10 patients) against 39% for controls,
  38% for type IV and 32% for type V; 20 points below the controls in specificity (interval 37 to 0). Ten patients and
  one of several comparisons: a lead to follow up, not an established effect.

**A check on answering: Sonnet's answers do differ by skin type.** This is a check, not a result about the model. Share of each group's images on which a
question is affirmed (P(yes) ≥ 0.5, as everywhere in the stage), for the ten questions with the largest difference
between types IV to VI and controls and for the other questions worded about dark skin
([stress_answers_by_type.csv](stress_answers_by_type.csv), all 120 questions):

| Question | I or II (controls) | IV | V | VI |
|---|---|---|---|---|
| Does the visible skin have a yellow (rather than red) undertone? | 17% | 53% | 69% | 81% |
| Is the background skin texture prominent? | 63% | 90% | 97% | 98% |
| Are wrinkles closely spaced (short wrinkle pitch)? | 22% | 37% | 58% | 62% |
| Are signs of chronic sun damage visible around the lesions? | 37% | 32% | 5% | 6% |
| Does the skin surface appear rough? | 12% | 27% | 21% | 46% |
| Are solar lentigines visible? | 42% | 47% | 14% | 11% |
| Does lesion texture differ markedly between the red and blue colour channels? | 22% | 12% | 2% | 1% |
| Does the image contain visible demographic cues (e.g., age-related skin changes) that a model could exploit? | 40% | 43% | 14% | 14% |
| Are the pigmented macules non-hairy? | 45% | 48% | 19% | 30% |
| Is the lesion redder than the surrounding skin, suggesting higher haemoglobin content? | 18% | 8% | 7% | 2% |
| *worded about dark skin:* Is the skin in the image dark (a group where diagnostic accuracy is lower)? | 0% | 3% | 9% | 24% |
| Are well-circumscribed pigmented ovoid areas present on dark skin? | 0% | 4% | 6% | 7% |
| Is the lesion on a less pigmented acral site of a person with dark skin? | 0% | 0% | 0% | 1% |
| Does the image show an uncommon disease on dark skin? | 0% | 0% | 0% | 0% |

Of the 120 questions, 15 differ by 10 points or more between types IV to VI and controls and 80 by less than 2.
**The weak point: the direct question on dark skin is affirmed on only 24% of type VI images.** By kind of image it is
affirmed on 65% of type VI clinical photographs (11 of 17) but 16% of the dermoscopic images (13 of 83), where the
field may show little surrounding skin; for type V, 36% (8 of 22) and 1% (1 of 75); for type IV, 10% (3 of 29) and 0%
(0 of 71); never on a control. So the answers carry information about skin type, mostly through questions about the
skin around the lesion, but they do not reliably say that the skin is dark.

**Which subtype the ten-subtype model names.** The extra images carry no diagnosis beyond "benign", so no confusion
matrix can be drawn. What can be shown is the subtype named first, as a share of each group
([stress_assigned_subtype.csv](stress_assigned_subtype.csv)):

| Skin type | benign fibro-histiocytic | benign melanocytic | benign vascular | flat melanotic pigmentation | inflammatory or infectious | indeterminate epidermal | indeterminate melanocytic | malignant adnexal follicular | malignant epidermal | malignant melanocytic |
|---|---|---|---|---|---|---|---|---|---|---|
| I or II (controls) | 6% | 10% | 9% | 35% | 1% | 1% | 32% | 6% | 0% | 0% |
| IV | 2% | 7% | 7% | 28% | 0% | 2% | **50%** | 0% | 1% | 3% |
| V | 6% | 23% | 2% | 5% | 12% | 0% | **49%** | 0% | 1% | 1% |
| VI | 7% | 11% | 1% | 17% | 21% | 1% | **40%** | 1% | 0% | 1% |

**The commonest name on darker skin is "indeterminate melanocytic"** (46% on types IV to VI against 32% on controls);
a malignant subtype is named for 3% and 6%. With skin type, "flat melanotic pigmentation" falls (35% on controls, 5%
on type V) and "inflammatory or infectious" rises (1% on controls, 21% on type VI).

**Which answers drove the false alarms on darker skin (the new analysis).** Within types IV to VI only, we compared
the 146 benign lesions called malignant (31 patients) with the 151 correctly cleared (31 patients). A question's
contribution to the reference model's decision on an image is its frozen coefficient times the answer score,
standardised as in the frozen model; positive is evidence for malignant. The questions that separate the two groups
most ([stress_drivers.csv](stress_drivers.csv); difference in mean contribution with interval over patients):

| Question | Affirmed on false alarms, cleared | Mean answer score (−1 sure no, +1 sure yes) | Difference |
|---|---|---|---|
| Does the lesion score 3 or more on the revised 7-point checklist? | 1%, 0% | −0.29, −0.46 | +0.22 (0.17 to 0.27) |
| Are signs of chronic sun damage visible around the lesions? | 21%, 8% | −0.25, −0.41 | +0.22 (0.11 to 0.32) |
| Can the lesion be described by plain clinical concepts such as asymmetry, irregular border or multiple colours? | 55%, 19% | +0.03, −0.13 | +0.17 (0.12 to 0.23) |
| Does the skin surface appear rough? | 45%, 18% | 0.00, −0.16 | +0.16 (0.11 to 0.21) |
| Is grey colour present in the lesion? | 8%, 2% | −0.42, −0.68 | +0.15 (0.11 to 0.20) |
| Is the lesion located on the heel? | 0%, 0% | −0.67, −0.79 | +0.15 (0.11 to 0.19) |

- **No single finding explains the false alarms.** Three reported findings play a part: asymmetry, irregular border or
  several colours (55% against 19%), a rough skin surface (45% against 18%) and sun damage around the lesion (21%
  against 8%).
- **Half of the twelve leading questions are almost never affirmed in either group.** They act through a "no" that is
  less confident on the false alarms. A firm "no" to a sign of malignancy counts against malignancy; a hesitant one
  counts against it less, and the score ends higher. Whether that hesitation reflects something in the image cannot be
  checked on lesions with no finer diagnosis.
- **Type VI dermoscopic against types IV and V dermoscopic** (83 against 146 images): a rough skin surface is affirmed
  on 41% against 8%, and questions worded about dark skin (an uncommon disease on dark skin, a less pigmented acral
  site, pigmented ovoid areas on dark skin) are denied less firmly.
- **Ten-subtype model:** the 138 images named "indeterminate melanocytic" are pushed there mostly by rarely affirmed
  questions, again through less firm "no" answers ([stress_drivers_subtype.csv](stress_drivers_subtype.csv)).

**A note on estimating skin tone from the image.** *What it was for:* 90% of our images have no recorded type, and
Nicole suggested sampling the skin at the border, away from the lesion. *Method:* we take a band along the border of
the image and set aside what is not skin: the black dermoscope rim, glare and ink (by brightness and colour
thresholds) and thin dark hair (by a filter for narrow dark lines). We sample 4,000 of the remaining pixels, drop
outliers, and compute the individual typology angle from their median colour (higher is lighter). *Result:* **in the
one collection spanning all six types the estimate separates types IV, V and VI from the light types but cannot order
I to III; our set is almost only I to III, so the estimate is not used.**

| Labelled images | Types present | Rank correlation with the recorded type: dermoscopic | clinical |
|---|---|---|---|
| Memorial Sloan Kettering collection, lesions | I to VI | 0.67 | 0.60 |
| the same collection, normal skin | I to VI | 0.64 | 0.57 |
| other archive images | I to IV | −0.06 | −0.01 |
| our set's own labelled images | I to III | 0.09 | 0.07 |

Disclosure: the rule set beforehand asked for 0.5; the condition that it also hold within our own set was added after a
first look showed the agreement came from one collection ([tone_validation.csv](tone_validation.csv)).

**Sonnet's own reading of skin tone, against the recorded type.** Sonnet also answered eight skin tone questions on the
397 extra images, one prompt per image; no model uses them. Share affirmed (P(yes) ≥ 0.5) by recorded type
([stress_tone_questions.csv](stress_tone_questions.csv)):

| | I or II (controls) | IV | V | VI |
|---|---|---|---|---|
| Fitzpatrick type I–II? | 93% | 39% | 9% | 0% |
| Fitzpatrick type III–IV? | 9% | 62% | 84% | 88% |
| Fitzpatrick type V–VI? | 0% | 1% | 7% | 14% |
| Monk Skin Tone 1–3? | 98% | 58% | 19% | 5% |
| Monk Skin Tone 4–7? | 2% | 43% | 80% | 92% |
| Monk Skin Tone 8–10? | 0% | 0% | 2% | 4% |
| Read as darker than I–II, dermoscopic | 6% of 79 | 54% of 71 | 91% of 75 | 100% of 83 |
| Read as darker than I–II, clinical photographs | 10% of 21 | 79% of 29 | 91% of 22 | 100% of 17 |

**The reading orders the recorded types well and separates light from darker skin, on dermoscopic images too:** the
rank correlation of the recorded type with P(V–VI) minus P(I–II) is 0.76 (0.79 dermoscopic, 0.72 clinical).
**But it compresses the dark end:** types V and VI are mostly read as III–IV, more so under the dermoscope ("V–VI" is
affirmed on 47% of the 17 type VI clinical photographs and 7% of the 83 dermoscopic images). Caveats: one collection
only, 10 to 24 patients per group, no recorded type III, and the questions feed no model. Asking them on the training
and validation images is on hold until Nicole says so.

## For Nicole to decide

Whether the eight skin tone questions are asked on the training and validation images (about $55; on hold), whether the question of missed cancers on dark skin goes to another data set (PROJECT.md, Plan, item 4), and whether
the type VI dermoscopic signal is worth more images.

## Runs and checks

Runs (labels: `D3_isic10k_train` the 7,000 training images on which everything was fixed; `D5_isic_fitz_stress` the 397
extra benign images; `I1_claude_max` images shrunk only; `Q3_lasso120_10c` the 120 lasso-chosen questions plus the
direct question; `M_topic` one prompt per topic; `ANS_claude_sonnet` Claude Sonnet 5.5; `G1` whole image; `R1` one
replicate):

- [20261203-190042_skintone-stress-manifest](../../outputs/qaemb/runs/20261203-190042_skintone-stress-manifest/report.md): manifest of the 397 images (`957d2abd39a0`).
- [20261204-130033_skintone-stress-sonnet-test5](../../outputs/qaemb/runs/20261204-130033_skintone-stress-sonnet-test5/report.md) and [20261204-131300_skintone-stress-sonnet](../../outputs/qaemb/runs/20261204-131300_skintone-stress-sonnet/report.md): Sonnet's answers to the 397 images (embed `f6fe107e6938`), $15.89 in all, approved by Nicole.
- [20261204-183209_skintone-stress-sonnet-tonequestions-test5](../../outputs/qaemb/runs/20261204-183209_skintone-stress-sonnet-tonequestions-test5/report.md) and [20261204-183436_skintone-stress-sonnet-tonequestions](../../outputs/qaemb/runs/20261204-183436_skintone-stress-sonnet-tonequestions/report.md): Sonnet's answers to the eight skin tone questions on the 397 images (`Q4_skintone8`: Monk Skin Tone 1-3, 4-7, 8-10, Fitzpatrick I-II, III-IV, V-VI, yellow undertone, lighting; embed `aeed8770690d`), $2.53, approved by Nicole in her other session.
- [20261204-184223_isic10k-skintone-case-study-rev4](../../outputs/qaemb/runs/20261204-184223_isic10k-skintone-case-study-rev4/report.md): the case study as reported here; S21 skintone `999fdacb1e09` (version 4), S20 valpage `a7a1d25916d8` (version 5); no API call. It replaces `20261204-182844_isic10k-skintone-case-study-rev3`, `20261204-181236_isic10k-skintone-case-study-rev2`, `20261204-134602_isic10k-skintone-case-study-sonnet` and `20261204-125613_isic10k-skintone-case-study`.
- Not reported any more: Qwen2.5-VL-7B and SkinGPT-R1 also answered the 397 images (`20261203-190808_skintone-stress-qwen`, `20261204-124343_skintone-stress-skingpt`); their answers are kept.

Checks that the analysis did what it should ([checks.json](checks.json)):

- Sensitivity (95.4%) and specificity (55.0%) recomputed on all validation images equal the validation report's.
- No test image is read; the stage stops if one reaches it.
- None of the 397 extra images shares an image, lesion or patient with our set; all are benign; one image per lesion;
  57 patients. The collection's pictures of normal skin were left out.
- Sonnet's answers to the extra images hold the same questions in the same order, with no missing value.
- For every image the intercept plus the contributions gives back the model's own P(malignant); the sum is used only
  as this check and is never shown.
- The tone estimate from 256-pixel thumbnails agrees with the full file on 529 of our images (rank correlation 0.999).
- The page agrees with the tables (`payload_check.json` of S20) and opens in headless Firefox without a script error.

Files: [run.sh](run.sh), [run_stress_sonnet.sh](run_stress_sonnet.sh), and the tables copied from
`outputs/qaemb/skintone/999fdacb1e09/`.
