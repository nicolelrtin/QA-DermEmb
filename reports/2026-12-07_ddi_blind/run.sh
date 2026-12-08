#!/usr/bin/env bash
# 2026-12-07. Stanford's Diverse Dermatology Images through the two local answering models (Qwen2.5-VL-7B and
# SkinGPT-R1) and their frozen models: stage ddi, data config D6_ddi.
#
# TO BE STARTED BY NICOLE in her own terminal, not by the coding agent. The set is under a research use agreement,
# so it stays in /home/ntin/restricted/ddi, outside the repository: put the download (ddi_metadata.csv and the images,
# unzipped, in any layout) into /home/ntin/restricted/ddi/raw first. Everything per image, the logs included, is
# written below /home/ntin/restricted/ddi; this script prints nothing about single images. Only aggregate tables come
# into the repository, in reports/2026-12-07_ddi_blind/results/<model>/.
#
# No request leaves this machine: the answering models run on the GPU, the pipeline refuses any other backend for this
# set, and the Anthropic key is removed from the environment all the same. About 35 minutes a model on one GPU.
set -euo pipefail
cd "$(dirname "$0")/../.."
DDI=/home/ntin/restricted/ddi
mkdir -p "$DDI/logs"
export CUDA_VISIBLE_DEVICES="${CUDA_VISIBLE_DEVICES:-1}"
export HF_HUB_OFFLINE=1    # the two models are already on disk; nothing is looked up online
echo "[ddi $(date +%Y-%m-%d-%H:%M:%S)] manifest from the set's metadata"
env -u ANTHROPIC_API_KEY .venv/bin/python -m qaemb.ddi prepare > "$DDI/logs/prepare.log" 2>&1 \
  || { echo "The manifest could not be written; the reason is in $DDI/logs/prepare.log"; exit 1; }
for a in ANS_qwen7b ANS_skingpt_r1; do
  echo "[ddi $(date +%Y-%m-%d-%H:%M:%S)] $a: answering and scoring (log: $DDI/logs/$a.log)"
  env -u ANTHROPIC_API_KEY .venv/bin/python -u -m qaemb.run stage=ddi "+exp=[D6_ddi,Q3_lasso120_10c,M_stateless,$a,G1,R1]" "tag=ddi-$a" \
    > "$DDI/logs/$a.log" 2>&1 || { echo "$a stopped; the reason is at the end of $DDI/logs/$a.log"; exit 1; }
done
echo "[ddi $(date +%Y-%m-%d-%H:%M:%S)] done. Aggregate tables: reports/2026-12-07_ddi_blind/results/"
echo "For your eyes, outside the repository: $DDI/outputs/ddi/<hash>/predictions.csv and disease_mapping_applied.csv"
