# Real-data go/no-go check (exploratory, pre-G1; data inspection only, no scored result)
Date 2026-12-24. Script: `experiments/data_check.py` (MIT). Input: `vrmgeneration.parquet` from doi:10.5281/zenodo.22149102, downloaded
by the author, SHA-256 aaf1534a359bc2b0ab931fcdb0c96fd5ce9884fa7ae9e92fafba4754b7736f95, 124,972,055 bytes, 2,892,743 rows, 157 columns.
Raw file is not committed (data/raw/ is gitignored). Site names replaced by codes S01-S16; the name map stays private.
Per-site table: `results/datacheck/site_summary.csv` (MEASURED).

| Item | Result | Status |
|---|---|---|
| 1 Licence/access | File obtained from the Zenodo record by the author. Licence text not yet re-read on the record page; no customer columns in this file (157 columns: battery, inverter, PV chargers/inverters, genset, AC consumption, alarms). | PARTIAL: confirm CC BY-SA 4.0 and no DUA on the record page |
| 2 Completeness | 16 sites, 2023-08-29 to 2024-12-05 (about 15 months). Native step varies by site (median 2 s to 731 s): resample to 5 or 15 min. Days with >= 95% of 15-min slots holding both load and PV: >= 300 days at 9 sites (S06 407, S07 423, S08 383, S09 430, S10 329, S12 404, S13 421, S15 403, S16 398). | PASS on the proposed threshold (>= 3 sites with >= 300 days) |
| 3 Curtailment | Proxy: share of samples with SoC >= 95%. High at several PV-only sites (S06 0.74, S10 0.77, S09 0.52, S07 0.49), low at generator sites (0.004-0.15). Available PV must be reconstructed on high-SoC intervals. | OPEN: needs the reconstruction model and its out-of-sample error (G1 threshold) |
| 4 Load censoring | Zero AC consumption is frequent at generator sites (S01 0.43, S02 0.35, S03 0.31, S16 0.30, S14 0.22) and at S12 (0.31). Zeros cluster at night (65% of samples at 02:00-05:00 at S01-S03, S16) and coincide with low SoC (median SoC 28-41% at zero load vs 52-60% otherwise). INFERENCE: these are outages or load disconnection, so measured load is censored exactly when shortfalls occur. Low-censoring sites: S06 0.002, S09 0.004, S10 0.008, S11 0.020, S08 0.037, S07 0.062. | RISK: use low-censoring sites for load, or model demand during outages; never treat zeros as true demand |
| 5 Forecast inputs | No coordinates in this file. Weather-based forecasts would need site coordinates (another table, privacy-restricted) and Open-Meteo (blocked from this workspace). | Telemetry-only forecasters as primary (persistence, smart persistence, gradient boosting) |
| 6 Held-out size | 9 sites x last 3 months gives roughly 9 x 90 = 810 site-days before exclusions | likely sufficient; statistician to size at G1 |

Other facts (MEASURED): generators are logged at 6 sites (S01, S02, S03, S04, S14, S16) with genset power present in 0.02-0.05 of samples;
max genset power 15.7-27.7 kW against load p99 14-21 kW at those sites, so these real systems sit near kappa = 1. Loads are small (mean 0.4-7.9 kW).
This supports the design choice in the revised question: measured load and reconstructed PV drive a simulated battery-diesel plant whose
generator size (kappa) is a design factor, rather than relying on each site's own generator.

Verdict (Director, for G0): real data SURVIVES (items 2 and 6 pass; 1 needs a licence re-read), with two conditions that move into the
protocol: a validated available-PV reconstruction (item 3) and a load-censoring rule (item 4), using low-censoring sites for primary results.

## Corrections (2026-12-24, after the P1 pipeline)
- The logger clock jumps on 2024-03-11 at all sites (earlier stamps need +3 h at S05-S13, S15, +1 h at the others; inferred, see
  results/pilot/data_prep.md). The hour-of-day pattern of zero load above ("02:00-05:00") was computed without this correction and is approximate.
- This check ran before the held-out rule (all timestamps >= 2024-09-01) was fixed at G0, so its site summaries include held-out dates.
  It computed only counts, completeness, zero-load shares, SoC shares and maxima; no model was fitted. Disclosed in PROTOCOL.md.
