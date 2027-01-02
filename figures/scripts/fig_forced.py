"""EXPLORATORY: forced steps per certified run-day (of 288), SAC + certificate ACI alpha 0.10, primary sites.
(a) share of steps forced per kappa, evaluation and held-out (medians are macros in numbers.tex); (b) share of steps forced per primary site,
held-out. Input: analysis/tables/forced_steps_by_stage.csv (written by analysis/analyse.py; not a pre-registered test).
"""
import os
import numpy as np
import pandas as pd
from style import setup, save, TAB, ARM, KAPPA_ORDER, DBL_W, COL_W, OI, SITE, plt, kappa_label

setup()
d = pd.read_csv(os.path.join(TAB, "forced_steps_by_stage.csv"))
d = d[d.arms == "SAC|cert_aci_0.10"]
fig, (a, b) = plt.subplots(1, 2, figsize=(COL_W, 1.85), gridspec_kw={"width_ratios": [1, 1.1]})
x = np.arange(len(KAPPA_ORDER))
c = ARM["SAC|cert_aci_0.10"][0]
for stage, dx in [("evaluation", -0.17), ("heldout", 0.17)]:
    r = d[(d.stage == stage) & (d.sites == "primary")].set_index("kappa").loc[KAPPA_ORDER]
    filled = stage == "heldout"
    a.bar(x + dx, 100 * r.share_steps_forced, 0.34, color=c if filled else "white", edgecolor=c, lw=0.8,
          hatch=None if filled else "///", label="held-out" if filled else "evaluation")
a.set_xticks(x, [kappa_label(k) for k in KAPPA_ORDER])
a.set_xlabel(r"$\kappa$")
a.set_ylabel("% of steps forced")
a.set_ylim(0, 118)
a.legend(loc="upper left", handletextpad=0.2)
a.set_title("(a) primary sites pooled", loc="left")
sites = ["S06", "S08", "S12", "S15"]
w = 0.19
for j, s in enumerate(sites):
    r = d[(d.stage == "heldout") & (d.sites == s)].set_index("kappa").loc[KAPPA_ORDER]
    b.bar(x + (j - 1.5) * w, 100 * r.share_steps_forced, w, color=SITE[s], label=s, edgecolor="black", lw=0.3,
          hatch=["", "///", "...", "xx"][j])
b.set_xticks(x, [kappa_label(k) for k in KAPPA_ORDER])
b.set_xlabel(r"$\kappa$")
b.set_ylabel("")
b.set_ylim(0, 128)
b.legend(loc="upper center", ncol=4, bbox_to_anchor=(0.5, 1.02), handletextpad=0.2, columnspacing=0.5,
         handlelength=1.0)
b.set_title("(b) per site, held-out", loc="left")
fig.tight_layout(w_pad=0.5)
save(fig, "fig_forced")
