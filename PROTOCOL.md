# Protocol: Does a conformal, forecast-conditioned reserve certificate pay for itself on measured mini-grid data? (working title)

Status: DRAFT until gate G1 is approved. Pilot runs (development data only) go to `results/pilot/` and are never reported as results. After G1 this file is append-only: changes go in `## Deviations` with a date and reason.
Author (accountable): Clement Aidoo · Project class: standard (conditional on the data test, G0 approval note) · Frozen at commit: <filled by gate.py>

Drafted 2026-12-24 by protocol-architect (task T10). Sections 4-5 are to be signed by the statistician in `analysis/POWER.md`
(written in parallel; every sample size below is "per POWER.md"); sections 3, 6 and 8 need the experiment-lead and theory-lead
feasibility sign-off. Not yet signed at drafting. Evidence labels: MEASURED (script in this repo, file named), SOURCED (file or
page named, verbatim quote), ASSUMED (a modelling choice made here, with its reason), INFERENCE (reasoning, to be checked),
UNVERIFIED. Every number in this file is either a design constant fixed here (with its justification) or copied from the file
cited next to it. None is a result.

**G1 preconditions** (verbatim, `.lab/gates/G0_charter.md`, condition 13): **Schedule.** All dates are targets. G1 is not approved until conditions 1-6 are met, and no gate or quality step is cut to hold 2027-03-23.
Status of conditions 1-6 as found in the repository at drafting (summary, not verbatim; the Director confirms in the G1 packet):
| Cond. | Subject | Status at drafting | Evidence |
|---|---|---|---|
| 1 | Real-data go/no-go, licence and DUA | PARTIAL: items 2, 4, 6 pass; item 3 (reconstruction) and item 4 (censoring) are now fixed rules in section 6 (V7, V8); the licence and "no data-use agreement" are not yet re-read on the Zenodo record page with a quote | `results/datacheck/DATACHECK.md:9`; `lit/sources.csv:7` (licence read at "abstract" level) |
| 2 | Numbers in PROTOCOL | Done in this file, except the three author decisions (section "Open decisions for G1") and the POWER.md values | sections 2, 4, 5 |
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
- "9-minute ... rollout shield": the window length on our 5-minute plant is an author decision (Open decision 1). This protocol is
  written with the recommended option W = d + 1 steps (primary) and W = 3d (sensitivity).
- "a margin fixed at G1": the fuel margin m (Open decision 2 lists α; Open decision 3 lists m).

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
  split at midnight (INFERENCE). ds, de = its start and end.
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
  that κ cell (SAC: 5 seeds × 2 d = 10 runs; MPC: 1 run at d = 3) has A_δ > τ_A. Because A_δ > τ_A implies err_δ = 1 for every
  run (P1(i)), Y_δ ≤ err_δ; the union is conservative for support. Per-run rates are reported beside it.
- **Day fuel** F_δ (L) = fuel burned in [ds, de) + (0.25/0.95) L/kWh × (s_ds − s_de) (predecessor adjustment, V17). Unadjusted
  fuel is reported too.
- **Fuel contrast versus LF** (Q2): Δ^LF_δ = F^{π,cert}_δ − F^{LF}_δ on the same site-day, κ and d (paired).
- **Shield contrasts** (Q3), same inner policy, site-day, κ and d: Δr = mean of (Y^roll_{p,δ} − Y^cert_{p,δ}) over runs p and
  site-days, Y_{p,δ} = 1{A_δ > τ_A} of run p; ΔF = mean of (F^cert_{p,δ} − F^roll_{p,δ}).
- **"Certificate beats rollout"** at a cell: one-sided lower bound of Δr > 0 AND one-sided upper bound of ΔF < m.
- **"Rollout reaches the certificate's rate with less fuel beyond the margin"** at a cell: one-sided upper bound of Δr ≤ 0 AND
  one-sided lower bound of ΔF > m (the rollout shield burns more than m less fuel than the certificate).
- **Fuel margin m** = [PLACEHOLDER m: author decision at G1, Open decision 3; not yet fixed] (Open decision 3).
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
| Q1 | Coverage and soundness: does the certificate keep the held-out day-level avoidable-shortfall rate at or below α, with no shortfall on covered days? | H_cov: rate ≤ α at every κ cell for both inner-policy classes; zero covered-day shortfalls in every arm | H_shift: on real, non-exchangeable data with policy feedback and reconstruction error the window-level coverage fails, rate > α; or the certificate (as coded) is not sound | Share of held-out usable site-days with Y_δ = 1 (fraction), per κ × {SAC, MPC}, primary certificate; count of covered days with A_δ > τ_A (days), every certified arm | Three-way CP rule per cell (5.1): supported if one-sided 95% CP upper ≤ α; refuted if one-sided 95% CP lower > α; else inconclusive (no "≤ α" claim). Q1 overall supported only if every cell is supported and the covered-day count is 0 | Clause 1 or clause 2 (2.3) |
| Q2 | Cost: does a certified inner policy burn less fuel than load-following? | H_save: at every κ cell, certified SAC or certified MPC has held-out fuel below LF | H_erase: certification erases the saving (both certified policies ≥ LF), because the certificate is costly or the policy is poor (classifier 5.3) | Paired mean Δ^LF (L per site-day), per κ × {SAC, MPC}, primary certificate | Per κ cell: supported if at least one class has Bonferroni one-sided upper bound of Δ^LF < 0 (3 κ tests: 98.33%); refuted if both classes have lower bound > 0; else inconclusive. Q2 overall: supported if every κ cell is supported; refuted if any cell is refuted; else mixed | Clause 3 (2.3) |
| Q3 | Comparator: does the certificate beat the rollout shield only where its short window cannot see the deficit? | H_κ (the lab's hypothesis, not a finding, charter condition 10): certificate beats rollout at κ_low; does not at κ ∈ {1.0, 1.2} | H_cert-global: certificate beats rollout at every κ. H_roll-global: rollout reaches the certificate's rate with less fuel at every κ, including κ_low | Δr (share of site-days) and ΔF (L per site-day), SAC pooled over d, primary certificate vs rollout W = d + 1 | κ_low (one test, 95%): supported if "certificate beats rollout"; refuted if "rollout reaches ... beyond the margin"; else inconclusive. κ ≥ 1 (two tests, Bonferroni 97.5%): "only where" supported at a cell if the beat condition demonstrably fails (upper bound of Δr ≤ 0, or lower bound of ΔF > m); refuted if "certificate beats rollout"; else inconclusive | Clause 4 at κ_low; "only where" clause at κ ≥ 1 (2.3) |
| Q4 | Secondary and exploratory: bound quality, window length, transfer, cross-day harm | descriptive (secondary: constant ε vs split conformal vs ACI; W = 3d; censoring rule (a); α_2. Exploratory: secondary sites, cross-day metrics) | — | ACI err rate and coverage on held-out vs split conformal and constant ε; fuel by bound type; Q1-Q3 estimators at W = 3d | Same estimators, 95% intervals, no confirmatory decision. Labelled secondary or exploratory in every table | Not a refutation target |

### 2.3 Refutation criteria (verbatim from the approved question, `.lab/QUESTION.md`) and their operational form
Verbatim: "it is refuted if the one-sided 95% Clopper-Pearson lower bound on the held-out day-level avoidable-shortfall rate under the certificate exceeds α, if any held-out day whose realised errors stay inside the issued bounds shows an avoidable shortfall, if neither certified inner policy's held-out fuel is below load-following's, or if at κ < 1 the rollout shield reaches the certificate's avoidable-shortfall rate with less fuel than the certificate beyond a margin fixed at G1; the 'only where' part is refuted if at κ ≥ 1 the certificate has fewer avoidable-shortfall days than the rollout shield at no more fuel beyond the same margin."

Margin placeholder: **the margin in the fourth clause and in the "only where" clause is m = [PLACEHOLDER m: author decision at G1, Open decision 3; not yet fixed]**. It is filled only by the
author's decision at G1 (Open decision 3) and is identical in both clauses ("the same margin").

| Clause (verbatim fragment) | Operational test (held-out stage; the evaluation stage applies the same rule and is reported at G2) |
|---|---|
| "the one-sided 95% Clopper-Pearson lower bound on the held-out day-level avoidable-shortfall rate under the certificate exceeds α" | Per κ cell × {SAC, MPC}, primary certificate (window-level ACI, intersection rule, α = α_1): k = Σ_δ Y_δ over n usable held-out site-days; refuted if CP_lower(k, n; 0.95) > α. The approved 95% level is kept per cell (no Bonferroni); the family-wise false-refutation probability at the planning rates is reported from POWER.md |
| "if any held-out day whose realised errors stay inside the issued bounds shows an avoidable shortfall" | Every certified arm (all bound types, both α, all κ, d, inner policies including the stress policies of 4.1): refuted if any held-out site-day has S_δ ≤ q^used_δ and A_δ > τ_A. Days bypassed by rule R5 (F all day) are covered trivially |
| "if neither certified inner policy's held-out fuel is below load-following's" | Per κ cell: refuted if, for both SAC (pooled over d) and MPC (d = 3), the Bonferroni one-sided lower bound of Δ^LF > 0 (Q2 row) |
| "if at κ < 1 the rollout shield reaches the certificate's avoidable-shortfall rate with less fuel than the certificate beyond a margin fixed at G1" | At κ_low: refuted if upper bound of Δr ≤ 0 and lower bound of ΔF > m (one-sided 95%) |
| "the 'only where' part is refuted if at κ ≥ 1 the certificate has fewer avoidable-shortfall days than the rollout shield at no more fuel beyond the same margin" | At κ = 1.0 or κ = 1.2: refuted if lower bound of Δr > 0 and upper bound of ΔF < m (one-sided Bonferroni 97.5%) |

### 2.4 Predictions per κ cell (H_cert / H_roll / H_κ; every cell is sampled, section 4)
| κ cell | H_κ (lab) | H_cert-global | H_roll-global | Why (INFERENCE) |
|---|---|---|---|---|
| 1.2 | rollout reaches the certificate's rate; ΔF ≥ 0 (certificate not cheaper) | certificate beats rollout | rollout reaches the rate with less fuel | once started, the generator covers any deficit, so a window covering the start delay (W = d + 1) sees everything that matters |
| 1.0 | as 1.2 | certificate beats rollout | as 1.2 | as 1.2, marginally |
| κ_low < 1 | certificate beats rollout: Δr > 0 (rollout has avoidable-shortfall days, its rate above α even after c is tuned), ΔF within m | certificate beats rollout | rollout reaches the rate with less fuel | a deficit run longer than W steps (guaranteed on a typical calibration day by the κ_low rule) drains the battery after the window has passed; F started earlier would have saved it |
| all | Q1: Y rate ≤ α; Q2: certified SAC or MPC below LF | — | — | ACI targets err rate α and Y ≤ err; MPC is the positive control for G |

## 3. System, data and materials
**Software** (MEASURED in `results/pilot/sac_timing.md:7-8` unless noted): Python 3.13.18; torch 2.15.0+cu132 (CPU only, CUDA
unavailable); stable-baselines3 2.9.2; gymnasium 1.4.0; numpy 2.5.3; scipy 1.18.1 (HiGHS via `scipy.optimize.milp`); pandas 3.0.5;
pvlib 0.16.1 (not used for PV: no coordinates); scikit-learn 1.9.1 (MEASURED today, `python3 -c "import sklearn"`). The
experiment-lead adds `experiments/requirements.txt` with exact pins (including the parquet reader) before any scored run.
Predecessor simulator reused read-only from `/home/claude/minigrid-shield/experiments/sim` (repository HEAD d6f1d1a at drafting);
the copied or adapted files are hashed (SHA-256) in every run manifest (`experiments/provenance.py`). Nekoei code read at
https://github.com/chandar-lab/SCU_RL_MicroGrid commit 7324010711222793acf6c6d70c9e4b06973aa12d (not vendored; MIT notice kept on
any copied line). The scored code is the commit frozen at G1 (filled by gate.py) plus later dated deviations only.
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
120 kW design, `/home/claude/minigrid-shield/PROTOCOL.md` section 3), with N_L = calibration peak load and N_net = calibration peak
net load (max of 5-min means on usable calibration days, recomputed on calibration days only; the pilot table
`results/pilot/peak_net_load.csv` used all development days and is not used): battery 4 h × N_L kWh, SoC 20-100%, η_c = η_d =
0.95; P_inv = 1.2 × N_L; generator P_g = κ × N_net, minimum load 30% of P_g, fuel 0.25 L/kWh + 0.08 L/h per kW rated; start delay
d. The experiment-lead may flip these ratios only before G1 (section "Open decisions", item P3).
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
**Seeds.** SAC seeds 101-105 per (κ, d) cell; reserve seeds 106, 107 (crash replacement only, 5.6); stress random policy seed 21;
forecaster `random_state` 0; SAC training day sampler seeded by the SAC seed; bootstrap seed 20261224; run-order seed 1224.

**Disclosures (required by the Director's brief; verbatim facts with source):**
- The P0 data check read all dates, counts only, before the held-out rule: `.lab/ALERTS.md`, line "AMBER 2026-12-24 simulation-engineer logger clock jump (2024-03-11) uncorrected in the P0 data check; its hour-of-day statements are approximate results/datacheck/DATACHECK.md:16".
- Site-selection thresholds were set after seeing development data: `results/pilot/data_prep.md:182-183` "These thresholds were chosen in this pilot AFTER inspecting development data, so PROTOCOL.md must adopt or change them openly." This protocol adopts them unchanged. The pilot also read the dates that are now the evaluation split (June-August 2024); those dates are development data, but the site set, the reconstruction thresholds of V7 and the censoring rule were chosen with them in view.

## 4. Design and sample size
### 4.1 Factors and levels (final grid; cuts in section 8)
- **κ** ∈ {1.2, 1.0, κ_low}. 1.2 and 1.0 as in `.lab/gates/G0_novelty.md:63`. **κ_low rule** (fixed now, computed once on
  calibration days, uses no controller outcome): the largest κ in {0.8, 0.7, 0.6, 0.5} such that at every primary site the median
  calibration operating day has a run of consecutive steps with x > κ·N_net of at least 3·d_max + 1 = 19 steps (95 min, longer than
  the longest rollout window tested, W = 3d at d = 6). If none qualifies, κ_low = 0.5 and the paper says the κ < 1 contrast may be
  weak. Reason: the question's contrast is "where that shield's short window cannot see the deficit"; the rule makes that true on a
  typical day by construction instead of assuming it at κ = 0.8 (INFERENCE that 0.8 may not suffice: real peaks are short).
- **d** ∈ {3, 6} steps (15, 30 min). Charter cut 1 (d 3 → 2 levels) applied. Both are whole 15-min MPC steps (`results/pilot/sac_timing.md:83`).
- **Bound type** ∈ {constant ε (predecessor form), hour-varying split conformal, hour-varying window-level ACI (primary)}; all three
  use the same score family and the same reliance set; levels fitted on calibration days (5.0 below).
- **α** ∈ {α_1 (primary, confirmatory), α_2 (secondary)}: Open decision 2 (recommended 0.05 and 0.10).
- **Inner policies**: SAC (5 seeds per κ × d, trained unshielded, pooled across primary sites); CE-MPC (d = 3 only, section 8);
  load-following LF and cycle charging CC (baselines, unshielded); stress policies "never-on" and "random" (seed 21) under the
  primary certificate at d = 6 (clause 2 only, no training).
- **Shields**: none; certificate (R*, C) with bound type × α (6 arms); rollout shield W = d + 1 (primary) and W = 3d (sensitivity),
  c tuned per α (4 arms); predecessor forecast-free full-window shield (reference only, c = 1).
- **Arms run** (per κ, d unless stated): SAC × {none, 6 certificate, 4 rollout, 1 reference} = 12 arms × 5 seeds; LF; CC; F;
  MPC (d = 3) × {none (evaluation stage only), primary certificate}; stress × primary certificate (d = 6).
- **Sites and stages**: primary sites, evaluation and held-out stages; secondary sites exploratory, non-MPC arms only, run last and
  only within budget (section 8).

### 4.2 Discriminating design
| Contrast | Hypothesis predicts | Competing hypothesis predicts | Cells that test it |
|---|---|---|---|
| Certificate vs rollout, undersized generator | H_κ, H_cert: Δr > 0 (rollout has avoidable-shortfall days on deficit runs longer than W), ΔF < m | H_roll: Δr ≤ 0 and rollout cheaper by > m | κ_low × d {3, 6} × SAC 5 seeds, primary certificate vs rollout W = d + 1, held-out (clause 4) |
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
  argument (u^eff non-increasing within a day, same terminal s_min) (INFERENCE by the protocol-architect, to be confirmed in writing
  by the theory-lead and the derivation-checker before G1, check V6c). With no envelope, R4 is also undefined; turning it on would
  require defining ū and widening the score to the whole day (`theory/REVIEW_P1P2.md:200-202`), which enlarges err days and so
  q_δ, at no safety gain (safety holds without R4, `theory/P1_P2_sketch.md:290-291`).
- **Fallback design if V6c is not confirmed before G1:** receding 24 h window with the P2-T terminal R̄, rule R6, the wide tail term
  over the whole day, and **R4 on**, so that P2(b) rests on no unenforced assumption. The choice is recorded in the G1 packet; no
  other part of this protocol changes.
- **Rules kept**: R1 (reject a candidate whose window clips at s_max), R2 (de-duplicate, F tried last), R5 (q_δ = +∞ ⇒ bypass, F all
  day), tolerances tol_p = 1e-9 kW + TOL_S·η_d/dt, TOL_S = 1e-9 kWh (`theory/P1_P2_sketch.md:295`). Commitment condition C kept
  (predecessor two-part certificate (R*, C)). **New rule R7** (protocol): if q_δ = −∞ (α_δ > 1), ACI bookkeeping keeps err_δ = 1 as
  Lemma 4.1 needs, and the shield uses q^used_δ = 0 (bound = point forecast); clause 2 uses q^used. Flagged for theory-lead
  confirmation (V6c).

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
  evaluation and held-out stages; γ, α_1 (initial α_δ) and any reset at the held-out start **per POWER.md**.
- **Rollout shield**: per site, r_up = largest 5-min rise of x and N_max = largest x on usable calibration days; worst case
  ub_i = min(N_max, n_{t−1} + (i+1)·c·r_up), i = 0..W−1, n_{t−1} the last measured net load. Candidate ladder as the certificate's;
  a candidate is admitted iff the F-rollout from its next state over W steps has no shortfall in excess of F applied now
  (avoidable form, the same meter as A; Nekoei's "constant" scenario is dropped as dominated, `results/pilot/nekoei_shield_notes.md:63`).
  **c** per (κ, d, W, α): the smallest c in {0.5, 0.75, 1, 1.5, 2, 3} whose calibration Y rate (SAC 5 seeds, union) on the last
  61 calibration operating days (2024-04-01 12:00 to 2024-06-01 12:00) is ≤ α; if none, c = 3 and this is reported. Reason: "calibrated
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
  per design: κ_low (1), c (one per κ, d, W, α = 24), SAC weights. The certificate itself has no free parameter beyond α.

### 4.5 Sample size (per `analysis/POWER.md`, signed by the statistician)
Held-out and evaluation site-days per cell are fixed by the calendar and the exclusion rules, not chosen: every κ and d cell uses
the same usable site-days. POWER.md must give, before G1:
1. n usable site-days per cell and stage (projected from development usable shares) and whether n is enough for the CP rule at α_1
   and α_2: power to support at planning rates below α, power to refute at rates above α, and the inconclusive band;
2. the family-wise false-refutation probability of the six clause-1 tests at the approved 95% level;
3. **γ** and **α_1** for ACI (and whether α_δ is reset at the held-out start), with the block bound (1 + 2γ)/(nγ) at the planned n;
4. the dependence handling of 5.2 (block length; effective-n rule) and its effect on the decisions;
5. the minimum detectable Δ^LF and ΔF at the Bonferroni levels used, compared with the margin m of Open decision 3;
6. the power of the Δr test at κ_low under the H_κ planning rates.
If POWER.md shows held-out n below what the CP rule needs at α_1, the held-out set is NOT thinned or extended after the fact; the
protocol records the expected inconclusive probability instead (charter: never cut held-out size below the power calculation).

### 4.6 Randomisation and blocking
Outcomes are deterministic given seeds, so order affects only wall time. The 30 SAC training jobs run first, in the order
`numpy.random.default_rng(1224).permutation`, on 2 single-thread workers with no other jobs; evaluation jobs follow, permuted with
the same generator; MPC jobs run interleaved with SAC evaluation on the second worker. Site-days are blocks: every arm sees the
same site-days; all contrasts are paired by site-day.

## 5. Analysis plan
**5.0 Units.** Unit of analysis = usable site-day of a primary site. SAC runs within a κ cell are 10 policies (5 seeds × 2 d);
policies are a second resampling unit.
**5.1 Q1.** Per κ × {SAC, MPC}, primary certificate, each stage: k = Σ Y_δ, n = usable site-days; one-sided 95% Clopper-Pearson
bounds (exact beta quantiles); three-way rule exactly as charter condition 2 (verbatim): **PROTOCOL fixes in numbers, before any scored result:** the fuel margin; the α levels; the avoidable-shortfall definition (whole day, against the fallback); a three-way decision rule (supported if the CP upper bound ≤ α, refuted if the CP lower bound > α, otherwise inconclusive, in which case the paper does not claim "≤ α"); held-out size sized for both support and refutation power (statistician); how day-to-day dependence is handled (by site or block, or stated as a limitation); the test behind "fuel below load-following".. Inconclusive ⇒ the paper does not
claim "≤ α". Clause 2: the count of covered site-days with A_δ > τ_A over every certified arm, with every case listed (site, day,
arm, step, trace saved). Secondary (descriptive): per-run rates with CP intervals; the policy-free err rate with CP interval; the
ACI all-days bound of Prop. 4.1 and the block bound on the held-out block; the same rule for constant ε, split conformal and α_2
(labelled secondary); censoring rule (a) sensitivity (5.6).
**5.2 Day dependence** (charter condition 2). CP assumes independent days; held-out days are consecutive. Handling: (i) the
primary CP decision as the approved question states; (ii) a dependence sensitivity: the same rule with n and k replaced by the
effective counts n_eff = n·(1 − ρ̂)/(1 + ρ̂), k_eff = k·n_eff/n, ρ̂ = pooled within-site lag-1 autocorrelation of Y (floored at 0),
or the rule POWER.md specifies; **the paper reports the weaker of the two decisions** (e.g. "supported" becomes "inconclusive" if
the sensitivity is inconclusive). All mean contrasts use a stratified moving-block bootstrap: within each site, 7-day blocks of
consecutive site-days resampled with replacement (block length per POWER.md if it sets another), 10,000 replicates, seed 20261224,
the same block indices for every arm in a replicate; for SAC, the 10 policies are resampled independently in each replicate
(two-way). Percentile intervals. With 4 sites, site-level clustering is not resampled (too few clusters): stated as a limitation.
**5.3 Q2.** Per κ × {SAC, MPC}: mean Δ^LF with the bootstrap of 5.2; Bonferroni over the 3 κ cells (one-sided 98.33%). Decision
as in the Q2 row. Classifier per κ (descriptive): "certificate costly" if unshielded π is below LF (upper bound < 0) and certified
π is not (lower bound > 0); "policy poor" if unshielded SAC is not below LF (lower bound ≥ 0) while certified MPC is below LF;
otherwise "unclassified". G per inner policy where defined (2.1). MPC unshielded exists on the evaluation stage only.
**5.4 Q3.** Δr and ΔF per κ, SAC pooled over d, primary certificate vs rollout W = d + 1 (c for α_1); bootstrap of 5.2; levels as
the Q3 row (κ_low 95% one-sided; κ ≥ 1 Bonferroni 97.5% one-sided). Secondary: W = 3d; α_2; the reference full-window shield;
rollout and certificate rates against α with CP intervals; the Nekoei short-window metric for every arm (to show the property
mismatch). If a rate is 0 in both arms of a cell, Δr = 0 exactly and its bounds are 0 (the rules then turn on ΔF only).
**5.5 Q4** (secondary/exploratory, labelled): bound types (err rate by month, coverage per step and per window, fuel); W = 3d;
secondary sites; cross-day harm; generator starts; interventions; compute time per decision (median, p99). No confirmatory decision.
**5.6 Exclusion, failure and crash rules** (decided now):
- Site-days are excluded only by input-data rules applied before any controller runs: incompleteness (< 95% of 15-min slots with
  both load and PV), censoring rule (b) (drop a day with > 6 h of outage; impute ≤ 6 h), the straddling boundary days. Never by
  outcome. Sensitivity: censoring rule (a) (drop a day with > 1 h of outage) on the held-out Q1 and Q2 decisions, reported.
- A primary site keeps its role whatever its held-out usable-day count; counts are reported per site.
- SAC training crash (exception, NaN): rerun once with the same seed; then reserve seed 106, then 107; every failure listed. A policy
  that trains but performs badly is never replaced. Fewer than 4 valid policies in a (κ, d) cell: that cell is "insufficient".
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
  the post-G2 unlock is set; every fitted artefact (forecaster, σ, levels, r_up, N_max, c, κ_low, SAC weights) stores the max
  timestamp it read and it is < 2024-06-01 12:00 (assert); no row moves across 2024-09-01 00:00 under the clock fix (0 rows);
  `heldout/` contains only README.md (until G2).
- **V5 Hussain special case**: R* with P_g = 0, ε = 0, η_d = 1, dt = 1 h, 0 ≤ D_k ≤ P_inv, no s_max clipping and the window H set to
  the term count n + 1 of Eq. (13) as printed equals Eq. (13) in energy units within 1e-6 relative on 1,000 random cases
  (`theory/hussain_compare.md:26-49`).
- **V6 theory checks against the real experiment code** (`theory/P1_P2_sketch.md:219-220`, `theory/REVIEW_P1P2.md:222-223`): the
  tests of `theory/check_p1p2.py` re-run with the `experiments/` shield in place of the script's re-implementation:
  (a) sound cases (P1i_sound, P2_reissue intersection, REV_D2/R5 cases, REV_D6 where applicable): 0 days with A > τ_A;
  (b) expected failures (P1i_EF_outside_bound, P2_EF_latest_only_cover, P1ii_EF_per_step_bounds): each breaks at least 1 case, and the
      break counts equal the script's within ±10%; (c) **fixed-end window**: P2(b) intersection under the 4.3 design, 0 forced steps
      after the first admission on covered days (up to tol_p) on 800 synthetic episodes with upward revisions, plus written
      confirmation by the theory-lead and derivation-checker that A-D3 is vacuous there and that R7 keeps P1(ii); (d) the real shield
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
  (c) timeouts ≤ 1% of solves on 5 calibration days per κ; (d) planned SoC within bounds to 1e-6 kWh.
- **V13 LF and CC conformance**: three constructed situations each give exactly the documented command.
- **V14 forecaster causality**: changing every value after an issue time changes no forecast of that vintage (0 differences on
  100 vintages); out-of-fold forecasts never use their own fold.
- **V15 ACI**: α_δ ∈ [−γ, 1 + γ] on every day; Σ err = nα + (α_{d1} − α_{d2+1})/γ within 1e-9 on every block; R5 days apply F all
  day (A = 0, err = 0); R7 days have err = 1.
- **V16 SAC determinism**: two 1e5-step trainings with the same seed give identical evaluation fuel on 5 calibration days (|Δ| ≤ 1e-9 L).
- **V17 fuel adjustment**: F_δ = fuel + 0.26316 × (s_ds − s_de) to 1e-9 L on 10 site-days.
- **V18 tolerance budget**: P·((tol_p + 1e-9)·dt + 1e-9·η_d) < τ_A at the frozen dt and P (arithmetic assert).
- **V19 score**: S_δ computed from the shield's logs and independently from vintages and x agree within 1e-9 on every day.
- **V20 timing re-projection**: SAC, shielded-evaluation and MPC rates measured on calibration days; the section 8 projection is
  recomputed with them before any scored run.
Not validated, stated as limitations: timestep convergence; sub-5-min peaks; reconstruction error on truly curtailed intervals
(unmeasurable, `results/pilot/data_prep.md:176-177`); any comparison with a real site's dispatch or with HOMER.

## 7. Threats to validity
- **Internal.** (a) Reconstructed PV is model output where curtailment is heavy (recon_uplift up to 0.97, `results/pilot/data_prep.md:87`);
  coverage and shortfall are of the reconstructed x. Mitigation: V7, labels; limitation sentence. (b) Censoring imputation removes or
  fills exactly the stressed hours, so demand is likely understated (`results/pilot/data_prep.md:47`); rule (a) sensitivity.
  (c) The rollout coefficient is tuned with in-sample SAC policies; certificate levels use out-of-fold scores. Asymmetry stated.
  (d) Post-hoc shielding of unshielded policies may overstate cost; stated. (e) Implementation bugs: V-suite, reproducibility audit.
  (f) Cross-day harm is not bounded by P1 (D7); cross-day metrics reported.
- **External.** Four primary sites in Kenya/Nigeria (country per site UNVERIFIED), 15 months, simulated single-bus plant with
  ASSUMED sizing ratios, telemetry-only forecasts, no generator site usable. Results do not transfer to real mini-grids without a site
  study. Paper sentence: "All results are from a simulated plant driven by measured load and reconstructed PV."
- **Construct.** A_δ measures load a full-generator fallback would have served, not SAIDI-type reliability. The rollout comparator is
  re-implemented on a 5-min plant with a window W that differs from Nekoei's 9 minutes (Open decision 1); both safety metrics are
  reported so the property mismatch is visible. Y uses a union over policies (conservative for support).
- **Conclusion.** Consecutive days (5.2); 5 seeds; same policies in both stages; multiplicity handled by Bonferroni within the Q2
  and Q3 families and reported family-wise rates for Q1; the ACI theorem is vacuous on the held-out block unless γ is large
  (`theory/P1_P2_sketch.md:133-137`), so Q1 rests on the CP test, not on the theorem.
- **What we will not be able to claim**: field performance; fuel for any real site; that undersized generators are common; "never"
  or per-day guarantees; that R* is a new formula (it generalises Hussain Eq. (13), `theory/hussain_compare.md:63-65`); time-varying or
  adaptive-conformal reserves as new (`.lab/gates/G0_novelty.md:42-44`).

## 8. Stopping rules, budget and safety
**Compute budget**: about 24-30 h wall for scored runs on this 2-CPU workspace (Director's brief). Projection (planning arithmetic
from MEASURED pilot rates, ±50% per `results/pilot/sac_timing.md:34`; re-projected by V20):
| Item | Basis | Wall h |
|---|---|---|
| SAC training: 30 runs (3 κ × 2 d × 5 seeds), N = 5e5, train_freq 4, 2 workers | `sac_timing.md:45` (design B, 5 seeds, tf4, 5e5) | 6.4 |
| CE-MPC: 1,860 MPC site-days × 46.6 s / 2 workers | 24 hourly solves × 1.94 s mean (`sac_timing.md:71`, 15min_24h gap 1e-2); days: evaluation June 2024 (30 operating days × 4 sites) × {none, certificate} × 3 κ = 720; held-out ≤ 95 operating days × 4 sites × certificate × 3 κ = 1,140 | 12.0 |
| SAC/LF/CC/F/stress evaluation, both stages | 360 SAC runs per stage × ≤ 380 site-days × 288 steps at an ASSUMED 3,000 steps/s with policy inference (shielded env alone: 11,148 steps/s, `sac_timing.md:21`) | 3.6 |
| Rollout c tuning | 360 runs × 244 site-days at the same rate | 1.2 |
| Forecaster fit, vintages, validation suite | ASSUMED | 1.5 |
| **Total** | | **24.7** |
**Cuts recorded** (sac_timing cut order, `results/pilot/sac_timing.md:96-100`, and charter checklist item 13): adopted (a) train
unshielded, shield at deployment; (b) train_freq 4; (c) 15-min CE-MPC; (d) two parallel single-thread jobs; charter cut 1 (d at 2
levels) and cut 2 (5 SAC seeds). Recorded reductions of the positive-control arm: CE-MPC on one bound and α (window-level ACI, α_1)
and one d (d = 3); hourly re-solve instead of every 15 min; MPC evaluation stage on June 2024 only; unshielded MPC on the
evaluation stage only. Not cut: α at 2 levels, 3 bound types, held-out size.
**If V20 projects > 30 h**, cut in this order, each as a dated deviation confirmed by the statistician, before any scored run:
(1) secondary sites dropped; (2) α 2 → 1 for SAC arms (keep α_1); (3) bound types 3 → 2 (drop split conformal; keep constant ε and
window-level ACI); (4) W = 3d sensitivity dropped; (5) MPC evaluation stage reduced to the first 14 operating days of June. Items
(2)-(4) save evaluation time only (training is unshielded). Never cut: held-out site-days of the confirmatory arms, SAC seeds below
5, the κ levels.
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
  cross-day metrics; compute time; budget used.
- Figures (IEEEtran two-column, Q-format, `.lab/gates/venue.md` section 5): teaser (one κ_low site-day: SoC, R*, rollout window,
  generator); Q1 (CP bounds per κ and class against α, err rate by month); Q2 (paired fuel differences vs LF); Q3 (Δr vs ΔF per κ
  with the margin band); Q4 (q_δ over time for the three bound types). Every data-derived caption carries the Renewvia attribution
  and licence (condition 8).
- **Claim templates** (fill bracketed numbers from numbers.tex; choose by the pre-registered decision):
  - Q1 supported: "In simulation on measured data, the certificate's held-out day-level avoidable-shortfall rate was [k]/[n] (95%
    upper bound [b] ≤ α = [α]) at κ = [κ], and no held-out day inside the issued bounds had an avoidable shortfall." Refuted:
    "... the rate's 95% lower bound [b] exceeded α = [α] at κ = [κ]" or "... a held-out day inside the issued bounds had an avoidable
    shortfall: [case]." Inconclusive: "... we cannot claim the rate is at or below α at κ = [κ] (95% CP interval [lo, hi])."
  - Q2 supported: "Certified [SAC/MPC] burned [Δ] L per site-day less than load-following at κ = [κ] (98.33% bound [b])."
    Refuted: "Neither certified dispatcher burned less fuel than load-following at κ = [κ]."
  - Q3 (κ_low): "At κ = [κ_low], the rollout shield had [Δr] more avoidable-shortfall days per site-day than the certificate
    (bound [b]) at a fuel difference of [ΔF] L per site-day (margin [m])." Only-where (κ ≥ 1): stated per cell with its decision.
  - Secondary and exploratory: always prefixed "In a secondary analysis" or "In an exploratory analysis".
- Forbidden: "never", "guarantees zero unserved energy", "per day" guarantees, "real-world" or "field" results, "measured available
  PV", "first shield for mini-grid RL", "new reserve formula", time-varying or adaptive-conformal reserves as new, "undersized
  generators are common" unless SOURCED, any fuel number without "simulated".

## Open decisions for G1
These change approved wording or fix a number that the approved question leaves to G1; the author records each at G1 in
`.lab/GATE_LOG.md`. The text above is written with the recommended option; the frozen text must contain no open alternative.
1. **Comparator window W** (changes approved wording "9-minute", so it must be a recorded author decision). Source (verbatim,
   `.lab/ALERTS.md`): "AMBER 2026-12-24 ml-systems-engineer 9-minute rollout window not representable on a 5-min plant with a multi-step generator start; propose W = d+1 steps (Nekoei's 9 min = 8-min max blockage + 1); approved-question wording needs an author decision at G1 results/pilot/nekoei_shield_notes.md". Also verbatim, `results/pilot/nekoei_shield_notes.md:16-17`: "Window nb_steps = max_warmup + max_cooldown" and "warmup 3, cooldown 6 (steps of 1 min), so 9".
   **Recommended:** W = d + 1 steps (20 or 35 min at d = 3 or 6) as the faithful structural analogue (their window covers the
   longest time a genset can be blocked plus one step; ours is d), with W = 3d (their 9:3 window-to-warm-up ratio) as a
   pre-registered sensitivity. **Alternative:** simulate both arms on a 1-min plant with interpolated data, 9-step window, 3-min
   warm-up: literal to the wording, but it changes the plant and the d levels and invents sub-5-min behaviour
   (`results/pilot/nekoei_shield_notes.md:70-72`). The paper describes the window as "Nekoei-style, d + 1 steps" either way.
2. **α levels.** **Recommended:** α_1 = 0.05 (primary, confirmatory) and α_2 = 0.10 (secondary), the levels proposed at G0
   (`.lab/gates/G0_novelty.md:64`) and used by POWER.md's planning (`analysis/power.py` constant ALPHAS); 0.05 is the conventional
   reliability target and 0.10 shows the fuel-coverage trade. **Alternative:** a single α = 0.10 (charter cut 3 applied now), which
   is easier to support with the held-out n but a weaker reliability claim.
3. **Fuel margin m.** **Recommended:** m = 0.01 × the mean LF fuel per site-day of the same κ cell and stage (the predecessor's
   litre margin, `/home/claude/minigrid-shield/PROTOCOL.md` D2; scale-free across sites; defined even when no policy saves fuel). It
   is adopted only if POWER.md shows the ΔF interval width at the planned n is below it; otherwise the author chooses between a
   wider margin and an expected inconclusive result. **Alternative:** m = 0.10 of the unshielded SAC saving (10 percentage points
   of S_unsh, the predecessor's ratio margin), used only where S_unsh is significantly positive, with the litre margin as fallback.
   No published anchor for either value was found.

Choices made here that the author may flip at G1 (not required by the brief; listed for transparency): P1 operating day
12:00-12:00 (alternative 00:00-24:00); P2 κ_low rule (alternative fixed κ = 0.8, `.lab/gates/G0_novelty.md:63`); P3 plant sizing
ratios (4 h battery, 1.2 × P_inv); P4 fixed-end window with R4 off (fallback in 4.3); P5 Y as a union over policies (alternative:
per-policy rates with a Bonferroni rule).

## Deviations
<!-- YYYY-MM-DD: what changed, why, which results it affects. Append only. -->
