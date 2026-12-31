# Held-out preparation: equivalence evidence (D1, D2 option A, audit Issue 2)
Experiment Lead, 2026-12-31 (UTC). Repository at 1c0220c plus the uncommitted changes listed in section 1. G2 approved 2026-12-31
(`.lab/gates.json`). **Nothing held out was read, loaded or listed. The unlock variable `MGS2_HELDOUT_UNLOCK_POST_G2` was never
set (every script asserts it is unset). The held-out stage was not run. `make validate` was not run.** All re-simulation output
went to `/tmp/eqcheck/`. No file in `results/raw/`, `analysis/`, `PROTOCOL.md` or `.lab/gates.json` was written.
Scripts: `results/heldout_prep/scripts/`. Logs (verbatim output): `results/heldout_prep/logs/`. Full diff: `results/heldout_prep/code_changes.diff`.

## 0. Code hashes (freeze method, MEASURED)
Freeze method (`experiments/validate.py` `code_sha()`, re-implemented independently in `scripts/codesha.py`): sha256 over the
sorted `experiments/**/*.py`, each file adding its repository-relative path (UTF-8) and then its raw bytes; paths containing
`/pilot/` or `__pycache__` are excluded.
```
$ python3 scripts/codesha.py <tree>
d7f7f62 tree (git archive):   694be8ffbbe1f2a2f812a44997b4cec5418e6278c86d18e04ba1d3ca890e2fae 21 files
HEAD 1c0220c tree:            694be8ffbbe1f2a2f812a44997b4cec5418e6278c86d18e04ba1d3ca890e2fae 21 files
working tree (new code):      cc2cca5d99ec7b6cb52f3106c414102b9ed18d9f420a722e6fa6eab30f4d104b 22 files
validate.code_sha() on the working tree: cc2cca5d99ec7b6cb52f3106c414102b9ed18d9f420a722e6fa6eab30f4d104b (`logs/newsha.log`)
```
**Old 694be8ff… → new cc2cca5d…** (22 files: the 21 frozen files plus `mgs/heldout.py`).

## 1. File-by-file diff of experiments/ against d7f7f62 (charter condition 2)
`git diff --stat d7f7f62 -- experiments/` plus untracked files, and a per-file sha256 of every hashed file (`logs/filediff.log`):
| File | Status | What changed |
|---|---|---|
| `mgs/heldout.py` | NEW | D1 loader: `build_cache` runs the frozen `data_prep.prepare(src, causal=True)` with only the cutoff `data_prep.HELDOUT` lifted (read filter raised, grid end = midnight after the last row; restored afterwards), writes `heldout/sites_heldout_v3.pkl`; `load_sites`, `days` (ds ≥ 2024-09-01 12:00), `forecaster` (frozen final model issues the held-out vintages; stored vintages kept; no refit), `stage_inputs`, `boundary_check` (diagnostic). Every entry point requires `heldout_unlocked()`. |
| `mgs/data.py` | changed (+3/−2) | `Site(..., allow_heldout=False)`: the hard assert `ts[-1] < HELDOUT` is waived only if `allow_heldout` AND `heldout_unlocked()`. Default path unchanged. |
| `mgs/sim.py` | changed (+40) | D2 option A: per-step buffer of raw references on certified arms only (`Arm.trace`, `Arm.trace_dir`); after the day's record is final, `write_trace` runs only if `covered` and `AS` (A > τ_A) and adds `trace_steps` and `trace_path` (or an inline `trace` if no directory). No computed quantity, RNG draw or control decision is touched. |
| `run.py` | changed (+59/−8) | D1: `stage_days(..., "heldout")` returns `heldout.days(site)` after `heldout_guard()` (the GuardError stub is gone); `cell_levels` and `cell_eval` swap in the held-out Site and forecaster (frozen artefacts) when stage is heldout, after `heldout_guard()`. D2: `cell_eval` sets `arm.trace_dir = <cell>/traces`. Issue 2: `manifest()` gains `input_sha256` (hash method, artefact cache, data cache, SAC model files used, held-out cache on the held-out stage); `load_models` records each model path. |
| 18 other hashed files | byte-identical | `data_prep.py`, `validate.py`, `provenance.py`, `data_check.py`, `mgs/{__init__,config,conformal,fit,forecast,mpc,plant,policies,reserve,rollout,sacenv,vchecks}.py`, `tests/*.py` |
| `pilot/eval_detached.sh` | changed since d7f7f62 | not by this task (committed 51155d0 → 69d8722 by the Director, audit Check 1); outside the hash |

The changes are confined to the loader, the trace logging and the manifest hashes. **Not changed: the D4 guard
(`run.py` `d4_guard`)**, see section 6.

## 2. Equivalence on stored evaluation-stage arms (charter condition 3)
Command: `python3 scripts/eq_run.py` (2 min 55 s), then `python3 scripts/eq_compare.py`. `eq_run.py` calls the real
`run.cell_eval` with root `/tmp/eqcheck/root`, the stored SAC models, `c` (`ctune.json`) and levels (`levels.pkl`) read from
`results/raw`; unsampled arms get placeholder files there so `cell_eval` skips them. Sample (fixed in the script; rule: 4 E cells,
3 primary sites + 1 pool site, all 4 κ, both d, every arm family of 4.1 at least once incl. the RNG stress arm).
Compared: the whole file (`cell`, `arm`, every record field) after JSON load; excluded only the manifest (new `input_sha256`;
time/load/git fields differ by nature), the wall-time field `ctl_time_s` and the new optional `trace_*` fields. No stored arm had
new record fields (none had a clause-2 case).

| E cell | arm | days | fields | records equal | sha256(stripped records) old = new |
|---|---|---|---|---|---|
| E_evaluation_S06_k1.2_d6 | SAC101\|cert_aci_0.10 | 88 | 32 | yes | fb6dfb0fdad806d8 = fb6dfb0fdad806d8 |
| E_evaluation_S06_k1.2_d6 | never_on\|cert_aci_0.10 | 88 | 32 | yes | fb14878a874da759 = fb14878a874da759 |
| E_evaluation_S06_k1.2_d6 | random\|cert_aci_0.10 | 88 | 32 | yes | 6d141426fb978856 = 6d141426fb978856 |
| E_evaluation_S06_k1.2_d6 | LF | 88 | 32 | yes | e87ba147c14dac02 = e87ba147c14dac02 |
| E_evaluation_S06_k1.2_d6 | F | 88 | 32 | yes | 2dfa6e73e522d24a = 2dfa6e73e522d24a |
| E_evaluation_S12_k0.4_d3 | SAC105\|none | 54 | 32 | yes | 9d72cce04984f12f = 9d72cce04984f12f |
| E_evaluation_S12_k0.4_d3 | SAC105\|roll_W4_0.10 | 54 | 32 | yes | 6b5ff3192b38f01b = 6b5ff3192b38f01b |
| E_evaluation_S12_k0.4_d3 | SAC103\|cert_split_0.05 | 54 | 32 | yes | fbe4ad17541e3205 = fbe4ad17541e3205 |
| E_evaluation_S12_k0.4_d3 | CC | 54 | 32 | yes | e79436c20c91ee9d = e79436c20c91ee9d |
| E_evaluation_S12_k0.4_d3 | MPC\|cert_aci_0.10 (MPC: tolerance check only) | 14 | 32 | yes | 07506da75c966b5f = 07506da75c966b5f |
| E_evaluation_S08_k1.0_d3 | SAC110\|cert_aci_0.10 | 43 | 32 | yes | d1a2b877e661779d = d1a2b877e661779d |
| E_evaluation_S08_k1.0_d3 | SAC102\|ffref | 43 | 32 | yes | b5d1694a5ce3354e = b5d1694a5ce3354e |
| E_evaluation_S08_k1.0_d3 | SAC107\|none | 43 | 32 | yes | 3eb57166dd55241d = 3eb57166dd55241d |
| E_evaluation_S08_k1.0_d3 | SAC104\|cert_const_0.10 | 43 | 32 | yes | 26570f0cbc391f00 = 26570f0cbc391f00 |
| E_evaluation_S09_k0.8_d6 | SAC104\|cert_aci_0.05 | 86 | 32 | yes | 718a30ea9a572c19 = 718a30ea9a572c19 |
| E_evaluation_S09_k0.8_d6 | LF | 86 | 32 | yes | 6f19cfcc59b0df03 = 6f19cfcc59b0df03 |

**Result: 16 of 16 arms equal (15 deterministic + 1 MPC).** MPC: the 5 s limit is wall time (DV4), so the MPC arm is a tolerance
check only; it happened to reproduce exactly here, which is not guaranteed and is not claimed as bit-reproducibility.

## 3. D2 trace: synthetic cases and overhead
`python3 scripts/trace_test.py` (`logs/trace_test.log`), S06, κ 0.4, d 6, `never_on|cert_aci_0.10`, real levels, /tmp only:
- **Real τ_A, 4 days:** every day covered, AS = 0; no trace field, no file (record-only, nothing written without a case).
- **τ_A monkeypatched to −1 kWh in the test process:** 4 covered days count as cases, so 4 trace files are written, with `trace_path` and
  `trace_steps` in each record; every other record field equals the unpatched run (only AS changes); trace sums match the record
  (Σ unserved·dt = U, Σ fuel = fuel_raw within 1e-9, last s_next = s_de, 288 steps); `trace_dir=None` gives the same trace inline.
  **PASS.** These days have U = 0, so `trace_steps` is empty.
- **Toy plant (truth load ×1.5/×2/×3, real levels, real τ_A):** 0 cases. The certificate fell back as designed. This is reported, not a failure of the trace.
- **Toy certificate (q = 0, S = 0, so "covered" by construction; load ×1.5; real τ_A):** a real clause-2 case, with A = U = 0.167 kWh > τ_A
  and 24 shortfall steps starting at step 175. The trace was written and is consistent. **PASS.**
  `{"ds": "2024-06-01 12:00:00", "A": 0.1671107698261887, "U": 0.1671107698261887, "U_F0": 0.0, "tau_A": 1e-06, "trace_path": "../../../tmp/eqcheck/traces/toyq0_1.5_never_on__cert_aci_0.10__2024-06-01.json", "n_shortfall_steps": 24, "first_steps": [175, 176, 177, 178, 179, 180, 181, 182], "first_shortfall_row": {"j": 175, "i": 80095, "s": 1.4882444980777039, "on": true, "rem": 1, "inner_cmd": 0.0, "inner_gf": 0.0, "inner_bc": 1.0, "cmd": true, "gf": 1.0, "bc": 1.0, "admitted": false, "level": 3, "load": 0.363, "pv": 0.0, "x": 0.363, "u_eff": 0.23472454442629223, "unserved_kW": 0.26011160191395516, "fuel_L": 0.006174095999999903, "started": 0, "s_next": 1.4792191999999806}, "sum_unserved_kWh": 0.1671107698261887, "consistent": true}`

Overhead (`python3 scripts/overhead.py`, SAC101|cert_aci_0.10, S06, κ 1.2, d 6, 88 days, 3 alternating reps):
`{"days": 88, "steps": 25344, "on_s": [4.32, 4.047, 4.026], "off_s": [4.078, 4.117, 4.035], "median_on": 4.047, "median_off": 4.078, "overhead_pct": -0.76, "overhead_us_per_step": -1.23, "records_equal_on_vs_off": true}`
The first version converted values on every step and cost 5.0% (7.9 µs/step). It was replaced before the final run by a buffer of
raw references, converted only in `write_trace`. The final cost is within noise. Records are identical with tracing on and off.

## 4. Audit Issue 2: manifest hashes
**Hash method** (stored in every manifest as `input_sha256.hash_method`): sha256 (Python hashlib) over the file's raw bytes, read
in 1 MiB chunks, lowercase hex (`mgs.data.file_sha256`), memoised per process on (absolute path, size, mtime_ns). Fields:
`artefact_cache` (`/tmp/mgs2_cache/artefacts_v3.pkl`), `data_cache` (`sites_v3.pkl`), `sac_models` {repo-relative path:
sha256} for every SAC model file the run used (T: the model written; C: the 5 tuning models; E: the arm's model; others empty),
and on the held-out stage `heldout_data_cache`. All 16 re-simulated manifests carry code cc2cca5d… and `input_sha256`.
An independent `sha256sum` matches the manifest values (`logs/manifest_hash.log`):
```
artefacts_v3.pkl  c598c398c553f09d9b55ea5c56d428fac1cadf6b1ee9e7005c3b86d7af5860ce
sites_v3.pkl      511d6dd3de1b96be970c646dd5f2d7fbc98435adf0c1ac1d92509f5e079900db
results/raw/models/sac_k1.2_d6_s101.zip  251a0d8622ee9179e1b070cf3e52fe9e40c94704c3a34c050f6cba7cd4734251
```
Cache mtimes are unchanged (artefacts 2026-12-25 00:54:27, sites 00:39:52), so nothing was rebuilt.

## 5. D1 loader: lock tests (real repo) and a synthetic build
Lock, with G2 approved and the flag unset (`python3 scripts/guard_test.py`; every call raises before any data access):
```
gates G2 approved, flag unset -> heldout_unlocked(): False
refused: run.heldout_guard() -> GuardError refusing held-out stage: G2 not approved in .lab/gates.json or the unlock flag is unset
refused: run.stage_days(<any site>, 'heldout') -> GuardError refusing held-out stage: G2 not approved in .lab/gates.json or the unlock flag is unset
refused: heldout.build_cache() -> HeldoutError build_cache: held-out stage locked (G2 approved in .lab/gates.json AND MGS2_HELDOUT_UNLOCK_POST_G2=1 needed)
refused: heldout.load_sites() -> HeldoutError load_sites: held-out stage locked (G2 approved in .lab/gates.json AND MGS2_HELDOUT_UNLOCK_POST_G2=1 needed)
refused: heldout.days(<site>) -> HeldoutError days: held-out stage locked (G2 approved in .lab/gates.json AND MGS2_HELDOUT_UNLOCK_POST_G2=1 needed)
refused: heldout.forecaster(...) -> HeldoutError forecaster: held-out stage locked (G2 approved in .lab/gates.json AND MGS2_HELDOUT_UNLOCK_POST_G2=1 needed)
refused: run.cell_levels(L_heldout_S06_a0.1) -> GuardError refusing held-out stage: G2 not approved in .lab/gates.json or the unlock flag is unset
heldout/ listing unchanged (names only): ['README.md']
/tmp/eqcheck/ho_should_not_exist exists: False
```
Synthetic build (`python3 -I scripts/toy_loader_test.py`). It uses a generated 16-site parquet in /tmp, a separate `MGS2_CACHE`, and the
unlock check patched to True **inside that process only**. No real data file is opened.
```
(a) grid_end 2024-10-13 00:00:00 last_row 2024-10-12 23:45:00
(b) restored: True 2024-09-01 00:00:00
(c) dev grid end 2024-08-31 23:55:00 | held-out grid end 2024-10-12 23:55:00 | same t0 True | causal x_c equal on dev range True | truth x equal on dev range True | rows >= 2024-09-01 in held-out build 12096
    held-out days 41 first 2024-09-01 12:00:00 last 2024-10-11 12:00:00 | any < 2024-09-01 12:00: False
(d) stored vintages kept True | new vintages 168 first new issue 2024-09-01 00:00:00 | all new issues >= 2024-09-01 True | dev vintage recomputed from held-out build equal True | fc.site still dev True
```
Shown: the filter is lifted (12,096 rows ≥ 2024-09-01 at one site). The constant is restored. Held-out days start at 2024-09-01 12:00.
The causal series of the held-out build equals the development build on the development range. The frozen final model issues only issues ≥ 2024-09-01, and an
evaluation-range vintage recomputed from the held-out build equals the stored one.

## 6. What still blocks unlocking (not done here, by design)
1. **D4 guard refuses the new code** (`python3 experiments/run.py --guard`, `logs/d4_guard.log`): `validation.json` carries 694be8ff…,
   and PROTOCOL has no entry with cc2cca5d…. Charter condition 4 says the dated deviation entry "points the D4 guard at the new hash",
   and `make validate` must not be re-run. The current guard requires `validation.json` hash == working tree, so an entry alone will not
   pass. I drafted a guard change (accept the validated hash if the same dated entry names it), but auto mode blocked it as
   weakening an oversight control. **The Director or the author must decide how the guard is satisfied.** Options: (a) approve that guard
   edit; (b) a separate frozen-hash record that the author adds. Any guard change is a further code change, and the hash changes again.
2. The deviation entry (draft: `DEVIATION_DRAFT.md`) must be appended by the Director, and the auditor must check this file before the unlock (condition 4).
3. `heldout/` is not gitignored. The held-out build writes a derived-data pickle there (`sites_heldout_v3.pkl`, about 60-70 MB expected,
   ASSUMED from `sites_v3.pkl` 56 MB). Add `heldout/*.pkl` to `.gitignore` before the run (data licence, Charter item 1).
4. Minor, reporting only: `levels.json` `alpha_first_day` for an `L_heldout` cell reads `aci.hist[0]`, which is the first
   *evaluation* day, because the state is continued. α_{d1} must be taken from the held-out levels or `tables/aci_eval.csv`, as condition 6 says.
5. After the unlock, run `heldout.boundary_check(code, dev_site)` once per site and record it. The causal difference should be 0. The truth may differ near
   2024-08-31 (two-sided windows, C6, disclosed).
