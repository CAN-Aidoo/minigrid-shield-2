# Runbook: scored runs (P3), experiment-lead, 2026-12-25

Do not start before the Director has recorded the D4 code-freeze entry. Every command runs from the repository root.

## 1. Before the first scored run
1. Settle DP-1 to DP-4 and the readings I1-I11 (`DEVIATION_PROPOSALS.md`, `NOTES.md`). Any code change means re-running step 2.
2. Run `make validate`. The `code_sha256` in `results/validation.json` must equal the working-tree hash, which `python3 experiments/run.py --guard` prints.
3. The Director appends a dated entry to `PROTOCOL.md ## Deviations`. It must contain:
   - that hash;
   - the git commit;
   - the ID of every non-PASS check (currently **V9**, with DP-3);
   - the accepted DPs.
4. Check with `python3 experiments/run.py --guard`. It must print `D4 guard PASS`. Otherwise it lists what is missing; do not work around it.

## 2. Run
- `make run-scored` runs the guard, then `run.py --scored --all` for the evaluation stage on 2 workers.
- One cell: `python3 experiments/run.py --scored --cell <id>`.
- `python3 experiments/run.py --plan` gives 192 cells for the evaluation stage:
  - 80 T: SAC training, 5e5 steps each;
  - 32 C: c tuning;
  - 16 L: levels;
  - 64 E: evaluation.
- Phases run in the order T, C, L, E; T and E are permuted with `default_rng(1224)`.
- Outputs go under `results/raw/`:
  - `models/`;
  - `<cell>/run.json | ctune.json | levels.pkl+json | <arm>.json`;
  - `<cell>/DONE.json`, written last.
  - The log is `results/RUNLOG.md`. Every JSON carries a provenance manifest (commit, dirty flag, host, packages, code sha256 and predecessor file hashes).
- **Restart.** Re-issue the same command: cells with `DONE.json` and arms already written are skipped, so at most one cell or arm is lost.
  - Never delete a failed run's files. Reruns follow PROTOCOL §5.6 only.
- **Crash rules** are built in (§5.6):
  - SAC: same seed again, then reserve seeds 111 and 112. A (κ, d) cell with fewer than 8 valid policies is logged as insufficient.
  - Simulation: one rerun; a repeat failure exits with code 3. Then raise an AMBER, fix, record a dated deviation and rerun the arm everywhere.
- **Held-out stage:** `--stage heldout` is refused unless `.lab/gates.json` records G2 approved and `MGS2_HELDOUT_UNLOCK_POST_G2=1` is set. The held-out truth loader (C6, filter lifted) is P4b work and is not written yet.

## 3. Dry run (calibration days only; writes `results/pilot/dryrun/` only)
`make run-dryrun` takes about 140 s. It runs:
- a 3,000-step SAC stub (seed 101, κ 0.4, d 3);
- the full c-tuning procedure on it (4 primary sites, last 31 calibration operating days = 47 usable site-days, the whole ladder);
- levels for 5 calibration days of S08;
- one evaluation cell with all 16 arm types.

A second run writes nothing, which checks resumability. On the stub, no c qualifies, so c = 3 is used and reported (`none_qualified`), as specified. The rate plateaus at 0.213 for c ≥ 0.25 because r_up > N_max.

## 4. Known costs and risks
- **Budget (V20):** 28.8 h in the latest validation (34.7 h in the previous one; measured rates vary between runs) against the 36.6 h trigger.
- **Not in the V20 projection** (dry-run timings, S08, 5 days):
  - The Nekoei short-window metric now runs for every arm (§2.1).
  - The reference full-window shield (`ffref`) is about 4× slower than the other arms.
- If the first E cells show the projection will be exceeded, the §8 cut order needs a dated deviation **before the first scored run**. After that nothing may be cut, so time the first cells against the plan.
- **MPC:** κ 1.0 and 0.8 cells are likely to be flagged under §5.6 (DP-4). The MPC horizon follows DP-1 reading A pending the decision.
