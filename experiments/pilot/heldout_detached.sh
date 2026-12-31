#!/bin/bash
# Detached held-out runner (post-G2, deviation 2026-12-31): L cells, then E cells; 2 at a time, plan order, resumable; flock.
cd /home/claude/minigrid-shield-2 || exit 1
export MGS2_HELDOUT_UNLOCK_POST_G2=1
exec 9>/tmp/mgs-batch/heldout.lock; flock -n 9 || { echo "already running"; exit 0; }
python3 experiments/run.py --guard || { echo "GUARD REFUSED"; exit 2; }
for kind in levels eval; do
python3 - "$kind" <<'PY' > /tmp/mgs-batch/heldout_ids_$kind.txt
import sys; sys.path.insert(0,"experiments"); import run
for c in run.plan("heldout"):
    if c["kind"]==sys.argv[1] and not run.done(run.RAW,c["id"]): print(c["id"])
PY
echo "remaining $kind: $(wc -l < /tmp/mgs-batch/heldout_ids_$kind.txt) at $(date -u +%T)"
xargs -P 2 -I{} bash -c 't=$(date +%s); echo "start {} $(date -u +%T)"; python3 experiments/run.py --scored --stage heldout --cell {} || echo "FAIL {} exit $?"; echo "end {} $(( $(date +%s) - t ))s"' < /tmp/mgs-batch/heldout_ids_$kind.txt
done
echo "heldout runner finished $(date -u +%T)"
