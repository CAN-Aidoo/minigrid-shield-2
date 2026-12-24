# Director's reading of the closest work (opened 2026-12-24 via alphaXiv full text, pages 1-11)

Paper: Nekoei, Blondin-Massé, Hassani, Chandar, Mai. "Shielded Controller Units for RL with Operational Constraints Applied to Remote
Microgrids." arXiv:2512.01046v1, 30 Nov 2025. Code: github.com/chandar-lab/SCU_RL_MicroGrid.

What it DOES (verbatim, under 25 words each):
- Setting: "a remote microgrid composed of a wind turbine, a battery and two fuel gensets" (p.5); "real data gathered from remote
  microgrids over one year" (p.6).
- Forecasts: agent "receives realistic predictions over a 30-point forecast at 15 minutes intervals, covering 7.5 hours" (p.6).
- Recovery shield: "simulating the environment with the digital twin over a 9-minute period" (p.8); "The recovery shield guarantee
  should hold irrespective of the precision of exogenous variable predictions, so they are not used here" (p.8).
- Worst case: demand and wind "rising and decreasing ... towards their historical high and low at their fastest historical rate of
  change" (p.8).
- Result: SAC agents "improving fuel efficiency by 24% for similar battery degradation" vs a deployed industry heuristic (p.10).
- Baseline heuristic "always keeps one genset on" (p.9).
- Learner: SAC with LSTMs over the forecast series; "SAC consistently outperformed PPO in this setting" (p.8).

What it does NOT do (relative to our question):
- No PV; wind only. No forecast-conditioned reserve; the shield is forecast-free by design. No learned or time-varying error bound,
  no conformal coverage. No closed-form certificate; guarantee is by rollout over 9 minutes, not over a horizon covering the episode.
  No minimality claim. No pre-registration or held-out confirmation reported.

Consequences for our design (Director's inference, to be decided at G0/G1):
1. Their win over the rule used SAC + LSTM + 7.5 h forecasts and a heuristic that always keeps one genset on; our PPO lost to
   load-following. A policy that beats the rule is plausible but needs SAC (or similar), forecast features and a fair rule.
2. Their shield is the "fair short-window rollout shield" we must compare with: reproduce its worst-case-ramp scenario on our system,
   not the generator-always-on shield of the first paper.
3. Novelty must be narrow: forecast-conditioned closed-form reserve with learned (conformal) time-varying bounds, on PV-battery-diesel
   with measured data, against this rollout shield. "First RL that beats rules in minigrids" is NOT available.

# Real-data access check (Director, 2026-12-24)
- Renewvia GitHub repo (github.com/Renewvia-Energy/minigrid-dataset, cloned, 29 files) holds scripts and docs only; the data live on
  Zenodo (doi:10.5281/zenodo.22149102). README: "Download the dataset from Zenodo into the data/ directory". The relevant table is
  `vrmgeneration.parquet` (Victron VRM telemetry). Data Dictionary.md:517-519 lists "System_overview_Genset_L1..L3" (generator power, W)
  and :465 "Generator_start_stop_Generator_state"; notes.md:67 lists "Battery SOC ... Solar Charger PV power ... System AC Consumption".
- MEASURED: zenodo.org is blocked from this workspace's shell (proxy 403). The file cannot be fetched here until the author allows
  zenodo.org in Settings > Capabilities, or downloads vrmgeneration.parquet himself and attaches it.
