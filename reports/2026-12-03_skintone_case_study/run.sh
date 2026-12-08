#!/usr/bin/env bash
# The runs of this report (2026-12-03). No answer is requested from the Anthropic API here: the Sonnet answers of the
# training and validation images are cached, and the key is removed from the environment all the same. Sonnet on the
# extra benign images is a separate script, run_stress_sonnet.sh, run on 2026-12-04 with Nicole's approval; its embed
# hash is in skintone.stress.answerers. The local models use GPU 1; since the review of 2026-12-04 their answers are
# kept but not reported.
set -euo pipefail
cd "$(dirname "$0")/../.."
E='+exp=[D3_isic10k_train,I1_claude_max,Q3_lasso120_10c,M_topic,ANS_claude_sonnet,G1,R1]'
# the settings of the ridge run on the 7,000 training images (ridge 19bc6e97b79d), so that it is found in the cache
O='ridge.source=dir ridge.feature_sets=[all,lasso27,lasso60,rand27,rand60] ridge.final_sets=[all,lasso27,lasso60] ridge.compare_lesion_grouping=false'

# 1. the ISIC Archive images with a recorded Fitzpatrick type: metadata, the stress-test selection and its images,
#    and thumbnails of every labelled image outside the test split (public queries only; data/isic_fitzpatrick/)
.venv/bin/python -m qaemb.isic_fitzpatrick fetch
.venv/bin/python -m qaemb.isic_fitzpatrick select
.venv/bin/python -m qaemb.isic_fitzpatrick download
.venv/bin/python -m qaemb.isic_fitzpatrick thumbs

# 2. the manifest of the 397 stress-test images, and the two local models' answers to them
env -u ANTHROPIC_API_KEY .venv/bin/python -m qaemb.run stage=manifest "+exp=[D5_isic_fitz_stress,Q3_lasso120_10c,M_stateless,ANS_qwen7b,G1,R1]" tag=skintone-stress-manifest
export CUDA_VISIBLE_DEVICES=1
for a in ANS_qwen7b:qwen ANS_skingpt_r1:skingpt; do
  env -u ANTHROPIC_API_KEY .venv/bin/python -m qaemb.run stage=embed "+exp=[D5_isic_fitz_stress,Q3_lasso120_10c,M_stateless,${a%%:*},G1,R1]" tag="skintone-stress-${a##*:}"
done
# their embed hashes go into skintone.stress.answerers in conf/base.yaml

# 3. the case study (S21 skintone) and the page with its chapter (S20 valpage)
env -u ANTHROPIC_API_KEY .venv/bin/python -m qaemb.run stage=valpage "$E" tag=isic10k-skintone-case-study-rev4 $O

# then, by hand:
#   cp outputs/qaemb/valpage/<hash>/page.html project_narrative/index_v4_isic10k_val_cases.html
#   cp outputs/qaemb/valpage/<hash>/page.html project_narrative/index.html
