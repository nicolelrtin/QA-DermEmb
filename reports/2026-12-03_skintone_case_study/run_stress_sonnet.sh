#!/usr/bin/env bash
# 2026-12-03, revised 2026-12-04. RUN on 2026-12-04 by the coordinating agent on approval given directly by Nicole (five-image test $0.20, all 397 $15.69; embed f6fe107e6938). Claude Sonnet 5.5 on the 397 stress-test images of the skin-tone case study (D5_isic_fitz_stress),
# with exactly the prompts of the training and validation images (120 questions and the direct question, one prompt per
# topic, image caching). It spends money on the Anthropic API.
#
# Budget. The 396 validation images of 2026-11-30 cost $13.74 ($0.0347 an image including a stopped first attempt),
# so 397 images are projected at about $12 to $14. State of the guard on 2026-12-04, as changed by the coordinating
# agent and relayed as Nicole's decision: claude.budget.period_start = 2026-12-01 in conf/base.yaml, so the pipeline
# counts December spend only ($0.00 so far) against the unchanged $400 checkpoint and $500 limit; the ledger file keeps
# the earlier rows ($483.67 through 2026-11-30). The agent that wrote this script did not start it, because an approval
# to spend reached it only through another agent; whoever starts it should have Nicole's word directly.
# Stop and report if the projection for the whole set passes $30.
#
# Step 1 answers five images (one of each recorded type) and prints what they cost. Step 2 answers all 397 and builds
# the embed; it runs only when the script is called with the word "all", and only if step 1 cost at most $0.045 an image.
set -u
cd "$(dirname "$0")/../.."
source ~/.bash_profile >/dev/null 2>&1   # ANTHROPIC_API_KEY
EXP="[D5_isic_fitz_stress,I1_claude_max,Q3_lasso120_10c,M_topic,ANS_claude_sonnet,G1,R1]"
LEDGER="import pandas as pd; print(round(pd.read_csv('outputs/qaemb/claude_spend.csv').iloc[:, -1].sum(), 4))"
before=$(.venv/bin/python -c "$LEDGER")
echo "[api $(date +%Y-%m-%d-%H:%M:%S)] ledger before: $before USD"
.venv/bin/python -u -m qaemb.run stage=answer "+exp=$EXP" "data.image_ids=[ISIC_0089649,ISIC_0139381,ISIC_0146743,ISIC_0153859,ISIC_0308490]" \
  claude.cache.assumed_hit_rate=0.95 tag=skintone-stress-sonnet-test5 || exit 1
after=$(.venv/bin/python -c "$LEDGER")
per=$(.venv/bin/python -c "print(round(($after - $before) / 5, 4))")
echo "[api $(date +%Y-%m-%d-%H:%M:%S)] five images cost $per USD an image; ledger now $after USD"
if [ "${1:-}" != "all" ]; then echo "Test only. Call the script with the word all to answer the 397 images."; exit 0; fi
if ! .venv/bin/python -c "import sys; sys.exit(0 if $per <= 0.045 else 1)"; then echo "More than 0.045 USD an image: stopping before the full run."; exit 1; fi
.venv/bin/python -u -m qaemb.run stage=embed "+exp=$EXP" \
  claude.cache.assumed_hit_rate=0.95 tag=skintone-stress-sonnet
echo "[api $(date +%Y-%m-%d-%H:%M:%S)] exited with status $?; ledger now $(.venv/bin/python -c "$LEDGER") USD"
# Afterwards: put the embed hash that run prints into skintone.stress.answerers (Claude Sonnet 5.5) in conf/base.yaml
# and run reports/2026-12-03_skintone_case_study/run.sh, which rescores the case study and rebuilds the page.
