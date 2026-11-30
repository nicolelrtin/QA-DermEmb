#!/usr/bin/env bash
# Overnight 2026-11-29, decided with Nicole the same evening. Three lanes run side by side; nothing here scores the
# validation images (they are answered only; models are fixed on the train CV first, then scored on val once).
#  api : Sonnet 5.5 on the 1,104 val images kept (D4_isic10k_val: 396 that share a patient with train set aside),
#        exactly the training prompts (all 120 questions + control, topic mode, full image size, image cache).
#        Ledger $436.21 before; about $35 projected; Nicole approved $48 more, so approved_usd = 484.
#  gpu : Qwen2.5-VL-7B, then SkinGPT-R1, on the same 1,104 val images (GPU 1; GPU 0 belongs to another user).
#  cpu : on the 7,000 train images, one after another: S10 ridge for Sonnet (Directional Score), S6 lasso alone on
#        Sonnet's Directional Score (benign vs malignant and ten subtypes; which of the 120 questions it keeps),
#        S10 ridge for SkinGPT-R1, S10 ridge for Sonnet's P(yes). Qwen's S10 ran on 2026-11-23 (ridge c5245eb1e07a).
set -u
cd "$(dirname "$0")/../.."
L=outputs/qaemb/logs
PY=".venv/bin/python -u -m qaemb.run"
stamp() { date +%Y-%m-%d-%H:%M:%S; }

api() {
  source ~/.bash_profile >/dev/null 2>&1   # ANTHROPIC_API_KEY is set there (login shells only)
  $PY stage=embed "+exp=[D4_isic10k_val,I1_claude_max,Q3_lasso120_10c,M_topic,ANS_claude_sonnet,G1,R1]" \
    claude.cache.assumed_hit_rate=0.95 claude.budget.approved_usd=484 tag=isic10k-val-sonnet
  echo "[api $(stamp)] exited with status $?"
}

gpu() {
  export CUDA_VISIBLE_DEVICES=1
  for a in ANS_qwen7b:qwen ANS_skingpt_r1:skingpt; do
    $PY stage=embed "+exp=[D4_isic10k_val,Q3_lasso120_10c,M_stateless,${a%%:*},G1,R1]" tag="isic10k-val-${a##*:}"
    echo "[gpu $(stamp)] ${a##*:} exited with status $?"
  done
}

cpu() {
  SON="I1_claude_max,Q3_lasso120_10c,M_topic,ANS_claude_sonnet,G1,R1"
  R="ridge.feature_sets=[all,lasso27,lasso60,rand27,rand60] ridge.final_sets=[all,lasso27,lasso60] ridge.compare_lesion_grouping=false"
  $PY stage=ridge "+exp=[D3_isic10k_train,$SON]" ridge.source=dir $R tag=isic10k-ridge-sonnet-dir
  echo "[cpu $(stamp)] sonnet dir ridge exited with status $?"
  $PY stage=classify "+exp=[D3_isic10k_train,$SON]" "classify.models=[l1]" "classify.sources=[dir]" \
    "classify.tasks=[s1_2c,flat_10c]" tag=isic10k-lasso-sonnet-dir
  echo "[cpu $(stamp)] sonnet dir lasso exited with status $?"
  $PY stage=ridge "+exp=[D3_isic10k_train,Q3_lasso120_10c,M_stateless,ANS_skingpt_r1,G1,R1]" ridge.source=orig $R \
    tag=isic10k-ridge-skingpt-pyes
  echo "[cpu $(stamp)] skingpt ridge exited with status $?"
  $PY stage=ridge "+exp=[D3_isic10k_train,$SON]" ridge.source=orig $R tag=isic10k-ridge-sonnet-pyes
  echo "[cpu $(stamp)] sonnet pyes ridge exited with status $?"
}

api > $L/isic10k_val_sonnet.log 2>&1 &
gpu > $L/isic10k_val_local.log 2>&1 &
cpu > $L/isic10k_ridge_7k.log 2>&1 &
wait
echo "[overnight $(stamp)] all lanes finished" >> $L/isic10k_ridge_7k.log
