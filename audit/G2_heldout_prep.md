# G2 held-out preparation audit (charter conditions 2, 3, 5)
Reproducibility Auditor (S3*), 2026-12-31 (UTC). Commit 1eb2b3b, G2 approved. Audited on the working tree (required by the brief; `git status --short` was empty before this file). `make validate` not run; unlock flag never set; held-out stage not run.

## Verdict: NOT READY
Code, equivalence, trace and closure pass. The deviation draft is stale and incomplete (check 6). The fixes are text only; no code change, so the hash stays cc2cca5d…. Nothing needs re-simulating.

## Check 1. Scope (condition 2): PASS
`git diff d7f7f62 1eb2b3b -- experiments/` (read in full), plus a per-file blob comparison of every non-pilot `.py` (22 files):
```
DIFF experiments/mgs/data.py
DIFF experiments/mgs/heldout.py      (new)
DIFF experiments/mgs/sim.py
DIFF experiments/run.py
```
- `data.py`: `allow_heldout` on `Site`, honoured only if `heldout_unlocked()`.
- `run.py`: held-out branches of `stage_days`, `cell_levels`, `cell_eval`; `trace_dir`; manifest `input_sha256`; `mgs_path` on loaded models. `d4_guard` unchanged.
- `sim.py`: trace only (check 3).
- No change to simulation maths, certificate, shields, policies, forecasters, fitting, levels or ACI logic.
- `heldout.py` calls the frozen `data_prep.prepare(src, causal=True)`, replacing only `load_dev` (wrapper) and the `HELDOUT` constant, both restored in `finally`. `build_cache`, `load_sites`, `days`, `forecaster` call `_require_unlock` -> `heldout_unlocked()`; `stage_inputs` and `boundary_check` go through `load_sites`. The forecaster uses the stored `fc.final.predict`; no fit.
- Outside `experiments/**/*.py`: `experiments/pilot/eval_detached.sh` (new since d7f7f62, evaluation runner, outside the hash) and `.gitignore` (`heldout/*.pkl`).
- Not tested here: a real held-out build (needs held-out data).

## Check 2. Equivalence (condition 3): PASS
Own script `/tmp/audit_g2/eq.py` (calls `run.cell_eval`, root `/tmp/audit_g2/root`, stored models, `c` and levels): `PYTHONDONTWRITEBYTECODE=1 python3 eq.py`.
Cell `E_evaluation_S15_k0.4_d6` (not among the four in EQUIVALENCE.md). Two earlier attempts on S13 and S07 stopped at my own assertion, before simulating, because those cells lack the chosen arms.
```
sim_s 14
SAC106|cert_aci_0.10   n 77 77 fields 33 new [] lost [] equal True 323db578c0aa3e34 323db578c0aa3e34 old_code 694be8ff new_code cc2cca5d
SAC103|roll_W18_0.05   n 77 77 fields 33 new [] lost [] equal True aa0c68221a31a4a3 aa0c68221a31a4a3 old_code 694be8ff new_code cc2cca5d
SAC105|cert_const_0.05 n 77 77 fields 33 new [] lost [] equal True 33f9526b66df488e 33f9526b66df488e old_code 694be8ff new_code cc2cca5d
```
Excluded from comparison: `ctl_time_s`, `trace*`, manifest. No MPC arm was tested by me.

## Check 3. Trace is record-only (condition 5): PASS
From the `sim.py` diff and the surrounding loop:
- The buffer is created only for `arm.shield == "cert"`. The per-step append stores existing values (`tuple(a)` copies the action) after `step()` and before the state update; it assigns nothing the loop reads and draws no random number.
- `adm`, `lvl`, `mode`, `vi` are defined on every certified path, including R5 and F3.
- `write_trace` runs after `rec` is final, only if `covered and AS`; it adds `trace_steps` and `trace_path`/`trace` and writes a file.
- Residual risk: an exception or I/O error inside `write_trace` would stop the arm. No decision or number is affected.
- Trace files under `results/raw/*/traces/`: 0. I did not re-run the synthetic clause-2 case or the overhead measurement.

## Check 4. Validation: PASS
```
validate.code_sha()                  cc2cca5d99ec7b6cb52f3106c414102b9ed18d9f420a722e6fa6eab30f4d104b
validation.json code_sha256          cc2cca5d99ec7b6cb52f3106c414102b9ed18d9f420a722e6fa6eab30f4d104b
n_pass 19, n_fail 2: v4 FAIL, v9 FAIL (all others PASS); git_commit f8c8a76, git_dirty false
v4: raises_on_heldout true, passes_dev true, unlock_without_G2_raises false, unlock_flag_set false,
    max_grid_ts 2024-08-31 23:55:00, raw_rows_read_ge_heldout 0, rows_moved... 0,
    artefacts_not_before_cal_end [], heldout_dir ['README.md']
```
`vchecks.py` v4 (lines 111-170, unchanged): the sub-test sets the flag, calls `assert_dev([HELDOUT])` on a constant timestamp and expects a refusal. With G2 approved there is none, so it cannot pass. It is the only failing sub-condition. `raw_rows_read_ge_heldout` is measured on a date-filtered read; together with the cache ending 2024-08-31 23:55, it shows no held-out row was read by v4.
Measured values differ from the G1 run only in v4 (that sub-test), v12 (`c`) and v20 (timing). V9 is unchanged. The G1 copy is byte-identical to `1c0220c:results/validation.json` (sha256 e2883601…).

## Check 5. Closure: PASS, with one note
```
find heldout -type f            heldout/README.md        (git log: 3e39995 only)
/tmp/audit_g2/dates.py          files 3652; ds/de values 201246; max 2024-08-30 12:00:00; >= 2024-09-01: 0
MGS2_HELDOUT_UNLOCK_POST_G2     unset in this shell
git grep HELDOUT_UNLOCK         no committed script or Makefile leaves it set
python3 experiments/run.py --guard    refuses: no Deviations entry with cc2cca5d…; V4, V9 not named
```
- `vchecks.py:123-129` sets the flag temporarily inside v4 and removes it in `finally`. It is frozen code and reads no data while set.
- Text mentions of dates >= 2024-09-01 are rule statements or synthetic-test logs, except `results/datacheck/` (site coverage up to 2024-12-05). That check ran before the held-out rule was fixed at G0 and says so at `DATACHECK.md:27`. These are coverage summaries, not scored records.

## Check 6. Deviation draft: FAIL
Present: old and new hashes, changed files, D1, D2-A, input hashes, equivalence evidence, V9 by name (S14), author's G2 note.
Missing or wrong:
1. Says `make validate` is not re-run. It was (2026-12-31 16:23-16:39 UTC, at f8c8a76).
2. Says the final validation is `results/validation.json` with code 694be8ff…, 20 of 21 PASS. That file now carries cc2cca5d…, 19 PASS / 2 FAIL. State that the G1 result is kept as `results/heldout_prep/validation_G1_frozen_694be8ff.json`.
3. V4 is not named. Add: V4 FAIL, only `unlock_without_G2_raises`, cannot pass once G2 is approved; `vchecks.py` unchanged; 0 held-out rows read.
4. V9: give the reason in the entry (S14 centroid shift 0.567 h against the 0.5 h limit, unchanged from G1).
5. Re-validation is a departure from D1 as approved and from charter condition 4 ("`make validate` is **not** re-run"). Record that, the reason (the D4 guard needs `validation.json` to match the tree; the guard edit was blocked), and the author's choice in the author's own words. `.lab/GATE_LOG.md` has no entry for that choice; ALERTS.md reports it second-hand.
6. Fill `<commit>` (code: f8c8a76; validation recorded at 1eb2b3b), `<how the author decided…>`, and `<auditor, date, verdict>`. Add this audit's three arms.
7. "No simulation ... code changed" should read "no simulation maths or decision logic changed", because `sim.py` is in the changed list.

**Guard weakness (do not rely on the guard for item 3):** `d4_guard` tests `k.upper() not in entry` (`experiments/run.py`). "V4" is a substring of "DV4", which the draft already contains. Appending the draft unchanged apart from the placeholders would satisfy the V4 test without naming V4:
```
entry found True  'V4' in entry True  standalone V4 False  matches ['DV4']
```
Fix the text, not the guard (a code edit would change the hash).

Not blocking: `EQUIVALENCE.md` section 6 still describes the guard as undecided.

## To reach READY TO UNLOCK
Apply items 1-7 to the draft, append it to `PROTOCOL.md` Deviations (Director), and have `python3 experiments/run.py --guard` pass. No held-out row may be read before that entry is committed.
