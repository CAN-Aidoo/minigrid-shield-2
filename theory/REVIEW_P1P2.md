# Independent review of P1(i), P1(ii), P2 (derivation-checker, blind)

Reviewer: specialist / derivation-checker · 2026-12-24 · Target: `theory/P1_P2_sketch.md` (theory-lead).
**Blind protocol.** Part A was written and saved BEFORE the sketches were opened. Before writing it I read only: the sketch's
notation and rules R1-R3 (lines 1-34), the assumptions and statements A1'-A6' and P1(i) (lines 37-48), B1-B3 and the statement of
P1(ii) (lines 92-106), the bound rules, reliance set and statement of P2(a) (lines 144-157), and the P2-T conditions (lines
181-186). Not avoidable: two lines of the P2(a) sketch (158-159), the first two lines of P2(b) (164-166) because the statement
and the sketch share a bullet, and one grep hit on line 189 (two-period recursion). I also read `[pred]` =
`/home/claude/minigrid-shield/theory/proof.md` (read-only). Part B (comparison) was written after reading sketch §§1-4.
Numerical checks: `/tmp/dc/chk.py` (numpy, seed 0, `python3 -I`), output quoted under each item. MEASURED = that script.
SOURCED ACI text: Gibbs & Candès, arXiv:2106.00170v3, opened via alphaXiv in this task:
- Eq. (2): "α t+1 := α t + γ(α − err t )".
- Lemma 4.1: "With probability one we have that ∀t ∈ N, α t ∈ [−γ, 1 + γ]." Its proof uses "α t < 0 =⇒ ˆQ t (1 − α t ) = ∞ =⇒ err t = 0".
- Prop. 4.1: "|1/T Σ err t − α| ≤ (max{α 1 , 1 − α 1 } + γ)/(Tγ)" (rendered from the PDF's display, eq. (5)).
- Proof of Prop. 4.1: "[−γ, 1 + γ] ∋ α T +1 = α 1 + Σ γ(α − err t )".

---------------------------------------------------------------------------------------------------------------------------
## PART A. Independent derivations (written before opening the sketches)

### A.1 P1(i): deterministic soundness with hour-varying ε_t

Setting. Day δ, steps ds..de−1 (P steps). Bound used at step t for step h: u^eff,t_h (rule R3), with
u^v_h = n̂^v_h + q_δ σ^v_h. The hour-varying ε enters only by making u a general array; [pred] never used that ε is constant (its
Lemmas 0-6 hold for any array u with x ≤ u). So hour variation by itself costs nothing. What changes is (i) vintages (bound
changes over time), (ii) continuous operation (day starts in an arbitrary state, windows may cross the day end), (iii) R1/R2.

Step 1 (before the first admission on day δ). Every step of day δ before t*_δ (first admitted step on day δ) is forced, and a
forced step applies exactly F (R2 removes [pred] A7). F0_δ applies F from the same state z_ds. Φ is deterministic, so C and
F0_δ coincide on [ds, t*_δ). This needs NO certificate from day δ−1. Hence certificates issued on earlier days, with q_{δ−1} or
older vintages, are irrelevant to A_δ. (This removes a cross-day coupling I first suspected.)

Step 2 (lower envelope, generalised [pred] Lemma 5). Any controller from z_ds has
un_t ≥ ν^δ_t := [x_t − P_g·1(t ≥ ds + ρ(z_ds)) − P_inv]^+, because F commands the generator at once and no action makes it
available sooner. So U^{F0_δ} ≥ Σ_{t<t*} un^{F0}_t dt + Σ_{t≥t*} ν^δ_t dt.

Step 3 (admitted steps, [pred] Thm 1(b)). The admission test at t uses u_t := u^eff,t_t. If x_t ≤ u_t, the [pred] argument goes
through verbatim, with d replaced by ds + ρ(z_ds), giving un_t ≤ ν^δ_t + 2e-9 kW. The power-invariant K_t (Lemma 4) needs care
under re-issue: C certifies "u_k ≤ P_inv" with the bound live when the commitment is made. Under "latest" a later vintage can
raise u_k above P_inv for a k already in K's range, so K_t as stated (with the current u) can FAIL. What the proof actually
uses is x_k ≤ P_inv + tol at such k, and that follows if x_k ≤ (bound used by the commitment). So K_t must be restated with the
committing vintage, and the coverage hypothesis must include that vintage at k. Under "intersection" u is non-increasing in
time, so K_t holds as stated.

Step 4 (forced steps after t*, [pred] Thm 1(c)). The forced step t relies on the certificate of the last admitted step t0 ≤ t
(same day, by Step 1). That certificate is a window from t0+1, evaluated with the array u^eff,t0, feasible by R1 (this replaces
[pred] A5 and Lemma 6 cleanly: R1 is checked on exactly the window relied on). Lemma 2 then needs x_k ≤ u^eff,t0_k for
k ∈ [t0+1, t]. With L−1 ≥ (de − t0 − 1) for all t0, no step is stale; otherwise stale steps need the terminal value (A.3).
Under "latest", u^eff,t0 = u^{v(t0)}; under "intersection", u^eff,t0 = min over vintages issued ≤ t0.
Where the certificate's window reaches past the horizon of the vintage(s) it used, the window used the tail envelope ū, so
Lemma 2 needs x_k ≤ ū_k at those k as well.

Conclusion A.1. A_δ ≤ P(2e-9 kW·dt + 1e-9 η_d kWh) holds for any inner policy provided, for every step h of day δ:
(C1) x_h ≤ u^{v}_h for every vintage v that any certificate or admission test on day δ used at h (issued ≤ the time of use),
(C2) x_h ≤ ū_h for every h at which any certificate used on day δ fell back to the tail envelope, and
(C3) either no step of day δ is stale (window to day end), or the terminal r_term = R̄ is a valid invariant (A.3, T1-T3).
Hour-varying ε: no new condition. Tolerance count: P is steps per day (T in the statement).
Gap found: (C2) can bite for steps INSIDE the latest vintage's horizon but beyond an older vintage's horizon (see Part B, D1).

### A.2 P1(ii): day-level frequency from a window-level ACI score

Score S_δ = max_{(v,h)∈𝓡_δ} (x_h − n̂^v_h)/σ^v_h with σ > 0. Then S_δ ≤ q_δ ⇔ x_h ≤ n̂^v_h + q_δσ^v_h for all (v,h) ∈ 𝓡_δ.
If 𝓡_δ contains every (v,h) of (C1) and every tail term of (C2), then by A.1: A_δ > tol ⇒ S_δ > q_δ ⇔ err_δ = 1.
So Σ_δ 1{A_δ > tol} ≤ Σ_δ err_δ pointwise, for every sequence (deterministic).

ACI part. err_δ = 1{S_δ > q_δ}, α_{δ+1} = α_δ + γ(α − err_δ). Unrolling: Σ_{δ=d1}^{d2} err_δ = nα + (α_{d1} − α_{d2+1})/γ,
n = d2 − d1 + 1 (exact identity). Lemma 4.1 (α ∈ [−γ, 1+γ]) needs: α_δ < 0 ⇒ err_δ = 0 and α_δ > 1 ⇒ err_δ = 1. With
Q̃(β) = +∞ for β > 1 (α < 0) and S finite, err = 0 ✓; with Q̃(β) = −∞ for β < 0 (α > 1), err = 1 ✓. Hence
(1/N)Σ err ≤ α + (α_1 − α_{N+1})/(Nγ) ≤ α + (α_1 + γ)/(Nγ) ≤ α + (max{α_1, 1−α_1} + γ)/(Nγ) (one-sided Prop. 4.1);
block: Σ_block err ≤ nα + (1 + 2γ)/γ; for a block starting at day 1, ≤ nα + (α_1 + γ)/γ.
MEASURED (`/tmp/dc/chk.py`, 300 adversarial runs, γ ∈ {0.005, 0.05, 0.3, 1}): α_δ always in [−γ, 1+γ]; identity exact to 1e-6
on 15,000 random blocks; max(avg err − bound) = 0 and max(block − bound) = 0 (no violation).

Conditions I need that are not automatic:
(P-a) Q̃ on day 1 (no past scores) must be defined; any value works for the bound (I used +∞), but it must be fixed in G1.
(P-b) A_δ > tol ⇒ err_δ = 1 requires P1(i) to be AVAILABLE on every day with S_δ ≤ q_δ. In continuous operation this needs
(C3) on that day; T2/T3 depend on q_δ (ū = m̄ + q_δσ̄), so they can fail on high-q days. The shield must then switch
mechanically to a window running to the day end (A6'(a)-type). If it does not, the implication fails on those days.
(P-c) q_δ = +∞ (α_δ < 0): I find the bound with u = +∞ is ill-posed in the admission test (∞ ≤ ∞) and NOT automatically
infeasible: with u = ∞, c_k = P_inv dt/η_d (finite), so the next-state window clips iff (L−1)P_inv dt/η_d > s_max − s_min.
MEASURED: L−1 = 35, P_inv 50 kW, dt 1/12 h, η 0.95: R* = 153.5 kWh, no clip with s_max = 1000 kWh. So "R1 forces F all
day" is a parameter-dependent fact, not a consequence. Fix: define the shield to apply F all day when q_δ = +∞ (then
A_δ = 0 trivially and err_δ = 0). With that rule the derivation closes.
(P-d) The bound is about the day-level indicator of A_δ, and A_δ is measured against F0_δ started from the controller's own day-
start state. In continuous operation a policy can end day δ at s_min with A_δ ≈ 0 and push the harm into day δ+1, where both C
and F0_{δ+1} start low, so A_{δ+1} ≈ 0 too. Not a math error; a scope limit of the metric that the paper must state.
(P-e) Size: the bound is vacuous for small N unless γ is large (agrees with the open AMBER, sketch line 122).

### A.3 P2: recursive feasibility under re-issued forecasts, and the terminal condition

Definition used: recursive feasibility = if some candidate is admitted at t (state z_{t+1} with s_{t+1} ≥ R*_t − tol), then F
is admitted at t+1.

Terminal value. Under the periodic envelope ū with the generator available, c̄_φ per phase. The least fixed point of
r_φ = max(s_min, r_{φ+1} + c̄_φ) (no clip under T3) is R̄_φ = s_min + max_{j≥0} Σ_{k=φ}^{φ+j−1} c̄_k. If Σ_period c̄ ≤ 0 (T2),
S(j+P) = S(j) + Σ_period ≤ S(j), so the max is attained at j ≤ P−1, and a backward recursion over two periods from s_min gives
R̄ for every phase of the first period. If Σ_period c̄ > 0 the sup is +∞ (T2 is necessary). MEASURED: 500 random envelopes,
two-period recursion equals 50-period recursion (max diff 0) and satisfies the fixed-point equation (0 violations).
Invariance (Lemma 2 extended to an infinite periodic window): F from s ≥ R̄_φ under x ≤ ū keeps s ≥ R̄ and has no energy-limited
shortfall, forever. T1 (L ≥ d+1) makes the generator available at the window end so the window's last step and R̄ use the same
generator term.

Window shift. At t the next-state window covers t+1..t+L−1 with terminal R̄ at t+L. At t+1, F's next-state window covers
t+2..t+L with terminal at t+L+1. Old r_{t+2} ≥ new R* holds if (i) on t+2..t+L−1 the new c's are ≤ the old ones, and (ii) at
t+L: clip(R̄_{φ+1} + c_{t+L}) ≤ R̄_φ, which needs u^eff,t+1_{t+L} ≤ ū_{t+L} (generator available by T1).
Then s_{t+2} ≥ old r_{t+2} − tol ≥ R*_{new} − tol (Lemma 0, 1-Lipschitz; slack does not accumulate). C: F's m = ρ(z_t) − 1 <
rem_now, so C never rejects F. R1 for F's window: lower c's and R̄ feasible (T3) mean no new clip.

"Intersection" rule. (i) holds within a day: u^eff non-increasing in time (min over a growing set, vintages issued ≤ t).
(ii) needs the additional assumption that the effective bound beyond the window never exceeds ū, e.g. ū included in the
intersection, or vintages ≤ ū beyond L. AGREE within a day with that assumption.
Breaks at day boundaries: q_{δ+1} ≠ q_δ changes every bound and ū, and the set "vintages live on day δ+1" drops old vintages, so
u^eff can rise at ds. Recursive feasibility is then not implied across the day boundary (safety is unaffected: Step 1 of A.1).
Tolerance: F's power test is NOT an exact equality when s_{t+1} = R* − 1e-9 and the battery is energy-limited: the power deficit
is up to 1e-9·η_d/dt = 1.14e-8 kW > the 1e-9 kW test tolerance. MEASURED: un_F − U0 = 1.14e-08 kW, F power test FAIL. Effect:
the shield is "forced" and applies F, i.e. the same action, so safety is unaffected, but "F is admitted" fails at tolerance level
unless the power-test tolerance is ≥ tol_s·η_d/dt.

"Latest" rule. Counterexample (MEASURED): P_g 10, P_inv 50, dt 1, η 1, s_min 0, L−1 = 3, d = 0. Old bound 20 → R* = 30;
admitted state s = 30; F at t+1 under the old bound leaves 20; re-issue raises the bound to 40 → R*_new = 90 > 20, so F is not
admitted. Recursive feasibility FAILS under "latest" (soundness still holds if 𝓡_δ covers the old vintage, A.1).

---------------------------------------------------------------------------------------------------------------------------
## PART B. Comparison with the theory-lead's sketches (written after opening §§1-4 of `theory/P1_P2_sketch.md`)

Agreements (my derivation and the sketch reach the same step):
- P1(i): hour-varying ε is a re-reading of [pred] (sketch 59-62 = A.1 opening); day-start reset, F0_δ equality before the first
  admission, and K_t re-based on ρ₀ = ρ(z_ds) (sketch 66-69 = A.1 Steps 1-3). The K_t restatement with x_k (sketch 67) is the
  correct form; it is what A.1 Step 3 asked for.
- P1(ii): identity Σ_{d1..d2} err = nα + (α_{d1} − α_{d2+1})/γ, block bound nα + (1+2γ)/γ, one-sided Prop. 4.1, err = 0 at
  q = +∞ and err = 1 at q = −∞: identical. Vacuity table and "CP test is the evidence" (sketch 122-135): agree.
- P2(a): forced steps rely on the last admitted step's certificate; the score must cover old vintages (sketch 158-162): agree.
- P2(b) latest fails in the admission sense (sketch 169): agree; my counterexample is independent (A.3).
- P2-T / Lemma T: same closed form; sketch takes j ∈ [k, k+P], I take j ≤ P−1; equivalent because Π_{k+P} − Π_k ≤ 0.

Discrepancies (reported, not resolved):
- **D1 (substantive, P1(i)/P1(ii)/P2(a)): tail term in 𝓡_δ is too narrow.** Sketch 154-155 adds the tail term only "for the steps
  of day δ beyond the latest vintage's horizon". A certificate issued at t0 under an older vintage v(t0) uses ū at steps beyond
  v(t0)'s horizon; under "latest", a later forced step h in (horizon(v(t0)), horizon(latest)] relies on x_h ≤ ū_h, which 𝓡_δ does
  not check (only x_h ≤ u^latest_h). Then ū_h < x_h ≤ u^latest_h gives S_δ ≤ q_δ and possible shortfall: P1(i)'s link
  "A_δ > tol ⇒ err_δ = 1" fails. The same holds for the intersection rule if the minimum at h uses ū where no vintage covers h.
  The sketch's own line 195 ("which the tail term in S_δ counts") assumes the wider set. Fix options: (a) add the tail term for
  every h of day δ at which any live vintage's horizon has ended (conservative: all h ≥ the shortest live horizon); or (b) require
  every vintage's horizon to reach at least de + L (then the tail is never used inside a day). Not tested numerically by me; the
  sketch's `P2_reissue` / `P2_terminal_*` runs would not hit it if horizons always cover the window (UNVERIFIED which holds).
- **D2 (P1(ii), sketch line 97): "q = +∞ makes every window infeasible" is false in general.** With u = +∞, c_k = P_inv dt/η_d is
  finite; the window clips only if (L−1)P_inv dt/η_d > s_max − s_min. MEASURED counterexample in A.2 (P-c). Also u = ∞ makes the
  admission test ∞ ≤ ∞. Fix: a rule "q_δ = +∞ ⇒ apply F all day". With it, A_δ = 0 and err_δ = 0 hold, and the proof closes.
- **D3 (P2(b) intersection, sketch 165-168): missing window-shift assumption.** "R* non-increasing at every re-issue" plus Lemma 2
  covers steps t+2..t+L−1, but the receding window adds step t+L with the terminal moved one step. F's admission at t+1 needs
  u^eff,t+1_{t+L} ≤ ū_{t+L} (so that clip(R̄_{φ+1} + c_{t+L}) ≤ R̄_φ). Not implied by the stated rules unless ū enters the
  intersection or vintages are ≤ ū beyond L. Same addition applies to the latest-rule "exact condition" (sketch 171-172).
- **D4 (P2(b), sketch 166 and 167-168): "its power test is an equality" / "never enters forced mode" holds only up to tolerance.**
  If s_{t+1} = R* − 1e-9 kWh and the battery is energy-limited at t+1, F's power deficit can be 1e-9·η_d/dt = 1.14e-8 kW > the
  1e-9 kW test tolerance (MEASURED, A.3). The shield then forces F, i.e. the same action: safety unaffected, but the claim "0
  forced steps" is a tolerance claim. Fix: power-test tolerance ≥ (reserve tolerance)·η_d/dt, or state it.
- **D5 (P2(b)): day boundaries.** The sketch scopes "never forced" to "after its first admission on a covered day" (within a
  day), which matches A.3. It should say explicitly that recursive feasibility is not claimed across a day boundary: q_δ, ū and the
  live-vintage set all change at ds, so u^eff can rise. Also "min over vintages live on day δ (... plus those issued during the
  day)" (151-152) must read "issued ≤ t" to satisfy A2′ (causality); presumably meant, but the text admits future vintages.
- **D6 (P1(ii) hypotheses): day-dependent T2/T3.** ū = m̄ + q_δσ̄ depends on q_δ, so T2/T3 can fail on high-q days only. P1(ii)
  needs P1(i) on every covered day, so the shield must switch to a window running to the day end on those days by rule, not by
  assumption. Sketch §4 item 3 treats T2 failure as a global site property.
- **D7 (scope, not math): day accounting can hide cross-day harm.** A_δ is relative to F0_δ from the controller's own day-start
  state (sketch 32-33). A policy ending day δ at s_min shifts the cost to day δ+1, where A_{δ+1} can also be ≈ 0. The paper must
  state this or add a cross-day metric. The sketch does not mention it.

---------------------------------------------------------------------------------------------------------------------------
## PART C. Verdicts

| Item | Verdict | Reason |
|---|---|---|
| P1(i) deterministic soundness, hour-varying ε_t | **AGREE (conditional)** | Holds with one vintage per day, or with re-issue once 𝓡_δ includes the wider tail term (D1). Hour variation adds nothing. |
| P1(ii) long-run day-level bound | **AGREE (conditional)** | ACI step and finite-block bound (1+2γ)/γ exact (MEASURED, 0 violations). Conditions: D1, D2 rule fix, D6, day-1 quantile fixed at G1. Sub-claim at sketch line 97: **DISAGREE**. |
| P2(a) soundness under re-issue, both rules | **AGREE (conditional on D1)** | Old vintages must be in the score (agree); tail coverage gap D1 applies to both rules. |
| P2(b) recursive feasibility, intersection | **AGREE within a day, with a missing assumption** | Needs u^eff ≤ ū at the window's new last step (D3); exact "never forced" only up to tolerance (D4); not across days (D5). |
| P2(b) recursive feasibility, latest | **AGREE (fails)** | Independent counterexample: R*_new = 90 > s = 20 after an upward revision. |
| P2-T terminal condition T1-T3, closed form | **AGREE** | Least fixed point = two-period recursion (MEASURED, 500 envelopes, diff 0); T2 necessary, T1 aligns the generator term. |

"Proved" should not be written for P1(ii) or P2(a) until D1 and D2 are fixed in the text (and D3 for P2(b) intersection).

---------------------------------------------------------------------------------------------------------------------------
## Second pass, 2026-12-24 (after sketch §6 "Revision", script sha256 prefix `ae65b015933783ba`)

**Own re-derivation of the D1 fix (done before running the new tests).** Only day-δ certificates matter for A_δ (Part A, Step 1).
A certificate issued at t0 uses ū_h only where its bound array has no vintage value:
- latest rule: h ≥ end_{v(t0)};
- intersection rule (vintages issued ≤ t0, live on δ): h ≥ max end over those vintages.
Both thresholds are ≥ min_{v live on δ} end_v, so the tail term over h ≥ min end_v covers every ū-reliance. Under R4 the clip makes
ū relied on at every h, so the term must cover the whole day; the same holds on D6 switch days (window to the day end). This is
the revision's rule (§6.1, code `check_p1p2.py:426`). It is also minimal: before min end_v, without R4, no certificate uses ū.
The "live" set must exclude vintages superseded before ds; the code does (`live` filtered to τ ≥ the vintage live at ds).

**Tests.** (1) Re-ran `python3 -I theory/check_p1p2.py` (hash matches). All §6.9 figures reproduced (`/tmp/dc/rerun.txt`).
(2) Independent adversarial test, `/tmp/dc/d1adv.py`. It is a patched copy of the script's continuous simulator with a new
x-mode "pre_minend": x hugs every live vintage, and exceeds ū only before the shortest live horizon. Settings: 240 site-days per
cell, random κ ∈ {0.4, 0.5, 0.6}, d ∈ {1, 2}, Lv ∈ {8, 12, 20}, k ∈ {2, 4}, q_δ ∈ {0.5, 1, 2}, upward revisions, D6 on.
MEASURED results:
- Without R4, both rules: 0 days with A > τ; wide err rate 0.0. So the wide set is not over-wide here, and the start of the
  tail term at min end_v is correct.
- With R4, latest: 159 days with A > τ; 0 of them had wide err = 0; 159 had narrow err = 0.
- With R4, intersection: 151 days with A > τ; 0 of them had wide err = 0; 151 had narrow err = 0.
- So whole-day coverage under R4 is necessary, and it is sufficient.
A second mode, "rand_adv", gave a wide err rate of 1.0: every shortfall was caught, but the mode is uninformative about cost.

| Item | Status | Note |
|---|---|---|
| D1 wide tail term | **CLOSED** | Re-derived independently and tested independently (above). Requires the whole day under R4 or D6, as written. |
| D2 rule R5 (q=+∞ ⇒ F all day) | **CLOSED** | Lemma 4.1's err = 0 at α < 0 now holds by rule. Line 97 is withdrawn. Reproduced: 47/31/42 q=∞ days, 0 with A > τ or err. |
| D3 assumption A-D3 / optional R4 | **CLOSED** | P2(b) for intersection is conditional on A-D3, which nothing enforces unless R4 is on. The protocol must fix R4 on/off at G1. Reproduced: 111 vs 0 forced steps. |
| D4 tol_p = 1e-9 + TOL_S·η_d/dt | **CLOSED** | My arithmetic: tol_p = 1.24e-8 kW. Day budget with the C slack included: 288·((tol_p + 1e-9)·dt + 1e-9·η_d) = 5.95e-7 kWh < τ_A = 1e-6 kWh. The margin shrinks if dt or T change: recheck for the real data step. |
| D5 within day; vintages issued ≤ t | **CLOSED** | The text and the code agree. |
| D6 rule R6 (day-end window, s_min) | **CLOSED** | This matches A.1: no stale steps, and the wide term covers the whole day. Reproduced: 72 switch days, 0 with A > τ. |
| D7 deferred harm | **CLOSED as a limitation** | It is not bounded. A descriptive metric or a terminal-SoC target is a G1 design choice. |

**Final line.** These may be called "proved (in the simulation model, under the stated assumptions)":
- **P1(i)**;
- **P1(ii)**;
- **P2(a)**;
- **P2(b) for the intersection rule**, within a day, under A-D3 or R4, up to tol_p;
- **P2-T**.

P2(b) for the latest rule is a negative result: state it as "fails, by counterexample", not as proved. All of these are about the
algorithm as implemented in `theory/check_p1p2.py`. The `experiments/` shield still needs the code check of sketch §4 item 5.

---------------------------------------------------------------------------------------------------------------------------
## Third pass (V6c), 2026-12-24 (sketch §7; script sha256 prefix `46c9d1b067b96ebf`)

**Own re-derivation, from the statements in sketch §7 and PROTOCOL §4.3.**
- (a) The day is [12:00, 12:00). Vintages are issued at 00, 06, 12 and 18 h with a 24 h horizon [τ, τ+288). So the vintage issued
  at ds covers [ds, de) exactly, and every later vintage on the day ends after de.
  - Each certificate's window is [t0+1, de) with terminal s_min. That window lies inside the horizon of every vintage usable at t0.
    So ū is never used, 𝓡_δ needs no tail term, and no step is stale. Part A.1 then holds with (C1) alone.
  - Recursive feasibility: the window [t+2, de) keeps its terminal, and intersection makes u^eff non-increasing. The new R* is
    therefore ≤ the old r_{t+2}, and lower c's cannot create a clip.
  - F passes C. F's power test passes within tol_p. At t = de−1 the window is empty and R* = s_min.
  - **CONFIRM.**
- (b) A-D3 concerns the step a receding window adds at its far end. A fixed-end window adds none, so A-D3 is vacuous and R4 is not
  needed. **CONFIRM.**
- (c) Lemma 4.1 needs α > 1 ⇒ err = 1 (R7 books err = 1) and α < 0 ⇒ err = 0 (R5). These keep α ∈ [−γ, 1+γ], and Prop. 4.1 holds
  for the booked err.
  - The link 1{A > τ} ≤ err holds on R7 days trivially and on other days via P1(i).
  - Clause 2 needs only P1(i) under the issued bound u = n̂ (q^used = 0).
  - I agree with the reporting condition: report the ACI err rate and the issued-bound miss rate separately, and count R7 days.
  - **CONFIRM.**

**Tests.**
1. Re-ran `check_p1p2.py`; the hash matches and the V6c lines reproduce (`/tmp/dc/rerun3.txt`).
2. Independent check, `/tmp/dc/v6c.py`, written from scratch with its own recursion and F step. Over 19,886 feasible random
   cases, under the intersection rule (bounds only lowered), F started from R* − TOL_S gave 0 reserve failures, 0 new clips and
   0 power failures at tol_p. With the old 1e-9 kW tolerance it would fail 1,305 times, so D4's rule is needed.
3. Clock combinatorics on 5-min steps, counting certificate steps with no covering vintage. The design gives 0. A latency of
   ℓ steps gives ℓ uncovered steps (the first ℓ steps of the day). A missing 12:00 vintage gives 72 (until the 18:00 vintage).

**Further missing assumption / rule (new).**
- **F3:** the case where the 12:00 vintage is missing, or is late. F2 says only that a missing lead "counts as a vintage failure";
  it does not say what the shield then does.
- Proposed rule: on steps of day δ before a vintage covering [t, de) is usable, apply F (the controller then equals F0_δ, and
  nothing relies on a tail). With this rule F1 is no longer needed as an assumption: it becomes the same rule, and latency costs
  only fuel. The alternative is to declare such days unusable, pre-specified at G1.
- F1 should also say *aligned*: issue times in the same local clock as ds (no DST or time-zone offset).

**"Proved" list.** Unchanged: P1(i), P1(ii), P2(a), P2(b) under the intersection rule (within a day), and P2-T. For the
protocol's fixed-end design they hold with A-D3 vacuous, R4 off, and R7 added. This is conditional on F1 and F2, or on the F3
rule, being written into PROTOCOL before G1.

---------------------------------------------------------------------------------------------------------------------------
Protocol text check (commit e09971a), 2026-12-24: **PASS**.
What I checked: PROTOCOL.md:236-272 (§4.3), V6 (444-455), V18 (477-479), V21 (483-487) and line 67, against the third pass.
- These all match what I countersigned: the intersection rule with vintages issued ≤ t, the fixed end at de, R4 off, R1, R2, R5,
  R7 with its reporting condition, F1 (including clock alignment), F2, the F3 rule, tol_p, and C near de.
- The line references to this file (:200-202, :210, :222-223) point at the right text.
- Non-blocking note 1 (line 252): the fallback design is triggered "if F1 or F2 cannot be met". With F3 in place, an F1 failure
  costs only fuel and needs no fallback; only a systematic F2 failure (horizon < 24 h) does. Wording only.
- Non-blocking note 2 (lines 290-293): I checked the observed-α_{d1} block bound α + (α_{d1}+γ)/(nγ). It follows from the
  identity Σ err = nα + (α_{d1} − α_{d2+1})/γ and α_{d2+1} ≥ −γ (Lemma 4.1 lower half, kept by R5). It is valid.
