# SPDX-License-Identifier: MIT
"""Certificate (R*, C) on the fixed-end window [t, de) (PROTOCOL 4.3), the same algorithm as theory/check_p1p2.py `shield`
(the reference algorithm; V6 checks equality):
  - reserve: backward recursion r_L = r_term, r_k = min(s_max, max(s_min, r_{k+1} + c_k)); a window that clips at s_max is
    infeasible and never certifies (R1);
  - candidates (a, battery allowance raised, generator on, full fallback F), de-duplicated on exact tuples so F is tried last
    (R2); a candidate is admitted iff its worst-case next SoC >= R*(next) - TOL_S, its unserved power this step <= the
    unavoidable shortfall + tol_p (D4: tol_p = 1e-9 kW + TOL_S eta_d / dt), and commitment condition C holds on the steps
    inside the window (C7);
  - no candidate admitted: F is applied (counted as a forced step).
`WindowReserve` is a cached form for a fixed bound array over [ds, de): it gives bit-identical R* (the same floating-point
operations in the same order) at O(d) per query instead of O(window)."""
from . import config as C
from .plant import step_x


def _c(p, D):
    return min(D, p.p_inv) * p.dt / p.eta_d if D > 0 else -min(-D, p.p_inv) * p.dt * p.eta_c


def reserve(p, u, rh, r_term):
    """R* over the bound array u (steps after the current one), generator unavailable on the first rh of them.
    Returns (R*, infeasible)."""
    r = r_term
    inf = r_term > p.s_max + 1e-12
    for k in range(len(u) - 1, -1, -1):
        D = u[k] - (p.pg if k >= rh else 0.0)
        c = min(D, p.p_inv) * p.dt / p.eta_d if D > 0 else -min(-D, p.p_inv) * p.dt * p.eta_c
        r = r + c
        if r < p.s_min:
            r = p.s_min
        elif r > p.s_max:
            r = p.s_max
            inf = True
    return r, inf


def rho(p, on, rem):
    return rem if on else p.d


def commitment_ok(p, on, rem, rem2, on2, ub):
    """Condition C (predecessor), checked only on steps inside the window ub[0..len-1] (C7)."""
    m = rem2 if on2 else p.d
    rem_now = rem if on else p.d
    for j in range(1, min(m, len(ub) - 1) + 1):
        v = ub[j] - p.p_inv
        if v > 0:
            fb = v - (p.pg if j >= rem_now else 0.0)
            if v > max(fb, 0.0) + 1e-9:
                return False
    return True


FALLBACK = (1.0, 1.0, 1.0)


def _candidates(a):
    cmd, gf, bc = a
    return [(cmd, gf, bc, 0), (cmd, gf, 1.0, 1), (1.0, gf, 1.0, 2), (1.0, 1.0, 1.0, 3)]


def certify(p, s, on, rem, ub, r_term, a, R_of=None):
    """Shield one action. ub[0] = bound at the current step, ub[1:] = rest of the window to de. r_term = terminal reserve.
    R_of(rh) -> (R*, infeasible) for ub[1:] (cached form); default: direct recursion.
    Returns (action, admitted, info) with info = dict(level, c_blocked, R)."""
    tolp = C.tol_p(p.eta_d, p.dt)
    seen = []
    gF = p.pg if (on and rem == 0) or ((not on) and p.d == 0) else 0.0
    unav0 = max(0.0, ub[0] - gF - p.p_inv)
    c_blocked = False
    Rlast = None
    for cmd, gf, bc, lvl in _candidates(a):
        key = (cmd > 0.5, gf, bc)
        if key in seen:
            continue
        seen.append(key)
        s2, on2, rem2, un = step_x(p, s, on, rem, cmd > 0.5, gf, bc, ub[0])
        rh = rho(p, on2, rem2)
        R, inf = R_of(rh) if R_of is not None else reserve(p, ub[1:], rh, r_term)
        Rlast = R
        if inf:
            continue
        ok_r = s2 >= R - C.TOL_S and un <= unav0 + tolp
        ok_c = commitment_ok(p, on, rem, rem2, on2, ub)
        if ok_r and not ok_c:
            c_blocked = True
        if ok_r and ok_c:
            return (cmd, gf, bc), True, dict(level=lvl, c_blocked=c_blocked, R=R)
    return FALLBACK, False, dict(level=3, c_blocked=c_blocked, R=Rlast, forced=True)


class WindowReserve:
    """Cached R* for a fixed bound array ub_day over the day's steps [0, n) with terminal r_term at n (fixed end de).
    For the window starting at step t (ub = ub_day[t:]), R*(next state, rh) = reserve(p, ub_day[t+1:], rh, r_term)."""

    def __init__(self, p, ub_day, r_term):
        self.p = p
        self.u = [float(v) for v in ub_day]
        n = len(self.u)
        self.n = n
        self.r_term = r_term
        ron = [0.0] * (n + 1)
        inf_on = [False] * (n + 1)
        r = r_term
        inf = r_term > p.s_max + 1e-12
        ron[n] = r; inf_on[n] = inf
        pg = p.pg
        for j in range(n - 1, -1, -1):
            D = self.u[j] - pg
            c = min(D, p.p_inv) * p.dt / p.eta_d if D > 0 else -min(-D, p.p_inv) * p.dt * p.eta_c
            r = r + c
            if r < p.s_min:
                r = p.s_min
            elif r > p.s_max:
                r = p.s_max
                inf = True
            ron[j] = r; inf_on[j] = inf
        self.ron, self.inf_on = ron, inf_on

    def R(self, t, rh):
        """reserve(p, ub_day[t+1:], rh, r_term), bit-identical."""
        p = self.p
        L = self.n - (t + 1)
        if L <= 0:
            return self.r_term, self.r_term > p.s_max + 1e-12
        j = t + 1 + min(rh, L)
        r = self.ron[j]
        inf = self.inf_on[j]
        for jj in range(j - 1, t, -1):          # steps without the generator (k < rh), backward
            D = self.u[jj] - 0.0
            c = min(D, p.p_inv) * p.dt / p.eta_d if D > 0 else -min(-D, p.p_inv) * p.dt * p.eta_c
            r = r + c
            if r < p.s_min:
                r = p.s_min
            elif r > p.s_max:
                r = p.s_max
                inf = True
        return r, inf

    def certify(self, t, s, on, rem, a):
        return certify(self.p, s, on, rem, self.u[t:], self.r_term, a, R_of=lambda rh: self.R(t, rh))
