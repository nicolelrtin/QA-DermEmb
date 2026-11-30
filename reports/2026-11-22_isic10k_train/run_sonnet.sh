#!/usr/bin/env bash
# Sonnet 5.5 on the 7,000 train images of isic_10class_10000, 2026-11-22: one prompt per topic (34 per image), the 120
# lasso questions plus the control in its own prompt (Q3_lasso120_10c), full image size, Batch API, image cached for 1 h.
# Images go in chunks of 400 (claude.cache.chunk_units): one prompt per image first (writes the cache), then the other
# 33 prompts of those 400 images in one batch. assumed_hit_rate = 0.95 sets the cost projection from the pilot, where
# 98% of later prompts read the cached image. The spending check stops before any chunk that would take the total past
# claude.budget.checkpoint_usd ($400); rerun with claude.budget.approved_usd=<total> to continue (finished chunks are kept).
set -e
cd "$(dirname "$0")/../.."
.venv/bin/python -u -m qaemb.run stage=embed "+exp=[D3_isic10k_train,I1_claude_max,Q3_lasso120_10c,M_topic,ANS_claude_sonnet,G1,R1]" \
  claude.cache.assumed_hit_rate=0.95 tag=isic10k-train-sonnet "$@"
