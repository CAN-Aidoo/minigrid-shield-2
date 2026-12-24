# POWER: sample size, decision rules and multiplicity for PROTOCOL.md sections 4-5 (minigrid-shield-2)

Signed: **statistician**, 2026-12-24 (P1, task T10). Planning document; nothing here is a result.
Code: `analysis/power.py` (numpy + scipy only). Run from the repo root: `python3 -I analysis/power.py` (57 s on this 2-vCPU
workspace; deterministic, Monte Carlo seed 20261224 / 20261225). The full output is pasted in the Appendix; every number in this file
is printed there. Labels: **MEASURED** = printed by the script from repo files; **BORROWED** = predecessor (synthetic plant) value used
as a planning assumption; **ASSUMED** = planning assumption with a stated range; **DERIVED** = algebra shown here.

Data boundary kept: held-out days were only COUNTED from `results/datacheck/site_summary.csv` first/last dates. No statistic of any
row >= 2024-09-01 was computed. Development-only inputs: `results/pilot/site_ranking.csv` (usable days), `peak_net_load.csv`.

Binding text (copied verbatim from `.lab/QUESTION.md`, "Approved question"): "it is refuted if the one-sided 95% Clopper-Pearson lower
bound on the held-out day-level avoidable-shortfall rate under the certificate exceeds α, if any held-out day whose realised errors stay
inside the issued bounds shows an avoidable shortfall, if neither certified inner policy's held-out fuel is below load-following's, or if
at κ < 1 the rollout shield reaches the certificate's avoidable-shortfall rate with less fuel than the certificate beyond a margin fixed
at G1; the 'only where' part is refuted if at κ ≥ 1 the certificate has fewer avoidable-shortfall days than the rollout shield at no more
fuel beyond the same margin."

## 0. Units, pairing, blocking
- **Unit of analysis: the site-day** (one local calendar day at one site, scored as a whole day). Every controller, shield, κ and d cell
  runs on the same site-days with the same re-issued forecasts (common random numbers). κ (0.8, 1.0, 1.2; `G0_novelty.md:63`) re-sizes
  the simulated generator only, so **every κ cell has the same n**.
- **Sites are fixed, not sampled.** With 4 primary sites, no claim is made about a population of sites; inference is conditional on
  these sites (stratified by site). Between-site heterogeneity is then not a variance component, and only within-site serial
  dependence enters (section 2.3). A site-block (cluster) bootstrap with 4 clusters is not usable and is not proposed.
- **SAC seeds** are the replication unit for anything learned; days are repeated measures crossed with seeds (each seed sees every
  day). No day is counted as an independent replicate of a learned-policy claim.
- d levels: pooled within κ (site-day outcome averaged over d) for the confirmatory tests, so families stay at 3 κ cells.

## 1. Held-out site-days available (MEASURED counts, ASSUMED usable share)
Held-out = local dates >= 2024-09-01 to each site's last date (inclusive).

| site | set | last date | held-out calendar days | dev usable share | projected usable held-out days |
|---|---|---|---|---|---|
| S06 | primary | 2024-12-05 | 96 | 0.911 | 87.4 |
| S08 | primary | 2024-12-05 | 96 | 0.778 | 74.7 |
| S12 | primary | 2024-12-04 | 95 | 0.718 | 68.2 |
| S15 | primary | 2024-12-04 | 95 | 0.764 | 72.6 |
| S09, S10, S07, S13 | secondary | 12-05, 12-05, 12-05, 12-04 | 96, 96, 96, 95 | 0.905, 0.718, 0.694, 0.705 | 86.9, 68.9, 66.6, 66.9 |
| S11 | secondary | **2024-06-30** | **0** | 0.655 | 0 |

- **Per κ cell: primary n = 382 calendar, about 303 usable (projected); primary+secondary n = 765 calendar, about 592 usable, from 8
  sites** (S11 ends before the held-out date; "up to 9 sites" in the brief is at most 8). Projection = held-out calendar days x the
  development usable share (ASSUMED transfer: completeness and the censoring rule may behave differently in Sep-Dec). Per-site block
  length m is about 76 usable days.

## 2. Q1: day-level avoidable-shortfall rate <= α (Clopper-Pearson three-way rule)
Rule (G0 charter condition 2): one-sided 95% CP; **supported** if the CP upper bound <= α, **refuted** if the CP lower bound > α,
otherwise **inconclusive** (the paper then does not claim "<= α"). Exact binomial operating characteristics (independent days):

### 2.1 Sample size
| | α = 0.05 | α = 0.10 |
|---|---|---|
| (a) n at which support is still possible with k = 0 / 1 / 2 / 3 / 5 / 10 failures | 59 / 93 / 124 / 153 / 208 / 336 | 29 / 46 / 61 / 76 / 103 / 167 |
| (b) n for P(refute) >= 0.8 / 0.9 at true rate 2α | 191 / 256 | 89 / 121 |
| (b) n for P(refute) >= 0.8 / 0.9 at true rate 3α | 59 / 85 | 29 / 37 |
| n for P(support) >= 0.8 at true rate α/4 / α/2 | 153 / 434 | 76 / 203 |
| at n = 303: support iff k <= / refute iff k >= | 8 / 23 | 21 / 40 |

### 2.2 Operating characteristic at the available n (independent days) - P(support) / P(inconclusive) / P(refute)
| n | true p = α/4 | α/2 | α | 2α | 3α |
|---|---|---|---|---|---|
| α = 0.05, n = 303 | 0.985/0.015/0 | 0.652/0.348/0 | 0.031/0.936/0.032 | 0/0.063/0.937 | 0/0/1 |
| α = 0.05, n = 592 | 1/0/0 | 0.928/0.072/0 | 0.037/0.927/0.035 | 0/0.002/0.998 | 0/0/1 |
| α = 0.10, n = 303 | 1/0/0 | 0.947/0.053/0 | 0.041/0.916/0.043 | 0/0.001/0.999 | 0/0/1 |
| α = 0.10, n = 592 | 1/0/0 | 0.999/0.001/0 | 0.037/0.914/0.049 | 0/0/1 | 0/0/1 |

(c) At p = α the rule is inconclusive 0.91-0.94 of the time by construction (the boundary cannot be resolved); at p = α/2 the
inconclusive probability is 0.348 (α 0.05, n 303), 0.072 (α 0.05, n 592), 0.053 (α 0.10, n 303). Full grid in the Appendix.

### 2.3 Day dependence
Shortfall days cluster in time (weather runs; SoC carried across days in continuous operation), so CP's independence assumption is
optimistic. Proposed handling, DERIVED: for corr(day i, day j at one site) = ρ + (1-ρ)φ^|i-j|, the exact design effect over an m-day
site block is DEFF = 1 + (m-1)ρ + (1-ρ)·2Σ_{k<m}(1-k/m)φ^k. With sites fixed, ρ = 0 and only φ (lag-1 autocorrelation of the daily
shortfall indicator) enters. ASSUMED range φ in [0, 0.5], planning value φ = 0.3. At m = 76: DEFF = 1.22 / 1.49 / **1.84** / 2.95
for φ = 0.1 / 0.2 / 0.3 / 0.5. (If sites were treated as sampled, ρ = 0.01 alone already gives 1.75; table in Appendix.)
Effective-n CP: apply the CP rule to (k/DEFF, n/DEFF). At φ = 0.3, n_eff = 164.5 (primary), 321.7 (primary+secondary).

Monte Carlo check (20,000 reps, 4 sites x 76 days, Markov-dependent days), size at the boundary p = α = 0.05:
- φ = 0.3: raw CP P(support) = 0.087 (nominal <= 0.05: **raw CP is anti-conservative under dependence**), adjusted 0.029.
- φ = 0.5: raw 0.143, adjusted 0.068 (the adjustment at φ = 0.3 does not cover φ = 0.5).

**Recommendation for PROTOCOL section 5.** (i) The refutation decision uses the raw 95% CP lower bound, exactly as approved (dependence
only makes refutation easier, the conservative direction for the claim). (ii) "Supported" (the "<= α" claim) requires the effective-n
CP upper bound <= α with DEFF = DEFF(m, 0, max(0.3, φ̂_dev)), where φ̂_dev is the pooled within-site lag-1 autocorrelation of the ACI
miss indicator err_δ on development days (computed before G2, rule fixed at G1). The raw CP is reported beside it. (iii) Per-site counts
k_s/n_s and a leave-one-site-out decision are reported; a decision that flips when one site is dropped is flagged.

### 2.4 Answerability per α (primary set, adjusted, φ = 0.3)
- **α = 0.10: answerable on the primary set.** Support iff raw k <= 18 of 303; refute iff k >= 44 (raw rule: 40). P(refute | 2α) = 0.972;
  P(support | α/4) = 0.991, | α/2) = 0.688.
- **α = 0.05: weak on the primary set.** Support iff raw k <= 6 of 303; P(refute | 2α) = **0.778** (< 0.8); P(support | α/4) = 0.847,
  | α/2) = 0.407. On primary+secondary (n = 592): P(refute | 2α) = 0.952, P(support | α/2) = 0.712, support iff k <= 17.
  Recommendation: α = 0.10 confirmatory on the primary set; α = 0.05 confirmatory only if the 8-site pool is adopted, otherwise
  reported with this power statement. (The theory sketch's simulated shortfall-day rate 0.003, `theory/P1_P2_sketch.md:122`, is a
  synthetic-plant value and is not used as a planning input; at p = 0.003 both α are supported with probability >= 0.998.)

### 2.5 Multiplicity for Q1
Support in every κ cell is an intersection-union claim: each cell at 95%, no correction. Refutation in any of 3 κ cells is a union:
at the boundary the per-cell false-refutation probability is 0.0322 (α 0.05, n 303) and 0.0431 (α 0.10, n 303), so familywise
<= 0.0965 and <= 0.1294 (union bound). The approved text fixes 95% per cell; PROTOCOL must disclose these familywise rates (they make
refutation easier, not support). The deterministic clause (any in-bound day with a shortfall) needs no correction.

## 3. ACI parameters γ and α₁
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
- Estimator per (κ, inner policy): mean over site-days of D = F_cert(inner) − F_LF (fuel-adjusted L/day as PROTOCOL defines it), also
  as % of mean LF fuel. SAC: site-day value averaged over seeds.
- Test: one-sided, H1: mean D < 0. **Decision interval: two-way bootstrap** (seeds resampled with replacement x circular moving-block
  bootstrap of days within each site, block 7 days, sites as strata), 10,000 resamples, seed recorded; one-sided p = (1 + #{D* >= 0})/
  (B + 1). Beside it: paired t on site-day differences (MPC; df = n − 1) and a t on per-seed means (SAC; df = S − 1). A disagreement is
  reported; the bootstrap decision stands.
- Multiplicity: **Holm** over 6 tests (2 inner policies x 3 κ cells), familywise 0.05. "Neither below LF" (the refutation) is evaluated
  per κ cell from these Holm decisions.
- Variance: **no fuel data exist yet for these sites; all SDs are BORROWED** from the predecessor synthetic plant
  (`/home/claude/minigrid-shield/analysis/design_calibration.json`, `analysis/out/q5_p3.csv`), as a share of LF fuel: paired
  shield-contrast day SD 0.032; R*C − forecast-free day SD 0.089-0.104; LF level SD 0.165; R*C − unshielded day SD up to 0.428 where
  the bound binds hardest. Seed SD cv_seed ASSUMED 0.02 / 0.05 / 0.10 (predecessor policy SD of the certified contrast reached
  0.075-0.198 at binding bounds). L/day scale ASSUMED: predecessor LF fuel 254.79 L/day x site peak net load / 100 kW, giving 15.33
  (S06), 28.97 (S08), 26.72 (S12), 12.36 (S15), weighted mean **20.55 L/day**. The real sites are heavily PV-curtailed (data_prep.md
  section 3), so true diesel use may be far lower; read the % columns first.
- **MDD** (power 0.8, one-sided, Holm first step a = 0.05/6, primary n = 303, φ_fuel = 0.3), % of LF fuel (L/day at 20.55):

| arm | cv_d 0.032 | cv_d 0.10 | cv_d 0.165 | cv_d 0.428 |
|---|---|---|---|---|
| CE-MPC (no seed term) | 0.81% | 2.52% (0.52 L) | 4.16% | 10.80% |
| SAC 5 seeds, cv_seed 0.05 | 7.28% | 7.66% (1.57 L) | 8.35% | 13.00% |
| SAC 10 seeds, cv_seed 0.05 | 5.18% | 5.70% (1.17 L) | 6.60% | 11.95% |
| SAC 10 seeds, cv_seed 0.10 | 10.26% | 10.54% (2.17 L) | 11.05% | 14.87% |

  Primary+secondary (n = 592) at the central row: MPC 1.80%, SAC 10 seeds 5.42%. Full tables (a = 0.05 / 0.025 / 0.0083; φ 0 / 0.3 /
  0.5; both pools) in the Appendix. SAC's MDD is set by seeds, not days (seed share of variance at S = 5: 0.57-0.997).
- **Re-estimate before G1 (planned, if the Renewvia plant exists in time):** run LF and LF + certificate (a G1-candidate bound) on
  development days of the 4 primary sites at each κ; record LF mean per site, SD and lag-1 autocorrelation of the daily paired
  difference; if a development SAC run exists, 3 seeds give a rough cv_seed. Replace the borrowed values and re-run this script before
  the protocol commit. If that is not possible before G1, the borrowed values stand and PROTOCOL says so.

## 5. Q3: certificate vs rollout shield (κ 0.8 < 1; κ 1.0, 1.2 >= 1)
Paired within inner policy (same SAC weights, same days): only the policy-by-shield interaction (cv_c) remains from seeds.
- **AS days:** per site-day, Y = share of seeds with an avoidable shortfall under each shield; contrast Y_roll − Y_cert with the same
  two-way bootstrap; exact one-sided McNemar per seed reported beside it. Power below is for one policy (exact conditional McNemar), a
  lower bound when seeds' AS days are not perfectly correlated. One-sided a = 0.05/3. MDD in AS-day rate (power 0.8), primary n = 303:
  **0.026** if the certificate never fails where the rollout shield does not (p01 = 0), 0.038 (p01 0.005), 0.044 (p01 0.01);
  n = 592: 0.014 / 0.023 / 0.028. With p01 = 0 at least 6 discordant days are needed.
- **Fuel margin M** (author fixes at G1, as % of mean LF fuel in that κ cell). Smallest M establishable with power 0.8 when the true
  difference is 0 (one-sided 0.05/3), primary n = 303, φ 0.3, cv_d 0.10: S = 10: **2.36% / 2.98% / 7.86%** for cv_c = 0.005 / 0.02 /
  0.08; S = 5: 2.41% / 3.52% / 10.87%. Power at M = 1 / 2 / 5 / 10% (S 10, cv_c 0.02, cv_d 0.10): 0.129 / 0.446 / 0.998 / 1.000.
  Suggested M = 5% of LF fuel: power >= 0.856 in every cv_c <= 0.02 row, 0.36-0.44 if cv_c = 0.08 (S = 10).
- **Decision table** (one-sided bounds at 1 − 0.05/3; "AS better" = cert has fewer AS days, McNemar/bootstrap significant):

| cell | outcome | condition |
|---|---|---|
| κ = 0.8 | **supported** (certificate beats rollout) | AS better AND UB(F_cert − F_roll) < M |
| κ = 0.8 | **refuted** | rollout's observed AS count <= certificate's AND UB(F_roll − F_cert) < −M |
| κ = 0.8 | inconclusive / trade-off | anything else (incl. AS better but fuel cost >= M; reported as a price) |
| κ = 1.0, 1.2 | **"only where" refuted** | AS better AND UB(F_cert − F_roll) < M |
| κ = 1.0, 1.2 | "only where" stands | otherwise; reported as "no advantage detected" with the MDD, never as equivalence |

  "Reaches the certificate's rate" is read on observed counts (a statistical-equivalence requirement would make the clause almost
  unrefutable); this is the lenient direction for refutation. The author confirms or edits this reading at G1.
- **Multiplicity: Bonferroni over the 3 κ cells** (one-sided 0.05/3 bounds) for SAC, the primary inner policy. Decisions are
  interval-with-margin based, and Holm has no compatible intervals. The AS and fuel conditions inside one decision are an intersection
  (no further correction). CE-MPC Q3 contrasts: secondary, 95%. κ cells share days, so Bonferroni is conservative.

## 6. SAC seeds: 5 vs 10
SE(10)/SE(5): Q2 (SAC vs LF, seeds do not cancel) 0.708-0.846; Q3 (paired within seed) 0.709-0.872. Compute (sac_timing.md, design
B, train_freq 4, N = 5e5): 6.4 h vs 12.8 h training; with CE-MPC (15.5 h): **21.9 h vs 28.3 h** (+/- 50%). **Recommendation: 10
seeds.** It cuts the Q2 SAC MDD from 7.66% to 5.70% of LF (central row) for 6.4 h; Q2 is otherwise seed-limited and no number of
days fixes that. If the budget is cut, follow the charter order (d levels 3 → 2 first, then seeds 10 → 5) and accept the 5-seed rows.

## 7. Risks
Borrowed variances from a synthetic 100 kW plant; L/day scale by linear scaling; projected usable share; φ unknown before data; the CP
adjustment at φ = 0.3 under-covers if φ = 0.5 (MC above); only 4 primary sites (no site-level generalisation); seed variance can
dominate Q2; AS events may be too rare at κ >= 1 for any McNemar power (then "no advantage detected", with MDD). No optional stopping:
if precision falls short, the result is reported as inconclusive, not re-run with more days or seeds.

Sign-off for PROTOCOL sections 4-5: statistician, 2026-12-24, conditional on the author's G1 choices of α set, pool (primary vs
8-site), M, γ, and on the pre-G1 variance re-estimate or its documented absence.

## Appendix: full output of `python3 -I analysis/power.py`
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

Primary (4 sites): calendar 382, projected usable 302.9
Primary+secondary (8 sites with any held-out day of 9): calendar 765, projected usable 592.3
Per kappa cell: every kappa (and d) cell is evaluated on the SAME site-days, so n per cell = the totals above.
projected usable = held-out calendar days x development usable share (ASSUMED transfer; no held-out row read).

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
    303     1.000/0.000/0.000     1.000/0.000/0.000     0.985/0.015/0.000     0.652/0.348/0.000     0.031/0.936/0.032     0.000/0.063/0.937     0.000/0.000/1.000  
    382     1.000/0.000/0.000     1.000/0.000/0.000     0.996/0.004/0.000     0.749/0.251/0.000     0.030/0.923/0.047     0.000/0.019/0.981     0.000/0.000/1.000  
    592     1.000/0.000/0.000     1.000/0.000/0.000     1.000/0.000/0.000     0.928/0.072/0.000     0.037/0.927/0.035     0.000/0.002/0.998     0.000/0.000/1.000  
    765     1.000/0.000/0.000     1.000/0.000/0.000     1.000/0.000/0.000     0.980/0.020/0.000     0.048/0.903/0.049     0.000/0.000/1.000     0.000/0.000/1.000  
    false refutation at the boundary p = a, n = 303: per kappa cell 0.0322; across 3 kappa cells <= 0.0965 (union bound), 0.0934 if cells were independent
    false refutation at the boundary p = a, n = 592: per kappa cell 0.0354; across 3 kappa cells <= 0.1062 (union bound), 0.1024 if cells were independent
    k thresholds:  n: k_support_max / k_refute_min
    60: 0/7; 100: 1/10; 150: 2/13; 200: 4/16; 300: 8/22; 303: 8/23; 382: 11/27; 592: 20/40; 765: 28/49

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
    303     1.000/0.000/0.000     1.000/0.000/0.000     1.000/0.000/0.000     0.947/0.053/0.000     0.041/0.916/0.043     0.000/0.001/0.999     0.000/0.000/1.000  
    382     1.000/0.000/0.000     1.000/0.000/0.000     1.000/0.000/0.000     0.982/0.018/0.000     0.045/0.912/0.043     0.000/0.000/1.000     0.000/0.000/1.000  
    592     1.000/0.000/0.000     1.000/0.000/0.000     1.000/0.000/0.000     0.999/0.001/0.000     0.037/0.914/0.049     0.000/0.000/1.000     0.000/0.000/1.000  
    765     1.000/0.000/0.000     1.000/0.000/0.000     1.000/0.000/0.000     1.000/0.000/0.000     0.043/0.909/0.048     0.000/0.000/1.000     0.000/0.000/1.000  
    false refutation at the boundary p = a, n = 303: per kappa cell 0.0431; across 3 kappa cells <= 0.1294 (union bound), 0.1239 if cells were independent
    false refutation at the boundary p = a, n = 592: per kappa cell 0.0490; across 3 kappa cells <= 0.1469 (union bound), 0.1398 if cells were independent
    k thresholds:  n: k_support_max / k_refute_min
    60: 1/11; 100: 4/16; 150: 8/22; 200: 12/28; 300: 21/40; 303: 21/40; 382: 28/49; 592: 46/72; 765: 62/91

====================================================================================================
3. DAY DEPENDENCE: DESIGN EFFECT AND EFFECTIVE n (Q1)
====================================================================================================
per-site block length m: projected 75.7 days, calendar 95.5 days (primary mean)
DEFF(m, rho, phi) = 1 + (m-1) rho + (1-rho) 2 sum_k (1-k/m) phi^k; rho = between-day ICC within site,
phi = lag-1 autocorrelation of the daily shortfall indicator (AR(1)-type).

   rho \ phi       0.00    0.10    0.20    0.30    0.50
      0.000        1.00    1.22    1.49    1.84    2.95
      0.005        1.37    1.59    1.86    2.21    3.31
      0.010        1.75    1.96    2.23    2.58    3.67
      0.020        2.49    2.71    2.98    3.32    4.40
      0.050        4.74    4.94    5.20    5.54    6.59

Effective n = n / DEFF (sites fixed -> rho = 0; serial phi only), primary projected / primary+secondary projected:
   phi=0.0: DEFF 1.000  n_eff primary  302.9  primary+secondary  592.3
   phi=0.1: DEFF 1.219  n_eff primary  248.5  primary+secondary  485.9
   phi=0.2: DEFF 1.492  n_eff primary  203.1  primary+secondary  397.0
   phi=0.3: DEFF 1.841  n_eff primary  164.5  primary+secondary  321.7
   phi=0.5: DEFF 2.947  n_eff primary  102.8  primary+secondary  201.0

Answerability at the recommended planning DEFF (rho = 0, phi = 0.3), effective-n CP on (k/DEFF, n/DEFF):
   primary projected            n=303 alpha=0.05: n_eff= 164.6; support iff raw k <= 6; refute iff raw k >= 25; P(refute|2a)=0.778 P(refute|3a)=0.996 P(support|p=0.003, a/4, a/2)=0.998/0.847/0.407 (eff. scale)
   primary projected            n=303 alpha=0.1: n_eff= 164.6; support iff raw k <= 18; refute iff raw k >= 44; P(refute|2a)=0.972 P(refute|3a)=1.000 P(support|p=0.003, a/4, a/2)=1.000/0.991/0.688 (eff. scale)
   primary+secondary projected  n=592 alpha=0.05: n_eff= 321.6; support iff raw k <= 17; refute iff raw k >= 43; P(refute|2a)=0.952 P(refute|3a)=1.000 P(support|p=0.003, a/4, a/2)=1.000/0.992/0.712 (eff. scale)
   primary+secondary projected  n=592 alpha=0.1: n_eff= 321.6; support iff raw k <= 42; refute iff raw k >= 77; P(refute|2a)=1.000 P(refute|3a)=1.000 P(support|p=0.003, a/4, a/2)=1.000/1.000/0.965 (eff. scale)

Monte Carlo (20,000 reps; 4 sites x 76 days, two-state Markov days with lag-1 corr phi):
   size of the rule at the boundary p = alpha, raw CP vs effective-n CP with DEFF(76, 0, 0.3)
   alpha=0.05 phi=0.0 p=0.050: raw P(sup)=0.0319 P(ref)=0.0341 | adj P(sup)=0.0060 P(ref)=0.0063
   alpha=0.05 phi=0.0 p=0.025: raw P(sup)=0.6482 P(ref)=0.0000 | adj P(sup)=0.3651 P(ref)=0.0000
   alpha=0.05 phi=0.0 p=0.100: raw P(sup)=0.0000 P(ref)=0.9395 | adj P(sup)=0.0000 P(ref)=0.8260
   alpha=0.05 phi=0.3 p=0.050: raw P(sup)=0.0872 P(ref)=0.0873 | adj P(sup)=0.0291 P(ref)=0.0347
   alpha=0.05 phi=0.3 p=0.025: raw P(sup)=0.6350 P(ref)=0.0015 | adj P(sup)=0.4220 P(ref)=0.0003
   alpha=0.05 phi=0.3 p=0.100: raw P(sup)=0.0001 P(ref)=0.8691 | adj P(sup)=0.0000 P(ref)=0.7476
   alpha=0.05 phi=0.5 p=0.050: raw P(sup)=0.1429 P(ref)=0.1328 | adj P(sup)=0.0682 P(ref)=0.0703
   alpha=0.05 phi=0.5 p=0.025: raw P(sup)=0.6274 P(ref)=0.0063 | adj P(sup)=0.4655 P(ref)=0.0022
   alpha=0.05 phi=0.5 p=0.100: raw P(sup)=0.0016 P(ref)=0.8048 | adj P(sup)=0.0003 P(ref)=0.6851
   alpha=0.1 phi=0.0 p=0.100: raw P(sup)=0.0404 P(ref)=0.0430 | adj P(sup)=0.0083 P(ref)=0.0074
   alpha=0.1 phi=0.0 p=0.050: raw P(sup)=0.9439 P(ref)=0.0000 | adj P(sup)=0.8093 P(ref)=0.0000
   alpha=0.1 phi=0.0 p=0.200: raw P(sup)=0.0000 P(ref)=0.9997 | adj P(sup)=0.0000 P(ref)=0.9954
   alpha=0.1 phi=0.3 p=0.100: raw P(sup)=0.0962 P(ref)=0.1033 | adj P(sup)=0.0372 P(ref)=0.0389
   alpha=0.1 phi=0.3 p=0.050: raw P(sup)=0.8808 P(ref)=0.0002 | adj P(sup)=0.7499 P(ref)=0.0000
   alpha=0.1 phi=0.3 p=0.200: raw P(sup)=0.0000 P(ref)=0.9903 | adj P(sup)=0.0000 P(ref)=0.9718
   alpha=0.1 phi=0.5 p=0.100: raw P(sup)=0.1625 P(ref)=0.1544 | adj P(sup)=0.0836 P(ref)=0.0804
   alpha=0.1 phi=0.5 p=0.050: raw P(sup)=0.8372 P(ref)=0.0014 | adj P(sup)=0.7206 P(ref)=0.0004
   alpha=0.1 phi=0.5 p=0.200: raw P(sup)=0.0001 P(ref)=0.9694 | adj P(sup)=0.0000 P(ref)=0.9331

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
5. Q2: CERTIFIED FUEL BELOW LOAD-FOLLOWING (paired by site-day)
====================================================================================================
BORROWED (predecessor synthetic plant, 100 kW nominal peak net load; NOT Renewvia data):
   LF kappa1.2 daily fuel mean 254.79 L/day, SD 42.02 -> cv_level 0.1649
   LF kappa1.0 daily fuel mean 240.63, SD 40.22 -> cv 0.1671
   paired shield-contrast day SD proxy 8.07 L -> cv 0.0317
   q5_p3 kappa 1.2 eps 0.0 d 2 a_RstarC_minus_unshielded: day SD 7.57 L (0.0312 of LF 242.5); policy SD 0.31 L (0.0013)
   q5_p3 kappa 1.2 eps 0.0 d 2 b_RstarC_minus_ff: day SD 22.69 L (0.0936 of LF 242.5); policy SD 85.13 L (0.3511)
   q5_p3 kappa 1.2 eps 0.0 d 6 a_RstarC_minus_unshielded: day SD 7.32 L (0.0293 of LF 250.3); policy SD 0.73 L (0.0029)
   q5_p3 kappa 1.2 eps 0.0 d 6 b_RstarC_minus_ff: day SD 25.95 L (0.1037 of LF 250.3); policy SD 72.48 L (0.2895)
   q5_p3 kappa 1.2 eps 13.0 d 2 a_RstarC_minus_unshielded: day SD 8.78 L (0.0362 of LF 242.6); policy SD 0.85 L (0.0035)
   q5_p3 kappa 1.2 eps 13.0 d 2 b_RstarC_minus_ff: day SD 21.63 L (0.0892 of LF 242.6); policy SD 122.81 L (0.5063)
   q5_p3 kappa 1.2 eps 13.0 d 6 a_RstarC_minus_unshielded: day SD 7.43 L (0.0296 of LF 250.9); policy SD 0.83 L (0.0033)
   q5_p3 kappa 1.2 eps 13.0 d 6 b_RstarC_minus_ff: day SD 23.18 L (0.0924 of LF 250.9); policy SD 97.18 L (0.3874)
   q5_p3 kappa 1.2 eps 53.0 d 2 a_RstarC_minus_unshielded: day SD 37.65 L (0.1612 of LF 233.5); policy SD 21.37 L (0.0915)
   q5_p3 kappa 1.2 eps 53.0 d 2 b_RstarC_minus_ff: day SD 37.20 L (0.1593 of LF 233.5); policy SD 138.03 L (0.5912)
   q5_p3 kappa 1.2 eps 53.0 d 6 a_RstarC_minus_unshielded: day SD 37.95 L (0.1576 of LF 240.9); policy SD 18.12 L (0.0752)
   q5_p3 kappa 1.2 eps 53.0 d 6 b_RstarC_minus_ff: day SD 41.29 L (0.1714 of LF 240.9); policy SD 73.64 L (0.3057)
   q5_p3 kappa 1.2 eps 92.0 d 2 a_RstarC_minus_unshielded: day SD 95.62 L (0.4283 of LF 223.3); policy SD 44.14 L (0.1977)
   q5_p3 kappa 1.2 eps 92.0 d 2 b_RstarC_minus_ff: day SD 94.20 L (0.4219 of LF 223.3); policy SD 110.16 L (0.4934)
   q5_p3 kappa 1.2 eps 92.0 d 6 a_RstarC_minus_unshielded: day SD 91.93 L (0.3980 of LF 231.0); policy SD 18.49 L (0.0801)
   q5_p3 kappa 1.2 eps 92.0 d 6 b_RstarC_minus_ff: day SD 95.73 L (0.4145 of LF 231.0); policy SD 40.59 L (0.1757)
   day-SD of the paired difference, as a share of LF fuel, used below: cv_d in [0.032, 0.1, 0.165, 0.428]
   (low = shield-contrast proxy; mid ~ R*C - ff day SD 0.094-0.104; high = LF level SD (unpaired-ish);
    extreme = largest predecessor day SD of (R*-certified RL - unshielded RL), where the certificate binds hardest)
   ASSUMED L/day scale: LF fuel_site = predecessor LF mean x (site peak net load / 100 kW):
   S06 15.33, S08 28.97, S12 26.72, S15 12.36; held-out-weighted primary mean 20.55 L/day

   MDD (one-sided, power 0.8) = (z_{1-a} + z_0.8) * LF * sqrt(DEFF cv_d^2 / n + cv_seed^2 / S)
   a = 0.05 (single), 0.025 (Holm, 2 policies), 0.05/6 (Holm first step, 2 policies x 3 kappa)

   primary: n = 302.9 projected site-days (m = 75.7 per site)
   arm            S   cv_seed  phi               cv_d=0.032              cv_d=0.1            cv_d=0.165            cv_d=0.428
   MPC (no seed)   1     0.00   0.0     0.46/ 0.52/ 0.59%   1.43/ 1.61/ 1.86%   2.36/ 2.66/ 3.07%   6.11/ 6.89/ 7.96%
   MPC (no seed)   1     0.00   0.3     0.62/ 0.70/ 0.81%   1.94/ 2.18/ 2.52%   3.20/ 3.60/ 4.16%   8.30/ 9.35/10.80%
   MPC (no seed)   1     0.00   0.5     0.78/ 0.88/ 1.02%   2.45/ 2.76/ 3.19%   4.05/ 4.56/ 5.27%  10.50/11.83/13.66%
   SAC             5     0.02   0.0     2.27/ 2.56/ 2.95%   2.64/ 2.98/ 3.44%   3.24/ 3.65/ 4.22%   6.51/ 7.33/ 8.47%
   SAC             5     0.02   0.3     2.31/ 2.60/ 3.00%   2.95/ 3.32/ 3.84%   3.90/ 4.39/ 5.07%   8.59/ 9.68/11.18%
   SAC             5     0.02   0.5     2.36/ 2.66/ 3.07%   3.31/ 3.73/ 4.31%   4.62/ 5.20/ 6.01%  10.73/12.09/13.96%
   SAC             5     0.05   0.0     5.58/ 6.29/ 7.26%   5.74/ 6.47/ 7.47%   6.04/ 6.80/ 7.86%   8.26/ 9.31/10.75%
   SAC             5     0.05   0.3     5.59/ 6.30/ 7.28%   5.89/ 6.63/ 7.66%   6.41/ 7.23/ 8.35%   9.99/11.25/13.00%
   SAC             5     0.05   0.5     5.62/ 6.33/ 7.31%   6.08/ 6.85/ 7.91%   6.88/ 7.75/ 8.95%  11.88/13.38/15.46%
   SAC             5     0.10   0.0    11.13/12.54/14.48%  11.21/12.63/14.59%  11.37/12.81/14.79%  12.69/14.30/16.51%
   SAC             5     0.10   0.3    11.14/12.55/14.49%  11.29/12.72/14.69%  11.57/13.04/15.06%  13.87/15.63/18.05%
   SAC             5     0.10   0.5    11.15/12.56/14.51%  11.39/12.83/14.82%  11.83/13.33/15.40%  15.29/17.23/19.90%
   SAC            10     0.02   0.0     1.64/ 1.85/ 2.13%   2.12/ 2.39/ 2.76%   2.83/ 3.19/ 3.69%   6.31/ 7.11/ 8.22%
   SAC            10     0.02   0.3     1.69/ 1.90/ 2.20%   2.50/ 2.81/ 3.25%   3.56/ 4.02/ 4.64%   8.44/ 9.51/10.99%
   SAC            10     0.02   0.5     1.76/ 1.98/ 2.29%   2.91/ 3.28/ 3.79%   4.34/ 4.89/ 5.65%  10.61/11.96/13.81%
   SAC            10     0.05   0.0     3.96/ 4.46/ 5.15%   4.18/ 4.71/ 5.44%   4.58/ 5.16/ 5.97%   7.27/ 8.19/ 9.46%
   SAC            10     0.05   0.3     3.98/ 4.48/ 5.18%   4.38/ 4.94/ 5.70%   5.07/ 5.71/ 6.60%   9.18/10.34/11.95%
   SAC            10     0.05   0.5     4.01/ 4.52/ 5.22%   4.63/ 5.22/ 6.03%   5.64/ 6.36/ 7.34%  11.21/12.63/14.59%
   SAC            10     0.10   0.0     7.88/ 8.87/10.25%   7.99/ 9.00/10.40%   8.21/ 9.25/10.68%   9.96/11.22/12.96%
   SAC            10     0.10   0.3     7.89/ 8.89/10.26%   8.10/ 9.12/10.54%   8.49/ 9.56/11.05%  11.43/12.88/14.87%
   SAC            10     0.10   0.5     7.90/ 8.90/10.28%   8.24/ 9.28/10.72%   8.84/ 9.96/11.51%  13.12/14.78/17.07%
   (entries: MDD as % of LF fuel at a = 0.05 / 0.025 / 0.0083; multiply by the L/day scale for litres)
   central (cv_d 0.10, phi 0.3, cv_seed 0.0, a 0.05/6) MPC: MDD 2.52% of LF = 0.52 L/day at the ASSUMED 20.55 L/day scale
   central (cv_d 0.10, phi 0.3, cv_seed 0.05, a 0.05/6) SAC 5 seeds: MDD 7.66% of LF = 1.57 L/day at the ASSUMED 20.55 L/day scale
   central (cv_d 0.10, phi 0.3, cv_seed 0.05, a 0.05/6) SAC 10 seeds: MDD 5.70% of LF = 1.17 L/day at the ASSUMED 20.55 L/day scale
   central (cv_d 0.10, phi 0.3, cv_seed 0.1, a 0.05/6) SAC 5 seeds: MDD 14.69% of LF = 3.02 L/day at the ASSUMED 20.55 L/day scale
   central (cv_d 0.10, phi 0.3, cv_seed 0.1, a 0.05/6) SAC 10 seeds: MDD 10.54% of LF = 2.17 L/day at the ASSUMED 20.55 L/day scale

   primary+secondary: n = 592.3 projected site-days (m = 74.0 per site)
   arm            S   cv_seed  phi               cv_d=0.032              cv_d=0.1            cv_d=0.165            cv_d=0.428
   MPC (no seed)   1     0.00   0.0     0.33/ 0.37/ 0.43%   1.02/ 1.15/ 1.33%   1.69/ 1.90/ 2.19%   4.37/ 4.93/ 5.69%
   MPC (no seed)   1     0.00   0.3     0.44/ 0.50/ 0.58%   1.39/ 1.56/ 1.80%   2.29/ 2.58/ 2.98%   5.93/ 6.68/ 7.72%
   MPC (no seed)   1     0.00   0.5     0.56/ 0.63/ 0.73%   1.75/ 1.98/ 2.28%   2.89/ 3.26/ 3.77%   7.51/ 8.46/ 9.77%
   SAC             5     0.02   0.0     2.25/ 2.53/ 2.93%   2.45/ 2.76/ 3.18%   2.79/ 3.14/ 3.63%   4.91/ 5.53/ 6.38%
   SAC             5     0.02   0.3     2.27/ 2.56/ 2.95%   2.62/ 2.95/ 3.41%   3.19/ 3.59/ 4.15%   6.34/ 7.14/ 8.24%
   SAC             5     0.02   0.5     2.29/ 2.58/ 2.98%   2.83/ 3.19/ 3.69%   3.65/ 4.11/ 4.75%   7.83/ 8.82/10.19%
   SAC             5     0.05   0.0     5.57/ 6.28/ 7.25%   5.65/ 6.37/ 7.36%   5.81/ 6.55/ 7.56%   7.07/ 7.97/ 9.20%
   SAC             5     0.05   0.3     5.58/ 6.28/ 7.26%   5.73/ 6.46/ 7.46%   6.01/ 6.77/ 7.82%   8.13/ 9.16/10.58%
   SAC             5     0.05   0.5     5.59/ 6.30/ 7.27%   5.83/ 6.57/ 7.59%   6.27/ 7.06/ 8.16%   9.34/10.52/12.15%
   SAC             5     0.10   0.0    11.12/12.53/14.48%  11.17/12.58/14.53%  11.25/12.67/14.64%  11.95/13.46/15.55%
   SAC             5     0.10   0.3    11.13/12.54/14.48%  11.21/12.63/14.58%  11.35/12.79/14.77%  12.60/14.20/16.40%
   SAC             5     0.10   0.5    11.13/12.55/14.49%  11.26/12.68/14.65%  11.49/12.95/14.95%  13.42/15.12/17.46%
   SAC            10     0.02   0.0     1.61/ 1.81/ 2.09%   1.88/ 2.11/ 2.44%   2.31/ 2.60/ 3.00%   4.65/ 5.24/ 6.05%
   SAC            10     0.02   0.3     1.63/ 1.84/ 2.13%   2.10/ 2.36/ 2.73%   2.78/ 3.13/ 3.61%   6.14/ 6.92/ 7.99%
   SAC            10     0.02   0.5     1.67/ 1.88/ 2.17%   2.36/ 2.65/ 3.07%   3.29/ 3.71/ 4.29%   7.67/ 8.64/ 9.98%
   SAC            10     0.05   0.0     3.95/ 4.44/ 5.13%   4.06/ 4.58/ 5.29%   4.28/ 4.82/ 5.57%   5.88/ 6.63/ 7.65%
   SAC            10     0.05   0.3     3.96/ 4.46/ 5.15%   4.17/ 4.70/ 5.42%   4.55/ 5.12/ 5.92%   7.12/ 8.02/ 9.26%
   SAC            10     0.05   0.5     3.97/ 4.47/ 5.17%   4.30/ 4.85/ 5.60%   4.88/ 5.50/ 6.35%   8.47/ 9.55/11.03%
   SAC            10     0.10   0.0     7.87/ 8.87/10.24%   7.93/ 8.93/10.32%   8.04/ 9.06/10.46%   9.00/10.14/11.71%
   SAC            10     0.10   0.3     7.88/ 8.87/10.25%   7.98/ 9.00/10.39%   8.19/ 9.23/10.66%   9.85/11.10/12.82%
   SAC            10     0.10   0.5     7.88/ 8.88/10.26%   8.06/ 9.08/10.48%   8.38/ 9.44/10.90%  10.87/12.25/14.14%
   (entries: MDD as % of LF fuel at a = 0.05 / 0.025 / 0.0083; multiply by the L/day scale for litres)
   central (cv_d 0.10, phi 0.3, cv_seed 0.0, a 0.05/6) MPC: MDD 1.80% of LF = 0.37 L/day at the ASSUMED 20.55 L/day scale
   central (cv_d 0.10, phi 0.3, cv_seed 0.05, a 0.05/6) SAC 5 seeds: MDD 7.46% of LF = 1.53 L/day at the ASSUMED 20.55 L/day scale
   central (cv_d 0.10, phi 0.3, cv_seed 0.05, a 0.05/6) SAC 10 seeds: MDD 5.42% of LF = 1.11 L/day at the ASSUMED 20.55 L/day scale
   central (cv_d 0.10, phi 0.3, cv_seed 0.1, a 0.05/6) SAC 5 seeds: MDD 14.58% of LF = 3.00 L/day at the ASSUMED 20.55 L/day scale
   central (cv_d 0.10, phi 0.3, cv_seed 0.1, a 0.05/6) SAC 10 seeds: MDD 10.39% of LF = 2.13 L/day at the ASSUMED 20.55 L/day scale

====================================================================================================
6. Q3: CERTIFICATE vs ROLLOUT SHIELD (kappa 0.8 < 1; kappa 1.0, 1.2 >= 1)
====================================================================================================
Avoidable-shortfall (AS) days: exact one-sided McNemar on site-day pairs (cert vs rollout, same inner policy).
Power, a = 0.05/3 (Bonferroni over 3 kappa cells), p01 = P(cert AS, rollout not):
   primary            n=303 p01=0.000: Delta=0.01: 0.086  Delta=0.02: 0.566  Delta=0.03: 0.893  Delta=0.05: 0.998  Delta=0.10: 1.000
   primary            n=303 p01=0.005: Delta=0.01: 0.083  Delta=0.02: 0.328  Delta=0.03: 0.622  Delta=0.05: 0.943  Delta=0.10: 1.000
   primary            n=303 p01=0.010: Delta=0.01: 0.063  Delta=0.02: 0.237  Delta=0.03: 0.496  Delta=0.05: 0.880  Delta=0.10: 1.000
   primary+secondary  n=592 p01=0.000: Delta=0.01: 0.542  Delta=0.02: 0.978  Delta=0.03: 1.000  Delta=0.05: 1.000  Delta=0.10: 1.000
   primary+secondary  n=592 p01=0.005: Delta=0.01: 0.229  Delta=0.02: 0.716  Delta=0.03: 0.948  Delta=0.05: 1.000  Delta=0.10: 1.000
   primary+secondary  n=592 p01=0.010: Delta=0.01: 0.164  Delta=0.02: 0.557  Delta=0.03: 0.863  Delta=0.05: 0.996  Delta=0.10: 1.000
   MDD Delta (power 0.8, a 0.05/3) primary n=303 p01=0.000: 0.026 AS-day rate difference
   MDD Delta (power 0.8, a 0.05/3) primary n=303 p01=0.005: 0.038 AS-day rate difference
   MDD Delta (power 0.8, a 0.05/3) primary n=303 p01=0.010: 0.044 AS-day rate difference
   MDD Delta (power 0.8, a 0.05/3) primary+secondary n=592 p01=0.000: 0.014 AS-day rate difference
   MDD Delta (power 0.8, a 0.05/3) primary+secondary n=592 p01=0.005: 0.023 AS-day rate difference
   MDD Delta (power 0.8, a 0.05/3) primary+secondary n=592 p01=0.010: 0.028 AS-day rate difference
   With p01 = 0 the test needs >= 6 discordant days at a = 0.05/3 (0.5^6 = 0.0156).

Fuel with margin M (share of LF fuel). Paired within seed: the seed term is the policy-by-shield SD cv_c.
   Power to show UB_{1-a}(F_cert - F_roll) < M when the true difference is 0 (non-inferiority), a = 0.05/3;
   M_min = margin reachable at power 0.8 = (z_{1-a} + z_0.8) * SE.
   primary (n=302.9)
     phi 0.0 S  5 cv_c 0.005 cv_d 0.032: M_min  0.86% ( 0.18 L/day) | power at M=1%:0.908 2%:1.000 5%:1.000 10%:1.000
     phi 0.0 S  5 cv_c 0.005 cv_d 0.100: M_min  1.83% ( 0.38 L/day) | power at M=1%:0.306 2%:0.868 5%:1.000 10%:1.000
     phi 0.0 S  5 cv_c 0.005 cv_d 0.165: M_min  2.89% ( 0.59 L/day) | power at M=1%:0.135 2%:0.470 5%:0.999 10%:1.000
     phi 0.0 S  5 cv_c 0.020 cv_d 0.032: M_min  2.71% ( 0.56 L/day) | power at M=1%:0.151 2%:0.525 5%:1.000 10%:1.000
     phi 0.0 S  5 cv_c 0.020 cv_d 0.100: M_min  3.16% ( 0.65 L/day) | power at M=1%:0.118 2%:0.403 5%:0.995 10%:1.000
     phi 0.0 S  5 cv_c 0.020 cv_d 0.165: M_min  3.87% ( 0.80 L/day) | power at M=1%:0.087 2%:0.276 5%:0.956 10%:1.000
     phi 0.0 S  5 cv_c 0.080 cv_d 0.032: M_min 10.64% ( 2.19 L/day) | power at M=1%:0.032 2%:0.058 5%:0.232 10%:0.746
     phi 0.0 S  5 cv_c 0.080 cv_d 0.100: M_min 10.76% ( 2.21 L/day) | power at M=1%:0.032 2%:0.058 5%:0.227 10%:0.736
     phi 0.0 S  5 cv_c 0.080 cv_d 0.165: M_min 10.99% ( 2.26 L/day) | power at M=1%:0.032 2%:0.056 5%:0.219 10%:0.717
     phi 0.0 S 10 cv_c 0.005 cv_d 0.032: M_min  0.72% ( 0.15 L/day) | power at M=1%:0.977 2%:1.000 5%:1.000 10%:1.000
     phi 0.0 S 10 cv_c 0.005 cv_d 0.100: M_min  1.77% ( 0.36 L/day) | power at M=1%:0.326 2%:0.890 5%:1.000 10%:1.000
     phi 0.0 S 10 cv_c 0.005 cv_d 0.165: M_min  2.85% ( 0.59 L/day) | power at M=1%:0.138 2%:0.481 5%:0.999 10%:1.000
     phi 0.0 S 10 cv_c 0.020 cv_d 0.032: M_min  1.96% ( 0.40 L/day) | power at M=1%:0.271 2%:0.818 5%:1.000 10%:1.000
     phi 0.0 S 10 cv_c 0.020 cv_d 0.100: M_min  2.54% ( 0.52 L/day) | power at M=1%:0.169 2%:0.584 5%:1.000 10%:1.000
     phi 0.0 S 10 cv_c 0.020 cv_d 0.165: M_min  3.38% ( 0.70 L/day) | power at M=1%:0.106 2%:0.355 5%:0.988 10%:1.000
     phi 0.0 S 10 cv_c 0.080 cv_d 0.032: M_min  7.53% ( 1.55 L/day) | power at M=1%:0.041 2%:0.090 5%:0.438 10%:0.965
     phi 0.0 S 10 cv_c 0.080 cv_d 0.100: M_min  7.70% ( 1.58 L/day) | power at M=1%:0.041 2%:0.087 5%:0.420 10%:0.958
     phi 0.0 S 10 cv_c 0.080 cv_d 0.165: M_min  8.02% ( 1.65 L/day) | power at M=1%:0.039 2%:0.083 5%:0.391 10%:0.942
     phi 0.3 S  5 cv_c 0.005 cv_d 0.032: M_min  0.99% ( 0.20 L/day) | power at M=1%:0.804 2%:1.000 5%:1.000 10%:1.000
     phi 0.3 S  5 cv_c 0.005 cv_d 0.100: M_min  2.41% ( 0.49 L/day) | power at M=1%:0.185 2%:0.632 5%:1.000 10%:1.000
     phi 0.3 S  5 cv_c 0.005 cv_d 0.165: M_min  3.88% ( 0.80 L/day) | power at M=1%:0.087 2%:0.276 5%:0.956 10%:1.000
     phi 0.3 S  5 cv_c 0.020 cv_d 0.032: M_min  2.76% ( 0.57 L/day) | power at M=1%:0.147 2%:0.510 5%:0.999 10%:1.000
     phi 0.3 S  5 cv_c 0.020 cv_d 0.100: M_min  3.52% ( 0.72 L/day) | power at M=1%:0.099 2%:0.329 5%:0.982 10%:1.000
     phi 0.3 S  5 cv_c 0.020 cv_d 0.165: M_min  4.65% ( 0.96 L/day) | power at M=1%:0.068 2%:0.197 5%:0.856 10%:1.000
     phi 0.3 S  5 cv_c 0.080 cv_d 0.032: M_min 10.65% ( 2.19 L/day) | power at M=1%:0.032 2%:0.058 5%:0.232 10%:0.745
     phi 0.3 S  5 cv_c 0.080 cv_d 0.100: M_min 10.87% ( 2.23 L/day) | power at M=1%:0.032 2%:0.057 5%:0.223 10%:0.727
     phi 0.3 S  5 cv_c 0.080 cv_d 0.165: M_min 11.29% ( 2.32 L/day) | power at M=1%:0.031 2%:0.055 5%:0.208 10%:0.692
     phi 0.3 S 10 cv_c 0.005 cv_d 0.032: M_min  0.88% ( 0.18 L/day) | power at M=1%:0.896 2%:1.000 5%:1.000 10%:1.000
     phi 0.3 S 10 cv_c 0.005 cv_d 0.100: M_min  2.36% ( 0.49 L/day) | power at M=1%:0.192 2%:0.650 5%:1.000 10%:1.000
     phi 0.3 S 10 cv_c 0.005 cv_d 0.165: M_min  3.85% ( 0.79 L/day) | power at M=1%:0.087 2%:0.279 5%:0.958 10%:1.000
     phi 0.3 S 10 cv_c 0.020 cv_d 0.032: M_min  2.02% ( 0.41 L/day) | power at M=1%:0.256 2%:0.792 5%:1.000 10%:1.000
     phi 0.3 S 10 cv_c 0.020 cv_d 0.100: M_min  2.98% ( 0.61 L/day) | power at M=1%:0.129 2%:0.446 5%:0.998 10%:1.000
     phi 0.3 S 10 cv_c 0.020 cv_d 0.165: M_min  4.26% ( 0.87 L/day) | power at M=1%:0.076 2%:0.232 5%:0.913 10%:1.000
     phi 0.3 S 10 cv_c 0.080 cv_d 0.032: M_min  7.55% ( 1.55 L/day) | power at M=1%:0.041 2%:0.090 5%:0.436 10%:0.965
     phi 0.3 S 10 cv_c 0.080 cv_d 0.100: M_min  7.86% ( 1.62 L/day) | power at M=1%:0.040 2%:0.085 5%:0.405 10%:0.950
     phi 0.3 S 10 cv_c 0.080 cv_d 0.165: M_min  8.43% ( 1.73 L/day) | power at M=1%:0.038 2%:0.077 5%:0.357 10%:0.919
   primary+secondary (n=592.3)
     phi 0.0 S  5 cv_c 0.005 cv_d 0.032: M_min  0.77% ( 0.16 L/day) | power at M=1%:0.958 2%:1.000 5%:1.000 10%:1.000
     phi 0.0 S  5 cv_c 0.005 cv_d 0.100: M_min  1.39% ( 0.29 L/day) | power at M=1%:0.504 2%:0.984 5%:1.000 10%:1.000
     phi 0.0 S  5 cv_c 0.005 cv_d 0.165: M_min  2.12% ( 0.44 L/day) | power at M=1%:0.234 2%:0.750 5%:1.000 10%:1.000
     phi 0.0 S  5 cv_c 0.020 cv_d 0.032: M_min  2.68% ( 0.55 L/day) | power at M=1%:0.153 2%:0.534 5%:1.000 10%:1.000
     phi 0.0 S  5 cv_c 0.020 cv_d 0.100: M_min  2.92% ( 0.60 L/day) | power at M=1%:0.133 2%:0.462 5%:0.998 10%:1.000
     phi 0.0 S  5 cv_c 0.020 cv_d 0.165: M_min  3.33% ( 0.68 L/day) | power at M=1%:0.108 2%:0.365 5%:0.990 10%:1.000
     phi 0.0 S  5 cv_c 0.080 cv_d 0.032: M_min 10.63% ( 2.18 L/day) | power at M=1%:0.032 2%:0.058 5%:0.232 10%:0.747
     phi 0.0 S  5 cv_c 0.080 cv_d 0.100: M_min 10.69% ( 2.20 L/day) | power at M=1%:0.032 2%:0.058 5%:0.230 10%:0.742
     phi 0.0 S  5 cv_c 0.080 cv_d 0.165: M_min 10.81% ( 2.22 L/day) | power at M=1%:0.032 2%:0.057 5%:0.225 10%:0.732
     phi 0.0 S 10 cv_c 0.005 cv_d 0.032: M_min  0.61% ( 0.13 L/day) | power at M=1%:0.997 2%:1.000 5%:1.000 10%:1.000
     phi 0.0 S 10 cv_c 0.005 cv_d 0.100: M_min  1.31% ( 0.27 L/day) | power at M=1%:0.557 2%:0.992 5%:1.000 10%:1.000
     phi 0.0 S 10 cv_c 0.005 cv_d 0.165: M_min  2.07% ( 0.42 L/day) | power at M=1%:0.245 2%:0.772 5%:1.000 10%:1.000
     phi 0.0 S 10 cv_c 0.020 cv_d 0.032: M_min  1.92% ( 0.39 L/day) | power at M=1%:0.281 2%:0.833 5%:1.000 10%:1.000
     phi 0.0 S 10 cv_c 0.020 cv_d 0.100: M_min  2.24% ( 0.46 L/day) | power at M=1%:0.211 2%:0.700 5%:1.000 10%:1.000
     phi 0.0 S 10 cv_c 0.020 cv_d 0.165: M_min  2.75% ( 0.57 L/day) | power at M=1%:0.147 2%:0.512 5%:0.999 10%:1.000
     phi 0.0 S 10 cv_c 0.080 cv_d 0.032: M_min  7.52% ( 1.55 L/day) | power at M=1%:0.042 2%:0.090 5%:0.439 10%:0.966
     phi 0.0 S 10 cv_c 0.080 cv_d 0.100: M_min  7.61% ( 1.56 L/day) | power at M=1%:0.041 2%:0.089 5%:0.430 10%:0.962
     phi 0.0 S 10 cv_c 0.080 cv_d 0.165: M_min  7.78% ( 1.60 L/day) | power at M=1%:0.040 2%:0.086 5%:0.413 10%:0.954
     phi 0.3 S  5 cv_c 0.005 cv_d 0.032: M_min  0.85% ( 0.17 L/day) | power at M=1%:0.914 2%:1.000 5%:1.000 10%:1.000
     phi 0.3 S  5 cv_c 0.005 cv_d 0.100: M_min  1.78% ( 0.37 L/day) | power at M=1%:0.322 2%:0.885 5%:1.000 10%:1.000
     phi 0.3 S  5 cv_c 0.005 cv_d 0.165: M_min  2.81% ( 0.58 L/day) | power at M=1%:0.142 2%:0.494 5%:0.999 10%:1.000
     phi 0.3 S  5 cv_c 0.020 cv_d 0.032: M_min  2.71% ( 0.56 L/day) | power at M=1%:0.151 2%:0.526 5%:1.000 10%:1.000
     phi 0.3 S  5 cv_c 0.020 cv_d 0.100: M_min  3.13% ( 0.64 L/day) | power at M=1%:0.119 2%:0.409 5%:0.996 10%:1.000
     phi 0.3 S  5 cv_c 0.020 cv_d 0.165: M_min  3.81% ( 0.78 L/day) | power at M=1%:0.089 2%:0.285 5%:0.962 10%:1.000
     phi 0.3 S  5 cv_c 0.080 cv_d 0.032: M_min 10.64% ( 2.19 L/day) | power at M=1%:0.032 2%:0.058 5%:0.232 10%:0.747
     phi 0.3 S  5 cv_c 0.080 cv_d 0.100: M_min 10.75% ( 2.21 L/day) | power at M=1%:0.032 2%:0.058 5%:0.227 10%:0.737
     phi 0.3 S  5 cv_c 0.080 cv_d 0.165: M_min 10.97% ( 2.25 L/day) | power at M=1%:0.032 2%:0.056 5%:0.219 10%:0.719
     phi 0.3 S 10 cv_c 0.005 cv_d 0.032: M_min  0.71% ( 0.15 L/day) | power at M=1%:0.981 2%:1.000 5%:1.000 10%:1.000
     phi 0.3 S 10 cv_c 0.005 cv_d 0.100: M_min  1.72% ( 0.35 L/day) | power at M=1%:0.344 2%:0.907 5%:1.000 10%:1.000
     phi 0.3 S 10 cv_c 0.005 cv_d 0.165: M_min  2.77% ( 0.57 L/day) | power at M=1%:0.145 2%:0.506 5%:0.999 10%:1.000
     phi 0.3 S 10 cv_c 0.020 cv_d 0.032: M_min  1.95% ( 0.40 L/day) | power at M=1%:0.272 2%:0.820 5%:1.000 10%:1.000
     phi 0.3 S 10 cv_c 0.020 cv_d 0.100: M_min  2.50% ( 0.51 L/day) | power at M=1%:0.173 2%:0.596 5%:1.000 10%:1.000
     phi 0.3 S 10 cv_c 0.020 cv_d 0.165: M_min  3.31% ( 0.68 L/day) | power at M=1%:0.109 2%:0.368 5%:0.991 10%:1.000
     phi 0.3 S 10 cv_c 0.080 cv_d 0.032: M_min  7.53% ( 1.55 L/day) | power at M=1%:0.041 2%:0.090 5%:0.438 10%:0.965
     phi 0.3 S 10 cv_c 0.080 cv_d 0.100: M_min  7.69% ( 1.58 L/day) | power at M=1%:0.041 2%:0.088 5%:0.422 10%:0.958
     phi 0.3 S 10 cv_c 0.080 cv_d 0.165: M_min  7.99% ( 1.64 L/day) | power at M=1%:0.039 2%:0.083 5%:0.393 10%:0.944

====================================================================================================
7. SAC SEEDS: 5 vs 10
====================================================================================================
Var(mean contrast)/LF^2 = DEFF cv_d^2/n + cv_seed^2/S  (seed and day terms crossed; day term shared by all seeds)
   Q2 (SAC vs LF) cv_seed 0.02 cv_d 0.03: SE5 0.924% SE10 0.674% ratio SE10/SE5 0.729; seed share of variance at S=5 0.936
   Q2 (SAC vs LF) cv_seed 0.02 cv_d 0.10: SE5 1.186% SE10 1.004% ratio SE10/SE5 0.846; seed share of variance at S=5 0.568
   Q2 (SAC vs LF) cv_seed 0.05 cv_d 0.03: SE5 2.248% SE10 1.598% ratio SE10/SE5 0.711; seed share of variance at S=5 0.989
   Q2 (SAC vs LF) cv_seed 0.05 cv_d 0.10: SE5 2.368% SE10 1.763% ratio SE10/SE5 0.744; seed share of variance at S=5 0.892
   Q2 (SAC vs LF) cv_seed 0.10 cv_d 0.03: SE5 4.478% SE10 3.171% ratio SE10/SE5 0.708; seed share of variance at S=5 0.997
   Q2 (SAC vs LF) cv_seed 0.10 cv_d 0.10: SE5 4.540% SE10 3.257% ratio SE10/SE5 0.717; seed share of variance at S=5 0.971
   Q3 (cert vs rollout, paired in seed) cv_c 0.005 cv_d 0.03: SE10/SE5 0.872
   Q3 (cert vs rollout, paired in seed) cv_c 0.020 cv_d 0.03: SE10/SE5 0.729
   Q3 (cert vs rollout, paired in seed) cv_c 0.080 cv_d 0.03: SE10/SE5 0.709

   compute (results/pilot/sac_timing.md, design B, tf4, N=5e5): 5 seeds 6.4 h (30 runs), 10 seeds 12.8 h (60 runs); CE-MPC 6 arms 15.5 h
   totals: 5 seeds 21.9 h, 10 seeds 28.3 h (training + MPC only; +/-50% timing noise per sac_timing.md)
```
