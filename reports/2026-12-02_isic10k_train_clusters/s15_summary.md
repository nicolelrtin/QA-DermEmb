# S15 Qclusters: questions answered alike (or opposite) at |r| >= 0.6, and why

120 questions (clinical and artefact) on 7000 images. Complete linkage on 1 - |r|, cut at |r| = 0.6: every pair inside a cluster correlates at |r| >= 0.6; questions that move against the cluster's central question are reversed before any statistic of the cluster is computed.

Tiers: 1 = every question in the cluster is answered yes (P(yes) >= 0.5) on at least 140 images (2% of the images); 3 = every question on fewer than 70 images (1%), so the agreement can only lie in how firm the 'no' is; 2 = the rest.

## Same prompt or separate prompts

Questions of one topic are asked in one prompt; different topics are separate requests, so a correlation between questions of different topics cannot come from a shared prompt.

| component | control | mean r, same prompt | mean r, separate prompts | pairs at r >= r_min | of which same prompt (base rate) |
|---|---|---|---|---|---|
| judgement | none | 0.304 | 0.090 | 397 | 18% (4%) |
| judgement | within subtype | 0.269 | 0.085 | 175 | 26% (4%) |
| judgement | strict | 0.168 | 0.014 | 110 | 32% (4%) |
| directional | none | 0.401 | 0.118 | 517 | 21% (4%) |
| directional | within subtype | 0.367 | 0.107 | 215 | 34% (4%) |
| directional | strict | 0.239 | 0.006 | 112 | 43% (4%) |
| confidence | none | 0.528 | 0.156 | 387 | 40% (4%) |
| confidence | within subtype | 0.502 | 0.129 | 157 | 82% (4%) |
| confidence | strict | 0.365 | -0.020 | 74 | 93% (4%) |

Stated confidence shared within a prompt: after removing image and question means, the prompt (image x topic) mean explains 60% of the remaining variance, against 27% (95th percentile 30%) with topics reassigned at random. The same for the judgement (ranks of P(yes)): 45%, against 27%.

Graded 'no' or yes/no: of the 368 pairs from separate prompts at |rho| >= 0.6 (judgement; 43 of them negative, compared with their sign reversed), 89% stay at that level when only the gradation among 'no' answers is kept (P(yes) capped at 0.45) and 1% when only the yes/no split is kept. For the 222 of them in which both questions have >= 140 'yes' images, median phi 0.19 against median rho 0.69. 87% of answers are below 0.5; 5 questions are never answered yes.

Near-identical wordings (cosine >= 0.82, top share of pairs; these include opposites, so |rho|):

| component | asked | pairs | median abs rho [IQR] | negative | median rho, positive pairs |
|---|---|---|---|---|---|
| judgement | same prompt | 12 | 0.60 [0.38, 0.73] | 1 | 0.59 |
| judgement | separate prompts | 24 | 0.60 [0.22, 0.75] | 2 | 0.63 |
| directional | same prompt | 12 | 0.67 [0.43, 0.85] | 2 | 0.70 |
| directional | separate prompts | 24 | 0.58 [0.23, 0.78] | 3 | 0.64 |
| confidence | same prompt | 12 | 0.77 [0.64, 0.88] | 0 | 0.77 |
| confidence | separate prompts | 24 | 0.45 [0.24, 0.57] | 4 | 0.49 |

Largest |r| after shuffling each question across images: judgement 0.05, directional 0.05, confidence 0.06.

## Clusters

| component | r_min | clusters (2+) | questions in them | 3+ | spanning prompts | largest | tier 1 | tier 2 | tier 3 |
|---|---|---|---|---|---|---|---|---|---|
| judgement | 0.5 | 32 | 101 | 17 | 26 | 9 | 8 | 18 | 6 |
| judgement | 0.6 | 33 | 92 | 16 | 25 | 6 | 11 | 16 | 6 |
| judgement | 0.7 | 28 | 69 | 8 | 20 | 6 | 14 | 12 | 2 |
| directional | 0.5 | 29 | 103 | 18 | 22 | 9 | 8 | 14 | 7 |
| directional | 0.6 | 31 | 94 | 15 | 19 | 6 | 10 | 14 | 7 |
| directional | 0.7 | 34 | 84 | 12 | 17 | 5 | 14 | 14 | 6 |
| confidence | 0.5 | 26 | 96 | 14 | 8 | 11 | 8 | 14 | 4 |
| confidence | 0.6 | 29 | 87 | 8 | 6 | 9 | 10 | 13 | 6 |
| confidence | 0.7 | 22 | 62 | 7 | 4 | 8 | 8 | 8 | 6 |

Main component (judgement) at |r| >= 0.6, by tier:

| tier | clusters | questions | spanning prompts | with reversed members | median AUROC, malignant vs benign |
|---|---|---|---|---|---|
| 1 | 11 | 30 | 10 | 2 | 0.61 |
| 2 | 16 | 50 | 12 | 0 | 0.66 |
| 3 | 6 | 12 | 3 | 0 | 0.57 |

Pairs inside clusters whose sign disagrees with the cluster's direction: 0.

Clusters spanning prompts that hold under every check (judgement), over the grid of criteria: 16 to 25 (16 to 25 of clinical questions only). Pairs of clusters that mirror each other (mean rho <= -0.5, after reversing opposite members): 10. By tier, over the same grid: tier 1 8 to 10, tier 2 6 to 12, tier 3 2 to 3.

Split-half agreement (adjusted Rand index, disjoint halves of the images): judgement 0.79 (0.60 to 0.99); directional 0.85 (0.64 to 0.97); confidence 0.88 (0.80 to 1.00).

## Largest clusters spanning prompts, tiers 1 and 2 (judgement)

- **Tier 1, 5 questions, 3 topics, 0 reversed, yes on 306 to 2264 images** (min |r| 0.698, within subtype 0.731, graded no only 0.82, impression removed 0.615, strict 0.678, stability 0.833, wording cosine 0.708, 7 of 10 pairs from separate prompts and not rewordings): Is the lesion a plaque?; Are white scales present on an inflamed plaque?; Are well-demarcated, scaly erythematous plaques present?; Is pink-red the predominant colour of a keratinizing lesion?; Does the lesion appear as an erythematous plaque or patch?
- **Tier 1, 4 questions, 4 topics, 0 reversed, yes on 233 to 1978 images** (min |r| 0.737, within subtype 0.694, graded no only 0.801, impression removed 0.42, strict 0.633, stability 0.995, wording cosine 0.73, 5 of 6 pairs from separate prompts and not rewordings): Does the skin surface appear rough?; Are whitish scales present (a correlate of hyperkeratosis)?; Is prominent hyperkeratosis present?; Does a thick keratin layer make the lesion surface look white or opaque?
- **Tier 1, 3 questions, 3 topics, 0 reversed, yes on 926 to 3656 images** (min |r| 0.665, within subtype 0.688, graded no only 0.612, impression removed 0.276, strict 0.68, stability 1.0, wording cosine 0.726, 3 of 3 pairs from separate prompts and not rewordings): Does the lesion score 3 or more on the revised 7-point checklist?; Can the lesion be described by plain clinical concepts such as asymmetry, irregular border or multiple colours?; Is colour variance inside the lesion high?
- **Tier 1, 3 questions, 3 topics, 0 reversed, yes on 1927 to 2601 images** (min |r| 0.689, within subtype 0.679, graded no only 0.701, impression removed 0.569, strict 0.65, stability 1.0, wording cosine 0.541, 3 of 3 pairs from separate prompts and not rewordings): Are signs of chronic sun damage visible around the lesions?; Does the image contain visible demographic cues (e.g., age-related skin changes) that a model could exploit?; Is epidermal pigmentation visibly heterogeneous across the normal skin?
- **Tier 1, 3 questions, 2 topics, 0 reversed, yes on 330 to 3790 images** (min |r| 0.785, within subtype 0.741, graded no only 0.789, impression removed 0.615, strict 0.738, stability 1.0, wording cosine 0.795, 1 of 3 pairs from separate prompts and not rewordings): Does the lesion resemble a vascular lesion?; Does the lesion look like a vascular neoplasm (uniform red to purple colour)?; Is the lesion redder than the surrounding skin, suggesting higher haemoglobin content?
- **Tier 1, 2 questions, 2 topics, 0 reversed, yes on 614 to 3325 images** (min |r| 0.772, within subtype 0.749, graded no only 0.687, impression removed 0.718, strict 0.699, stability 1.0, wording cosine 0.663, 1 of 1 pairs from separate prompts and not rewordings): Are wrinkles closely spaced (short wrinkle pitch)?; Is the background skin texture prominent?
- **Tier 1, 2 questions, 2 topics, 0 reversed, yes on 253 to 768 images** (min |r| 0.74, within subtype 0.636, graded no only 0.737, impression removed 0.506, strict 0.595, stability 0.92, wording cosine 0.664, 1 of 1 pairs from separate prompts and not rewordings): Is citrine (yellowish, thickened) skin visible?; Is a yellow or yellow-white structureless area present in the lesion?
- **Tier 1, 2 questions, 2 topics, 1 reversed, yes on 3941 to 5599 images** (min |r| 0.754, within subtype 0.67, graded no only 0.255, impression removed 0.305, strict 0.658, stability 1.0, wording cosine 0.777, 1 of 1 pairs from separate prompts and not rewordings): Is the intensity variance inside the lesion higher than in the surrounding skin?; (reversed) Is the blue-yellow (b*) contrast between lesion and surrounding skin low?
- **Tier 1, 2 questions, 2 topics, 0 reversed, yes on 199 to 3591 images** (min |r| 0.687, within subtype 0.639, graded no only 0.576, impression removed 0.505, strict 0.629, stability 1.0, wording cosine 0.856, 0 of 1 pairs from separate prompts and not rewordings): Does the lesion have a scalloped border?; Does the lesion border contain notches or indentations?
- **Tier 1, 2 questions, 2 topics, 1 reversed, yes on 984 to 2073 images** (min |r| 0.781, within subtype 0.76, graded no only 0.767, impression removed 0.656, strict 0.751, stability 1.0, wording cosine 0.784, 1 of 1 pairs from separate prompts and not rewordings): Does the lesion have a sharply demarcated border?; (reversed) Is the lesion border impossible to delineate (not segmentable)?
- **Tier 2, 6 questions, 5 topics, 0 reversed, yes on 4 to 1905 images** (min |r| 0.706, within subtype 0.71, graded no only 0.778, impression removed 0.55, strict 0.575, stability 0.73, wording cosine 0.76, 13 of 15 pairs from separate prompts and not rewordings): Is a pinkish-white area present?; Are whitish structureless areas present?; Are white structureless areas present (a correlate of dermal fibrosis)?; Do shiny white structures coincide with hypopigmented lines in the lesion?; Are shiny white structures present?; Are shiny white clods present in the lesion?
- **Tier 2, 4 questions, 4 topics, 0 reversed, yes on 63 to 5598 images** (min |r| 0.636, within subtype 0.641, graded no only 0.605, impression removed 0.285, strict 0.646, stability 0.867, wording cosine 0.697, 6 of 6 pairs from separate prompts and not rewordings): Are fine parallel lines present in a flat brown lesion?; Is light brown colour present in the lesion?; Is dyspigmentation visible?; Is structureless pigmentation present in a scaly patch?
- **Tier 2, 4 questions, 2 topics, 0 reversed, yes on 38 to 3486 images** (min |r| 0.631, within subtype 0.671, graded no only 0.751, impression removed 0.424, strict 0.604, stability 0.967, wording cosine 0.615, 3 of 6 pairs from separate prompts and not rewordings): Is the skin immediately surrounding the lesion erythematous?; Is a vascular blush (pink veil) present?; Are vessels seen on a milky-red background?; Are vessels poorly focused (blurred), suggesting a deep location?
- **Tier 2, 4 questions, 4 topics, 0 reversed, yes on 12 to 501 images** (min |r| 0.691, within subtype 0.676, graded no only 0.796, impression removed 0.469, strict 0.616, stability 0.94, wording cosine 0.694, 5 of 6 pairs from separate prompts and not rewordings): Does the lesion present as an ulcer without a raised border?; Is the lesion an erythematous crateriform nodule with central ulceration?; Is the lesion a pinkish, soft papule or nodule?; Does a pink nodule lack any pigmented structures?
- **Tier 2, 3 questions, 3 topics, 0 reversed, yes on 25 to 370 images** (min |r| 0.67, within subtype 0.742, graded no only 0.732, impression removed 0.645, strict 0.714, stability 0.987, wording cosine 0.69, 3 of 3 pairs from separate prompts and not rewordings): Are blue, black and grey dots present together?; Is grey colour present in the lesion?; Are blue-grey or black ovoid nests of varying size present (correlates of dermal tumour islands)?
