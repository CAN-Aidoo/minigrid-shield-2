#!/bin/bash
# Detached evaluation runner: 2 cells at a time, plan order, resumable; one instance at a time (flock).
cd /home/claude/minigrid-shield-2 || exit 1
exec 9>/tmp/mgs-batch/eval.lock; flock -n 9 || { echo "already running"; exit 0; }
python3 experiments/run.py --guard || { echo "GUARD REFUSED"; exit 2; }
python3 - <<'PY' > /tmp/mgs-batch/eval_ids.txt
import sys; sys.path.insert(0,"experiments"); import run
for c in run.plan("evaluation"):
    if c["kind"]=="eval" and not run.done(run.RAW,c["id"]): print(c["id"])
PY
echo "remaining eval: $(wc -l < /tmp/mgs-batch/eval_ids.txt) at $(date -u +%T)"
xargs -P 2 -I{} bash -c 't=$(date +%s); echo "start {} $(date -u +%T)"; python3 experiments/run.py --scored --cell {} || echo "FAIL {} exit $?"; echo "end {} $(( $(date +%s) - t ))s"' < /tmp/mgs-batch/eval_ids.txt
echo "eval runner finished $(date -u +%T)"
