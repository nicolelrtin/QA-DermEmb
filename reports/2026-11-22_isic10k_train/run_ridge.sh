#!/usr/bin/env bash
# S10 ridge on each answerer's answers to the 120 questions, 2026-11-22. Same nested CV and scores as the beta S10 run
# (5 repeats of 5-fold, grouped by patient, lambda by inner CV on log loss; AUROC and specificity at 95% sensitivity for
# benign vs malignant, balanced accuracy and macro-F1 for the ten subtypes). Question sets trimmed for time on 7,000
# images: all 120, the lasso's 27 and 60, and random 27 and 60 (lasso120/rand120 would repeat 'all' on a 120-question set).
# Sonnet is fitted on its Directional Score (its main model) and on P(yes); the local models give P(yes) only.
# Usage: run_ridge.sh <data config> <which: sonnet|qwen|skingpt|all>
set -e
cd "$(dirname "$0")/../.."
DATA=${1:-D3_isic10k_train}; WHICH=${2:-all}
R="ridge.feature_sets=[all,lasso27,lasso60,rand27,rand60] ridge.final_sets=[all] ridge.compare_lesion_grouping=false"
ridge() { .venv/bin/python -u -m qaemb.run stage=ridge "+exp=[$DATA,$1]" ridge.source=$2 $R tag="$3"; }
case $WHICH in sonnet|all)
  ridge "I1_claude_max,Q3_lasso120_10c,M_topic,ANS_claude_sonnet,G1,R1" dir  isic10k-ridge-sonnet-dir
  ridge "I1_claude_max,Q3_lasso120_10c,M_topic,ANS_claude_sonnet,G1,R1" orig isic10k-ridge-sonnet-pyes ;; esac
case $WHICH in qwen|all)    ridge "Q3_lasso120_10c,M_stateless,ANS_qwen7b,G1,R1"     orig isic10k-ridge-qwen-pyes ;; esac
case $WHICH in skingpt|all) ridge "Q3_lasso120_10c,M_stateless,ANS_skingpt_r1,G1,R1" orig isic10k-ridge-skingpt-pyes ;; esac
