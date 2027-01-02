"""Q2 fuel against load-following per kappa: paired mean Delta^LF (L per site-day) with unadjusted 95% two-way
bootstrap intervals, certified SAC and CE-MPC (primary certificate, fuel_adj, confirmatory rows) and unshielded SAC
(classifier input), evaluation (open) and held-out (filled). Zero = load-following.
Inputs: analysis/tables/q2_eval.csv, q2_heldout.csv, q2_eval_classifier.csv, q2_heldout_classifier.csv.
"""
import os
import numpy as np
import pandas as pd
from style import setup, save, TAB, ARM, KAPPA_ORDER, COL_W, OI, plt, kappa_label

setup()
fig, ax = plt.subplots(figsize=(COL_W, 1.9))
x = np.arange(len(KAPPA_ORDER))
for stage, f, fc in [("evaluation", "q2_eval", -1), ("heldout", "q2_heldout", 1)]:
    q = pd.read_csv(os.path.join(TAB, f + ".csv"))
    q = q[q.role.str.startswith("confirmatory")]
    cl = pd.read_csv(os.path.join(TAB, f + "_classifier.csv")).set_index("kappa").loc[KAPPA_ORDER]
    filled = stage == "heldout"
    series = []
    for cls, arm, dx in [("SAC", "SAC|cert_aci_0.10", -0.2), ("MPC", "MPC|cert_aci_0.10", 0.0)]:
        r = q[q.cls == cls].set_index("kappa").loc[KAPPA_ORDER]
        series.append((arm, dx, r.mean_delta_L_per_day.values, r.ci95_lo.values, r.ci95_hi.values))
    series.append(("SAC|none", 0.2, cl.SAC_unsh_delta.values, cl.SAC_unsh_ci_lo.values, cl.SAC_unsh_ci_hi.values))
    for arm, dx, mu, lo, hi in series:
        c, m, lab = ARM[arm]
        xx = x + dx + fc * 0.05
        ax.errorbar(xx, mu, yerr=[mu - lo, hi - mu], fmt=m, color=c, ms=3.4, mfc=c if filled else "white",
                    capsize=1.4, lw=0.8, label=lab if filled else None)
ax.axhline(0, color=OI["black"], lw=0.8, ls="--")
ax.text(len(x) - 0.5, 0.4, "LF", fontsize=6.5, va="bottom", ha="right")
ax.set_xticks(x, [kappa_label(k) for k in KAPPA_ORDER])
ax.set_xlabel(r"$\kappa$")
ax.set_ylabel(r"simulated $\Delta^{\mathrm{LF}}$ (L/site-day)")
h, l = ax.get_legend_handles_labels()
ax.legend(h, l, loc="upper center", ncol=3, bbox_to_anchor=(0.5, 1.18), handletextpad=0.2, columnspacing=0.6)
ax.plot([], [], "o", color="k", mfc="white", label="open: evaluation")
save(fig, "fig_q2")
