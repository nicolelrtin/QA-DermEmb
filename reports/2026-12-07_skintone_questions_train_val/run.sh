#!/usr/bin/env bash
# 2026-12-07. Claude Sonnet 5.5 answers the eight skin tone questions (question set Q4_skintone8: Monk 1-3, 4-7, 8-10,
# Fitzpatrick I-II, III-IV, V-VI, yellow undertone, lighting) on the validation and training images of the 10,000-image
# set, one prompt per image, exactly as on the 397 stress-test images on 2026-12-04 (image cache off, batches).
# Approved by Nicole directly on 2026-12-07 ("Go ahead with fitz and monk as well"). The test split is not touched.
# For interpretation only: the answers enter no model.
#
# Budget. The 397 stress-test images cost $0.0063 an image, so 1,500 validation images are projected at about $9.50 and
# 7,000 training images at about $44, $54 in all, against the $400 December checkpoint ($18.42 spent so far).
# The validation images go first; the training images are sent only if validation cost at most $0.008 an image.
set -u
cd "$(dirname "$0")/../.."
source ~/.bash_profile >/dev/null 2>&1   # ANTHROPIC_API_KEY
LEDGER="import pandas as pd; print(round(pd.read_csv('outputs/qaemb/claude_spend.csv').iloc[:, -1].sum(), 4))"
run() {  # data config, tag
  .venv/bin/python -u -m qaemb.run stage=embed "+exp=[$1,I1_claude_max,Q4_skintone8,M_topic,ANS_claude_sonnet,G1,R1]" \
    claude.cache.image=false "tag=$2"
}
before=$(.venv/bin/python -c "$LEDGER")
echo "[api $(date +%Y-%m-%d-%H:%M:%S)] ledger before: $before USD"
run D4_isic10k_val skintone-questions-val || exit 1
run D4b_isic10k_val_shared skintone-questions-val-shared || exit 1
after=$(.venv/bin/python -c "$LEDGER")
per=$(.venv/bin/python -c "print(round(($after - $before) / 1500, 5))")
echo "[api $(date +%Y-%m-%d-%H:%M:%S)] validation: $per USD an image; ledger now $after USD"
if ! .venv/bin/python -c "import sys; sys.exit(0 if $per <= 0.008 else 1)"; then echo "More than 0.008 USD an image: stopping before the training images."; exit 1; fi
run D3_isic10k_train skintone-questions-train
echo "[api $(date +%Y-%m-%d-%H:%M:%S)] exited with status $?; ledger now $(.venv/bin/python -c "$LEDGER") USD"

# afterwards: the readings against the recorded Fitzpatrick type and by kind of image (S23 toneread; no API call, no model scored)
env -u ANTHROPIC_API_KEY .venv/bin/python -m qaemb.run stage=toneread "+exp=[D3_isic10k_train,I1_claude_max,Q3_lasso120_10c,M_topic,ANS_claude_sonnet,G1,R1]" tag=skintone-questions-reading
