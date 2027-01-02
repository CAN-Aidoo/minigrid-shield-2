<!-- banner: assets/banner.png (made at release) -->
# Sound but Costly: A Pre-Registered Simulation Test of an Adaptive-Conformal Reserve Certificate for Learned Minigrid Dispatch on Measured Data

**No, on the pre-registered rule (verdict: REFUTED): the reserve certificate kept avoidable shortfalls within target in simulation, but neither certified dispatcher burned less simulated fuel than load-following.**

Clement Aidoo, CANLABS · Paper: TBD (author uploads) · Code and data: TBD (author uploads) · Validation level: simulation on measured field data only (no field test)

## What this is
We ask whether a closed-form battery-reserve certificate, driven by day-ahead forecasts with an adaptive conformal error bound, can keep a learned minigrid dispatcher within its avoidable-shortfall target while burning less fuel than load-following, and how it compares with a short-window rollout shield. Under a protocol frozen before any scored run, measured load and reconstructed PV from four Renewvia sites drive a simulated battery-diesel plant, with a held-out confirmatory stage. The coverage question was supported in every confirmatory cell, but certified simulated fuel was 3.14-3.95 times load-following's, so the approved question is refuted on cost (`analysis/RESULTS.md`).

## Reproduce
```bash
make all        # rebuilds numbers, tables, figures and paper/main.pdf from the stored scored results

Pinned Python dependencies: `pip install -r experiments/requirements.txt` (versions as in PROTOCOL.md §3).
```
Needs Python 3 (NumPy, SciPy, pandas, Matplotlib) and a LaTeX install with `latexmk` and IEEEtran. It does not re-run the scored experiments (`make experiments`).

Preregistration: `PROTOCOL.md` frozen at commit 8a4c5c1 (G1, 2026-12-25) before any results were produced.

## Cite
See `CITATION.cff`.

## Licence
Code: MIT (`LICENSE`). Paper text: CC BY 4.0. Figures and tables that plot or tabulate results derived from the Renewvia data: CC BY-SA 4.0 (share-alike), like the derived data.
Data: the raw Renewvia telemetry is not redistributed here; it is available from the source under CC BY-SA 4.0. Every data file in this repository derived from it (for example `analysis/derived/`, `results/`) is shared under **CC BY-SA 4.0** (share-alike), with attribution to Renewvia Energy; see `paper/refs.bib` entry `selby2026highfrequency`.
