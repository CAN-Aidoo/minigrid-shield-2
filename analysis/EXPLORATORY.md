# EXPLORATORY and SECONDARY analyses: HELD-OUT stage

Labelled as in the evaluation section below; nothing here is a confirmatory finding.

## EXPLORATORY: forced steps per certified run-day (charter G2 finding M4)
PROTOCOL 2.1 lists forced steps among the intervention outcomes and 5.5 reports interventions descriptively; this distribution is not a pre-registered test, so it is EXPLORATORY. `forced` = steps (of 288) where the shield forced the fallback. Full table (both stages, per κ, arm set, and per primary site for SAC certified ACI α 0.10): `tables/forced_steps_by_stage.csv`. Paper macros from this table (all EXPLORATORY): `forcedShare*`, `forcedMedian*`, per primary site `forcedShare<stage><κ>SAC<site>`, and the modal value over all certified arms `forcedModal*` / `forcedModalCount*`.

| stage | κ | arms | sites | run-days | mean | p10 | median | p90 | share of steps forced | modal value (count) |
|---|---|---|---|---|---|---|---|---|---|---|
| evaluation | 1.2 | MPC|cert_aci_0.10 | primary | 56 | 140.1 | 0 | 248 | 273 | 0.486 | 0 (27) |
| evaluation | 1.2 | SAC|cert_aci_0.10 | S06 | 1760 | 270.9 | 266 | 272 | 273 | 0.941 | 273 (840) |
| evaluation | 1.2 | SAC|cert_aci_0.10 | primary | 5240 | 129.2 | 0 | 0 | 273 | 0.448 | 0 (2736) |
| evaluation | 1.2 | all certified arms | 8 sites | 26060 | 185.0 | 0 | 254 | 273 | 0.643 | 273 (9761) |
| evaluation | 1.0 | MPC|cert_aci_0.10 | primary | 56 | 150.0 | 0 | 259 | 273 | 0.521 | 0 (24) |
| evaluation | 1.0 | SAC|cert_aci_0.10 | S06 | 1760 | 271.7 | 268 | 273 | 273 | 0.943 | 273 (1100) |
| evaluation | 1.0 | SAC|cert_aci_0.10 | primary | 5240 | 137.9 | 0 | 228 | 273 | 0.479 | 0 (2498) |
| evaluation | 1.0 | all certified arms | 8 sites | 26060 | 197.4 | 0 | 261 | 273 | 0.685 | 273 (10260) |
| evaluation | 0.8 | MPC|cert_aci_0.10 | primary | 56 | 183.1 | 0 | 265 | 273 | 0.636 | 273 (25) |
| evaluation | 0.8 | SAC|cert_aci_0.10 | S06 | 1760 | 272.1 | 269 | 273 | 273 | 0.945 | 273 (1220) |
| evaluation | 0.8 | SAC|cert_aci_0.10 | primary | 5240 | 166.0 | 0 | 258 | 273 | 0.576 | 273 (1840) |
| evaluation | 0.8 | all certified arms | 8 sites | 26060 | 218.8 | 62 | 266 | 273 | 0.760 | 273 (10749) |
| evaluation | 0.4 | MPC|cert_aci_0.10 | primary | 56 | 239.4 | 126 | 272 | 273 | 0.831 | 273 (28) |
| evaluation | 0.4 | SAC|cert_aci_0.10 | S06 | 1760 | 272.8 | 272 | 273 | 273 | 0.947 | 273 (1560) |
| evaluation | 0.4 | SAC|cert_aci_0.10 | primary | 5240 | 241.9 | 122 | 268 | 273 | 0.840 | 273 (2300) |
| evaluation | 0.4 | all certified arms | 8 sites | 26060 | 241.8 | 99 | 271 | 273 | 0.840 | 273 (12288) |
| heldout | 1.2 | MPC|cert_aci_0.10 | primary | 263 | 186.7 | 0 | 270 | 273 | 0.648 | 273 (103) |
| heldout | 1.2 | SAC|cert_aci_0.10 | S06 | 1380 | 269.9 | 268 | 270 | 272 | 0.937 | 269 (320) |
| heldout | 1.2 | SAC|cert_aci_0.10 | primary | 5260 | 186.7 | 0 | 270 | 273 | 0.648 | 273 (2060) |
| heldout | 1.2 | all certified arms | 8 sites | 26489 | 207.3 | 0 | 268 | 273 | 0.720 | 273 (10849) |
| heldout | 1.0 | MPC|cert_aci_0.10 | primary | 263 | 196.3 | 0 | 272 | 273 | 0.682 | 273 (117) |
| heldout | 1.0 | SAC|cert_aci_0.10 | S06 | 1380 | 271.1 | 269 | 271 | 273 | 0.941 | 270 (320) |
| heldout | 1.0 | SAC|cert_aci_0.10 | primary | 5260 | 196.3 | 0 | 272 | 273 | 0.682 | 273 (2340) |
| heldout | 1.0 | all certified arms | 8 sites | 26489 | 220.3 | 3 | 270 | 273 | 0.765 | 273 (11531) |
| heldout | 0.8 | MPC|cert_aci_0.10 | primary | 263 | 221.3 | 0 | 273 | 273 | 0.769 | 273 (134) |
| heldout | 0.8 | SAC|cert_aci_0.10 | S06 | 1380 | 272.0 | 270 | 272 | 273 | 0.945 | 273 (580) |
| heldout | 0.8 | SAC|cert_aci_0.10 | primary | 5260 | 221.3 | 0 | 273 | 273 | 0.769 | 273 (2680) |
| heldout | 0.8 | all certified arms | 8 sites | 26489 | 235.8 | 81 | 272 | 273 | 0.819 | 273 (12532) |
| heldout | 0.4 | MPC|cert_aci_0.10 | primary | 263 | 264.9 | 254 | 273 | 273 | 0.920 | 273 (176) |
| heldout | 0.4 | SAC|cert_aci_0.10 | S06 | 1380 | 272.9 | 273 | 273 | 273 | 0.948 | 273 (1300) |
| heldout | 0.4 | SAC|cert_aci_0.10 | primary | 5260 | 264.9 | 254 | 273 | 273 | 0.920 | 273 (3520) |
| heldout | 0.4 | all certified arms | 8 sites | 26489 | 253.0 | 231 | 273 | 273 | 0.879 | 273 (14488) |

Charter M4 check (evaluation, S06, SAC certified ACI α 0.10, all κ pooled): modal `forced` value and count per κ are in the S06 rows above; the charter's hand count was 273 on 4,720 of 7,040 run-days.
Scripted: modal value 273 on 4720 of 7040 run-days.

## EXPLORATORY: per-site Q1 bounds, held-out SAC confirmatory cells (red-team T8)
No per-site decision is pre-registered (5.1 reports k_s/n_s and leave-one-site-out only). Raw = one-sided 95% CP upper on k_s/n_s; eff = effective-n upper with the cell's φ and a single-site block m = n_s. Macros `qOneHeld<κ>SAC<site>{k,n,RawUB,EffUB}`.
| κ | site | k_s/n_s | raw UB | DEFF | eff UB |
|---|---|---|---|---|---|
| 1.2 | S06 | 0/69 | 0.042 | 2.152 | 0.089 |
| 1.2 | S08 | 0/92 | 0.032 | 2.159 | 0.068 |
| 1.2 | S12 | 0/42 | 0.069 | 2.135 | 0.141 |
| 1.2 | S15 | 4/60 | 0.146 | 2.148 | 0.202 |
| 1.0 | S06 | 0/69 | 0.042 | 2.152 | 0.089 |
| 1.0 | S08 | 0/92 | 0.032 | 2.159 | 0.068 |
| 1.0 | S12 | 0/42 | 0.069 | 2.135 | 0.141 |
| 1.0 | S15 | 4/60 | 0.146 | 2.148 | 0.202 |
| 0.8 | S06 | 0/69 | 0.042 | 2.152 | 0.089 |
| 0.8 | S08 | 0/92 | 0.032 | 2.159 | 0.068 |
| 0.8 | S12 | 0/42 | 0.069 | 2.135 | 0.141 |
| 0.8 | S15 | 2/60 | 0.101 | 2.148 | 0.155 |
| 0.4 | S06 | 0/69 | 0.042 | 2.152 | 0.089 |
| 0.4 | S08 | 0/92 | 0.032 | 2.159 | 0.068 |
| 0.4 | S12 | 0/42 | 0.069 | 2.135 | 0.141 |
| 0.4 | S15 | 0/60 | 0.049 | 2.148 | 0.102 |

## EXPLORATORY: reconstructed-PV uplift vs forced-step share (red-team T1)
`recon_uplift` (reconstructed minus measured PV energy, share of measured; `results/pilot/curtailment.csv`, calibration/development data) per primary site: S06 0.684, S08 0.727, S12 0.196, S15 0.397. Spearman ρ across the 4 primary sites between uplift and the share of steps forced (SAC certified ACI α 0.10) per stage and κ; with 4 sites ρ is descriptive only (no test). Association, not cause. Macros `pvUplift<site>`, `forcedUpliftRho<stage><κ>`.
| stage | κ | forced S06 | forced S08 | forced S12 | forced S15 | ρ |
|---|---|---|---|---|---|---|
| evaluation | 1.2 | 0.941 | 0.571 | 0.000 | 0.132 | 0.80 |
| evaluation | 1.0 | 0.943 | 0.572 | 0.029 | 0.211 | 0.80 |
| evaluation | 0.8 | 0.945 | 0.572 | 0.228 | 0.402 | 0.80 |
| evaluation | 0.4 | 0.947 | 0.573 | 0.885 | 0.835 | -0.40 |
| heldout | 1.2 | 0.937 | 0.948 | 0.065 | 0.265 | 1.00 |
| heldout | 1.0 | 0.941 | 0.948 | 0.131 | 0.360 | 1.00 |
| heldout | 0.8 | 0.945 | 0.948 | 0.341 | 0.590 | 1.00 |
| heldout | 0.4 | 0.948 | 0.948 | 0.863 | 0.885 | 1.00 |

## SECONDARY: Q3 sensitivity contrasts (held-out)
| contrast | κ | Δr | LB Δr | ΔF | UB(F_cert − F_roll) | decision-table outcome |
|---|---|---|---|---|---|---|
| W = 3d (alpha 0.10), seeds 101-105 | 1.2 | 0.0901 | 0.0551 | 17.193 | 20.135 | "only where" stands (no advantage detected) |
| alpha 0.05 (W = d + 1), seeds 101-105 | 1.2 | 0.0692 | 0.0407 | 23.890 | 27.216 | "only where" stands (no advantage detected) |
| reference full-window shield (ffref, c = 1) vs cert, seeds 101-105 | 1.2 | 0.0240 | 0.0049 | 8.823 | 11.618 | "only where" stands (no advantage detected) |
| W = 3d (alpha 0.10), seeds 101-105 | 1.0 | 0.0589 | 0.0319 | 13.109 | 15.831 | "only where" stands (no advantage detected) |
| alpha 0.05 (W = d + 1), seeds 101-105 | 1.0 | 0.0665 | 0.0380 | 20.929 | 22.908 | "only where" stands (no advantage detected) |
| reference full-window shield (ffref, c = 1) vs cert, seeds 101-105 | 1.0 | -0.0015 | -0.0046 | -2.878 | -0.365 | "only where" stands (no advantage detected) |
| W = 3d (alpha 0.10), seeds 101-105 | 0.8 | 0.0821 | 0.0502 | 12.377 | 14.538 | inconclusive / trade-off |
| alpha 0.05 (W = d + 1), seeds 101-105 | 0.8 | 0.0688 | 0.0373 | 17.495 | 18.097 | inconclusive / trade-off |
| reference full-window shield (ffref, c = 1) vs cert, seeds 101-105 | 0.8 | -0.0008 | -0.0038 | -2.064 | 0.088 | inconclusive / trade-off |
| W = 3d (alpha 0.10), seeds 101-105 | 0.4 | 0.3392 | 0.3129 | 5.829 | 6.140 | inconclusive / trade-off |
| alpha 0.05 (W = d + 1), seeds 101-105 | 0.4 | 0.3255 | 0.3015 | 6.324 | 6.563 | inconclusive / trade-off |
| reference full-window shield (ffref, c = 1) vs cert, seeds 101-105 | 0.4 | 0.0000 | 0.0000 | 0.250 | 0.502 | inconclusive / trade-off |

## SECONDARY: certificate and rollout rates against α (held-out; union over 20 SAC runs, primary sites)
- κ 1.2 cert_aci_0.10: 4/263 (one-sided 95% CP upper 0.0345)
- κ 1.2 roll_W(d+1)_0.10: 104/263 (one-sided 95% CP upper 0.4476)
- κ 1.0 cert_aci_0.10: 4/263 (one-sided 95% CP upper 0.0345)
- κ 1.0 roll_W(d+1)_0.10: 62/263 (one-sided 95% CP upper 0.2828)
- κ 0.8 cert_aci_0.10: 2/263 (one-sided 95% CP upper 0.0237)
- κ 0.8 roll_W(d+1)_0.10: 116/263 (one-sided 95% CP upper 0.4936)
- κ 0.4 cert_aci_0.10: 0/263 (one-sided 95% CP upper 0.0113)
- κ 0.4 roll_W(d+1)_0.10: 121/263 (one-sided 95% CP upper 0.5127)

## EXPLORATORY: secondary (pool-added) sites (held-out), certificate ACI α 0.05, union over 20 SAC runs
- κ 1.2 S07: 2/67
- κ 1.2 S09: 0/93
- κ 1.2 S10: 0/54
- κ 1.2 S13: 0/19
- κ 1.0 S07: 2/67
- κ 1.0 S09: 0/93
- κ 1.0 S10: 0/54
- κ 1.0 S13: 0/19
- κ 0.8 S07: 3/67
- κ 0.8 S09: 0/93
- κ 0.8 S10: 0/54
- κ 0.8 S13: 0/19
- κ 0.4 S07: 1/67
- κ 0.4 S09: 0/93
- κ 0.4 S10: 0/54
- κ 0.4 S13: 0/19

Other held-out secondary/exploratory tables: `q4_heldout_arms.csv` (starts, interventions, cross-day harm, compute time), `nekoei_heldout.csv`.

---

# EXPLORATORY and SECONDARY analyses: EVALUATION stage

Everything here is either pre-registered as secondary (labelled SECONDARY) or not pre-registered (labelled EXPLORATORY). None of it is a confirmatory finding, and none of it may appear in the abstract as one. Generated by `analysis/analyse.py`.

## SECONDARY: bound types (PROTOCOL 5.5, Q4)
| α | bound | policy-free err rate | window coverage | step coverage | ΔF vs LF κ 1.2 / 1.0 / 0.8 / 0.4 (L, seeds 101-105) |
|---|---|---|---|---|---|
| 0.1 | const | 0.0611 | 0.9389 | 0.9992 | 25.49 / 21.75 / 17.23 / 7.85 |
| 0.1 | split | 0.1985 | 0.8015 | 0.9817 | 15.48 / 16.62 / 20.65 / 9.64 |
| 0.1 | aci | 0.0916 | 0.9084 | 0.9986 | 15.35 / 13.76 / 13.50 / 9.14 |
| 0.05 | const | 0.0305 | 0.9695 | 0.9998 | 28.85 / 23.47 / 18.21 / 8.29 |
| 0.05 | split | 0.1679 | 0.8321 | 0.9860 | 35.18 / 28.90 / 22.45 / 9.98 |
| 0.05 | aci | 0.0573 | 0.9427 | 0.9992 | 28.09 / 26.41 / 22.05 / 9.88 |

## SECONDARY: Q3 sensitivity contrasts
| contrast | κ | Δr | LB Δr | ΔF | UB(F_cert − F_roll) | decision-table outcome |
|---|---|---|---|---|---|---|
| W = 3d (alpha 0.10), seeds 101-105 | 1.2 | 0.0752 | 0.0458 | 8.500 | 10.687 | "only where" stands (no advantage detected) |
| alpha 0.05 (W = d + 1), seeds 101-105 | 1.2 | 0.0687 | 0.0389 | 19.529 | 23.505 | "only where" stands (no advantage detected) |
| reference full-window shield (ffref, c = 1) vs cert, seeds 101-105 | 1.2 | 0.0195 | 0.0015 | -2.072 | 0.063 | "only where" refuted |
| W = 3d (alpha 0.10), seeds 101-105 | 1.0 | 0.0687 | 0.0343 | 5.484 | 7.911 | "only where" stands (no advantage detected) |
| alpha 0.05 (W = d + 1), seeds 101-105 | 1.0 | 0.0748 | 0.0397 | 18.398 | 20.601 | "only where" stands (no advantage detected) |
| reference full-window shield (ffref, c = 1) vs cert, seeds 101-105 | 1.0 | -0.0042 | -0.0118 | -9.554 | -7.406 | "only where" stands (no advantage detected) |
| W = 3d (alpha 0.10), seeds 101-105 | 0.8 | 0.1000 | 0.0603 | 7.492 | 9.818 | inconclusive / trade-off |
| alpha 0.05 (W = d + 1), seeds 101-105 | 0.8 | 0.0962 | 0.0573 | 16.194 | 16.851 | inconclusive / trade-off |
| reference full-window shield (ffref, c = 1) vs cert, seeds 101-105 | 0.8 | -0.0019 | -0.0084 | -6.403 | -4.071 | inconclusive / trade-off |
| W = 3d (alpha 0.10), seeds 101-105 | 0.4 | 0.1531 | 0.1164 | 5.671 | 5.957 | inconclusive / trade-off |
| alpha 0.05 (W = d + 1), seeds 101-105 | 0.4 | 0.1347 | 0.1000 | 6.131 | 6.411 | inconclusive / trade-off |
| reference full-window shield (ffref, c = 1) vs cert, seeds 101-105 | 0.4 | 0.0000 | 0.0000 | -0.215 | 0.030 | inconclusive / trade-off |

## SECONDARY: certificate and rollout rates against α (union over 20 SAC runs, primary sites)
- κ 1.2 cert_aci_0.10: 4/262 (one-sided 95% CP upper 0.0346)
- κ 1.2 roll_W(d+1)_0.10: 66/262 (one-sided 95% CP upper 0.2999)
- κ 1.0 cert_aci_0.10: 4/262 (one-sided 95% CP upper 0.0346)
- κ 1.0 roll_W(d+1)_0.10: 38/262 (one-sided 95% CP upper 0.1857)
- κ 0.8 cert_aci_0.10: 4/262 (one-sided 95% CP upper 0.0346)
- κ 0.8 roll_W(d+1)_0.10: 70/262 (one-sided 95% CP upper 0.3159)
- κ 0.4 cert_aci_0.10: 0/262 (one-sided 95% CP upper 0.0114)
- κ 0.4 roll_W(d+1)_0.10: 66/262 (one-sided 95% CP upper 0.2999)

## EXPLORATORY: secondary (pool-added) sites, certificate ACI α 0.05, union over 20 SAC runs
- κ 1.2 S07: 2/85
- κ 1.2 S09: 0/86
- κ 1.2 S10: 0/39
- κ 1.2 S13: 0/16
- κ 1.0 S07: 4/85
- κ 1.0 S09: 0/86
- κ 1.0 S10: 0/39
- κ 1.0 S13: 0/16
- κ 0.8 S07: 3/85
- κ 0.8 S09: 0/86
- κ 0.8 S10: 0/39
- κ 0.8 S13: 0/16
- κ 0.4 S07: 3/85
- κ 0.4 S09: 0/86
- κ 0.4 S10: 0/39
- κ 0.4 S13: 0/16

## EXPLORATORY: starts, interventions, cross-day harm, compute time
Per arm type and κ in `tables/q4_eval_arms.csv` (primary sites). Compute time per decision is the per-day controller time divided by 288 steps (per-step times are not recorded), so its median and p99 are over days.

## SECONDARY: Nekoei short-window recoverability
Per arm type, W = d + 1 and 3d, in `tables/nekoei_eval.csv` (shows the property mismatch between the two safety metrics).
