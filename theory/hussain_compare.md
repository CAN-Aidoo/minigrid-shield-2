# Hussain, Bui and Kim 2018 versus the reserve certificate R* (literature-scout, 2026-12-24)

**Verdict: R* generalises Eq. (13) in a restricted special case and differs from it in general. G0 re-run trigger: NO.**
Hussain does not give this reserve with calibrated or learned bounds.

## 1. What was opened
- SOURCED: A. Hussain, V.-H. Bui, H.-M. Kim, "A Proactive and Survivability-Constrained Operation Strategy for Enhancing Resilience of
  Microgrids Using Energy Storage System," IEEE Access 6:75495-75507, doi:10.1109/ACCESS.2018.2883418. Publisher PDF, 13 pages,
  supplied by the author in an earlier session: `/mnt/user-data/uploads/e74bfd32-A_Proactive_and_Survivability-Constrained_Operation_Strategy_for_Enhancing_Resilience_of_Microgrids_Using_Energy_Storage_System.pdf`
  (read this task with pdftotext; pp. 75499, 75500, 75503 also checked as page images). Page 1 restricts republication: do not commit the PDF.
- Also tried: https://openaccess.library.uitm.edu.my/Record/doaj-f3b2f04b0d364f6f9967353b6a56bcdc/Description (metadata and summary only);
  https://ieeexplore.ieee.org/document/8546726/ (WebFetch returned an empty page; alphaXiv got a robot check; curl refused by proxy).
  Proxy also refused doi.org, Semantic Scholar, Crossref, OpenAlex and CORE.
- Predecessor: `/home/claude/minigrid-shield/paper/extended/main_ext.tex`, the R* subsection (`sec:rstar`; it is in the Method section,
  not Sec. III), and `/home/claude/minigrid-shield/.lab/gates/G0_addendum_hussain.md`.

## 2. Eq. (12) and Eq. (13), exact LaTeX (p. 75500)
```latex
NL^{c}_{x,t}=\begin{cases}0 & \text{if } P^{xcl}_t<P^{xr}_t\\ P^{xcl}_t-P^{xr}_t & \text{else}\end{cases}\quad\forall t \tag{12}

SoC^{res}_{n,x,t}\ge\begin{cases}
SoC^{\min}_x+\left(100/P^{cap}_x\right)\cdot\sum\limits_{t}^{t+n}NL^{c}_{x,t} & \forall t\le T-n\\[4pt]
SoC^{\min}_x+\left(100/P^{cap}_x\right)\cdot\sum\limits_{t}^{T}NL^{c}_{x,t} & \forall t>T-n
\end{cases} \tag{13}
```
The paper reuses t as start and summation index. As printed, limits t to t+n are inclusive, so there are **n+1 terms**, although the
text says "n intervals".

Abstract quote: "These resiliency cuts can assure the survivability of critical loads for n intervals after the occurrence of an event."

## 3. Assumptions and dependence on forecasts and error bounds
- Grid-connected hybrid AC/DC microgrid, pre-disturbance mode; "scheduling horizon is 24 hours (one day) with a time step of 1 hour".
- The battery alone carries net critical load. No generator term appears in (13), although the microgrid has diesel and fuel-cell units.
- No efficiency or power limit inside (13) (both appear elsewhere, e.g. (9)-(11)). SoC is in percent of capacity.
- n: "the latter method is used in this study to determine the value of n", i.e. operator-chosen, then checked for feasibility by the
  resilience constraint index (14)-(15). Simulations use n = 3.
- Net load: P^{xcl} and P^{xr} are critical load and renewable power; Algorithm 1 takes "critical load and renewable output information",
  and the discussion of n refers to forecast values.
- Error bounds: (13) contains none. Uncertainty enters through a budgeted polyhedral set (16)-(20) in a two-step adaptive robust
  optimisation. Settings are fixed by hand: "maximum deviation bound is set as 0.25 and 0.15 for renewables and loads"; budget 24.
  UNVERIFIED: whether (12)-(13) are recomputed with the revealed worst-case values; the paper does not state it.
- No calibration, conformal method, learned bound or coverage guarantee was found in the 13 pages.

## 4. Comparison with R*
R* (predecessor): c_k from D_k = u_k - P_g 1[k >= rho], u_k = forecast + eps, capped at P_inv, divided by eta_d (surplus credited at
eta_c); R* = s_min + max_{0<=j<=H} sum_{k<j} c_k on a feasible window.

**Reduction (INFERENCE, derived from the two formulas).** R* equals (13) in energy units when all hold: no generator credit (P_g = 0);
eps = 0; eta_d = 1; time step 1 h; 0 <= D_k <= P_inv at every step; no clipping at s_max; H = n+1 (printed limits), truncated at T.

**Where they differ.**
| Point | Eq. (13) | R* |
|---|---|---|
| PV surplus | step clipped to zero | surplus credited; with P_g = 0, eps = 0, R* <= Hussain's bound |
| Generator | none | credited after start delay d |
| Forecast error | none in the cut | +eps per step in the cut (new study: hour-varying eps_t, conformal) |
| Window | n chosen by operator | full forecast window, max over partial sums |
| Losses, inverter | none in the cut | eta_d, eta_c, P_inv, plus condition C |
| Use | MILP scheduling constraint | shield on a learned dispatcher |
| Guarantee | stated survivability for n intervals | soundness theorem; new study adds window-level coverage |

## 5. G0 trigger
**NO.** The condition is that Hussain "already gives the same reserve with calibrated bounds". It gives neither calibrated bounds nor the
same reserve outside the restricted case. The paper must keep presenting R* as a generalisation of this cut and of sequent-peak
sizing, not as a new formula.

## 6. Wording problems found in the predecessor letter/preprint text (for the author; not edited)
1. `main_ext.tex` `sec:rstar` uses "a window of n steps" and sum_{k<n}. Eq. (13) as printed has n+1 terms.
2. The same paragraph omits the conditions D_k <= P_inv and no clipping at s_max, both needed for the equality.
3. Its related-work line "uncertainty is handled by a robust dispatch outside the cut" is a reading; the paper does not say so outright.
