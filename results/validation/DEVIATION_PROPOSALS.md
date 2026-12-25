# Proposed deviations from P2 validation (experiment-lead, 2026-12-25). PROPOSALS ONLY: none is applied to PROTOCOL.md.

The Director decides each one. Accepted proposals go into `PROTOCOL.md ## Deviations` with a date, alongside the D4 code-freeze entry.
Evidence: `results/validation.json` (final run, code sha256 `2f52fa82a5af5068f4dc34ba1b7f70de2dcdf50ff34227c71422a093246ed5ea`,
on top of git `96953b9` plus uncommitted edits) and `results/validation/REPORT.md`.

## DP-1: CE-MPC horizon at hourly re-solves (affects the MPC arm only; no V-check depends on it)
- **Protocol text** (§4.4, verbatim): "**CE-MPC**: predecessor MILP (on/off, minimum load, start delay) on a 15-min model, 24 h horizon (96 steps), planning on the block-averaged latest vintage n̂ (certainty equivalent, ε = 0)" ... "re-solved every hour and at each vintage issue".
- **Reason.** Vintages are issued every 6 h with a 24 h horizon. At an hourly re-solve 1-5 h after an issue, the latest vintage covers only 19-23 h ahead. A 96-block plan would need forecasts that do not exist. The text cannot be met literally except at issue times.
- **Implemented (proposed reading A):** horizon = min(96, remaining 15-min blocks of the latest vintage). MEASURED in V12(c): 76-96 blocks.
- **Alternatives:**
  - (B) Pad the plan beyond the vintage end with the last forecast block held constant. This invents a forecast.
  - (C) Re-solve only at vintage issues. This contradicts "every hour".
- **Code:** `experiments/mgs/mpc.py` `MPCPolicy._solve`.

## DP-2: V17 constant (reading clarification)
- **Protocol text** (§6 V17, verbatim): "**V17 fuel adjustment**: F_δ = fuel + 0.26316 × (s_ds − s_de) to 1e-9 L on 10 site-days."
- **Binding definition** (§2.1, verbatim): "fuel burned in [ds, de) + (0.25/0.95) L/kWh × (s_ds − s_de)".
- **Reason.** 0.26316 is 0.25/0.95 rounded to 5 decimals. The literal constant differs from the definition by 2.1e-6 L/kWh, which is up to 9.70e-6 L/day MEASURED (V17 `max_diff_vs_literal_0_26316_L`). That is above 1e-9, so the literal check cannot pass for code that follows §2.1.
- **Proposed reading:** V17 uses the exact coefficient 0.25/0.95, which prints as 0.26316. V17 passes under this reading: error 0.0 L on 10 site-days, and the coefficient rounds to 0.26316.

## DP-3: V9 at S14 (the only FAIL in the final run)
- **Protocol text** (§6 V9, verbatim): "**V9 clock fix**: offsets equal `results/pilot/clock.csv`; after the fix, |daily PV centroid (30 days after 2024-03-11) − (30 days before)| ≤ 0.5 h at every site."
- **Measured:**
  - Offsets equal clock.csv at all 16 sites.
  - The centroid shift is within 0.5 h at 15 of 16 sites. The largest is S08 at −0.496 h.
  - At **S14**, no day in the 30 days before 2024-03-11 has PV data under the pipeline's centroid rule (data_prep.correct_clock: 15-min means, more than 30 bins). The last qualifying day is 2024-01-24. The test is therefore undefined at S14.
- **S14 is a generator site:** it has no usable day under the censoring rule and is in no arm.
- **Proposed rule:** where a 30-day window has no qualifying day, use the nearest 30 qualifying days on that side. MEASURED for S14 (one-off command, this session; not in validation.json): 2023-12-18 to 2024-01-24 against the first 30 days after the jump gives a shift of 0.31 h ≤ 0.5 h.
- **Alternative:** restrict V9 to the 9 primary and secondary sites, all of which pass.
- Note: the centroid uses the frozen pipeline's own definition (`correct_clock`), not a new one. A first draft with a stricter ad-hoc day filter also left S14 undefined.

## DP-4 (information; optional): V12(c) is borderline and depends on wall-clock time
- **Protocol text** (§6 V12(c), verbatim): "(c) timeouts ≤ 5% of solves and an incumbent on every solve, on 5 calibration days per κ (matching the §5.6 flag rule) (C9)".
- **Measured on the same MPC code in three runs:**

  | Run | Timeouts | Share | Result |
  |---|---|---|---|
  | Standalone (this session) | 31/480 | 6.5% | FAIL |
  | Full validation run 1 | 29/480 | 6.0% | FAIL |
  | Final validation run | 20/480 | 4.2% | PASS |

  An incumbent existed on every solve in every run. Timeouts concentrate at κ 1.0 and 0.8: in the final run, 9/120 and 11/120 (above 5% per cell). The 5 s limit is wall time, so CPU contention changes the count.
- **Consequence:** under §5.6, the MPC cells at κ 1.0 and 0.8 are likely to be flagged in scored tables.
- **Options:**
  - (A) No change. The current result is PASS, and §5.6 flags the cells. Recommended.
  - (B) Raise the time limit (a frozen setting) and absorb the budget.
  - (C) Use a deterministic work limit instead of wall time. This needs a HiGHS option that scipy `milp` does not expose (UNVERIFIED).

## Erratum to DP-3 (experiment-lead, 2026-12-25, after DV3 was approved)
The S14 evidence quoted in DP-3 (0.31 h) compared the nearest 30 qualifying days before the jump with the first 30 qualifying
days **after** it, which reach beyond the 30-day after-window. The rule as written (and approved as DV3) replaces only a window
with **no** qualifying day. At S14 the after-window has 7 qualifying days, so DV3 compares the nearest 30 days before with those
7 days: **0.567 h > 0.5 h, so V9 still fails at S14 under DV3 as worded.** MEASURED in `results/validation.json` v9:
`dv3_diff_h` is the DV3 value; `nearest30_both_sides_diff_h_info` is the 0.31 h computation, reported for information only and
not a rule. This needs a decision by the Director and the author; the check reports the approved rule.
