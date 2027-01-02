# Numbers the draft needs but numbers.tex does not have (for the statistician)
Paper-writer, 2027-01-02. None of these is typed in the paper; where the text needed one, it is stated qualitatively or shown only
in a figure read from analysis/tables/. Adding a macro lets the sentence carry the number.

## Result numbers (no macro)
| Where in the paper | Needed value | Source |
|---|---|---|
| Q2 text (classifier) | held-out unshielded SAC Δ^LF per κ with 95% CI (e.g. κ 1.2: -0.722 [-0.931, -0.474]) and SAC give-back G at κ ≥ 1 | tables/q2_heldout_classifier.csv |
| Q2 table (G2 charter condition 9, G1-8) | unserved energy and AS days of LF and CC beside their fuel, per κ | not in any table yet; q4_heldout_arms.csv has fuel only |
| Q2 / teaser caption | held-out mean LF fuel per κ (7.622, 7.117, 6.396, 4.439 L/site-day) | tables/q3_heldout.csv lf_mean |
| Q3 text | certificate vs rollout AS run-days (22/553, 14/346, 6/581, 0/1744) and union day rates (4/263 vs 104/263 ...) | tables/q3_heldout.csv, q3_heldout_rates.csv |
| Q3 text | rollout held-out union rate CP bounds vs α | tables/q3_heldout_rates.csv |
| Q4 text | forced-step share per primary site (S06, S08 about 94-95% at every κ; S12 6.5%/13.1% at κ ≥ 1) and the modal 273 of 288 (charter M4) | tables/forced_steps_by_stage.csv |
| Q4 text | secondary bound types: held-out err rates const/split (0.103/0.297 at α 0.10) and ΔF vs LF per bound and κ | tables/q4_heldout_bounds.csv |
| Limitations | MPC held-out timeout shares at S12 (17.7% κ 1.2, 18.8% κ 1.0) | tables/mpc_heldout.csv |
| Limitations | censoring rule (a): days dropped (60 of 263 primary; S15 38, S12 12, S08 10; S13 all 19) | RESULTS.md:92-101 |
| Setup | pre-registration family-wise false-refutation disclosure (option B: 0.3135 / 0.2737 over 8 cells at α 0.10; G1-5) | PROTOCOL.md:120, 630 |
| Q1 text | held-out ACI block bounds and R5/R7/F3 day counts per site | RESULTS.md:65-85; tables/modes_heldout.csv |
| Setup | selected rollout coefficient c per cell | tables/ctune_eval.csv |

## Design constants (not results) kept in paper/design.tex as a stopgap
PROTOCOL 9 asks for design constants in numbers.tex. paper/design.tex holds them with their PROTOCOL.md line: κ grid 1.2/1.0/0.8,
α 0.10/0.05, γ 0.05/0.02, m 5%, MPC flag 5%, φ floor 0.371, η 0.95, P_inv ratio 1.2, SoC floor 20%, min load 30%, fuel 0.25 L/kWh
and 0.08 L/h/kW, Bonferroni 0.05/4, sizing percentile 99.9, σ floor 0.02, HiGHS gap 1e-2, τ_A 1e-6 kWh. Please move them into
numbers.tex (analysis/labnum.py) and the paper-writer will switch the macro names.

Integers typed in the text as protocol design facts (no decimal; not results): 5-min step, 288 steps, 12:00 day start, 6 h and 24 h
vintages, d ∈ {3, 6}, 10 seeds, 20 SAC runs (10 seeds × 2 d), 2 h / 4 h battery, 6 h censoring threshold, 15-min MPC, 5 s limit,
8 Holm tests, 7-day bootstrap blocks, 14 MPC evaluation days per site, 21 validation checks, 30-day clock-fix window, 95% levels,
the 5% SAC power-detection target, dates, commit hashes, protocol section numbers. Also listed in WRITING_NOTES.md.
