# Held-out reproducibility audit
Reproducibility Auditor (S3*), 2027-01-01 UTC. Commit 946f799. Held-out code cc2cca5d99ec... Working files: `/tmp/audit_heldout/` (not permanent).

## Verdict: PASS WITH ISSUES
Every headline held-out number reproduces and "REFUTED on clause 3" follows from the pre-registered rule. No fabrication, leakage or sign of a second held-out run. Issues are wording and disclosure; none changes a decision. No RED.

Boundary: this audit covers the held-out stage. SAC training, fitting and `make all` were not re-run. The analysis was re-run in a clone, with the gitignored held-out cache copied in.

## 1. Provenance: PASS
`python3 /tmp/audit_heldout/prov.py`
```
E 64 L 16
manifests Counter({'arms': 3088, 'L': 16}) code {'cc2cca5d99ec...'} hash checks {'artefact_cache': 3104, 'data_cache': 3104, 'heldout_data_cache': 3104, 'model': 2880} mismatches 0
first 2026-12-31T16:48:01 (L_heldout_S06_a0.1)  last 2027-01-01T19:54:40 (E_heldout_S09_k1.2_d3/F.json)
git commits recorded 37 (experiments/{mgs,run.py,validate.py} of each identical to f8c8a76)
```
Each SAC arm names the model of its own kappa, d and seed. `heldout/sites_heldout_v3.pkl` sha256 a64a4370afc6... matches all manifests.
Timeline (`git log`, `.lab/gates.json`): G2 commit 1c0220c 15:59:50 -> code f8c8a76 16:22:20 -> deviation d9fa71f 16:44:07 -> cache file 16:47 -> first manifest 16:48:01 (2026-12-31). `git diff 8a4c5c1 HEAD -- PROTOCOL.md`: 0 removed lines.
Note: 3,048 of 3,088 arm manifests say `git_dirty: true`; the code hash matches regardless.

## 2. Completeness and resume: PASS
Same script (arm list re-derived from PROTOCOL 4.1):
```
S06 69  S08 92  S12 42  S15 60  (primary 263)   S07 67  S09 93  S10 54  S13 19  (pool 496)
all 64 E arm sets = 4.1, day lists identical
```
MPC|cert_aci_0.10 is in every primary d=3 cell on every held-out day. No `.tmp` or trace files.
RUNLOG: 64 E cells, exactly one "arms written" line each; 14 have n < N (resumed). Every stored arm has the full day list, so all are whole arms.
`MGS2_HELDOUT_UNLOCK_POST_G2=1 PYTHONDONTWRITEBYTECODE=1 python3 /tmp/audit_heldout/resim.py` (outputs only under /tmp; held-out cache hash unchanged; `git status` clean afterwards):
```
E_heldout_S12_k1.0_d6 (resumed): SAC101|cert_aci_0.10 identical True; random|cert_aci_0.10 identical True
E_heldout_S08_k1.0_d3 (resumed): SAC101|cert_aci_0.10, SAC103|cert_split_0.10, SAC103|roll_W9_0.10 identical True
L_heldout S12 and S08, alpha 0.1 and 0.05, recomputed from the stored evaluation ACI state: identical True
```
Compared every record field except `ctl_time_s` and trace fields. The arms span both sides of a restart. No MPC arm was re-simulated.

## 3. One-shot closure (charter condition 6): PASS, within what files can show
```
git log 43b68b8..HEAD -- analysis paper : only 946f799 (2027-01-01T20:16:01)
git log --diff-filter=MDR -- results/raw/{E,L}_heldout_* : empty (no held-out result ever changed or removed after commit)
results/raw/run_log_*heldout.txt : "heldout runner finished 19:54:41", no FAIL
```
All 3,104 manifests are at or before 19:54:41. I found no analysis output from before that time in the repository or /tmp. The statistician's `/tmp/stat_scratch_heldout` is dated 20:13. One commit, no stash. Files cannot show that nobody read raw records earlier, or how many times `analyse.py` was run after completion.

## 4. Analysis reproducibility: PASS
Clone of 946f799 plus the held-out cache; `env -i PATH=/usr/bin:/bin HOME=$HOME python3 analysis/analyse.py` (43 s):
```
analyse.py: done (evaluation 0 anomalies, clause-2 0; held-out 0 anomalies, clause-2 0; verdict REFUTED)
git diff: paper/numbers.tex 1 line, the "GENERATED ... at <time> from commit" header only
```
Against d5f756d: no `*eval*` table changed; the old RESULTS.md and EXPLORATORY.md are exact suffixes of the new ones; all 165 earlier macros unchanged (178 added).

## 5. Independent recomputation: PASS
`python3 /tmp/audit_heldout/recompute.py` (from `results/raw` only; own CP and bootstrap, seed 7).

| quantity | recomputed | tables / numbers.tex |
|---|---|---|
| Q1 SAC k0.8: k/n, eff-n CP UB | 2/263, 0.0373 | 2/263, 0.037 |
| Q1 MPC k1.2: k/n, eff-n CP UB | 0/263, 0.0242 | 0/263, 0.024 |
| Q1 all 8 cells | k = 4,0,4,0,2,0,0,0; all supported (DEFF 2.151) | same |
| Clause 2 (covered recomputed from S <= q_used) | 0 of 105,956 certified run-days | 0 of 105,956 |
| Q2 MPC k1.0 mean dLF (d=3 LF) | 19.261 L | 19.261 |
| Q2 SAC k0.4 mean dLF | 9.580 L | 9.580 |
| Q2 all 8 cells | 9.479 to 22.479 L; every CI above 0 | same means |
| Q3 k0.8 dr, dF | 0.1093, 13.611 L | 0.1093, 13.611 |
| Q3 k0.8 LB dr, UB(Fc-Fr), m | 0.0740, 15.804, 0.320 | 0.0736, 15.788, 0.320 (bootstrap noise) |
| Q3 all 4 decisions | stands, stands, inconclusive, inconclusive | same |

## 6. Protocol fidelity: PASS, one disclosure
- phi: held-out run reads `ctx_e.phi` (0.371 in every cell); not re-estimated.
- AST comparison d5f756d vs 946f799: `q1_decide, deff, holm, cp_upper, cp_lower, boot_mean, q1, q3, q3_contrast` unchanged. Seed 20261224, block 7, BONF = 1 - 0.05/4, margin 0.05 x held-out mean LF of the cell.
- Holm family of 8; all p = 1.
- Verdict: clause 1 not met (largest eff-n LB 0.0025 < 0.10); clause 2 count 0; **clause 3 met at all 4 kappa** (neither class below LF; all CIs entirely above 0, so no bootstrap or multiplicity choice can change it); clause 4 not met (rollout AS count exceeds the certificate's); "only where" not refuted (certificate not within the fuel margin). REFUTED follows.
- Disclosure: the held-out paths of `analyse.py`, and readings R-g and R-h, were committed after the held-out raw data existed (`make_boot, q2, classifier, build, clause2, aci_tables` changed). I read the diff's changed hunks up to the held-out additions: they handle held-out inputs, not thresholds.

## 7. Censoring rule (a): PASS, stated honestly
RESULTS.md says "no re-simulation", labels it SENSITIVITY, and names what cannot be reproduced (ACI sequence, carried SoC). Kept days recomputed: S06 69, S08 82, S12 30, S15 22; SAC k0.8 = 1/203, as tabled. Two additions would help: it uses the frozen rule-(b) fitted artefacts (calibration under rule (a) was not refitted), and it is weak evidence where days vanish (S15 loses 38 of 60, S13 all 19).

## Issues
| # | severity | issue | owner |
|---|---|---|---|
| 1 | MINOR (fix before the author or paper quotes it) | `.lab/ALERTS.md:39` reads "burn +9.5 to +22.5 L/site-day over LF (214-295% of LF)". 214-295% is the **excess**; certified fuel is 314-395% of LF (3.1 to 3.9 times). ALERTS.md:26 has the same wording (235-289%). The RESULTS.md column is the delta as % of LF and is correct. | statistician / director |
| 2 | MINOR | Held-out analysis code and readings R-g, R-h postdate the data; say so in the paper (check 6). | statistician |
| 3 | MINOR | Censoring note omits the frozen-artefact caveat (check 7). | statistician |
| 4 | MINOR | `heldout/sites_heldout_v3.pkl` is gitignored; its hash lives only in manifests. Record or release it with the data. | director |
