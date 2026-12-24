# P1 (probabilistic soundness) and P2 (re-issued forecasts, receding window): sketches before G1

Owner: theory-lead · 2026-12-24 · Task T5 · Charter condition 4 (`.lab/gates/G0_charter.md:76`), novelty "Theory change required"
(`.lab/gates/G0_novelty.md:47-50`).
Builds on (read-only): `/home/claude/minigrid-shield/theory/proof.md` (Lemmas 0-6, Theorems 1-2, Prop. 2; called **[pred]** below).
Check script: `theory/check_p1p2.py` (numpy only, synthetic arrays, fixed seeds, sha256 prefix `2e0f807fedd65e62`). No file under
`data/raw/` or `heldout/` was read.

**Closed-form verdict: KEPT (conditional).** P2 needs no optimiser. Per step, each candidate costs one O(L) backward recursion plus
the O(d) check C. The terminal value costs O(2P) once per day (P = steps per day). This holds under conditions P2-T1..T3 below. If
the tail envelope has a positive per-period deficit (T2 fails), no finite terminal reserve exists. The guarantee then falls back to
day episodes with the window running to the day's end. That is a loss of scope, not of closed form. So no G0 re-run is triggered by
P2. The sketches are self-checked numerically. **Independent re-derivation (derivation-checker) is still required** before
"proved" can be written (theory-lead role card: headline propositions).

Approved question (verbatim, `.lab/QUESTION.md`, "Approved question"), the parts this file serves: "a closed-form reserve certificate
driven by re-issued day-ahead forecasts with an hour-varying, window-level adaptive conformal error bound keep the day-level
avoidable-shortfall rate at or below its target α" and "if any held-out day whose realised errors stay inside the issued bounds
shows an avoidable shortfall".

## 0. Notation (as [pred] §1, with the changes marked NEW)
Steps t, dt; net load x_t = load_t − available PV_t (exogenous). Fallback F = (cmd on, g_frac 1, bcap 1). ρ(z) = q if generator on,
else d. Reserve recursion on a window u_0..u_{L−1} with offset ρ: D_k = u_k − P_g·1(k ≥ ρ); c_k = min(D_k, P_inv)dt/η_d if D_k > 0,
else −min(−D_k, P_inv)·η_c·dt; **NEW:** r_L = r_term (was s_min); r_k = min(s_max, max(s_min, r_{k+1} + c_k)); R* = r_0.
**NEW bound:** vintage v (issued at τ_v) gives forecasts n̂^v_h and an hour-of-day scale σ^v_h > 0. On day δ the issued bound is
u^v_h = n̂^v_h + ε^v_h with ε^v_h = q_δ·σ^v_h. q_δ is fixed at the start of day δ by ACI (§2) and applied to every vintage used on
that day.
**NEW implementation rules** (all three are in `check_p1p2.py`):
- R1: a candidate whose next-state window clips at s_max is rejected. This replaces [pred] A5 by construction.
- R2: candidates are de-duplicated on exact tuples, so exact F is always tried last. This removes [pred] A7.
- R3: the effective bound at step t is ū^eff_t[·], given by the rule in §3 ("latest" or "intersection").
Day accounting (continuous operation): A_δ = U^C_δ − U^{F0_δ}. Here F0_δ is F applied from the controller's actual state at the start
of day δ, under the same x. For independent one-day episodes (the [pred] scored setting) this is [pred]'s A.

## 1. P1(i): deterministic part

**Assumptions.**
- A1′ (per-step one-sided coverage): x_h ≤ u^{v}_h for every step h of day δ and every vintage v relied on at h (defined in §3; with a
  single vintage per day this is x_h ≤ n̂_h + ε_h).
- A2′: the bound used at step t is a function of information available at t (vintages issued ≤ t, q_δ).
- A3: plant exactly as [pred] A3.
- A4′: shield as [pred] A4, with rules R1-R3.
- A6′: either (a) one-day episodes, with the window running to the day's end and r_term = s_min ([pred] scored setting); or (b)
  continuous operation with the terminal condition of P2.

**Statement P1(i).** Under A1′-A4′ and A6′, for any inner policy, A_δ ≤ T(2e-9 kW·dt + 1e-9·η_d kWh) on day δ. That is, there is no
avoidable shortfall relative to the fallback, up to the code tolerance.

**Where ε_t enters.** ε_t enters only through u_t = n̂_t + ε_t, in four places:
1. the deficits D_k, hence the c_k, R* and the feasibility flag (R1);
2. the current-step power test: the candidate is evaluated at x = u_t, against unav0 = [u_t − g^F − P_inv]^+;
3. condition C: u_{t+j} > P_inv for j = 1..m;
4. nowhere else.

R* is non-decreasing in each ε_k, with slope in [0, dt/η_d] (MEASURED: `P1i_monotone_in_eps_k`, 3,000 feasible pairs, 0
violations).

**Proof sketch: the monotonicity argument carries over with per-step bounds.**
- No step of [pred] uses a constant ε. Lemma 0 (plant monotone in x), Lemma 2 (induction s_k ≥ r_k under x_k ≤ u_k) and Lemma 4
  (K_t with u_k) are all pointwise in k. [pred]'s code already takes an array `ub`. Constant ε entered only through certified
  condition (i) |e_t| ≤ ε, and only its one-sided half is used ([pred] A1). Replacing ε by ε_t is therefore a re-reading, not a new
  proof.
- Two additions are needed for continuous operation with day accounting:
  - **Causality.** Lemma 2's induction uses x_j ≤ u_j only for j ≤ k. So the excess at a step of day δ depends only on coverage at
    steps from the last admitted step up to that step. For admitted steps in day δ, those steps all lie in day δ.
  - **Reset at the day boundary.** Before the first admitted step of day δ the controller applies F from the day-start state, so it
    equals F0_δ exactly. Re-base K_t on ρ₀ = ρ(z at day start): every k in [max(t, ds+ρ₀), t+ρ(z_t)) has x_k ≤ P_inv. At t = ds this
    range is empty, because ρ(z) ≤ d always. Lemma 4's propagation then runs unchanged, and Theorem 1 (b), (c) give un_t ≤ ν^{(δ)}_t,
    the power floor from the day-start state.
- Hence an avoidable shortfall on day δ implies that coverage failed on day δ. This is the link P1(ii) needs.

**MEASURED** (`P1i_sound`): 1,500 one-day episodes, κ ∈ {0.6, 0.8, 1.0, 1.2}, d ∈ {0, 1, 2, 4}, P_inv ∈ {60, 90, 120}, with
hour-varying ε_t ∈ [0, 30] kW.
- Five adversarial error shapes, all inside the bound: x = u, uniform, bang-bang, evening-only, drop.
- Five inner policies: random, never-on, ration, min-load flicker, late-on.
- Result: **0 violations, max A = 0**, over 143,857 admitted steps.
- Expected failure (`P1i_EF_outside_bound`): errors above ε_t on evening steps broke **300/300** episodes (max A 272 kWh).

## 2. P1(ii): probabilistic part (ACI on days)

**Source (SOURCED, opened today: arXiv 2106.00170v3, p.6, via alphaXiv PDF tool and arxiv.org/pdf):**
- Update rule, Eq. (2): "αt+1 := αt + γ(α − errt)".
- Standing assumption, quoted verbatim: "with probability one α1 ∈ [0, 1] and Q̂t is non-decreasing with Q̂t(x) = −∞ for all x < 0
  and Q̂t(x) = ∞ for all x > 1".
- Lemma 4.1: "∀t ∈ N, αt ∈ [−γ, 1 + γ]".
- Proposition 4.1: "With probability one we have that for all T ∈ N, |(1/T) Σ_{t=1}^T errt − α| ≤ (max{α1, 1 − α1} + γ)/(Tγ)".
- "Proposition 4.1 puts no constraints on the data generating distribution."

The proof is two lines: expand (2), then apply Lemma 4.1. Lemma 4.1's proof uses only "αt < 0 ⟹ Q̂t(1−αt) = ∞ ⟹ errt = 0" and the
symmetric case. `costilla2026adaptive` Theorem 1 was not re-opened here; the result above is cited to Gibbs & Candès only.

**Assumptions.**
- B1 (window-level score): S_δ = max over (v, h) ∈ 𝓡_δ of (x_h − n̂^v_h)/σ^v_h, where 𝓡_δ is the reliance set of day δ (§3). For one
  vintage per day, S_δ = max_h (x_h − n̂_h)/σ_h. Coverage on day δ ⇔ S_δ ≤ q_δ ⇔ A1′ holds on day δ.
- B2 (ACI on days): q_δ = Q̃_δ(1 − α_δ), with Q̃_δ(β) equal to the empirical β-quantile of past scores for β ∈ [0, 1], +∞ for β > 1
  and −∞ for β < 0. Then err_δ = 1{S_δ > q_δ}, α_{δ+1} = α_δ + γ(α − err_δ), and α_1 ∈ [0, 1].
  - q = +∞ makes every window infeasible. Rule R1 then forces F all day, so A_δ = 0 and err_δ = 0, as Lemma 4.1 needs.
  - q = −∞ gives err_δ = 1.
- B3: q_δ is fixed before day δ; S_δ is computable at day end.

**Statement P1(ii).** Under A1′-A6′ (with A1′ replaced by B1-B3), for every sequence of net loads and forecasts:
(1/N) Σ_δ 1{A_δ > tol} ≤ (1/N) Σ_δ err_δ ≤ α + (max{α_1, 1−α_1} + γ)/(Nγ).
For any block of n consecutive days, Σ_block err ≤ nα + (1 + 2γ)/γ. This block bound is DERIVED here from Eq. (2) and Lemma 4.1:
Σ_{d1..d2} err = nα + (α_{d1} − α_{d2+1})/γ.

*Proof.* P1(i) gives A_δ > tol ⟹ err_δ = 1. Then apply Prop. 4.1.

**What is guaranteed.**
- A deterministic, distribution-free bound on the time-average, over all N days actually run, of days whose window-level score
  exceeds the issued level.
- An avoidable-shortfall day can occur only on such a day.
- No exchangeability or independence is assumed. Policy feedback is allowed, since the bound holds for any sequence.

**What is NOT guaranteed.**
- Any single day.
- Conditional coverage by season, site or hour.
- The rate on a sub-period, for example the held-out months. Only the block bound applies there, with an additive slack of
  (1 + 2γ)/(nγ).
- Anything outside the simulator model.
- The bound concerns err, a superset of shortfall days. MEASURED: shortfall-day rate 0.003 vs err rate 0.102 (`P1ii_aci_drift`).

**Finite-sample slack is large at the planned sizes.** (1 + 2γ)/(nγ) for n = 60/100/150 held-out days (MEASURED by the script's
arithmetic):

| γ | n = 60 | n = 100 | n = 150 |
|---|---|---|---|
| 0.005 | 3.37 | 2.02 | 1.35 |
| 0.05 | 0.37 | 0.22 | 0.15 |
| 0.3 | 0.089 | 0.053 | 0.036 |

For α = 0.05 the guarantee on the held-out block is vacuous unless γ ≳ 0.3. That large a γ makes q jumpy (frequent q = ∞ days, which
mean generator-on days and a fuel cost). **Consequence for PROTOCOL:** the ACI theorem is the design rationale, not the evidence. The
held-out claim must rest on the Clopper-Pearson test of the refutation clause, and the statistician should treat γ as a G1-fixed
parameter. Recommendation: run ACI continuously from the calibration days through to the held-out days, and report the all-days
Prop. 4.1 bound alongside the CP result.

**MEASURED** (600 days per run, arbitrary non-exchangeable errors, Student-t(3) scaled by a drift or regime switches):
- (α, γ) = (0.1, 0.05): err rate 0.1017, |gap| 0.0017 ≤ bound 0.032; **0 days with shortfall and no err**; worst block excess 7.1
  ≤ 22.
- (0.05, 0.01): err rate 0.0483, gap 0.0017 ≤ 0.16; 0 shortfall days without err; worst block excess 5.75 ≤ 102.
- Expected failure (`P1ii_EF_per_step_bounds`): per-step marginal 90% bounds give a window miss rate of **1.0** (96 steps). This is
  why the score must be window-level (joint), as `G0_novelty.md:48` requires.

## 3. P2: re-issued forecasts and the receding window

Vintages are re-issued every k steps. "Raising the reserve after the fact" means that at re-issue τ, the new bound can exceed the old
one on the remaining steps, so R*_new(z) > s may hold for a state the old certificate had passed.

**Two bound rules (R3).**
- *latest*: u^eff_h = u^{latest(t)}_h.
- *intersection*: u^eff_h = min_v u^v_h over the vintages live on day δ (the one live at the day start, plus those issued during the
  day).

**Reliance set** (both rules): 𝓡_δ = {(v, h): v live on day δ, h ∈ [max(τ_v, ds), day end) within v's horizon}. If P2-T applies, it
also contains the tail-envelope term (x_h − m̄_h)/σ̄_h for the steps of day δ beyond the latest vintage's horizon.

**P2(a) Soundness under re-issue.** Assume A1′ over 𝓡_δ (that is, S_δ ≤ q_δ). Then P1(i) holds under both rules.
- *Sketch.* A forced step t relies only on the certificate of the last admitted step t0. That certificate used the bound live at t0,
  and x stays under it on [t0, t] because (v(t0), h) ∈ 𝓡_δ. An upward revision at τ ∈ (t0, t] does not invalidate it.
- *Why the score must cover the old vintages.* A score over the latest vintage alone is NOT sufficient. If an early, optimistic
  vintage certified a deep discharge and a later vintage is the only one that covers x, shortfall follows.
- Expected failure, MEASURED (`P2_EF_latest_only_cover`): **74/600** episodes broke, max A 52.5 kWh.

**P2(b) Recursive feasibility.**
- *intersection rule, holds.* u^eff is pointwise non-increasing in time, so R* is non-increasing at every re-issue. F always passes
  C (its m < rem_now) and its power test is an equality. So if x_t ≤ u^eff_t and some candidate is admitted at t, F is admitted at
  t+1, re-issue steps included, by Lemma 2's one-step induction. The shield never enters forced mode after its first admission on a
  covered day.
- *latest rule, fails in the admission sense.* F can be rejected right after an upward revision. Soundness is unaffected (P2(a)),
  but the forced generator start costs fuel.
- The exact condition for the latest rule: s^F_{t+1}(worst case) ≥ R*(u^{new}[t+1..], ρ). It is checkable in O(L), and it is
  implied by u^new ≤ u^old on the remaining window.
- MEASURED (`P2_reissue`, 800 episodes per rule, k ∈ {4, 8, 24}, half with upward revisions, x inside all live vintages):
  - violations 0 / 0 for latest / intersection;
  - forced steps after the first admission: **48 vs 0**;
  - forced steps exactly at re-issue steps: **29 vs 0**.
- Trade-off. Intersection needs the same coverage event as latest, needs less reserve and never forces. But it ignores an upward
  revision that is right while the old vintage was wrong; that day is an err day. Latest reacts to the revision. Which rule costs
  less fuel on real data is an empirical question for P3.

**P2-T Terminal condition (continuous operation; the window no longer covers the episode).** Replace r_L = s_min with
r_term = R̄_{φ(L)}: the infinite-horizon fallback reserve, at the phase φ of the window end, under a day-periodic tail envelope
ū_h = m̄_h + q_δ σ̄_h, with the generator available. Conditions:
- T1: the window length L ≥ d + 1, so F's generator is available by the window end and C has the steps it needs;
- T2: the per-period sum Σ c̄ ≤ 0 (otherwise R̄ = ∞ and no terminal set exists);
- T3: R̄ is feasible (no clip at s_max).

*Lemma T (closed form).* If T2 holds, the prefix sums satisfy Π_{j+P} ≤ Π_j. So sup_{j≥k}(Π_j − Π_k) is attained for
j ∈ [k, k+P], and a clipped backward recursion over two periods with terminal s_min gives R̄ exactly for every phase. Cost: O(2P)
arithmetic.
- MEASURED (`P2_periodic_closed_form`): 400 envelopes, max |difference| 0.0 kWh against a 60-period recursion, feasibility flags
  agree 400/400.

*Sketch.* Concatenating [window; periodic tail] gives an infinite feasible window. Lemma 2 then covers every forced step, so there are
no "stale" steps ([pred] Theorem 1, gap 1). Excess can occur only through coverage failure, which the tail term in S_δ counts.
- MEASURED (`P2_terminal_*`): continuous 6-day runs, SoC carried across days, 30 runs, 180 site-days.
  - Short windows (L = 8 steps, k = 2, κ ∈ {0.4, 0.5}): naive r_L = s_min broke on **35/180** days (max A_δ 101 kWh); periodic R̄:
    **0/180**.
  - Long windows (L = 40, κ ∈ {0.6, 0.8}): both 0/180. The naive terminal fails only when the window is shorter than the deficit
    run.

**Closed form?** Yes. No step needs an optimiser:
- per step and candidate: one O(L) recursion with a scalar terminal, plus C in O(d);
- per day: R̄ in O(2P), and q_δ from a quantile of past scores;
- the intersection rule: an O(L·n_v) pointwise minimum.

## 4. What breaks, and open items
1. P1/P2 are statements about the simulator model and the stated coverage event. They say nothing about real minigrids, intra-step
   peaks or curtailment-reconstruction error. Note: reconstructed available PV makes x model-dependent, so coverage is of the
   reconstructed x.
2. The ACI guarantee is a long-run average over all days run, and is vacuous on 60-150-day blocks unless γ is large (§2 table). Never
   write "never" or "per day".
3. The tail envelope ū (P2-T) is an extra modelled quantity. If T2 fails (an undersized generator on average), continuous-operation
   soundness is lost. Use day episodes, or report it as a limitation.
4. Minimality (Prop. 2 of [pred]) carries over pointwise for a fixed bound. It is still only with respect to F. Under the intersection
   rule, minimality holds with respect to the intersected bound, not the latest forecast. (Not re-checked here.)
5. Required before "proved": an independent re-derivation (derivation-checker), and a check of these rules against the real
   `experiments/` shield once T6/T7 code exists. The script re-implements the plant and is not the scored code.
6. For the protocol-architect: the score definition (𝓡_δ, σ by hour and lead time), the bound rule (latest vs intersection), γ, α_1
   and the calibration-score initialisation must all be fixed at G1.

## 5. Script output (`python3 -I theory/check_p1p2.py`, 29.1 s, 2 CPU)
```
P1i_sound {'episodes': 1500, 'violations': 0, 'max_A_kWh': 0.0, 'admitted_steps': 143857}
P1i_EF_outside_bound {'episodes': 300, 'broke': 300, 'max_A_kWh': np.float64(271.9962860520528)}
P1i_monotone_in_eps_k {'pairs': 3000, 'violations': 0}
P1ii_aci_drift {'days': 600, 'alpha': 0.1, 'gamma': 0.05, 'shift': 'drift', 'err_rate': 0.10166666666666667, 'shortfall_day_rate': 0.0033333333333333335, 'shortfall_without_err': 0, 'prop41_gap': 0.0016666666666666635, 'prop41_bound': 0.03166666666666667, 'worst_block_excess_count': 7.1, 'block_bound': 22.0}
P1ii_aci_regime {'days': 600, 'alpha': 0.05, 'gamma': 0.01, 'shift': 'regime', 'err_rate': 0.04833333333333333, 'shortfall_day_rate': 0.005, 'shortfall_without_err': 0, 'prop41_gap': 0.0016666666666666705, 'prop41_bound': 0.16, 'worst_block_excess_count': 5.75, 'block_bound': 102.0}
P1ii_EF_per_step_bounds {'days': 1000, 'per_step_alpha': 0.1, 'window_miss_rate': 1.0}
P2_reissue {'latest': {'episodes': 800, 'violations': 0, 'max_A_kWh': 0.0, 'forced_steps_after_first_admission': 48, 'forced_steps_at_reissue_steps': 29}, 'intersection': {'episodes': 800, 'violations': 0, 'max_A_kWh': 0.0, 'forced_steps_after_first_admission': 0, 'forced_steps_at_reissue_steps': 0}}
P2_EF_latest_only_cover {'episodes': 600, 'broke': 74, 'max_A_kWh': np.float64(52.489760659577215)}
P2_periodic_closed_form {'envelopes': 400, 'flag_agreement': 400, 'max_abs_diff_kWh': 0.0}
P2_terminal_short_window {'naive': {'runs': 30, 'site_days': 180, 'days_with_A_gt_tau': 35, 'max_A_d_kWh': 101.24020322910216, 'runs_with_infeasible_tail': 0}, 'periodic': {'runs': 30, 'site_days': 180, 'days_with_A_gt_tau': 0, 'max_A_d_kWh': 0.0, 'runs_with_infeasible_tail': 0}}
P2_terminal_long_window {'naive': {'runs': 30, 'site_days': 180, 'days_with_A_gt_tau': 0, 'max_A_d_kWh': 0.0, 'runs_with_infeasible_tail': 0}, 'periodic': {'runs': 30, 'site_days': 180, 'days_with_A_gt_tau': 0, 'max_A_d_kWh': 0.0, 'runs_with_infeasible_tail': 0}}
ACI block-excess bound (1+2g)/(n g) on the day-level rate, n = 60/100/150 days:
  gamma 0.005 [3.367, 2.02, 1.347]
  gamma 0.01 [1.7, 1.02, 0.68]
  gamma 0.05 [0.367, 0.22, 0.147]
  gamma 0.1 [0.2, 0.12, 0.08]
  gamma 0.3 [0.089, 0.053, 0.036]
  gamma 0.5 [0.067, 0.04, 0.027]
runtime_s 29.1
```
