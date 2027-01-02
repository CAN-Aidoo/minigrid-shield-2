# minigrid-shield-2 v1.0.0

Sound but Costly: A Pre-Registered Simulation Test of an Adaptive-Conformal Reserve Certificate for Learned Minigrid Dispatch on Measured Data

Validation level: **simulation on measured field data only** (no field test). Not peer reviewed.

## Included
- `PROTOCOL.md`: frozen at commit 8a4c5c1 (G1, 2026-12-25) before any scored run; later changes are dated deviations.
- `experiments/`, `analysis/`, `figures/`: code, analysis, tables and figures; `results/`: stored scored runs.
- `paper/`: source and `main.pdf`.

## Result
Pre-registered verdict: **REFUTED** (clause 3, cost, at every kappa). Coverage was supported in every confirmatory cell on the held-out stage, with no shortfall on days inside the issued bounds. Certified simulated fuel was 3.14-3.95 times load-following's.

## Limits
See the Limitations section of the paper: four primary sites, one held-out season, simulated single-bus plant, reconstructed PV.

## Reproduce
`make all` rebuilds numbers, tables, figures and the PDF from the stored results.

## Licences
Code MIT. Paper text CC BY 4.0. Derived data and figures/tables derived from the Renewvia data CC BY-SA 4.0. Raw telemetry is not redistributed.
