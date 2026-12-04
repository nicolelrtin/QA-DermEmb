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
- Subtype named in two halves: across 50 splits of the images into disjoint halves, the median cluster is most present in the same subtype in both halves in 100% of splits (per cluster in clusters.csv).

## Results

### The clusters at |rho| = 0.6

Of the 33 clusters, 6 are set aside because no member is answered "yes" on at least 1% of the images (70 images): their agreement can only lie in how firmly the model says "no". In 20 clusters at least two members reach that line.

How to read the columns: AUROC is the cluster's score for one subtype against the other nine; 0.5 means no separation, above 0.5 the cluster is higher in that subtype (in the direction of its central question), below 0.5 lower. A cluster is named after the subtype in which it is most present, the one with the highest AUROC; the subtype in which it is most absent (lowest AUROC) is given beside it. Gap is how far the highest AUROC is above the second highest. Overlap is the share of images where a second member agrees, given that one member is answered "yes"; expected is what unrelated questions with the same yes rates would give, and excess is the difference, which is what the shortened list uses. Ridge is the total of the summed coefficients over the ten subtypes; a single question has a median of 1.09.

| cluster | questions | central question | most present in | AUROC | gap | most absent in (AUROC) | yes rate (highest, second) | overlap, expected, excess | phi | ridge | on the list |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 27 | 3 | Does the lesion look like a vascular neoplasm (uniform red to purple colour)? | benign vascular | 0.926 | 0.264 | flat melanotic pigmentation (0.202) | 54.1%, 6.7% | 0.63, 0.22, 0.41 | 0.40 | 2.85 | yes |
| 28 | 2 | Is the lesion polypoid or pedunculated? | benign vascular | 0.822 | 0.193 | flat melanotic pigmentation (0.299) | 0.7%, 0.2% | n/a, n/a, n/a | n/a | 1.68 | set aside |
| 14 | 4 | Is prominent hyperkeratosis present? | malignant epidermal | 0.814 | 0.085 | benign melanocytic (0.122) | 28.3%, 23.1% | 0.57, 0.15, 0.42 | 0.41 | 1.97 | yes |
| 22 | 5 | Are well-demarcated, scaly erythematous plaques present? | malignant epidermal | 0.814 | 0.107 | benign melanocytic (0.142) | 32.3%, 9.8% | 0.56, 0.12, 0.44 | 0.44 | 2.30 | yes |
| 4 | 3 | Can the lesion be described by plain clinical concepts such as asymmetry, irregular border or multiple colours? | malignant melanocytic | 0.810 | 0.278 | indeterminate epidermal (0.365) | 52.2%, 19.4% | 0.64, 0.28, 0.36 | 0.46 | 2.22 | yes |
| 19 | 4 | Do the naevi visible in the image share a predominantly reticular pattern? | benign melanocytic | 0.800 | 0.019 | malignant epidermal (0.235) | 2.9%, 2.7% | 0.04, 0.01, 0.03 | 0.08 | 2.69 | no |
| 6 | 4 | Is light brown colour present in the lesion? | flat melanotic pigmentation | 0.800 | 0.037 | benign vascular (0.112) | 80.0%, 56.2% | 0.42, 0.31, 0.11 | 0.23 | 2.71 | no |
| 26 | 4 | Is the lesion an erythematous crateriform nodule with central ulceration? | malignant epidermal | 0.781 | 0.054 | benign melanocytic (0.162) | 7.2%, 3.5% | 0.20, 0.03, 0.17 | 0.25 | 2.09 | no |
| 20 | 3 | Is a congenital-appearing naevus visible in the image? | malignant melanocytic | 0.779 | 0.016 | malignant epidermal (0.280) | 25.8%, 0.4% | 0.01, 0.00, 0.01 | n/a | 1.67 | no |
| 31 | 2 (1 reversed) | Does the lesion have a sharply demarcated border? | benign vascular | 0.778 | 0.109 | indeterminate epidermal (0.320) | 29.6%, 14.1% | 0.99, 0.78, 0.21 | 0.26 | 1.31 | no |
| 25 | 2 | Are café-au-lait macules visible? | flat melanotic pigmentation | 0.778 | 0.025 | benign vascular (0.140) | 18.4%, 0.1% | 0.00, 0.00, 0.00 | n/a | 1.96 | no |
| 7 | 2 | Are reticular or parallel brown lines present on facial skin? | flat melanotic pigmentation | 0.767 | 0.119 | benign vascular (0.151) | 0.9%, 0.0% | n/a, n/a, n/a | n/a | 1.26 | set aside |
| 15 | 2 | Are follicular plugs present in a flat, scaly lesion on sun-damaged skin? | indeterminate epidermal | 0.763 | 0.037 | benign vascular (0.159) | 0.5%, 0.2% | n/a, n/a, n/a | n/a | 1.15 | set aside |
| 30 | 2 | Does the lesion have a scalloped border? | malignant melanocytic | 0.762 | 0.061 | malignant adnexal follicular (0.326) | 51.3%, 2.8% | 0.52, 0.27, 0.25 | 0.16 | 1.55 | yes |
| 24 | 3 | Are red dots and globules present? | benign vascular | 0.751 | 0.036 | benign melanocytic (0.249) | 5.7%, 4.5% | 0.27, 0.04, 0.23 | 0.23 | 2.79 | no |
| 13 | 2 | Is citrine (yellowish, thickened) skin visible? | malignant epidermal | 0.750 | 0.050 | benign melanocytic (0.136) | 11.0%, 3.6% | 0.52, 0.07, 0.45 | 0.42 | 2.00 | yes |
| 5 | 2 | Are brown dots present in the lesion? | malignant melanocytic | 0.748 | 0.028 | benign vascular (0.144) | 11.6%, 0.7% | 0.05, 0.01, 0.05 | n/a | 1.78 | no |
| 3 | 3 | Is grey colour present in the lesion? | malignant melanocytic | 0.746 | 0.219 | benign melanocytic (0.394) | 5.3%, 1.3% | 0.23, 0.02, 0.21 | 0.28 | 1.39 | no |
| 10 | 3 | Does the image contain visible demographic cues (e.g., age-related skin changes) that a model could exploit? | indeterminate epidermal | 0.742 | 0.087 | benign melanocytic (0.182) | 37.2%, 35.1% | 0.71, 0.33, 0.38 | 0.56 | 3.28 | yes |
| 2 | 2 | Are spoke-wheel areas present? | malignant melanocytic | 0.735 | 0.161 | benign vascular (0.337) | 0.2%, 0.0% | n/a, n/a, n/a | n/a | 1.66 | set aside |
| 29 | 2 (1 reversed) | Is the intensity variance inside the lesion higher than in the surrounding skin? | malignant melanocytic | 0.734 | 0.003 | indeterminate epidermal (0.266) | 80.0%, 56.3% | 0.44, 0.32, 0.12 | 0.39 | 2.36 | no |
| 23 | 4 | Are vessels seen on a milky-red background? | malignant epidermal | 0.732 | 0.034 | benign melanocytic (0.189) | 49.8%, 13.1% | 0.30, 0.15, 0.16 | 0.21 | 2.28 | no |
| 11 | 3 | Is a red structureless zone interrupted by follicular openings present? | indeterminate epidermal | 0.729 | 0.039 | benign melanocytic (0.191) | 3.4%, 2.2% | 0.23, 0.02, 0.21 | 0.42 | 2.07 | no |
| 12 | 2 | Are vessels arranged in a reticular (net-like) pattern? | malignant adnexal follicular | 0.720 | 0.080 | benign melanocytic (0.213) | 2.4%, 2.0% | 0.16, 0.02, 0.14 | 0.14 | 2.04 | no |
| 8 | 2 | Are solar lentigines visible? | flat melanotic pigmentation | 0.716 | 0.031 | benign vascular (0.178) | 14.0%, 0.6% | 0.03, 0.01, 0.03 | n/a | 1.29 | no |
| 17 | 6 | Are shiny white structures present? | malignant epidermal | 0.706 | 0.064 | benign melanocytic (0.130) | 27.2%, 20.6% | 0.35, 0.10, 0.25 | 0.42 | 2.14 | no |
| 9 | 2 | Are wrinkles closely spaced (short wrinkle pitch)? | indeterminate epidermal | 0.674 | 0.084 | benign melanocytic (0.341) | 47.5%, 8.8% | 0.58, 0.28, 0.30 | 0.31 | 1.22 | no |
| 16 | 3 | Is the plaque atrophic and depigmented? | indeterminate epidermal | 0.667 | 0.012 | benign melanocytic (0.155) | 1.2%, 0.4% | 0.11, 0.00, 0.10 | n/a | 1.39 | no |
| 21 | 2 | Is the lesion located on the back? | benign melanocytic | 0.666 | 0.005 | indeterminate epidermal (0.298) | 45.4%, 0.4% | 0.01, 0.00, 0.00 | n/a | 0.98 | no |
| 18 | 3 | Is a grey-white structureless zone present in the lesion? | malignant melanocytic | 0.658 | 0.061 | benign melanocytic (0.203) | 4.8%, 3.8% | 0.35, 0.03, 0.31 | 0.30 | 1.23 | no |
| 1 | 2 | Is the lesion texture coarse rather than fine? | malignant epidermal | 0.657 | 0.017 | benign melanocytic (0.324) | 19.0%, 0.3% | 0.01, 0.00, 0.01 | n/a | 2.16 | no |
| 32 | 2 | Is the lesion on a less pigmented acral site of a person with dark skin? | malignant melanocytic | 0.602 | 0.025 | benign vascular (0.425) | 0.0%, 0.0% | n/a, n/a, n/a | n/a | 1.28 | set aside |
| 33 | 2 | Is the skin in the image dark (a group where diagnostic accuracy is lower)? | malignant melanocytic | 0.578 | 0.043 | benign melanocytic (0.400) | 0.3%, 0.0% | n/a, n/a, n/a | n/a | 1.47 | set aside |

In 26 of 33 clusters the summed ridge coefficient for the subtype the cluster is named after is positive, as the AUROC suggests. Ridge weighs each question given all the others, so disagreement is possible and is not an error.

### The shortened list

Lines at the default setting: |rho| >= 0.6; AUROC for the subtype in which the cluster is most present at least 0.65; at least two members each affirmed on 2% of the images or more; yes/no overlap at least 0.25 above what unrelated questions would give; summed ridge weight at least 1.5. 7 of 33 clusters pass ([shortlist.csv](shortlist.csv), with every member question in full).

The excess overlaps of the clusters in which it can be measured, largest first: 0.45, 0.44, 0.42, 0.41, 0.38, 0.36, 0.31, 0.30, 0.25, 0.25, 0.23, 0.21, 0.21, 0.21, 0.17, 0.16, 0.14, 0.12, 0.11, 0.10, 0.05, 0.03, 0.03, 0.01, 0.01, 0.00, 0.00.

- **Cluster 27, most present in benign vascular, AUROC 0.926** (most absent in flat melanotic pigmentation, 0.202; overlap 0.63 against 0.22 expected, excess 0.41; ridge 2.85): Does the lesion resemble a vascular lesion?; Does the lesion look like a vascular neoplasm (uniform red to purple colour)?; Is the lesion redder than the surrounding skin, suggesting higher haemoglobin content?
- **Cluster 10, most present in indeterminate epidermal, AUROC 0.742** (most absent in benign melanocytic, 0.182; overlap 0.71 against 0.33 expected, excess 0.38; ridge 3.28): Are signs of chronic sun damage visible around the lesions?; Does the image contain visible demographic cues (e.g., age-related skin changes) that a model could exploit?; Is epidermal pigmentation visibly heterogeneous across the normal skin?
- **Cluster 14, most present in malignant epidermal, AUROC 0.814** (most absent in benign melanocytic, 0.122; overlap 0.57 against 0.15 expected, excess 0.42; ridge 1.97): Does the skin surface appear rough?; Are whitish scales present (a correlate of hyperkeratosis)?; Is prominent hyperkeratosis present?; Does a thick keratin layer make the lesion surface look white or opaque?
- **Cluster 22, most present in malignant epidermal, AUROC 0.814** (most absent in benign melanocytic, 0.142; overlap 0.56 against 0.12 expected, excess 0.44; ridge 2.30): Is the lesion a plaque?; Are white scales present on an inflamed plaque?; Are well-demarcated, scaly erythematous plaques present?; Is pink-red the predominant colour of a keratinizing lesion?; Does the lesion appear as an erythematous plaque or patch?
- **Cluster 13, most present in malignant epidermal, AUROC 0.750** (most absent in benign melanocytic, 0.136; overlap 0.52 against 0.07 expected, excess 0.45; ridge 2.00): Is citrine (yellowish, thickened) skin visible?; Is a yellow or yellow-white structureless area present in the lesion?
- **Cluster 4, most present in malignant melanocytic, AUROC 0.810** (most absent in indeterminate epidermal, 0.365; overlap 0.64 against 0.28 expected, excess 0.36; ridge 2.22): Does the lesion score 3 or more on the revised 7-point checklist?; Can the lesion be described by plain clinical concepts such as asymmetry, irregular border or multiple colours?; Is colour variance inside the lesion high?
- **Cluster 30, most present in malignant melanocytic, AUROC 0.762** (most absent in malignant adnexal follicular, 0.326; overlap 0.52 against 0.27 expected, excess 0.25; ridge 1.55): Does the lesion have a scalloped border?; Does the lesion border contain notches or indentations?

Over the grid of lines (324 settings; [survivors_grid.csv](survivors_grid.csv)) between 2 and 16 clusters survive (median 5). Holding the other lines at their default:

| line varied | values | clusters surviving |
|---|---|---|
| cut on absolute rho | 0.5, 0.6, 0.7 | 5, 7, 8 |
| AUROC above 0.5 | 0.1, 0.15, 0.2, 0.25 | 7, 7, 7, 6 |
| yes rate of two members | 0.01, 0.02, 0.05 | 7, 7, 5 |
| overlap in excess of unrelated | 0.15, 0.25, 0.35 | 12, 7, 6 |
| summed ridge weight | 0, 1.5, 2 | 9, 7, 5 |

### Rarely affirmed findings

These are findings the model reports on only a few images: answered "yes" on at least 30 images but on fewer than 5% of them (at most 349 of 7000). 35 questions and 12 clusters fall in this band ([rare_yes.csv](rare_yes.csv)). For each we name the subtype that is most over-represented among its images, and the common cluster (affirmed on at least 5% of images) on whose images it mostly occurs. We call the association strong when at least 60% of the finding's images are images on which that cluster is also affirmed and that is at least 40 percentage points above the cluster's share of all images, or when one subtype holds at least 40% of the finding's images and at least 3 times its share of all images. 30 are strong by one or both (25 by the cluster, 15 by the subtype, 10 by both; those by both are listed first). Each "x against y" compares the finding in the named group with the whole set.

| finding | images | subtype it points to | images with the finding that are that subtype | cluster it occurs with | finding's images on which the cluster is also present |
|---|---|---|---|---|---|
| Does the lesion look like a vascular neoplasm (uniform red to purple colour)? | 330 | benign vascular | 84% against 6.1% | cluster 27: Does the lesion resemble a vascular lesion?; Does the lesion look like a vascular neoplasm (uniform red to purple col... | 92% against 6% |
| Is a grey-white structureless zone present in the lesion? | 118 | malignant melanocytic | 58% against 15.1% | cluster 4: Does the lesion score 3 or more on the revised 7-point checklist?; Can the lesion be described by plain clinical conce... | 91% against 21% |
| Is prominent hyperkeratosis present? | 233 | malignant epidermal | 55% against 15.1% | cluster 14: Does the skin surface appear rough?; Are whitish scales present (a correlate of hyperkeratosis)?; Is prominent hyper... | 94% against 18% |
| Does the lesion appear as a pigmented nodule? | 52 | benign vascular | 54% against 6.1% | cluster 31: Does the lesion have a sharply demarcated border?; (reversed) Is the lesion border impossible to delineate (not segme... | 71% against 14% |
| cluster 18: Are regression structures present?; Is a grey-white structureless zone present in the lesion?; Is a central scar-like area present? | 159 | malignant melanocytic | 53% against 15.1% | cluster 4: Does the lesion score 3 or more on the revised 7-point checklist?; Can the lesion be described by plain clinical conce... | 82% against 21% |
| Are brown globules arranged in a patchy distribution? | 46 | benign melanocytic | 52% against 15.1% | cluster 5: Are brown dots present in the lesion?; Are brown globules arranged in a patchy distribution? (without this finding) | 96% against 12% |
| cluster 5: Are brown dots present in the lesion?; Are brown globules arranged in a patchy distribution? | 44 | benign melanocytic | 50% against 15.1% | cluster 29: Is the intensity variance inside the lesion higher than in the surrounding skin?; (reversed) Is the blue-yellow (b*) ... | 93% against 43% |
| Are regression structures present? | 334 | malignant melanocytic | 49% against 15.1% | cluster 4: Does the lesion score 3 or more on the revised 7-point checklist?; Can the lesion be described by plain clinical conce... | 80% against 21% |
| Are angulated lines present? | 94 | malignant melanocytic | 48% against 15.1% | cluster 4: Does the lesion score 3 or more on the revised 7-point checklist?; Can the lesion be described by plain clinical conce... | 69% against 21% |
| Are well-demarcated, scaly erythematous plaques present? | 306 | malignant epidermal | 46% against 15.1% | cluster 22: Is the lesion a plaque?; Are white scales present on an inflamed plaque?; Are well-demarcated, scaly erythematous pl... | 85% against 7% |
| Is the lesion an erythematous crateriform nodule with central ulceration? | 180 | malignant epidermal | 57% against 15.1% | question: Is the lesion outline approximately circular? | 58% against 16% |
| Are curved vessels present in the lesion? | 170 | malignant adnexal follicular | 51% against 15.1% | question: Does the skin appear thin? | 29% against 6% |
| Do the naevi visible in the image share a predominantly reticular pattern? | 191 | benign melanocytic | 48% against 15.1% | cluster 29: Is the intensity variance inside the lesion higher than in the surrounding skin?; (reversed) Is the blue-yellow (b*) ... | 82% against 43% |
| Are follicular plugs present in the lesion? | 35 | indeterminate epidermal | 46% against 15.1% | question: Are white dots or clods clustered or disseminated across the lesion? | 57% against 6% |
| cluster 13: Is citrine (yellowish, thickened) skin visible?; Is a yellow or yellow-white structureless area present in the lesion? | 198 | malignant epidermal | 45% against 15.1% | cluster 14: Does the skin surface appear rough?; Are whitish scales present (a correlate of hyperkeratosis)?; Is prominent hyper... | 51% against 6% |
| Is structureless pigmentation present in a scaly patch? | 63 | malignant melanocytic | 44% against 15.1% | cluster 6: Are fine parallel lines present in a flat brown lesion?; Is light brown colour present in the lesion?; Is dyspigmenta... | 100% against 55% |
| cluster 20: Does the image show any naevus of at least 5 mm?; Is a congenital-appearing naevus visible in the image?; Is a large congenital melanocytic naevus visible? | 32 | benign melanocytic | 44% against 15.1% | cluster 29: Is the intensity variance inside the lesion higher than in the surrounding skin?; (reversed) Is the blue-yellow (b*) ... | 84% against 43% |
| cluster 30: Does the lesion have a scalloped border?; Does the lesion border contain notches or indentations? | 197 | malignant melanocytic | 42% against 15.1% | cluster 29: Is the intensity variance inside the lesion higher than in the surrounding skin?; (reversed) Is the blue-yellow (b*) ... | 86% against 43% |
| Does the lesion have a scalloped border? | 199 | malignant melanocytic | 42% against 15.1% | cluster 30: Does the lesion have a scalloped border?; Does the lesion border contain notches or indentations? (without this findi... | 99% against 51% |
| Are blue-grey or black ovoid nests of varying size present (correlates of dermal tumour islands)? | 90 | malignant adnexal follicular | 41% against 15.1% | cluster 4: Does the lesion score 3 or more on the revised 7-point checklist?; Can the lesion be described by plain clinical conce... | 89% against 21% |
| Is citrine (yellowish, thickened) skin visible? | 253 | malignant epidermal | 39% against 15.1% | cluster 13: Is citrine (yellowish, thickened) skin visible?; Is a yellow or yellow-white structureless area present in the lesion... | 78% against 11% |
| cluster 3: Are blue, black and grey dots present together?; Is grey colour present in the lesion?; Are blue-grey or black ovoid nests of varying size present (correlates of dermal tumour islands)? | 67 | malignant adnexal follicular | 37% against 15.1% | cluster 4: Does the lesion score 3 or more on the revised 7-point checklist?; Can the lesion be described by plain clinical conce... | 94% against 21% |
| Is there a single darker or larger 'ugly duckling' lesion among the naevi visible? | 202 | malignant melanocytic | 37% against 15.1% | cluster 29: Is the intensity variance inside the lesion higher than in the surrounding skin?; (reversed) Is the blue-yellow (b*) ... | 89% against 43% |
| Are reticular or parallel brown lines present on facial skin? | 61 | malignant melanocytic | 36% against 15.1% | cluster 10: Are signs of chronic sun damage visible around the lesions?; Does the image contain visible demographic cues (e.g., a... | 74% against 31% |
| Are fine parallel lines present in a flat brown lesion? | 167 | malignant melanocytic | 34% against 15.1% | cluster 6: Are fine parallel lines present in a flat brown lesion?; Is light brown colour present in the lesion?; Is dyspigmenta... | 99% against 55% |
| cluster 8: Are solar lentigines visible?; Are freckles visible? | 33 | indeterminate epidermal | 33% against 15.1% | cluster 10: Are signs of chronic sun damage visible around the lesions?; Does the image contain visible demographic cues (e.g., a... | 97% against 31% |
| Are freckles visible? | 45 | indeterminate epidermal | 29% against 15.1% | cluster 8: Are solar lentigines visible?; Are freckles visible? (without this finding) | 73% against 14% |
| Are chalky-white macules or patches present? | 85 | benign fibro-histiocytic | 26% against 9.5% | question: Is the depigmented lesion free of scale? | 75% against 9% |
| Are shiny white structures present? | 193 | benign fibro-histiocytic | 24% against 9.5% | cluster 17: Is a pinkish-white area present?; Are whitish structureless areas present?; Are white structureless areas present (a... | 66% against 11% |
| Is the lesion a pinkish, soft papule or nodule? | 246 | benign vascular | 20% against 6.1% | question: Is the lesion outline approximately circular? | 63% against 16% |

### Questions that join no cluster

28 questions stand alone at |rho| = 0.6 ([single_questions.csv](single_questions.csv)). The ones with the highest AUROC for one subtype:

- Does lesion texture differ markedly between the red and blue colour channels? Most present in benign vascular, AUROC 0.758; yes on 23.7% of images.
- Does lesion contrast increase when the RGB image is converted to simulated narrow-band images? Most present in benign vascular, AUROC 0.754; yes on 96.6% of images.
- Are angulated lines present? Most present in malignant melanocytic, AUROC 0.749; yes on 1.3% of images.
- Are grouped translucent orange ovoid structures present? Most present in benign vascular, AUROC 0.725; yes on 0.6% of images.
- Are pigment remnants arranged in a cobblestone pattern? Most present in malignant melanocytic, AUROC 0.713; yes on 0.1% of images.
- Is a blue naevus visible in the image? Most present in malignant melanocytic, AUROC 0.711; yes on 0.3% of images.
- Does the skin appear thin? Most present in malignant adnexal follicular, AUROC 0.702; yes on 6.3% of images.
- Are scaly lesions present on the ear helix? Most present in malignant epidermal, AUROC 0.692; yes on 0.4% of images.

## Files

- clusters.csv: every cluster at the main cut with all statistics, the ten AUROCs, the ten summed ridge coefficients and the share of each subtype's images that affirm it.
- cluster_members.csv: every member question with its direction, yes rate and own best subtype.
- clusters_all_cuts.csv: the same cluster table at every |rho| cut of the grid.
- overlap_pairs.csv: the ordered pairs behind each cluster's yes/no overlap.
- shortlist.csv, survivors_grid.csv, rare_yes.csv, single_questions.csv, checks.json.
