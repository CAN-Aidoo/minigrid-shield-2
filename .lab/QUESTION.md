# Research question
Does a closed-form, forecast-conditioned reserve certificate for learned off-grid minigrid dispatch still pay for itself when the forecast error bound is learned and time-varying, the learned policy actually beats load-following, the comparator is a fair short-window rollout shield, and the PV and load data are real?

Author (accountable): Clement Aidoo
Date: 2026-12-24
Class: standard (tentative; the charter steward and G0 may change it to note)

Wording note: the author chose "Option 2: Minigrid, part 2: does the certificate pay off with a real forecaster?" in chat on 2026-12-24
from a list the Director wrote; the four sub-points (learned/time-varying bounds, a policy that beats the rule, a fair rollout-shield
comparison, real PV/load data) are the Director's, taken from the Future-work section of the first paper
(minigrid-shield paper/extended/main_ext.tex:1032-1035). The author must confirm or edit this sentence at G0.

Context: Follow-up to minigrid-shield (extended preprint doi:10.31224/9162; code and data doi:10.5281/zenodo.25422336; letter about to be
submitted to IEEE Control Systems Letters). That study found the certificate sound in simulation (0 failures in about 400,000 certified
episodes per stage) but the learned PPO policy saved no fuel against load-following (so the give-back ratio G was undefined), the
forecast-free comparator kept the generator on all day (near-structural), and certification cost grew sharply with the error bound
(about 546 vs 258 L/day at epsilon = 92 kW). Prior CANLABS work: P5 (doi:10.31224/8603) and P7 (doi:10.31224/8685), closed-form shields
for learned controllers in manipulation.
Resources: cloud workspace with 2 CPU cores, no GPU; network limited to package registries and GitHub (huggingface.co and
api.crossref.org blocked; WebFetch/WebSearch available). Author's laptop: Ryzen 5 5500U, 8 GB RAM, Windows. No funding, no hardware.
Gaps: no deadline or venue wish stated; no co-authors stated (single author assumed); real minigrid PV/load/forecast data availability
unknown (P0 must check open datasets and licences); GitHub repo CAN-Aidoo/minigrid-shield-2 not yet created by the author.

## Approved question (G0, 2026-12-24; source: .lab/gates/G0_novelty.md, "Revision 2026-12-24")
"On measured load and reconstructed available PV from Renewvia mini-grids, feeding a simulated battery-diesel plant at generator-to-peak-net-load ratios κ above, at and below 1, does a closed-form reserve certificate driven by re-issued day-ahead forecasts with an hour-varying, window-level adaptive conformal error bound keep the day-level avoidable-shortfall rate at or below its target α while letting a SAC dispatcher (and a certainty-equivalent MPC positive control) burn less fuel than load-following, and does it beat a re-implemented Nekoei-style 9-minute worst-case-ramp rollout shield, calibrated on the same days, only where that shield's short window cannot see the deficit (κ < 1); it is refuted if the one-sided 95% Clopper-Pearson lower bound on the held-out day-level avoidable-shortfall rate under the certificate exceeds α, if any held-out day whose realised errors stay inside the issued bounds shows an avoidable shortfall, if neither certified inner policy's held-out fuel is below load-following's, or if at κ < 1 the rollout shield reaches the certificate's avoidable-shortfall rate with less fuel than the certificate beyond a margin fixed at G1; the 'only where' part is refuted if at κ ≥ 1 the certificate has fewer avoidable-shortfall days than the rollout shield at no more fuel beyond the same margin."
