# G2 Results: open the held-out set once?
Date: 2026-12-27   Paper class: standard   Commits: analysis 319cd33, audit b3c8061 (both pushed)
Decision requested: **approve G2** (open the held-out set once and run the confirmatory stage with the frozen artefacts) **or reject**, and decide items D1-D3 below. Nothing in the held-out set has been read.
Read these first: this file, `analysis/RESULTS.md`, `audit/P4_reproducibility.md`, `.lab/gates/G2_charter.md` (charter verdict, written after this packet).
Charter steward verdict: REVISE (packet only), then APPROVE-FOR-HUMAN with conditions 1-9 (`.lab/gates/G2_charter.md`). Packet corrected for M1-M5 on 2026-12-31.

## What the evaluation stage shows (MEASURED, `analysis/analyse.py`, evaluation days 2024-06-01 12:00 to 2024-08-31 12:00)
These are evaluation-stage results. The held-out stage is confirmatory (PROTOCOL 5.7); none of the following is a confirmed finding.

| Question | Evaluation-stage decision | Key numbers |
|---|---|---|
| Q1 coverage (α 0.10, primary sites, 8 confirmatory cells) | SAC **supported** at all 4 κ; MPC **inconclusive** at all 4 κ (by design: n = 56, k = 0 still gives eff-n CP UB 0.1037 > 0.10); overall **not supported** | SAC k/n = 4/262 (κ 1.2, 1.0, 0.8), 0/262 (κ 0.4); eff-n CP UB 0.049 / 0.024; covered-day shortfalls 0 of 104,240 certified run-days; secondary α 0.05 on the 8-site pool supported at all κ |
| Q2 fuel vs load-following | **refuted** at every κ (clause 3 condition met) | certified SAC +9.2 to +15.2 L/site-day, certified MPC +10.2 to +19.7 L/site-day (235-289% of LF). Unshielded MPC is below LF at every κ (−0.20 to −2.01 L/site-day); unshielded SAC is below LF only at κ 1.2 (−0.52 L), not significantly different at κ 1.0 (−0.16 L, CI −0.33 to +0.004), and above LF at κ 0.8 (+0.24 L) and κ 0.4 (+1.66 L) (`analysis/tables/q2_eval_classifier.csv`). Classifier: "certificate costly" for SAC and MPC at κ 1.2, for MPC only at κ 1.0, 0.8, 0.4 |
| Q3 vs rollout shield (SAC, W = d+1) | κ 0.8 and κ 0.4: **inconclusive / trade-off**; κ ≥ 1: **"only where" stands** | certificate has significantly fewer shortfall run-days at every κ (e.g. κ 0.4: 0 vs 753), but costs +5.8 to +8.8 L/site-day more than the rollout shield against a margin m of 0.20-0.31 L |

Refutation clauses of the approved question at the evaluation stage (`analysis/RESULTS.md`, last section): clause 1 not met; clause 2 not met (0 cases); **clause 3 met at all 4 κ**; clause 4 not met; "only where" not met.

Plain reading: the certificate keeps shortfalls rare (below α), and beats the rollout shield on shortfalls, but it burns more than twice load-following's fuel; the raw records suggest it forces the generator on for most steps (Director's and charter's ad-hoc count: `forced` = 273 of 288 steps on 4,720 of 7,040 S06 certified run-days; not yet produced by an analysis script, so not a paper number until it is). For SAC the policy itself also does not beat LF at κ ≤ 1.0, so at those cells the certificate is not the only reason SAC fails Q2. This was flagged as a risk before G1 (pilot 2.4-9.5× LF, `results/pilot/feasibility.md:33`; `results/pilot/cert_cost_probe.md`). The protocol forbids changing the certificate now; a held-out confirmation will most likely make the paper a pre-registered negative result on cost.

## Integrity (independent audit, `audit/P4_reproducibility.md`: PASS WITH ISSUES)
- Code freeze: all 3,232 manifests carry hash 694be8ff…; the committed code at every run-time commit hashes to it; the artefact cache rebuilds bit-identical.
- Timing: G1 → freeze → first scored run, in that order.
- Held-out: closed (every read filters dates; latest record 2024-08-30 12:00 operating day).
- Completeness: 192 of 192 cells, 3,104 arm files; 13 E cells were resumed arm by arm after interruptions (interrupted arms re-ran from the start); six arms re-simulated from scratch (from resumed cells; the audit says five, the charter's RUNLOG check says six) are bit-identical, and a full SAC retrain matched all policy tensors.
- Analysis: fresh-shell re-run byte-identical; auditor's own recomputation of Q1, clause 2, Q2 and Q3 matches.
- Director check: κ 0.4 SAC Q2 recomputed from raw JSON (+9.17 L, 234.7% of LF) matches.
- Issues: **MAJOR** `make all` is mis-wired (experiments target exits 1; validate overwrites `results/validation.json`). Fix before G3; it does not affect any number. MINOR items are listed in the audit; Issue 2 (the freeze hash covers `experiments/**/*.py` only, not the fitted-artefact cache or SAC models) is due before the held-out stage: add artefact and model sha256 to the manifests (folded into D1).

## Decisions needed from you
- **G2:** approve or reject opening the held-out set once.
- **D1 (needed to run the held-out stage at all):** the held-out loader was deliberately not built before G2 (`experiments/run.py:266-268`, "that loader is P4b work and is not implemented before G2"). Building it adds code after the freeze. Proposal: the experiment-lead writes it as the same frozen pipeline with the held-out filter lifted (PROTOCOL C6), touching no simulation, certificate, policy or analysis code, and adding artefact and SAC-model sha256 to the manifests (audit Issue 2). The new loader changes the 694be8ff… hash, so the auditor checks file by file that every other frozen file is unchanged and that the new code reproduces stored evaluation-day outputs exactly; one dated deviation with the new hashes is recorded before any held-out row is read; `make validate` is not re-run.
- **D2 (clause-2 tracing):** run records hold day totals only (`experiments/mgs/sim.py:154`), so a held-out covered-day shortfall could not be listed with its step and trace as PROTOCOL 5.1 asks. Option A (charter advises A: MPC arms are not bit-reproducible, so a case could not be re-traced later; B would itself be a deviation from PROTOCOL 5.1): add record-only logging of the step and trace on covered days with an avoidable shortfall (no change to any decision or number), as a dated deviation. Option B: no change; any case is listed by site, day and arm only, and the gap is stated as a limitation.
- **D3 (compute):** the held-out stage runs MPC on every held-out day (up to 1,520 MPC site-days, against 448 on the evaluation stage) plus all SAC arms on about 287 primary site-days. ASSUMED estimate from the evaluation stage (about 35 h wall including restarts): roughly 1.5-3 days of wall time on this 2-core workspace, with the same restart-and-relaunch watchdog. Nothing is cut; an overrun slips the schedule (PROTOCOL 8).

## Open alerts added since G1 (verbatim, `.lab/ALERTS.md`)
- AMBER 2026-12-26 research-director evaluation cells take ~6,300 s each (2 measured), so 64 eval cells need ~56 h on 2 cores vs 5.15 h + 9.84 h MPC projected (V20); overrun slips the schedule, nothing is cut (PROTOCOL §8 no-cut rule) results/raw/run_log_20261226T080621Z.txt:1
- AMBER 2026-12-26 research-director cloud environment shuts down when no agent or turn is active (uptime 0 min at 11:36 UTC); eval cells in progress are lost on each shutdown; a supervising agent now keeps the session alive results/RUNLOG.md:1
- AMBER 2026-12-27 statistician evaluation-stage Q2: certified SAC and MPC burn more fuel than LF at every kappa (+9.2 to +19.7 L/site-day, 235-289% of LF); clause-3 condition met at all 4 cells at the evaluation stage; author should see before G2 analysis/RESULTS.md:96
- AMBER 2026-12-27 statistician MPC solves hitting the 5 s limit exceed the 5.6 flag (5%) at kappa 1.2, 1.0, 0.8 (7.2-15.8% per kappa x arm, up to 33.6% at S12); those MPC results are flagged in every table analysis/tables/mpc_eval.csv:6
- AMBER 2026-12-27 statistician evaluation-stage MPC Q1 cells (n 56, first 14 days per site) cannot be 'supported' under the effective-n rule whatever k (UB at k=0 is 0.1037 > 0.10): inconclusive by design analysis/RESULTS.md:49
- AMBER 2026-12-27 statistician run records hold day totals only, so a clause-2 case cannot be listed with its step or trace as 5.1 requires (0 cases at the evaluation stage; matters if a held-out case occurs) experiments/mgs/sim.py:154
- AMBER 2026-12-27 reproducibility-auditor make all cannot reproduce the paper: experiments target runs run.py with no flag (exit 1) and validate overwrites frozen results/validation.json (wall-time V12c); headline numbers do reproduce via make analysis Makefile:4

No RED alert is open.
