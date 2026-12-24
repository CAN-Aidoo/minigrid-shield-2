#!/bin/sh
# SPDX-License-Identifier: MIT
# PILOT timing matrix; each process is time-bounded well under 5 min.
cd "$(dirname "$0")" || exit 1
B="timeout 280 python3 -B bench_rl.py"
export OMP_NUM_THREADS=1
$B env 0 1 20 0 1 env_unshielded
$B env 0 1 20 1 1 env_shielded
for u in 64 128; do
  $B sac $u 1 60 0 1 sac${u}_tf1
  $B sac $u 4 60 0 1 sac${u}_tf4
  $B ppo $u 1 60 0 1 ppo${u}
done
$B sac 128 4 60 1 1 sac128_tf4_shielded
$B sac 128 1 60 0 1 sac128_tf1_rep2
$B sac 128 4 60 0 1 sac128_tf4_rep2
OMP_NUM_THREADS=2 $B sac 128 1 60 0 2 sac128_tf1_2threads
# two jobs side by side, one thread each
for tf in 1 4; do
  $B sac 128 $tf 60 0 1 conc_tf${tf}_a & 
  $B sac 128 $tf 60 0 1 conc_tf${tf}_b &
  wait
done
