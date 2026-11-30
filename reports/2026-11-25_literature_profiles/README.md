# The ten subtypes as the literature describes them, and a short list for the dermatologist (2026-11-25)

**Question.** The literature agent of Plan item F wrote `inputs/cases/canonical_profiles.csv`. It holds the clinical and
dermoscopic features that published studies report for each of the ten subtypes, gathered from frequency studies,
dermoscopic and histopathological correlation studies and case reports, all on lesions whose diagnosis was confirmed by
histopathology or expert consensus. Unlike Sonnet's answers to our 500 questions, the agent took notes on every
presentation it met and pooled them afterwards. Some features are therefore our questions, and some are new. We wanted
three things from it:

1. the best supported features of each subtype, reported in at least two papers;
2. a list short enough to send to our collaborating dermatologist for her agreement;
3. a view of how distinct the subtypes' descriptions are from one another.

The comparison between these features and Sonnet's answers is a separate project and is not attempted here.

## Runs covered

| Run | Experiments (meaning) | Stage hashes |
|---|---|---|
| [20261125-213921_s16-litprofiles](../../outputs/qaemb/runs/20261125-213921_s16-litprofiles/report.md) | None: the stage reads only the literature table and the question CSV (for the topics of our questions). It uses no image and no answer. Stage `litprofiles` (S16), new. | litprofiles `7fdf935db8ed` |

Two earlier builds the same evening (runs `20261125-213707` and `20261125-213814`) differed only in the page's layout
and in how an empty list is scored in the overlap. Their output folders and log rows were removed.

## What was built

- **Stage S16** `litprofiles` (`qaemb/stages/s16_litprofiles.py`, helpers in `qaemb/models/litprofiles.py`, settings
  `litprofiles` in `conf/base.yaml`). It runs in under a second.
- **The page** [project_narrative/literature.html](../../project_narrative/literature.html), linked from the
  narrative's list of supplements (Methods tab). It has four parts:
  - **Overview:** the counts at each step.
  - **I Profiles:** a drop-down by subtype; each feature's evidence, histopathological correlate and the other subtypes
    it is listed for.
  - **II Overlap:** a matrix of every pair of subtypes and a Venn diagram of two or three chosen subtypes, listing the
    features in each region.
  - **III Review list:** the short list, printable, with a CSV download that has empty columns for her answers.

  The short-list rule can be changed on the page to see how the lists respond.
- **For the dermatologist:** [derm_review.xlsx](derm_review.xlsx) has a "Read me" sheet and a "Review" sheet with one
  row per short-listed feature, a drop-down (yes / no / unsure) and a comment column. The same rows are in
  [shortlist.csv](shortlist.csv).

## Checks that the analysis did what it should

- **The table was not pre-filtered.** Of its 1,539 rows (subtype and feature pairs, 468 distinct features), 801 are
  supported by fewer than two papers. The agent's flag `reported_2plus_papers` agrees with `supporting_papers ≥ 2` on
  every row; the stage checks this and would stop if they disagreed.
- **Each of our questions in the table is real.** Every feature ID beginning with DQ was found among the 500 questions
  of `inputs/questions/2026-10-15/`; the stage stops otherwise. No feature appears twice within one subtype.
- **The page and the stage give the same numbers.** The overlap is computed in Python for the stage summary and again
  in the page for the interactive view. With the default rule, both give the same list sizes and the same most-alike
  pairs.
- **An empty list is not scored as dissimilar.** Indeterminate melanocytic lesions keep no feature under the rule. A
  pair that includes an empty list therefore has no overlap to measure, and it is shown as a dash rather than as 0. A 0
  would have pulled the mean overlap down.

## Results

### From the table to a short list

738 subtype and feature pairs (305 distinct features) are reported in at least two papers. 605 of them are our
questions; 133 are features that our question set lacks. Even after this filter, the lists run from 14 features
(indeterminate melanocytic) to 159 (melanoma), far too many to send.

On 2026-11-25 Nicole chose a fixed evidence rule for the short list rather than a fixed number per subtype. A feature is
kept if it has at least 4 supporting papers, of which at least 2 link it strongly to the subtype. A strong link is
strength 1 in the agent's annotation: the feature is described as characteristic of the subtype, or follows directly
from its histopathology. The rule keeps 146 pairs (94 distinct features), 21 of them new:

| Subtype | Recorded | In 2+ papers | Short list | of which new | Short-list features of no other subtype |
|---|---|---|---|---|---|
| benign melanocytic | 171 | 70 | 12 | 1 | 3 |
| benign fibro-histiocytic | 150 | 69 | 9 | 2 | 4 |
| benign vascular | 82 | 23 | 3 | 1 | 3 |
| flat melanotic pigmentation | 139 | 45 | 5 | 2 | 3 |
| inflammatory or infectious | 215 | 109 | 19 | 3 | 6 |
| indeterminate epidermal | 92 | 29 | 2 | 0 | 0 |
| indeterminate melanocytic | 45 | 14 | 0 | 0 | 0 |
| malignant adnexal follicular | 194 | 116 | 29 | 5 | 14 |
| malignant epidermal | 189 | 104 | 23 | 1 | 6 |
| malignant melanocytic | 262 | 159 | 44 | 6 | 22 |

Because the rule counts papers, list length follows how much has been written about each subtype rather than how
distinctive it is. Melanoma alone contributes 44 of the 146 features. The two indeterminate subtypes keep 2 and none,
and vascular lesions keep 3. If the dermatologist should see a comparable number for every subtype, the alternative is
a fixed number per subtype (for example the ten best supported), which the page can show by lowering the rule.

### How distinct the subtypes are

Two subtypes share a feature when the literature lists it for both. The Jaccard index is the number of shared features
divided by the number listed for either subtype: 0 means no feature in common, 1 means identical lists.

- **On everything reported in two or more papers the subtypes overlap moderately.** The average pair has a Jaccard
  index of 0.16, and no pair is free of shared features.
  - The most alike pair is the two malignant keratinocytic subtypes, malignant adnexal follicular and malignant
    epidermal: 65 shared features, Jaccard 0.42.
  - Next come inflammatory or infectious with malignant epidermal (0.33), and malignant adnexal follicular with melanoma
    (0.33).
  - Much of this shared vocabulary is general description: 45 features are listed for five or more subtypes (colour,
    border, size, and similar).
- **Two lists lie almost wholly inside another.**
  - All 14 features of indeterminate melanocytic lesions are also listed for melanoma.
  - 12 of the 14 are also listed for naevus.
  - 73% of the naevus features are also listed for melanoma.

  So the literature describes the in-between subtypes with the vocabulary of their neighbours and gives them little of
  their own.
- **On the short list the subtypes are much more distinct.** The average Jaccard index is 0.05. 17 of the 36 pairs in
  which both subtypes have features share none. 61 of the 94 short-listed features belong to one subtype only. The
  largest overlap left is naevus and melanoma: 9 of the 12 naevus features are on melanoma's list too. Examples are the
  blue structureless area (27% of naevi and 40% of melanomas in the pooled frequency studies), irregular dots or
  globules, and the blue-white veil. That is expected for two melanocytic subtypes. The difference between them lies in
  how often a feature occurs, which the Venn lists show beside each feature, not in whether it occurs.

### Points the dermatologist's review should catch

The short list rests on paper counts. A few rows look weaker than the count suggests:

- Six frequencies come from fewer than 20 lesions. For example, white crossing lines in dermatofibroma show 100% of 2
  lesions, and shiny white structures in naevi 29% of 7.
- One feature is well supported but rare: skin atrophy in dermatofibroma, 3% of 403 lesions.
- Some features are near rewordings of each other and count separately, for example the blue-white veil (DQ012) and
  the unambiguous blue-whitish veil (DQ447).
- At least one is close to circular for review: "Does the lesion resemble a vascular lesion?", listed for benign
  vascular lesions.

## Caveats

- **The column definitions are read, not documented.** We read the meaning of the columns from their names and from the
  Phase 5 instructions in the prompt; the agent's methods log is not in the repository. The format also departs from
  the one the prompt asked for (no `p_yes` or `confidence` per class), so the table cannot yet be sampled into answer
  vectors as Plan item F intends.
- **Overlap counts only presence in a list.** A feature seen in most naevi and few melanomas counts as shared.
- **Presence in the literature is not the same as typicality.** Features that are easy to name and photograph
  (dermoscopic structures) are written about more often than global impressions.

## Next steps

- Send `derm_review.xlsx` to the dermatologist. Her "no" and "unsure" answers, and the features she says are missing,
  tell us where the literature table needs revising.
- Ask the agent for its methods log and for the per-class `p_yes` and `confidence` the Phase 5 prompt specified.
- The side project: compare these features with the 500 questions (which literature features have no question, which
  questions have no literature support) and with Sonnet's answers on images of each subtype.
