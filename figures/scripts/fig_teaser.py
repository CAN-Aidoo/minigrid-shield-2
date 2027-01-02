"""Teaser (held-out, confirmatory stage): what the certificate buys and what it costs, per kappa.
(a) mean adjusted fuel per site-day relative to load-following, per arm (analysis/tables/q4_heldout_arms.csv, primary sites);
(b) day-level avoidable-shortfall rate, union over the 20 SAC runs, with one-sided 95% CP upper bounds
    (analysis/tables/q3_heldout_rates.csv), against alpha.
"""
import pandas as pd
import numpy as np
from style import setup, save, TAB, ARM, KAPPA_ORDER, COL_W, OI, plt, kappa_label
import os

setup()
arms = pd.read_csv(os.path.join(TAB, "q4_heldout_arms.csv"))
rates = pd.read_csv(os.path.join(TAB, "q3_heldout_rates.csv"))

fig, (a, b) = plt.subplots(1, 2, figsize=(COL_W, 1.95), gridspec_kw={"width_ratios": [1.15, 1]})
x = np.arange(len(KAPPA_ORDER))
show = ["SAC|none", "SAC|roll_W(d+1)_0.10", "SAC|cert_aci_0.10", "MPC|cert_aci_0.10", "F|none"]
off = np.linspace(-0.24, 0.24, len(show))
for j, arm in enumerate(show):
    ys = []
    for k in KAPPA_ORDER:
        lf = arms[(arms.kappa == k) & (arms.arm_type == "LF|none")].mean_fuel_adj.iloc[0]
        v = arms[(arms.kappa == k) & (arms.arm_type == arm)].mean_fuel_adj.iloc[0]
        ys.append(v / lf)
    c, m, lab = ARM[arm]
    a.plot(x + off[j], ys, m, color=c, ms=3.6, mfc=c if m not in "x" else None, label=lab, ls="none")
a.axhline(1.0, color=OI["black"], lw=0.8, ls="--")
a.text(len(x) - 0.55, 1.0, "LF", va="bottom", ha="right", fontsize=6.5)
a.set_xticks(x, [kappa_label(k) for k in KAPPA_ORDER])
a.set_ylabel("fuel / LF fuel (held-out)")
a.set_ylim(0, None)
a.set_title("(a) cost", loc="left"); a.set_xlabel(r"$\kappa$")

# (b) AS-day rates
for arm_key, tab_arm in [("SAC|cert_aci_0.10", "cert_aci_0.10"), ("SAC|roll_W(d+1)_0.10", "roll_W(d+1)_0.10")]:
    c, m, lab = ARM[arm_key]
    r = rates[(rates.stage == "heldout") & (rates.arm == tab_arm)].set_index("kappa").loc[KAPPA_ORDER]
    dx = -0.12 if "cert" in tab_arm else 0.12
    b.errorbar(x + dx, r.rate, yerr=[np.zeros(len(r)), r.cp_upper_95 - r.rate], fmt=m, color=c, ms=3.6,
               capsize=1.5, lw=0.8)
alpha = rates.alpha.iloc[0]
b.axhline(alpha, color=OI["vermilion"], lw=0.9, ls=":")
b.text(len(x) - 1.45, alpha + 0.01, r"target $\alpha$", color=OI["vermilion"], va="bottom", fontsize=6.5)
b.set_xticks(x, [kappa_label(k) for k in KAPPA_ORDER])
b.set_ylabel("share of days with an\navoidable shortfall")
b.set_ylim(0, None)
b.set_title("(b) safety", loc="left"); b.set_xlabel(r"$\kappa$")
h, l = a.get_legend_handles_labels()
fig.legend(h, l, loc="upper center", ncol=3, bbox_to_anchor=(0.5, 1.13), handletextpad=0.2, columnspacing=0.8)
fig.tight_layout(w_pad=0.6)
save(fig, "fig_teaser")
