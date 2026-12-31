# Protocol: Does a conformal, forecast-conditioned reserve certificate pay for itself on measured mini-grid data? (working title)

Status: FROZEN at gate G1 (approved 2026-12-25, .lab/GATE_LOG.md, G1 entry 2026-12-25). Pilot runs (development data only) go to `results/pilot/` and are never reported as results. After G1 this file is append-only: changes go in `## Deviations` with a date and reason.
Author (accountable): Clement Aidoo · Project class: standard (conditional on the data test, G0 approval note) · Frozen at commit: <filled by gate.py>

Drafted 2026-12-24 by protocol-architect (task T10); revised 2026-12-24 (before freeze) to integrate `analysis/POWER.md`
(statistician, signed with conditions), the theory-lead's V6c confirmation (`theory/P1_P2_sketch.md` §7) and the
derivation-checker's third pass (`theory/REVIEW_P1P2.md`, "Third pass (V6c)"). Sign-off status: block at the end of this file. Evidence labels: MEASURED (script in this repo, file named), SOURCED (file or
page named, verbatim quote), ASSUMED (a modelling choice made here, with its reason), INFERENCE (reasoning, to be checked),
UNVERIFIED. Every number in this file is either a design constant fixed here (with its justification) or copied from the file
cited next to it. None is a result.

**G1 preconditions** (verbatim, `.lab/gates/G0_charter.md`, condition 13): **Schedule.** All dates are targets. G1 is not approved until conditions 1-6 are met, and no gate or quality step is cut to hold 2027-03-23.
Status of conditions 1-6 as found in the repository at drafting (summary, not verbatim; the Director confirms in the G1 packet):
| Cond. | Subject | Status at drafting | Evidence |
|---|---|---|---|
| 1 | Real-data go/no-go, licence and DUA | Done for G1: items 2, 4, 6 pass; items 3 (reconstruction) and 4 (censoring) are fixed rules in section 6 (V7, V8); the licence is quoted from the Zenodo record page ("Creative Commons Attribution Share Alike 4.0 International"; no data-use agreement shown on the page; stored copy of 2026-12-19); the author re-confirms in his own browser before G4 | `results/datacheck/DATACHECK.md:9`; `lit/sources.csv` row renewvia2026licence |
| 2 | Numbers in PROTOCOL | Done in this file (POWER.md v2 numbers integrated; the pre-G1 fuel-variance re-estimate is done, 4.5), ; the author's decisions are recorded in section "Decisions recorded at G1" | sections 2, 4, 5 |
| 3 | Refutation completed | Done: author accepted both edits; approved question in `.lab/QUESTION.md` | `.lab/gates/G0_novelty.md:117-120` |
| 4 | Theory before G1 | Done; "proved (in the simulation model, under the stated assumptions)" for P1(i), P1(ii), P2(a), P2(b) intersection, P2-T | `theory/REVIEW_P1P2.md:215-223` |
| 5 | Prior work | Hussain opened and compared, no G0 trigger; Costilla C-c and zhou2026finite per TASKS.md T8 (done; not re-opened by me) | `theory/hussain_compare.md:3`; `lit/sources.csv:46` |
| 6 | Compute pilot | Done; final grid and cuts in section 8 | `results/pilot/sac_timing.md` |

## 1. Question and claims
**Research question** (verbatim, `.lab/QUESTION.md`, section "Approved question (G0, 2026-12-24; source: .lab/gates/G0_novelty.md, "Revision 2026-12-24")"):

> "On measured load and reconstructed available PV from Renewvia mini-grids, feeding a simulated battery-diesel plant at generator-to-peak-net-load ratios κ above, at and below 1, does a closed-form reserve certificate driven by re-issued day-ahead forecasts with an hour-varying, window-level adaptive conformal error bound keep the day-level avoidable-shortfall rate at or below its target α while letting a SAC dispatcher (and a certainty-equivalent MPC positive control) burn less fuel than load-following, and does it beat a re-implemented Nekoei-style 9-minute worst-case-ramp rollout shield, calibrated on the same days, only where that shield's short window cannot see the deficit (κ < 1); it is refuted if the one-sided 95% Clopper-Pearson lower bound on the held-out day-level avoidable-shortfall rate under the certificate exceeds α, if any held-out day whose realised errors stay inside the issued bounds shows an avoidable shortfall, if neither certified inner policy's held-out fuel is below load-following's, or if at κ < 1 the rollout shield reaches the certificate's avoidable-shortfall rate with less fuel than the certificate beyond a margin fixed at G1; the 'only where' part is refuted if at κ ≥ 1 the certificate has fewer avoidable-shortfall days than the rollout shield at no more fuel beyond the same margin."

**G0 approval note** (verbatim, `.lab/GATE_LOG.md`, second line): "approve G0 with charter conditions 1-14; accept both refutation edits; class standard conditional on the data test; venue plan SEGAN, Energy and AI backup, IEEE TSG stretch"

**Operational reading of the question's terms** (binding definitions; full definitions in section 2.1):
- "measured load": Renewvia VRM AC consumption after the clock fix and the load-censoring rule (V8). "reconstructed available PV":
  the curtailment reconstruction of `results/pilot/data_prep.md` section 3, frozen here (V7). The battery-diesel plant is simulated.
- "re-issued day-ahead forecasts": a telemetry-only gradient-boosted net-load forecaster issuing a 24 h vintage every 6 h.
- "hour-varying, window-level adaptive conformal error bound": u^v_h = n̂^v_h + q_δ σ^v_h with σ by hour of day and lead time and
  q_δ set each day by ACI on the window-level score S_δ (theory P1(ii)).
- "9-minute ... rollout shield": the window length on our 5-minute plant was fixed by the author at G1 (decision 1): W = d + 1 steps
  (primary) and W = 3d (sensitivity). '9-minute' in the approved question is read as 'Nekoei-style rollout window of W = d + 1
  steps on the 5-min plant (W = 3d sensitivity)'; the paper never calls the comparator '9-minute'.
- "a margin fixed at G1": the fuel margin m (decision 2 fixed α; decision 3 fixed m; both recorded at G1).

**What the results would mean** (from `.lab/gates/G0_novelty.md:77-81`, restated for the operational design; claim templates in section 9):
- **Positive** (Q1 supported at every κ cell; Q2 supported; Q3 supported at κ_low and the "only where" part supported at κ ≥ 1): on
  these sites, in simulation on measured data, a forecast-conditioned certificate with an adaptive conformal bound keeps the
  day-level avoidable-shortfall rate within α while a certified dispatcher still burns less fuel than load-following, and buying
  forecasts pays against a forecast-free short-window shield only where the generator is undersized.
- **Negative, coverage** (Q1 refuted at any cell): the ACI-bounded certificate is not deployable as stated on real data; a caution
  for every learned-bound shield. A covered-day shortfall (clause 2) means the certificate or its implementation is wrong.
- **Negative, cost** (Q2 refuted at any κ cell): certification erases the learning benefit at the forecast quality available from
  telemetry alone.
- **Negative, comparator** (Q3 refuted at κ_low, or the "only where" part refuted at κ ≥ 1): the κ-dependence hypothesis is wrong;
  the paper reports which shield is preferable where.
- **Null** (every decision inconclusive, or certificate and rollout shield indistinguishable at every κ): forecast conditioning
  adds nothing detectable on these sites with this sample; reported as such, weaker venue.
- Validation level for every claim: **simulation on measured data** (charter condition 10).

## 2. Questions, hypotheses and outcomes

### 2.1 Definitions (binding; charter condition 2)
- **Operating day δ** of a site: [12:00, 12:00 next day) local time (after the clock fix), P = 288 steps of dt = 5 min. ASSUMED,
  reason: an evening-night-morning deficit, the case the question is about, then falls inside one operating day instead of being
  split at midnight (INFERENCE). ds, de = its start and end. C5 (verbatim): "An operating day is usable iff both calendar days it overlaps are usable under §5.6. Empty 5-min slots left on a usable day after the 20-min forward fill are linearly interpolated within the day from the frozen pipeline's values (counts reported per site)."
- **Fallback F** (as the predecessor and `theory/P1_P2_sketch.md:24`): generator commanded on (or kept on), available after its
  remaining start delay, then full power P_g; battery discharges as needed up to P_inv and down to s_min; surplus charges.
- **F0_δ**: F applied from the controller's actual state at ds (SoC, generator state and remaining delay), on the same net load x.
- **Avoidable shortfall of a day**: A_δ = max(0, U^C_δ − U^{F0_δ}) in kWh, U = unserved energy over [ds, de). The day **has an
  avoidable shortfall** if A_δ > τ_A = 1e-6 kWh (predecessor value; the tolerance budget 5.95e-7 kWh < τ_A at dt = 1/12 h is
  checked in `theory/REVIEW_P1P2.md:210`, re-checked by V18). This is the whole-day, against-the-fallback definition required by
  charter condition 2.
- **Window-level score** (theory B1 with the revised reliance set): S_δ = max over (v, h) ∈ 𝓡_δ of (x_h − n̂^v_h)/σ^v_h, where
  𝓡_δ = {(v, h): v live on day δ (the vintage live at ds and those issued during δ), h ∈ [max(τ_v, ds), de)}. With the design of
  section 4 (fixed-end window, every vintage reaching de) no tail envelope is used, so 𝓡_δ has no tail term (section 4.3).
  For the constant-ε bound σ ≡ 1 kW. x is the reconstructed net load (theory §4 item 1: coverage is of the reconstructed x).
- **Covered day** for an arm: S_δ ≤ q^used_δ (the arm's issued level); then A1′ holds on everything the certificate relied on.
- **err_δ** = 1{S_δ > q_δ} (ACI bookkeeping; policy-free: S_δ and q_δ do not depend on the inner policy, κ or d).
- **Day-level avoidable-shortfall indicator for an inner-policy class in a κ cell**: Y_δ = 1 if any certified run of that class in
  that κ cell (SAC: 10 seeds × 2 d = 20 runs; MPC: 1 run at d = 3) has A_δ > τ_A. Because A_δ > τ_A implies err_δ = 1 for every
  run (P1(i)), Y_δ ≤ err_δ; the union is conservative for support. Per-run rates are reported beside it.
- **Day fuel** F_δ (L) = fuel burned in [ds, de) + (0.25/0.95) L/kWh × (s_ds − s_de) (predecessor adjustment, V17). Unadjusted
  fuel is reported too.
- **Fuel contrast versus LF** (Q2): Δ^LF_δ = F^{π,cert}_δ − F^{LF}_δ on the same site-day, κ and d (paired).
- **Shield contrasts** (Q3), same inner policy, site-day, κ and d: per site-day, the share of SAC runs with A_δ > τ_A under each
  shield (POWER.md §5, "AS days"); Δr = mean over site-days of (share^roll − share^cert); ΔF = mean of (F^cert − F^roll), site-day
  values averaged over runs. Fuel contrasts and the margin are also expressed as % of mean LF fuel in the κ cell.
- **"Certificate beats rollout"** ("AS better" in POWER.md §5) at a cell: the certificate has significantly fewer avoidable-shortfall
  days (one-sided lower bound of Δr > 0 at 1 − 0.05/4) AND one-sided upper bound of ΔF < m.
- **"Rollout reaches the certificate's rate with less fuel beyond the margin"** at a cell: the rollout shield's observed
  avoidable-shortfall day count ≤ the certificate's (observed-count reading, decision 4 (recorded at G1)) AND one-sided upper bound of
  (F^roll − F^cert) < −m.
- **Fuel margin m** = 5% of the mean LF fuel per site-day of the same κ cell and stage (decision 3, recorded at G1).
- **κ_low**: the κ level below 1, fixed by the rule in section 4.1 (calibration days only).
- **Nekoei short-window recoverability** (secondary, to show the property mismatch): a step is W-recoverable if F rolled out for W
  steps from the realised post-step state under the worst-case ramp bound (c = 1) has no step with a deficit above 0.05 kW
  (their failure test, "balance < -0.05 kW", `results/pilot/nekoei_shield_notes.md:19`). Reported per step and per day (a day is
  short-window-safe if every step is W-recoverable), for W = d + 1 and 3d, for every arm.
- **Coverage**: per step = share of steps with x_h ≤ u^eff_h (the bound used at h); per window = share of days with S_δ ≤ q^used_δ.
- **Interventions**: share of steps where the shield output differs from the inner action; forced steps; forced steps after the
  first admission on covered days (P2(b) meter); C-interventions (steps where condition C, not R*, rejected the action).
- **Starts**: generator starts per operating day. **Unserved energy** U (kWh/day) raw.
- **Cross-day harm** (D7, `theory/P1_P2_sketch.md:315-324`): end-of-day SoC deficit s^{F0}_de − s^C_de (kWh), and whole-run
  unserved energy relative to F applied from the run start (kWh per run-day). Descriptive.
- **Give-back** G = (S_unsh − S_sh)/S_unsh with S = mean(F^LF − F^π) per κ cell; reported only where the one-sided 95% lower
  bound of S_unsh > 0 (`.lab/gates/G0_novelty.md:19`). Descriptive.

### 2.2 Questions and hypotheses
| ID | Question | Hypothesis or "descriptive" | Competing hypothesis | Primary outcome (unit) | Decision rule | Refuted if |
|---|---|---|---|---|---|---|
| Q1 | Coverage and soundness: does the certificate keep the held-out day-level avoidable-shortfall rate at or below α, with no shortfall on covered days? | H_cov: rate ≤ α at every κ cell for both inner-policy classes; zero covered-day shortfalls in every arm | H_shift: on real, non-exchangeable data with policy feedback and reconstruction error the window-level coverage fails, rate > α; or the certificate (as coded) is not sound | Share of held-out usable site-days with Y_δ = 1 (fraction), per κ × {SAC, MPC}, primary certificate; count of covered days with A_δ > τ_A (days), every certified arm | Three-way CP rule per cell (5.1, POWER.md §2.3): supported if the one-sided 95% **effective-n** CP upper bound ≤ α (DEFF = DEFF(m, 0, max(0.371, φ̂_dev)); 2.154 at the planning value, POWER.md §2.3); refuted if the **effective-n** one-sided 95% CP lower bound > α (option B, decision 8; computed on (k/DEFF, n/DEFF)) (decision 8, recorded at G1); else inconclusive (no "≤ α" claim). Confirmatory at α = 0.10 on the 4 primary sites (n ≈ 287); secondary at α = 0.05 on the 8-site pool (n ≈ 561, SAC class only). Q1 overall supported only if every cell is supported and the covered-day count is 0 | Clause 1 or clause 2 (2.3) |
| Q2 | Cost: does a certified inner policy burn less fuel than load-following? | H_save: at every κ cell, certified SAC or certified MPC has held-out fuel below LF | H_erase: certification erases the saving (both certified policies ≥ LF), because the certificate is costly or the policy is poor (classifier 5.3) | Paired mean Δ^LF (L per site-day), per κ × {SAC, MPC}, primary certificate | One-sided test of H1: mean Δ^LF < 0 per κ × {SAC, MPC}, two-way bootstrap p-value, **Holm over the 8 tests** (2 inner policies × 4 κ cells; familywise 0.05, first step a = 0.00625; POWER.md §4). Per κ cell: supported if at least one class is Holm-significant; refuted ("neither below") if neither is (POWER.md §4 reading of clause 3); "demonstrably above LF" (lower bound > 0) is reported beside it. Q2 overall: supported if every κ cell is supported; refuted if any cell is refuted. Q2 rests mainly on the MPC arm (POWER.md §4: MPC MDD 3.15-3.86% of LF fuel; SAC 10 seeds detects a 5% saving with power 0.522-0.587); SAC is reported with that power caveat. The clause wording ("neither certified inner policy") is unchanged | Clause 3 (2.3) |
| Q3 | Comparator: does the certificate beat the rollout shield only where its short window cannot see the deficit? | H_κ (the lab's hypothesis, not a finding, charter condition 10): certificate beats rollout at κ < 1 (κ 0.8 and κ_low); does not at κ ∈ {1.0, 1.2} | H_cert-global: certificate beats rollout at every κ. H_roll-global: rollout reaches the certificate's rate with less fuel at every κ, including κ < 1 | Δr (share of site-days) and ΔF (L per site-day), SAC pooled over d, primary certificate vs rollout W = d + 1 | Decision table of 5.4 (POWER.md §5): one-sided bounds at 1 − 0.05/4 (**Bonferroni over the 4 κ cells**). κ < 1 (0.8 and κ_low): supported if "certificate beats rollout"; refuted if "rollout reaches ... beyond the margin"; else inconclusive / trade-off. κ ≥ 1: "only where" refuted if "certificate beats rollout"; otherwise it stands, reported as "no advantage detected" with the MDD, never as equivalence | Clause 4 at κ 0.8 and κ_low; "only where" clause at κ ≥ 1 (2.3) |
| Q4 | Secondary and exploratory: bound quality, window length, transfer, cross-day harm | descriptive (secondary: constant ε vs split conformal vs ACI; W = 3d; censoring rule (a); α = 0.05. Exploratory: secondary sites, cross-day metrics) | — | ACI err rate and coverage on held-out vs split conformal and constant ε; fuel by bound type; Q1-Q3 estimators at W = 3d | Same estimators, 95% intervals, no confirmatory decision. Labelled secondary or exploratory in every table | Not a refutation target |

### 2.3 Refutation criteria (verbatim from the approved question, `.lab/QUESTION.md`) and their operational form
Verbatim: "it is refuted if the one-sided 95% Clopper-Pearson lower bound on the held-out day-level avoidable-shortfall rate under the certificate exceeds α, if any held-out day whose realised errors stay inside the issued bounds shows an avoidable shortfall, if neither certified inner policy's held-out fuel is below load-following's, or if at κ < 1 the rollout shield reaches the certificate's avoidable-shortfall rate with less fuel than the certificate beyond a margin fixed at G1; the 'only where' part is refuted if at κ ≥ 1 the certificate has fewer avoidable-shortfall days than the rollout shield at no more fuel beyond the same margin."

Margin (fixed at G1): **the margin in the fourth clause and in the "only where" clause is m = 5% of the mean LF fuel per site-day of the same κ cell and stage**. It was fixed by the author at G1 (decision 3) and is identical in both clauses ("the same margin").

| Clause (verbatim fragment) | Operational test (held-out stage; the evaluation stage applies the same rule and is reported at G2) |
|---|---|
| "the one-sided 95% Clopper-Pearson lower bound on the held-out day-level avoidable-shortfall rate under the certificate exceeds α" | Per κ cell × {SAC, MPC}, primary certificate (window-level ACI, intersection rule, α = 0.10, primary sites): k = Σ_δ Y_δ over n usable held-out site-days; refuted if the one-sided 95% Clopper-Pearson lower bound, computed on the dependence-adjusted effective sample (k/DEFF, n/DEFF; DEFF 2.154 / 2.153), exceeds α (option B; at α 0.10, n 287 and at α 0.05, n 561: refute iff k ≥ 43; POWER.md §2.7) (decision 8, recorded at G1). Under option A (raw CP, the literal reading) the threshold is k ≥ 38. The approved 95% level is kept per cell (no correction); disclosed family-wise false-refutation probability at the boundary p = α, per inner-policy class over 4 κ cells (1.2, 1.0, 0.8, κ_low): ≤ 0.1834 (α 0.10, n 287) and ≤ 0.1526 (α 0.05, n 561) (union bound, POWER.md §2.5 and Appendix). Across both inner-policy classes at α 0.10 (8 cells: 4 κ × {SAC, MPC}), by the same union-bound method from POWER.md's per-cell boundary rate 0.0458 (Appendix): ≤ 8 × 0.0458 = 0.3664 (protocol-architect arithmetic). The α 0.05 pool test is SAC only, so its bound stays 0.1526. These are independent-day figures for the raw rule (option A). **Under the protocol's dependence model** (two-state Markov days, φ = 0.371; POWER.md §2.6, 100,000 replicates), the raw rule's per-cell false refutation at p = α is **0.1230** (α 0.10, n 287; MC SE 0.0010) and **0.1101** (α 0.05, n 561; MC SE 0.0010); 4 cells: union bound / if cells independent 0.4921 / 0.4085 (α 0.10) and 0.4406 / 0.3730 (α 0.05); 8 cells (4 κ × SAC, MPC) at α 0.10: 0.9842 / 0.6501. Under the adopted option B (decision 8) the per-cell rate is 0.0392 (α 0.10) and 0.0372 (α 0.05), 8 cells 0.3135 / 0.2737 (α 0.10) (POWER.md §2.7). **Q1-overall support caveat** (POWER.md §2.6): at a true rate of α/2 a single cell is supported with probability 0.6155 (α 0.10) or 0.6374 (α 0.05, pool); Q1 needs all 8 cells, so P(Q1 overall supported) lies between 0.0206 (independent cells) and 0.6155 (identical cells). Secondary: the same at α = 0.05 on the 8-site pool (SAC) |
| "if any held-out day whose realised errors stay inside the issued bounds shows an avoidable shortfall" | Every certified arm (all bound types, both α, all κ, d, inner policies including the stress policies of 4.1): refuted if any held-out site-day has S_δ ≤ q^used_δ and A_δ > τ_A. Days bypassed by rule R5 (F all day) are covered trivially |
| "if neither certified inner policy's held-out fuel is below load-following's" | Per κ cell: refuted if neither SAC (pooled over d) nor MPC (d = 3) is Holm-significantly below LF (Q2 row; POWER.md §4) |
| "if at κ < 1 the rollout shield reaches the certificate's avoidable-shortfall rate with less fuel than the certificate beyond a margin fixed at G1" | At each κ < 1 cell (κ 0.8 and κ_low): refuted if the rollout shield's observed avoidable-shortfall day count ≤ the certificate's and the one-sided (1 − 0.05/4) upper bound of (F^roll − F^cert) < −m |
| "the 'only where' part is refuted if at κ ≥ 1 the certificate has fewer avoidable-shortfall days than the rollout shield at no more fuel beyond the same margin" | At κ = 1.0 or κ = 1.2: refuted if the certificate has significantly fewer avoidable-shortfall days (lower bound of Δr > 0) and the upper bound of (F^cert − F^roll) < m, both one-sided at 1 − 0.05/4 |

### 2.4 Predictions per κ cell (H_cert / H_roll / H_κ; every cell is sampled, section 4)
| κ cell | H_κ (lab) | H_cert-global | H_roll-global | Why (INFERENCE) |
|---|---|---|---|---|
| 1.2 | rollout reaches the certificate's rate; ΔF ≥ 0 (certificate not cheaper) | certificate beats rollout | rollout reaches the rate with less fuel | once started, the generator covers any deficit, so a window covering the start delay (W = d + 1) sees everything that matters |
| 1.0 | as 1.2 | certificate beats rollout | as 1.2 | as 1.2, marginally |
| 0.8 | certificate beats rollout if a deficit run longer than W occurs; POWER.md §5 warns the AS-day difference may not show here (pilot: rollout 0/846 AS days at κ 0.8) | certificate beats rollout | rollout reaches the rate with less fuel | as κ_low, weaker |
| κ_low < 1 | certificate beats rollout: Δr > 0 (rollout has avoidable-shortfall days, its rate above α even after c is tuned), ΔF within m | certificate beats rollout | rollout reaches the rate with less fuel | a deficit run longer than W steps (guaranteed on a typical calibration day by the κ_low rule) drains the battery after the window has passed; F started earlier would have saved it |
| all | Q1: Y rate ≤ α; Q2: certified SAC or MPC below LF | — | — | ACI targets err rate α and Y ≤ err; MPC is the positive control for G |
Note: POWER.md v2 uses the 4-cell κ family {1.2, 1.0, 0.8, κ_low} and the operating-day rule C5. If the κ_low rule returns 0.8, the
family has 3 cells and the corrections become Bonferroni 0.05/3 and Holm over 6 (rule fixed now).

## 3. System, data and materials
**Software** (MEASURED in `results/pilot/sac_timing.md:7-8` unless noted): Python 3.13.18; torch 2.15.0+cu132 (CPU only, CUDA
unavailable); stable-baselines3 2.9.2; gymnasium 1.4.0; numpy 2.5.3; scipy 1.18.1 (HiGHS via `scipy.optimize.milp`); pandas 3.0.5;
pvlib 0.16.1 (not used for PV: no coordinates); scikit-learn 1.9.1 (MEASURED today, `python3 -c "import sklearn"`). The
experiment-lead adds `experiments/requirements.txt` with exact pins (including the parquet reader) before any scored run.
Predecessor simulator reused read-only from `/home/claude/minigrid-shield/experiments/sim` (repository HEAD d6f1d1a at drafting);
the copied or adapted files are hashed (SHA-256) in every run manifest (`experiments/provenance.py`). Nekoei code read at
https://github.com/chandar-lab/SCU_RL_MicroGrid commit 7324010711222793acf6c6d70c9e4b06973aa12d (not vendored; MIT notice kept on
any copied line). Scored code = the commit at which V1-V21 pass, recorded with its hash and `results/validation.json` as a dated entry under Deviations before the first scored run; it implements this protocol, and any later change is a dated deviation.
**Hardware** (MEASURED, `results/pilot/sac_timing.md:7`): cloud workspace, 2 vCPU Intel Xeon @ 2.10 GHz, 7 GB RAM, no GPU.
Firmware not exposed. No instruments.
**Data** (MEASURED, `results/datacheck/DATACHECK.md:2-4`): `vrmgeneration.parquet` from doi:10.5281/zenodo.22149102, SHA-256
aaf1534a359bc2b0ab931fcdb0c96fd5ce9884fa7ae9e92fafba4754b7736f95, 124,972,055 bytes, kept at `data/raw/` (gitignored, never
committed). Sites by code S01-S16 only. Pipeline `experiments/data_prep.py` frozen at G1: clock fix (+1 h or +3 h before the
2024-03-11 jump, `results/pilot/data_prep.md` section 1, offsets in `results/pilot/clock.csv`), 5-min bin means, forward fill ≤ 3
empty bins, censoring rule (V8), curtailment reconstruction (V7). Two versions of each exogenous series:
- **truth** x (two-sided reconstruction envelope ±30 days, two-sided censoring donors ±14 days): drives the plant and the scores;
- **causal** (past-only envelope over the previous 28 days, as the pilot's `last4w_tail` test; censored slots left missing, not
  imputed): the only version any forecaster or policy input may read. Reason: `results/pilot/data_prep.md:48` "Donor windows are
  two-sided: offline use only, not a forecaster input."
**Sites** (fixed now; thresholds of `results/pilot/data_prep.md:181-183` adopted openly, see disclosures): primary S06, S08, S12,
S15 (confirmatory); secondary S07, S09, S10, S11, S13 (exploratory only). Sites with a logged generator have no usable day under
the censoring rule (`results/pilot/data_prep.md:232-234`) and are not used.
**Plant per site** (predecessor single-bus model re-sized; ASSUMED ratios copied from the predecessor's 100 kW load / 400 kWh /
120 kW design, `/home/claude/minigrid-shield/PROTOCOL.md` section 3), sizing recomputed on calibration days only (the pilot table
`results/pilot/peak_net_load.csv` used all development days and is not used). C1 (verbatim, `results/pilot/feasibility.md`): "N_L and N_net are the 99.9th percentiles of the 5-min load and net-load means on usable calibration operating days (single 5-min bins of the step-held 15-min telemetry set the maximum, `results/pilot/fuel_variance.md` §1). N_max for the rollout shield stays the maximum." (decision 5, recorded at G1) C2: "battery 2 h × N_L kWh (choice P3, set before G1 on calibration days so that the κ_low contrast exists: with 4 h a never-on policy inside the rollout shield had 4 of 846 avoidable-shortfall days at κ_low, with 2 h 294 of 846, and 0 at κ ≥ 0.8; `results/pilot/fuel_variance.md` §4, §6b). Disclosure: this ratio was chosen after a calibration-day pilot that also measured LF, CC and a constant-ε certificate." (decision 6, recorded at G1) Remaining ratios: SoC 20-100%, η_c = η_d =
0.95; P_inv = 1.2 × N_L; generator P_g = κ × N_net, minimum load 30% of P_g, fuel 0.25 L/kWh + 0.08 L/h per kW rated; start delay
d. C6 (verbatim): "The causal series (past-only 28-day envelope, censored slots missing) is implemented in `experiments/data_prep.py` before V14."
**Splits** (all by corrected local timestamp; chronological per site; same calendar cut at every site):
| Set | Timestamps | Operating days scored | Use |
|---|---|---|---|
| Calibration | < 2024-06-01 12:00 | those ending ≤ 2024-06-01 12:00 | everything fitted: forecaster, σ, split-conformal and constant-ε levels, ACI initial buffer, N_L, N_net, κ_low, ramp limit r_up, N_max, rollout coefficient c, SAC training |
| Evaluation (P3, scored, G2) | [2024-06-01 12:00, 2024-09-01 00:00) | 2024-06-01 12:00 to 2024-08-31 12:00; the remaining 12 h are not scored | first scored stage; no fitting |
| Held-out (P4b, after G2, once) | every timestamp ≥ 2024-09-01 00:00 local (after the clock fix), all sites | 2024-09-01 12:00 onwards; 2024-09-01 00:00-12:00 is warm-up only | confirmatory stage |
The operating day starting 2024-08-31 12:00 straddles the held-out boundary and is never scored or simulated. Held-out definition
(fixed by the Director, verbatim from the brief): "every timestamp >= 2024-09-01 00:00 local (after the clock fix), all sites;
untouched until G2; runs once." The clock fix only adds hours to rows before 2024-03-11, so no row crosses the boundary (asserted,
V4). `heldout/` holds only its README until G2; held-out processing writes there after G2 only.
**Continuous operation.** Each site is simulated continuously over maximal runs of consecutive usable operating days, SoC carried
across days; a run starts at s0 = 0.6 of capacity with the generator off (ASSUMED: mid-band), and an unusable day ends a run.
**Seeds.** SAC seeds 101-110 per (κ, d) cell (10 seeds, POWER.md §6); reserve seeds 111, 112 (crash replacement only, 5.6); stress random policy seed 21;
forecaster `random_state` 0; SAC training day sampler seeded by the SAC seed; bootstrap seed 20261224; run-order seed 1224.

**Disclosures (required by the Director's brief; verbatim facts with source):**
- The P0 data check read all dates, counts only, before the held-out rule: `.lab/ALERTS.md`, line "AMBER 2026-12-24 research-director P0 data check (2026-12-24, before the held-out rule was set at G0) computed site summaries over all dates incl. >= 2024-09-01 (counts, completeness, zero-load shares, maxima; no model fit); disclose in PROTOCOL experiments/data_check.py:14".
- Site-selection thresholds were set after seeing development data: `results/pilot/data_prep.md:182-183` "These thresholds were chosen in this pilot AFTER inspecting development data, so PROTOCOL.md must adopt or change them openly." This protocol adopts them unchanged. The pilot also read the dates that are now the evaluation split (June-August 2024); those dates are development data, but the site set, the reconstruction thresholds of V7 and the censoring rule were chosen with them in view.
- **Design changes C1-C3 were chosen after a calibration-day pilot that measured outcomes** (`results/pilot/feasibility.md`,
  `results/pilot/fuel_variance.md`; calibration days only, no evaluation-split or held-out outcome read). The pilot ran LF, CC, a
  constant-ε certificate (LF inner policy), a never-on stress policy and the rollout shield (c = 1, untuned). With the drafted sizing
  (max of 5-min means, 4 h battery): single 5-min bins set the size (S06 max net load 6.016 kW vs 99.9th percentile 2.315 kW); LF
  burned no fuel on 99% of S06 days; no κ_low level qualified (S06 median longest run 0 steps at every κ ≥ 0.2); never-on inside the
  rollout shield had 0 of 846 avoidable-shortfall days at κ_low (4 of 846 with the 99.9th-percentile basis). With the 99.9th-percentile
  basis and a 2 h battery: 294 of 846 at κ = 0.4 and 0 at κ ≥ 0.8. C1-C3 were therefore author decisions (decisions 5-7, recorded at G1).
- **Cost risk known before the freeze (Q2):** the pilot certificate (constant ε, an in-sample profile forecast as stand-in, one
  vintage per day, untuned rollout) burned +6.6 to +24.8 L/day over LF, i.e. **2.4-9.5× LF's fuel**, on calibration days
  (`results/pilot/feasibility.md`, rating row 13). It is not the protocol's gradient-boosted/ACI bound and no SAC was run, but Q2
  (certified fuel below LF) is at risk, and this was known when the protocol was frozen.

## 4. Design and sample size
### 4.1 Factors and levels (final grid; cuts in section 8)
- **κ** ∈ {1.2, 1.0, 0.8, κ_low} (4 cells, POWER.md v2 changelog item (4)). 1.2, 1.0 and 0.8 as in `.lab/gates/G0_novelty.md:63`. **κ_low rule** (fixed now, computed once on
  calibration days, uses no controller outcome): the largest κ in {0.8, 0.7, 0.6, 0.5, 0.4, 0.3} (relative to N_net of C1) such that at every primary site the median
  calibration operating day has a run of consecutive steps with x > κ·N_net of at least 3·d_max + 1 = 19 steps (95 min, longer than
  the longest rollout window tested, W = 3d at d = 6). If none qualifies, κ_low = 0.3 and the paper says the κ < 1 contrast may be
  weak. (decision 7, recorded at G1) C3 (verbatim, `results/pilot/feasibility.md`): "{0.8, 0.7, 0.6, 0.5, 0.4, 0.3} (relative to N_net of C1); if none qualifies, κ_low = 0.3"; with C1 the pilot gives κ_low = 0.4,
  well below the POWER.md planning value 0.8. Reason: the question's contrast is "where that shield's short window cannot see the deficit"; the rule makes that true on a
  typical day by construction instead of assuming it at κ = 0.8 (INFERENCE that 0.8 may not suffice: real peaks are short).
- **d** ∈ {3, 6} steps (15, 30 min). Charter cut 1 (d 3 → 2 levels) applied. Both are whole 15-min MPC steps (`results/pilot/sac_timing.md:83`).
- **Bound type** ∈ {constant ε (predecessor form), hour-varying split conformal, hour-varying window-level ACI (primary)}; all three
  use the same score family and the same reliance set; levels fitted on calibration days (5.0 below).
- **α** ∈ {0.10 (primary, confirmatory, primary sites), 0.05 (secondary; confirmatory-grade test on the 8-site pool,
  SAC class)}: decision 2 (recorded at G1; adopted set). ACI γ = 0.05 at α = 0.10 and γ = 0.02 at α = 0.05 (POWER.md §3).
- **Inner policies**: SAC (10 seeds per κ × d, POWER.md §6; trained unshielded, pooled across primary sites); CE-MPC (d = 3 only, section 8);
  load-following LF and cycle charging CC (baselines, unshielded); stress policies "never-on" and "random" (seed 21) under the
  primary certificate at d = 6 (clause 2 only, no training).
- **Shields**: none; certificate (R*, C) with bound type × α (6 arms); rollout shield W = d + 1 (primary) and W = 3d (sensitivity),
  c tuned per α (4 arms); predecessor forecast-free full-window shield (reference only, c = 1).
- **Arms run** (per κ, d unless stated): SAC with **10 seeds** (101-110) × {none, certificate ACI α 0.10, certificate ACI α 0.05,
  rollout W = d + 1 at α 0.10} (the confirmatory arms); SAC with seeds 101-105 × {constant ε × 2 α, split conformal × 2 α, rollout
  W = d + 1 at α 0.05, W = 3d × 2 α, reference full-window shield} (secondary arms; 5 seeds to fit the budget); LF; CC; F;
  MPC (d = 3) × {none (evaluation stage only), certificate ACI α 0.10}; stress × certificate ACI α 0.10 (d = 6).
- **Sites and stages**: primary sites S06, S08, S12, S15, evaluation and held-out stages (all arms). 8-site pool for the α = 0.05
  secondary Q1 test: the 4 primary sites plus S07, S09, S10, S13 (S11 has no held-out day, POWER.md §1, and is not run); on the
  4 added sites only SAC × certificate ACI α 0.05 (10 seeds), LF and F are run (no MPC: budget). Other secondary-site analyses are
  exploratory.

### 4.2 Discriminating design
| Contrast | Hypothesis predicts | Competing hypothesis predicts | Cells that test it |
|---|---|---|---|
| Certificate vs rollout, undersized generator | H_κ, H_cert: Δr > 0 (rollout has avoidable-shortfall days on deficit runs longer than W), ΔF < m | H_roll: Δr ≤ 0 and rollout cheaper by > m | κ 0.8 and κ_low × d {3, 6} × SAC 10 seeds, primary certificate vs rollout W = d + 1, held-out (clause 4) |
| Same, generator at or above peak | H_κ, H_roll: certificate does not beat rollout (Δr ≤ 0 or ΔF > m) | H_cert: certificate beats rollout | κ 1.0 and 1.2 × d {3, 6} × SAC (only-where clause) |
| Window-length artefact | H_κ: Δr > 0 at κ_low persists at W = 3d (deficit run ≥ 19 steps by the κ_low rule) | Artefact: Δr vanishes at W = 3d | κ_low, W = 3d (secondary) |
| Coverage on non-exchangeable real data | H_cov: Y rate ≤ α; zero covered-day shortfalls; ACI err rate near α on held-out | H_shift: rate > α, or a covered-day shortfall | all κ × {SAC, MPC}; all certified arms incl. stress policies (clauses 1, 2) |
| Adaptive vs fixed bound under season shift (calibration Aug-May, held-out Sep-Dec) | ACI err rate stays near α; split conformal and constant ε drift from α | No difference between bound types | three bound types × α, held-out (secondary) |
| "Certificate costly" vs "policy poor" | costly: unshielded SAC/MPC below LF, certified not | poor: unshielded SAC ≥ LF while certified MPC < LF | all κ; SAC none vs certificate; MPC none (evaluation) vs certificate (classifier 5.3) |
| Soundness independent of policy quality | A_δ ≤ τ_A on every covered day for any inner policy | some policy (never-on, random) breaks a covered day | stress policies, all κ, d = 6 |
Every cell named here is in the grid of 4.1 and in the budget of section 8.

### 4.3 Certificate design choices fixed here (theory inputs, `theory/P1_P2_sketch.md` §6 and `theory/REVIEW_P1P2.md`)
- **Bound rule: intersection** (Director's brief; the latest rule "fails, by counterexample", `theory/REVIEW_P1P2.md:222`):
  u^eff,t_h = min over vintages issued ≤ t and live on δ (D5 reading).
- **Window: fixed end at de** (the setting A6′(a) of `theory/P1_P2_sketch.md:45`, "window running to the day's end and r_term =
  s_min"), applied in continuous operation with the day reset of P1(i). **Vintages**: issued at 00:00, 06:00, 12:00, 18:00 local
  with a 24 h horizon, so the vintage live at ds (issued at ds) and every later one cover [τ_v, de): this is alternative (b) of
  `theory/P1_P2_sketch.md:260-262` for this window, so no tail envelope ū is ever relied on and 𝓡_δ has no tail term. P2-T and
  rule R6 are therefore not used (P2-T stays a theory result for a receding variant that is not run).
- **R4: off.** Justification: R4 clips the bound with the tail envelope to enforce A-D3 for the receding window
  (`theory/P1_P2_sketch.md:283-290`). With a fixed-end window no step is added to the window as t advances, so the A-D3 condition at
  "the window's newly added last step" has no step to apply to, and P2(b) for the intersection rule reduces to the sub-window
  argument (u^eff non-increasing within a day, same terminal s_min). **Confirmed by both**: theory-lead, `theory/P1_P2_sketch.md`
  §7 (a), (b), (c) "CONFIRM"; derivation-checker, `theory/REVIEW_P1P2.md` "Third pass (V6c)", (a), (b), (c) "CONFIRM", conditional on
  F1-F3 below being in this protocol (they are). With no envelope, R4 is also undefined; turning it on would
  require defining ū and widening the score to the whole day (`theory/REVIEW_P1P2.md:200-202`), which enlarges err days and so
  q_δ, at no safety gain (safety holds without R4, `theory/P1_P2_sketch.md:290-291`).
- **Fallback design (pre-specified; used only on a systematic F2 failure, i.e. vintage horizons shorter than 24 h; with F3, an F1 failure costs fuel only and needs no fallback, derivation-checker note, `theory/REVIEW_P1P2.md` last section):** receding 24 h window with the P2-T terminal R̄, rule R6, the wide tail term
  over the whole day, and **R4 on**, so that P2(b) rests on no unenforced assumption. The choice is recorded in the G1 packet; no
  other part of this protocol changes.
- **Rules kept**: R1 (reject a candidate whose window clips at s_max), R2 (de-duplicate, F tried last), R5 (q_δ = +∞ ⇒ bypass, F all
  day), tolerances tol_p = 1e-9 kW + TOL_S·η_d/dt, TOL_S = 1e-9 kWh (`theory/P1_P2_sketch.md:295`). Commitment condition C kept
  (predecessor two-part certificate (R*, C)). C7 (verbatim): "Near de, condition C checks only steps inside [t, de) (theory §7(a))." **New rule R7** (protocol): if q_δ = −∞ (α_δ > 1), ACI bookkeeping keeps err_δ = 1 as
  Lemma 4.1 needs, and the shield uses q^used_δ = 0 (bound = point forecast); clause 2 uses q^used. Confirmed (V6c (c), both
  reviewers), with the reporting condition of 5.1: the ACI err rate and the issued-bound miss rate 1{S_δ > q^used_δ} are reported
  as separate quantities, and R5 and R7 days are counted.
- **D4 tolerance rule** (needed: the checker's independent test found 0 power failures in 19,886 feasible cases with it and 1,305
  with the old 1e-9 kW tolerance, `theory/REVIEW_P1P2.md` "Third pass", test 2): power-test tolerance
  **tol_p = 1e-9 kW + TOL_S·η_d/dt**, TOL_S = 1e-9 kWh; checked by V18.
- **Assumptions and rule added from the V6c reviews** (`theory/P1_P2_sketch.md` §7 (a); `theory/REVIEW_P1P2.md` "Third pass"):
  - **F1 (no latency, aligned clock):** the vintage issued at ds is usable at the first step of day δ, and every issue time is on
    the same local clock as ds (after the clock fix; no DST or time-zone offset). Code assertion: issue time ≤ first use (V21).
  - **F2 (horizon):** each vintage provides forecasts for every lead in [τ_v, de); a missing lead is a vintage failure, never a
    tail (V21).
  - **F3 rule (late or missing day-start vintage):** on steps of day δ before a vintage covering [t, de) is usable, the shield
    applies F (the controller then equals F0_δ and nothing relies on a tail). Reason: a latency of ℓ steps would otherwise leave ℓ
    steps uncovered and a missing 12:00 vintage 72 (until 18:00) (checker's clock combinatorics). With F3, F1 costs only fuel if
    violated. F3 days are counted and reported (5.1, section 9); they are not excluded.

### 4.4 Calibration versus evaluation (everything fitted, on calibration days only)
- **Forecaster** (telemetry-only; primary and only dispatch forecaster): per site, scikit-learn `HistGradientBoostingRegressor`
  (squared error, max_iter 300, learning_rate 0.05, max_leaf_nodes 31, early stopping off, random_state 0; no search), one direct
  model over all leads. Target: causal-free truth x at the 5-min target step; features: lead (min), target hour of day, target day
  of week, causal net load at issue (last bin), causal mean of the last 1 h and last 24 h, causal x at target − 24 h and target −
  7 days (missing allowed). Fitted on calibration issue times with 5 contiguous-block folds; **out-of-fold** vintages are used for
  every calibration-day quantity (σ, conformal levels, ACI buffer, rollout tuning, SAC training features); the model refit on all
  calibration days issues every evaluation and held-out vintage. No refit after 2024-06-01 12:00.
  Reference (descriptive only): day-ahead persistence of x; forecast skill = 1 − MAE_GB/MAE_persistence.
- **σ^v_h**: per site, mean |out-of-fold error| by target hour of day (24) × lead bucket (0-6, 6-12, 12-18, 18-24 h), floored at
  0.02 × N_net (ASSUMED floor against near-empty cells; how often it binds is reported).
- **Constant ε**: per site and α, the ⌈(n+1)(1−α)⌉-th smallest calibration score with σ ≡ 1 kW (n = calibration days). **Split
  conformal**: the same quantile of the σ-scaled calibration scores, fixed. **ACI**: q_δ = Q̃_δ(1 − α_δ), Q̃ = empirical quantile of
  all past scores (calibration out-of-fold scores, then every day already run), +∞ above 1 and −∞ below 0; α_{δ+1} = α_δ + γ(α −
  err_δ); one ACI state per site and α, shared by every κ, d and policy; starts on the first evaluation day and runs through the
  evaluation and held-out stages. **γ = 0.05 for α = 0.10 and γ = 0.02 for α = 0.05; ACI initial level α₁ = α on the first scored
  development day; no reset at the held-out start** (POWER.md §3: both γ below α/(1−α), synthetic q = +∞ share ≤ 0.0084). α_{d1} (the level on
  the first held-out day, known before the block opens) is recorded per site, and the deterministic block bound
  α + (α_{d1} + γ)/(nγ) and the all-days Prop. 4.1 bound are reported beside the CP result. Theory follow-up (not a protocol
  change; statistician's open issue 1, POWER.md §3 last sentence): the observed-α_{d1} form of the block bound is **confirmed by the
  derivation-checker** (`theory/REVIEW_P1P2.md` last section): it follows from the identity Σ err = nα + (α_{d1} − α_{d2+1})/γ and
  α_{d2+1} ≥ −γ (Lemma 4.1 lower half, kept by R5). The paper may quote it; the worst-case form is reported beside it.
- **Rollout shield**: per site, r_up = largest 5-min rise of x and N_max = largest x on usable calibration days; worst case
  ub_i = min(N_max, n_{t−1} + (i+1)·c·r_up), i = 0..W−1, n_{t−1} the last measured net load. Candidate ladder as the certificate's;
  a candidate is admitted iff the F-rollout from its next state over W steps has no shortfall in excess of F applied now
  (avoidable form, the same meter as A; Nekoei's "constant" scenario is dropped as dominated, `results/pilot/nekoei_shield_notes.md:63`).
  **c** per (κ, d, W, α): the smallest c in {0.1, 0.25, 0.5, 0.75, 1, 1.5, 2, 3} (C8, "because r_up > N_max at every primary site") whose calibration Y rate (SAC seeds 101-105, union) on the
  last 31 calibration operating days (2024-05-01 12:00 to 2024-06-01 12:00) is ≤ α (budget, section 8); the selected c is used for
  all 10 seeds; if none, c = 3 and this is reported. Reason: "calibrated
  on the same days" with the same target as the certificate; the smallest qualifying c is the least conservative (cheapest).
  The rollout tuning uses in-sample SAC policies (they trained on these days); stated as a limitation.
- **SAC**: SB3 SAC, MLP [128, 128], batch 256, train_freq 4, gradient_steps 1, learning_rate 3e-4, buffer 1e6, γ 0.995,
  learning_starts 1e4, N = 5e5 env steps, 1 torch thread (pilot settings, `results/pilot/sac_timing.md:88`; no search). Episodes:
  one calibration operating day of a primary site drawn uniformly, initial SoC uniform in [0.4, 1.0] of capacity, generator off;
  observation as the pilot's 11 features normalised by N_net (forecast summaries from out-of-fold vintages); reward −(fuel + 5 ×
  unserved kWh) per step, terminal value 0.30 L/kWh of stored energy (predecessor). Trained **unshielded**; the final checkpoint is
  used; no selection on any outcome. A pre-G1 pilot on calibration days (train_freq 1 vs 4 at 5e5, `results/pilot/sac_timing.md:94`)
  may change these settings only before the freeze.
- **CE-MPC**: predecessor MILP (on/off, minimum load, start delay) on a 15-min model, 24 h horizon (96 steps), planning on the
  block-averaged latest vintage n̂ (certainty equivalent, ε = 0), objective = the SAC reward over the horizon with the terminal
  value, HiGHS gap 1e-2, time limit 5 s; re-solved every hour and at each vintage issue; the planned 15-min actions are applied in
  sequence on the 5-min plant, each through the certificate (the shield uses the certificate bound, not n̂,
  `results/pilot/sac_timing.md:85`). Timeout or infeasible solve: keep the previous plan's next action (then shield).
- **LF**: predecessor `LoadFollowing` (margin 0.10, min_run 6), not tuned. **CC**: same start rule as LF; once on, the generator runs
  at P_g and charges the battery until SoC ≥ 0.8, then follows LF's stop rule (HOMER-style adaptation, not HOMER code).
- Counted fitted quantities per site: forecaster, 96 σ values, 2 constant-ε and 2 split-conformal levels, N_L, N_net, r_up, N_max;
  per design: κ_low (1), c (one per κ, d, W, α = 32), SAC weights. The certificate itself has no free parameter beyond α.

### 4.5 Sample size (from `analysis/POWER.md` version 2, 2026-12-24, signed by the statistician with conditions)
Site-days per cell are fixed by the calendar and the exclusion rules, not chosen; every κ and d cell uses the same site-days.
- **n per cell** (POWER.md §1, under the C5 operating-day rule, factor 846/893 = 0.9474; ASSUMED transfer to Sep-Dec and to the
  secondary sites): **primary: 382 calendar days, 287.0 usable**; **primary+secondary (8 sites): 765 calendar days, 561.1 usable**;
  per-site block m ≈ 72 days. S11 ends 2024-06-30 and has no held-out day.
- **Q1** (POWER.md §2.1, §2.4): at n = 287 the raw rule supports iff k ≤ 20 and refutes iff k ≥ 38 (α 0.10), k ≤ 8 / k ≥ 22 (α 0.05).
  With the effective-n rule (φ = 0.371, DEFF(72) = 2.154): **α = 0.10, primary set (n 287, n_eff 133.2): answerable**; support iff raw
  k ≤ 15, refute iff raw k ≥ 43 under the effective-n rule (option B; raw rule A: 38); P(refute | 2α) = 0.942; P(support | α/4) = 0.981, P(support | α/2) = 0.652.
  **α = 0.05, primary set: not adequately powered**: support iff raw k ≤ 5; P(refute | 2α) = 0.688; P(support | α/4) = 0.768,
  P(support | α/2) = 0.351. **α = 0.05, 8-site pool (n 561, n_eff 260.4): answerable**: support iff raw k ≤ 15; P(refute | 2α) =
  0.915; P(support | α/4) = 0.982, P(support | α/2) = 0.674. Hence the α set and pool of decision 2 (recorded at G1).
- **Dependence** (POWER.md §2.3): DEFF = 1 + (m − 1)ρ + (1 − ρ)·2Σ_{k<m}(1 − k/m)φ^k with sites fixed (ρ = 0). The lag-1 of the
  shortfall indicator could not be measured (1-3 AS days in the pilot), so φ = 0.371 is the largest measured lag-1 of the paired
  daily fuel difference under the recommended sizing (a stand-in). Monte Carlo at p = α = 0.05: P(support) 0.133 raw, 0.031 adjusted
  at φ = 0.371; 0.059 adjusted at φ = 0.5. The "supported" floor is φ = 0.371.
- **ACI** (POWER.md §3, unchanged in v2): γ = 0.02 (α 0.05), 0.05 (α 0.10); ACI initial level α₁ = α; no reset. Observed-α_{d1}
  block slack at n = 76 with α_{d1} ≈ α: about 0.046 and 0.039 (worst case 0.684 and 0.289). Q1 rests on the CP test, not on this bound.
- **Q2** (POWER.md §4, MEASURED variances from 846 calibration site-days, recommended sizing; Holm over 8, first step a = 0.00625;
  power 0.8; primary n 287): MDD as % of LF fuel: **CE-MPC 3.15-3.86%** (κ 0.4-1.2; 0.148-0.289 L/day); SAC 10 seeds (cv_seed 0.05,
  ASSUMED) 6.15-6.54%; SAC 5 seeds 8.10-8.40%. P(detect a 5% saving): MPC 0.967-0.998, **SAC 10 seeds 0.522-0.587**. **Q2 therefore
  rests mainly on the MPC arm; SAC is reported with this power caveat** (the clause wording is unchanged). 8-site pool: MPC 2.25-2.76%,
  SAC 10 seeds 5.74-5.96%. Under the drafted sizing (decisions 5-6, alternative rejected at G1) the MDD is 12-17% of a 2-3 L/day LF fuel: Q2
  unanswerable. The certified-arm proxy is LF inside a constant-ε certificate; the pilot certificate burned far more fuel than LF
  (disclosure, section 3), which is a substantive risk, not a power issue (POWER.md §7).
- **Q3** (POWER.md §5): AS days, exact one-sided McNemar at a = 0.05/4 = 0.0125, MDD at power 0.8, n 287: **0.032** (p01 = 0), 0.041
  (p01 0.005), 0.048 (p01 0.01); pool n 561: 0.017 / 0.025 / 0.030. Fuel at M = 5% of LF fuel (proxy cv_d and lag-1; cv_c ASSUMED),
  10 seeds, recommended sizing: M_min (power 0.8) 3.59 / 3.52 / 3.49 / 2.95% at cv_c 0.005, **4.06 / 4.00 / 3.97 / 3.50%** at cv_c 0.02
  (κ 1.2 / 1.0 / 0.8 / 0.4), 8.57-8.32% at cv_c 0.08; power at M = 5%: 0.980-0.999 / **0.940-0.985** / 0.329-0.349. **M = 5% is
  establishable under the recommended sizing unless cv_c ≈ 0.08.** Pilot AS-day counts make a difference plausible only in the κ_low
  cell (rollout 294/846 at κ 0.4; 0/846 at κ 0.8, 1.0, 1.2).
- **Seeds** (POWER.md §6): 10 (SE(10)/SE(5) for Q2 0.721-0.904).
- **C10** (verbatim, `results/pilot/feasibility.md`): "n per cell is re-projected with the operating-day usability rule (C5) and the measured fuel variances of `results/pilot/fuel_variance.csv`; `analysis/power.py` is re-run before the protocol commit (statistician)." Done: POWER.md v2 (numbers above).
- **Pre-G1 variance re-estimate: done** (calibration days only, pilot, never scored): `results/pilot/fuel_variance.md`/`.csv`
  replaced the borrowed predecessor variances in POWER.md v2. cv_seed and cv_c remain ASSUMED (no SAC in the pilot); the pilot arms
  used persistence or an in-sample profile, not the protocol forecaster (POWER.md §7).
- No optional stopping: if precision falls short, the result is reported as inconclusive, never re-run with more days or seeds
  (POWER.md §7). The held-out set is not thinned or extended.

### 4.6 Randomisation and blocking
Outcomes are deterministic given seeds, so order affects only wall time. The 80 SAC training jobs (4 κ × 2 d × 10 seeds) run first, in the order
`numpy.random.default_rng(1224).permutation`, on 2 single-thread workers with no other jobs; evaluation jobs follow, permuted with
the same generator; MPC jobs run interleaved with SAC evaluation on the second worker. Site-days are blocks: every arm sees the
same site-days; all contrasts are paired by site-day.

## 5. Analysis plan
**5.0 Units.** Unit of analysis = usable site-day (sites fixed, not sampled; inference conditional on these sites, stratified by
site; POWER.md §0). SAC runs within a κ cell are 20 policies (10 seeds × 2 d); the site-day outcome is averaged over d and seeds for
mean contrasts, and seeds are the second resampling unit.
**5.1 Q1.** Per κ × {SAC, MPC}, primary certificate, each stage: k = Σ Y_δ, n = usable site-days; one-sided 95% Clopper-Pearson
bounds (exact beta quantiles); three-way rule exactly as charter condition 2 (verbatim): **PROTOCOL fixes in numbers, before any scored result:** the fuel margin; the α levels; the avoidable-shortfall definition (whole day, against the fallback); a three-way decision rule (supported if the CP upper bound ≤ α, refuted if the CP lower bound > α, otherwise inconclusive, in which case the paper does not claim "≤ α"); held-out size sized for both support and refutation power (statistician); how day-to-day dependence is handled (by site or block, or stated as a limitation); the test behind "fuel below load-following". Operational form (POWER.md §2.3 recommendation (i)-(iii)): **refuted** if the raw one-sided 95% CP lower
bound computed on the dependence-adjusted effective sample (k/DEFF, n/DEFF), same one-sided 95% level, is > α (option B, decision 8, POWER.md §2.7) (decision 8, recorded at G1); the raw CP lower bound (option A) is reported beside it; **supported** if the effective-n CP upper bound ≤ α,
the CP rule applied to (k/DEFF, n/DEFF) with DEFF = DEFF(m, 0, max(0.371, φ̂_dev)), where φ̂_dev is the pooled within-site lag-1
autocorrelation of err_δ on the evaluation-stage (development) days, computed before G2 (rule fixed now); otherwise
**inconclusive** (the paper does not claim "≤ α"). The raw CP upper bound is reported beside it. Per-site counts k_s/n_s and a
leave-one-site-out decision are reported; a decision that flips when one site is dropped is flagged. Confirmatory: α = 0.10,
primary sites; secondary: α = 0.05, 8-site pool, SAC class. Clause 2: the count of covered site-days with A_δ > τ_A over every certified arm, with every case listed (site, day,
arm, step, trace saved). Secondary (descriptive): per-run rates with CP intervals; the policy-free err rate with CP interval; the
ACI all-days bound of Prop. 4.1 and the block bound on the held-out block (with the recorded α_{d1}); the same rule for constant ε,
split conformal and α = 0.05 on the primary sites (labelled secondary); censoring rule (a) sensitivity (5.6). **R7 reporting
condition** (V6c (c)): the ACI err rate and the issued-bound miss rate 1{S_δ > q^used_δ} are reported as separate quantities; the
counts of R5, R7 and F3 days are reported per site, stage and α.
**5.2 Day dependence** (charter condition 2; POWER.md §2.3). CP assumes independent days; held-out days are consecutive and
SoC is carried across days. Handling: the effective-n "supported" rule of 5.1 (design effect from the serial correlation; sites
fixed, so ρ = 0), the effective-n CP for "refuted" too (option B, decision 8), and the leave-one-site-out check. All mean contrasts use the two-way bootstrap of POWER.md
§4: SAC seeds resampled with replacement × circular moving-block bootstrap of site-days within each site (sites as strata), block
7 days, 10,000 resamples, seed 20261224, the same day indices for every arm in a resample; one-sided p = (1 + #{D* ≥ 0})/(B + 1).
Beside it: a paired t on site-day differences (MPC; df = n − 1) and a t on per-seed means (SAC; df = S − 1); a disagreement is
reported, the bootstrap decision stands. With 4 sites, a site-level (cluster) bootstrap is not usable and no claim is made about a
population of sites (stated as a limitation).
**5.3 Q2.** Per κ × {SAC, MPC}: mean Δ^LF (L/day and % of mean LF fuel; SAC site-day value averaged over seeds and d) with the
bootstrap of 5.2; one-sided H1 mean Δ^LF < 0; **Holm over the 8 tests** (2 inner policies × 4 κ cells), familywise 0.05 (POWER.md
§4). Decision as in the Q2 row; Holm-adjusted p-values and unadjusted 95% intervals reported. Classifier per κ (descriptive): "certificate costly" if unshielded π is below LF (upper bound < 0) and certified
π is not (lower bound > 0); "policy poor" if unshielded SAC is not below LF (lower bound ≥ 0) while certified MPC is below LF;
otherwise "unclassified". G per inner policy where defined (2.1). MPC unshielded exists on the evaluation stage only.
**5.4 Q3.** Δr and ΔF per κ, SAC (10 seeds) pooled over d, certificate ACI α 0.10 vs rollout W = d + 1 (c for α 0.10); bootstrap of
5.2, with the exact one-sided McNemar per seed reported beside it (POWER.md §5); **Bonferroni over the 4 κ cells** (one-sided bounds
at 1 − 0.05/4); the AS and fuel conditions inside one decision are an intersection (no further correction). Decision table
(verbatim, `analysis/POWER.md` §5 v2, with M as the margin m; the κ < 1 rows apply to κ 0.8 and κ_low):
| cell | outcome | condition |
|---|---|---|
| κ < 1 | supported | AS better AND UB(F_cert − F_roll) < M |
| κ < 1 | refuted | rollout's observed AS count ≤ certificate's AND UB(F_roll − F_cert) < −M |
| κ < 1 | inconclusive / trade-off | anything else |
| κ ≥ 1 | "only where" refuted | AS better AND UB(F_cert − F_roll) < M |
| κ ≥ 1 | "only where" stands | otherwise; reported as "no advantage detected" with the MDD |

CE-MPC Q3 contrasts: secondary, 95%. Secondary: W = 3d; α = 0.05; the reference full-window shield;
rollout and certificate rates against α with CP intervals; the Nekoei short-window metric for every arm (to show the property
mismatch). If a rate is 0 in both arms of a cell, Δr = 0 exactly and its bounds are 0 (the rules then turn on ΔF only).
**5.5 Q4** (secondary/exploratory, labelled): bound types (err rate by month, coverage per step and per window, fuel); W = 3d;
secondary sites; cross-day harm; generator starts; interventions; compute time per decision (median, p99). No confirmatory decision.
**5.6 Exclusion, failure and crash rules** (decided now):
- Site-days are excluded only by input-data rules applied before any controller runs: incompleteness (< 95% of 15-min slots with
  both load and PV), censoring rule (b) (drop a day with > 6 h of outage; impute ≤ 6 h), the straddling boundary days. Never by
  outcome. Sensitivity: censoring rule (a) (drop a day with > 1 h of outage) on the held-out Q1 and Q2 decisions, reported.
- A primary site keeps its role whatever its held-out usable-day count; counts are reported per site.
- SAC training crash (exception, NaN): rerun once with the same seed; then reserve seed 111, then 112; every failure listed. A policy
  that trains but performs badly is never replaced. Fewer than 8 valid policies of 10 in a (κ, d) cell: that cell is "insufficient".
- Simulation exception: rerun once; a deterministic repeat is a bug: stop, raise AMBER, fix, record a dated deviation, rerun the
  whole affected arm in every cell and stage already run.
- **Counterexample versus bug** (predecessor F8): a covered-day shortfall is a result. If a code fault is later found behind it,
  the counterexample still refutes the certificate as frozen at G1; the fixed version is a dated deviation and cannot be the
  confirmatory result for clause 2.
- MPC timeouts or infeasible solves: counted; if > 5% of solves in a cell, that cell's MPC results are flagged in every table.
- Shield certify failures and R5/R7 days: counted, never excluded.
**5.7 Two stages.** Every rule is applied on the evaluation stage (reported at G2) and again, unchanged, once on the held-out
stage after G2 with frozen artefacts (no retraining, no refit; only the ACI state moves, as the method prescribes). The held-out
decision is the confirmatory one; a disagreement between stages is stated. Both stages use the same policies, so the held-out run
generalises over days, not training seeds. MPC's evaluation stage covers June 2024 only (section 8).
**5.8 Exploratory** (labelled in every table): secondary sites; the latest bound rule is not run; anything not listed above.

## 6. Validation plan
All checks pass before any scored run; results go to `results/validation.json` (allowed after G1) with tolerance and PASS/FAIL.
Development data only (calibration days unless stated).
- **V1 energy balance**: per step |supply − demand − unserved + curtailed| ≤ 1e-9 kW; battery ledger ≤ 1e-7 kWh per day.
- **V2 start delay**: generator output exactly 0 for d steps after a command from off, then available (exact).
- **V3 determinism**: two runs of one arm on 10 site-days are bit-identical (all outputs).
- **V4 held-out assertions**: the loader raises on any timestamp ≥ 2024-09-01 00:00 local before and after the clock shift unless
  the post-G2 unlock is set; for every fitted artefact (forecaster, σ, levels, r_up, N_max, c, κ_low, SAC weights), C6 (verbatim): "every fitted artefact stores the max target timestamp it was fitted on, and it is < 2024-06-01 12:00. The truth series is built once by the frozen pipeline over all development rows, so its ±30-day envelope and ±14-day donor windows can read evaluation-split rows for calibration days; this is disclosed. The held-out truth is built after G2 by the same pipeline with the held-out filter lifted (separate unlock flag)." (assert); no row moves across 2024-09-01 00:00 under the clock fix (0 rows);
  `heldout/` contains only README.md (until G2).
- **V5 Hussain special case**: R* with P_g = 0, ε = 0, η_d = 1, dt = 1 h, 0 ≤ D_k ≤ P_inv, no s_max clipping and the window H set to
  the term count n + 1 of Eq. (13) as printed equals Eq. (13) in energy units within 1e-6 relative on 1,000 random cases
  (`theory/hussain_compare.md:26-49`).
- **V6 theory checks against the real experiment code** (`theory/P1_P2_sketch.md:219-220`, `theory/REVIEW_P1P2.md:222-223`): the
  tests of `theory/check_p1p2.py` re-run with the `experiments/` shield in place of the script's re-implementation:
  (a) sound cases (P1i_sound, P2_reissue intersection, REV_D2/R5 cases, REV_D6 where applicable): 0 days with A > τ_A;
  (b) expected failures (P1i_EF_outside_bound, P2_EF_latest_only_cover, P1ii_EF_per_step_bounds): each breaks at least 1 case, and the
      break counts equal the script's within ±10%; (c) **fixed-end window**: P2(b) intersection under the 4.3 design, 0 forced steps
      after the first admission on covered days (up to tol_p) on 800 synthetic episodes with upward revisions (theory
      script result to reproduce: intersection 0 days with A > τ, 0 forced steps; `theory/P1_P2_sketch.md` §7, `V6c_fixed_end_window`),
      and the R7 cases `V6c_R7`, `V6c_R7_stress` (0 clause-2 violations, 0 shortfall days without err); written confirmation that
      A-D3 is vacuous and R7 keeps P1(ii): **given by both** (theory-lead §7; derivation-checker "Third pass (V6c)"); (d) the real shield
      and the script's shield give identical admitted actions on 10,000 random states (0 mismatches) and R* within 1e-9 kWh;
      (e) R* monotone in each ε_k (0 violations on 3,000 pairs).
- **V7 reconstruction** (thresholds set now with the pilot values in view, see disclosures; a quality floor, not a test): on the
  frozen pipeline, restricted to calibration days, each primary site has a tail-test daily-energy nMAE ≤ 0.10, |bias| ≤ 0.05 and
  5-min power nMAE ≤ 0.50 on ≥ 50 tail-test days (pilot values on all development days: `results/pilot/data_prep.md:192-197`).
  A primary site failing it is reported and kept (no outcome-free swap after G1); its results are flagged. Secondary sites: reported only.
- **V8 censoring rule**: the frozen code reproduces `results/pilot/censoring.csv` counts exactly on development days (0 differences);
  no donor slot for a development day comes from ≥ 2024-09-01; zeros are never used as true demand.
- **V9 clock fix**: offsets equal `results/pilot/clock.csv`; after the fix, |daily PV centroid (30 days after 2024-03-11) − (30 days
  before)| ≤ 0.5 h at every site.
- **V10 avoidable-shortfall meter**: U^{F0} ≤ U^C + 1e-9 kWh for LF, CC, never-on, random and SAC-like controllers on 20 site-days
  per κ; three hand-built cases with known A exact to 1e-9 kWh.
- **V11 rollout shield**: hand cases reproduce the Nekoei pseudocode decisions (`results/pilot/nekoei_shield_notes.md:35-46`) on our
  plant (exact); with W = remaining day and c = 1 its actions equal the predecessor forecast-free shield on 10,000 states (0 mismatches).
- **V12 CE-MPC**: (a) perfect-forecast MPC (n̂ = x) mean fuel over 10 calibration site-days at κ 1.0, d 3 is below LF's (else
  stop and AMBER: the positive control is broken); (b) a hand case with constant net load matches its known optimum within 1e-3 L;
  (c) timeouts ≤ 5% of solves and an incumbent on every solve, on 5 calibration days per κ (matching the §5.6 flag rule) (C9); (d) planned SoC within bounds to 1e-6 kWh.
- **V13 LF and CC conformance**: three constructed situations each give exactly the documented command.
- **V14 forecaster causality**: changing every value after an issue time changes no forecast of that vintage (0 differences on
  100 vintages); out-of-fold forecasts never use their own fold.
- **V15 ACI**: α_δ ∈ [−γ, 1 + γ] on every day; Σ err = nα + (α_{d1} − α_{d2+1})/γ within 1e-9 on every block; R5 days apply F all
  day (A = 0, err = 0); R7 days have err = 1.
- **V16 SAC determinism**: two 1e5-step trainings with the same seed give identical evaluation fuel on 5 calibration days (|Δ| ≤ 1e-9 L).
- **V17 fuel adjustment**: F_δ = fuel + 0.26316 × (s_ds − s_de) to 1e-9 L on 10 site-days.
- **V18 tolerance budget and D4 rule**: the shield's power-test tolerance equals tol_p = 1e-9 kW + TOL_S·η_d/dt exactly (code
  assert); P·((tol_p + 1e-9)·dt + 1e-9·η_d) < τ_A at the frozen dt and P (arithmetic assert); F from R* − TOL_S passes the power
  test in ≥ 10,000 random feasible states (0 failures; the checker's test: 0/19,886 with the rule, 1,305 with 1e-9 kW).
- **V19 score**: S_δ computed from the shield's logs and independently from vintages and x agree within 1e-9 on every day.
- **V20 timing re-projection**: SAC, shielded-evaluation and MPC rates measured on calibration days; the section 8 projection is
  recomputed with them before any scored run.
- **V21 vintage timing and horizon (F1-F3)**: (a) every vintage's issue time is ≤ its first use and is on the same corrected local
  clock as ds (assert over all calibration and evaluation days: 0 violations); (b) every vintage has a forecast for every lead in
  [τ_v, de) (0 missing leads, else the vintage is marked failed); (c) clock combinatorics as the checker's test 3: with the frozen
  schedule, 0 certificate steps lack a covering vintage; with an injected latency of ℓ = 3 steps, exactly 3 steps are uncovered
  and F3 applies F on exactly those steps; with the 12:00 vintage removed, F3 applies F on the 72 steps until 18:00 (exact counts).
Not validated, stated as limitations: timestep convergence; sub-5-min peaks; reconstruction error on truly curtailed intervals
(unmeasurable, `results/pilot/data_prep.md:176-177`); any comparison with a real site's dispatch or with HOMER.

## 7. Threats to validity
- **Internal.** (a) Reconstructed PV is model output where curtailment is heavy (recon_uplift up to 0.97, `results/pilot/data_prep.md:87`);
  coverage and shortfall are of the reconstructed x. Mitigation: V7, labels; limitation sentence. (b) Censoring imputation removes or
  fills exactly the stressed hours, so demand is likely understated (`results/pilot/data_prep.md:47`); rule (a) sensitivity.
  (c) The rollout coefficient is tuned with in-sample SAC policies; certificate levels use out-of-fold scores. Asymmetry stated.
  (d) Post-hoc shielding of unshielded policies may overstate cost; stated. (e) Implementation bugs: V-suite, reproducibility audit.
  (f) Cross-day harm is not bounded by P1 (D7); cross-day metrics reported. C4 (verbatim): "(g) Telemetry is logged about every 15 min; 56-58% of 5-min net-load steps repeat the previous value, so ramps arrive in single 5-min steps and sub-15-min variability is not represented; the rollout c ladder absorbs the ramp scaling."
- **External.** Four primary sites in Kenya/Nigeria (country per site UNVERIFIED), 15 months, simulated single-bus plant with
  ASSUMED sizing ratios, telemetry-only forecasts, no generator site usable. Results do not transfer to real mini-grids without a site
  study. Paper sentence: "All results are from a simulated plant driven by measured load and reconstructed PV."
- **Construct.** A_δ measures load a full-generator fallback would have served, not SAIDI-type reliability. The rollout comparator is
  re-implemented on a 5-min plant with a window W that differs from Nekoei's 9 minutes (decision 1 (recorded at G1)); both safety metrics are
  reported so the property mismatch is visible. Y uses a union over policies (conservative for support).
- **Conclusion.** Consecutive days (5.2; φ for Q1 is a fuel-difference stand-in, POWER.md §2.3); 10 seeds (5 in secondary arms);
  same policies in both stages; fuel variances MEASURED on calibration days with pilot arms, cv_seed and cv_c ASSUMED (4.5); SAC's
  Q2 power for a 5% saving is only 0.522-0.587 (POWER.md §4); multiplicity handled by Holm over 8 (Q2) and Bonferroni over 4 κ cells
  (Q3) and disclosed family-wise rates for Q1 (2.3); α = 0.05 is not adequately powered on the primary sites (P(refute | 2α) = 0.688,
  POWER.md §2.4); the ACI theorem is vacuous on the held-out block unless γ is large
  (`theory/P1_P2_sketch.md:133-137`), so Q1 rests on the CP test, not on the theorem.
- **What we will not be able to claim**: field performance; fuel for any real site; that undersized generators are common; "never"
  or per-day guarantees; that R* is a new formula (it generalises Hussain Eq. (13), `theory/hussain_compare.md:63-65`); time-varying or
  adaptive-conformal reserves as new (`.lab/gates/G0_novelty.md:42-44`).

## 8. Stopping rules, budget and safety
**Compute budget**: about 24-30 h wall for scored runs on this 2-CPU workspace (Director's brief). Projection (planning arithmetic
from MEASURED pilot rates, ±50% per `results/pilot/sac_timing.md:34`; re-projected by V20):
| Item | Basis | Wall h |
|---|---|---|
| SAC training: 80 runs (4 κ × 2 d × 10 seeds), N = 5e5, train_freq 4, 2 workers | `sac_timing.md:46` (60 runs = 12.8 h), scaled | 17.1 |
| CE-MPC: 1,968 MPC site-days × 24 solves × 0.99 s / 2 workers | measured mean solve 0.99 s (`results/pilot/feasibility.md`, rating row 10); days: evaluation = first 14 operating days of June 2024 × 4 sites × {none, certificate} × 4 κ = 448; held-out ≤ 95 operating days × 4 sites × certificate × 4 κ = 1,520 | 6.5 |
| SAC/LF/CC/F/stress evaluation, primary sites, both stages | 640 SAC runs per stage (4 arms × 80 policies + 8 arms × 40) × ≤ 380 site-days × 288 steps at an ASSUMED 3,000 steps/s with policy inference (measured shield rates without inference 14.7k-30k steps/s, `feasibility.md` rows 8-9) | 6.4 |
| 8-site pool: S07, S09, S10, S13, both stages | 80 runs (certificate ACI α 0.05, 10 seeds × 4 κ × 2 d) at the same rate; LF, F | 0.8 |
| Rollout c tuning | 640 runs (8 c (C8) × 2 W × 40 policies of seeds 101-105) × 124 site-days at the same rate | 1.1 |
| Forecaster fit, vintages, validation suite, one 139 s data build | ASSUMED | 1.5 |
| **Total** | INFERENCE, ±50% | **33.3** |
**Budget flag:** adding the κ = 0.8 cell (4-cell family of POWER.md v2) raises the projection from 25.2 h (`feasibility.md`, 3 κ) to
33.3 h, above the 24-30 h planning range. **Accepted by the Director, 2026-12-24.** V20 still re-projects with measured rates, and the
cut order below applies only if a re-projection exceeds the trigger of 36.6 h (= the projected total 33.3 h + 10%).
**Cuts recorded** (sac_timing cut order, `results/pilot/sac_timing.md:96-100`, and charter checklist item 13): adopted (a) train
unshielded, shield at deployment; (b) train_freq 4; (c) 15-min CE-MPC; (d) two parallel single-thread jobs; charter cut 1 (d at 2
levels). SAC seeds raised to 10 for the confirmatory arms (POWER.md §6); the secondary arms use seeds 101-105 only. Recorded
reductions of the positive-control arm: CE-MPC on one bound and α (window-level ACI, α 0.10) and one d (d = 3), primary sites
only; hourly re-solve instead of every 15 min; MPC evaluation stage on the first 14 operating days of June 2024; unshielded MPC
on the evaluation stage only. Rollout c tuned on the last 31 calibration operating days. Not cut: α at 2 levels, 3 bound types,
held-out size.
**If any re-projection exceeds 36.6 h** (the projected total 33.3 h + 10%), cut in this order, each as a dated deviation confirmed by the statistician, before any scored run:
(1) W = 3d sensitivity arms dropped; (2) SAC seeds 10 → 5 (charter order item 2; POWER.md §6 then applies its 5-seed rows: Q2
SAC MDD 8.10-8.40% instead of 6.15-6.54% of LF fuel, POWER.md v2 §4); (3) α 2 → 1 (keep α 0.10; the 8-site pool runs are then dropped); (4) bound types 3 → 2
(drop split conformal; keep constant ε and window-level ACI). Items (1), (3), (4) save evaluation time only (training is
unshielded). Never cut: held-out site-days of the confirmatory arms, the κ levels. Once a scored run has started, no arm, seed, cell or site-day is cut; an overrun slips the schedule.
**Stopping**: never stop early for good results; never add seeds or days after seeing results. Stop and raise RED if any held-out
file is read before G2, a scored result predates the G1 commit, a headline number does not reproduce from `make all`, or PII is
found (condition 7). Crash rules: 5.6.
**Safety**: simulation only; no hardware, no electrical work, no human subjects. Dual use: civilian dispatch on public data;
residual risk of site-level operating patterns handled by condition 7.
**Data and privacy** (verbatim, `.lab/gates/G0_charter.md`, condition 7): **Data and privacy.** Only site-level VRM telemetry and site metadata are used. No customer-level table (`customers`, `sparkmeter*`, payments) is loaded, copied into the repo or released. Sites are referred to by Renewvia site identifiers; village names and coordinates are not republished. If any PII is found in the download, work stops and a RED alert is raised. `heldout/` (the last months of each site) is defined by date range before G1 and opened once after G2.
**Licences** (verbatim, `.lab/gates/G0_charter.md`, condition 8): **Licences (Charter item 1 exception, recorded as a ruling).** Any released derived data is CC BY-SA 4.0 with Renewvia attribution. The preferred release is MIT scripts plus split definitions that rebuild everything from doi:10.5281/zenodo.22149102. Renewvia and Open-Meteo (CC BY 4.0) are attributed in the data statement and in every data-derived figure caption. Before G3, check whether SEGAN and engrXiv accept figures derived from BY-SA data. Keep the MIT notice on any copied Nekoei code; do not use or release Nekoei data (CC BY-NC). `LICENSE`, `CITATION.cff` and the Zenodo metadata agree at G4.
Also: the Hussain 2018 PDF restricts republication and is never committed (`theory/hussain_compare.md:10`).
**Frugal fit** (verbatim, condition 11): **Frugal fit.** The paper states what connectivity each forecaster needs and keeps at least one telemetry-only forecaster arm, or names the offline gap as a limitation. Here every forecaster is telemetry-only and needs no connectivity beyond the site's
own logger; NWP inputs are not used (no coordinates in the file; Open-Meteo blocked, `results/datacheck/DATACHECK.md:13`).

## 9. Reporting
- Abstract validation level: "simulation on measured data". **Claim wording** (verbatim, `.lab/gates/G0_charter.md`, condition 10):
  **Claims.** The abstract says "simulation on measured data". PV is called "reconstructed from measurement". The guarantee is worded as a long-run day-level frequency ≤ α, never "never". "Undersized generators are common" stays out unless sourced. The κ direction is stated as the lab's hypothesis.
- Every number from `analysis/` → `paper/numbers.tex` (via `analysis/labnum.py`), including design constants (κ_low, c, σ floor
  hits, γ, α levels, m, n per cell). Planned macros: per stage, κ and class: n, k, CP bounds, decision; err rate; covered-day
  shortfall count; Δ^LF, Δr, ΔF with intervals and decisions; G; classifier; per-run rates; Nekoei metric; starts; interventions;
  cross-day metrics; counts of R5, R7 and F3 days; ACI err rate and issued-bound miss rate (separately); α_{d1} per site; compute time; budget used.
- Figures (IEEEtran two-column, Q-format, `.lab/gates/venue.md` section 5): teaser (one κ_low site-day: SoC, R*, rollout window,
  generator); Q1 (CP bounds per κ and class against α, err rate by month); Q2 (paired fuel differences vs LF); Q3 (Δr vs ΔF per κ
  with the margin band); Q4 (q_δ over time for the three bound types). Every data-derived caption carries the Renewvia attribution
  and licence (condition 8).
- **Claim templates** (fill bracketed numbers from numbers.tex; choose by the pre-registered decision):
  - Q1 supported: "In simulation on measured data, the certificate's held-out day-level avoidable-shortfall rate was [k]/[n] (95%
    upper bound [b] ≤ α = [α]) at κ = [κ], and no held-out day inside the issued bounds had an avoidable shortfall." Refuted:
    "... the rate's 95% lower bound [b] exceeded α = [α] at κ = [κ]" or "... a held-out day inside the issued bounds had an avoidable
    shortfall: [case]." Inconclusive: "... we cannot claim the rate is at or below α at κ = [κ] (95% CP interval [lo, hi])."
  - Q2 supported: "Certified [SAC/MPC] burned [Δ] L per site-day less than load-following at κ = [κ] (Holm-adjusted one-sided p = [p]))."
    Refuted: "Neither certified dispatcher burned less fuel than load-following at κ = [κ]."
  - Q3 (κ_low): "At κ = [κ_low], the rollout shield had [Δr] more avoidable-shortfall days per site-day than the certificate
    (bound [b]) at a fuel difference of [ΔF] L per site-day (margin [m])." Only-where (κ ≥ 1): stated per cell with its decision.
  - Secondary and exploratory: always prefixed "In a secondary analysis" or "In an exploratory analysis".
- Forbidden: "never", "guarantees zero unserved energy", "per day" guarantees, "real-world" or "field" results, "measured available
  PV", "first shield for mini-grid RL", "new reserve formula", time-varying or adaptive-conformal reserves as new, "undersized
  generators are common" unless SOURCED, any fuel number without "simulated".

## Decisions recorded at G1
The author's decisions, verbatim from `.lab/GATE_LOG.md` (2026-12-25): "approve G1 with charter conditions 1-10 and decisions 1-8 as recommended (W = d+1 with 3d sensitivity; alpha 0.10 primary on 4 sites, 0.05 secondary on 8-site pool; m = 5% of LF fuel; observed counts; C1, C2, C3 as proposed; refutation rule B, CP on the effective sample) and choices P1-P5 as written". Each item below shows the adopted option; the
other option is marked 'rejected at G1'. Choices the author made against a recommendation are noted as his (G1 charter §8 condition
9); there are none (every decision is the recommended option).
Recorded wording clarifications:
- Decision 1 (G1 charter §8 condition 2, verbatim): "9-minute" in the approved question is read as "Nekoei-style rollout window of W = d + 1 steps on the 5-min plant (W = 3d sensitivity)". The paper never calls the comparator "9-minute".
- Decision 8 (option B): "the one-sided 95% Clopper-Pearson lower bound" in the approved question is computed on the
  dependence-adjusted effective sample (k/DEFF, n/DEFF). The approved question's text is not edited.
1. **Comparator window W** (changes approved wording "9-minute", so it must be a recorded author decision). Source (verbatim,
   `.lab/ALERTS.md`): "AMBER 2026-12-24 ml-systems-engineer 9-minute rollout window not representable on a 5-min plant with a multi-step generator start; propose W = d+1 steps (Nekoei's 9 min = 8-min max blockage + 1); approved-question wording needs an author decision at G1 results/pilot/nekoei_shield_notes.md". Also verbatim, `results/pilot/nekoei_shield_notes.md:16-17`: "Window nb_steps = max_warmup + max_cooldown" and "warmup 3, cooldown 6 (steps of 1 min), so 9".
   **Adopted at G1:** W = d + 1 steps (20 or 35 min at d = 3 or 6) as the faithful structural analogue (their window covers the
   longest time a genset can be blocked plus one step; ours is d), with W = 3d (their 9:3 window-to-warm-up ratio) as a
   pre-registered sensitivity. **Rejected at G1:** simulate both arms on a 1-min plant with interpolated data, 9-step window, 3-min
   warm-up: literal to the wording, but it changes the plant and the d levels and invents sub-5-min behaviour
   (`results/pilot/nekoei_shield_notes.md:70-72`). The paper describes the window as "Nekoei-style, d + 1 steps" either way.
2. **α set and site pool.** **Adopted at G1 (agrees with the statistician, POWER.md §2.4):** α = 0.10 confirmatory on the 4 primary
   sites (n 287, n_eff 133.2; P(refute | 2α) = 0.942, P(support | α/2) = 0.652), and α = 0.05 as a secondary test on the 8-site pool
   (n 561, n_eff 260.4; P(refute | 2α) = 0.915, P(support | α/2) = 0.674), SAC class only, because on the primary sites alone α = 0.05
   is not adequately powered (P(refute | 2α) = 0.688). γ = 0.05 and 0.02 respectively (POWER.md §3). Qualification: the four added
   sites' PV reconstruction rests on few unflagged days (`results/pilot/data_prep.md:194-199`), so the α = 0.05 test carries a V7 flag
   for them; this is why it is secondary, not co-primary. **Rejected at G1:** α = 0.05 confirmatory on the primary sites (the
   conventional reliability target, `.lab/gates/G0_novelty.md:64`), accepting P(refute | 2α) = 0.688 and a large inconclusive
   probability, with α = 0.10 secondary.
3. **Fuel margin m (one value for clause 4 and the "only where" clause).** **Adopted at G1: m = 5% of the mean LF fuel per site-day
   of the same κ cell and stage.** Reconciliation with the measured variances (POWER.md v2 §5, recommended sizing, 10 seeds): the
   smallest margin establishable with power 0.8 is 3.59 / 3.52 / 3.49 / 2.95% at cv_c 0.005 and 4.06 / 4.00 / 3.97 / 3.50% at cv_c
   0.02 (κ 1.2 / 1.0 / 0.8 / 0.4); power at M = 5% is 0.940-0.985 at cv_c 0.02, but only 0.329-0.349 if cv_c ≈ 0.08 (M_min 8.32-8.57%).
   My first proposal (1%) is below every M_min and is withdrawn. Scale-free across sites and defined even when no policy saves fuel.
   Under the drafted sizing (alternatives of decisions 5-6) M_min is 11.40-18.64% and 5% has power ≤ 0.187. **Rejected at G1:** m = 4%
   (just above M_min at cv_c 0.02 for every κ; less power margin, closer to an operator-relevant difference). No published anchor for
   either value was found; the margin is an operator-relevance judgement.
4. **Reading of "reaches the certificate's avoidable-shortfall rate"** (clause 4). **Adopted at G1 (statistician's reading, POWER.md
   §5):** observed counts, i.e. the rollout shield's observed avoidable-shortfall day count ≤ the certificate's. A
   statistical-equivalence requirement would make the clause almost unrefutable; this is the lenient direction for refutation.
   **Rejected at G1:** CP/bootstrap-based, i.e. the one-sided (1 − 0.05/4) upper bound of Δr ≤ 0, which refutes only when the rollout
   shield's rate is demonstrably no worse.

5. **C1 sizing basis** (decided at G1; chosen after the calibration-day pilot, see the disclosure in section 3).
   **Adopted at G1:** C1 as proposed by the experiment-lead (N_L, N_net = 99.9th percentiles of 5-min means on usable calibration
   operating days; N_max stays the maximum). **Rejected at G1:** keep the drafted basis (maximum of 5-min means), accepting that single
   5-min bins set the plant size and LF burns almost no fuel at S06; state that Q2 and Q3 are then close to degenerate.
6. **C2 battery hours** (decided at G1; same disclosure). **Adopted at G1:** C2 as proposed (2 h × N_L), which makes the
   κ_low contrast exist (294 of 846 never-on rollout avoidable-shortfall days at κ 0.4, 0 at κ ≥ 0.8). **Rejected at G1:** keep 4 h and
   state that Q3 at κ_low is expected to be inconclusive (pilot: 0/846 AS days for both arms under the drafted sizing, POWER.md v2 §5).
7. **C3 κ_low ladder** (decided at G1). **Adopted at G1:** C3 as proposed (ladder {0.8, ..., 0.3} relative to N_net of C1,
   default 0.3; the pilot gives κ_low = 0.4). **Rejected at G1:** keep the drafted ladder {0.8, ..., 0.5} with default 0.5, where no level
   qualified in the pilot, and state that Q3 at κ_low is expected to be inconclusive.

8. **Refutation rule for Q1 clause 1 under day dependence.** Table verbatim from `analysis/POWER.md` §2.7 (FR = false refutation
   at p = α; family columns are union bound / value if cells were independent):
   | α, n | option | refute iff k ≥ | cell FR Markov (SE) | cell FR indep. | 4 cells | 8 cells | P(ref \| 2α) Markov / indep. | P(ref \| 3α) Markov |
   |---|---|---|---|---|---|---|---|---|
   | 0.10, 287 | A | 38 | 0.1203 (0.0010) | 0.0458 | 0.4813 / 0.4012 | 0.9626 / 0.6414 | 0.9819 / 0.9989 | 1.0000 |
   | 0.10, 287 | B | 43 | 0.0392 (0.0006) | 0.0050 | 0.1568 / 0.1478 | 0.3135 / 0.2737 | 0.9362 / 0.9882 | 1.0000 |
   | 0.10, 287 | C /4 | 48 | 0.0106 (0.0003) | 0.0003 | 0.0423 / 0.0417 | 0.0846 / 0.0816 | 0.8387 / 0.9305 | 0.9998 |
   | 0.10, 287 | C /8 | 50 | 0.0061 (0.0002) | 0.0001 | 0.0244 / 0.0242 | 0.0488 / 0.0478 | 0.7829 / 0.8794 | 0.9997 |
   | 0.05, 561 | A | 38 | 0.1120 (0.0010) | 0.0382 | 0.4480 / 0.3782 | 0.8960 / 0.6134 | 0.9704 / 0.9970 | 1.0000 |
   | 0.05, 561 | B | 43 | 0.0372 (0.0006) | 0.0042 | 0.1490 / 0.1409 | 0.2980 / 0.2619 | 0.9083 / 0.9756 | 0.9999 |
   | 0.05, 561 | C /4 | 48 | 0.0102 (0.0003) | 0.0003 | 0.0407 / 0.0401 | 0.0814 / 0.0785 | 0.7917 / 0.8888 | 0.9992 |
   | 0.05, 561 | C /8 | 50 | 0.0057 (0.0002) | 0.0001 | 0.0229 / 0.0227 | 0.0458 / 0.0449 | 0.7294 / 0.8229 | 0.9986 |

   **Adopted at G1: B.** Refute if the effective-n one-sided 95% CP lower bound, on n_eff = n/DEFF and k_eff = k/DEFF, is > α (the
   "supported" side already uses this rule). Per-cell FR under the Markov model 0.0392 (α 0.10) and 0.0372 (α 0.05), close to the
   nominal 0.05; P(refute | 2α) 0.9362 (α 0.10) and 0.9083 (α 0.05). It keeps the 95% level and the Clopper-Pearson form, but
   **requires a recorded wording clarification at G1**: "the one-sided 95% Clopper-Pearson lower bound" in the approved question is
   computed on the dependence-adjusted effective sample. The approved question's text is not edited.
   **Rejected at G1, A:** raw CP, the literal wording; per-cell FR 0.1203 (Markov), 8-cell union bound 0.9626 at α 0.10.
   **Rejected at G1, C:** B plus Bonferroni over the cells (1 − 0.05/4 or 1 − 0.05/8); C /8 holds the 8-cell rate near 0.05 (0.0488)
   but lowers P(refute | 2α) to 0.7829 (α 0.10) and changes the approved 95% level, so it needs a recorded wording change.
   Every option keeps P(refute | 3α) ≥ 0.9986.

Choices P1-P5, as confirmed at G1 ("choices P1-P5 as written"): P1 operating day
12:00-12:00 (rejected at G1: 00:00-24:00); P2 κ_low rule (rejected at G1: fixed κ = 0.8, `.lab/gates/G0_novelty.md:63`); P3 plant sizing
ratios (decisions 5-6; P_inv 1.2 × N_L unchanged); P4 fixed-end window with R4 off and rule F3 (fallback in 4.3); P5 Y as a union over policies for Q1 (rejected at G1:
per-policy rates with a Bonferroni rule).

## Sign-off (before freeze; the Director records the final status in the G1 packet)
| Role | Scope | Status | Evidence |
|---|---|---|---|
| statistician | sections 4-5 | SIGNED (POWER.md 2026-12-24 version 2), conditional on the author's G1 choices: sizing C1-C3 (POWER.md assumes the recommended one), α set and pool, M, γ | `analysis/POWER.md:3`, sign-off line before the Appendix; numbers integrated in 4.5; integration re-check **PASS** (`analysis/POWER.md`, last line) |
| theory-lead | 4.3, V6 | CONFIRMED V6c (a), (b), (c), with F1, F2 and the R7 reporting condition | `theory/P1_P2_sketch.md` §7 |
| derivation-checker | 4.3, V6c | CONFIRMED (third pass), conditional on F1-F3 being written into PROTOCOL (done in 4.3); protocol text check **PASS** (`theory/REVIEW_P1P2.md`, last section) | `theory/REVIEW_P1P2.md`, "Third pass (V6c)" |
| experiment-lead | sections 3, 6, 8 (feasibility, plant ratios, budget) | SIGNED WITH CHANGES C1-C10, 2026-12-24; C4-C10 adopted verbatim; C1-C3 written in as the recommended path and adopted by the author at G1 (decisions 5-7); re-projection 25.2 h (3 κ), 33.3 h with the 4th κ cell, accepted by the Director 2026-12-24 | `results/pilot/feasibility.md`, `results/pilot/fuel_variance.md` |
| author | decisions 1-8, choices P1-P5 | DECIDED 2026-12-25; decisions 1-8 and P1-P5 recorded verbatim | .lab/GATE_LOG.md, G1 entry 2026-12-25 |
The Deviations section stays last so that it can be appended after G1.

## Deviations
<!-- YYYY-MM-DD: what changed, why, which results it affects. Append only. -->

- 2026-12-25 (record, not a deviation): frozen at commit 8a4c5c1 (pushed 2026-12-25T00:26:43Z; `.lab/gates.json` G1 commit 8a4c5c1cb709dc97f1cbe2b5c9bb769f7ac9e987). Line 4's "<filled by gate.py>" was not filled by the tool; this entry is the authoritative freeze reference.

- 2026-12-25 DEVIATIONS DV1-DV4 and implementation readings (approved by the author in chat 2026-12-25, verbatim: "approve deviations DP-1 option A, DP-2, DP-3 nearest-30-days rule, DP-4 option A; confirm implementation readings I1-I11 as written"). Source and evidence: `results/validation/DEVIATION_PROPOSALS.md`, `results/validation/NOTES.md`, `results/validation.json` (P2 final validation run, code sha256 2f52fa82a5af5068f4dc34ba1b7f70de2dcdf50ff34227c71422a093246ed5ea, commit 535ed44). All proposed before any scored run; no held-out row read.
  - **DV1 (DP-1, option A), §4.4 CE-MPC horizon:** the planning horizon is min(96, remaining 15-min blocks of the latest usable vintage) (76-96 blocks at hourly re-solves), because a vintage issued every 6 h with a 24 h horizon cannot supply 96 blocks between issues. Rejected: padding beyond the vintage (invents forecasts); re-solving only at issues (contradicts "every hour").
  - **DV2 (DP-2), §6 V17:** the coefficient is exactly 0.25/0.95 L/kWh (the §2.1 definition); "0.26316" is its 5-decimal rounding.
  - **DV3 (DP-3), §6 V9:** where a 30-day window before or after 2024-03-11 has no qualifying day under the pipeline's own centroid rule, the nearest 30 qualifying days on that side are used (S14: 0.31 h ≤ 0.5 h).
  - **DV4 (DP-4, option A), §6 V12(c):** no change; V12(c) passed (20/480 = 4.2%) on the final run but failed on two earlier runs of the same code (6.0%, 6.5%) because the 5 s limit is wall time; MPC cells at κ 1.0 and 0.8 are expected to be flagged under §5.6 and are reported as flagged.
  - **Implementation readings I1-I11** (`results/validation/NOTES.md` "Implementation readings") are confirmed as the binding reading where this protocol is silent or ambiguous.

- 2026-12-25 CODE FREEZE (D4; G1 charter condition 3). Scored code sha256 694be8ffbbe1f2a2f812a44997b4cec5418e6278c86d18e04ba1d3ca890e2fae, committed at d7f7f62. Final validation (`results/validation.json`, `make validate` run alone, 17.3 min, calibration days only): 20 of 21 checks PASS; **V9 FAIL** at S14 only (centroid shift 0.567 h under DV3 > 0.5 h; S14 is a generator site with no usable day and is in no arm; offsets equal clock.csv at all 16 sites; shift ≤ 0.5 h at all 9 primary and secondary sites). The author chose, in chat 2026-12-25, verbatim: "V9 option A: keep V9 as a documented FAIL at S14 (unused site), named in the code-freeze entry; start the scored runs". DP-3 erratum: the 0.31 h quoted for S14 in DP-3 used the nearest 30 days on both sides, not DV3 as approved (`results/validation/DEVIATION_PROPOSALS.md`). V20 re-projection 28.98 h ≤ 36.6 h trigger: no cut. V12(c) 3.75% timeouts. Any later code change is a dated deviation.

- 2026-12-31 HELD-OUT PREPARATION (G2 decisions D1, D2 option A, audit Issue 2; G2 charter conditions 2-5). Author's G2 note, verbatim (`.lab/gates.json` G2): "approve G2; D1 as proposed; D2 option A; D3 accepted check whether best recommended answers b4 using it". Code after the freeze, written before any held-out row was read; held-out stage not yet run.
  - **Code hash and validation:** scored code sha256 cc2cca5d99ec7b6cb52f3106c414102b9ed18d9f420a722e6fa6eab30f4d104b, committed at f8c8a76 (no change to experiments/ since), replaces 694be8ffbbe1f2a2f812a44997b4cec5418e6278c86d18e04ba1d3ca890e2fae (code-freeze entry 2026-12-25, d7f7f62) for the held-out stage. Hash method as for the freeze (`experiments/validate.py` `code_sha()`): sha256 over the sorted `experiments/**/*.py`, each file adding its repository-relative path (UTF-8) and then its bytes, excluding `/pilot/` and `__pycache__`.
  - **D4 guard and re-validation (departure from the D1 proposal and from G2 charter condition 4, which said `make validate` would not be re-run):** the D4 guard requires `results/validation.json` to carry the working-tree hash. A guard edit to accept the validated hash via this entry was proposed and refused (an oversight control is not weakened). The author chose, in chat 2026-12-31, by selecting the option labelled verbatim: "Re-validate new code (Recommended)" ("Keep the guard as is; re-run the 17-min validation suite on calibration days for the new code"). The guard is unchanged. The G1 validation (code 694be8ff…, 20 of 21 PASS, V9 FAIL) is kept verbatim at `results/heldout_prep/validation_G1_frozen_694be8ff.json` and in git at d7f7f62. Re-validation of cc2cca5d… (`python3 experiments/validate.py`, calibration days only, 16.6 min, commit 1eb2b3b, log `results/heldout_prep/validate_newcode.log`): **19 of 21 PASS, 2 FAIL**:
    - **V9 FAIL** at S14 only, unchanged from G1 and for the same reason (centroid shift under DV3 > 0.5 h at S14, a generator site with no usable day and in no arm; author's G1 choice verbatim in the code-freeze entry).
    - **V4 FAIL** on one sub-test only, `unlock_without_G2_raises` (`experiments/mgs/vchecks.py:123-127`, unchanged since d7f7f62): it sets the unlock flag and expects a refusal because G2 is not approved. G2 was approved on 2026-12-31, so this sub-test cannot pass by design. Every other V4 measurement holds: raises_on_heldout True, passes_dev True, raw_rows_read_ge_heldout 0, rows moved by the clock fix 0, all artefacts before 2024-06-01 12:00, `heldout/` = README.md only. V12(c) passed on this run.
  - **Files changed vs d7f7f62** (all others byte-identical): `experiments/mgs/heldout.py` (new), `experiments/mgs/data.py`, `experiments/mgs/sim.py`, `experiments/run.py`. No simulation, certificate, policy, forecaster, fitting or analysis code changed.
  - **D1, held-out loader (C6, verbatim: "The held-out truth is built after G2 by the same pipeline with the held-out filter lifted (separate unlock flag)").** `mgs/heldout.py` runs the frozen `data_prep.prepare(src, causal=True)` unchanged, with only its cutoff lifted: the parquet read filter is raised, and the 5-min grid ends at the midnight after the last row. It writes `heldout/sites_heldout_v3.pkl`. Held-out operating days are ds ≥ 2024-09-01 12:00. The day starting 2024-08-31 12:00 is never simulated. The frozen final forecaster (fitted on calibration rows only) issues every vintage at or after 2024-09-01 00:00. No retraining or refit: σ, the levels, the sizing, r_up, N_max, c, κ_low and the SAC weights are the stored ones. The ACI state continues from `results/raw/L_evaluation_<site>_a<α>/aci_state.pkl`. The only way in is `heldout_guard()`: `.lab/gates.json` G2 approved AND `MGS2_HELDOUT_UNLOCK_POST_G2=1`. Disclosed, per C6: the truth series of the held-out build uses two-sided windows over all rows, so its values near 2024-08-31 can differ from the development build. Evaluation-stage results are unaffected, because they use the stored development cache. The causal (policy and forecaster input) series is past-only.
  - **D2 option A, record-only clause-2 trace (PROTOCOL 5.1 "listed (site, day, arm, step, trace saved)").** On certified arms, `sim.py` buffers raw per-step references (state, inner and applied action, admission, level, load, PV, bound, unserved, fuel, start, next SoC). It writes `results/raw/<cell>/traces/<arm>__<date>.json` only for a covered day with A_δ > τ_A, and adds `trace_steps` and `trace_path` to that day's record. It changes no computed quantity, RNG draw or decision. Measured overhead is within noise: −0.8% median on 25,344 steps, and records are identical with tracing on and off. The trace is written during the run, so an MPC case is traced too (MPC arms cannot be re-simulated exactly later).
  - **Audit Issue 2, input hashes.** Every manifest gains `input_sha256`: the hash method (sha256 over the file's raw bytes, 1 MiB chunks, lowercase hex, `mgs.data.file_sha256`), the fitted-artefact cache `artefacts_v3.pkl`, the data cache `sites_v3.pkl`, every SAC model file the run used, and, on the held-out stage, `heldout/sites_heldout_v3.pkl`. Values at preparation: artefacts c598c398c553f09d9b55ea5c56d428fac1cadf6b1ee9e7005c3b86d7af5860ce, sites 511d6dd3de1b96be970c646dd5f2d7fbc98435adf0c1ac1d92509f5e079900db.
  - **Equivalence (charter condition 3), evaluation dates only, outputs in /tmp:** 16 stored evaluation arms were re-simulated with the new code through `run.cell_eval`. They come from 4 E cells (S06 κ 1.2 d 6, S12 κ 0.4 d 3, S08 κ 1.0 d 3, S09 κ 0.8 d 6) and cover cert_aci (α 0.10 and 0.05), cert_split, cert_const, roll, ffref, none, LF, F, CC, never_on and random. All 15 deterministic arms are bit-identical in every record field except `ctl_time_s`. The one MPC arm is a tolerance check only (wall-time limit, DV4) and was also identical. A synthetic case (a toy certificate in /tmp) wrote a consistent trace. Auditor's independent check (2026-12-31, `audit/G2_heldout_prep.md`): scope confined to the loader, the record-only trace and the manifest hashes; no simulation maths or decision logic changed; three further arms from E cell S15 κ 0.4 d 6 (cert_aci_0.10, roll_W18_0.05, cert_const_0.05; 77 records each) identical; trace record-only; validation hash matches; held-out still closed. The auditor's only finding was this entry's earlier draft text.
  - Affects: provenance and the clause-2 listing of the held-out stage only. No evaluation-stage number changes. Results: none yet.
