# Figures (regenerate: `for f in figures/scripts/fig_*.py; do python3 $f; done`)
| Figure | Script | Inputs | Claim | Label |
|---|---|---|---|---|
| fig_teaser.pdf | scripts/fig_teaser.py | analysis/tables/q4_heldout_arms.csv, q3_heldout_rates.csv | certified fuel near F and far above LF; certificate AS rate < α, rollout > α (held-out) | descriptive + SEC |
| (pipeline) | TikZ in paper/sec/method.tex | — | method diagram | — |
| fig_q1.pdf | scripts/fig_q1.py | q1_eval.csv, q1_heldout.csv | Q1 supported in every held-out cell | CONF |
| fig_q2.pdf | scripts/fig_q2.py | q2_{eval,heldout}.csv, q2_*_classifier.csv | Q2 refuted: Δ^LF > 0 everywhere | CONF |
| fig_q3.pdf | scripts/fig_q3.py | q3_eval.csv, q3_heldout.csv | Q3: Δr > 0 but ΔF ≫ m | CONF |
| fig_forced.pdf | scripts/fig_forced.py | forced_steps_by_stage.csv | most steps forced | EXPLORATORY |
Style: scripts/style.py (Okabe-Ito, markers per arm, 7-7.5 pt at column width). Every data caption carries the Renewvia CC BY-SA attribution.
