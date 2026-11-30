#!/usr/bin/env bash
# Local answerers on GPU 1 (GPU 0 is used by another user), 2026-11-22. One question per prompt (the local models'
# established mode, image prefilled once per image), the 120 lasso questions plus the control (Q3_lasso120_10c).
#  1. Qwen2.5-VL-7B on the 1,000 beta images: readiness test for S10 on 120-question answers (and the 1,000-image result)
#  2. Qwen2.5-VL-7B on the 7,000 train images of isic_10class_10000
#  3. SkinGPT-R1 on the same 7,000
set -e
cd "$(dirname "$0")/../.."
export CUDA_VISIBLE_DEVICES=1
run() { .venv/bin/python -u -m qaemb.run stage=embed "+exp=[$1,Q3_lasso120_10c,M_stateless,$2,G1,R1]" tag="$3"; }
run D1_train       ANS_qwen7b     isic10k-qwen-beta1000
run D3_isic10k_train ANS_qwen7b     isic10k-train-qwen
run D3_isic10k_train ANS_skingpt_r1 isic10k-train-skingpt
