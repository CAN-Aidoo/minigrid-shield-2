# SPDX-License-Identifier: MIT
"""Certainty-equivalent MPC (PROTOCOL 4.4): the predecessor MILP (/home/claude/minigrid-shield/experiments/sim/mpc.py:
generator on/off, minimum load, start delay) on a 15-min model, planning on the block-averaged latest vintage nhat (eps = 0),
objective = the SAC reward over the horizon with the terminal value (fuel + 5 L/kWh x unserved - 0.30 L/kWh x terminal stored
energy), HiGHS (scipy.optimize.milp) gap 1e-2, time limit 5 s; re-solved every hour (vintage issue times are on the hour);
the planned 15-min actions are applied in sequence on the 5-min plant, each through the shield of the arm. Timeout with an
incumbent: the incumbent is used; no incumbent or infeasible: keep the previous plan's next action.
Horizon: min(96, remaining 15-min blocks of the latest vintage) -- see DEVIATION_PROPOSALS.md DP-1.
Differences from the predecessor MILP: no robust terminal reserve constraint (CE arm), a generator that is starting at solve
time is modelled as unavailable until its remaining delay has elapsed."""
import math
import time

import numpy as np
import scipy.sparse as sps
from scipy.optimize import Bounds, LinearConstraint, milp

from . import config as C


def build_and_solve(p15, soc, gen_on, rem15, nh, time_limit=C.MPC["time_limit"], gap=C.MPC["gap"], integral=True):
    """p15: Params with dt = 0.25 h and d in 15-min blocks. nh: block net-load forecast (N). Returns dict."""
    N = len(nh); dt = p15.dt; d = p15.d
    ig, ipd, ipc, iun, isd, iu, ia, iy = (np.arange(N) + i * N for i in range(8))
    isoc = 8 * N + np.arange(N + 1)
    nv = 9 * N + 1
    c = np.zeros(nv)
    c[ig] = p15.fuel_a * dt; c[iu] = p15.fuel_b * dt; c[iun] = C.VOLL * dt
    c[isoc[N]] = -C.TERM_VALUE
    rows, cols, vals, lo, hi = [], [], [], [], []
    r = 0

    def add(cs, vs, l, h):
        nonlocal r
        rows.extend([r] * len(cs)); cols.extend(cs); vals.extend(vs); lo.append(l); hi.append(h); r += 1

    u_prev = 1.0 if gen_on else 0.0
    lb = np.zeros(nv); ub = np.full(nv, np.inf)
    for k in range(N):
        add([ig[k], ipd[k], iun[k], ipc[k], isd[k]], [1, 1, 1, -1, -1], nh[k], nh[k])
        add([isoc[k + 1], isoc[k], ipd[k], ipc[k]], [1, -1, dt / p15.eta_d, -dt * p15.eta_c], 0.0, 0.0)
        add([ig[k], ia[k]], [1, -p15.pg], -np.inf, 0.0)
        add([ig[k], ia[k]], [1, -p15.pg_min], 0.0, np.inf)
        if k == 0:
            add([iy[0], iu[0]], [1, -1], -u_prev, np.inf)
        else:
            add([iy[k], iu[k], iu[k - 1]], [1, -1, 1], 0.0, np.inf)
        add([ia[k], iu[k]], [1, -1], -np.inf, 0.0)
        win = [s for s in range(k - d + 1, k + 1) if s >= 0]
        for s in win:
            add([ia[k], iy[s]], [1, 1], -np.inf, 1.0)
        add([ia[k], iu[k]] + [iy[s] for s in win], [1.0, -1.0] + [1.0] * len(win), 0.0, np.inf)
        if gen_on and k < rem15:
            ub[ia[k]] = 0.0                       # starting at solve time: unavailable for its remaining delay
    add([isoc[0]], [1], soc, soc)
    A = sps.csr_matrix((vals, (rows, cols)), shape=(r, nv))
    lb[isoc] = p15.s_min; ub[isoc] = p15.s_max
    ub[ig] = np.minimum(ub[ig], p15.pg); ub[ipd] = p15.p_inv; ub[ipc] = p15.p_inv
    ub[iu] = 1.0; ub[ia] = np.minimum(ub[ia], 1.0); ub[iy] = 1.0
    integ = np.zeros(nv)
    if integral:
        integ[iu] = 1
    t0 = time.perf_counter()
    res = milp(c, constraints=LinearConstraint(A, np.array(lo), np.array(hi)), integrality=integ, bounds=Bounds(lb, ub),
               options=dict(time_limit=time_limit, mip_rel_gap=gap, presolve=True))
    el = time.perf_counter() - t0
    out = dict(status=int(res.status), seconds=el, ok=res.x is not None, fun=None)
    if res.x is not None:
        x = res.x
        out.update(fun=float(res.fun), u=x[iu] > 0.5, g=x[ig].copy(), soc=x[isoc].copy(), un=x[iun].copy(),
                   fuel=float(np.sum((p15.fuel_a * x[ig] + p15.fuel_b * (x[iu] > 0.5)) * dt)),
                   soc_viol=float(max(0.0, np.max(p15.s_min - x[isoc]), np.max(x[isoc] - p15.s_max))))
    return out


def p15_of(p):
    return p.but(dt=C.MPC["dt_h"], d=int(math.ceil(p.d / 3)))


class MPCPolicy:
    """Inner policy wrapper for the simulator (reads the PolicyView: state + latest usable vintage)."""
    name = "MPC"

    def __init__(self, p, horizon=C.MPC["N"], full_horizon_view=False):
        self.p = p; self.p15 = p15_of(p); self.Nmax = horizon
        self.full = full_horizon_view
        self.reset()

    def reset(self):
        self.plan = None; self.t_plan = None
        self.stats = dict(solves=0, limit_hits=0, no_incumbent=0, seconds=[], soc_viol=0.0, horizons=[])

    def _solve(self, v):
        avail = len(v.nh) - v.nh_off
        N = min(self.Nmax, avail // 3)
        f = np.asarray(v.nh[v.nh_off:v.nh_off + 3 * N], float).reshape(N, 3).mean(axis=1)
        rem15 = int(math.ceil(v.rem / 3)) if v.on else 0
        r = build_and_solve(self.p15, v.s, v.on, rem15, f)
        st = self.stats
        st["solves"] += 1; st["seconds"].append(r["seconds"]); st["horizons"].append(N)
        st["limit_hits"] += int(r["status"] == 1)
        if not r["ok"]:
            st["no_incumbent"] += 1
            return
        st["soc_viol"] = max(st["soc_viol"], r["soc_viol"])
        self.plan = [(1.0 if r["u"][k] else 0.0, float(np.clip(r["g"][k] / self.p.pg, 0.0, 1.0)), 1.0) for k in range(N)]
        self.t_plan = v.t

    def act(self, v):
        if self.plan is None or v.tod % C.MPC["resolve_every_steps"] == 0:
            self._solve(v)
        if self.plan is None:
            return (1.0, 1.0, 1.0)
        k = (v.t - self.t_plan) // 3
        return self.plan[min(k, len(self.plan) - 1)]
