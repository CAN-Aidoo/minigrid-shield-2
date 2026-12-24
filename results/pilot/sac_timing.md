# PILOT: SAC / PPO / CE-MPC timing (G0 condition 6)

**PILOT. Timing only, not a result.** Synthetic predecessor env (`/home/claude/minigrid-shield/experiments/sim`, DEV seeds), no Renewvia or held-out data.
No policy quality was measured: whether 2e5 or 5e5 steps lets SAC beat load-following is UNVERIFIED.

## Environment (MEASURED)
2 vCPU Intel Xeon @ 2.10 GHz, 7 GB, no GPU. Python 3.13.18; torch 2.15.0+cu132 (CUDA available: False); stable_baselines3 2.9.2; gymnasium 1.4.0;
cloudpickle 3.1.2; numpy 2.5.3; scipy 1.18.1; pandas 3.0.5; pvlib 0.16.1.
The CPU wheel index download.pytorch.org is refused by the agent proxy (HTTP 403), so the default PyPI build was installed (same as the predecessor).

## Rates (scripts: experiments/pilot/bench_rl.py, run_bench.sh; raw: raw/*.json)
MLP [units, units], batch 256, one gradient step per `train_freq` env steps, 60 s per run, 11 observation features including forecast summaries.
`pure` = gradient updates/s with no env stepping. `load` = 1-min load average at start and end. Another agent's job ran during part of the first matrix.

| run | env steps/s | updates/s | pure updates/s | load |
|---|---|---|---|---|
| conc_tf1_a | 87 | 87 | 75 | 1.7-2.3 |
| conc_tf1_b | 90 | 90 | 75 | 1.7-2.3 |
| conc_tf4_a | 318 | 79 | 135 | 2.3-2.1 |
| conc_tf4_b | 334 | 84 | 112 | 2.3-2.1 |
| env_shielded | 11148 | - | - | 0.9-0.9 |
| env_unshielded | 29278 | - | - | 0.5-0.9 |
| ppo128 | 1995 | 39 | - | 2.1-2.0 |
| ppo64 | 1208 | 24 | - | 2.1-2.0 |
| sac128_tf1 | 85 | 85 | 110 | 2.0-2.2 |
| sac128_tf1_2threads | 107 | 107 | 117 | 1.0-1.7 |
| sac128_tf1_rep2 | 131 | 131 | 130 | 1.2-1.1 |
| sac128_tf4 | 300 | 75 | 115 | 2.2-2.1 |
| sac128_tf4_rep2 | 369 | 92 | 133 | 1.0-1.0 |
| sac128_tf4_shielded | 319 | 80 | 107 | 2.0-2.0 |
| sac64_tf1 | 134 | 134 | 164 | 0.9-1.5 |
| sac64_tf4 | 453 | 113 | 160 | 1.6-2.1 |

Reading: one thread per job is best (2 threads were not faster). Repeat runs of the same setting differ by up to about 1.5x (load), so treat wall times as +/- 50%.
The shield in the training loop barely changes SAC speed (gradient time dominates). PPO is several times faster per step (PPO updates/s count minibatch updates).

## Grid cost (experiments/pilot/grid_cost.py; N = training env steps per run)
Aggregate rate with 2 parallel jobs (SAC 2x128): tf1 = 177 env steps/s, tf4 = 652 env steps/s.
Wall hours = runs x N / aggregate rate / 3600. Training only.

| design | runs | tf1 N=2e5 | tf1 N=5e5 | tf4 N=2e5 | tf4 N=5e5 |
|---|---|---|---|---|---|
| A. one policy, no retraining per kappa/d, 5 seeds | 5 | 1.6 | 3.9 | 0.4 | 1.1 |
| A. one policy, no retraining per kappa/d, 10 seeds | 10 | 3.1 | 7.8 | 0.9 | 2.1 |
| B. retrain per kappa x d (3x2), trained unshielded, 5 seeds | 30 | 9.4 | 23.5 | 2.6 | 6.4 |
| B. retrain per kappa x d (3x2), trained unshielded, 10 seeds | 60 | 18.8 | 47.1 | 5.1 | 12.8 |
| C. as B with d at 3 levels (3x3), 5 seeds | 45 | 14.1 | 35.3 | 3.8 | 9.6 |
| C. as B with d at 3 levels (3x3), 10 seeds | 90 | 28.2 | 70.6 | 7.7 | 19.2 |
| D. as B, trained shielded per bound(3) x alpha(2), 5 seeds | 180 | 56.5 | 141.2 | 15.3 | 38.4 |
| D. as B, trained shielded per bound(3) x alpha(2), 10 seeds | 360 | 113.0 | 282.5 | 30.7 | 76.7 |

CE-MPC wall hours on 2 cores for 100 evaluation days per arm (ASSUMED D) = arms x D x s_per_day / 2 / 3600.

| MPC config | mip gap | s/day | 6 arms (kappa x d, one bound, one alpha) | 36 arms (full) |
|---|---|---|---|---|
| 15 min, 24 h | 0.01 | 186 | 15.5 | 93.0 |
| 15 min, 24 h | 0.001 | 340 | 28.3 | 170.0 |
| 30 min, 24 h | 0.001 | 75 | 6.2 | 37.5 |
| 5 min, 6 h | 0.01 | 880 | 73.3 | 440.0 |
| 5 min, 24 h (20 s limit) | 0.001 | 5764 | 480.3 | 2882.0 |

Design B assumes one pooled, normalised policy across sites. **Per-site training multiplies every training row by the number of sites** (the P0 data check lists 9 sites with >= 300 days).
Design A (no retraining) is cheaper but confounds the kappa and d effects with policy mismatch.
Certificate evaluation is cheap: the shielded env runs at about 11,000 steps/s (table above), so a 288-step day takes well under 0.1 s.

## CE-MPC (experiments/pilot/bench_cempc.py; raw/cempc.json, raw/cempc_gap1pct.json)
Predecessor `sim/mpc.py` MILP (HiGHS via scipy) with eps = 0, so ub = nhat. States sampled along load-following rollouts on 4 synthetic days; one thread.

| config | mip gap | solves timed | median s | mean s | p95 s | max s | limit hits (20 s) |
|---|---|---|---|---|---|---|---|
| 15min_24h | 0.01 | 26 | 1.71 | 1.94 | 4.29 | 5.64 | 0 |
| 5min_6h | 0.01 | 17 | 0.35 | 3.06 | 12.13 | 13.29 | 0 |
| 5min_6h | 0.001 | 9 | 3.34 | 4.59 | 13.41 | 16.24 | 0 |
| 5min_12h | 0.001 | 4 | 8.50 | 9.11 | 12.62 | 13.05 | 0 |
| 15min_24h | 0.001 | 12 | 2.76 | 3.54 | 7.75 | 9.85 | 0 |
| 30min_24h | 0.001 | 22 | 1.50 | 1.56 | 2.42 | 4.34 | 0 |
| 5min_24h | 0.001 | 2 | 20.01 | 20.01 | 20.02 | 20.02 | 2 |
| 5min_24h_LP | 0.001 | 48 | 0.03 | 0.04 | 0.05 | 0.05 | 0 |

The 5-min/24-h MILP hits the 20 s limit on every solve tried (n = 2): not tractable. The LP relaxation is fast but drops on/off and minimum load, so it is not a substitute.
Samples are small and tails heavy; real days may differ.

**Proposal:** 15-min model step (d = 3 five-min steps = 1 step exactly), 24 h horizon (N = 96), re-solve every 15 min, first action held for three 5-min plant steps, gap 1e-2, time limit 5 s (limit not itself timed; the gap-1e-2 maximum was 5.6 s).
Forecast is block-averaged for the MILP; the certificate shield stays on the 5-min plant. Fallback if time runs short: 30-min step (timed at gap 1e-3 it is about 2.5x cheaper than the 15-min gap-1e-2 row), at the price of a start delay rounded up to 30 min for d = 3.
Code change needed: `RobustMPC.act` uses one `ub` for both the MILP and the shield; the CE arm must plan on nhat and be shielded with the certificate bound.

## What fits in 24-48 h
Proposed plan: design B, SAC [128,128], train_freq 4, trained unshielded, N = 5e5, plus CE-MPC (15 min, gap 1e-2) on the 6 kappa x d arms at one bound and alpha.
- 10 seeds: 12.8 h training + 15.5 h MPC = 28.3 h. Fits 48 h, not 24 h.
- 5 seeds: 6.4 h + 15.5 h = 21.9 h. Fits 24 h with little margin.
- Not in these totals: hyperparameter tuning, reruns, LF / rollout-shield / SAC evaluation passes, real-data forecaster fitting.
- Does not fit: CE-MPC on all 36 arms (93 h), shielded training per bound x alpha with 10 seeds (30.7 h at N = 2e5, 76.7 h at N = 5e5, before MPC).

Before freezing N: run one SAC training to 5e5 at train_freq 4 and one at train_freq 1 on DEV data and compare with load-following. A lower update ratio buys speed at unknown quality cost.

## Cut order if it does not fit
Choices to record in PROTOCOL.md that save compute without removing a grid level: (a) train unshielded, shield at deployment; (b) train_freq 4; (c) 15-min CE-MPC; (d) two parallel single-thread jobs.
CE-MPC on one bound and alpha only is a real reduction of the positive-control arm and must be recorded as a cut.
Then follow the charter order (G0_charter.md checklist item 13): 1. d levels 3 -> 2; 2. SAC seeds 10 -> 5; 3. alpha 2 -> 1; 4. bound types 3 -> 2 (keep constant eps and window-level ACI). Never cut held-out size below the G1 power calculation.
Note: items 3 and 4 save evaluation (mostly MPC) time only, not SAC training, when training is unshielded.
