# Nekoei rollout shield: licence, code map, re-implementation sketch (PILOT notes, G0 condition 6 / comparator)

Source: https://github.com/chandar-lab/SCU_RL_MicroGrid, shallow clone to /tmp/nek/repo, commit 7324010711222793acf6c6d70c9e4b06973aa12d (not vendored). Paper: arXiv:2512.01046v1.
The code was read, not run. The data/ directory was not downloaded.

## Licence (verbatim from the repo)
LICENSE.md: "MIT License", "Copyright 2025 Hydro-Québec", "Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the “Software”), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions: The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software."
LICENSE-DATA.md: "The contents of the `data/` directory are licensed under the Creative Commons Attribution-NonCommercial 4.0 International License." -> do not use or release their data (G0 condition 8).

## File:line map
| What | Where |
|---|---|
| Entry: every action passes the shield | env/microgrid_controller.py:82-131 (recovery call 92-95); env/env_microgrid.py:245 |
| Recovery shield | env/microgrid_controller.py:198-249 `shield_ensure_recoverability` |
| Fallback: start next genset every step, battery max discharge (`p_grid: inf`) | env/microgrid_controller.py:209-213 |
| Window nb_steps = max_warmup + max_cooldown | env/microgrid_controller.py:215; env/genset_group.py:60-61 |
| warmup 3, cooldown 6 (steps of 1 min), so 9 | configs/config.yaml:95-99, 179-183; time_step: configs/config.yaml:32 |
| Only `stop_last` and `none` are gated; stop_last -> none, none -> start_next | env/microgrid_controller.py:217-247 |
| Failure test: balance < -0.05 kW at any rollout step | env/microgrid_controller.py:289-314 |
| Scenario 1 (worst case, reserves allowed): demand ramp up, wind drop | env/microgrid_controller.py:353-367 |
| Scenario 2 (constant, no reserves) | env/microgrid_controller.py:356-358, 368-370 |
| Rollout on a deep-copied digital twin | env/microgrid_controller.py:337-386 |
| Ramp 80 kW/min, demand cap 570 kW, wind drop 0.18 x nominal/min, floor 0, coeff 1 | configs/config.yaml:404-417 (eval copy near 808) |
| Reserve: genset overload 1.1; battery SoC 5-95% vs normal 10-90% | env/genset_controller.py:228-241; env/battery_controller.py:131-150; configs/config.yaml:62-63, 274-284 |
| Per-step balance fix (battery setpoint adjusted) | env/microgrid_controller.py:118-122, 251-268 |
| Initial-state check (8 steps) | env/microgrid_controller.py:270-287; configs/config.yaml:380-384 |
`forecast_shield` is set False in the config and no .py file reads it: the recovery shield uses no forecast.

Paper p.8 (verbatim): "Monitoring is done by simulating the environment with the digital twin over a 9-minute period, given a fallback genset orchestrator policy".
Paper p.8 (verbatim): "respectively, towards their historical high and low at their fastest historical rate of change."
Discrepancy: paper p.7 describes a 5-minute cool-down; the config has 6 (the 9-step window matches the config).

## Their logic (pseudocode)
```
SHIELD(action a):                       # 1-min steps, W = warmup + cooldown = 9
  if a.genset in {stop_last, none}:
      for candidate in [a, then a with the next safer genset command]:
          seq = [candidate] + [ (start_next, discharge=max) ] * (W-1)
          for scen in {WORST (reserves on), CONSTANT (reserves off)}:
              for i in 0..W-1:
                  WORST:    demand_i = min(demand_next + (i+1)*c*r_dem, D_max)
                            wind_i   = max(wind_next - (i+1)*c*r_wind*P_nom, wind_min)
                  CONSTANT: demand_i = demand_next; wind_i = wind_next
                  step digital twin with seq[i]; fail if balance < -0.05
  then per-step: set genset setpoint; adjust battery so that demand is met
```
`demand_next` and `wind_next` are the simulator's values for the coming step, so their shield has exact one-step knowledge.

## Re-implementation on our single-bus PV-battery-diesel plant (5-min steps)
Predecessor code to reuse (sim/reserve.py): `ff_bound`, `rollout_excess`, `ff_shield_action_literal(..., H=W)`. The predecessor forecast-free shield used the full horizon; only the window changes.
```
n_next = the same current-step net load information the certificate gets
ub_i   = min(N_max, n_next + (i+1) * c * r_up),  i = 0..W-1     # r_up = fastest net-load rise per 5 min, fitted on calibration days
SHIELD(proposal):
  for cand in [proposal, battery allowance raised, genset on, genset on at full]:
      step plant once under ub_0 with cand
      roll out "genset commanded on, full power, battery max discharge" for i = 1..W-1 under ub_i
      accept if no shortfall on any step; else next candidate
  if none passes: apply fallback (command genset on, full power)
c (conservativeness) tuned on calibration days
```
Differences to decide at G1:
- Constant scenario: with no overload and no battery reserve in our plant, it is dominated by the worst case and adds nothing.
- Their failure test counts any shortfall; `rollout_excess` counts only avoidable shortfall. Pick one and state it (and keep the predecessor's commitment check C only if the certificate has it too).
- Net load: their separate demand-up and wind-down ramps become one net-load ramp (or load-rise + PV-drop, which is more conservative).

## Mapping 1-min to 5-min: fairness issue (flag)
9 min is not a whole number of 5-min steps, and our plant has no cooldown. With start delay d = 3 steps (15 min), a window of 2 steps (10 min) never reaches generator output, so the check would be meaningless: a strawman.
Options:
1. **Proposed primary:** structural analogue, W = d + 1 steps (their window covers the longest time a genset can be blocked; ours is d), with W = 3d (their 9:3 window-to-warmup ratio) as a sensitivity. Both fitted on calibration days only.
2. Simulate both arms on a 1-min plant with interpolated data, 9-step window, warm-up 3 min: faithful, but changes the plant and d levels and invents sub-5-min behaviour.
The approved question says "9-minute worst-case-ramp rollout shield". Option 1 departs from that wording, so it needs an explicit PROTOCOL definition before G1 and possibly the author's approval.
Also: ramps measured on 5-min averages understate 1-min ramps. At W near d the shield also cannot see an evening deficit at kappa < 1; that is the hypothesis under test, so report W sensitivity to show the result is not an artefact of W.
