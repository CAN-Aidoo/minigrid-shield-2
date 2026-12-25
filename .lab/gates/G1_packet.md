# G1 Protocol frozen: Does the reserve certificate pay for itself on real mini-grid data?
Date: 2026-12-24   Paper class: standard   Budget used: 15/35 (agent instances; BUDGET.md)   Commits: 59060ed reviewed by the charter (commit time 2026-12-24T19:40:46Z); current draft eb15562 (pushed 2026-12-25T00:04:26Z, push output recorded)
Decision requested: **record your 8 decisions and approve G1** (freeze the protocol), or reject. G1 must come before any scored result; nothing scored exists yet.
Read these first: this file, `.lab/gates/G1_charter.md`, `PROTOCOL.md` (sections 1-2, 4, "Open decisions for G1"), `analysis/POWER.md` §§2-5, `results/pilot/feasibility.md`.
Charter steward verdict: **APPROVE-FOR-HUMAN with conditions 1-10** (`.lab/gates/G1_charter.md` §8). Condition 1 now also covers decision 8, which was added after the charter review because of D7 (see below)
Open alerts (verbatim from `.lab/ALERTS.md`):
- AMBER 2026-12-24 literature-scout near neighbours (Nekoei 2512.01046, Looney 2610.40078, Vemula 2611.34779) narrow the novelty claim lit/landscape.md:84
- AMBER 2026-12-24 venue-strategist follow-up must have little overlap with the predecessor letter and preprint (doi:10.31224/9162); cite and disclose .lab/gates/venue.md:21
- AMBER 2026-12-24 research-director real-data usability untested (Renewvia download, curtailed PV) lit/landscape.md:36
- AMBER 2026-12-24 charter-steward refutation clause lacks a κ≥1 "only where" refutation and "both inner policies" is ambiguous .lab/gates/G0_novelty.md:16
- AMBER 2026-12-24 charter-steward CC BY-SA share-alike conflicts with Charter item 1 data licence; ruling needed lit/landscape.md:40
- AMBER 2026-12-24 research-director measured load is censored during outages (zero AC consumption 22-43% of samples at generator sites, mostly at night with low SoC) results/datacheck/DATACHECK.md:16
- AMBER 2026-12-24 theory-lead ACI day-level guarantee is vacuous on 60-150 held-out days unless gamma >~ 0.3; Q1 must rest on the CP test, gamma fixed at G1 theory/P1_P2_sketch.md:122
- AMBER 2026-12-24 simulation-engineer logger clock jump (2024-03-11) uncorrected in the P0 data check; its hour-of-day statements are approximate results/datacheck/DATACHECK.md:16
- AMBER 2026-12-24 research-director P0 data check (2026-12-24, before the held-out rule was set at G0) computed site summaries over all dates incl. >= 2024-09-01 (counts, completeness, zero-load shares, maxima; no model fit); disclose in PROTOCOL experiments/data_check.py:14
- AMBER 2026-12-24 derivation-checker D1: older-vintage certificates use the tail bound inside the latest horizon, so a shortfall day can have a covered score; P1(ii)/P2(a) not 'proved' until D1, D2 fixed theory/P1_P2_sketch.md:154
- AMBER 2026-12-24 ml-systems-engineer 9-minute rollout window not representable on a 5-min plant with a multi-step generator start; propose W = d+1 steps (Nekoei's 9 min = 8-min max blockage + 1); approved-question wording needs an author decision at G1 results/pilot/nekoei_shield_notes.md
- AMBER 2026-12-24 statistician S11 has no held-out day (last date 2024-06-30): held-out pool is at most 8 sites, not 9 analysis/POWER.md:40
- AMBER 2026-12-24 statistician Q1 at alpha=0.05 is underpowered on the 4 primary sites (dependence-adjusted P(refute|2alpha)=0.778, P(support|alpha/2)=0.407); needs the 8-site pool or is reported with that power analysis/POWER.md:92
- AMBER 2026-12-24 statistician all fuel variances for Q2/Q3 MDDs are borrowed from the predecessor synthetic plant; re-estimate on dev days before G1 or disclose analysis/POWER.md:143
- AMBER 2026-12-24 experiment-lead drafted sizing (max-bin N_L/N_net, 4 h battery) makes kappa_low rule fail (default 0.5), LF fuel ~0 at S06 and rollout AS days ~0/846 at kappa_low: Q2/Q3 near-degenerate; author decision P2/P3 needed before G1 (C1-C3) results/pilot/feasibility.md:22
- AMBER 2026-12-24 experiment-lead measured calibration-day fuel scale and variance differ from POWER borrowed values (LF 1.9-7.6 L/day vs 20.55; cv_d 0.07-0.83 vs 0.10); constant-eps pilot certificate burns 2.4-9.5x LF fuel: power.py re-run and Q2 risk results/pilot/feasibility.md:55
- AMBER 2026-12-24 research-director update: statistician's borrowed-variance alert resolved by calibration-day measurement (analysis/POWER.md changelog); earlier statistician alert line references shifted, see current POWER.md analysis/POWER.md:1
- AMBER 2026-12-24 statistician Q2 for SAC is underpowered: power 0.52-0.59 to detect a 5% saving with 10 seeds (seed variance dominates); MPC arm carries Q2 analysis/POWER.md:1

## What is frozen
- **Approved question** (verbatim, `.lab/QUESTION.md`):
> On measured load and reconstructed available PV from Renewvia mini-grids, feeding a simulated battery-diesel plant at generator-to-peak-net-load ratios κ above, at and below 1, does a closed-form reserve certificate driven by re-issued day-ahead forecasts with an hour-varying, window-level adaptive conformal error bound keep the day-level avoidable-shortfall rate at or below its target α while letting a SAC dispatcher (and a certainty-equivalent MPC positive control) burn less fuel than load-following, and does it beat a re-implemented Nekoei-style 9-minute worst-case-ramp rollout shield, calibrated on the same days, only where that shield's short window cannot see the deficit (κ < 1); it is refuted if the one-sided 95% Clopper-Pearson lower bound on the held-out day-level avoidable-shortfall rate under the certificate exceeds α, if any held-out day whose realised errors stay inside the issued bounds shows an avoidable shortfall, if neither certified inner policy's held-out fuel is below load-following's, or if at κ < 1 the rollout shield reaches the certificate's avoidable-shortfall rate with less fuel than the certificate beyond a margin fixed at G1; the 'only where' part is refuted if at κ ≥ 1 the certificate has fewer avoidable-shortfall days than the rollout shield at no more fuel beyond the same margin.
- **PROTOCOL.md:** nine sections plus an append-only Deviations section, 660 lines.
  - Discriminating design (§4.2): seven contrasts, each sampled in the grid.
  - Refutation clauses (§2.3): copied verbatim, each with an operational test.
  - The margin is a marked placeholder until you decide it (Open decision 3).
- **Held-out set:** every timestamp at or after 2024-09-01 00:00 local time, after the clock fix, at every site. Never opened; it runs once after G2. Calibration (fitting) and evaluation splits are chronological on development dates.
- **Disclosed in the protocol:**
  - The P0 data check read all dates (counts only, no fitting) before the held-out rule existed.
  - Site-selection thresholds, and the sizing choices C1-C3, were set after looking at calibration or development data.
  - A rough pilot certificate burned 2.4-9.5× load-following's fuel on calibration days, so Q2 is at risk. This was known before the freeze.

## Sign-off status (PROTOCOL.md, "Sign-off")
| Role | Status |
|---|---|
| Statistician | SIGNED (POWER.md v2), conditional on your choices; integration re-check PASS |
| Theory-lead | P1/P2 sketched; fixed-end window, R4 off and R7 confirmed, with assumptions F1, F2 |
| Derivation-checker (blind) | Three passes; D1-D7 closed; fixed-end design countersigned; protocol text check PASS |
| Experiment-lead | SIGNED WITH CHANGES C1-C10. C4-C10 are adopted; C1-C3 are your decisions 5-7. Compute about 33 h, accepted by the Director, with a pre-ordered cut list |
| Author | PENDING: decisions 1-7 below |

Proved, in the simulation model under the stated assumptions (blind-checked):
- **P1(i):** soundness with hour-varying bounds.
- **P1(ii):** the long-run day-level frequency bound.
- **P2(a):** soundness with re-issued forecasts.
- **P2(b):** within-day feasibility under the intersection rule.
- **P2-T:** the terminal condition.

Under the "latest only" rule, feasibility fails, as shown by counterexample.

## Power (analysis/POWER.md v2, with variances measured on calibration days)
- **Usable held-out site-days:** 287 on the 4 primary sites (S06, S08, S12, S15); 561 on the 8-site pool (S11 has no held-out days).
- **Day dependence:** design effect 2.15. "Supported" uses an effective-n Clopper-Pearson bound; "refuted" uses the raw one.
- **Q1:**
  - α 0.10 on the primary sites: answerable, P(refute | 2α) = 0.942.
  - α 0.05 on the primary sites: not answerable (0.688).
  - α 0.05 on the 8-site pool: answerable (0.915).
- **Q2:** the MPC arm can detect differences of 3.2-3.9% of load-following fuel. The SAC arm has only 0.52-0.59 power for a 5% saving, so Q2 rests mainly on MPC.
- **Q3:** a 5% margin is reachable, with power 0.94-0.99.
- **Day dependence breaks the plain test (POWER.md §2.6, Markov days, φ 0.371, 100,000 replicates).** The plain Clopper-Pearson rule falsely refutes at 0.123 per cell (it should be 0.05). Across 8 cells the union bound is 0.98; if the cells were independent, the rate would be 0.65. Even when the true rate is α/2, overall support across the 8 cells lies between 0.021 and 0.62. My earlier "at most 0.37" assumed independent days and is withdrawn. This is why decision 8 exists.
- **Q3 caveat:** if seed-by-shield spread is large (cv_c ≈ 0.08), power at the 5% margin falls to 0.33.
- **Load-following is not shortfall-free:** under the recommended sizing it has avoidable-shortfall days on 328-330 of 846 calibration days at κ 0.4. Tables report this beside fuel (charter condition 8).

## Decisions for the author (recommended first; full text and alternatives in PROTOCOL.md "Open decisions for G1")
1. **Comparator window** (this changes the approved word "9-minute"): W = d + 1 steps, the structural analogue of Nekoei's 9 minutes (the longest generator blockage plus one step), with W = 3d as a pre-registered sensitivity.
   - Alternative: simulate a 1-minute plant with interpolated data.
   - Rejected: the literal reading, W = 2 steps (about 9 minutes at 5-minute steps). That is shorter than the generator start itself, so the rollout shield could never see a start completing and would be a strawman.
2. **α and site pool:** α = 0.10 confirmatory on the 4 primary sites; α = 0.05 secondary on the 8-site pool (SAC only). Alternative: α = 0.05 confirmatory on the primary sites, which is underpowered.
3. **Fuel margin m:** 5% of mean load-following fuel per site-day, in the same κ cell and stage. Alternative: 4%.
   - Which way it cuts: a larger m makes clause 4 harder to trigger (the rollout shield must be cheaper by more than m), so it favours the certificate. It also makes the "only where" clause harder to trigger, which favours the rollout shield. Since m is the same in both clauses, it cannot be tuned toward one side.
4. **"Reaches the certificate's avoidable-shortfall rate":** read as observed day counts. Alternative: a Clopper-Pearson / bootstrap reading, which makes the clause almost unrefutable.
5. **C1, sizing basis:** the 99.9th percentile of 5-minute means, instead of the maximum. Alternative: keep the maximum, which leaves Q2 and Q3 close to degenerate.
6. **C2, battery:** 2 hours × load. Alternative: 4 hours, with Q3 at κ_low then expected to be inconclusive.
7. **C3, κ_low ladder:** {0.8 … 0.3}, default 0.3 (the pilot gives 0.4). Alternative: {0.8 … 0.5}, under which no level qualified in the pilot.

Decisions 5-7 were chosen after a calibration-day pilot that measured shortfall and fuel. The protocol discloses this in full.

8. **Q1 refutation rule under day dependence** (new; POWER.md §2.7; Markov days, α 0.10, n 287):

   | Option | False refutations per cell | 8 cells, union bound | P(refute \| 2α) |
   |---|---|---|---|
   | A: plain CP (literal wording) | 0.120 | 0.96 | 0.98 |
   | **B: same 95% CP on the effective sample (n/DEFF, k/DEFF)** | **0.039** | 0.31 | **0.94** |
   | C: B plus Bonferroni over 8 cells | 0.006 | 0.049 | 0.78 |

   **Recommended: B.** It needs one recorded wording clarification: "one-sided 95% Clopper-Pearson lower bound" is computed on the dependence-adjusted effective sample. A keeps the literal wording but refutes a working certificate too often. C changes the 95% level and loses power. All three options refute a true rate of 3α with probability ≥ 0.998.

Also listed for transparency, and yours to flip:
- P1: operating day 12:00-12:00.
- P2: the κ_low rule.
- P4: fixed-end window with R4 off and rule F3.
- P5: Q1 counted as a union over policies.

## How approval works here
1. You state your decisions and approval in chat.
2. I fill the margin placeholder and record your decisions in PROTOCOL.md, without changing anything else.
3. I commit and push. That commit is the public freeze timestamp.
4. I record G1 with your words, verbatim.

After that, PROTOCOL.md is append-only, and any change is a dated deviation.

## Commands
- Approve (recommended options): `approve G1 with charter conditions 1-10 and decisions 1-8 as recommended (W = d+1 with 3d sensitivity; alpha 0.10 primary on 4 sites, 0.05 secondary on 8-site pool; m = 5% of LF fuel; observed counts; C1, C2, C3 as proposed; refutation rule B, CP on the effective sample) and choices P1-P5 as written`
- Reject: `reject G1 <reason>`
