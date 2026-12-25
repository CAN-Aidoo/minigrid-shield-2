# SPDX-License-Identifier: MIT
"""Scored-run entry point (PROTOCOL sections 4, 5.6, 8). NOT run in P2.

    python3 experiments/run.py --plan                 # print the cell plan (no data written)
    python3 experiments/run.py --scored --cell <id>   # one cell (refuses unless the D4 code-freeze entry exists)
    python3 experiments/run.py --scored --all

D4 / G1 charter condition 3: a scored run starts only if PROTOCOL.md ## Deviations contains a dated entry with the sha256 of
the current experiments/ code (as printed in results/validation.json "code_sha256") and validation.json shows every check PASS
or an accepted deviation. Held-out cells additionally need the post-G2 unlock (data.heldout_unlocked()).
Cells: T (SAC training, 4 kappa x 2 d x seeds 101-110, permuted with default_rng(1224)), C (rollout c tuning per kappa, d, W,
alpha on the last 31 calibration operating days, SAC seeds 101-105, union Y rate <= alpha, smallest c of the ladder), L (ACI /
split / constant levels per site, alpha and stage; policy-free), E (evaluation arms per stage, site, kappa, d)."""
import argparse
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mgs import config as C  # noqa: E402

RAW = os.path.join(C.ROOT, "results/raw")


def plan():
    from mgs.fit import kappas
    ks = kappas()
    cells = []
    train = [(k, d, s) for k in ks for d in C.D_LEVELS for s in C.SAC_SEEDS]
    order = np.random.default_rng(C.ORDER_SEED).permutation(len(train))
    for j in order:
        k, d, s = train[j]
        cells.append(dict(id=f"T_k{k}_d{d}_s{s}", kind="train", kappa=k, d=d, seed=s))
    for k in ks:
        for d in C.D_LEVELS:
            for W in (d + 1, 3 * d):
                for a in C.ALPHAS:
                    cells.append(dict(id=f"C_k{k}_d{d}_W{W}_a{a}", kind="ctune", kappa=k, d=d, W=W, alpha=a))
    for stage in ("evaluation", "heldout"):
        for s in C.PRIMARY + C.POOL_ADDED:
            for a in C.ALPHAS:
                cells.append(dict(id=f"L_{stage}_{s}_a{a}", kind="levels", stage=stage, site=s, alpha=a))
        for s in C.PRIMARY + C.POOL_ADDED:
            for k in ks:
                for d in C.D_LEVELS:
                    cells.append(dict(id=f"E_{stage}_{s}_k{k}_d{d}", kind="eval", stage=stage, site=s, kappa=k, d=d))
    return cells


def arms_for(site, kappa, d, stage, c_sel, roll_fit, models):
    """Arm list of PROTOCOL 4.1 for one (site, kappa, d, stage). models: {seed: SB3 model}. c_sel: {(W, alpha): c}."""
    from mgs.policies import CycleCharging, Fallback, LoadFollowing, NeverOn, RandomPolicy, SACPolicy
    from mgs.sim import Arm
    from mgs.mpc import MPCPolicy
    primary = site in C.PRIMARY
    arms = []
    for seed, m in models.items():
        if primary:
            arms += [Arm(SACPolicy(m), name=f"SAC{seed}|none"),
                     Arm(SACPolicy(m), "cert", "aci", 0.10, name=f"SAC{seed}|cert_aci_0.10"),
                     Arm(SACPolicy(m), "roll", W=d + 1, c=c_sel[(d + 1, 0.10)], roll_fit=roll_fit, name=f"SAC{seed}|roll_W{d+1}_0.10")]
        arms.append(Arm(SACPolicy(m), "cert", "aci", 0.05, name=f"SAC{seed}|cert_aci_0.05"))
        if primary and seed <= 105:
            for a in C.ALPHAS:
                arms += [Arm(SACPolicy(m), "cert", "const", a, name=f"SAC{seed}|cert_const_{a}"),
                         Arm(SACPolicy(m), "cert", "split", a, name=f"SAC{seed}|cert_split_{a}"),
                         Arm(SACPolicy(m), "roll", W=3 * d, c=c_sel[(3 * d, a)], roll_fit=roll_fit, name=f"SAC{seed}|roll_W{3*d}_{a}")]
            arms += [Arm(SACPolicy(m), "roll", W=d + 1, c=c_sel[(d + 1, 0.05)], roll_fit=roll_fit, name=f"SAC{seed}|roll_W{d+1}_0.05"),
                     Arm(SACPolicy(m), "ffref", c=1.0, roll_fit=roll_fit, name=f"SAC{seed}|ffref")]
    arms += [Arm(LoadFollowing(), name="LF"), Arm(Fallback(), name="F")]
    if primary:
        arms.append(Arm(CycleCharging(), name="CC"))
        if d == 6:
            arms += [Arm(NeverOn(), "cert", "aci", 0.10, name="never_on|cert_aci_0.10"),
                     Arm(RandomPolicy(), "cert", "aci", 0.10, name="random|cert_aci_0.10")]
    return arms


def d4_ok():
    v = json.load(open(os.path.join(C.ROOT, "results/validation.json")))
    proto = open(os.path.join(C.ROOT, "PROTOCOL.md")).read()
    dev = proto[proto.index("## Deviations"):]
    import validate
    return v["code_sha256"] == validate.code_sha() and validate.code_sha() in dev


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", action="store_true"); ap.add_argument("--scored", action="store_true")
    ap.add_argument("--cell"); ap.add_argument("--all", action="store_true")
    a = ap.parse_args()
    if a.plan:
        cells = plan()
        kinds = {}
        for c in cells:
            kinds[c["kind"]] = kinds.get(c["kind"], 0) + 1
        print(json.dumps(kinds), len(cells))
        return
    if not a.scored:
        sys.exit("refusing: scored runs need --scored (P3, after the D4 code-freeze entry)")
    if not d4_ok():
        sys.exit("refusing: PROTOCOL.md Deviations has no entry with the current code sha256 (D4; G1 charter condition 3)")
    sys.exit("scored execution is wired cell by cell in P3 by the experiment-lead (results/raw/<cell>/); not available in P2")


if __name__ == "__main__":
    main()
