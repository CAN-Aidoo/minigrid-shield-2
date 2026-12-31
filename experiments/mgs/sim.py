# SPDX-License-Identifier: MIT
"""Continuous simulation of one arm on one site over maximal runs of consecutive usable operating days (PROTOCOL section 3,
"Continuous operation"): s0 = 0.6 x capacity, generator off at a run start, SoC and generator state carried across days.
Per day: F0_delta (F from the controller's state at ds on the same truth), A_delta = max(0, U^C - U^F0), adjusted fuel,
starts, interventions, forced steps, condition-C interventions, F3 steps, coverage, cross-day harm and (optional) the Nekoei
short-window recoverability metric. Shields:
  'none'  inner action applied;
  'cert'  certificate (R*, C), fixed-end window to de, intersection rule over the vintages usable at or before t, terminal
          s_min, R4 off; R5 (q = +inf) -> F all day; R7 (q = -inf) -> q_used = 0; F3: F on steps before a vintage
          covering [t, de) is usable;
  'roll'  Nekoei-style rollout shield (window W, coefficient c);
  'ffref' predecessor forecast-free full-window shield (reference, c = 1): rollout shield with W = steps to de."""
import json
import os
import time

import numpy as np

from . import config as C
from .conformal import DayVintages, q_used as _q_used
from .data import assert_dev, runs_of
from .plant import step, fallback_unserved
from .policies import PolicyView
from .reserve import WindowReserve, FALLBACK
from .rollout import ff_bound, rollout_shield, w_recoverable


class Arm:
    def __init__(self, policy, shield="none", bound="aci", alpha=0.10, W=None, c=1.0, roll_fit=None, nekoei=False,
                 name=None, log_bounds=False, latency=0, missing_vintages=()):
        self.policy = policy; self.shield = shield; self.bound = bound; self.alpha = alpha
        self.W = W; self.c = c; self.roll_fit = roll_fit; self.nekoei = nekoei
        self.log_bounds = log_bounds; self.latency = latency; self.missing = tuple(missing_vintages)
        self.name = name or f"{policy.name}|{shield}|{bound}|{alpha}|W{W}|c{c}"
        self.trace = True          # D2 option A (deviation 2026-12-31): record-only clause-2 trace, certified arms only
        self.trace_dir = None      # where trace files go (set by run.cell_eval); None -> the trace is kept inside the record


TRACE_FIELDS = ("j", "i", "s", "on", "rem", "inner_cmd", "inner_gf", "inner_bc", "cmd", "gf", "bc", "admitted", "level",
                "load", "pv", "x", "u_eff", "unserved_kW", "fuel_L", "started", "s_next")


def write_trace(arm, rec, buf, i0, L, V, x, versions, extra):
    """Clause-2 case (5.1: "site, day, arm, step, trace saved"): certified arm, covered day, A > tau_A. Record-only: called
    after the day's numbers are final; it reads the per-step buffer (raw objects, converted here) and writes a file."""
    rows = []
    for j, s, on, rem, a, a2, adm, lvl, vi, o in buf:
        ue = float(versions[vi][1][j - versions[vi][0]]) if vi is not None else None
        rows.append([j, i0 + j, float(s), bool(on), int(rem), float(a[0]), float(a[1]), float(a[2]), bool(a2[0] > 0.5),
                     float(a2[1]), float(a2[2]), bool(adm), int(lvl), float(L[j]), float(V[j]), float(x[j]), ue,
                     float(o[6]), float(o[8]), int(o[9]), float(o[0])])
    steps = [r[0] for r in rows if r[17] > 0.0]
    tr = dict(site=rec["site"], ds=str(rec["ds"]), arm=arm.name, A=rec["A"], U=rec["U"], U_F0=rec["U_F0"],
              start_state=dict(s=rec["s_ds"], on=rec["on_ds"], rem=rec["rem_ds"]), shortfall_steps=steps,
              fields=list(TRACE_FIELDS), steps=rows, **extra)
    rec["trace_steps"] = steps
    if arm.trace_dir is None:
        rec["trace"] = tr
        return
    os.makedirs(arm.trace_dir, exist_ok=True)
    fn = f"{arm.name.replace('|', '__')}__{str(rec['ds'])[:10]}.json"
    path = os.path.join(arm.trace_dir, fn)
    tmp = path + ".tmp"
    json.dump(tr, open(tmp, "w"), default=str)
    os.replace(tmp, path)
    rec["trace_path"] = os.path.relpath(path, C.ROOT)


def latest_vintage(fc, i):
    """Latest issued vintage at grid index i (frozen schedule: every 72 steps from midnight); returns (array, lead offset)."""
    j = i - (i % 72)
    for _ in range(8):
        try:
            return fc.vintage(j), i - j
        except KeyError:
            j -= 72
    raise KeyError(f"no vintage before {i}")


def last_measured(site, i):
    """Last finite causal net load strictly before index i (n_{t-1}); None if none in the previous 24 h."""
    xc = site.x_c
    for k in range(i - 1, max(-1, i - 289), -1):
        v = xc[k]
        if v == v:
            return float(v)
    return None


def simulate(site, fc, sigT, p, days, arm, levels=None, view_nh=None):
    """days: list of operating-day dicts (site.operating_days). levels: {ds: dict(q, mode, S_sigma, S_const)} for 'cert'.
    view_nh: optional callable i -> (forecast array, offset) replacing the latest vintage (perfect-forecast tests).
    Returns list of per-day records."""
    recs = []
    pol = arm.policy
    v = PolicyView(p)
    for run in runs_of(days):
        s, on, rem = C.S0_FRAC * p.batt, False, 0
        sR, onR, remR = s, on, rem                      # F from the run start (cross-day harm)
        pol.reset()
        for di, day in enumerate(run):
            i0 = day["i0"]
            assert_dev([day["de"] - np.timedelta64(5, "m")], "simulate")
            L, V, nf = site.day_truth(i0)
            x = L - V
            U_F0, sF_end, _, _ = fallback_unserved(p, s, on, rem, L, V)
            U_R, sR, onR, remR = fallback_unserved(p, sR, onR, remR, L, V)
            s_ds = s
            rec = dict(site=site.code, ds=day["ds"], run_day=di, filled=nf, s_ds=s_ds, on_ds=on, rem_ds=rem)
            fuel = U = 0.0; starts = interv = forced = forced_after = c_int = f3 = cov_steps = 0
            nek = {}
            first_adm = None
            mode, qu = "none", None
            versions = []
            S_day = None
            if arm.shield == "cert":
                lv = levels[day["ds"]]
                mode = lv["mode"]; qu = _q_used(lv["q"], mode)
                S_day = lv["S_const"] if arm.bound == "const" else lv["S_sigma"]
                if mode != "R5":
                    offs = [72 * k + arm.latency for k in range(4)]
                    dv = DayVintages(fc, sigT, i0, issue_offsets=offs, missing=arm.missing,
                                     constant_sigma=(arm.bound == "const"))
                    for st, ue in dv.eff_versions(qu):
                        versions.append((st, ue, WindowReserve(p, ue, p.s_min)))
                    if arm.log_bounds:
                        rec["log_nh"] = dv.nh.copy(); rec["log_sg"] = dv.sg.copy()
                        rec["log_ueff"] = np.full(C.P, np.nan)
            vi = -1
            t_ctl = 0.0
            tbuf = [] if (arm.trace and arm.shield == "cert") else None
            for j in range(C.P):
                i = i0 + j
                v.t = i; v.s = s; v.on = on; v.rem = rem; v.tod = i % C.P
                if view_nh is None:
                    v.nh, v.nh_off = latest_vintage(fc, i)
                else:
                    v.nh, v.nh_off = view_nh(i)
                t1 = time.perf_counter()
                a = pol.act(v)
                adm = True; lvl = 0
                if arm.shield == "cert":
                    if mode == "R5":
                        a2, adm, lvl = FALLBACK, False, 3
                    else:
                        while vi + 1 < len(versions) and versions[vi + 1][0] <= j:
                            vi += 1
                        if vi < 0:                                  # F3
                            a2, adm, lvl = FALLBACK, False, 3; f3 += 1
                        else:
                            st, ue, wr = versions[vi]
                            if arm.log_bounds:
                                rec["log_ueff"][j] = ue[j - st]
                            cov_steps += int(x[j] <= ue[j - st])
                            a2, adm, info = wr.certify(j - st, s, on, rem, a)
                            lvl = info["level"]
                            c_int += int(bool(info.get("c_blocked")) and lvl > 0)
                            if not adm:
                                forced += 1
                                if first_adm is not None:
                                    forced_after += 1
                            elif first_adm is None:
                                first_adm = j
                elif arm.shield in ("roll", "ffref"):
                    rf = arm.roll_fit
                    nl = last_measured(site, i)
                    nl = rf["N_max"] if nl is None else nl
                    W = arm.W if arm.shield == "roll" else C.P - j
                    ub = ff_bound(nl, W, rf["N_max"], rf["r_up"], arm.c)
                    a2, adm, info = rollout_shield(p, s, on, rem, ub, a)
                    lvl = info["level"]
                    c_int += int(bool(info.get("c_blocked")) and lvl > 0)
                    forced += int(not adm)
                else:
                    a2 = a
                t_ctl += time.perf_counter() - t1
                if a2 != tuple(a):
                    interv += 1
                o = step(p, s, on, rem, a2[0] > 0.5, a2[1], a2[2], L[j], V[j])
                if tbuf is not None:            # raw references only; converted in write_trace (rare)
                    tbuf.append((j, s, on, rem, tuple(a), a2, adm, lvl, (vi if (mode != "R5" and vi >= 0) else None), o))
                s, on, rem = o[0], o[1], o[2]
                fuel += o[8]; U += o[6] * p.dt; starts += o[9]
                if arm.nekoei and arm.roll_fit is not None:
                    nl = last_measured(site, i + 1)
                    nl = arm.roll_fit["N_max"] if nl is None else nl
                    for Wn in (p.d + 1, 3 * p.d):
                        ub = ff_bound(nl, Wn, arm.roll_fit["N_max"], arm.roll_fit["r_up"], 1.0)
                        nek[Wn] = nek.get(Wn, 0) + int(w_recoverable(p, s, on, rem, ub))
            A = max(0.0, U - U_F0)
            rec.update(fuel_raw=fuel, fuel_adj=fuel + C.FUEL_ADJ * (s_ds - s), U=U, U_F0=U_F0, A=A, AS=int(A > C.TAU_A),
                       starts=starts, interventions=interv, forced=forced, forced_after_first=forced_after, c_int=c_int,
                       f3_steps=f3, mode=mode, q_used=qu, S=S_day,
                       covered=(None if arm.shield != "cert" else (True if mode == "R5" else bool(S_day <= qu))),
                       cov_step_share=(cov_steps / max(1, C.P - f3) if arm.shield == "cert" and mode != "R5" else None),
                       s_de=s, sF0_de=sF_end, soc_deficit_vs_F0=sF_end - s, U_Frun=U_R, ctl_time_s=t_ctl)
            for Wn, cnt in nek.items():
                rec[f"nekoei_W{Wn}_steps"] = cnt
                rec[f"nekoei_W{Wn}_day_safe"] = int(cnt == C.P)
            if tbuf is not None and rec["covered"] and rec["AS"]:
                write_trace(arm, rec, tbuf, i0, L, V, x, versions,
                            dict(mode=mode, q_used=qu, S=S_day, bound=arm.bound, alpha=arm.alpha))
            recs.append(rec)
    return recs


def policy_free_levels(fc, sigT, site, days, cal_scores_sigma, cal_scores_const, alpha, bound, aci=None):
    """Per-day (q, mode, S) for one site, alpha and bound type over the given days in calendar order. ACI state is updated
    on every usable day (policy-free). Returns ({ds: dict}, aci)."""
    from .conformal import fixed_level
    out = {}
    if bound == "const":
        qf = fixed_level(cal_scores_const, alpha)
    elif bound == "split":
        qf = fixed_level(cal_scores_sigma, alpha)
    for day in days:
        L, V, _ = site.day_truth(day["i0"])
        x = L - V
        S_s = DayVintages(fc, sigT, day["i0"]).score(x)
        S_c = DayVintages(fc, sigT, day["i0"], constant_sigma=True).score(x)
        if bound == "aci":
            q, mode = aci.level()
            err = aci.update(S_s)
        else:
            q, mode = qf, ("R5" if qf == float("inf") else "normal")
            S = S_c if bound == "const" else S_s
            err = int(S > q)
        out[day["ds"]] = dict(q=q, mode=mode, S_sigma=S_s, S_const=S_c, err=err)
    return out, aci
