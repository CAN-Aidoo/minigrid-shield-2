# Alerts (algedonic channel)
Format: `RED|AMBER <YYYY-MM-DD> <agent> <issue> <file:line>`. RED stops the pipeline until the human clears it.
AMBER 2026-12-24 literature-scout near neighbours (Nekoei 2512.01046, Looney 2610.40078, Vemula 2611.34779) narrow the novelty claim lit/landscape.md:84
AMBER 2026-12-24 venue-strategist follow-up must have little overlap with the predecessor letter and preprint (doi:10.31224/9162); cite and disclose .lab/gates/venue.md:21
AMBER 2026-12-24 research-director real-data usability untested (Renewvia download, curtailed PV) lit/landscape.md:36
AMBER 2026-12-24 charter-steward refutation clause lacks a κ≥1 "only where" refutation and "both inner policies" is ambiguous .lab/gates/G0_novelty.md:16
AMBER 2026-12-24 charter-steward CC BY-SA share-alike conflicts with Charter item 1 data licence; ruling needed lit/landscape.md:40
AMBER 2026-12-24 research-director measured load is censored during outages (zero AC consumption 22-43% of samples at generator sites, mostly at night with low SoC) results/datacheck/DATACHECK.md:16
AMBER 2026-12-24 theory-lead ACI day-level guarantee is vacuous on 60-150 held-out days unless gamma >~ 0.3; Q1 must rest on the CP test, gamma fixed at G1 theory/P1_P2_sketch.md:122
AMBER 2026-12-24 simulation-engineer logger clock jump (2024-03-11) uncorrected in the P0 data check; its hour-of-day statements are approximate results/datacheck/DATACHECK.md:16
AMBER 2026-12-24 research-director P0 data check (2026-12-24, before the held-out rule was set at G0) computed site summaries over all dates incl. >= 2024-09-01 (counts, completeness, zero-load shares, maxima; no model fit); disclose in PROTOCOL experiments/data_check.py:14
AMBER 2026-12-24 derivation-checker D1: older-vintage certificates use the tail bound inside the latest horizon, so a shortfall day can have a covered score; P1(ii)/P2(a) not 'proved' until D1, D2 fixed theory/P1_P2_sketch.md:154
AMBER 2026-12-24 ml-systems-engineer 9-minute rollout window not representable on a 5-min plant with a multi-step generator start; propose W = d+1 steps (Nekoei's 9 min = 8-min max blockage + 1); approved-question wording needs an author decision at G1 results/pilot/nekoei_shield_notes.md
AMBER 2026-12-24 statistician S11 has no held-out day (last date 2024-06-30): held-out pool is at most 8 sites, not 9 analysis/POWER.md:40
AMBER 2026-12-24 statistician Q1 at alpha=0.05 is underpowered on the 4 primary sites (dependence-adjusted P(refute|2alpha)=0.778, P(support|alpha/2)=0.407); needs the 8-site pool or is reported with that power analysis/POWER.md:92
AMBER 2026-12-24 statistician all fuel variances for Q2/Q3 MDDs are borrowed from the predecessor synthetic plant; re-estimate on dev days before G1 or disclose analysis/POWER.md:143
AMBER 2026-12-24 experiment-lead drafted sizing (max-bin N_L/N_net, 4 h battery) makes kappa_low rule fail (default 0.5), LF fuel ~0 at S06 and rollout AS days ~0/846 at kappa_low: Q2/Q3 near-degenerate; author decision P2/P3 needed before G1 (C1-C3) results/pilot/feasibility.md:22
AMBER 2026-12-24 experiment-lead measured calibration-day fuel scale and variance differ from POWER borrowed values (LF 1.9-7.6 L/day vs 20.55; cv_d 0.07-0.83 vs 0.10); constant-eps pilot certificate burns 2.4-9.5x LF fuel: power.py re-run and Q2 risk results/pilot/feasibility.md:55
AMBER 2026-12-24 research-director update: statistician's borrowed-variance alert resolved by calibration-day measurement (analysis/POWER.md changelog); earlier statistician alert line references shifted, see current POWER.md analysis/POWER.md:1
AMBER 2026-12-24 statistician Q2 for SAC is underpowered: power 0.52-0.59 to detect a 5% saving with 10 seeds (seed variance dominates); MPC arm carries Q2 analysis/POWER.md:1
AMBER 2026-12-25 experiment-lead certificate cost on calibration days (fixed split/const levels, LF inner, d 3): certified LF burns 1.5-11x LF fuel and forces F on up to 95% of steps (window infeasible at q 6-14 sigma); Q2 substantively at risk before any scored run results/pilot/cert_cost_probe.md
AMBER 2026-12-25 experiment-lead V7: primary site S08 has 41 < 50 tail-test calibration days; kept and flagged per V7 results/validation.json
AMBER 2026-12-25 experiment-lead V9 fails only at S14 (unused generator site, no PV record in the 30 days before the jump); deviation proposal DP-3; plus DP-1 (CE-MPC horizon), DP-2 (V17 constant), DP-4 (V12(c) 4.2-6.5% timeouts across runs) results/validation/DEVIATION_PROPOSALS.md
AMBER 2026-12-26 research-director evaluation cells take ~6,300 s each (2 measured), so 64 eval cells need ~56 h on 2 cores vs 5.15 h + 9.84 h MPC projected (V20); overrun slips the schedule, nothing is cut (PROTOCOL §8 no-cut rule) results/raw/run_log_20261226T080621Z.txt:1
