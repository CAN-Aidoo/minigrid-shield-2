# P4 reproducibility audit: evaluation stage, before G2

Auditor: reproducibility-auditor (S3*), CANLABS Research OS. Date: 2026-12-27 (UTC). Repository: `/home/claude/minigrid-shield-2`
at commit `319cd335d784d7ae949489f2252a0f324fcb8f86` (working tree clean except this file). Clean checkouts used for every
re-run: `git worktree add --detach /tmp/audit_recompute/wt_<c> <c>` for c = d7f7f62, daaf815, 319cd33. Scripts and logs:
`/tmp/audit_recompute/` (codesha.py, scan.py, commit_sha.py, complete.py, rebuild_art.py, determinism*.py, recompute.py,
retrain.py and their `.out`/`.log` files). Boundary: raw measurements of the scored cells are taken as given except where I
re-simulated them (check 4/5). Nothing outside `audit/` and `/tmp/` was written (see "Side effects" at the end).

## Verdict: **PASS WITH ISSUES**

The evaluation-stage results are reproducible and clean for the G2 decision: frozen code in every manifest, no scored result
before G1 or the freeze, no held-out row read, all 192 cells and every PROTOCOL 4.1 arm present, re-run analysis byte-identical,
and my independent recomputation from `results/raw` matches every checked number in `analysis/tables` and `paper/numbers.tex`.
No FATAL finding; no RED alert. One MAJOR issue (`make all` cannot reproduce the paper as wired) and several MINOR ones.
The issues do not make the G2 decision unsafe; the MAJOR one must be fixed before G3/G4.

---

## Check 1: Code freeze — PASS (with MINOR scope notes)

**Hash definition.** The freeze entry (PROTOCOL.md:675) states the hash but not its method. The method is
`experiments/validate.py:35-41` `code_sha()`: sha256 over sorted `experiments/**/*.py` (relative path + bytes), excluding
`/pilot/` and `__pycache__`. `run.py:53-68` (D4 guard) refuses a scored invocation if the working-tree hash differs from the
freeze entry and `results/validation.json`.

**Recomputed independently** (`/tmp/audit_recompute/codesha.py`, own implementation):
```
working tree:  694be8ffbbe1f2a2f812a44997b4cec5418e6278c86d18e04ba1d3ca890e2fae 21 files
d7f7f62:       694be8ff...0fae 21 files     daaf815: 694be8ff...0fae     319cd33: 694be8ff...0fae
git diff --stat d7f7f62 319cd33 -- experiments/  ->  experiments/pilot/eval_detached.sh | 13 + (outside the hash)
```
**Manifests** (`scan.py`): 3,232 manifests (T 80 `run.json`, C 32 `ctune.json`, L 16 `levels.json`, E 3,104 arm JSONs):
`code_sha256 != frozen: 0`; `data_sha256 != aaf1534a...: 0`; one predecessor-hash set; one pip-freeze set; Python 3.13.18; host `vm`.

**git_dirty: True** in 3,204 of 3,232 manifests. To find what was dirty I recomputed the code hash from the committed tree of
each of the 36 distinct `git_commit` values in the manifests and listed the files the next commit touched (`commit_sha.py`):
all 36 commits hash to 694be8ff (`codesha_ok`), and the next commit touched only `results/RUNLOG.md` and `results/raw/`, once
also `.lab/ALERTS.md` and `experiments/pilot/eval_detached.sh` (51155d0 → 69d8722). Because each manifest's working-tree hash
also equals 694be8ff, the dirty files were never experiment code: they were the uncommitted run outputs and logs. **Does not
matter.** `eval_detached.sh` only orchestrates `run.py --guard` and `run.py --scored --cell <id>` (D4 guard on every cell).

**Inputs outside the hash** (MINOR, see Issue 2): fitted artefacts are cached in `/tmp/mgs2_cache/artefacts_v3.pkl`
(`experiments/mgs/fit.py:78-100`, keyed only by `ART_VERSION = 3`), written 2026-12-25 00:54 UTC, i.e. *before* the fitting code
was first committed (96953b9, 01:30) and before the freeze. I rebuilt the artefacts with the frozen code into a separate cache
(`rebuild_art.py`, `MGS2_CACHE=/tmp/audit_recompute/cache`, 142 s): **bit-identical** for all 8 sites (sizing N_L/N_net/N_max/r_up,
const/split levels, σ table, both calibration score arrays, max |Δ| = 0.0) and κ_low = 0.4 in both. The data cache
`sites_v3.pkl` records `data_prep_sha256 = 171a89e8...` = sha256 of the frozen `experiments/data_prep.py` (loader rebuilds on a
mismatch, `data.py:196-198`). SAC model files are not hashed in any manifest; all 80 have exactly one commit and mtimes within
120 s of their T manifest time (0 exceptions), and an independent retrain is reported under Check 5.

## Check 2: Timing — PASS

```
8a4c5c1  2026-12-25 00:26:40  PROTOCOL frozen (G1 commit; gates.json G1 approved 00:26:50Z)
daaf815  2026-12-25 13:22:55  code-freeze entry appended
d3df955  2026-12-25 13:23:29  "P3: scored runs started" (touches .lab only)
RUNLOG   2026-12-25T13:23:59  first "scored invocation ... code 694be8ff..., 192 cells"
manifests: earliest 2026-12-25T13:42:30 (T) ... latest 2026-12-27T20:58:27 (E)
  T 13:42:30 .. 12-26 04:18:05 | C 04:29:03 .. 07:32:30 | L 07:32:35 .. 08:06:17 | E 08:06:36 .. 12-27 20:58:27
first commit containing results/raw: 8fab35e 2026-12-25 15:34:12
git merge-base --is-ancestor daaf815 <c>: true for all 36 manifest commits; 8a4c5c1 is an ancestor of daaf815
```
No scored result predates G1 or the freeze. The fitted artefacts (00:54) postdate G1 and are calibration-only quantities, not
scored results (Check 3).

## Check 3: Held-out closure — PASS

- **Code paths.** Every parquet read on the scored path filters at read time: `experiments/data_prep.py:53`
  `filters=[("timestamp_local", "<", HELDOUT)]` with asserts at :54, :83 (after the clock shift) and :357; `mgs/data.py:41-42`
  raises `HeldoutError`; `data.py:158` asserts the cache index < 2024-09-01; `vchecks.py:140` (V4) reads with the same filter.
  `run.py:265-270` refuses the held-out stage (G2 not approved, unlock env flag `MGS2_HELDOUT_UNLOCK_POST_G2` unset; the held-out
  loader is not implemented). `experiments/data_check.py:14` (P0) read all dates before G0; disclosed (PROTOCOL.md:181, AMBER
  2026-12-24) and filtered since dab2870 (pre-G1); not on the scored path. `analysis/analyse.py` reads only `results/raw`; it
  `exec_module`s `analysis/power.py`, whose `main()` is behind `if __name__ == "__main__"` (power.py:645), so no data is read.
- **Data actually used.** `/tmp/mgs2_cache/sites_v3.pkl`: last 5-min slot 2024-08-31 23:55 for all 16 sites (`< heldout: True`).
- **Records.** 198,208 day records in 3,104 arm files: latest operating-day start 2024-08-30 12:00 (ends 2024-08-31 12:00);
  0 records outside [2024-06-01 12:00, 2024-08-31 12:00) (`complete.py`).
- **heldout/.** Contains only `README.md` (153 B, mtime 2026-12-24 15:56, one commit 3e39995). Atimes are **not reliable**
  evidence: the filesystem is mounted `relatime` (`findmnt`), and `README.md` atime 2026-12-26 16:50 only shows the README was
  read (by a listing or check), not data. Held-out data are rows of the parquet, so the read filter and cache contents above are
  the evidence, not atimes.

## Check 4: Completeness — PASS

`complete.py` against `run.py:plan()` and PROTOCOL 4.1:
```
cells: C 32, E 64, L 16, T 80 = 192; cells without DONE: []; leftover .tmp files: []
T/C/L/E missing [] extra []; T cells with reserve seed or failure: []; models: 80
E arm files: 3104 (= 32 primary x 85|85 + 32 pool x 12), records: 198208, problems: 0
```
Every E cell has exactly the PROTOCOL 4.1 arm set (primary d 3: 10 seeds × {none, cert ACI 0.10, cert ACI 0.05, roll W=d+1 0.10}
+ seeds 101-105 × {const ×2 α, split ×2 α, roll W=3d ×2 α, roll W=d+1 0.05, ffref} + LF, F, CC, MPC|none, MPC|cert; d 6 the same
with never-on and random under cert ACI 0.10 instead of MPC; pool sites 10 × cert ACI 0.05 + LF + F). Every arm's day list equals
`evaluation_days(site)` (MPC: the first 14), and `manifest.days` agrees. Usable days: S06 88, S08 43, S12 54, S15 77 (262);
S07 85, S09 86, S10 39, S13 16 (pool 488). Each L cell covers the same days, with `alpha_first_day = α`. No cell, arm, seed or
site-day was cut.

**Restarts.** 13 E cells were resumed after interruptions (RUNLOG "n arms written (85 total)" with n < total, e.g.
S15 k1.2 d3 9/85, S06 k0.4 d3 23/85, S13 k0.4 d6 8/12). The unit of restart is the arm: `run.py:atomic_json` writes each arm file
via `os.replace` after a complete `simulate()`, so no arm file can mix partial runs (0 `.tmp` leftovers). Different arms of one
cell come from different invocations of the same frozen code. That is equivalent to one run only if the arms are deterministic,
so I re-simulated six arms from scratch (`determinism_arms.py`, frozen code, rebuilt artefacts, stored models, levels and c):
```
E_evaluation_S15_k1.2_d3 LF                   77/77 records, non-timing field diffs 0
E_evaluation_S15_k1.2_d3 SAC101|cert_aci_0.10 77/77, 0      E_evaluation_S15_k1.2_d3 SAC103|roll_W4_0.10 77/77, 0
E_evaluation_S06_k0.4_d3 SAC107|cert_aci_0.10 88/88, 0      E_evaluation_S08_k0.8_d6 random|cert_aci_0.10 43/43, 0
E_evaluation_S13_k0.4_d6 SAC110|cert_aci_0.05 16/16, 0      (ctl_time_s is wall time and excluded)
```
The policy-free levels also re-derive exactly: L S06 and S08, α 0.10 ACI, 0 differing days of 88 and 43 (S08 includes R5 days).
MPC arms are not bit-reproducible by design (5 s wall-time HiGHS limit; DV4), but each MPC file is one complete run (Issue 4).

## Check 5: Analysis reproducibility — PASS

**Fresh-shell re-run** in the clean worktree of 319cd33:
`env -i PATH=/usr/bin:/bin HOME=$HOME python3 analysis/analyse.py` → `analyse.py: done (0 anomalies; clause-2 count 0)`, 16 s.
`git status` afterwards: only `paper/numbers.tex` modified; `git diff`: only line 1 (the GENERATED header: committed
"2026-12-27T22:25:12Z from commit 6819b75-dirty" vs "...22:31:15Z from commit 319cd33"). All `analysis/tables/*`, `RESULTS.md`,
`EXPLORATORY.md` byte-identical. A second run gave identical outputs again (`diff -r` empty).

**Independent recomputation** (`/tmp/audit_recompute/recompute.py`; reads `results/raw/E_*` JSON only; own CP, DEFF, unions, means;
no import of `analysis/`, `mgs/` or labnum):

| Quantity | Mine | numbers.tex raw / tables | Match |
|---|---|---|---|
| (a) Q1 SAC κ 1.2 α 0.10 primary: k / n | 4 / 262 | 4 / 262 | yes |
| DEFF (m = 65.5, φ = 0.371) | 2.151018 | 2.1510176036 | yes |
| eff-n CP UB / LB | 0.049097 / 0.002473 | 0.0490967536 / 0.0024732744 | yes |
| raw CP UB; decision | 0.034595; supported | 0.0345945957; supported | yes |
| Q1 SAC κ 0.4: k / n; eff UB | 0 / 262; 0.024295 | 0 / 262; 0.0242949436 | yes |
| Q1 MPC (every κ): k / n; DEFF; eff UB | 0 / 56; 2.045691; 0.103659 → inconclusive | 0 / 56; 2.0456905366; 0.1036592739; inconclusive | yes |
| Q1 pool α 0.05 κ 1.2/1.0/0.8/0.4: k / n | 2, 4, 3, 3 / 488 | 2, 4, 3, 3 / 488 | yes |
| (b) clause 2: covered (recomputed as S ≤ q_used or R5) ∧ A > τ_A | 0 of 104,240 certified run-days; `covered` field mismatches 0 | `\qOneEvalCoveredShortfalls` 0; 104240 | yes |
| (c) Q2 MPC κ 1.2 mean Δ^LF; % LF | 19.664101353478834; 288.48 | 19.664101353478834; 288.48 | yes |
| Q2 SAC κ 0.8 mean Δ^LF; % LF | 13.539821907334376; 253.50 | 13.539821907334378; 253.50 | yes (1e-16) |
| (d) Q3 κ 0.8 Δr; ΔF; m | 0.108778626; 8.827728332; 0.267052617 | 0.10877862595; 8.82772833196; 0.2670526171 | yes |
| Q3 κ 0.8 AS run-days cert / roll; union | 13 / 583; 4 / 70 | 13 / 583; 4 / 70 (q3_eval.csv) | yes |

Also matched (same script): Q2 SAC κ 1.2 15.20684, MPC κ 0.4 10.21183; Q3 Δr/ΔF/m at κ 1.2, 1.0, 0.4 (0.08149/8.39963/0.31329;
0.07595/5.86866/0.29219; 0.14370/5.75589/0.19540). Bootstrap bounds were not re-derived by me; every Q2/Q3 decision is far from
its threshold (Q2 p_boot = 1.0 in all 8 tests, 95% CIs entirely above 0; Q3 UB(F_cert − F_roll) ≥ 6.07 L vs m ≤ 0.31 L), so no
plausible bootstrap variant changes a decision.

**Training determinism** (one representative stochastic stage, procedure step 6): `retrain.py` retrains T_k1.2_d3_s101 (5e5 steps,
frozen code) and compares all policy tensors with `results/raw/models/sac_k1.2_d3_s101.zip`. Result: see the addendum at the end.

## Check 6: Protocol fidelity — PASS (readings documented; none changes a decision)

Spot-checked `analysis/analyse.py` against PROTOCOL 5.1-5.4:
- **CP** (`:133-147`): exact beta quantiles, one-sided 95%, applied to (k/DEFF, n/DEFF) for both sides (decision 8 option B),
  `q1_decide :165-168`: supported if eff UB ≤ α, refuted if eff LB > α, else inconclusive. As written.
- **DEFF** (`:149-155`): 1 + 2 Σ_{k<m} (1 − k/m) φ^k with ρ = 0, φ = max(0.371, φ̂_dev) (φ̂_dev 0.0921 primary α 0.10, 0.0131 pool
  α 0.05: floor binds). As written.
- **Bootstrap** (`:311-345`, q2 `:606-668`, q3 `:706-772`): seeds resampled with replacement (10 or 5) × circular MBB of site-days within
  each site, block 7, B = 10,000, `default_rng(20261224)`, same indices for every arm, p = (1 + #{D* ≥ 0})/(B + 1). As written.
- **Holm over 8** (`:171-181`, `:651-662`): step-down over the 4 κ × {SAC, MPC} certified fuel_adj tests, familywise 0.05; κ cell
  supported iff ≥ 1 class Holm-significant. As written.
- **Bonferroni over 4** (`BONF = 1 − 0.05/4`, `:65`, `:732`): bounds at 0.0125/0.9875. As written.
- **Margin** (`:740`): m = 0.05 × mean LF fuel_adj per site-day of the κ cell. **Q3 table** (`:747-759`): κ < 1 supported = AS better
  ∧ UB(F_cert − F_roll) < m; refuted = roll observed count ≤ cert's ∧ UB(F_roll − F_cert) < −m; κ ≥ 1 "only where" refuted = AS better
  ∧ UB(F_cert − F_roll) < m. Matches PROTOCOL 5.4 and 2.3 verbatim.

Readings the text does not fix (all disclosed in `analysis/RESULTS.md` "Readings"; decision impact checked):
| Reading | Where | Decision changes? |
|---|---|---|
| R-a DEFF block m = n / sites (65.5, 61, 14); alternatives exact-unequal and max block computed | q1_eval.csv `dec_deff_exact`, `dec_deff_mmax` | No (all equal) |
| `int(round(m))` in DEFF uses banker's rounding; for m = 65.5 it sums k ≤ 65 (= k < m); a half-integer m ending in even.5 would drop the last term | analyse.py:153 | No (φ^64 ≈ 1e-28) |
| R-b φ̂_dev calendar-adjacent vs usable-sequence pairs | `dec_phi_sequence` | No (both < 0.371) |
| R-c Q3 observed count = run-days (primary) vs union days | `reading_changes_decision` | No |
| R-d MBB over usable-day sequence ignoring calendar gaps | — | No (decisions far from thresholds) |
| m uses LF pooled over d ∈ {3, 6} and fuel_adj (text: "mean LF fuel per site-day of the same κ cell") | analyse.py:601-603, 740 | No (UB ΔF ≥ 6.07 vs m ≤ 0.31) |
| R-f MPC 5.6 flag aggregated per κ × arm (per-site shown too) | mpc_eval.csv | Flags only |
| MPC Q2 bootstrap uses its own 14-day index set (needed: different day set) | analyse.py:321 | No |

Protocol-level notes (not analysis departures): MPC Q1 cells (n = 56) cannot be "supported" at the evaluation stage whatever k
(eff UB at k = 0 = 0.1037 > 0.10; existing AMBER); "CE-MPC Q3 contrasts: secondary" (PROTOCOL 5.4) has no MPC × rollout arm in the
4.1 grid, so it is not computable (internal protocol inconsistency, MINOR); the κ ≥ 1 label "no advantage detected" is the
protocol's wording although the certificate has significantly fewer AS days there (LB Δr 0.049, 0.041 > 0) and fails on fuel;
RESULTS.md says so. The paper-writer must keep that explanation.

## Check 7: `make all` feasibility — FAIL as wired (MAJOR, Issue 1); `make analysis` PASS; `make check` PASS only with CANLABS_OS

What `make all` (= `validate experiments analysis figures paper`) would do here:
1. `validate`: `experiments/validate.py` runs V1-V21 on development data (~17.3 min per the freeze entry; data/raw parquet is
   present) and **overwrites `results/validation.json`** (validate.py:20, :161). V12(c) depends on wall time (failed on 2 of 3 runs
   of the same code, DV4), so a re-run can turn the recorded PASS into a FAIL that the freeze entry does not name, after which the
   D4 guard (`run.py:69-71`) would refuse any later scored invocation.
2. `experiments`: `python3 experiments/run.py` with no flag **exits 1** (measured in the clean worktree:
   `nothing to do: use --plan, --guard, --dry-run or --scored`, `exit=1`), so make stops here. The scored runs (`make run-scored`,
   ~2 days measured) are not part of `all`. `analysis`, `figures` and `paper` are never reached.
3. If run separately: `analysis` works (below); `figures`: `figures/` is empty, so a no-op; `paper`: `latexmk` is installed and
   `paper/main.tex` exists (not run).

Measured (clean worktree, `env -i PATH=/usr/bin:/bin HOME=$HOME`):
```
make analysis  -> exit 0; "analyse.py: done (0 anomalies; clause-2 count 0)"; only numbers.tex header line changed
make check     -> exit 2; python3: can't open file '/root/.claude/plugins/canlabs-research-os/tools/labcheck.py'
CANLABS_OS=/home/claude/canlabs-research-os make check -> exit 0:
  OK lab-files ok | OK alerts ok | OK budget 17/35 instances (standard) | OK owners 21 paths owned | OK verbatim ...
  OK sources 46 sources, 43 BibTeX entries | OK numbers 165 generated macros | OK timeline ok | 0 error(s), 0 warning(s)
```
Honest statement: the headline numbers reproduce from the committed raw results with `make analysis`; a from-scratch
reproduction needs `make validate` (which mutates a frozen record), `make run-scored` (about 2 days on 2 cores), then
`make analysis`. `make all` as written does neither.

---

## Issues, ranked

| # | Severity | Issue | Evidence (file:line) | Owner | Changes a G2 decision? |
|---|---|---|---|---|---|
| 1 | MAJOR | `make all` cannot reproduce the paper: the `experiments` target runs `run.py` without a flag (exit 1), and `validate` overwrites the frozen `results/validation.json` with a wall-time-dependent re-run (V12(c)). `make check` fails on the default plugin path. CLAUDE.md promises "Reproduce everything with `make all`" | Makefile:4,6,9,12; experiments/run.py:463-464; experiments/validate.py:20,161 | Director (Makefile has no owner in .lab/OWNERS.md) with experiment-lead | No (numbers reproduce via `make analysis`); fix before G3/G4 |
| 2 | MINOR | Code-freeze hash scope covers `experiments/**/*.py` only: the fitted-artefact cache (built 00:54 by then-uncommitted code, keyed by `ART_VERSION` only), SAC model zips and the data cache are not hashed in manifests; the freeze entry does not state the hash method. Mitigated here: artefacts rebuilt bit-identical, data-cache hash = frozen data_prep.py, 80 models committed once with matching mtimes | experiments/mgs/fit.py:18,78-100; experiments/run.py:125-132; PROTOCOL.md:675 | experiment-lead | No. Before the held-out stage, add artefact and model sha256 to manifests |
| 3 | MINOR | `git_dirty: True` in 3,204/3,232 manifests without the dirty file list; I had to reconstruct it from git (results/raw + RUNLOG only) | experiments/provenance.py:20 | experiment-lead | No. Record `git status --porcelain` paths in the manifest |
| 4 | MINOR | MPC arms are not bit-reproducible (5 s wall-time solver limit; 7.2-33.6% limit hits flagged under 5.6). Disclosed (DV4, AMBER 2026-12-27) | experiments/mgs/mpc.py; analysis/tables/mpc_eval.csv | experiment-lead / statistician | No (MPC Q1 inconclusive by design; Q2 MPC far above LF) |
| 5 | MINOR | Eval-phase restarts are recorded only in commit messages, not in `results/RUNLOG.md` (training restarts are); resumed cells are identifiable only by "n arms written (85 total)" | results/RUNLOG.md | run-worker / experiment-lead | No (6 arms re-simulated bit-identical) |
| 6 | MINOR | Readings R-a…R-f and the m pooling over d are analyst choices the protocol does not fix; banker's rounding in DEFF's term count | analysis/analyse.py:17-28,153,601-603 | statistician | No (alternatives computed, none flips) |
| 7 | MINOR | PROTOCOL 5.4 asks for "CE-MPC Q3 contrasts" that the 4.1 grid cannot produce; the κ ≥ 1 label "no advantage detected" coexists with a significant AS advantage | PROTOCOL.md:407; analysis/RESULTS.md (Q3) | protocol-architect (dated note) / paper-writer | No |
| 8 | MINOR | Committed `paper/numbers.tex` header says "from commit 6819b75-dirty" (generated before the analysis commit); regenerate on a clean commit before G3 | paper/numbers.tex:1 | statistician | No |

Not an issue for this audit but visible in the reproduced numbers (already raised by the statistician, AMBER 2026-12-27): Q2 is
refuted at every κ at the evaluation stage (certified fuel 234-289% of LF), and the four MPC Q1 cells are inconclusive by
construction. The author should weigh both at G2.

## Alerts raised
- `AMBER 2026-12-27 reproducibility-auditor make all cannot reproduce the paper: experiments target runs run.py with no flag (exit 1) and validate overwrites frozen results/validation.json (wall-time V12c); headline numbers do reproduce via make analysis Makefile:4`

No RED: no fabrication, no held-out leakage, no irreproducible headline, no result before G1 or the freeze.

## Side effects of this audit (disclosure)
`git worktree add` wrote worktree metadata under `.git/worktrees/` (removed with `git worktree remove` + `git worktree prune`
at the end of the audit). Re-runs wrote only to the worktrees under `/tmp/audit_recompute/` and to `/tmp/audit_recompute/cache`
(`MGS2_CACHE`); `/tmp/mgs2_cache`, `results/`, `analysis/`, `paper/` and `experiments/` of the project were not modified.

## Addendum: training determinism (Check 5, procedure step 6)
`/tmp/audit_recompute/retrain.py` (frozen code, `MGS2_CACHE=/tmp/audit_recompute/cache` with the bit-identical rebuilt artefacts):
retrained T_k1.2_d3_s101 for 5e5 steps in 1,155 s and compared every policy tensor with the stored
`results/raw/models/sac_k1.2_d3_s101.zip`: `param tensors 32 differing 0`. SAC training is bit-reproducible, which closes the
"model files not hashed" gap of Issue 2 for this sample.
