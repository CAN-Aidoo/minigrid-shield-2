# Literature landscape, G0 (literature-scout, 2026-12-24)

Sources: `sources.csv` (opened level per row), BibTeX: `../paper/refs.bib`. "No work found" means not found by the searches logged below, not proof of absence. Lines marked (inference) are the scout's reading, not a source claim.

## Angle 1: shielded / safe RL for microgrid dispatch
- [nekoei2025shielded] + [nekoei2025code]. Comparator to reproduce. Remote microgrid: wind, 672 kWh / 600 kW battery, two 440 kW gensets (400 nominal), 3-min warm-up, 5-min cool-down, 30-min minimum run, one year of real data, SoC 10-90%. SAC, 1e5 steps, 10 seeds; test is the first 10 days of Feb-Nov. Reported 24% fuel reduction against an industry heuristic. Forecasts go to the agent only, not the shield.
- Exact recovery-shield method (paper section 4.3 and code commit 73240107): digital-twin rollout of 9 minutes in 1-min steps with a fallback orchestrator (Start). Two scenarios: (1) demand ramps up and wind ramps down at the fastest historical rate, with genset and battery reserves usable; (2) constant demand and wind, no reserve. A predicted negative balance replaces the genset action with the least different recoverable one; battery setpoint is also adjusted. Code: `shield_ensure_recoverability` turns stop_last into none and none into start_next; horizon = max warm-up + max cool-down (8); tolerance -0.05; conservativeness coefficient 1, wind drop step 0.18, demand increase step 80 (test_env.ipynb).
- It certifies short-window balance recoverability, a weaker property than a full-window reserve floor (inference). Matching the property is needed for a fair comparison (inference).
- Code is MIT, data CC BY-NC 4.0; wind and demand only, no PV. Data were not downloaded.
- [kim2026backup] places model predictive shielding among backup safety filters. [salazar2027physics] is a review naming comparability of safety claims and missing field validation as open issues.

## Angle 2: learned / time-varying error bounds
- [gibbs2021adaptive] guarantees long-run coverage frequency, not per-step coverage. [angelopoulos2023conformal] is the control-theoretic extension (abstract only).
- [mandiwana2026conformal]: rural microgrid GHI, hourly NASA POWER; daytime 90% coverage fell to about 0.81 until day/night calibration restored about 0.90. Its reserve use is illustrative only.
- [gangwar2026climate], [abdullah2026transfer]: snippet only.
- (inference) A conformal bound turns a hard certificate into a statistical one. The claim must be worded as "sound whenever the realised error is inside the bound", with the violation rate measured separately, per step and per window.

## Angle 3: reserve sizing
- [looney2026readiness]: budgeted uncertainty sets, backward DP, time-varying battery boundary that is necessary and sufficient; bounds chosen by the operator; synthetic data; hourly.
- [costilla2026adaptive]: adaptive conformal reserve requirements, ERCOT, no battery or off-grid.
- [vemula2026adaptive]: PPO outputs a reserve multiplier; grid-connected residential outage backup.
- [stratigakos2026decision] learns uncertainty-set shape and calibrates size. [nair2026multiobjective], [micangeli2026hybrid]: sizing background.

## Angle 4: safety filters with learned uncertainty
- [zhou2026adaptive] (CBF with adaptive conformal quantile intervals), [huriot2026safe] (soft, not hard, guarantee), [liu2025approximate] (imitation of MPC for microgrid energy management, with constraint tightening and a projection layer). None of these abstracts addresses conformal reserve certification for diesel mini-grids.

## Angle 5: does learned dispatch beat rules?
- [sage2025economic]: vanilla SAC/PPO failed; learning from rule-based demonstrations let SAC beat the demonstrator (grid-connected arbitrage).
- [guo2025autogrid]: mixed; cheaper than the rule in one synthetic case, costlier in another.
- [costa2026study]: isolated microgrid; PPO not clearly better, predictive strategy best (first part of article read).
- [nekoei2025shielded] is the positive case. [saleptsis2026decision]: forecast accuracy and decision quality are not monotonically related.
- (inference) Beating load-following is not assured. Fix the criterion in the protocol and consider demonstrations. [henri2020pymgrid] is a candidate simulator (abstract only).

## Angle 6: datasets (nothing downloaded)

## Datasets

| Candidate | Resolution / length | Country | PV + load measured? | Licence | Access |
|---|---|---|---|---|---|
| Renewvia [selby2026highfrequency, renewvia2026repo] | VRM ~1 min, Aug 2023-Dec 2024, 16 sites; meters 15 min 2018-2025 | Kenya, Nigeria | Yes (PV inverter/charger power, AC load, genset, SoC) | CC BY-SA 4.0 | Zenodo "Open", ~72 GB total; VRM file ~125 MB; download not tested |
| Myanmar PV-BESS [zinlin2026field] | 5 min; Sep 2024 or Sep 2025 to Aug 2026 | Myanmar | Yes; two ~50 kWp sites, not an isolated diesel mini-grid | CC BY 4.0 | Zenodo open, ~113 MB |
| SCU remote microgrid [nekoei2025code] | 1 year | Canada (Hydro-Québec code) | Wind + load, no PV | CC BY-NC 4.0 | Hosted off GitHub; not reached |
| Tanzania load [mendeley2026tanzania] | UNVERIFIED | Tanzania | Load in amperes, no PV | CC BY-NC 3.0 | Mendeley; download not tested |
| Ghana irradiance [worldbank2024ghana] | two years; step UNVERIFIED | Ghana | Irradiance only | CC BY 4.0 | energydata.info; not tested |
| Ausgrid [ausgrid2026solar] | UNVERIFIED for this use | Australia, grid-connected | Household solar and load | UNVERIFIED | UNVERIFIED |
| SHS [perriment2025understanding] | hourly-derived | sub-Saharan Africa | Home systems, not mini-grid | UNVERIFIED | UNVERIFIED |
| Modelled: [pvgis2026hourly, pvgis2026usage, nsrdb2026api, stevanato2026archetypes, jimoh2025dataset, asiamah2026global] | hourly or finer | various | No (modelled) | see rows | open pages |
| [makanju2024load] | UNVERIFIED | Nigeria | UNVERIFIED (27 kB, no description) | see page | open record |

Notes on Renewvia: README says 23 sites (an earlier reading of the record said 24). PV is split over several columns; some are stored as text; timestamps are local. (inference) Measured PV is probably curtailed when the battery is full, so it is not available PV; this needs a plan before preregistration. A fork of the repository was seen describing access through a data-use agreement, which conflicts with the open record; confirm on download. No forecasts are included.

No measured Ghana mini-grid PV+load series was found.

## Angle 7: forecasts
- [openmeteo2026previous], [openmeteo2026licence]: archived forecasts, mostly from January 2024, CC BY 4.0. This would overlap Renewvia telemetry for calendar 2024 (inference). No load forecasts.
- [lauret2024combining]: persistence is best up to 45 min. [khan2026explainable]: many studies report no reference forecast. Persistence and smart persistence should be baselines.

## Angle 8: reserve descendants
- Hussain 2018 (sequent-peak resiliency cuts), inherited from the predecessor, could NOT be re-opened in this task, so it has no row here. Re-verify before citing.
- [boakye2026commitment]: forecast-driven MILP beats a reactive rule; synthetic demand; no certificate.

## Angle 9: near-neighbour search
No opened paper combines conformal/learned bounds with a shield or reserve certificate for an off-grid diesel microgrid. Nearest: looney, vemula, costilla, mandiwana.

## Closest works
| Key | What it does | Setting | Does NOT do |
|---|---|---|---|
| nekoei2025shielded | shielded RL, rollout recovery shield | remote wind-diesel-battery, real data | PV, forecast-conditioned reserve, learned bounds, closed form |
| looney2026readiness | iff battery readiness boundary | military pre-islanding, synthetic | learned bounds, learned policy, rollout comparator |
| vemula2026adaptive | learned reserve multiplier, conditional guarantee | residential grid-connected | diesel off-grid, conformal error bound, minigrid data |
| costilla2026adaptive | adaptive conformal reserve sizing | bulk grid | battery certificate, policy, off-grid |
| mandiwana2026conformal | conformal GHI intervals | rural South Africa | dispatch, guarantee |

## Gap
No opened work joins: learned time-varying error bounds, a closed-form reserve certificate, a learned policy that beats load-following, a fair rollout-shield comparator, and measured PV and load, for off-grid diesel mini-grids.

Design cautions for G0 (inference):
1. Conformal/ACI coverage is marginal or time-averaged; the certificate becomes conditional or probabilistic.
2. The predecessor theory assumes a fixed forecast and a window covering the episode; re-issued forecasts or time-varying bounds need a new or extended proof.
3. The Nekoei shield certifies a weaker, short-window property; compare on matched properties and report both.
4. The learned policy may not beat load-following; pre-state what happens then.
5. The data test (does Renewvia VRM give usable PV, load and genset series?) should come before the protocol is frozen.

## Threats to novelty
1. **nekoei2025shielded** (most threatening), https://arxiv.org/abs/2512.01046. DOES: learned policy that beats a deployed-style heuristic on real remote-microgrid data with a safety shield that needs no forecast. This directly challenges "does the certificate pay for itself". DOES NOT: handle PV, condition reserve on forecasts, learn error bounds, or give a closed form.
2. **looney2026readiness**, https://arxiv.org/abs/2610.40078. DOES: necessary-and-sufficient time-varying battery boundary under bounded PV/load error, with a cost premium. DOES NOT: learn the bounds, use a learned policy, use real data, compare with a rollout shield, give a closed form, or model sub-hourly generator start.
3. **vemula2026adaptive**, https://arxiv.org/abs/2611.34779. DOES: RL with an adaptive reserve and a conditional energy/power sufficiency guarantee. DOES NOT: address diesel off-grid dispatch, a conformal forecast-error bound, a rollout shield or measured mini-grid data. costilla2026adaptive is a close fourth on learned bounds.

Verdict: no source found that already answers the question (no RED). AMBER: near neighbours above; "first" claims should be narrow.

## Not reached
- https://zenodo.org/records/4993641 (fetch failed twice)
- Hussain et al. 2018, IEEE Access, doi 10.1109/ACCESS.2018.2883418 (publisher redirect blocked)
- https://homerenergy.com/docs/knowledgebase/article/dispatch-strategy/ , https://www.pecanstreet.org/dataport/ , https://data.open-power-system-data.org/household_data/ (fetch needed a permission that was not answered in time; not retried)
- Hugging Face data for the SCU repository (unreachable from the shell)

## Search log (all 2026-12-24)
| Route | Query | Hits |
|---|---|---|
| alphaXiv discover | conformal + safety filter / battery / microgrid shield, 2025+ | 14 |
| alphaXiv discover | conformal PV/load forecasting | 17 |
| alphaXiv discover | RL vs load-following / cycle charging diesel | 13 |
| alphaXiv discover | robust / chance-constrained off-grid reserve sizing, 2024+ | 11 |
| alphaXiv discover | safety filters / robust MPC with adaptive conformal | 16 |
| alphaXiv discover | conformal battery reserve, islanded | 14 |
| alphaXiv discover | what made RL beat rule-based dispatch | 12 |
| alphaXiv discover | predictive shielding rollout | 15 |
| WebSearch | open mini-grid data (1/5-min Africa; Kenya, Nigeria, Tanzania, Ghana; PVGIS, Ausgrid, Pecan, energydata.info, NSRDB); Open-Meteo previous runs; intra-hour persistence; conformal reserve RL safety layer; reserve floor until diesel start; Hussain descendants | hit counts not recorded |
