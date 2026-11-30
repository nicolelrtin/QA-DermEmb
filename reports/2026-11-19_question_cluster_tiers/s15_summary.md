# S15 Qclusters: questions answered alike (or opposite) at |r| >= 0.6, and why

500 questions (clinical and artefact) on 1000 images. Complete linkage on 1 - |r|, cut at |r| = 0.6: every pair inside a cluster correlates at |r| >= 0.6; questions that move against the cluster's central question are reversed before any statistic of the cluster is computed.

Tiers: 1 = every question in the cluster is answered yes (P(yes) >= 0.5) on at least 20 images; 3 = every question on fewer than 10 images, so the agreement can only lie in how firm the 'no' is; 2 = the rest.

## Same prompt or separate prompts

Questions of one topic are asked in one prompt; different topics are separate requests, so a correlation between questions of different topics cannot come from a shared prompt.

| component | control | mean r, same prompt | mean r, separate prompts | pairs at r >= r_min | of which same prompt (base rate) |
|---|---|---|---|---|---|
| judgement | none | 0.308 | 0.072 | 6635 | 26% (5%) |
| judgement | within subtype | 0.301 | 0.071 | 3377 | 41% (5%) |
| judgement | strict | 0.233 | 0.007 | 2473 | 46% (5%) |
| directional | none | 0.615 | 0.121 | 9476 | 44% (5%) |
| directional | within subtype | 0.601 | 0.125 | 5883 | 65% (5%) |
| directional | strict | 0.501 | -0.016 | 3571 | 74% (5%) |
| confidence | none | 0.726 | 0.159 | 9018 | 55% (5%) |
| confidence | within subtype | 0.714 | 0.160 | 6221 | 78% (5%) |
| confidence | strict | 0.615 | -0.027 | 3748 | 94% (5%) |

Stated confidence shared within a prompt: after removing image and question means, the prompt (image x topic) mean explains 58% of the remaining variance, against 8% (95th percentile 9%) with topics reassigned at random. The same for the judgement (ranks of P(yes)): 29%, against 8%.

Graded 'no' or yes/no: of the 5706 pairs from separate prompts at |rho| >= 0.6 (judgement; 807 of them negative, compared with their sign reversed), 94% stay at that level when only the gradation among 'no' answers is kept (P(yes) capped at 0.45) and 1% when only the yes/no split is kept. For the 1228 of them in which both questions have >= 20 'yes' images, median phi 0.21 against median rho 0.69. 91% of answers are below 0.5; 136 questions are never answered yes.

Near-identical wordings (cosine >= 0.82, top share of pairs; these include opposites, so |rho|):

| component | asked | pairs | median abs rho [IQR] | negative | median rho, positive pairs |
|---|---|---|---|---|---|
| judgement | same prompt | 314 | 0.69 [0.43, 0.88] | 37 | 0.72 |
| judgement | separate prompts | 310 | 0.54 [0.30, 0.74] | 56 | 0.58 |
| directional | same prompt | 314 | 0.85 [0.59, 0.97] | 24 | 0.86 |
| directional | separate prompts | 310 | 0.52 [0.30, 0.70] | 60 | 0.57 |
| confidence | same prompt | 314 | 0.89 [0.72, 0.98] | 0 | 0.89 |
| confidence | separate prompts | 310 | 0.37 [0.16, 0.57] | 45 | 0.42 |

Largest |r| after shuffling each question across images: judgement 0.19, directional 0.17, confidence 0.16.

## Clusters

| component | r_min | clusters (2+) | questions in them | 3+ | spanning prompts | largest | tier 1 | tier 2 | tier 3 |
|---|---|---|---|---|---|---|---|---|---|
| judgement | 0.5 | 84 | 454 | 53 | 52 | 28 | 16 | 42 | 26 |
| judgement | 0.6 | 92 | 421 | 59 | 52 | 28 | 19 | 47 | 26 |
| judgement | 0.7 | 98 | 364 | 52 | 44 | 26 | 25 | 41 | 32 |
| directional | 0.5 | 71 | 474 | 51 | 42 | 48 | 19 | 38 | 14 |
| directional | 0.6 | 83 | 457 | 56 | 37 | 48 | 21 | 42 | 20 |
| directional | 0.7 | 89 | 419 | 57 | 30 | 48 | 22 | 42 | 25 |
| confidence | 0.5 | 62 | 453 | 39 | 20 | 63 | 20 | 34 | 8 |
| confidence | 0.6 | 68 | 427 | 41 | 10 | 48 | 19 | 36 | 13 |
| confidence | 0.7 | 70 | 396 | 41 | 6 | 48 | 19 | 33 | 18 |

Main component (judgement) at |r| >= 0.6, by tier:

| tier | clusters | questions | spanning prompts | with reversed members | median AUROC, malignant vs benign |
|---|---|---|---|---|---|
| 1 | 19 | 69 | 16 | 6 | 0.56 |
| 2 | 47 | 249 | 32 | 2 | 0.59 |
| 3 | 26 | 103 | 4 | 0 | 0.54 |

Pairs inside clusters whose sign disagrees with the cluster's direction: 0.

Clusters spanning prompts that hold under every check (judgement), over the grid of criteria: 17 to 49 (10 to 40 of clinical questions only). Pairs of clusters that mirror each other (mean rho <= -0.5, after reversing opposite members): 31. By tier, over the same grid: tier 1 11 to 16, tier 2 6 to 29, tier 3 0 to 4.

Split-half agreement (adjusted Rand index, disjoint halves of the images): judgement 0.72 (0.60 to 0.81); directional 0.81 (0.76 to 0.85); confidence 0.89 (0.79 to 0.94).

## Largest clusters spanning prompts, tiers 1 and 2 (judgement)

- **Tier 1, 9 questions, 4 topics, 0 reversed, yes on 66 to 691 images** (min |r| 0.63, within subtype 0.786, graded no only 0.708, impression removed 0.601, strict 0.761, stability 0.931, wording cosine 0.713, 20 of 36 pairs from separate prompts and not rewordings): Is at least one major 7-point checklist criterion present?; Does the lesion score 3 or more on the revised 7-point checklist?; Is colour variance inside the lesion high?; Is the lesion colour heterogeneous?; Is colour asymmetry within the lesion high?; Is colour variegation present across the lesion?; ...
- **Tier 1, 7 questions, 4 topics, 2 reversed, yes on 81 to 969 images** (min |r| 0.676, within subtype 0.785, graded no only 0.633, impression removed 0.696, strict 0.74, stability 0.904, wording cosine 0.772, 15 of 21 pairs from separate prompts and not rewordings): (reversed) Does the image field of view include surrounding skin beyond the lesion?; (reversed) Is the lesion's appearance dominated by one compact region?; Is the lesion too large to fit within the dermatoscope aperture?; Does the lesion touch the image edge?; Does the lesion bounding box cover most of the image?; Does the lesion occupy more than half of the image area?; ...
- **Tier 1, 6 questions, 4 topics, 3 reversed, yes on 138 to 709 images** (min |r| 0.708, within subtype 0.812, graded no only 0.66, impression removed 0.645, strict 0.802, stability 0.995, wording cosine 0.776, 11 of 15 pairs from separate prompts and not rewordings): Does the lesion have a hazy (ill-defined) border?; (reversed) Does the lesion have a sharply demarcated border?; Is the lesion border low in contrast with the surrounding skin?; (reversed) Is the lesion colour distinct from the surrounding skin colour?; (reversed) Is the lesion clearly separable from the background for segmentation?; Is the lesion border impossible to delineate (not segmentable)?
- **Tier 1, 5 questions, 3 topics, 2 reversed, yes on 76 to 667 images** (min |r| 0.647, within subtype 0.79, graded no only 0.668, impression removed 0.813, strict 0.795, stability 0.998, wording cosine 0.752, 6 of 10 pairs from separate prompts and not rewordings): (reversed) Are the pigmented macules non-hairy?; (reversed) Is the lesion unobstructed by hair, clothing or body folds?; Does hair obscure part of the lesion?; Is hair present?; Are many thin hairs crossing the lesion?
- **Tier 1, 4 questions, 2 topics, 0 reversed, yes on 92 to 231 images** (min |r| 0.764, within subtype 0.785, graded no only 0.815, impression removed 0.707, strict 0.742, stability 0.973, wording cosine 0.662, 4 of 6 pairs from separate prompts and not rewordings): Is the lesion located on the head or neck?; Is the lesion located on the face?; Are red areas (diffuse vascular redness) visible on the facial skin?; Is facial skin texture uneven?
- **Tier 1, 4 questions, 3 topics, 0 reversed, yes on 404 to 741 images** (min |r| 0.799, within subtype 0.846, graded no only 0.716, impression removed 0.813, strict 0.841, stability 1.0, wording cosine 0.818, 3 of 6 pairs from separate prompts and not rewordings): Is the lesion border irregular?; Is the lesion outline asymmetric?; Does the lesion border contain notches or indentations?; Is the lesion border perimeter long relative to the lesion area?
- **Tier 1, 3 questions, 2 topics, 0 reversed, yes on 82 to 476 images** (min |r| 0.657, within subtype 0.772, graded no only 0.671, impression removed 0.794, strict 0.767, stability 0.997, wording cosine 0.689, 2 of 3 pairs from separate prompts and not rewordings): Is the background skin texture prominent?; Are wrinkles closely spaced (short wrinkle pitch)?; Is a network of skin furrows and ridges visible on the surrounding skin?
- **Tier 1, 3 questions, 3 topics, 1 reversed, yes on 80 to 715 images** (min |r| 0.778, within subtype 0.818, graded no only 0.733, impression removed 0.807, strict 0.807, stability 1.0, wording cosine 0.738, 2 of 3 pairs from separate prompts and not rewordings): Is the lesion's minor-axis diameter greater than 6 mm?; Is the lesion diameter larger than 6 mm?; (reversed) Is the lesion small enough that a coarse attention map could not localise it within the image?
- **Tier 1, 3 questions, 3 topics, 1 reversed, yes on 21 to 415 images** (min |r| 0.692, within subtype 0.675, graded no only 0.706, impression removed 0.319, strict 0.71, stability 0.8, wording cosine 0.773, 3 of 3 pairs from separate prompts and not rewordings): Is dark brown or black colour present in the lesion?; Is the lesion so heavily pigmented that vessels are hidden?; (reversed) Is the blue-yellow (b*) contrast between lesion and surrounding skin low?
- **Tier 1, 3 questions, 2 topics, 0 reversed, yes on 236 to 474 images** (min |r| 0.696, within subtype 0.75, graded no only 0.742, impression removed 0.732, strict 0.718, stability 0.99, wording cosine 0.593, 2 of 3 pairs from separate prompts and not rewordings): Are two or more different artefact types present in the image?; Do the image borders contain non-lesion content such as frames or text?; Is there a source tag or watermark in the image that could act as a 'Clever Hans' cue?
- **Tier 1, 3 questions, 3 topics, 0 reversed, yes on 41 to 654 images** (min |r| 0.707, within subtype 0.69, graded no only 0.71, impression removed 0.411, strict 0.682, stability 0.538, wording cosine 0.752, 3 of 3 pairs from separate prompts and not rewordings): Is dyspigmentation visible?; Is a pseudonetwork (pigmentation interrupted by follicular openings) present?; Is a honeycomb pigmentation pattern present?
- **Tier 1, 2 questions, 2 topics, 0 reversed, yes on 212 to 282 images** (min |r| 0.656, within subtype 0.659, graded no only 0.638, impression removed 0.645, strict 0.626, stability 1.0, wording cosine 0.771, 1 of 1 pairs from separate prompts and not rewordings): Was the image taken with cross-polarized lighting?; Was the image taken with polarized dermoscopy?
- **Tier 1, 2 questions, 2 topics, 0 reversed, yes on 169 to 305 images** (min |r| 0.655, within subtype 0.663, graded no only 0.62, impression removed 0.626, strict 0.65, stability 0.7, wording cosine 0.898, 0 of 1 pairs from separate prompts and not rewordings): Is the lesion outline approximately circular?; Does the lesion have a well-defined edge and a round or oval outline?
- **Tier 1, 2 questions, 2 topics, 0 reversed, yes on 399 to 826 images** (min |r| 0.708, within subtype 0.711, graded no only 0.42, impression removed 0.697, strict 0.707, stability 1.0, wording cosine 0.689, 1 of 1 pairs from separate prompts and not rewordings): Are strong edges present outside the lesion?; Is background noise present around the lesion region of interest?
- **Tier 1, 2 questions, 2 topics, 1 reversed, yes on 37 to 861 images** (min |r| 0.686, within subtype 0.678, graded no only 0.571, impression removed 0.597, strict 0.478, stability 1.0, wording cosine 0.814, 1 of 1 pairs from separate prompts and not rewordings): Is the image a lesion crop extracted from a total-body photograph?; (reversed) Is the image a dermoscopic (dermatoscopic) image?
