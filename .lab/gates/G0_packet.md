# G0 Question: Does the reserve certificate pay for itself on real mini-grid data? (working title)
Date: 2026-12-24   Paper class: standard (conditional on the real-data test passing before G1)   Budget used: 6/35
Decision requested: **approve the REVISED question** with conditions, edit it, or reject. No external deadline; self-set G0 target 2027-01-05.
Read these first: this file, `.lab/gates/G0_charter.md`, `.lab/gates/G0_novelty.md`, `.lab/gates/G0_director_threat.md`, `.lab/gates/venue.md`.
Charter steward verdict: see `.lab/gates/G0_charter.md` (pending at time of writing; this line is updated when it reports)
Authorship and AI use: Clement Aidoo is the sole (human) author; AI assistance is disclosed in every version.
Open alerts (verbatim from `.lab/ALERTS.md`):
- AMBER 2026-12-24 literature-scout near neighbours (Nekoei 2512.01046, Looney 2610.40078, Vemula 2611.34779) narrow the novelty claim lit/landscape.md:84
- AMBER 2026-12-24 venue-strategist follow-up must have little overlap with the predecessor letter and preprint (doi:10.31224/9162); cite and disclose .lab/gates/venue.md:21
- AMBER 2026-12-24 research-director real-data usability untested (Renewvia download, curtailed PV) lit/landscape.md:36

## Question
**As received** (verbatim from `.lab/QUESTION.md`). The Director drafted this wording from your choice of "Option 2" on 2026-12-24; please confirm it as a fair statement of intent:
> Does a closed-form, forecast-conditioned reserve certificate for learned off-grid minigrid dispatch still pay for itself when the forecast error bound is learned and time-varying, the learned policy actually beats load-following, the comparator is a fair short-window rollout shield, and the PV and load data are real?

**Revised (novelty analyst, recommended; verbatim from `.lab/gates/G0_novelty.md`):**
> On measured load and reconstructed available PV from Renewvia mini-grids, feeding a simulated battery-diesel plant at generator-to-peak-net-load ratios κ above, at and below 1, does a closed-form reserve certificate driven by re-issued day-ahead forecasts with an hour-varying, window-level adaptive conformal error bound keep the day-level avoidable-shortfall rate at or below its target α while letting a SAC dispatcher (and a certainty-equivalent MPC positive control) burn less fuel than load-following, and does it beat a re-implemented Nekoei-style 9-minute worst-case-ramp rollout shield, calibrated on the same days, only where that shield's short window cannot see the deficit (κ < 1); it is refuted if the one-sided 95% Clopper-Pearson lower bound on the held-out day-level avoidable-shortfall rate under the certificate exceeds α, if any held-out day whose realised errors stay inside the issued bounds shows an avoidable shortfall, if the certified inner policy's held-out fuel is not below load-following's for both inner policies, or if at κ < 1 the rollout shield reaches the certificate's avoidable-shortfall rate with less fuel than the certificate beyond a margin fixed at G1.

- **Why the received wording cannot stand:** it is four conditions joined by "and", with no metric for "pays for itself", no comparator named as the reference and no refutation sentence. It also assumes the learned policy beats load-following, which failed last time. And a learned (conformal) error bound makes the guarantee probabilistic, which the question does not say.
- **What the revision changes:**
  - **The design hinges on κ** (generator capacity / peak net load). At κ ≥ 1, the 9-minute rollout shield should be enough, so the certificate does not pay. At κ < 1, an evening deficit lasts longer than any short window can see, so the certificate should win.
  - **The guarantee becomes a day-level failure rate ≤ α**, checked with a Clopper-Pearson bound on held-out days, instead of "never".
  - **A certainty-equivalent MPC is added as a positive control**, so the fuel give-back is defined even if SAC loses to load-following again.
  - **The comparator is Nekoei's shield**, re-implemented from their MIT code and tuned on calibration days.
- **Expected answer:** the certificate pays only where generators are undersized (κ < 1); elsewhere the cheaper forecast-free shield suffices.
- **Positive result means:** forecasts plus a certificate are worth buying for undersized-generator minigrids, with a measured fuel price.
- **Negative results mean:**
  - **Coverage fails:** learned-bound shields need stronger calibration on real data.
  - **Certified fuel ≥ load-following:** certification erases the learning benefit at real forecast quality.
  - Either way the advice to operators changes, so the paper is publishable either way.
- **Null result means:** the two shields are indistinguishable, so forecast conditioning adds nothing on these sites.

## Novelty (G0_novelty.md): REVISE; scores new 3, matters 3, answerable 3, negative-result value 4, class fit 4
Closest prior work, and the difference:
1. **Nekoei et al. 2025** (arXiv:2512.01046, opened in full by the Director). Wind, battery and two gensets on real data. SAC beats the industry rule by 24% on fuel. Their 9-minute rollout shield ignores forecasts. No PV, no forecast-conditioned reserve, no learned bound, no closed form.
2. **Looney et al. 2026** (arXiv:2610.40078). A time-varying iff battery boundary under bounded PV and load error. The bounds are "operator-selected rather than statistically calibrated". Hourly, synthetic data, Gurobi, no learned policy.
3. **Costilla 2026** (arXiv:2610.16075). Adaptive-conformal reserve sizing on real ERCOT data, with time-average miscoverage bounds. No storage, no start delay, no learned dispatcher, no shield.
4. **Vemula 2026** (arXiv:2611.34779). A learned reserve multiplier with a conditional guarantee for residential batteries. No diesel, no forecast-error bound.

**Not claimed as new:**
- time-varying reserves;
- adaptive-conformal reserves;
- RL that beats a rule in microgrids.

**The contribution is the combination and the test:**
- a window-level conformal bound inside a closed-form battery and start-delay certificate;
- on measured minigrid PV and load;
- against a fair rollout shield;
- with κ as the factor that discriminates between the hypotheses.

**Overlap with the L-CSS letter:** L-CSS says a later paper "should have little overlap" with the letter. This paper uses new data, a new bound, new theory (P1, P2), a new comparator and new results, with no reused text or figures, and cites the letter and doi:10.31224/9162.

**Still to check:** Hussain 2018 has not been opened, and needs opening before G1. Re-search for new near neighbours before G3.

## Venue (venue.md)
- **Plan of record:** Sustainable Energy, Grids and Networks (Elsevier), on the subscription route with no fee. Condition: you open the guide for authors and resolve the risk that single-bus studies without network modelling are desk-rejected.
- **Backup:** Energy and AI, only with written confirmation of the fee waiver (Ghana is in Research4Life Group A).
- **Stretch:** IEEE Transactions on Smart Grid, decided at G2 (target 2027-02-23).
- **Format:** IEEEtran, 10 pages or fewer.

## Class, budget and resources
- **Class:** standard (three questions, two new propositions); budget 6 of 35 instances used. If the data test fails, re-run G0. Do not fall back to a synthetic note, because it would overlap the letter.
- **Compute (MEASURED):** this workspace has 2 CPU cores and 7 GB RAM. torch and stable-baselines3 are not installed yet; a SAC timing pilot is needed before G1.
- **Data (MEASURED):** the Renewvia GitHub repo holds scripts only. The data (`vrmgeneration.parquet`, generator power and state, PV charger power, AC load, battery SoC) is on Zenodo, which this workspace cannot reach yet. You chose Option A (allow zenodo.org); if that doesn't take effect, you attach the file.

## Real-data go/no-go test (before G1; thresholds fixed at G1)
These are verbatim headings from G0_novelty.md:
1. licence and access (CC BY-SA 4.0, no data-use agreement);
2. completeness (≥ 3 sites with ≥ 300 days at ≥ 95% complete, ≤ 15-minute resolution, proposed);
3. curtailment (reconstruct available PV from unflagged intervals);
4. load censoring and outages;
5. forecast inputs (site coordinates, or telemetry-only forecasters);
6. held-out size (about 59 or more site-days per cell at α = 0.05; the statistician recomputes this).

Items 1-3 failing means re-running G0.

## Validation level and risks
- **Validation:** real measured load and reconstructed PV driving a simulated plant. This is "simulation on measured data", not field validation, and the abstract will say so.
- **Ranked risks:**
  1. The data is unusable.
  2. The P2 proof (re-issued forecasts) needs an optimiser, which loses the closed form.
  3. Day-level coverage is underpowered.
  4. Reviewers see the comparator as a strawman.
  5. SAC again fails to beat load-following.
  6. Overlap with the letter.
  7. Compute.
  8. Prior work not yet opened.
- **Licences:** Renewvia data is CC BY-SA 4.0 (UNVERIFIED until downloaded). Any derived data we publish must stay CC BY-SA. Nekoei's code is MIT.
- **Dual use and ethics:** none expected. The data comes from customer meters, so check the anonymisation notes in Renewvia's notes.md.

## Decisions for the author
0. Confirm or edit the as-received wording, which was drafted for you.
1. Approve, edit or reject the revised question.
2. Accept the standard class, conditional on the data test; if the test fails, G0 is re-run.
3. Confirm the venue plan (SEGAN, Energy and AI as backup, IEEE Transactions on Smart Grid as stretch). Agree to open the SEGAN guide yourself before G3.
4. Data access: confirm zenodo.org is allowed in Settings, or attach `vrmgeneration.parquet`.

## Commands
- Approve: `/canlabs-research-os:lab-gate approve G0 <your conditions>`
- Reject: `/canlabs-research-os:lab-gate reject G0 <reason>`
