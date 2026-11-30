#!/usr/bin/env bash
# Continues the Sonnet run on the 7,000 train images (run_sonnet.sh) past the $400 checkpoint, 2026-11-23.
# Nicole approved $460 in total on the Console ledger (2026-11-23). The first chunks cost $11.70–13.90 each, which
# projects about $438 at the end. This waits for the running process to exit. If it stopped at the checkpoint
# (nothing is submitted then), it reruns run_sonnet.sh with claude.budget.approved_usd=460. The answer stage keeps
# its hash, so finished images are skipped and an already submitted batch is polled, not resent. If the process
# exited for any other reason (finished, error), nothing is rerun.
# Usage: continue_sonnet.sh <pid of the running qaemb.run process>
set -u
cd "$(dirname "$0")/../.."
pid=$1
log=outputs/qaemb/logs/isic10k_sonnet.log
while kill -0 "$pid" 2>/dev/null; do sleep 60; done
echo "[continue_sonnet $(date +%Y-%m-%d-%H:%M:%S)] process $pid exited" >> "$log"
if tail -n 5 "$log" | grep -q "checkpoint; nothing was submitted"; then
  echo "[continue_sonnet $(date +%Y-%m-%d-%H:%M:%S)] stopped at the checkpoint; rerunning with approved_usd=460" >> "$log"
  reports/2026-11-22_isic10k_train/run_sonnet.sh claude.budget.approved_usd=460 >> "$log" 2>&1
  echo "[continue_sonnet $(date +%Y-%m-%d-%H:%M:%S)] rerun exited with status $?" >> "$log"
else
  echo "[continue_sonnet $(date +%Y-%m-%d-%H:%M:%S)] not a checkpoint stop; nothing rerun" >> "$log"
fi
