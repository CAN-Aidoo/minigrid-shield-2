# Tasks
| ID | Phase | Task | Owner | Done when | Status |
|---|---|---|---|---|---|
| T1 | P0 | Literature map: lit/sources.csv, lit/landscape.md, paper/refs.bib | literature-scout | >= 25 opened sources, Threats to novelty section, every row with URL and quote | done |
| T2 | P0 | Venue options: .lab/gates/venue.md | venue-strategist | >= 5 venues with sourced CFP, review model, cost, deadline | done |
| T3 | P0 | Novelty: .lab/gates/G0_novelty.md | novelty-analyst | verdict GO/REVISE/STOP with closest prior work opened | done |
| T4 | P0 | G0 packet + charter verdict | research-director, charter-steward | packet lint-clean, charter verdict file | done (awaiting G0) |
| T5 | P1 | Theory sketches P1 (probabilistic soundness, window-level bound) and P2 (re-issued forecasts, recursive feasibility, terminal condition): theory/P1_P2_sketch.md | theory-lead | both stated with assumptions; proof sketch or explicit failure; closed-form status stated | done (closed form kept) |
| T6 | P1 | Data pipeline + available-PV reconstruction + load-censoring rule + site selection on pre-held-out dates only: experiments/data_prep.py, results/pilot/data_prep.md | simulation-engineer | reconstruction out-of-sample error reported on unflagged dev days; censoring rule; no held-out date read | done (pilot) |
| T7 | P1 | SAC timing pilot (torch CPU + SB3) on development data; Nekoei code feasibility: results/pilot/sac_timing.md | ml-systems-engineer | steps/s measured; full-grid cost estimate; Nekoei shield logic located in code | done (pilot) |
| T8 | P1 | Open Hussain 2018 and compare with R*; re-verify Costilla C-c; add zhou2026finite: lit/, theory/hussain_compare.md | literature-scout | each item opened with quote or UNVERIFIED with link | done |
| T9 | P1 | Venue re-screen against the approved question (charter condition 14) | venue-strategist | venue.md updated with changelog; page-count conflict resolved | done |
| T10 | P1 | PROTOCOL.md (nine sections) + analysis/POWER.md | protocol-architect, statistician | after T5-T8; lint clean; G1 packet | done (frozen at G1) |
| T11 | P2 | Build the scored code per PROTOCOL.md (causal pipeline, forecasters, conformal/ACI score, certificate with R5-R7/F1-F3, rollout shield W=d+1/3d, LF, CC, SAC env, CE-MPC, stress policies) and run V1-V21 on calibration/evaluation data; results/validation.json | experiment-lead (+ specialists) | all V-checks PASS or a documented FAIL with proposed deviation; code commit hash recorded for the Deviations entry | running |
| T12 | P3 | Scored runs, evaluation stage: make run-scored (192 cells, resumable) | run-worker | all 192 cells done; crash log; no held-out read | running |
