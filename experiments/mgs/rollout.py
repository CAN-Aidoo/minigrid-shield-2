# SPDX-License-Identifier: MIT
"""Nekoei-style rollout shield (PROTOCOL 4.4, decision 1): window W steps (W = d + 1 primary, 3d sensitivity), worst-case
bound ub_i = min(N_max, n_{t-1} + (i+1) c r_up), i = 0..W-1, n_{t-1} the last measured (causal) net load. A candidate of the
certificate's ladder is admitted iff the F-rollout from its next state over the remaining W-1 steps has no avoidable
shortfall (the same meter as A: shortfall above the unavoidable part ub - g_avail - P_inv), its own step adds no avoidable
shortfall, and condition C holds; else F. Logic and tolerances as the predecessor literal shield
(/home/claude/minigrid-shield/experiments/sim/reserve.py `ff_shield_action_literal`, `rollout_excess`), window H = W.
Nekoei code read at https://github.com/chandar-lab/SCU_RL_MicroGrid commit 7324010 (MIT, Copyright 2025 Hydro-Quebec);
no line is copied."""
from .plant import step


def ff_bound(n_last, W, N_max, r_up, c=1.0):
    return [min(N_max, n_last + (i + 1) * c * r_up) for i in range(W)]


def _step_u(p, s, on, rem, cmd, gf, bc, u):
    return step(p, s, on, rem, cmd, gf, bc, u, 0.0) if u >= 0 else step(p, s, on, rem, cmd, gf, bc, 0.0, -u)


def rollout_excess(p, s, on, rem, ub):
    """Avoidable shortfall energy (kWh) of F rolled out from (s, on, rem) under ub[0..]."""
    ex = 0.0
    for u in ub:
        o = _step_u(p, s, on, rem, True, 1.0, 1.0, u)
        g_av = p.pg if o[10] else 0.0
        un = u - g_av - p.p_inv
        ex += max(0.0, o[6] - (un if un > 0.0 else 0.0)) * p.dt
        s, on, rem = o[0], o[1], o[2]
    return ex


def commitment_ok_pred(p, gen_on, rem, rem_next, gen_on_next, ub):
    """Predecessor condition C, checked on the steps inside the window only (as C7 for the certificate). For W >= d + 1
    (the protocol's windows) no step is cut and this equals the predecessor function, which is undefined for W <= d."""
    m = rem_next if gen_on_next else p.d
    if m <= 0:
        return True
    rem_now = rem if gen_on else p.d
    for j in range(1, min(m, len(ub) - 1) + 1):
        u = ub[j] - p.p_inv
        if u > 0.0:
            fb = u - (p.pg if j >= rem_now else 0.0)
            if u > (fb if fb > 0.0 else 0.0) + 1e-9:
                return False
    return True


def rollout_shield(p, s, on, rem, ub, a):
    """ub = worst-case bound for the W steps starting now. Returns (action, admitted, info)."""
    cmd, gf, bc = a
    cands = [(cmd, gf, bc, 0), (cmd, gf, 1.0, 1), (1.0, gf, 1.0, 2), (1.0, 1.0, 1.0, 3)]
    seen = set(); last = None; c_blocked = False
    g_fb = p.pg if (on and rem == 0) or (not on and p.d == 0) else 0.0
    unav0 = max(0.0, ub[0] - g_fb - p.p_inv)
    for c0, c1, c2, lvl in cands:
        key = (c0 > 0.5, round(c1, 9), round(c2, 9))
        if key in seen:
            continue
        seen.add(key)
        o = _step_u(p, s, on, rem, c0 > 0.5, c1, c2, ub[0])
        if o[1]:
            ex = rollout_excess(p, o[0], o[1], o[2], ub[1:])
        else:
            ex = rollout_excess(p, o[0], False, 0, ub[1:])
        ok_r = ex <= 1e-9 and o[6] <= unav0 + 1e-9
        ok_c = commitment_ok_pred(p, on, rem, o[2], o[1], ub)
        if ok_r and not ok_c:
            c_blocked = True
        last = (c0, c1, c2, lvl, ok_r and ok_c)
        if last[4]:
            return (c0, c1, c2), True, dict(level=lvl, c_blocked=c_blocked)
    return (last[0], last[1], last[2]), False, dict(level=3, c_blocked=c_blocked, forced=True)


def w_recoverable(p, s, on, rem, ub, thr=0.05):
    """Nekoei short-window recoverability (2.1, secondary): F rolled out for len(ub) steps from (s, on, rem) under ub has no
    step with a deficit (unserved power) above thr kW."""
    for u in ub:
        o = _step_u(p, s, on, rem, True, 1.0, 1.0, u)
        if o[6] > thr:
            return False
        s, on, rem = o[0], o[1], o[2]
    return True
