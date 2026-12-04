# S17 Dxclusters: clusters of questions that distinguish the ten subtypes

120 questions on 7000 training images. Clusters as in S15 (Spearman's rho on the yes/no judgement, complete linkage on 1 - |rho|), main cut |rho| = 0.6: 33 clusters holding 92 questions, and 28 questions that join no cluster. Members that move against a cluster's central question are reversed before anything is computed.

The numbers below come from the training images only. The AUROC and ridge lines select on the diagnosis with these same images, and the questions were already chosen by the lasso for the ten subtypes on the beta images, so the shortened list is a proposal to be confirmed on the validation images.

## Checks that the analysis did what it should

- The clusters at |rho| = 0.6 are the same as S15's, member for member and direction for direction: yes.
- Pairs inside a cluster whose direction contradicts the cluster's, after reversing the opposite members: 0 at |rho| = 0.4, 0 at |rho| = 0.5, 0 at |rho| = 0.6, 0 at |rho| = 0.7, 0 at |rho| = 0.8. Any value above 0 would mean the reversals are inconsistent.
- Chance level of the correlations (from S15): after shuffling each question's answers across images the largest |rho| between any two questions is 0.05, far below the cut.
- Stability of the clustering (from S15): two disjoint halves of the images give clusterings that agree with an adjusted Rand index of 0.79 on average (0.60 to 0.99; 1 = identical, 0 = chance).
- Same prompt (from S15): 18% of the question pairs at rho >= 0.6 were asked in the same prompt, against 4% of all pairs. The per-cluster share is in clusters.csv.
- AUROC with the subtype labels shuffled across images (200 shuffles): mean 0.500, mean distance from 0.5 0.011, largest distance in any cluster and subtype 0.115; a cluster's best subtype reaches 0.054 from 0.5 in 5% of shuffles. Real distances have to be read against these.
- The AUROC routine agrees with scikit-learn to within 2.2e-16.
- Ridge coefficients: S10's ten-subtype model on the Directional Score, fitted on all 7000 training images (lambda 33); all 120 questions have coefficients, and each question's ten coefficients sum to 2.4e-13 at most (they should sum to zero). These are all-train coefficients: S10 does not keep the coefficients of its cross-validation fits.
- Images read: split ['train'] only. No validation or test image enters this stage.
- Best subtype in two halves: across 50 splits of the images into disjoint halves, the median cluster names the same best subtype in both halves in 100% of splits (per cluster in clusters.csv).

## Results

### The clusters at |rho| = 0.6

Of the 33 clusters, 6 are set aside because no member is answered "yes" on at least 1% of the images (70 images): their agreement can only lie in how firmly the model says "no". In 20 clusters at least two members reach that line.

How to read the columns: AUROC is the cluster's score for one subtype against the other nine; 0.5 means no separation, above 0.5 the cluster is higher in that subtype (in the direction of its central question), below 0.5 lower. Gap is how much further from 0.5 the best subtype is than the second best. Overlap is the share of images where a second member agrees, given that one member is answered "yes"; the value in brackets is what unrelated questions would give. Ridge is the total of the summed coefficients over the ten subtypes; a single question has a median of 1.09.

| cluster | questions | central question | best subtype | AUROC | gap | yes rate (highest, second) | overlap (expected) | phi | ridge | on the list |
|---|---|---|---|---|---|---|---|---|---|---|
| 27 | 3 | Does the lesion look like a vascular neoplasm (uniform red to purple colour)? | benign vascular (higher) | 0.926 | 0.129 | 54.1%, 6.7% | 0.63 (0.22) | 0.40 | 2.85 | yes |
| 6 | 4 | Is light brown colour present in the lesion? | benign vascular (lower) | 0.112 | 0.087 | 80.0%, 56.2% | 0.42 (0.31) | 0.23 | 2.71 | no |
| 14 | 4 | Is prominent hyperkeratosis present? | benign melanocytic (lower) | 0.122 | 0.064 | 28.3%, 23.1% | 0.57 (0.15) | 0.41 | 1.97 | yes |
| 17 | 6 | Are shiny white structures present? | benign melanocytic (lower) | 0.130 | 0.121 | 27.2%, 20.6% | 0.35 (0.10) | 0.42 | 2.14 | no |
| 13 | 2 | Is citrine (yellowish, thickened) skin visible? | benign melanocytic (lower) | 0.136 | 0.114 | 11.0%, 3.6% | 0.52 (0.07) | 0.42 | 2.00 | yes |
| 25 | 2 | Are café-au-lait macules visible? | benign vascular (lower) | 0.140 | 0.082 | 18.4%, 0.1% | 0.00 (0.00) | n/a | 1.96 | no |
| 22 | 5 | Are well-demarcated, scaly erythematous plaques present? | benign melanocytic (lower) | 0.142 | 0.045 | 32.3%, 9.8% | 0.56 (0.12) | 0.44 | 2.30 | yes |
| 5 | 2 | Are brown dots present in the lesion? | benign vascular (lower) | 0.144 | 0.108 | 11.6%, 0.7% | 0.05 (0.01) | n/a | 1.78 | no |
| 7 | 2 | Are reticular or parallel brown lines present on facial skin? | benign vascular (lower) | 0.151 | 0.082 | 0.9%, 0.0% | n/a (n/a) | n/a | 1.26 | set aside |
| 16 | 3 | Is the plaque atrophic and depigmented? | benign melanocytic (lower) | 0.155 | 0.136 | 1.2%, 0.4% | 0.11 (0.00) | n/a | 1.39 | no |
| 15 | 2 | Are follicular plugs present in a flat, scaly lesion on sun-damaged skin? | benign vascular (lower) | 0.159 | 0.020 | 0.5%, 0.2% | n/a (n/a) | n/a | 1.15 | set aside |
| 26 | 4 | Is the lesion an erythematous crateriform nodule with central ulceration? | benign melanocytic (lower) | 0.162 | 0.057 | 7.2%, 3.5% | 0.20 (0.03) | 0.25 | 2.09 | no |
| 8 | 2 | Are solar lentigines visible? | benign vascular (lower) | 0.178 | 0.106 | 14.0%, 0.6% | 0.03 (0.01) | n/a | 1.29 | no |
| 28 | 2 | Is the lesion polypoid or pedunculated? | benign vascular (higher) | 0.822 | 0.121 | 0.7%, 0.2% | n/a (n/a) | n/a | 1.68 | set aside |
| 10 | 3 | Does the image contain visible demographic cues (e.g., age-related skin changes) that a model could exploit? | benign melanocytic (lower) | 0.182 | 0.044 | 37.2%, 35.1% | 0.71 (0.33) | 0.56 | 3.28 | yes |
| 23 | 4 | Are vessels seen on a milky-red background? | benign melanocytic (lower) | 0.189 | 0.042 | 49.8%, 13.1% | 0.30 (0.15) | 0.21 | 2.28 | no |
| 4 | 3 | Can the lesion be described by plain clinical concepts such as asymmetry, irregular border or multiple colours? | malignant melanocytic (higher) | 0.810 | 0.175 | 52.2%, 19.4% | 0.64 (0.28) | 0.46 | 2.22 | yes |
| 11 | 3 | Is a red structureless zone interrupted by follicular openings present? | benign melanocytic (lower) | 0.191 | 0.051 | 3.4%, 2.2% | 0.23 (0.02) | 0.42 | 2.07 | no |
| 19 | 4 | Do the naevi visible in the image share a predominantly reticular pattern? | benign melanocytic (higher) | 0.800 | 0.019 | 2.9%, 2.7% | 0.04 (0.01) | 0.08 | 2.69 | no |
| 18 | 3 | Is a grey-white structureless zone present in the lesion? | benign melanocytic (lower) | 0.203 | 0.132 | 4.8%, 3.8% | 0.35 (0.03) | 0.30 | 1.23 | no |
| 12 | 2 | Are vessels arranged in a reticular (net-like) pattern? | benign melanocytic (lower) | 0.213 | 0.066 | 2.4%, 2.0% | 0.16 (0.02) | 0.14 | 2.04 | no |
| 20 | 3 | Is a congenital-appearing naevus visible in the image? | malignant melanocytic (higher) | 0.779 | 0.016 | 25.8%, 0.4% | 0.01 (0.00) | n/a | 1.67 | no |
| 31 | 2 (1 reversed) | Does the lesion have a sharply demarcated border? | benign vascular (higher) | 0.778 | 0.098 | 29.6%, 14.1% | 0.99 (0.78) | 0.26 | 1.31 | no |
| 30 | 2 | Does the lesion have a scalloped border? | malignant melanocytic (higher) | 0.762 | 0.061 | 51.3%, 2.8% | 0.52 (0.27) | 0.16 | 1.55 | yes |
| 24 | 3 | Are red dots and globules present? | benign melanocytic (lower) | 0.249 | 0.000 | 5.7%, 4.5% | 0.27 (0.04) | 0.23 | 2.79 | no |
| 3 | 3 | Is grey colour present in the lesion? | malignant melanocytic (higher) | 0.746 | 0.140 | 5.3%, 1.3% | 0.23 (0.02) | 0.28 | 1.39 | no |
| 2 | 2 | Are spoke-wheel areas present? | malignant melanocytic (higher) | 0.735 | 0.072 | 0.2%, 0.0% | n/a (n/a) | n/a | 1.66 | set aside |
| 29 | 2 (1 reversed) | Is the intensity variance inside the lesion higher than in the surrounding skin? | indeterminate epidermal (lower) | 0.266 | 0.000 | 80.0%, 56.3% | 0.44 (0.32) | 0.39 | 2.36 | no |
| 21 | 2 | Is the lesion located on the back? | indeterminate epidermal (lower) | 0.298 | 0.035 | 45.4%, 0.4% | 0.01 (0.00) | n/a | 0.98 | no |
| 1 | 2 | Is the lesion texture coarse rather than fine? | benign melanocytic (lower) | 0.324 | 0.003 | 19.0%, 0.3% | 0.01 (0.00) | n/a | 2.16 | no |
| 9 | 2 | Are wrinkles closely spaced (short wrinkle pitch)? | indeterminate epidermal (higher) | 0.674 | 0.015 | 47.5%, 8.8% | 0.58 (0.28) | 0.31 | 1.22 | no |
| 32 | 2 | Is the lesion on a less pigmented acral site of a person with dark skin? | malignant melanocytic (higher) | 0.602 | 0.025 | 0.0%, 0.0% | n/a (n/a) | n/a | 1.28 | set aside |
| 33 | 2 | Is the skin in the image dark (a group where diagnostic accuracy is lower)? | benign melanocytic (lower) | 0.400 | 0.021 | 0.3%, 0.0% | n/a (n/a) | n/a | 1.47 | set aside |

In 26 of 33 clusters the summed ridge coefficient for the best subtype has the same direction as the AUROC (positive where the cluster is higher in the subtype). Ridge weighs each question given all the others, so disagreement is possible and is not an error.

### The shortened list

Lines at the default setting: |rho| >= 0.6; best subtype's AUROC at least 0.15 from 0.5 (at or above 0.65, or at or below 0.35); at least two members each affirmed on 2% of the images or more; yes/no overlap at least 0.5; summed ridge weight at least 1.5. 7 of 33 clusters pass ([shortlist.csv](shortlist.csv), with every member question in full).

- **Cluster 14, benign melanocytic (lower), AUROC 0.122** (highest in malignant epidermal 0.814, lowest in benign melanocytic 0.122; overlap 0.57 against 0.15 expected; ridge 1.97): Does the skin surface appear rough?; Are whitish scales present (a correlate of hyperkeratosis)?; Is prominent hyperkeratosis present?; Does a thick keratin layer make the lesion surface look white or opaque?
- **Cluster 13, benign melanocytic (lower), AUROC 0.136** (highest in malignant epidermal 0.750, lowest in benign melanocytic 0.136; overlap 0.52 against 0.07 expected; ridge 2.00): Is citrine (yellowish, thickened) skin visible?; Is a yellow or yellow-white structureless area present in the lesion?
- **Cluster 22, benign melanocytic (lower), AUROC 0.142** (highest in malignant epidermal 0.814, lowest in benign melanocytic 0.142; overlap 0.56 against 0.12 expected; ridge 2.30): Is the lesion a plaque?; Are white scales present on an inflamed plaque?; Are well-demarcated, scaly erythematous plaques present?; Is pink-red the predominant colour of a keratinizing lesion?; Does the lesion appear as an erythematous plaque or patch?
- **Cluster 10, benign melanocytic (lower), AUROC 0.182** (highest in indeterminate epidermal 0.742, lowest in benign melanocytic 0.182; overlap 0.71 against 0.33 expected; ridge 3.28): Are signs of chronic sun damage visible around the lesions?; Does the image contain visible demographic cues (e.g., age-related skin changes) that a model could exploit?; Is epidermal pigmentation visibly heterogeneous across the normal skin?
- **Cluster 27, benign vascular (higher), AUROC 0.926** (highest in benign vascular 0.926, lowest in flat melanotic pigmentation 0.202; overlap 0.63 against 0.22 expected; ridge 2.85): Does the lesion resemble a vascular lesion?; Does the lesion look like a vascular neoplasm (uniform red to purple colour)?; Is the lesion redder than the surrounding skin, suggesting higher haemoglobin content?
- **Cluster 4, malignant melanocytic (higher), AUROC 0.810** (highest in malignant melanocytic 0.810, lowest in indeterminate epidermal 0.365; overlap 0.64 against 0.28 expected; ridge 2.22): Does the lesion score 3 or more on the revised 7-point checklist?; Can the lesion be described by plain clinical concepts such as asymmetry, irregular border or multiple colours?; Is colour variance inside the lesion high?
- **Cluster 30, malignant melanocytic (higher), AUROC 0.762** (highest in malignant melanocytic 0.762, lowest in malignant adnexal follicular 0.326; overlap 0.52 against 0.27 expected; ridge 1.55): Does the lesion have a scalloped border?; Does the lesion border contain notches or indentations?

Over the grid of lines (324 settings; [survivors_grid.csv](survivors_grid.csv)) between 1 and 15 clusters survive (median 6). Holding the other lines at their default:

| line varied | values | clusters surviving |
|---|---|---|
| cut on absolute rho | 0.5, 0.6, 0.7 | 5, 7, 8 |
| AUROC distance from 0.5 | 0.1, 0.15, 0.2, 0.25 | 7, 7, 7, 7 |
| yes rate of two members | 0.01, 0.02, 0.05 | 7, 7, 5 |
| yes/no overlap | 0.3, 0.5, 0.7 | 11, 7, 1 |
| summed ridge weight | 0, 1.5, 2 | 9, 7, 5 |

### Rarely affirmed questions ("rare yes")

Band: answered "yes" on at least 30 images but on fewer than 5% of them (at most 349 of 7000). 35 questions and 12 clusters fall in it ([rare_yes.csv](rare_yes.csv)). We call the association strong when at least 60% of the "yes" images lie inside an often-affirmed partner and that is at least 40 percentage points more than the partner's own share of all images, or when one subtype holds at least 40% of the "yes" images and at least 3 times its share of all images. 30 are strong by one or both (25 by partner, 15 by subtype, 10 by both; those by both are listed first).

| question or cluster | yes images | partner (share of its yes inside; partner's share of all images) | top subtype (share of its yes; base share; ratio) |
|---|---|---|---|
| Does the lesion look like a vascular neoplasm (uniform red to purple colour)? | 330 | cluster 27: Does the lesion resemble a vascular lesion?; Does the lesion look like a vascular neoplasm (uniform red to purple col... (92%; 6%) | benign vascular (84%; 6.1%; 13.6) |
| Is a grey-white structureless zone present in the lesion? | 118 | cluster 4: Does the lesion score 3 or more on the revised 7-point checklist?; Can the lesion be described by plain clinical conce... (91%; 21%) | malignant melanocytic (58%; 15.1%; 3.9) |
| Is prominent hyperkeratosis present? | 233 | cluster 14: Does the skin surface appear rough?; Are whitish scales present (a correlate of hyperkeratosis)?; Is prominent hyper... (94%; 18%) | malignant epidermal (55%; 15.1%; 3.7) |
| Does the lesion appear as a pigmented nodule? | 52 | cluster 31: Does the lesion have a sharply demarcated border?; (reversed) Is the lesion border impossible to delineate (not segme... (71%; 14%) | benign vascular (54%; 6.1%; 8.8) |
| cluster 18: Are regression structures present?; Is a grey-white structureless zone present in the lesion?; Is a central scar-like area present? | 159 | cluster 4: Does the lesion score 3 or more on the revised 7-point checklist?; Can the lesion be described by plain clinical conce... (82%; 21%) | malignant melanocytic (53%; 15.1%; 3.5) |
| Are brown globules arranged in a patchy distribution? | 46 | cluster 5: Are brown dots present in the lesion?; Are brown globules arranged in a patchy distribution? (without this question) (96%; 12%) | benign melanocytic (52%; 15.1%; 3.5) |
| cluster 5: Are brown dots present in the lesion?; Are brown globules arranged in a patchy distribution? | 44 | cluster 29: Is the intensity variance inside the lesion higher than in the surrounding skin?; (reversed) Is the blue-yellow (b*) ... (93%; 43%) | benign melanocytic (50%; 15.1%; 3.3) |
| Are regression structures present? | 334 | cluster 4: Does the lesion score 3 or more on the revised 7-point checklist?; Can the lesion be described by plain clinical conce... (80%; 21%) | malignant melanocytic (49%; 15.1%; 3.2) |
| Are angulated lines present? | 94 | cluster 4: Does the lesion score 3 or more on the revised 7-point checklist?; Can the lesion be described by plain clinical conce... (69%; 21%) | malignant melanocytic (48%; 15.1%; 3.2) |
| Are well-demarcated, scaly erythematous plaques present? | 306 | cluster 22: Is the lesion a plaque?; Are white scales present on an inflamed plaque?; Are well-demarcated, scaly erythematous pl... (85%; 7%) | malignant epidermal (46%; 15.1%; 3.0) |
| Is the lesion an erythematous crateriform nodule with central ulceration? | 180 | question: Is the lesion outline approximately circular? (58%; 16%) | malignant epidermal (57%; 15.1%; 3.8) |
| Are curved vessels present in the lesion? | 170 | question: Does the skin appear thin? (29%; 6%) | malignant adnexal follicular (51%; 15.1%; 3.4) |
| Do the naevi visible in the image share a predominantly reticular pattern? | 191 | cluster 29: Is the intensity variance inside the lesion higher than in the surrounding skin?; (reversed) Is the blue-yellow (b*) ... (82%; 43%) | benign melanocytic (48%; 15.1%; 3.2) |
| Are follicular plugs present in the lesion? | 35 | question: Are white dots or clods clustered or disseminated across the lesion? (57%; 6%) | indeterminate epidermal (46%; 15.1%; 3.0) |
| cluster 13: Is citrine (yellowish, thickened) skin visible?; Is a yellow or yellow-white structureless area present in the lesion? | 198 | cluster 14: Does the skin surface appear rough?; Are whitish scales present (a correlate of hyperkeratosis)?; Is prominent hyper... (51%; 6%) | malignant epidermal (45%; 15.1%; 3.0) |
| Is structureless pigmentation present in a scaly patch? | 63 | cluster 6: Are fine parallel lines present in a flat brown lesion?; Is light brown colour present in the lesion?; Is dyspigmenta... (100%; 55%) | malignant melanocytic (44%; 15.1%; 2.9) |
| cluster 20: Does the image show any naevus of at least 5 mm?; Is a congenital-appearing naevus visible in the image?; Is a large congenital melanocytic naevus visible? | 32 | cluster 29: Is the intensity variance inside the lesion higher than in the surrounding skin?; (reversed) Is the blue-yellow (b*) ... (84%; 43%) | benign melanocytic (44%; 15.1%; 2.9) |
| cluster 30: Does the lesion have a scalloped border?; Does the lesion border contain notches or indentations? | 197 | cluster 29: Is the intensity variance inside the lesion higher than in the surrounding skin?; (reversed) Is the blue-yellow (b*) ... (86%; 43%) | malignant melanocytic (42%; 15.1%; 2.8) |
| Does the lesion have a scalloped border? | 199 | cluster 30: Does the lesion have a scalloped border?; Does the lesion border contain notches or indentations? (without this quest... (99%; 51%) | malignant melanocytic (42%; 15.1%; 2.8) |
| Are blue-grey or black ovoid nests of varying size present (correlates of dermal tumour islands)? | 90 | cluster 4: Does the lesion score 3 or more on the revised 7-point checklist?; Can the lesion be described by plain clinical conce... (89%; 21%) | malignant adnexal follicular (41%; 15.1%; 2.7) |
| Is citrine (yellowish, thickened) skin visible? | 253 | cluster 13: Is citrine (yellowish, thickened) skin visible?; Is a yellow or yellow-white structureless area present in the lesion... (78%; 11%) | malignant epidermal (39%; 15.1%; 2.6) |
| cluster 3: Are blue, black and grey dots present together?; Is grey colour present in the lesion?; Are blue-grey or black ovoid nests of varying size present (correlates of dermal tumour islands)? | 67 | cluster 4: Does the lesion score 3 or more on the revised 7-point checklist?; Can the lesion be described by plain clinical conce... (94%; 21%) | malignant adnexal follicular (37%; 15.1%; 2.5) |
| Is there a single darker or larger 'ugly duckling' lesion among the naevi visible? | 202 | cluster 29: Is the intensity variance inside the lesion higher than in the surrounding skin?; (reversed) Is the blue-yellow (b*) ... (89%; 43%) | malignant melanocytic (37%; 15.1%; 2.4) |
| Are reticular or parallel brown lines present on facial skin? | 61 | cluster 10: Are signs of chronic sun damage visible around the lesions?; Does the image contain visible demographic cues (e.g., a... (74%; 31%) | malignant melanocytic (36%; 15.1%; 2.4) |
| Are fine parallel lines present in a flat brown lesion? | 167 | cluster 6: Are fine parallel lines present in a flat brown lesion?; Is light brown colour present in the lesion?; Is dyspigmenta... (99%; 55%) | malignant melanocytic (34%; 15.1%; 2.3) |
| cluster 8: Are solar lentigines visible?; Are freckles visible? | 33 | cluster 10: Are signs of chronic sun damage visible around the lesions?; Does the image contain visible demographic cues (e.g., a... (97%; 31%) | indeterminate epidermal (33%; 15.1%; 2.2) |
| Are freckles visible? | 45 | cluster 8: Are solar lentigines visible?; Are freckles visible? (without this question) (73%; 14%) | indeterminate epidermal (29%; 15.1%; 1.9) |
| Are chalky-white macules or patches present? | 85 | question: Is the depigmented lesion free of scale? (75%; 9%) | benign fibro-histiocytic (26%; 9.5%; 2.7) |
| Are shiny white structures present? | 193 | cluster 17: Is a pinkish-white area present?; Are whitish structureless areas present?; Are white structureless areas present (a... (66%; 11%) | benign fibro-histiocytic (24%; 9.5%; 2.5) |
| Is the lesion a pinkish, soft papule or nodule? | 246 | question: Is the lesion outline approximately circular? (63%; 16%) | benign vascular (20%; 6.1%; 3.2) |

### Questions that join no cluster

28 questions stand alone at |rho| = 0.6 ([single_questions.csv](single_questions.csv)). The ones furthest from 0.5 for one subtype:

- Does the skin appear thin? benign melanocytic (lower), AUROC 0.178; yes on 6.3% of images.
- Are scaly lesions present on the ear helix? benign melanocytic (lower), AUROC 0.206; yes on 0.4% of images.
- Are white dots or clods clustered or disseminated across the lesion? benign melanocytic (lower), AUROC 0.241; yes on 5.8% of images.
- Does lesion texture differ markedly between the red and blue colour channels? benign vascular (higher), AUROC 0.758; yes on 23.7% of images.
- Does lesion contrast increase when the RGB image is converted to simulated narrow-band images? benign vascular (higher), AUROC 0.754; yes on 96.6% of images.
- Are angulated lines present? malignant melanocytic (higher), AUROC 0.749; yes on 1.3% of images.
- Are dotted vessels visible within a pigment network? benign vascular (lower), AUROC 0.253; yes on 0.1% of images.
- Are dotted vessels present together with an inverse (negative) network? benign melanocytic (lower), AUROC 0.264; yes on 0.0% of images.

## Files

- clusters.csv: every cluster at the main cut with all statistics, the ten AUROCs, the ten summed ridge coefficients and the share of each subtype's images that affirm it.
- cluster_members.csv: every member question with its direction, yes rate and own best subtype.
- clusters_all_cuts.csv: the same cluster table at every |rho| cut of the grid.
- overlap_pairs.csv: the ordered pairs behind each cluster's yes/no overlap.
- shortlist.csv, survivors_grid.csv, rare_yes.csv, single_questions.csv, checks.json.
