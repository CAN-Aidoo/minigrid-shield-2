# SPDX-License-Identifier: MIT
"""Grid wall-clock arithmetic from the measured PILOT rates in results/pilot/raw (writes raw/grid_cost.md)."""
import json, os
from common import OUT
R = lambda t: json.load(open(os.path.join(OUT, t + ".json")))
agg = {tf: R(f"conc_tf{tf}_a")["steps_per_s"] + R(f"conc_tf{tf}_b")["steps_per_s"] for tf in (1, 4)}   # two jobs side by side
L = [f"Aggregate rate with 2 parallel jobs (SAC 2x128): tf1 = {agg[1]:.0f} env steps/s, tf4 = {agg[4]:.0f} env steps/s.",
     "Wall hours = runs x N / aggregate rate / 3600. Training only.", "",
     "| design | runs | tf1 N=2e5 | tf1 N=5e5 | tf4 N=2e5 | tf4 N=5e5 |", "|---|---|---|---|---|---|"]
for name, m in [("A. one policy, no retraining per kappa/d", 1), ("B. retrain per kappa x d (3x2), trained unshielded", 6),
                ("C. as B with d at 3 levels (3x3)", 9), ("D. as B, trained shielded per bound(3) x alpha(2)", 36)]:
    for s in (5, 10):
        n = m * s
        L.append(f"| {name}, {s} seeds | {n} | " + " | ".join(f"{n*N/agg[tf]/3600:.1f}" for tf in (1, 4) for N in (2e5, 5e5)) + " |")
g, g1 = R("cempc"), R("cempc_gap1pct")
D = 100      # ASSUMED evaluation days per arm; G1 fixes the real number
L += ["", f"CE-MPC wall hours on 2 cores for {D} evaluation days per arm (ASSUMED D) = arms x D x s_per_day / 2 / 3600.", "",
      "| MPC config | mip gap | s/day | 6 arms (kappa x d, one bound, one alpha) | 36 arms (full) |", "|---|---|---|---|---|"]
for label, src, key in [("15 min, 24 h", g1, "15min_24h"), ("15 min, 24 h", g, "15min_24h"), ("30 min, 24 h", g, "30min_24h"),
                        ("5 min, 6 h", g1, "5min_6h"), ("5 min, 24 h (20 s limit)", g, "5min_24h")]:
    s = src["cfg"][key]["s_per_day"]
    L.append(f"| {label} | {src['mip_rel_gap']} | {s:.0f} | {6*D*s/7200:.1f} | {36*D*s/7200:.1f} |")
open(os.path.join(OUT, "grid_cost.md"), "w").write("\n".join(L) + "\n")
print("\n".join(L))
