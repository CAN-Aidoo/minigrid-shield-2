"""Q1 coverage per kappa: day-level avoidable-shortfall rate k/n (union over runs) with the pre-registered
effective-n one-sided 95% Clopper-Pearson bounds, against alpha; evaluation stage (open) and held-out stage (filled).
Inputs: analysis/tables/q1_eval.csv, analysis/tables/q1_heldout.csv (role == confirmatory).
"""
import os
import numpy as np
import pandas as pd
from style import setup, save, TAB, ARM, KAPPA_ORDER, COL_W, OI, plt, kappa_label

setup()
rows = []
for f in ["q1_eval.csv", "q1_heldout.csv"]:
    d = pd.read_csv(os.path.join(TAB, f))
    rows.append(d[d.role == "confirmatory"])
d = pd.concat(rows)
fig, ax = plt.subplots(figsize=(COL_W, 1.75))
x = np.arange(len(KAPPA_ORDER))
spec = [("SAC", "evaluation", -0.27), ("SAC", "heldout", -0.09), ("MPC", "evaluation", 0.09), ("MPC", "heldout", 0.27)]
for cls, stage, dx in spec:
    c, m, _ = ARM["SAC|cert_aci_0.10" if cls == "SAC" else "MPC|cert_aci_0.10"]
    r = d[(d.cls == cls) & (d.stage == stage)].set_index("kappa").loc[KAPPA_ORDER]
    filled = stage == "heldout"
    ax.errorbar(x + dx, r.rate, yerr=[r.rate - r.eff_cp_lower, r.eff_cp_upper - r.rate], fmt=m, color=c, ms=3.4,
                mfc=c if filled else "white", capsize=1.6, lw=0.8,
                label=f"{'SAC' if cls == 'SAC' else 'CE-MPC'} + certificate, {'held-out' if filled else 'evaluation'}")
alpha = d.alpha.iloc[0]
ax.axhline(alpha, color=OI["vermilion"], lw=0.9, ls=":")
ax.text(len(x) - 0.5, alpha, r"$\alpha$", color=OI["vermilion"], va="bottom", ha="right", fontsize=7)
ax.set_xticks(x, [kappa_label(k) for k in KAPPA_ORDER])
ax.set_xlabel(r"$\kappa$")
ax.set_ylabel("day-level avoidable-\nshortfall rate")
ax.set_ylim(0, None)
ax.legend(loc="upper left", ncol=2, bbox_to_anchor=(0.0, 1.32), handletextpad=0.2, columnspacing=0.6)
save(fig, "fig_q1")
