# SPDX-License-Identifier: MIT
"""PILOT timing only: certainty-equivalent MPC solve time (predecessor RobustMPC MILP with ub = nhat, i.e. eps = 0), synthetic DEV days.
States are taken along a load-following rollout. usage: python -B bench_cempc.py BUDGET_SECONDS [MIP_GAP OUTNAME CFG,CFG]"""
import json, os, sys, time
from common import OUT
import numpy as np
from experiments.sim import MinigridEnv, MinigridParams, LoadFollowing
from experiments.sim.mpc import RobustMPC

budget = float(sys.argv[1]); assert budget <= 240
base = MinigridParams(eps_frac=0.0)
# name: (stride of the model step in 5-min steps, horizon in model steps, relax binaries)
CFG = {"5min_6h": (1, 72, False), "5min_12h": (1, 144, False), "15min_24h": (3, 96, False), "30min_24h": (6, 48, False),
       "5min_24h": (1, 288, False), "5min_24h_LP": (1, 288, True)}
states = []
for seed in (0, 1, 2, 3):
    env = MinigridEnv(base, seeds=[seed], n_days=1); env.reset(scenario_seed=seed, seed=seed)
    lf = LoadFollowing(); lf.reset(env); done = False
    while not done:
        if env.t % 24 == 0: states.append((seed, env.t, env.soc, env.gen_on, env.rem, env.scn.nhat))
        _, _, _, done, _ = env.step(lf.act(env), decoded=True)
GAP = float(sys.argv[2]) if len(sys.argv) > 2 else 1e-3
OUTNAME = sys.argv[3] if len(sys.argv) > 3 else "cempc"
if len(sys.argv) > 4: CFG = {k: CFG[k] for k in sys.argv[4].split(",")}
order = np.random.default_rng(0).permutation(len(states))
res = {"label": "PILOT", "time_limit_s": 20.0, "mip_rel_gap": GAP, "n_states_available": len(states), "load_start": os.getloadavg()[0], "cfg": {}}
T0 = time.perf_counter()
for i, (name, (k, N, relax)) in enumerate(CFG.items()):
    p = base.but(dt_h=k / 12, steps_per_day=288 // k, d_steps=max(1, int(np.ceil(3 / k))), horizon=N)
    mpc = RobustMPC(N=N, time_limit=20.0, gap=GAP, relax=relax)
    ts, lim, noinc, t0 = [], 0, 0, time.perf_counter()
    for j in order:
        seed, t, soc, on, rem, nhat = states[j]
        ub = nhat[t:t + k * N].reshape(-1, k).mean(1)          # block average of the 5-min forecast
        r, _, dt_s, _ = mpc.solve(p, soc, on, min(rem, p.d_steps), ub)
        ts.append(dt_s); lim += int(r.status == 1); noinc += int(r.x is None)
        if time.perf_counter() - t0 > budget / len(CFG): break
    a = np.array(ts)
    res["cfg"][name] = dict(step_min=5 * k, N=N, binaries=not relax, n=len(a), median_s=float(np.median(a)), mean_s=float(a.mean()),
                            p95_s=float(np.quantile(a, .95)), max_s=float(a.max()), time_limit_hits=lim, no_incumbent=noinc,
                            solves_per_day=288 // k, s_per_day=float(a.mean() * 288 // k))
    print(name, res["cfg"][name], flush=True)
res["load_end"] = os.getloadavg()[0]
json.dump(res, open(os.path.join(OUT, OUTNAME + ".json"), "w"), indent=1)
