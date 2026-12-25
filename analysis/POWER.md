# POWER: sample size, decision rules and multiplicity for PROTOCOL.md sections 4-5 (minigrid-shield-2)

Signed: **statistician**, 2026-12-24 (P1, task T10), **version 2**. This is a planning document; nothing in it is a result.
Code: `analysis/power.py` (numpy and scipy only). Run it from the repo root with `python3 -I analysis/power.py` (about 58 s on 2 vCPU;
deterministic). The full output is in the Appendix, and every number in this file is printed there. Labels: **MEASURED** = printed by
the script from repo files; **ASSUMED** = a planning assumption with a stated range; **DERIVED** = algebra shown here.

## Changelog
- **v2, 2026-12-24** (Director request; inputs: `results/pilot/fuel_variance.csv`/`.md`, `results/pilot/feasibility.md` C1-C3,
  C5, C10):
  - (1) The predecessor's borrowed variances and the 20.55 L/day scale are **removed**. Q2/Q3 now use the MEASURED calibration-day
    fuel scale, cv_d and lag-1 for two sizing scenarios. The primary scenario is the **recommended** one (p99.9 basis, 2 h battery,
    κ_low = 0.4); the **drafted** one (max basis, 4 h, κ_low default 0.5) is also shown.
  - (2) n per cell is re-projected with the C5 operating-day rule (factor 846/893 = 0.9474): primary **303 → 287**,
    primary+secondary **592 → 561**.
  - (3) Q1 is recomputed. Only n changed, plus the planning φ: φ was 0.3 (ASSUMED) and is now **0.371**, the largest measured lag-1
    under the recommended sizing. DEFF goes from 1.84 to 2.15.
  - (4) The κ family grows from 3 to **4 cells** (1.2, 1.0, 0.8, κ_low), so Bonferroni for Q3 is 0.05/4 and Holm for Q2 runs over 8.
  - (5) Q2/Q3 are given at margin M = 5% of LF fuel, together with M_min at power 0.8.
  - (6) The answerability verdict is updated.
  - Unchanged: the decision rules, the ACI section (γ, α₁) and the seed recommendation.
- **v2.2, 2026-12-25** (Director request): adds §2.7, which quantifies the Q1 refutation-rule options A, B and C for the author's
  G1 decision (script section 3c; Markov φ 0.371, 100,000 replicates, seed 20261232). It recommends no rule change by itself;
  the other output is unchanged.
- **v2.1, 2026-12-24** (G1 charter fix D7): adds §2.6, a Markov Monte Carlo of the raw-CP false-refutation rate at p = α
  (φ = 0.371, 100,000 replicates, seed 20261231), its family-wise figures, and the Q1-overall support caveat. Script section 3b.
  This is a disclosure number only; no rule changes. All other output is unchanged.
- v1, 2026-12-24: first version (borrowed variances).

Data boundary: held-out days were only COUNTED from first/last dates in `results/datacheck/site_summary.csv`. All fuel inputs come
from calibration operating days (ending ≤ 2024-06-01 12:00). No statistic of any row ≥ 2024-09-01 was computed.

Binding text, copied verbatim from `.lab/QUESTION.md` ("Approved question"): "it is refuted if the one-sided 95% Clopper-Pearson
lower bound on the held-out day-level avoidable-shortfall rate under the certificate exceeds α, if any held-out day whose realised
errors stay inside the issued bounds shows an avoidable shortfall, if neither certified inner policy's held-out fuel is below
load-following's, or if at κ < 1 the rollout shield reaches the certificate's avoidable-shortfall rate with less fuel than the
certificate beyond a margin fixed at G1; the 'only where' part is refuted if at κ ≥ 1 the certificate has fewer avoidable-shortfall
days than the rollout shield at no more fuel beyond the same margin."

## 0. Units, pairing, blocking
- **The unit is the site-day** (one operating day at one site; operating day as in PROTOCOL 2.1). Every controller, shield, κ cell
  and d cell is run on the same site-days, so **all κ cells have the same n**.
- **Sites are fixed.** Inference is conditional on these sites and stratified by site. Only within-site serial dependence enters
  the variance. A cluster bootstrap with 4 clusters is not used.
- **SAC seeds** are the replication unit for learned-policy claims. Days are crossed with seeds. Results are pooled over d within
  each κ cell.

## 1. Held-out site-days available (MEASURED counts; ASSUMED usable share)
Projected usable held-out days = held-out calendar days × the development usable share × the C5 factor 0.9474 (ASSUMED to carry over
to the secondary sites and to Sep-Dec).

| site | set | last date | held-out calendar days | projected usable (v1, calendar-day rule) |
|---|---|---|---|---|
| S06, S08, S12, S15 | primary | 12-05, 12-05, 12-04, 12-04 | 96, 96, 95, 95 | 87.4, 74.7, 68.2, 72.6 |
| S09, S10, S07, S13 | secondary | 12-05, 12-05, 12-05, 12-04 | 96, 96, 96, 95 | 86.9, 68.9, 66.6, 66.9 |
| S11 | secondary | **2024-06-30** | **0** | 0 |

**n per κ cell, under C5:**
- **primary: 382 calendar days, 287.0 usable** (v1: 302.9);
- **primary+secondary (8 sites): 765 calendar days, 561.1 usable** (v1: 592.3);
- per-site block m ≈ 72 days.

## 2. Q1: day-level avoidable-shortfall rate ≤ α (three-way Clopper-Pearson rule)
The rule (G0 charter condition 2), one-sided 95%:
- **supported** if the CP upper bound ≤ α;
- **refuted** if the CP lower bound > α;
- inconclusive otherwise.

The n requirements do not depend on the data:

| | α = 0.05 | α = 0.10 |
|---|---|---|
| n for support with k = 0 / 1 / 2 / 3 / 5 / 10 failures | 59 / 93 / 124 / 153 / 208 / 336 | 29 / 46 / 61 / 76 / 103 / 167 |
| n for P(refute) ≥ 0.8 / 0.9 at 2α | 191 / 256 | 89 / 121 |
| n for P(refute) ≥ 0.8 / 0.9 at 3α | 59 / 85 | 29 / 37 |
| n for P(support) ≥ 0.8 at α/4 / α/2 | 153 / 434 | 76 / 203 |
| at n = 287: support iff k ≤ / refute iff k ≥ (raw) | 8 / 22 | 20 / 38 |

Exact P(support) / P(inconclusive) / P(refute), assuming independent days:

| | p = α/4 | α/2 | α | 2α |
|---|---|---|---|---|
| α 0.05, n 287 | 0.989/0.011/0 | 0.707/0.293/0 | 0.048/0.920/0.032 | 0/0.074/0.926 |
| α 0.05, n 561 | 1/0/0 | 0.925/0.075/0 | 0.043/0.919/0.038 | 0/0.003/0.997 |
| α 0.10, n 287 | 1/0/0 | 0.946/0.054/0 | 0.048/0.906/0.046 | 0/0.001/0.999 |
| α 0.10, n 561 | 1/0/0 | 0.999/0.001/0 | 0.048/0.909/0.044 | 0/0/1 |

### 2.3 Day dependence (method)
**Method.** For a site block of m days with corr(i, j) = ρ + (1 − ρ)φ^|i−j|, the exact design effect is
DEFF = 1 + (m − 1)ρ + (1 − ρ)·2Σ_{k<m}(1 − k/m)φ^k (DERIVED). With sites fixed, ρ = 0, so this is an AR(1) design effect. The
lag-1 of the shortfall indicator itself cannot be measured, because the pilot had 1-3 AS days. The planning φ therefore uses a
stand-in: the **largest measured lag-1 of the paired daily fuel difference under the recommended sizing, φ = 0.371**, which gives
**DEFF(72) = 2.154**. Effective-n CP applies the CP rule to (k/DEFF, n/DEFF).

**Monte Carlo** (Markov days, 4 sites × 72 days, p = α = 0.05, 20,000 replicates). At φ = 0.371:
- P(support) is 0.133 with the raw CP and 0.031 with the adjusted CP;
- at φ = 0.5 the adjusted CP still gives 0.059.

**Rule for PROTOCOL** (change: the floor rises from 0.3 to 0.371).
- **Refutation** uses the raw 95% CP lower bound, as approved.
- **"Supported"** also requires the effective-n CP upper bound ≤ α, with DEFF = DEFF(m, 0, max(0.371, φ̂_dev)). Here φ̂_dev is the
  pooled within-site lag-1 of err_δ on development days, computed before G2.
- Per-site counts and a leave-one-site-out check are reported.

### 2.4 Which α is still answerable (adjusted, φ = 0.371)
- **α = 0.10, primary set (n 287, n_eff 133.2): answerable.**
  - support iff raw k ≤ 15; refute iff raw k ≥ 43 (raw rule: 38);
  - P(refute | 2α) = 0.942;
  - P(support | α/4) = 0.981, P(support | α/2) = 0.652.
- **α = 0.05, primary set: not adequately powered.**
  - support iff raw k ≤ 5;
  - P(refute | 2α) = **0.688** (v1: 0.778);
  - P(support | α/4) = 0.768, P(support | α/2) = 0.351.
- **α = 0.05, 8-site pool (n 561, n_eff 260.4): answerable.**
  - support iff raw k ≤ 15;
  - P(refute | 2α) = 0.915;
  - P(support | α/4) = 0.982, P(support | α/2) = 0.674.
- **Recommendation (unchanged in direction):** run α = 0.10 as confirmatory on the primary set. Run α = 0.05 as confirmatory only on
  the 8-site pool; otherwise report it with this power statement.

### 2.5 Multiplicity for Q1
- Support in every κ cell is an intersection-union claim, so each cell is tested at 95% with no correction.
- Refutation in any of the 4 κ cells is a union. The familywise false-refutation rate at the boundary, n = 287, is ≤ **0.1294**
  (α 0.05) and ≤ **0.1834** (α 0.10) by the union bound (v1, 3 cells: 0.0965 and 0.1294). The approved text fixes 95% per cell, so
  PROTOCOL must disclose these rates.

### 2.6 D7: false refutation and overall support under the dependence model (MEASURED by Monte Carlo; disclosure only)
**Setup.** Two-state Markov days per site with stationary P(1) = p and lag-1 correlation φ = 0.371. Sites are equal blocks: 4 × ~72
days for n = 287, 8 × ~70 days for n = 561. The rule is the raw one-sided 95% CP refutation, refute iff k ≥ 38 in both cases.
100,000 replicates, seed 20261231.

| | α 0.10, n 287 | α 0.05, n 561 |
|---|---|---|
| per-cell false refutation at p = α, Markov (MC SE) | **0.1230** (0.0010) | **0.1101** (0.0010) |
| same, independent days (exact) | 0.0458 | 0.0382 |
| 4 cells: union bound / if cells independent | 0.4921 / 0.4085 | 0.4406 / 0.3730 |
| 8 cells (4 κ × SAC, MPC): union bound / if cells independent | **0.9842** / 0.6501 | 0.8811 / 0.6068 (the α 0.05 test is SAC-only, so 4 cells apply) |
| independent-days union bound, 4 / 8 cells | 0.1834 / 0.3667 | 0.1526 / 0.3052 |

MC SE of each union bound = cells × per-cell SE (0.0042 and 0.0083 at α 0.10).

**Reading.** Under the protocol's own dependence model, the approved raw-CP refutation is roughly three times as likely to fire at
the boundary as under independence. Across the 8 Q1 cells at α 0.10, a false refutation somewhere is likely (between 0.65 and 0.98
when the true rate equals α). The κ cells share days, so the true figure lies between the per-cell value and the union bound.
This is a disclosure: it makes refutation easier, not support.

**Q1-overall support caveat.** At a true rate of α/2, a single cell is supported with probability 0.6155 (α 0.10, Markov MC SE
0.0015) or 0.6374 (α 0.05, pool), under the effective-n rule. Q1 needs all 8 cells, so P(Q1 overall supported) lies between
0.0206 (independent cells) and 0.6155 (identical cells). A certificate running at half its target can therefore easily come out
"inconclusive" overall.

### 2.7 Refutation-rule options for the author's G1 decision (MEASURED by Monte Carlo; independent-days rates are exact)
The three options:
- **A.** As written: refute if the raw one-sided 95% CP lower bound is > α.
- **B.** Refute if the effective-n one-sided 95% CP lower bound, on (k/DEFF, n/DEFF) with DEFF 2.154 / 2.153, is > α. The
  "supported" side already uses this rule.
- **C.** B at the Bonferroni level 1 − 0.05/c, where c = 4 cells (one inner-policy class) or c = 8 (4 κ × SAC, MPC). For "any cell
  refuted", Holm's first step is the same test.

FR = false refutation at p = α. The family columns give the union bound / the value if cells were independent, from the Markov
per-cell rate.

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

Option A here (0.1203) and in §2.6 (0.1230) come from different seeds. They differ by about 2 combined Monte Carlo SEs.

**Wording.**
- **Only A keeps the approved text "one-sided 95% Clopper-Pearson lower bound" literally true.**
- B keeps the 95% level and the Clopper-Pearson form, but applies it to the effective sample. That is an interpretation of the
  approved wording, so the author must record it at G1 as a wording clarification.
- C changes the level (98.75% or 99.375%). The approved wording no longer holds, so it needs a recorded wording change.

**Reading.**
- B brings the per-cell rate under dependence to 0.039, close to the nominal 0.05, and keeps power at 2α ≥ 0.908.
- C /8 is the only option that holds the 8-cell family-wise rate at about 0.05, at the cost of power at 2α of 0.78 (α 0.10) and 0.73
  (α 0.05).
- Every option keeps power at 3α ≥ 0.9986.
- The choice belongs to the author. B is the smallest change that makes the per-cell 95% level honest under the protocol's own
  dependence model.

## 3. ACI parameters γ and α₁ (unchanged in v2; the script output for this section is identical)
**Q1 rests on the CP test of section 2, not on the ACI bound.** The ACI bound concerns err_δ (coverage misses, a superset of shortfall
days), is deterministic, and is reported as design rationale beside the CP result.

DERIVED from the block identity already in `theory/P1_P2_sketch.md:105-106` (Σ_{d1..d2} err = nα + (α_{d1} − α_{d2+1})/γ) and
Lemma 4.1 (α_t >= −γ): **block err rate <= α + (α_{d1} + γ)/(nγ)**, where α_{d1} is the ACI level on the first held-out day. α_{d1} is
known before the held-out block opens (it depends only on days <= 2024-08-31). The "vacuous unless γ ≳ 0.3" statement
(`P1_P2_sketch.md:133`) uses the worst case α_{d1} = 1 + γ, i.e. slack (1+2γ)/(nγ). Slack at n = 76 / 95 (one site's block):

| γ | worst case (1+2γ)/(nγ) | α_{d1} = α = 0.05 | α_{d1} = α = 0.10 | α_{d1} reset to 0: 1/n | q = +∞ after one miss iff γ > α/(1−α) |
|---|---|---|---|---|---|
| 0.005 | 2.658 / 2.126 | 0.145 / 0.116 | 0.276 / 0.221 | 0.0132 / 0.0105 | no |
| 0.02 | 0.684 / 0.547 | 0.046 / 0.037 | 0.079 / 0.063 | same | no |
| 0.05 | 0.289 / 0.232 | 0.026 / 0.021 | 0.039 / 0.032 | same | no (threshold 0.0526 at α 0.05) |
| 0.1 | 0.158 / 0.126 | 0.020 / 0.016 | 0.026 / 0.021 | same | yes at α 0.05: 9.0 inf-days |
| 0.3 | 0.070 / 0.056 | 0.015 / 0.012 | 0.018 / 0.014 | same | yes: 15.7 (α 0.05), 5.7 (α 0.10) inf-days |

Pooling one ACI per site gives the same slack as one site (pooling does not tighten it). A reset to α_{d1} = 0 gives slack 1/n at any
γ but forces about 1/γ days of near-maximal quantiles (warm-up). Synthetic Monte Carlo (Student-t(3) scores, iid and drifting with a x1.3
shift into the block; 1,000 reps; **not data**): the bound held in every replicate (max violation < 0 in all 40 rows). Share of block
days with q = +∞ (fallback all day, a fuel cost): α 0.05: 0.0000 / 0.0043 / 0.0706 / 0.1883 / 0.4763 at γ = 0.005 / 0.02 / 0.05 /
0.1 / 0.3 (iid, continue); α 0.10: 0.0000 / 0.0001 / 0.0084 / 0.0542 / 0.2867.

**Recommendation (fix at G1):** γ = **0.02 for α = 0.05** and γ = **0.05 for α = 0.10** (both below α/(1−α); synthetic q = +∞ share
<= 0.0084; observed-α_{d1} slack at n = 76 about 0.046 and 0.039 if α_{d1} ≈ α). **α₁ = α** at the first scored development day; run
ACI continuously per site from the first development day to the end of the held-out block, with no reset; record α_{d1} for each site
at 2024-08-31 and report the deterministic block bound α + (α_{d1}+γ)/(nγ) and the all-days Prop. 4.1 bound beside the CP result.
The reset-to-0 variant is a possible secondary arm (slack 1/n, cost: 50 / 20 warm-up days). The theory-lead should check the
observed-α_{d1} form of the block bound (it is the sketch's own identity with Lemma 4.1 applied only to α_{d2+1}).

## 4. Q2: certified fuel below load-following
- **Estimator.** The mean over site-days of D = F_cert(inner) − F_LF (adjusted day fuel, PROTOCOL 2.1), also expressed as % of
  mean LF fuel. For SAC, each site-day is the mean over seeds. *Unchanged.*
- **Test.** One-sided. The decision uses a two-way bootstrap: seeds × a circular moving-block bootstrap of days within each site
  (block 7, sites as strata), 10,000 resamples. A paired t-test is reported beside it. *Unchanged.*
- **Multiplicity.** **Holm over 8 tests** (2 inner policies × 4 κ cells; v1: 6), so the first step is at a = 0.00625.
- **Variance (MEASURED, v2).**
  - Source: the pooled rows of `results/pilot/fuel_variance.csv`, 846 calibration site-days on the 4 primary sites.
  - cv_d = within-site SD of the daily paired difference / pooled LF mean, averaged over d.
  - Lag-1 = the maximum over d.
  - DEFF uses the AR(1) formula of §2.3 at the measured lag-1 (floored at 0), with m = 72.
  - **CERT−LF** (LF inside a constant-ε certificate, minus LF) is the proxy for both certified inner policies. CC−LF is shown as the
    low alternative.
  - The seed term cv_seed is still **ASSUMED** (0.02 / 0.05 / 0.10): the pilot had no SAC.
- **What the pilot arms are.** LF, CC and the certificate arm read persistence or an in-sample profile, not the protocol forecaster
  (`fuel_variance.md` line 11).

MDD (power 0.8, a = 0.00625), primary n = 287, as % of LF fuel (L/day):

| scenario | κ | LF L/day | cv_d (CERT−LF) | lag-1 | DEFF | MPC | SAC 5 seeds, cv_seed 0.05 | SAC 10 seeds, cv_seed 0.05 | P(detect a 5% saving): MPC / SAC 10 |
|---|---|---|---|---|---|---|---|---|---|
| **recommended** | 1.2 | 7.482 | 0.133 | 0.371 | 2.154 | 3.86% (0.289) | 8.40% | 6.54% | 0.967 / 0.522 |
| recommended | 1.0 | 7.042 | 0.133 | 0.353 | 2.070 | 3.78% (0.266) | 8.37% | 6.49% | 0.973 / 0.529 |
| recommended | 0.8 | 6.545 | 0.134 | 0.342 | 2.016 | 3.74% (0.245) | 8.35% | 6.47% | 0.975 / 0.533 |
| recommended | 0.4 | 4.695 | 0.136 | 0.162 | 1.380 | 3.15% (0.148) | 8.10% | 6.15% | 0.998 / 0.587 |
| drafted | 1.2 | 2.711 | 0.602 | 0.039 | 1.080 | 12.34% (0.334) | 14.42% | 13.42% | 0.126 / 0.105 |
| drafted | 1.0 | 2.588 | 0.618 | 0.068 | 1.144 | 13.04% (0.337) | 15.03% | 14.07% | 0.112 / 0.095 |
| drafted | 0.8 | 2.410 | 0.679 | 0.046 | 1.095 | 14.01% (0.338) | 15.87% | 14.97% | 0.096 / 0.083 |
| drafted | 0.5 | 1.938 | 0.825 | −0.030 | 1.000 | 16.27% (0.315) | 17.90% | 17.11% | 0.071 / 0.064 |

8-site pool (n = 561), recommended scenario: MPC 2.25-2.76%, SAC 10 seeds (cv_seed 0.05) 5.74-5.96%; P(5% saving) for SAC 10 is
0.620-0.660. With cv_seed 0.10, SAC 10 seeds rises to 11.0-11.2% (primary). CC−LF rows and all the cv_seed values are in the
Appendix.

**What the table says:**
- Under the recommended sizing, Q2 for MPC is well powered.
- Q2 for SAC is limited by seed variance: a 5% saving is detected with power of only about 0.5-0.6.
- Under the drafted sizing, Q2 is unanswerable at any realistic effect: the MDD is 12-17% of a 2-3 L/day LF fuel, because S06
  burns no LF fuel on 99% of days.

## 5. Q3: certificate vs rollout shield (κ 1.2, 1.0 ≥ 1; κ 0.8, κ_low < 1)
- **Pilot AS-day counts** (calibration days, d = 3; the certificate arm wraps LF, the rollout arm wraps a never-on policy; these are
  not the protocol arms):
  - recommended sizing: CERT 1/846 at every κ; ROLL **294/846 at κ 0.4**, and 0/846 at κ 0.8, 1.0, 1.2;
  - drafted sizing: 0/846 for both arms at every κ.
  - So an AS-day difference is plausible **only in the κ_low cell of the recommended sizing**. At κ 0.8 the κ < 1 prediction may
    not show on AS days. Under the drafted sizing, the AS half of Q3 cannot discriminate in any cell.
- **AS days.** Exact one-sided McNemar at **a = 0.05/4 = 0.0125** (v1: 0.05/3). MDD at power 0.8, primary n 287:
  - **0.032** (p01 = 0), 0.041 (p01 = 0.005), 0.048 (p01 = 0.01);
  - pool n 561: 0.017 / 0.025 / 0.030.
  - The pilot's κ_low gap (294 vs 1 of 846, a never-on stress policy) is far above these MDDs.
- **Fuel, M = 5% of LF fuel.**
  - No paired certificate-minus-rollout difference was measured, so **the measured CERT−LF cv_d and lag-1 are the proxy**.
  - cv_c (the SAC policy-by-shield SD) is ASSUMED 0.005 / 0.02 / 0.08.
  - Primary n, recommended sizing, 10 seeds:

| cv_c | M_min (power 0.8), κ 1.2 / 1.0 / 0.8 / 0.4 | power at M = 5% |
|---|---|---|
| 0.005 | 3.59 / 3.52 / 3.49 / 2.95% | 0.980-0.999 |
| 0.02 | 4.06 / 4.00 / 3.97 / 3.50% (0.304 / 0.281 / 0.260 / 0.164 L) | 0.940-0.985 |
| 0.08 | 8.57 / 8.54 / 8.53 / 8.32% | 0.329-0.349 |

  - With 5 seeds and cv_c = 0.02: M_min 4.01-4.50%, power at 5% 0.881-0.946.
  - **Drafted sizing:** M_min 11.40-18.64%, power at 5% ≤ 0.187.
  - **M = 5% is establishable under the recommended sizing unless cv_c ≈ 0.08.** Under the drafted sizing it is not.
- **Decision table, readings and multiplicity.** As in v1, but with Bonferroni over **4** κ cells (one-sided 0.05/4). The κ < 1 rows
  of the table now apply to both κ 0.8 and κ_low.

| cell | outcome | condition |
|---|---|---|
| κ < 1 | supported | AS better AND UB(F_cert − F_roll) < M |
| κ < 1 | refuted | rollout's observed AS count ≤ certificate's AND UB(F_roll − F_cert) < −M |
| κ < 1 | inconclusive / trade-off | anything else |
| κ ≥ 1 | "only where" refuted | AS better AND UB(F_cert − F_roll) < M |
| κ ≥ 1 | "only where" stands | otherwise; reported as "no advantage detected" with the MDD |

## 6. SAC seeds: 5 vs 10
- With the measured cv_d, SE(10)/SE(5) for Q2 is 0.721-0.904. The seed share of the variance at S = 5 is 0.366-0.959.
- Training costs 6.4 h for 5 seeds and 12.8 h for 10. `feasibility.md` re-projects the whole budget to 25.2 h with 10 seeds.
- **Recommendation unchanged: 10 seeds.**

## 7. Risks (v2)
- The variances come from pilot arms (a persistence forecaster and a constant-ε certificate), not from the protocol forecaster or
  SAC. cv_seed and cv_c are unmeasured.
- The Q3 fuel variance is a proxy.
- φ for Q1 is a fuel-difference stand-in.
- The C5 factor is assumed to carry over to the secondary sites and to Sep-Dec.
- In the pilot, the constant-ε certificate arm burned much more fuel than LF (`fuel_variance.md` §5, mean CERT−LF +6.6 to +23 L/day).
  Q2's "below LF" therefore depends on the protocol forecaster being much tighter. That is a substantive risk, not a power issue.
- No optional stopping.

Sign-off for PROTOCOL sections 4-5: statistician, 2026-12-24 (v2). It is conditional on the author's G1 choices: the sizing (C1-C3;
this document assumes the recommended one), the α set and pool, M, and γ.

## Appendix: full output of `python3 -I analysis/power.py` (v2.2)
```
analysis/power.py - minigrid-shield-2 POWER arithmetic (planning only; no result)
numpy 2.5.3, scipy 1.18.1, python 3.13.18

====================================================================================================
1. HELD-OUT SITE-DAYS AVAILABLE (dates only; held-out = local dates >= 2024-09-01, last date inclusive)
====================================================================================================
site  set        first       last        dev_cal_days  dev_usable  dev_usable_share  heldout_cal_days  projected_usable
S06   primary    2023-08-29  2024-12-05           369         336             0.911                96              87.4
S08   primary    2023-08-29  2024-12-05           369         287             0.778                96              74.7
S12   primary    2023-08-29  2024-12-04           369         265             0.718                95              68.2
S15   primary    2023-08-29  2024-12-04           369         282             0.764                95              72.6
S09   secondary  2023-08-29  2024-12-05           369         334             0.905                96              86.9
S10   secondary  2023-08-29  2024-12-05           369         265             0.718                96              68.9
S07   secondary  2023-08-29  2024-12-05           369         256             0.694                96              66.6
S13   secondary  2023-08-29  2024-12-04           369         260             0.705                95              66.9
S11   secondary  2023-08-29  2024-06-30           307         201             0.655                 0               0.0

C5 operating-day rule (feasibility.md: keeps 846 of 893 usable calendar days on primary calibration days): factor 0.9474, applied to every site (ASSUMED transfer to secondary sites and to Sep-Dec)
v1 projection (calendar-day usability): primary 302.9, primary+secondary 592.3

Primary (4 sites): calendar 382, projected usable operating days (C5) 287.0
Primary+secondary (8 sites with any held-out day of 9): calendar 765, projected usable (C5) 561.1
Per kappa cell: every kappa (and d) cell is evaluated on the SAME site-days, so n per cell = the totals above.
projected usable = held-out calendar days x development usable share x C5 factor (ASSUMED transfer; no held-out row read).

====================================================================================================
2. Q1: THREE-WAY CLOPPER-PEARSON RULE (one-sided 95%; support if upper <= alpha, refute if lower > alpha)
====================================================================================================

-- alpha = 0.05 --
(a) smallest n at which k failures still allow SUPPORT:
    k=0: n=59, k=1: n=93, k=2: n=124, k=3: n=153, k=5: n=208, k=10: n=336
(b) smallest n (stable over 25 consecutive n) with P(refute) >= 0.8 / 0.9 at true rate 2a, 3a:
    p = 2a = 0.10: n80 = 191, n90 = 256
    p = 3a = 0.15: n80 = 59, n90 = 85
    smallest n with P(support) >= 0.8 at p = 0, a/4, a/2 (stable 25):
      p = 0.0125: n80 = 153
      p = 0.0250: n80 = 434
(c) operating characteristic P(support) / P(inconclusive) / P(refute), exact binomial (independent days):
      n                   p=0.0000                p=0.0030                p=0.0125                p=0.0250                p=0.0500                p=0.1000                p=0.1500
     60     1.000/0.000/0.000     0.835/0.165/0.000     0.470/0.530/0.000     0.219/0.780/0.001     0.046/0.924/0.030     0.002/0.605/0.394     0.000/0.185/0.815  
    100     1.000/0.000/0.000     0.963/0.037/0.000     0.644/0.356/0.000     0.283/0.716/0.000     0.037/0.935/0.028     0.000/0.451/0.549     0.000/0.055/0.945  
    150     1.000/0.000/0.000     0.989/0.011/0.000     0.711/0.289/0.000     0.273/0.726/0.000     0.018/0.943/0.039     0.000/0.254/0.746     0.000/0.007/0.993  
    200     1.000/0.000/0.000     1.000/0.000/0.000     0.892/0.108/0.000     0.438/0.562/0.000     0.026/0.929/0.044     0.000/0.143/0.857     0.000/0.001/0.999  
    300     1.000/0.000/0.000     1.000/0.000/0.000     0.986/0.014/0.000     0.663/0.337/0.000     0.034/0.917/0.049     0.000/0.046/0.954     0.000/0.000/1.000  
    287     1.000/0.000/0.000     1.000/0.000/0.000     0.989/0.011/0.000     0.707/0.293/0.000     0.048/0.920/0.032     0.000/0.074/0.926     0.000/0.000/1.000  
    382     1.000/0.000/0.000     1.000/0.000/0.000     0.996/0.004/0.000     0.749/0.251/0.000     0.030/0.923/0.047     0.000/0.019/0.981     0.000/0.000/1.000  
    561     1.000/0.000/0.000     1.000/0.000/0.000     1.000/0.000/0.000     0.925/0.075/0.000     0.043/0.919/0.038     0.000/0.003/0.997     0.000/0.000/1.000  
    765     1.000/0.000/0.000     1.000/0.000/0.000     1.000/0.000/0.000     0.980/0.020/0.000     0.048/0.903/0.049     0.000/0.000/1.000     0.000/0.000/1.000  
    false refutation at the boundary p = a, n = 287: per kappa cell 0.0324; across 4 kappa cells (1.2, 1.0, 0.8, kappa_low) <= 0.1294 (union bound), 0.1233 if independent
    false refutation at the boundary p = a, n = 561: per kappa cell 0.0382; across 4 kappa cells (1.2, 1.0, 0.8, kappa_low) <= 0.1526 (union bound), 0.1441 if independent
    k thresholds:  n: k_support_max / k_refute_min
    60: 0/7; 100: 1/10; 150: 2/13; 200: 4/16; 300: 8/22; 287: 8/22; 382: 11/27; 561: 19/38; 765: 28/49

-- alpha = 0.1 --
(a) smallest n at which k failures still allow SUPPORT:
    k=0: n=29, k=1: n=46, k=2: n=61, k=3: n=76, k=5: n=103, k=10: n=167
(b) smallest n (stable over 25 consecutive n) with P(refute) >= 0.8 / 0.9 at true rate 2a, 3a:
    p = 2a = 0.20: n80 = 89, n90 = 121
    p = 3a = 0.30: n80 = 29, n90 = 37
    smallest n with P(support) >= 0.8 at p = 0, a/4, a/2 (stable 25):
      p = 0.0250: n80 = 76
      p = 0.0500: n80 = 203
(c) operating characteristic P(support) / P(inconclusive) / P(refute), exact binomial (independent days):
      n                   p=0.0000                p=0.0030                p=0.0250                p=0.0500                p=0.1000                p=0.2000                p=0.3000
     60     1.000/0.000/0.000     0.986/0.014/0.000     0.556/0.444/0.000     0.192/0.808/0.000     0.014/0.952/0.034     0.000/0.323/0.677     0.000/0.014/0.986  
    100     1.000/0.000/0.000     1.000/0.000/0.000     0.894/0.106/0.000     0.436/0.564/0.000     0.024/0.936/0.040     0.000/0.129/0.871     0.000/0.000/1.000  
    150     1.000/0.000/0.000     1.000/0.000/0.000     0.986/0.014/0.000     0.664/0.336/0.000     0.031/0.925/0.044     0.000/0.037/0.963     0.000/0.000/1.000  
    200     1.000/0.000/0.000     1.000/0.000/0.000     0.998/0.002/0.000     0.796/0.204/0.000     0.032/0.925/0.043     0.000/0.011/0.989     0.000/0.000/1.000  
    300     1.000/0.000/0.000     1.000/0.000/0.000     1.000/0.000/0.000     0.951/0.049/0.000     0.046/0.916/0.038     0.000/0.001/0.999     0.000/0.000/1.000  
    287     1.000/0.000/0.000     1.000/0.000/0.000     1.000/0.000/0.000     0.946/0.054/0.000     0.048/0.906/0.046     0.000/0.001/0.999     0.000/0.000/1.000  
    382     1.000/0.000/0.000     1.000/0.000/0.000     1.000/0.000/0.000     0.982/0.018/0.000     0.045/0.912/0.043     0.000/0.000/1.000     0.000/0.000/1.000  
    561     1.000/0.000/0.000     1.000/0.000/0.000     1.000/0.000/0.000     0.999/0.001/0.000     0.048/0.909/0.044     0.000/0.000/1.000     0.000/0.000/1.000  
    765     1.000/0.000/0.000     1.000/0.000/0.000     1.000/0.000/0.000     1.000/0.000/0.000     0.043/0.909/0.048     0.000/0.000/1.000     0.000/0.000/1.000  
    false refutation at the boundary p = a, n = 287: per kappa cell 0.0458; across 4 kappa cells (1.2, 1.0, 0.8, kappa_low) <= 0.1834 (union bound), 0.1711 if independent
    false refutation at the boundary p = a, n = 561: per kappa cell 0.0436; across 4 kappa cells (1.2, 1.0, 0.8, kappa_low) <= 0.1742 (union bound), 0.1632 if independent
    k thresholds:  n: k_support_max / k_refute_min
    60: 1/11; 100: 4/16; 150: 8/22; 200: 12/28; 300: 21/40; 287: 20/38; 382: 28/49; 561: 44/69; 765: 62/91

====================================================================================================
3. DAY DEPENDENCE: DESIGN EFFECT AND EFFECTIVE n (Q1)
====================================================================================================
planning phi for Q1 = max measured lag-1 of the paired daily fuel difference, recommended sizing, all kappa, d, contrasts (fuel_variance.csv pooled rows): 0.3711  [stand-in: the lag-1 of the shortfall indicator itself is not measurable on 1-3 AS days]
per-site block length m: projected 71.7 days, calendar 95.5 days (primary mean)
DEFF(m, rho, phi) = 1 + (m-1) rho + (1-rho) 2 sum_k (1-k/m) phi^k; rho = between-day ICC within site,
phi = lag-1 autocorrelation of the daily shortfall indicator (AR(1)-type).

   rho \ phi       0.00    0.10    0.20    0.30    0.50
      0.000        1.00    1.22    1.49    1.84    2.94
      0.005        1.35    1.57    1.84    2.19    3.29
      0.010        1.71    1.92    2.19    2.54    3.63
      0.020        2.41    2.63    2.90    3.24    4.32
      0.050        4.54    4.74    5.00    5.34    6.38

Effective n = n / DEFF (sites fixed -> rho = 0; serial phi only), primary projected / primary+secondary projected:
   phi=0.0: DEFF 1.000  n_eff primary  287.0  primary+secondary  561.1
   phi=0.1: DEFF 1.219  n_eff primary  235.5  primary+secondary  460.4
   phi=0.2: DEFF 1.491  n_eff primary  192.4  primary+secondary  376.3
   phi=0.3: DEFF 1.840  n_eff primary  156.0  primary+secondary  304.9
   phi=0.5: DEFF 2.944  n_eff primary   97.5  primary+secondary  190.6

Answerability at the planning DEFF (rho = 0, phi = 0.371): DEFF(m_p) = 2.154; effective-n CP on (k/DEFF, n/DEFF):
   primary projected            n=287 alpha=0.05: n_eff= 133.2; support iff raw k <= 5; refute iff raw k >= 25; P(refute|2a)=0.688 P(refute|3a)=0.985 P(support|p=0.003, a/4, a/2)=0.992/0.768/0.351 (eff. scale)
   primary projected            n=287 alpha=0.1: n_eff= 133.2; support iff raw k <= 15; refute iff raw k >= 43; P(refute|2a)=0.942 P(refute|3a)=1.000 P(support|p=0.003, a/4, a/2)=1.000/0.981/0.652 (eff. scale)
   primary+secondary projected  n=561 alpha=0.05: n_eff= 260.4; support iff raw k <= 15; refute iff raw k >= 43; P(refute|2a)=0.915 P(refute|3a)=1.000 P(support|p=0.003, a/4, a/2)=1.000/0.982/0.674 (eff. scale)
   primary+secondary projected  n=561 alpha=0.1: n_eff= 260.4; support iff raw k <= 38; refute iff raw k >= 75; P(refute|2a)=0.998 P(refute|3a)=1.000 P(support|p=0.003, a/4, a/2)=1.000/1.000/0.896 (eff. scale)

Monte Carlo (20,000 reps; two-state Markov days with lag-1 corr phi):
   (288 days = 4 sites x 72); size of the rule, raw CP vs effective-n CP with DEFF(72, 0, 0.371)
   alpha=0.05 phi=0.000 p=0.050: raw P(sup)=0.0485 P(ref)=0.0339 | adj P(sup)=0.0036 P(ref)=0.0060
   alpha=0.05 phi=0.000 p=0.025: raw P(sup)=0.7038 P(ref)=0.0000 | adj P(sup)=0.2725 P(ref)=0.0000
   alpha=0.05 phi=0.000 p=0.100: raw P(sup)=0.0000 P(ref)=0.9311 | adj P(sup)=0.0000 P(ref)=0.7976
   alpha=0.05 phi=0.371 p=0.050: raw P(sup)=0.1331 P(ref)=0.1029 | adj P(sup)=0.0314 P(ref)=0.0444
   alpha=0.05 phi=0.371 p=0.025: raw P(sup)=0.6700 P(ref)=0.0024 | adj P(sup)=0.3750 P(ref)=0.0007
   alpha=0.05 phi=0.371 p=0.100: raw P(sup)=0.0004 P(ref)=0.8351 | adj P(sup)=0.0000 P(ref)=0.7013
   alpha=0.05 phi=0.500 p=0.050: raw P(sup)=0.1747 P(ref)=0.1356 | adj P(sup)=0.0592 P(ref)=0.0689
   alpha=0.05 phi=0.500 p=0.025: raw P(sup)=0.6592 P(ref)=0.0065 | adj P(sup)=0.4091 P(ref)=0.0020
   alpha=0.05 phi=0.500 p=0.100: raw P(sup)=0.0029 P(ref)=0.7912 | adj P(sup)=0.0004 P(ref)=0.6697
   alpha=0.1 phi=0.000 p=0.100: raw P(sup)=0.0466 P(ref)=0.0447 | adj P(sup)=0.0032 P(ref)=0.0056
   alpha=0.1 phi=0.000 p=0.050: raw P(sup)=0.9432 P(ref)=0.0000 | adj P(sup)=0.6325 P(ref)=0.0000
   alpha=0.1 phi=0.000 p=0.200: raw P(sup)=0.0000 P(ref)=0.9991 | adj P(sup)=0.0000 P(ref)=0.9889
   alpha=0.1 phi=0.371 p=0.100: raw P(sup)=0.1293 P(ref)=0.1241 | adj P(sup)=0.0253 P(ref)=0.0404
   alpha=0.1 phi=0.371 p=0.050: raw P(sup)=0.8623 P(ref)=0.0001 | adj P(sup)=0.6075 P(ref)=0.0001
   alpha=0.1 phi=0.371 p=0.200: raw P(sup)=0.0000 P(ref)=0.9829 | adj P(sup)=0.0000 P(ref)=0.9405
   alpha=0.1 phi=0.500 p=0.100: raw P(sup)=0.1672 P(ref)=0.1613 | adj P(sup)=0.0498 P(ref)=0.0704
   alpha=0.1 phi=0.500 p=0.050: raw P(sup)=0.8396 P(ref)=0.0019 | adj P(sup)=0.6072 P(ref)=0.0004
   alpha=0.1 phi=0.500 p=0.200: raw P(sup)=0.0001 P(ref)=0.9666 | adj P(sup)=0.0000 P(ref)=0.9093

====================================================================================================
3b. D7 (G1 charter): MARKOV MONTE CARLO OF THE RAW-CP FALSE-REFUTATION RATE AT p = alpha, AND Q1-OVERALL SUPPORT
====================================================================================================
two-state Markov days per site (stationary P(1) = p, lag-1 corr phi = 0.3711); 100,000 replicates; seed 20261231;
site blocks: n split as evenly as possible over the sites; decision = raw one-sided 95% CP lower bound > alpha.

 alpha = 0.1, n = 287 (site blocks [72, 72, 72, 71]): refute iff k >= 38
   per-cell false refutation at p = alpha: Markov 0.1230 (MC SE 0.0010); independent-days exact 0.0458
   4 cells: union bound 0.4921 (MC SE 0.0042); if cells independent 0.4085  [independent-days union bound 0.1834]
   8 cells: union bound 0.9842 (MC SE 0.0083); if cells independent 0.6501  [independent-days union bound 0.3667]
   per-cell P(support, effective-n rule, support iff k <= 15) at p = alpha/2: Markov 0.6155 (MC SE 0.0015); all-8-cells support lies between 0.0206 (independent cells) and 0.6155 (identical cells)

 alpha = 0.05, n = 561 (site blocks [71, 70, 70, 70, 70, 70, 70, 70]): refute iff k >= 38
   per-cell false refutation at p = alpha: Markov 0.1101 (MC SE 0.0010); independent-days exact 0.0382
   4 cells: union bound 0.4406 (MC SE 0.0040); if cells independent 0.3730  [independent-days union bound 0.1526]
   8 cells: union bound 0.8811 (MC SE 0.0079); if cells independent 0.6068  [independent-days union bound 0.3052]
   per-cell P(support, effective-n rule, support iff k <= 15) at p = alpha/2: Markov 0.6374 (MC SE 0.0015); all-8-cells support lies between 0.0272 (independent cells) and 0.6374 (identical cells)
   (8 cells = 4 kappa x {SAC, MPC}; the alpha 0.05 secondary test is SAC only, 4 cells, shown with 8 for completeness)

====================================================================================================
3c. Q1 REFUTATION RULE OPTIONS (A raw CP; B effective-n CP; C = B + Bonferroni over the Q1 cells)
====================================================================================================
Markov days, phi = 0.3711, 100,000 replicates, seed 20261232; independent days: exact binomial.
C uses one-sided level 1 - 0.05/c with c = 4 (one inner-policy class) or 8 (4 kappa x SAC, MPC); Holm's first step
is the same test, so for 'any cell refuted' Holm = Bonferroni.

 alpha = 0.1, n = 287, DEFF = 2.154
   option        refute iff k >=   cell FR Markov (SE)  cell FR indep |  4 cells union/indep (Markov) |  8 cells union/indep (Markov) | P(ref|2a) Markov / indep | P(ref|3a) Markov / indep
   A raw               38        0.1203 (0.0010)      0.0458   |           0.4813/0.4012       |           0.9626/0.6414       |  0.9819 / 0.9989       |  1.0000 / 1.0000
   B eff-n             43        0.0392 (0.0006)      0.0050   |           0.1568/0.1478       |           0.3135/0.2737       |  0.9362 / 0.9882       |  1.0000 / 1.0000
   C eff-n /4          48        0.0106 (0.0003)      0.0003   |           0.0423/0.0417       |           0.0846/0.0816       |  0.8387 / 0.9305       |  0.9998 / 1.0000 (family designed for 4 cells)
   C eff-n /8          50        0.0061 (0.0002)      0.0001   |           0.0244/0.0242       |           0.0488/0.0478       |  0.7829 / 0.8794       |  0.9997 / 1.0000 (family designed for 8 cells)

 alpha = 0.05, n = 561, DEFF = 2.153
   option        refute iff k >=   cell FR Markov (SE)  cell FR indep |  4 cells union/indep (Markov) |  8 cells union/indep (Markov) | P(ref|2a) Markov / indep | P(ref|3a) Markov / indep
   A raw               38        0.1120 (0.0010)      0.0382   |           0.4480/0.3782       |           0.8960/0.6134       |  0.9704 / 0.9970       |  1.0000 / 1.0000
   B eff-n             43        0.0372 (0.0006)      0.0042   |           0.1490/0.1409       |           0.2980/0.2619       |  0.9083 / 0.9756       |  0.9999 / 1.0000
   C eff-n /4          48        0.0102 (0.0003)      0.0003   |           0.0407/0.0401       |           0.0814/0.0785       |  0.7917 / 0.8888       |  0.9992 / 1.0000 (family designed for 4 cells)
   C eff-n /8          50        0.0057 (0.0002)      0.0001   |           0.0229/0.0227       |           0.0458/0.0449       |  0.7294 / 0.8229       |  0.9986 / 1.0000 (family designed for 8 cells)

====================================================================================================
4. ACI PARAMETERS gamma AND alpha_1
====================================================================================================
Block identity (theory/P1_P2_sketch.md:105-106): sum_{d1..d2} err = n alpha + (alpha_{d1} - alpha_{d2+1})/gamma,
with alpha_t in [-gamma, 1+gamma] (Lemma 4.1). Hence, with alpha_{d1} KNOWN at the block start:
   block err rate <= alpha + (alpha_{d1} + gamma)/(n gamma)   [worst case alpha_{d1} = 1+gamma gives (1+2gamma)/(n gamma)]

(i) worst-case slack (1+2g)/(n g):
   gamma       n=60     n=76     n=95    n=100    n=150
   0.005      3.367    2.658    2.126    2.020    1.347
   0.010      1.700    1.342    1.074    1.020    0.680
   0.020      0.867    0.684    0.547    0.520    0.347
   0.050      0.367    0.289    0.232    0.220    0.147
   0.100      0.200    0.158    0.126    0.120    0.080
   0.200      0.117    0.092    0.074    0.070    0.047
   0.300      0.089    0.070    0.056    0.053    0.036

(ii) slack with alpha_{d1} reset to 0 at the block start: (0+g)/(n g) = 1/n  (independent of gamma):
   n=60: 0.0167  n=76: 0.0132  n=95: 0.0105  n=100: 0.0100  n=150: 0.0067

(iii) slack if alpha_{d1} = alpha (no reset, ACI at equilibrium): (alpha + g)/(n g):
   alpha=0.05: g=0.005: 0.145 0.116  g=0.01: 0.079 0.063  g=0.02: 0.046 0.037  g=0.05: 0.026 0.021  g=0.1: 0.020 0.016  g=0.2: 0.016 0.013  g=0.3: 0.015 0.012   (n=76 n=95)
   alpha=0.1: g=0.005: 0.276 0.221  g=0.01: 0.145 0.116  g=0.02: 0.079 0.063  g=0.05: 0.039 0.032  g=0.1: 0.026 0.021  g=0.2: 0.020 0.016  g=0.3: 0.018 0.014   (n=76 n=95)

Pooling across S sites (one ACI per site) gives rate <= alpha + S*slack_site*n_site/n_total = alpha + slack_site:
pooling does not tighten the deterministic bound.

(iv) volatility: one miss at equilibrium alpha_t = alpha lowers alpha_t by g(1-alpha); q = +inf (fallback all day)
    follows iff g(1-alpha) > alpha, i.e. g > alpha/(1-alpha). Days of q=+inf after one such miss = (g(1-alpha)-alpha)/(g alpha);
    days to return to alpha after one miss = (1-alpha)/alpha (independent of g). Warm-up after a reset to 0: 1/g days.
   alpha=0.05: no-inf threshold g <= 0.0526; recovery 19.0 days; g=0.005: inf-days 0.0, warm-up 200; g=0.01: inf-days 0.0, warm-up 100; g=0.02: inf-days 0.0, warm-up 50; g=0.05: inf-days 0.0, warm-up 20; g=0.1: inf-days 9.0, warm-up 10; g=0.2: inf-days 14.0, warm-up 5; g=0.3: inf-days 15.7, warm-up 3
   alpha=0.1: no-inf threshold g <= 0.1111; recovery 9.0 days; g=0.005: inf-days 0.0, warm-up 200; g=0.01: inf-days 0.0, warm-up 100; g=0.02: inf-days 0.0, warm-up 50; g=0.05: inf-days 0.0, warm-up 20; g=0.1: inf-days 0.0, warm-up 10; g=0.2: inf-days 4.0, warm-up 5; g=0.3: inf-days 5.7, warm-up 3

(v) Monte Carlo (SYNTHETIC scores, not data): 1,000 reps; 270 calibration-history days, 270 days run (development stand-in), then a 95-day block; scores Student-t(3); 'drift' = scale x (1 + 0.5 sin(2 pi t/365)) and x1.3 in the block.
   scen   alpha  gamma  mode     blk_err_mean  P(blk_err>alpha)  blk_err_p95  qinf_share_blk  max_viol_of_bound
   iid     0.05  0.005  continue       0.0507             0.549       0.0842          0.0000          -4.47e-02
   iid     0.05  0.005  reset0         0.0105             0.000       0.0316          0.0048          -1.84e-02
   iid     0.05  0.020  continue       0.0503             0.557       0.0737          0.0043          -7.89e-03
   iid     0.05  0.020  reset0         0.0277             0.014       0.0421          0.0210          -7.89e-03
   iid     0.05  0.050  continue       0.0497             0.593       0.0632          0.0706          -2.63e-03
   iid     0.05  0.050  reset0         0.0398             0.132       0.0526          0.0831          -7.89e-03
   iid     0.05  0.100  continue       0.0499             0.606       0.0632          0.1883          -7.89e-03
   iid     0.05  0.100  reset0         0.0454             0.369       0.0526          0.1955          -7.89e-03
   iid     0.05  0.300  continue       0.0487             0.538       0.0632          0.4763          -4.39e-03
   iid     0.05  0.300  reset0         0.0507             0.814       0.0526          0.4373          -7.89e-03
   iid     0.10  0.005  continue       0.1001             0.478       0.1474          0.0000          -1.21e-01
   iid     0.10  0.005  reset0         0.0208             0.000       0.0421          0.0015          -4.74e-02
   iid     0.10  0.020  continue       0.1000             0.479       0.1368          0.0001          -1.58e-02
   iid     0.10  0.020  reset0         0.0554             0.000       0.0737          0.0041          -1.58e-02
   iid     0.10  0.050  continue       0.1002             0.496       0.1263          0.0084          -5.26e-03
   iid     0.10  0.050  reset0         0.0794             0.006       0.0947          0.0171          -5.26e-03
   iid     0.10  0.100  continue       0.0999             0.503       0.1158          0.0542          -5.26e-03
   iid     0.10  0.100  reset0         0.0896             0.042       0.0947          0.0624          -5.26e-03
   iid     0.10  0.300  continue       0.1005             0.561       0.1053          0.2867          -8.77e-03
   iid     0.10  0.300  reset0         0.0971             0.247       0.1053          0.2716          -5.26e-03
   drift   0.05  0.005  continue       0.0299             0.126       0.0632          0.0000          -5.53e-02
   drift   0.05  0.005  reset0         0.0047             0.000       0.0211          0.0073          -2.89e-02
   drift   0.05  0.020  continue       0.0323             0.126       0.0526          0.0032          -1.84e-02
   drift   0.05  0.020  reset0         0.0165             0.000       0.0316          0.0198          -1.84e-02
   drift   0.05  0.050  continue       0.0392             0.202       0.0526          0.0494          -1.32e-02
   drift   0.05  0.050  reset0         0.0302             0.008       0.0421          0.0579          -7.89e-03
   drift   0.05  0.100  continue       0.0435             0.316       0.0526          0.1310          -7.89e-03
   drift   0.05  0.100  reset0         0.0391             0.076       0.0526          0.1382          -7.89e-03
   drift   0.05  0.300  continue       0.0462             0.364       0.0526          0.4155          -4.39e-03
   drift   0.05  0.300  reset0         0.0476             0.521       0.0526          0.3693          -7.89e-03
   drift   0.10  0.005  continue       0.0661             0.074       0.1053          0.0000          -1.42e-01
   drift   0.10  0.005  reset0         0.0099             0.000       0.0211          0.0023          -5.79e-02
   drift   0.10  0.020  continue       0.0705             0.049       0.0947          0.0001          -3.68e-02
   drift   0.10  0.020  reset0         0.0368             0.000       0.0532          0.0054          -3.68e-02
   drift   0.10  0.050  continue       0.0839             0.115       0.1053          0.0054          -1.58e-02
   drift   0.10  0.050  reset0         0.0657             0.000       0.0842          0.0160          -1.58e-02
   drift   0.10  0.100  continue       0.0919             0.194       0.1053          0.0368          -5.26e-03
   drift   0.10  0.100  reset0         0.0821             0.003       0.0947          0.0442          -5.26e-03
   drift   0.10  0.300  continue       0.0977             0.330       0.1053          0.2347          -8.77e-03
   drift   0.10  0.300  reset0         0.0949             0.088       0.1053          0.2194          -5.26e-03
   (max_viol_of_bound <= 0 in every row = the deterministic block bound held in every replicate.)

====================================================================================================
5. Q2: CERTIFIED FUEL BELOW LOAD-FOLLOWING (paired by site-day) - MEASURED calibration-day variances
====================================================================================================
Inputs per kappa (fuel_variance.csv pooled rows; d = 3, 6 averaged for LF mean and cv_d, max over d for lag-1).
cv_d = within-site SD of the daily paired difference / pooled LF mean. CERT-LF (certified LF vs LF) is the Q2 proxy for
both certified inner policies; CC-LF shown as the low alternative. DEFF = AR(1) exact over m days per site at phi =
max(0, measured lag-1). cv_seed (SAC) is still ASSUMED. One-sided a = 0.05/(2 x n_kappa) (Holm first step) and 0.05.

-- RECOMMENDED: p99.9 basis, 2 h battery (kappa_low 0.4) [robust_p999_2h]; kappa cells [1.2, 1.0, 0.8, 0.4]; Holm family 8, a = 0.00625 --
   primary n = 287.0 (m = 71.7/site)
   kappa  LF_L/day  contrast  cv_d   lag1   DEFF  | MDD %LF (L/day) MPC  | SAC S5 cv_seed .02/.05/.10   | SAC S10 cv_seed .02/.05/.10  | power(5% saving): MPC, SAC10@.05
    1.2     7.482  CERT-LF  0.133   0.371  2.154 |  3.86% (0.289 L) |  4.88/ 8.40/15.42%   |  4.40/ 6.54/11.24%  | 0.967, 0.522
    1.2     7.482  CC-LF    0.080   0.299  1.836 |  2.15% (0.161 L) |  3.68/ 7.77/15.09%   |  3.01/ 5.70/10.78%  | 1.000, 0.667
    1.0     7.042  CERT-LF  0.133   0.353  2.070 |  3.78% (0.266 L) |  4.82/ 8.37/15.40%   |  4.33/ 6.49/11.22%  | 0.973, 0.529
    1.0     7.042  CC-LF    0.088   0.277  1.753 |  2.30% (0.162 L) |  3.77/ 7.81/15.11%   |  3.12/ 5.76/10.81%  | 1.000, 0.656
    0.8     6.545  CERT-LF  0.134   0.342  2.016 |  3.74% (0.245 L) |  4.79/ 8.35/15.40%   |  4.30/ 6.47/11.20%  | 0.975, 0.533
    0.8     6.545  CC-LF    0.074   0.120  1.267 |  1.64% (0.108 L) |  3.41/ 7.65/15.02%   |  2.68/ 5.53/10.69%  | 1.000, 0.699
    0.4     4.695  CERT-LF  0.136   0.162  1.380 |  3.15% (0.148 L) |  4.34/ 8.10/15.26%   |  3.79/ 6.15/11.02%  | 0.998, 0.587
    0.4     4.695  CC-LF    0.103   0.161  1.377 |  2.39% (0.112 L) |  3.82/ 7.84/15.12%   |  3.19/ 5.79/10.83%  | 1.000, 0.649
   primary+secondary n = 561.1 (m = 70.1/site)
   kappa  LF_L/day  contrast  cv_d   lag1   DEFF  | MDD %LF (L/day) MPC  | SAC S5 cv_seed .02/.05/.10   | SAC S10 cv_seed .02/.05/.10  | power(5% saving): MPC, SAC10@.05
    1.2     7.482  CERT-LF  0.133   0.371  2.153 |  2.76% (0.206 L) |  4.06/ 7.96/15.19%   |  3.47/ 5.96/10.91%  | 1.000, 0.620
    1.2     7.482  CC-LF    0.080   0.299  1.835 |  1.53% (0.115 L) |  3.36/ 7.62/15.01%   |  2.61/ 5.50/10.67%  | 1.000, 0.705
    1.0     7.042  CERT-LF  0.133   0.353  2.069 |  2.70% (0.190 L) |  4.03/ 7.94/15.18%   |  3.43/ 5.93/10.90%  | 1.000, 0.625
    1.0     7.042  CC-LF    0.088   0.277  1.753 |  1.64% (0.116 L) |  3.41/ 7.65/15.02%   |  2.68/ 5.53/10.69%  | 1.000, 0.699
    0.8     6.545  CERT-LF  0.134   0.342  2.015 |  2.68% (0.175 L) |  4.01/ 7.93/15.17%   |  3.41/ 5.92/10.89%  | 1.000, 0.627
    0.8     6.545  CC-LF    0.074   0.120  1.267 |  1.17% (0.077 L) |  3.21/ 7.56/14.98%   |  2.42/ 5.41/10.63%  | 1.000, 0.722
    0.4     4.695  CERT-LF  0.136   0.162  1.380 |  2.25% (0.106 L) |  3.74/ 7.80/15.10%   |  3.09/ 5.74/10.80%  | 1.000, 0.660
    0.4     4.695  CC-LF    0.103   0.161  1.377 |  1.71% (0.080 L) |  3.44/ 7.66/15.03%   |  2.72/ 5.55/10.70%  | 1.000, 0.695

-- DRAFTED: max basis, 4 h battery (kappa_low default 0.5) [protocol_max]; kappa cells [1.2, 1.0, 0.8, 0.5]; Holm family 8, a = 0.00625 --
   primary n = 287.0 (m = 71.7/site)
   kappa  LF_L/day  contrast  cv_d   lag1   DEFF  | MDD %LF (L/day) MPC  | SAC S5 cv_seed .02/.05/.10   | SAC S10 cv_seed .02/.05/.10  | power(5% saving): MPC, SAC10@.05
    1.2     2.711  CERT-LF  0.602   0.039  1.080 | 12.34% (0.334 L) | 12.69/14.42/19.37%   | 12.52/13.42/16.24%  | 0.126, 0.105
    1.2     2.711  CC-LF    0.603   0.170  1.401 | 14.08% (0.382 L) | 14.39/15.94/20.52%   | 14.24/15.04/17.60%  | 0.095, 0.083
    1.0     2.588  CERT-LF  0.618   0.068  1.144 | 13.04% (0.337 L) | 13.38/15.03/19.83%   | 13.21/14.07/16.78%  | 0.112, 0.095
    1.0     2.588  CC-LF    0.598   0.174  1.415 | 14.02% (0.363 L) | 14.33/15.88/20.48%   | 14.17/14.98/17.55%  | 0.096, 0.083
    0.8     2.410  CERT-LF  0.679   0.046  1.095 | 14.01% (0.338 L) | 14.32/15.87/20.48%   | 14.17/14.97/17.54%  | 0.096, 0.083
    0.8     2.410  CC-LF    0.619   0.187  1.453 | 14.70% (0.354 L) | 15.00/16.49/20.95%   | 14.85/15.62/18.10%  | 0.087, 0.077
    0.5     1.938  CERT-LF  0.825  -0.030  1.000 | 16.27% (0.315 L) | 16.54/17.90/22.08%   | 16.41/17.11/19.40%  | 0.071, 0.064
    0.5     1.938  CC-LF    0.709   0.151  1.351 | 16.25% (0.315 L) | 16.52/17.88/22.07%   | 16.38/17.08/19.38%  | 0.071, 0.064
   primary+secondary n = 561.1 (m = 70.1/site)
   kappa  LF_L/day  contrast  cv_d   lag1   DEFF  | MDD %LF (L/day) MPC  | SAC S5 cv_seed .02/.05/.10   | SAC S10 cv_seed .02/.05/.10  | power(5% saving): MPC, SAC10@.05
    1.2     2.711  CERT-LF  0.602   0.039  1.080 |  8.82% (0.239 L) |  9.31/11.56/17.35%   |  9.07/10.28/13.76%  | 0.272, 0.191
    1.2     2.711  CC-LF    0.603   0.170  1.401 | 10.07% (0.273 L) | 10.50/12.53/18.01%   | 10.29/11.37/14.59%  | 0.201, 0.152
    1.0     2.588  CERT-LF  0.618   0.068  1.144 |  9.33% (0.241 L) |  9.79/11.95/17.61%   |  9.56/10.72/14.09%  | 0.240, 0.174
    1.0     2.588  CC-LF    0.598   0.174  1.415 | 10.02% (0.259 L) | 10.46/12.50/17.99%   | 10.24/11.33/14.56%  | 0.203, 0.153
    0.8     2.410  CERT-LF  0.679   0.046  1.095 | 10.02% (0.241 L) | 10.45/12.49/17.98%   | 10.24/11.32/14.56%  | 0.203, 0.153
    0.8     2.410  CC-LF    0.619   0.187  1.452 | 10.51% (0.253 L) | 10.93/12.89/18.26%   | 10.72/11.76/14.90%  | 0.182, 0.140
    0.5     1.938  CERT-LF  0.825  -0.030  1.000 | 11.64% (0.226 L) | 12.01/13.83/18.93%   | 11.83/12.78/15.71%  | 0.144, 0.117
    0.5     1.938  CC-LF    0.709   0.151  1.351 | 11.62% (0.225 L) | 12.00/13.81/18.92%   | 11.81/12.76/15.70%  | 0.144, 0.117

====================================================================================================
6. Q3: CERTIFICATE vs ROLLOUT SHIELD
====================================================================================================
Pilot AS-day counts on calibration days (4 primary sites, d = 3; inner policy never-on for ROLL, LF for CERT;
NOT the protocol arms, NOT SAC) - which kappa cells can show an AS difference at all:
   robust_p999_2h: kappa 1.2: CERT 1/846, ROLL_GENOFF 0/846; kappa 1.0: CERT 1/846, ROLL_GENOFF 0/846; kappa 0.8: CERT 1/846, ROLL_GENOFF 0/846; kappa 0.4: CERT 1/846, ROLL_GENOFF 294/846
   protocol_max: kappa 1.2: CERT 0/846, ROLL_GENOFF 0/846; kappa 1.0: CERT 0/846, ROLL_GENOFF 0/846; kappa 0.8: CERT 0/846, ROLL_GENOFF 0/846; kappa 0.5: CERT 0/846, ROLL_GENOFF 0/846

AS days: exact one-sided McNemar, a = 0.05/4 = 0.0125 (Bonferroni over kappa cells), power 0.8:
   MDD Delta primary n=287 p01=0.000: 0.032
   MDD Delta primary n=287 p01=0.005: 0.041
   MDD Delta primary n=287 p01=0.010: 0.048
   MDD Delta primary+secondary n=561 p01=0.000: 0.017
   MDD Delta primary+secondary n=561 p01=0.005: 0.025
   MDD Delta primary+secondary n=561 p01=0.010: 0.030

Fuel, margin M = 5% of LF fuel and M_min (power 0.8, true difference 0), one-sided a as above.
cv_d proxy = measured CERT-LF (no certificate-vs-rollout paired difference was measured in the pilot); DEFF from its
lag-1; cv_c (policy-by-shield SD, SAC) ASSUMED 0.005 / 0.02 / 0.08; S = 5 / 10. Primary n.
   -- RECOMMENDED: p99.9 basis, 2 h battery (kappa_low 0.4) --
   kappa 1.2 LF 7.482 L cv_d 0.133 DEFF 2.154: S5/0.005: Mmin  3.63% (0.271 L) P(M=5%) 0.978 | S5/0.02: Mmin  4.50% (0.337 L) P(M=5%) 0.881 | S5/0.08: Mmin 11.59% (0.867 L) P(M=5%) 0.181 | S10/0.005: Mmin  3.59% (0.269 L) P(M=5%) 0.980 | S10/0.02: Mmin  4.06% (0.304 L) P(M=5%) 0.940 | S10/0.08: Mmin  8.57% (0.641 L) P(M=5%) 0.329
   kappa 1.0 LF 7.042 L cv_d 0.133 DEFF 2.070: S5/0.005: Mmin  3.56% (0.250 L) P(M=5%) 0.982 | S5/0.02: Mmin  4.45% (0.313 L) P(M=5%) 0.890 | S5/0.08: Mmin 11.57% (0.815 L) P(M=5%) 0.182 | S10/0.005: Mmin  3.52% (0.248 L) P(M=5%) 0.984 | S10/0.02: Mmin  4.00% (0.281 L) P(M=5%) 0.947 | S10/0.08: Mmin  8.54% (0.602 L) P(M=5%) 0.331
   kappa 0.8 LF 6.545 L cv_d 0.134 DEFF 2.016: S5/0.005: Mmin  3.53% (0.231 L) P(M=5%) 0.983 | S5/0.02: Mmin  4.42% (0.289 L) P(M=5%) 0.893 | S5/0.08: Mmin 11.56% (0.757 L) P(M=5%) 0.182 | S10/0.005: Mmin  3.49% (0.229 L) P(M=5%) 0.985 | S10/0.02: Mmin  3.97% (0.260 L) P(M=5%) 0.950 | S10/0.08: Mmin  8.53% (0.558 L) P(M=5%) 0.332
   kappa 0.4 LF 4.695 L cv_d 0.136 DEFF 1.380: S5/0.005: Mmin  2.99% (0.140 L) P(M=5%) 0.998 | S5/0.02: Mmin  4.01% (0.188 L) P(M=5%) 0.946 | S5/0.08: Mmin 11.41% (0.536 L) P(M=5%) 0.187 | S10/0.005: Mmin  2.95% (0.138 L) P(M=5%) 0.999 | S10/0.02: Mmin  3.50% (0.164 L) P(M=5%) 0.985 | S10/0.08: Mmin  8.32% (0.391 L) P(M=5%) 0.349
   -- DRAFTED: max basis, 4 h battery (kappa_low default 0.5) --
   kappa 1.2 LF 2.711 L cv_d 0.602 DEFF 1.080: S5/0.005: Mmin 11.41% (0.309 L) P(M=5%) 0.187 | S5/0.02: Mmin 11.72% (0.318 L) P(M=5%) 0.177 | S5/0.08: Mmin 15.86% (0.430 L) P(M=5%) 0.102 | S10/0.005: Mmin 11.40% (0.309 L) P(M=5%) 0.187 | S10/0.02: Mmin 11.56% (0.313 L) P(M=5%) 0.182 | S10/0.08: Mmin 13.80% (0.374 L) P(M=5%) 0.130
   kappa 1.0 LF 2.588 L cv_d 0.618 DEFF 1.144: S5/0.005: Mmin 12.06% (0.312 L) P(M=5%) 0.168 | S5/0.02: Mmin 12.35% (0.320 L) P(M=5%) 0.160 | S5/0.08: Mmin 16.33% (0.423 L) P(M=5%) 0.097 | S10/0.005: Mmin 12.05% (0.312 L) P(M=5%) 0.168 | S10/0.02: Mmin 12.20% (0.316 L) P(M=5%) 0.164 | S10/0.08: Mmin 14.35% (0.371 L) P(M=5%) 0.122
   kappa 0.8 LF 2.410 L cv_d 0.679 DEFF 1.095: S5/0.005: Mmin 12.95% (0.312 L) P(M=5%) 0.147 | S5/0.02: Mmin 13.22% (0.319 L) P(M=5%) 0.141 | S5/0.08: Mmin 17.00% (0.410 L) P(M=5%) 0.091 | S10/0.005: Mmin 12.94% (0.312 L) P(M=5%) 0.147 | S10/0.02: Mmin 13.08% (0.315 L) P(M=5%) 0.144 | S10/0.08: Mmin 15.10% (0.364 L) P(M=5%) 0.111
   kappa 0.5 LF 1.938 L cv_d 0.825 DEFF 1.000: S5/0.005: Mmin 15.04% (0.291 L) P(M=5%) 0.112 | S5/0.02: Mmin 15.27% (0.296 L) P(M=5%) 0.109 | S5/0.08: Mmin 18.64% (0.361 L) P(M=5%) 0.079 | S10/0.005: Mmin 15.03% (0.291 L) P(M=5%) 0.112 | S10/0.02: Mmin 15.15% (0.294 L) P(M=5%) 0.111 | S10/0.08: Mmin 16.93% (0.328 L) P(M=5%) 0.092

====================================================================================================
7. SAC SEEDS: 5 vs 10 (recommended sizing, measured cv_d)
====================================================================================================
   Q2 bracket cv_d 0.133 DEFF 1.380 cv_seed 0.02: SE5 1.286% SE10 1.120% ratio 0.871; seed share at S=5 0.484
   Q2 bracket cv_d 0.133 DEFF 1.380 cv_seed 0.05: SE5 2.419% SE10 1.831% ratio 0.757; seed share at S=5 0.854
   Q2 bracket cv_d 0.133 DEFF 1.380 cv_seed 0.10: SE5 4.567% SE10 3.294% ratio 0.721; seed share at S=5 0.959
   Q2 bracket cv_d 0.136 DEFF 2.154 cv_seed 0.02: SE5 1.478% SE10 1.336% ratio 0.904; seed share at S=5 0.366
   Q2 bracket cv_d 0.136 DEFF 2.154 cv_seed 0.05: SE5 2.527% SE10 1.971% ratio 0.780; seed share at S=5 0.783
   Q2 bracket cv_d 0.136 DEFF 2.154 cv_seed 0.10: SE5 4.624% SE10 3.374% ratio 0.730; seed share at S=5 0.935

   compute (sac_timing.md, design B, tf4, N=5e5): 5 seeds 6.4 h, 10 seeds 12.8 h (feasibility.md re-projects the full budget to 25.2 h with 10 seeds)
```

Integration check of PROTOCOL.md at commit e09971a (2026-12-24, statistician): PASS. Every POWER.md v2 number in §4.5, §5.1-5.4, the Q1-Q3 rows and clause table (lines 107-123), Open decisions 2-4 and the budget lines (SAC 80 runs 17.1 h = 12.8 x 80/60) matches, and the decision rules match my intent. Two minor non-blocking notes: (1) line 18 still lists the pre-G1 fuel-variance re-estimate as pending, but §4.5 (line ~352) records it as done; (2) line 121 discloses the Q1 familywise false-refutation rate per inner-policy class over 4 κ cells. Q1 is decided per κ x {SAC, MPC} (8 cells), so the union bound across both classes is twice the stated value; state this or keep the per-class wording explicit.
