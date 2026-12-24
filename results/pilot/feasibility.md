# PILOT: experiment-lead feasibility sign-off for PROTOCOL.md (draft revision 2, not frozen)

Date: 2026-12-24. Author of this file: experiment-lead. **PILOT, calibration days only** (operating days ending ≤ 2024-06-01 12:00);
no held-out row, no site name and no evaluation-split outcome was read. Nothing here is a result.
Evidence labels: MEASURED (`results/pilot/fuel_variance.md` / `.csv`, produced by `python3 -B experiments/pilot/fuel_variance.py`,
cold run 512 s, final cached run 386 s, on this 2-vCPU workspace; table numbers in brackets refer to its sections), SOURCED (file:line, verbatim),
INFERENCE, UNVERIFIED.

## Sign-off block (text for the PROTOCOL sign-off table, row "experiment-lead")

> experiment-lead: **SIGNED WITH CHANGES C1-C10** (2026-12-24). The final grid can be built and run on this workspace within the
> section 8 budget (re-projection 25.2 h, below). As drafted, however, the plant sizing makes the κ_low rule fall to its default,
> LF burns almost no fuel at S06, and the rollout shield has almost no avoidable-shortfall days, so Q2 and Q3 are close to
> degenerate. C1-C3 (sizing, battery hours, κ_low ladder) are author decisions under choices P2 and P3. C4-C10 are text and code
> items. Evidence: `results/pilot/feasibility.md`, `results/pilot/fuel_variance.md`.

## Ratings per grid element

| # | Element (PROTOCOL section) | Rating | Key evidence |
|---|---|---|---|
| 1 | Plant sizing: N_L, N_net = max of 5-min means (§3 "Plant per site") | **NEEDS CHANGE (C1)** | single bins set the size: S06 max net 6.016 kW vs p99.9 2.315 kW; S12 10.488 vs 7.485 [§1] |
| 2 | Battery 4 h × N_L, P_inv 1.2 × N_L (§3) | **NEEDS CHANGE (C2), author decision P3** | P_inv ≥ N_net at every site, so every shortfall is energy-limited. 4 h: never-on policy inside rollout W = d+1 has 0/846 AS days at κ_low (protocol sizing) and 4/846 (robust sizing); 2 h: 294/846 at κ 0.4 and 0/846 at κ ≥ 0.8 [§4, §6b] |
| 3 | κ_low rule, ladder {0.8…0.5} (§4.1) | **NEEDS CHANGE (C3)** | no level qualifies with the drafted base (S06 median longest run 0 steps at every κ ≥ 0.2); with base p99.9 and ladder extended to 0.3 → κ_low = 0.4 [§2] |
| 4 | 15-min telemetry on the 5-min plant (§3, §4.4, §6) | **NEEDS CHANGE (C4), text only** | 55.5-57.6% of 5-min net-load steps repeat the previous value (load 64.7-65.8%); r_up(5 min) ≈ r_up(15 min), e.g. S06 13.711 vs 13.797 kW [§3] |
| 5 | Operating-day usability and residual gaps (§2.1, §5.6) | **NEEDS CHANGE (C5)** | usability is defined per calendar day in `data_prep.py`; 12:00-12:00 days need a rule. "Both calendar days usable" keeps 846 of 893 usable calendar days (−5.3%); 4-47 residual empty 5-min slots per site on usable days [§1] |
| 6 | Truth pipeline vs calibration cut and V4 (§3, §6 V4) | **NEEDS CHANGE (C6)** | `data_prep.py` envelope ±30 d and imputation donors ±14 d read evaluation-split rows for late-May calibration days, so V4's "max timestamp it read < 2024-06-01 12:00" fails as written. `prepare()` hard-filters < 2024-09-01, so a post-G2 loader variant is needed |
| 7 | Telemetry-only GB forecaster and causal series (§3, §4.4) | **FEASIBLE (build)** | scikit-learn 1.9.1 present. HistGradientBoostingRegressor at protocol settings fits 276,480 × 7 rows in 2.7 s (MEASURED in this session, synthetic rows, not saved to a file). The **causal series does not exist in code** (`grep causal experiments/*.py`: no match) |
| 8 | Certificate, fixed-end window, intersection, R4 off (§4.3) | **FEASIBLE with code change (C7)** | predecessor `commitment_ok` indexes past the window end near de (IndexError reproduced); fixed by checking C only inside the window (theory §7(a): "C then checks only steps inside the window"). CERT arm (LF inner): 14,676 steps/s incl. F0 meter [§7] |
| 9 | Rollout comparator W = d + 1, c ladder (§4.4) | **FEASIBLE; NEEDS CHANGE (C8) to the c ladder** | predecessor `ff_shield_action_literal(H=W)` works: 30,087 steps/s [§7]. r_up (8.9-16.1 kW per 5 min) exceeds N_max (4.9-10.5 kW) [§3], so at night ub reaches N_max at the first step for every c ≥ ~0.5 (INFERENCE from ub_i = min(N_max, n + (i+1)c·r_up)), and the drafted ladder barely changes the night-time bound |
| 10 | CE-MPC, 15 min, 24 h, gap 1e-2, 5 s, hourly (§4.4, §8) | **FEASIBLE; NEEDS CHANGE (C9) to V12(c)** | final run, 24 solves on real states (same seeded states every run): mean 0.99 s, p95 4.86 s, max 5.01 s, **2 limit hits**, 0 without incumbent [§8]; projection basis was 1.94 s. Wall time varies by run: two earlier runs of the same command (overwritten) gave 0/24 and 1/24 hits (mean 0.84-0.90 s). Even 1/24 fails V12(c) "≤ 1%" |
| 11 | SAC (§4.4) | **FEASIBLE (build); timing UNVERIFIED on real env** | pilot rates came from the synthetic env (`sac_timing.md`). A real-data env wrapper must be written. V20 re-projects |
| 12 | LF, CC, F, stress policies (§4.1, §4.4) | **FEASIBLE** | LF reused. **CC is not in the predecessor** (no `cycle` in its code); it is implemented here per §4.4 text. Never-on is unshielded on 35-99% AS days, so the stress arms exercise the certificate [§4] |
| 13 | Bound types × α (§4.1) | **FEASIBLE; cost risk (AMBER)** | constant-ε CERT (in-sample profile forecast, pilot) burns +6.6 to +24.8 L/day over LF, i.e. 2.4-9.5× LF's fuel [§5]. This is not the GB/ACI bound; re-run with the real forecaster before freeze |
| 14 | Sample size n per cell (§4.5) | **NEEDS CHANGE (C10)** | the operating-day rule cuts calibration usable days by 5.3% (above). Planning n ≈ 303 becomes ≈ 287 (INFERENCE, same share); the statistician re-runs `power.py` with the measured variances below |
| 15 | Compute budget (§8) | **FEASIBLE** | re-projection below: 25.2 h ≤ 29.8 h |
| 16 | Memory and data load | **FEASIBLE with recommendation** | `prepare()` takes 139 s and 1.76 GB RSS per call (MEASURED, this session). Run it once and hash a gitignored intermediate; never once per job |

### Validation checks (§6)
| V | Rating | Note |
|---|---|---|
| V1 energy balance | FEASIBLE | plant identity residual 0.0 on a spot case (this session) |
| V2, V3, V9, V15, V17, V19, V20, V21 | FEASIBLE | V17: 0.26316 = 0.25/0.95 matches `FUEL_ADJ` |
| V4 held-out assertions | NEEDS CHANGE (C6) | see #6 |
| V5, V6 (a)-(e) | FEASIBLE (build) | V6(d) needs the new `experiments/` shield with C truncation (C7) and the D4 tolerance |
| V7 reconstruction | FEASIBLE, expected flag | the pilot tail test had 56 days at S06 over all development days. On calibration days alone it is likely below 50 (INFERENCE, not measured), so S06 would be flagged and kept as §6 says |
| V8 censoring | FEASIBLE | same code path |
| V10 meter | FEASIBLE | implemented in the harness (F0 from the arm's own ds state) |
| V11 rollout | FEASIBLE | predecessor code |
| V12 CE-MPC | FEASIBLE; (c) likely FAILS as written (C9) | 2/24 limit hits in the final run; (a) uses n̂ = x, as timed here |
| V13 LF/CC | FEASIBLE | CC is new code (#12) |
| V14 forecaster causality | FEASIBLE (build) | needs the causal series (#7) |
| V16 SAC determinism | UNVERIFIED | torch CPU determinism not tested here |
| V18 D4 tolerance | FEASIBLE (code change) | predecessor shield uses a fixed 1e-9 tolerance (`reserve.py` `o["soc"] >= R - 1e-9`) |

## Measured fuel variances (replace the BORROWED values; pooled over the 4 primary sites, d = 3 and 6, all κ)
| Sizing | LF mean L/day | LF zero-fuel days | cv_d CERT−LF | cv_d CC−LF | lag-1 of paired diff | DEFF(76) |
|---|---|---|---|---|---|---|
| protocol_max (as drafted) | 1.91-2.83 | S06 99%, S08 32-41% | 0.575-0.834 | 0.566-0.726 | −0.035-0.187 | 1.00-1.45 |
| robust_p999, 4 h | 2.80-4.53 | S06 92-93% | 0.334-0.451 | 0.198-0.292 | −0.185-0.196 | 1.00-1.48 |
| robust_p999, 2 h | 4.68-7.64 | S06 0.8% | 0.131-0.137 | 0.074-0.103 | 0.114-0.371 | 1.25-2.16 |

Borrowed values (POWER.md §4): LF 20.55 L/day (ASSUMED), cv_d central 0.10, φ 0.3. The measured LF scale is 3-11× lower. Only
the 2 h sizing brings cv_d near the borrowed central value. cv_seed still needs SAC and is not measured.

## Budget re-projection (§8 table, measured inputs substituted)
SAC training 12.8 h (unchanged, synthetic-env rate). CE-MPC: 1,476 site-days × 24 solves × 0.99 s / 2 workers = **4.9 h** (was 9.6). Evaluation 4.8 h, pool 0.6 h, c tuning 0.6 h, forecaster and validation 1.5 h (unchanged; the measured shield rates, 14.7k-30k steps/s without policy inference, are above the 3,000 steps/s assumed). **Total 25.2 h** (INFERENCE ±50%), plus one 139 s data build.

## Proposed protocol text (exact section; to be adopted or rejected before the freeze)
- **C1, §3 "Plant per site", replace "N_L = calibration peak load and N_net = calibration peak net load (max of 5-min means on usable calibration days ...)" with:** "N_L and N_net are the 99.9th percentiles of the 5-min load and net-load means on usable calibration operating days (single 5-min bins of the step-held 15-min telemetry set the maximum, `results/pilot/fuel_variance.md` §1). N_max for the rollout shield stays the maximum."
- **C2, §3, replace "battery 4 h × N_L kWh" with:** "battery 2 h × N_L kWh (choice P3, set before G1 on calibration days so that the κ_low contrast exists: with 4 h a never-on policy inside the rollout shield had 4 of 846 avoidable-shortfall days at κ_low, with 2 h 294 of 846, and 0 at κ ≥ 0.8; `results/pilot/fuel_variance.md` §4, §6b). Disclosure: this ratio was chosen after a calibration-day pilot that also measured LF, CC and a constant-ε certificate." Alternative: keep 4 h and state that Q3 at κ_low is expected to be inconclusive (MDD 0.026, POWER.md §5).
- **C3, §4.1 κ_low rule, replace "{0.8, 0.7, 0.6, 0.5}" and "If none qualifies, κ_low = 0.5" with:** "{0.8, 0.7, 0.6, 0.5, 0.4, 0.3} (relative to N_net of C1); if none qualifies, κ_low = 0.3". With C1 the pilot gives κ_low = 0.4. Note: this rule makes κ_low well below the POWER.md planning value 0.8.
- **C4, §7 Internal, add:** "(g) Telemetry is logged about every 15 min; 56-58% of 5-min net-load steps repeat the previous value, so ramps arrive in single 5-min steps and sub-15-min variability is not represented; the rollout c ladder absorbs the ramp scaling."
- **C5, §2.1 Operating day, add:** "An operating day is usable iff both calendar days it overlaps are usable under §5.6. Empty 5-min slots left on a usable day after the 20-min forward fill are linearly interpolated within the day from the frozen pipeline's values (counts reported per site)."
- **C6, §6 V4, replace "every fitted artefact ... stores the max timestamp it read and it is < 2024-06-01 12:00" with:** "every fitted artefact stores the max target timestamp it was fitted on, and it is < 2024-06-01 12:00. The truth series is built once by the frozen pipeline over all development rows, so its ±30-day envelope and ±14-day donor windows can read evaluation-split rows for calibration days; this is disclosed. The held-out truth is built after G2 by the same pipeline with the held-out filter lifted (separate unlock flag)." Add to §3: "The causal series (past-only 28-day envelope, censored slots missing) is implemented in `experiments/data_prep.py` before V14."
- **C7, §4.3 Rules kept, add:** "Near de, condition C checks only steps inside [t, de) (theory §7(a))."
- **C8, §4.4 Rollout shield, replace "c in {0.5, 0.75, 1, 1.5, 2, 3}" with** "c in {0.1, 0.25, 0.5, 0.75, 1, 1.5, 2, 3}", because r_up > N_max at every primary site.
- **C9, §6 V12(c), replace "timeouts ≤ 1% of solves on 5 calibration days per κ" with** "timeouts ≤ 5% of solves and an incumbent on every solve, on 5 calibration days per κ (matching the §5.6 flag rule)".
- **C10, §4.5:** "n per cell is re-projected with the operating-day usability rule (C5) and the measured fuel variances of `results/pilot/fuel_variance.csv`; `analysis/power.py` is re-run before the protocol commit (statistician)."

## Limits of this pilot
LF, CC and the CERT arm read persistence or an in-sample profile, not the protocol forecaster. The CERT arm uses one daily vintage
and a constant ε, and the rollout uses c = 1 untuned. There is no SAC and no ACI. The certificate's single avoidable-shortfall day
(S06, 2023-12-04) is an uncovered day (S = 11.09 > ε = 6.32 kW; MEASURED in a one-off check in this session, not in the CSV), so it
is not a clause-2 case.
