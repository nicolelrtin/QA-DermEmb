#!/usr/bin/env bash
# The three runs of this report (2026-12-02). Everything upstream of the cluster stages is cached, so no answer is
# requested from any model; the key is removed from the environment all the same.
set -euo pipefail
cd "$(dirname "$0")/../.."
E='+exp=[D3_isic10k_train,I1_claude_max,Q3_lasso120_10c,M_topic,ANS_claude_sonnet,G1,R1]'
# the settings of the ridge run on the 7,000 training images (ridge 19bc6e97b79d), so that it is found in the cache
O='ridge.source=dir ridge.feature_sets=[all,lasso27,lasso60,rand27,rand60] ridge.final_sets=[all,lasso27,lasso60] ridge.compare_lesion_grouping=false'
for s in qclusters dxclusters trainpage; do
  env -u ANTHROPIC_API_KEY .venv/bin/python -m qaemb.run stage=$s "$E" tag=isic10k-$s-sonnet $O
done
# then, by hand: cp outputs/qaemb/trainpage/<hash>/page.html project_narrative/index_v2_isic10k_train.html
