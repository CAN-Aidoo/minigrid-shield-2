"""Q3 trade-off per kappa: certificate (ACI alpha 0.10) vs rollout shield (W = d + 1), SAC 10 seeds pooled over d.
x: Delta_r = rollout minus certificate share of runs with an avoidable shortfall per site-day, with the one-sided
lower bound at 1 - 0.05/4; y: Delta_F = F_cert - F_roll (L per site-day) with the one-sided upper bound at 1 - 0.05/4.
The pre-registered rules need LB(Delta_r) > 0 AND UB(Delta_F) < m; the margin m is drawn per cell.
Inputs: analysis/tables/q3_eval.csv, q3_heldout.csv.
"""
import os
import numpy as np
import pandas as pd
from style import setup, save, TAB, KAPPA_ORDER, COL_W, OI, plt

setup()
col = {1.2: OI["blue"], 1.0: OI["green"], 0.8: OI["orange"], 0.4: OI["vermilion"]}
mk = {1.2: "o", 1.0: "s", 0.8: "^", 0.4: "D"}
fig, ax = plt.subplots(figsize=(COL_W, 2.1))
for stage, f in [("evaluation", "q3_eval"), ("heldout", "q3_heldout")]:
    q = pd.read_csv(os.path.join(TAB, f + ".csv"))
    q = q[q.role.str.startswith("confirmatory")].set_index("kappa")
    filled = stage == "heldout"
    for k in KAPPA_ORDER:
        r = q.loc[k]
        ax.errorbar([r.delta_r], [r.delta_F_cert_minus_roll],
                    xerr=[[r.delta_r - r.lb_delta_r], [0]], yerr=[[0], [r.ub_Fcert_minus_Froll - r.delta_F_cert_minus_roll]],
                    fmt=mk[k], color=col[k], ms=3.8, mfc=col[k] if filled else "white", capsize=1.4, lw=0.8,
                    label=(r"$\kappa$=" + f"{k:.1f}" + (r" ($\kappa_{\mathrm{low}}$)" if k < 0.8 - 1e-9 else "")) if filled else None)
        if filled:
            ax.hlines(r.margin_M, r.lb_delta_r, r.delta_r, color=col[k], lw=1.6, alpha=0.6)
ax.axhline(0, color=OI["black"], lw=0.6)
ax.axvline(0, color=OI["black"], lw=0.6)
ax.text(0.99, 0.10, "thick bars: margin $m$ per cell (held-out)\nopen: evaluation, filled: held-out", transform=ax.transAxes,
        ha="right", va="bottom", fontsize=6)
ax.set_xlabel(r"$\Delta r$ (rollout $-$ certificate shortfall share)")
ax.set_ylabel(r"$\Delta F=F_{\mathrm{cert}}-F_{\mathrm{roll}}$ (sim. L/site-day)")
ax.legend(loc="upper right", ncol=2, handletextpad=0.2, columnspacing=0.6)
save(fig, "fig_q3")
