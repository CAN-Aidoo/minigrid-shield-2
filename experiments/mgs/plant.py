# SPDX-License-Identifier: MIT
"""Single-bus PV-battery-diesel plant (predecessor model, /home/claude/minigrid-shield/experiments/sim/plant.py, re-written
with the same equations; attribute names follow theory/check_p1p2.py `Par` so the theory tests can run on this code (V6)).
Bus identity, every step: pv + g + p_dis = load - unserved + p_chg + dump."""
from dataclasses import dataclass, replace

from . import config as C


@dataclass(frozen=True)
class Params:
    dt: float                 # h
    p_inv: float              # kW
    eta_c: float
    eta_d: float
    s_min: float              # kWh
    s_max: float              # kWh
    pg: float                 # kW rated (kappa x N_net)
    pg_min: float             # kW
    d: int                    # start delay (steps)
    fuel_a: float = C.FUEL_A  # L/kWh
    fuel_b: float = 0.0       # L/h (0.08 x rated kW)
    N_L: float = float("nan")
    N_net: float = float("nan")
    kappa: float = float("nan")
    site: str = ""

    def but(self, **kw):
        return replace(self, **kw)

    @property
    def batt(self):
        return self.s_max / C.SOC_MAX_FRAC


def site_params(N_L, N_net, kappa, d, site="", dt=C.DT_H, batt_h=C.BATT_H):
    """Section 3: battery batt_h x N_L kWh, SoC 20-100 %, eta 0.95, P_inv = 1.2 N_L, P_g = kappa N_net, min load 30 %,
    fuel 0.25 L/kWh + 0.08 L/h per kW rated, start delay d."""
    batt = batt_h * N_L
    pg = kappa * N_net
    return Params(dt=dt, p_inv=C.P_INV_RATIO * N_L, eta_c=C.ETA_C, eta_d=C.ETA_D, s_min=C.SOC_MIN_FRAC * batt,
                  s_max=C.SOC_MAX_FRAC * batt, pg=pg, pg_min=C.GEN_MIN_FRAC * pg, d=int(d), fuel_a=C.FUEL_A,
                  fuel_b=C.FUEL_B_FRAC * pg, N_L=N_L, N_net=N_net, kappa=kappa, site=site)


def step(p, s, on, rem, cmd, gf, bc, load, pv):
    """One step. State (s kWh, on = commanded on/starting/running, rem = steps until available). cmd: bool.
    Returns (s2, on2, rem2, g, p_dis, p_chg, unserved, dump, fuel, started, avail)."""
    dt = p.dt
    started = 0
    if cmd:
        if not on:
            on, rem, started = True, p.d, 1
    else:
        on, rem = False, 0
    avail = on and rem == 0
    if avail:
        g = gf * p.pg
        if g < p.pg_min:
            g = p.pg_min
        if g > p.pg:
            g = p.pg
    else:
        g = 0.0
    fuel = (p.fuel_a * g + p.fuel_b) * dt if on else 0.0
    net = load - pv - g
    p_dis = p_chg = un = dump = 0.0
    if net > 0.0:
        cap = bc * p.p_inv
        a = (s - p.s_min) * p.eta_d / dt
        if a < cap:
            cap = a
        if cap < 0.0:
            cap = 0.0
        p_dis = net if net < cap else cap
        un = net - p_dis
        s2 = s - p_dis / p.eta_d * dt
    else:
        sur = -net
        cap = p.p_inv
        room = (p.s_max - s) / (p.eta_c * dt)
        if room < cap:
            cap = room
        if cap < 0.0:
            cap = 0.0
        p_chg = sur if sur < cap else cap
        dump = sur - p_chg
        s2 = s + p_chg * p.eta_c * dt
    rem2 = rem - 1 if (on and rem > 0) else rem
    return s2, on, rem2, g, p_dis, p_chg, un, dump, fuel, started, avail


def step_x(p, s, on, rem, cmd, gf, bc, x):
    """Net-load form (x = load - pv), as theory/check_p1p2.py `plant`: returns (s2, on2, rem2, unserved)."""
    if x >= 0.0:
        o = step(p, s, on, rem, cmd, gf, bc, x, 0.0)
    else:
        o = step(p, s, on, rem, cmd, gf, bc, 0.0, -x)
    return o[0], o[1], o[2], o[6]


def fallback_unserved(p, s, on, rem, L, V):
    """Unserved energy (kWh) of F over the arrays L, V from state (s, on, rem); returns (U, s_end, on, rem)."""
    U = 0.0
    for k in range(len(L)):
        o = step(p, s, on, rem, True, 1.0, 1.0, L[k], V[k])
        s, on, rem = o[0], o[1], o[2]
        U += o[6] * p.dt
    return U, s, on, rem
