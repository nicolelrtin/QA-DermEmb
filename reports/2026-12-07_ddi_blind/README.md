# Stanford's Diverse Dermatology Images through the local models: the set-up (2026-12-07)

Status: **set up and tested on a stand-in; not yet run on the Stanford set.** Nicole starts the run herself.

**The question.** Does the frozen model miss more cancers on darker skin? ISIC cannot say (37 malignant lesions among
its 2,496 images of Fitzpatrick type IV to VI; FINDINGS 38). **The images.** Stanford's Diverse Dermatology Images:
656 biopsy-confirmed clinical photographs in three skin tone groups (Fitzpatrick I to II, III to IV, V to VI), each
labelled benign or malignant and with a disease name.

**Why "blind".** The research use agreement forbids passing any portion of the set to others, and whatever the coding
agent reads is sent to Anthropic. So the set is answered only by the two models that run on this machine,
Qwen2.5-VL-7B and SkinGPT-R1, and the agent never sees an image, a metadata row or a per-image result.

## How it is kept apart

| What | Where | Who sees it |
|---|---|---|
| The download, the manifest, resized images, answers, per-image predictions, logs, run reports | `/home/ntin/restricted/ddi/`, outside the repository | Nicole only; the agent's file tools are denied this folder (`.claude/settings.json`) |
| Aggregate tables: scores per skin tone group with intervals, counts under 5 written "<5" | `reports/2026-12-07_ddi_blind/results/<model>/` | everyone, the agent included |

Three guards are in the pipeline itself (`qaemb/run.py`, `check_restricted`): for this set it refuses any answering
model that is not local, refuses to write stage outputs inside the repository, and runs only the five stages
manifest, prepare, answer, embed and ddi. The deny rule covers the agent's file tools, not shell commands; beyond it
the protection is that the agent does not run anything on that folder and that Nicole starts the run.

## To run it

1. Request the set at https://ddi-dataset.github.io/ and unzip it into `/home/ntin/restricted/ddi/raw/` (any layout;
   `ddi_metadata.csv` and the images are found wherever they lie).
2. In your own terminal: `reports/2026-12-07_ddi_blind/run.sh`. About 35 minutes a model on one GPU. It prints
   progress lines only; if something stops, the reason is in `/home/ntin/restricted/ddi/logs/`.
3. Read `/home/ntin/restricted/ddi/outputs/ddi/<hash>/disease_mapping_applied.csv` (which disease name went to
   which of the ten subtypes), ideally with the dermatologist. The mapping, `inputs/ddi/disease_to_subtype.csv`, was
   written without sight of the set and is provisional; after a correction, rerunning the script redoes only the
   scoring.

## What comes out (per answering model)

New stage `ddi` (`qaemb/stages/s22_ddi.py`), data config `D6_ddi`, the 120 questions and the control question, one
question per prompt, scored as P(yes) with the models frozen on the training images (S10 outputs `c5245eb1e07a` for
Qwen2.5-VL-7B and `6b4c40df7d09` for SkinGPT-R1) and their frozen cutoffs. Nothing is fitted.

- **by_skin_tone.csv**: sensitivity (malignant lesions called malignant) and specificity (benign lesions cleared) at
  the frozen cutoff, and AUROC, per skin tone group, with 95% intervals; the difference V to VI minus I to II; and
  the same model on our validation images, all of them and the clinical photographs alone, as reference.
- **malignant_kinds.csv**: sensitivity for melanoma, basal cell carcinoma, squamous cell carcinoma and malignant
  diseases outside the ten subtypes.
- **ten_subtypes.csv**: first-choice and first-three accuracy on the images whose disease maps to a subtype.
- **questions_by_skin_tone.csv**: per question, how often it is affirmed and its mean contribution towards malignant,
  per skin tone group.
- **summary.md** and **checks.json**: the same in words, with the validity checks first.

A score appears only where at least 10 images stand behind it.

## What to keep in mind when reading the result

- **Every image is a clinical photograph**, and the models were trained on images that are 82% dermoscopic. On our
  own clinical validation photographs specificity is already low. A difference between skin tone groups is
  interpretable; the level is not comparable with the validation scores.
- **Intervals resample images**, because the set's metadata has no patient identifier.
- **Sonnet, the main answering model, is not part of this.** It would need written permission from the Stanford
  contact.
- **No Stanford image or per-image case can appear on the project page.**

## The test on a stand-in (run `20261207-164503_ddi-standin-test`)

104 public ISIC validation images, saved under the Stanford set's file layout with invented skin tone groups and
disease names, went through the whole chain with Qwen2.5-VL-7B and with SkinGPT-R1 (offline). The manifest was
written, the answers were complete, the mapping sent the invented names where intended (including two meant to stay
unmapped), the three guards refused Sonnet, an output folder inside the repository and a sixth stage, and only the
aggregate files appeared in the repository. The numbers of that test mean nothing and were deleted.
