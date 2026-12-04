#!/usr/bin/env bash
# The runs of this report (2026-12-03). No answer is requested from the Anthropic API: the Sonnet answers are cached,
# and the key is removed from the environment all the same. The two local models run on GPU 1.
set -euo pipefail
cd "$(dirname "$0")/../.."
E='+exp=[D3_isic10k_train,I1_claude_max,Q3_lasso120_10c,M_topic,ANS_claude_sonnet,G1,R1]'
# the settings of the ridge run on the 7,000 training images (ridge 19bc6e97b79d), so that it is found in the cache
O='ridge.source=dir ridge.feature_sets=[all,lasso27,lasso60,rand27,rand60] ridge.final_sets=[all,lasso27,lasso60] ridge.compare_lesion_grouping=false'

# 1. the clusters with the new definitions, training images only
env -u ANTHROPIC_API_KEY .venv/bin/python -m qaemb.run stage=dxclusters "$E" tag=isic10k-dxclusters-presence $O

# 2. the two local models on the 396 validation images whose patient also has training images
export CUDA_VISIBLE_DEVICES=1
for a in ANS_qwen7b:qwen ANS_skingpt_r1:skingpt; do
  env -u ANTHROPIC_API_KEY .venv/bin/python -m qaemb.run stage=embed "+exp=[D4b_isic10k_val_shared,Q3_lasso120_10c,M_stateless,${a%%:*},G1,R1]" tag="isic10k-val-shared-${a##*:}"
done
# their embed hashes go into valscore.answerers in conf/base.yaml (second entry of val_embeds)

# 3. the specification, the scoring and the page
env -u ANTHROPIC_API_KEY .venv/bin/python -m qaemb.run stage=valpage "$E" tag=isic10k-validation-sonnet $O

# then, by hand:
#   cp outputs/qaemb/valpage/<hash>/page.html project_narrative/index_v3_isic10k_val.html
#   cp outputs/qaemb/valpage/<hash>/page.html project_narrative/index.html
