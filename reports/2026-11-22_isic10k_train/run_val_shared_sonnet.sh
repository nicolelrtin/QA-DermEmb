#!/usr/bin/env bash
# 2026-11-30. Nicole: images whose patient also has train images are acceptable, as long as each lesion is in one split
# only (checked: no lesion_id is in more than one split of isic_10class_10000). So the 396 val images that D4_isic10k_val
# set aside are answered now (D4b_isic10k_val_shared), with exactly the prompts of the 1,104 (run_overnight_2026-11-29.sh).
# Ledger $469.93 before; about $12 projected ($33.72 for 1,104 images); Nicole: go ahead while the total stays under
# $500, so approved_usd = 490 (the hard limit_usd is 500). The first try stopped at the checkpoint after the warm-up
# batch ($2.85; the rest projected at $20.86 with margin, total $493.64), so it was rerun with approved_usd = 494.
set -u
cd "$(dirname "$0")/../.."
source ~/.bash_profile >/dev/null 2>&1   # ANTHROPIC_API_KEY
.venv/bin/python -u -m qaemb.run stage=embed "+exp=[D4b_isic10k_val_shared,I1_claude_max,Q3_lasso120_10c,M_topic,ANS_claude_sonnet,G1,R1]" \
  claude.cache.assumed_hit_rate=0.95 claude.budget.approved_usd=494 tag=isic10k-val-shared-sonnet
echo "[api $(date +%Y-%m-%d-%H:%M:%S)] exited with status $?"
