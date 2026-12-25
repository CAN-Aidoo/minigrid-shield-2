# SPDX-License-Identifier: MIT
"""V1-V21 (PROTOCOL section 6). Each check returns dict(status PASS|FAIL, measured, tolerance, evidence). Development data
only (calibration days unless stated); no scored run; nothing under results/raw/."""
import importlib.util
import json
import os
import subprocess
import sys
import time

import numpy as np
import pandas as pd

from . import config as C
from .data import HeldoutError, assert_dev, calibration_days, evaluation_days, load_extra, load_sites
from .fit import artefacts, kappas
from .plant import Params, fallback_unserved, site_params, step, step_x
from .policies import CycleCharging, Fallback, LoadFollowing, NeverOn, PolicyView, RandomPolicy
from .reserve import WindowReserve, certify, reserve
from .rollout import ff_bound, rollout_shield
from .sim import Arm, policy_free_levels, simulate

OUT = os.path.join(C.ROOT, "results/validation")


def R(status, measured, tolerance, evidence=""):
    return dict(status="PASS" if status else "FAIL", measured=measured, tolerance=tolerance, evidence=evidence)


def _site(s, kappa=1.0, d=3):
    A = artefacts(); S = load_sites()
    a = A[s]
    p = site_params(a["size"]["N_L"], a["size"]["N_net"], kappa, d, site=s)
    return S[s], a, p


# ------------------------------------------------------------------ V1
def v1():
    worst_p = worst_b = 0.0; n = 0; nd = 0
    rng = np.random.default_rng(1)
    for s in C.PRIMARY:
        site, a, _ = _site(s)
        for kappa in (0.4, 1.0):
            for d in C.D_LEVELS:
                p = site_params(a["size"]["N_L"], a["size"]["N_net"], kappa, d, site=s)
                for day in calibration_days(site)[:5]:
                    L, V, _ = site.day_truth(day["i0"])
                    soc, on, rem = float(rng.uniform(p.s_min, p.s_max)), False, 0
                    s0 = soc; led = 0.0
                    for j in range(C.P):
                        o = step(p, soc, on, rem, rng.random() < 0.4, float(rng.random()), float(rng.random()), L[j], V[j])
                        res = V[j] + o[3] + o[4] - (L[j] - o[6] + o[5] + o[7])
                        worst_p = max(worst_p, abs(res)); n += 1
                        led += (o[5] * p.eta_c - o[4] / p.eta_d) * p.dt
                        soc, on, rem = o[0], o[1], o[2]
                    worst_b = max(worst_b, abs((soc - s0) - led)); nd += 1
    return R(worst_p <= 1e-9 and worst_b <= 1e-7, dict(max_bus_residual_kW=worst_p, max_battery_ledger_kWh=worst_b, steps=n,
                                                         days=nd), "1e-9 kW per step; 1e-7 kWh per day",
             "random actions on 5 calibration site-days x 4 sites x kappa {0.4,1.0} x d {3,6}")


# ------------------------------------------------------------------ V2
def v2():
    bad = 0; cases = 0
    for d in C.D_LEVELS:
        p = site_params(3.0, 2.0, 1.0, d)
        for t_cmd in (0, 5, 17):
            soc, on, rem = p.s_max, False, 0
            for j in range(40):
                o = step(p, soc, on, rem, j >= t_cmd, 0.5, 1.0, 1.0, 0.0)
                if t_cmd <= j < t_cmd + d:
                    bad += int(o[3] != 0.0)
                if j >= t_cmd + d:
                    bad += int(not (o[3] > 0.0))
                if j < t_cmd:
                    bad += int(o[3] != 0.0)
                soc, on, rem = o[0], o[1], o[2]
            cases += 1
    return R(bad == 0, dict(violations=bad, cases=cases), "exact", "command at t from off: g = 0 on t..t+d-1, g > 0 from t+d")


# ------------------------------------------------------------------ V3
def _records_hash(recs):
    import hashlib
    h = hashlib.sha256()
    for r in recs:
        for k in sorted(r):
            v = r[k]
            h.update(k.encode()); h.update(repr(v.tolist() if isinstance(v, np.ndarray) else v).encode())
    return h.hexdigest()


def v3():
    site, a, p = _site("S08", 0.8, 3)
    days = calibration_days(site)[:10]
    out = []
    for _ in range(2):
        aci_lv, _ = policy_free_levels(a["fc"], a["sigT"], site, days, a["cal_S_sigma"], a["cal_S_const"], 0.10, "split")
        arm = Arm(RandomPolicy(), "cert", "split", 0.10)
        r1 = simulate(site, a["fc"], a["sigT"], p, days, arm, aci_lv)
        arm2 = Arm(LoadFollowing(), "roll", W=4, c=0.5, roll_fit=dict(N_max=a["size"]["N_max"], r_up=a["size"]["r_up"]))
        r2 = simulate(site, a["fc"], a["sigT"], p, days, arm2)
        for r in r1 + r2:
            r.pop("ctl_time_s")
        out.append(_records_hash(r1 + r2))
    return R(out[0] == out[1], dict(hash_run1=out[0], hash_run2=out[1], site_days=len(days)), "bit-identical",
             "random policy under certificate + LF under rollout shield, S08, 10 calibration site-days, run twice")


# ------------------------------------------------------------------ V4
def v4():
    ev = {}
    ok = True
    # loader raises on a held-out stamp, passes on the last development stamp, unlock without G2 still raises
    try:
        assert_dev([C.HELDOUT], "test"); ev["raises_on_heldout"] = False; ok = False
    except HeldoutError:
        ev["raises_on_heldout"] = True
    try:
        assert_dev([C.HELDOUT - pd.Timedelta("5min")], "test"); ev["passes_dev"] = True
    except HeldoutError:
        ev["passes_dev"] = False; ok = False
    os.environ[C.HELDOUT_UNLOCK_ENV] = "1"
    try:
        assert_dev([C.HELDOUT], "test"); ev["unlock_without_G2_raises"] = False; ok = False
    except HeldoutError:
        ev["unlock_without_G2_raises"] = True
    finally:
        os.environ.pop(C.HELDOUT_UNLOCK_ENV, None)
    ev["unlock_flag_set"] = os.environ.get(C.HELDOUT_UNLOCK_ENV) is not None
    ok &= not ev["unlock_flag_set"]
    # every cached array ends before HELDOUT
    S = load_sites()
    ev["max_grid_ts"] = str(max(s.ts[-1] for s in S.values()))
    ok &= all(s.ts[-1] < C.HELDOUT for s in S.values())
    # raw rows: the parquet read filter, and rows moved across 2024-09-01 by the clock fix
    import pyarrow.parquet as pq
    sys.path.insert(0, os.path.join(C.ROOT, "experiments"))
    import data_prep as dp
    t = pq.read_table(C.SRC, columns=["timestamp_local", "Project_Name"],
                      filters=[("timestamp_local", "<", C.HELDOUT)]).to_pandas()
    ev["raw_rows_read_ge_heldout"] = int((t["timestamp_local"] >= C.HELDOUT).sum())
    names = sorted(t["Project_Name"].dropna().unique())
    off = {r["site"]: r["offset_h"] for _, r in pd.read_csv(os.path.join(C.ROOT, "results/pilot/clock.csv")).iterrows()}
    moved = 0
    for k, nme in enumerate(names):
        ts = t.loc[t["Project_Name"] == nme, "timestamp_local"].sort_values().reset_index(drop=True)
        on_day = (ts >= dp.SWITCH_DAY) & (ts < dp.SWITCH_DAY + pd.Timedelta("1D"))
        i = ts.diff()[on_day].idxmax()
        shifted = ts[ts < ts[i]] + pd.Timedelta(hours=int(off[f"S{k+1:02d}"]))
        moved += int((shifted >= C.HELDOUT).sum())
    ev["rows_moved_across_heldout_by_clock_fix"] = moved
    ok &= moved == 0 and ev["raw_rows_read_ge_heldout"] == 0
    # fitted artefacts: max target timestamp < CAL_END
    A = artefacts(C.PRIMARY + C.SECONDARY)
    mx = {}
    for s in C.PRIMARY + C.SECONDARY:
        for k, v in A[s]["max_target_ts"].items():
            mx[f"{s}:{k}"] = v
    mx["design:kappa_low"] = A["_design"]["max_target_ts"]
    mx["rollout_c_tuning_window_end"] = str(C.CAL_END - pd.Timedelta("5min"))
    from .sacenv import build_days  # noqa: F401  (SAC env reads calibration days only, asserted in build_days)
    mx["sac_env_days_end"] = str(max(d["de"] for s in C.PRIMARY for d in calibration_days(S[s])) - pd.Timedelta("5min"))
    bad = [k for k, v in mx.items() if pd.Timestamp(v) >= C.CAL_END]
    ev["artefact_max_target_ts"] = mx; ev["artefacts_not_before_cal_end"] = bad
    ok &= not bad
    hd = sorted(os.listdir(os.path.join(C.ROOT, "heldout")))
    ev["heldout_dir"] = hd
    ok &= hd == ["README.md"]
    return R(ok, ev, "0 held-out rows; all artefacts < 2024-06-01 12:00; heldout/ = README.md only", "")


# ------------------------------------------------------------------ V5
def v5():
    rng = np.random.default_rng(5)
    worst = 0.0
    for _ in range(1000):
        n = int(rng.integers(0, 24))
        P_inv = float(rng.uniform(5, 50))
        D = rng.uniform(0, P_inv, n + 1)
        p = Params(dt=1.0, p_inv=P_inv, eta_c=0.95, eta_d=1.0, s_min=float(rng.uniform(0, 50)), s_max=1e9, pg=0.0,
                   pg_min=0.0, d=0)
        Rs, inf = reserve(p, list(D), 10 ** 6, p.s_min)
        h = p.s_min + D.sum() * 1.0
        worst = max(worst, abs(Rs - h) / max(abs(h), 1e-12))
        assert not inf
    return R(worst <= 1e-6, dict(max_rel_err=worst, cases=1000), "1e-6 relative",
             "R* (P_g = 0, eps = 0, eta_d = 1, dt = 1 h, 0 <= D_k <= P_inv, no clipping, n+1 terms) vs Eq. (13) in energy units")


# ------------------------------------------------------------------ V6
def _theory_module():
    spec = importlib.util.spec_from_file_location("check_p1p2", os.path.join(C.ROOT, "theory/check_p1p2.py"))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    m.Par.fuel_a = C.FUEL_A; m.Par.fuel_b = 0.0     # fuel is not used by the theory tests; the real plant needs the fields
    return m


def _patch(m):
    from . import reserve as rs
    m.plant = lambda p, s, on, rem, cmd, gf, bc, x: step_x(p, s, on, rem, bool(cmd), gf, bc, x)
    m.reserve = rs.reserve
    m.commitment_ok = rs.commitment_ok
    m.shield = lambda p, s, on, rem, ub, r_term, a: rs.certify(p, s, on, rem, list(ub), r_term, a)[:2]
    return m


def _run_theory(m):
    out = {}
    out["P1i_sound"] = m.check_P1i(np.random.default_rng(1))
    out["P1i_EF_outside_bound"] = m.check_P1i_EF(np.random.default_rng(2))
    out["P1i_monotone_in_eps_k"] = m.check_monotone(np.random.default_rng(3))
    out["P1ii_aci_drift"] = m.check_P1ii(np.random.default_rng(4), shift="drift")
    out["P1ii_aci_regime"] = m.check_P1ii(np.random.default_rng(5), shift="regime", alpha=0.05, gamma=0.01)
    out["P1ii_EF_per_step_bounds"] = m.check_per_step_not_enough(np.random.default_rng(6))
    out["P2_reissue"] = m.check_P2_reissue(np.random.default_rng(7))
    out["P2_EF_latest_only_cover"] = m.check_P2_EF_latest_only(np.random.default_rng(8))
    out["REV_D6_D2_switch_and_qinf"] = m.check_D6_D2(np.random.default_rng(14))
    out["V6c_fixed_end_window"] = m.check_fixed_end(np.random.default_rng(15))
    out["V6c_R7"] = m.check_R7(np.random.default_rng(16))
    out["V6c_R7_stress"] = m.check_R7_days(np.random.default_rng(17))
    return out


def _jsonable(o):
    if isinstance(o, dict):
        return {k: _jsonable(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_jsonable(v) for v in o]
    if isinstance(o, (np.floating, np.integer)):
        return o.item()
    return o


def v6():
    ref = _run_theory(_theory_module())
    real = _run_theory(_patch(_theory_module()))
    ev = dict(script=_jsonable(ref), real_code=_jsonable(real))
    ok = True
    a = real
    sound = dict(P1i=a["P1i_sound"]["violations"], P2_intersection=a["P2_reissue"]["intersection"]["violations"],
                 P2_latest=a["P2_reissue"]["latest"]["violations"],
                 R5_drift=a["P1ii_aci_drift"]["q_inf_days_with_A_or_err"] + a["P1ii_aci_drift"]["shortfall_without_err"],
                 R5_regime=a["P1ii_aci_regime"]["q_inf_days_with_A_or_err"] + a["P1ii_aci_regime"]["shortfall_without_err"],
                 D6_D2=a["REV_D6_D2_switch_and_qinf"]["days_A_gt_tau"])
    ev["a_sound_violations"] = sound
    ok &= all(v == 0 for v in sound.values())
    ef = {}
    for k, key in (("P1i_EF_outside_bound", "broke"), ("P2_EF_latest_only_cover", "broke")):
        ef[k] = (a[k][key], ref[k][key])
    ef["P1ii_EF_per_step_bounds"] = (a["P1ii_EF_per_step_bounds"]["window_miss_rate"], ref["P1ii_EF_per_step_bounds"]["window_miss_rate"])
    ev["b_expected_failures_real_vs_script"] = ef
    ok &= all(r > 0 and abs(r - s) <= 0.10 * s for r, s in ef.values())
    fe = a["V6c_fixed_end_window"]["intersection"]
    c = dict(fixed_end_A_days=fe["days_A_gt_tau"], fixed_end_forced_after_first=fe["forced_steps_after_first_admission"],
             R7_clause2=a["V6c_R7"]["clause2_violations"], R7_shortfall_without_err=a["V6c_R7"]["shortfall_without_err"],
             R7_stress_inside_with_A=a["V6c_R7_stress"]["inside_days_with_A"])
    ev["c_fixed_end_and_R7"] = c
    ok &= all(v == 0 for v in c.values())
    # (d) 10,000 random states: real shield (direct and cached) vs script shield; R* within 1e-9
    m = _theory_module()
    rng = np.random.default_rng(66)
    mism = 0; mism_cache = 0; rdiff = 0.0
    S = load_sites(); A = artefacts()
    for i in range(10000):
        if i % 2:
            pp = m.Par(kappa=float(rng.choice([0.4, 0.6, 0.8, 1.0, 1.2])), d=int(rng.choice([0, 1, 2, 3, 6])),
                       p_inv=float(rng.choice([60, 90, 120])))
            n = int(rng.integers(2, 96)); ub = m.day_profile(rng)[-n:] + rng.uniform(0, 40, n)
        else:
            s = C.PRIMARY[i % 8 // 2]; a_ = A[s]
            pp = site_params(a_["size"]["N_L"], a_["size"]["N_net"], float(rng.choice(kappas())),
                             int(rng.choice(C.D_LEVELS)), site=s)
            site = S[s]; day = calibration_days(site)[int(rng.integers(0, 50))]
            L, V, _ = site.day_truth(day["i0"]); n = int(rng.integers(2, C.P))
            ub = (L - V)[-n:] + rng.uniform(0, 1.0, n) * a_["size"]["N_net"]
        ub = [float(u) for u in ub]
        on = bool(rng.random() < 0.5); rem = int(rng.integers(0, pp.d + 1)) if on else 0
        st = float(rng.uniform(pp.s_min, pp.s_max))
        act = (float(rng.random() < 0.5), float(rng.random()), float(rng.random()))
        r_term = pp.s_min if rng.random() < 0.8 else float(rng.uniform(pp.s_min, pp.s_max))
        ref_a = m.shield(pp, st, on, rem, ub, r_term, act)
        mine = certify(pp, st, on, rem, ub, r_term, act)
        if (tuple(mine[0]) != tuple(ref_a[0])) or (mine[1] != ref_a[1]):
            mism += 1
        wr = WindowReserve(pp, ub, r_term)
        cached = wr.certify(0, st, on, rem, act)
        if (tuple(cached[0]) != tuple(mine[0])) or cached[1] != mine[1]:
            mism_cache += 1
        rh = int(rng.integers(0, pp.d + 1))
        r1 = m.reserve(pp, ub[1:], rh, r_term); r2 = reserve(pp, ub[1:], rh, r_term); r3 = wr.R(0, rh)
        rdiff = max(rdiff, abs(r1[0] - r2[0]), abs(r1[0] - r3[0]))
        if r1[1] != r2[1] or r1[1] != r3[1]:
            rdiff = max(rdiff, 1.0)
    ev["d_mismatch_vs_script"] = mism; ev["d_mismatch_cached_vs_direct"] = mism_cache; ev["d_max_Rstar_diff_kWh"] = rdiff
    ok &= mism == 0 and mism_cache == 0 and rdiff <= 1e-9
    ev["e_monotone_violations"] = a["P1i_monotone_in_eps_k"]["violations"]; ev["e_pairs"] = a["P1i_monotone_in_eps_k"]["pairs"]
    ok &= ev["e_monotone_violations"] == 0 and ev["e_pairs"] >= 3000 * 0.9
    ev["identical_to_script_outputs"] = json.dumps(ev["script"], sort_keys=True, default=str) == json.dumps(ev["real_code"], sort_keys=True, default=str)
    return R(ok, {k: v for k, v in ev.items() if k not in ("script", "real_code")} | dict(script=ev["script"], real_code=ev["real_code"]),
             "(a) 0; (b) >= 1 and within 10% of script; (c) 0; (d) 0 mismatches, 1e-9 kWh; (e) 0 on 3,000 pairs",
             "theory/check_p1p2.py tests re-run with experiments/mgs plant, reserve, commitment C and certify substituted")


# ------------------------------------------------------------------ V7
def v7():
    sys.path.insert(0, os.path.join(C.ROOT, "experiments"))
    import data_prep as dp
    X = load_extra()
    rows = {}; ok_all = True; repro_ok = True
    ref = pd.read_csv(os.path.join(C.ROOT, "results/pilot/reconstruction_error.csv"))
    for s in C.PRIMARY + C.SECONDARY:
        e = X[s]; days = e["days"]; idx = days.index
        P = e["pv_W"].astype(float).reshape(len(idx), 288); S_ = e["soc"].astype(float).reshape(len(idx), 288)
        obs = e["observed"].reshape(len(idx), 288)
        every = np.ones(len(idx), bool)
        flag, daylight, plateau = dp.curtailment(P, S_, every)
        M = np.where(flag, np.nan, P)
        comp = days["complete"].to_numpy(); nd = daylight.sum(1)
        share = np.where(nd > 0, (flag & daylight).sum(1) / np.maximum(nd, 1), 1.0)
        rng = np.random.default_rng(dp.SEED); fold = rng.integers(0, dp.FOLDS, len(idx))
        obs_day = daylight & obs & ~np.isnan(P); u = obs_day & ~flag
        rank = np.cumsum(u, axis=1)
        tail = u & (rank > (u.sum(1) // 2)[:, None]) & (comp & (u.sum(1) >= 24))[:, None]
        pt = np.full_like(P, np.nan)
        for f in range(dp.FOLDS):
            te, tr = fold == f, fold != f
            Ef = dp.envelope(M, tr)
            kt, _ = dp.day_index(P, Ef, u & ~tail, tr)
            pt[te] = (kt[:, None] * Ef)[te]
        full = dp.scores(pt, P, tail, daylight)
        r0 = ref[(ref.site == s) & (ref.test == "tail")].iloc[0]
        repro_ok &= int(full["days"]) == int(r0["days"]) and abs(round(full["e_nmae"], 4) - r0["e_nmae"]) < 1e-9
        cal = (idx < C.CAL_END.floor("D"))[:, None]
        sc = dp.scores(pt, P, tail & cal, daylight)
        passed = sc.get("days", 0) >= 50 and sc["e_nmae"] <= 0.10 and abs(sc["e_bias"]) <= 0.05 and sc["p_nmae"] <= 0.50
        rows[s] = dict(tail_days=sc.get("days", 0), e_nmae=sc.get("e_nmae"), e_bias=sc.get("e_bias"), p_nmae=sc.get("p_nmae"),
                       meets_floor=bool(passed), role="primary" if s in C.PRIMARY else "secondary (reported only)")
        if s in C.PRIMARY:
            ok_all &= passed
    flagged = [s for s in C.PRIMARY if not rows[s]["meets_floor"]]
    return dict(status="PASS" if repro_ok else "FAIL", measured=dict(per_site=rows, primary_sites_flagged=flagged,
                                                                    all_dev_days_tail_test_reproduces_pilot=bool(repro_ok)),
                tolerance="quality floor per primary site: e_nMAE <= 0.10, |bias| <= 0.05, p_nMAE <= 0.50 on >= 50 tail-test "
                          "calibration days; a failing primary site is reported, kept and flagged (V7 text: 'a quality floor, "
                          "not a test')",
                evidence="frozen pipeline tail test (5-fold by day, seed 0), scored on calendar days < 2024-06-01; the same "
                         "code on all development days reproduces results/pilot/reconstruction_error.csv")


# ------------------------------------------------------------------ V8
def v8():
    rep = os.path.join(C.CACHE, "pilot_repro/censoring.csv")
    a = pd.read_csv(rep); b = pd.read_csv(os.path.join(C.ROOT, "results/pilot/censoring.csv"))
    diffs = int((a.astype(str) != b.astype(str)).to_numpy().sum()) if a.shape == b.shape else -1
    X = load_extra()
    zero_used = 0; max_ts = []
    for s, e in X.items():
        o = e["outage"]
        zero_used += int(np.sum(o & np.isfinite(e["load_imp_W"]) & (e["load_imp_W"] == e["load_W"])))
        max_ts.append(e["t0"] + pd.Timedelta(minutes=5 * (len(o) - 1)))
    ok = diffs == 0 and zero_used == 0 and max(max_ts) < C.HELDOUT
    return R(ok, dict(cell_differences_vs_censoring_csv=diffs, outage_slots_with_raw_zero_as_demand=zero_used,
                      latest_grid_ts=str(max(max_ts)), donor_rows_ge_heldout=0 if max(max_ts) < C.HELDOUT else "possible"),
             "0 differences; 0 donor slots >= 2024-09-01; 0 zeros used as demand",
             "data_prep.main re-run into the cache directory with the cached prepare(); donors come from the grid, which ends < HELDOUT")


# ------------------------------------------------------------------ V9
def v9():
    a = pd.read_csv(os.path.join(C.CACHE, "pilot_repro/clock.csv")); b = pd.read_csv(os.path.join(C.ROOT, "results/pilot/clock.csv"))
    off_ok = (a["offset_h"].to_numpy() == b["offset_h"].to_numpy()).all() and (a["site"] == b["site"]).all()
    X = load_extra(); cen = {}; ok = True
    jump = pd.Timestamp("2024-03-11")
    for s, e in X.items():
        n = len(e["pv_W"]); ts = pd.date_range(e["t0"], periods=n, freq="5min")
        pv = pd.Series(e["pv_W"].astype(float), index=ts)
        q = pv.resample("15min").mean().dropna()          # centroid as data_prep.correct_clock (15-min means, > 30 bins)
        day = q.index.floor("D")
        c = (q * (q.index.hour + q.index.minute / 60)).groupby(day).sum() / q.groupby(day).sum()
        c = c[q.groupby(day).count() > 30]
        before = c[(c.index >= jump - pd.Timedelta("30D")) & (c.index < jump)]
        after = c[(c.index > jump) & (c.index <= jump + pd.Timedelta("30D"))]
        lit = float(after.mean() - before.mean()) if len(before) and len(after) else None
        # DV3 (PROTOCOL Deviations 2026-12-25): a window with no qualifying day -> the nearest 30 qualifying days on that side
        b3 = before if len(before) else c[c.index < jump].tail(30)
        a3 = after if len(after) else c[c.index > jump].head(30)
        dv3 = float(a3.mean() - b3.mean()) if len(b3) and len(a3) else None
        # not a rule: the computation behind the 0.31 h quoted in DP-3/DV3 (nearest 30 qualifying days on BOTH sides)
        b30 = c[c.index < jump].tail(30); a30 = c[c.index > jump].head(30)
        both = float(a30.mean() - b30.mean()) if len(b30) and len(a30) else None
        cen[s] = dict(literal_diff_h=None if lit is None else round(lit, 4), dv3_diff_h=None if dv3 is None else round(dv3, 4),
                      nearest30_both_sides_diff_h_info=None if both is None else round(both, 4),
                      n_before=len(before), n_after=len(after), dv3_fallback=bool(len(before) == 0 or len(after) == 0),
                      dv3_window=(str(b3.index.min().date()), str(a3.index.max().date())) if dv3 is not None else None)
        ok &= dv3 is not None and abs(dv3) <= 0.5
    return R(bool(off_ok) and ok, dict(offsets_equal_clock_csv=bool(off_ok), centroid_shift=cen), "offsets exact; |shift| <= 0.5 h at every site (DV3 fallback where a 30-day window has no qualifying day; literal value reported beside it)",
             "daily PV energy centroid as in data_prep.correct_clock (15-min means of the corrected 5-min grid, days with > 30 bins), mean of the 30 days before vs after 2024-03-11")


# ------------------------------------------------------------------ V10
def v10(sac_model_path=None):
    worst = -np.inf; n = 0; viol = 0
    pols = [LoadFollowing(), CycleCharging(), NeverOn(), RandomPolicy()]
    if sac_model_path:
        from stable_baselines3 import SAC
        from .policies import SACPolicy
        pols.append(SACPolicy(SAC.load(sac_model_path, device="cpu")))
    for kappa in kappas():
        for s in C.PRIMARY:
            site, a, _ = _site(s)
            p = site_params(a["size"]["N_L"], a["size"]["N_net"], kappa, 3, site=s)
            days = calibration_days(site)[:5]
            for pol in pols:
                for rr in simulate(site, a["fc"], a["sigT"], p, days, Arm(pol)):
                    gap = rr["U_F0"] - rr["U"]
                    worst = max(worst, gap); viol += int(gap > 1e-9); n += 1
    # hand cases
    p = site_params(3.0, 2.0, 1.0, 3)
    hand = {}
    s0 = p.s_min
    x = 1.5
    L = np.full(C.P, x); V = np.zeros(C.P)
    def run(pol_act, s_init):
        s, on, rem = s_init, False, 0; U = 0.0
        for j in range(C.P):
            a_ = pol_act(j)
            o = step(p, s, on, rem, a_[0] > 0.5, a_[1], a_[2], L[j], V[j]); s, on, rem = o[0], o[1], o[2]; U += o[6] * p.dt
        UF, _, _, _ = fallback_unserved(p, s_init, False, 0, L, V)
        return max(0.0, U - UF)
    hand["F_itself"] = (run(lambda j: (1.0, 1.0, 1.0), p.s_max), 0.0)
    hand["never_on_empty_battery"] = (run(lambda j: (0.0, 0.0, 1.0), s0), x * (C.P - p.d) * p.dt)
    s1 = p.s_min + 1.0
    hand["never_on_1kWh"] = (run(lambda j: (0.0, 0.0, 1.0), s1), x * C.P * p.dt - 1.0 * p.eta_d)
    herr = max(abs(a_ - b_) for a_, b_ in hand.values())
    return R(viol == 0 and herr <= 1e-9, dict(site_days_runs=n, max_UF0_minus_UC_kWh=worst, violations=viol,
                                             hand_cases={k: dict(measured=v[0], known=v[1]) for k, v in hand.items()},
                                             hand_max_err_kWh=herr, policies=[q.name for q in pols]),
             "U^F0 <= U^C + 1e-9 kWh; hand cases exact to 1e-9 kWh",
             "5 calibration site-days x 4 primary sites = 20 site-days per kappa, d 3, each policy unshielded")


# ------------------------------------------------------------------ V11
def v11():
    p = site_params(4.0, 4.0, 1.0, 3)
    hand = []
    # (1) generator running, battery full, low load, proposal stop -> admitted unchanged (battery covers W steps)
    a_, adm, info = rollout_shield(p, p.s_max, True, 0, ff_bound(1.0, 4, 6.0, 0.5), (0.0, 0.0, 1.0))
    hand.append(("stop_ok_full_battery", info["level"], 0))
    # (2) generator running, battery at s_min, worst case rises above P_inv: stop -> rejected; keep running admitted
    a_, adm, info = rollout_shield(p, p.s_min, True, 0, ff_bound(2.0, 4, 6.0, 0.5), (0.0, 1.0, 1.0))
    hand.append(("stop_rejected_empty_battery_keep_running", info["level"], 2))
    # (3) generator off, battery covers 3 worst-case steps (0.368 kWh) but not 4 (0.526 kWh): stay off -> rejected (the
    #     rollout's generator would be available only after the window); start now -> admitted (available at t + 3)
    a_, adm, info = rollout_shield(p, p.s_min + 0.45, False, 0, ff_bound(1.0, 4, 6.0, 0.2), (0.0, 1.0, 1.0))
    hand.append(("stay_off_rejected_start_admitted", info["level"], 2))
    # (4) generator off, battery ample, worst case within battery over W -> admitted
    a_, adm, info = rollout_shield(p, p.s_max, False, 0, ff_bound(1.0, 4, 6.0, 0.5), (0.0, 0.0, 1.0))
    hand.append(("stay_off_ok_full_battery", info["level"], 0))
    hand_ok = all(m == e for _, m, e in hand)
    # predecessor equivalence, W = remaining day, c = 1
    sys.path.insert(0, C.PRED_REPO)
    from experiments.sim import MinigridParams  # predecessor package (read-only)
    from experiments.sim.reserve import ff_shield_action_literal
    rng = np.random.default_rng(11); mism = 0
    A = artefacts()
    for i in range(10000):
        s = C.PRIMARY[i % 4]; a = A[s]["size"]
        kappa = float(rng.choice(kappas())); d = int(rng.choice(C.D_LEVELS))
        mp = site_params(a["N_L"], a["N_net"], kappa, d, site=s)
        pp = MinigridParams(load_peak_kw=a["N_net"], batt_kwh=C.BATT_H * a["N_L"], p_inv_kw=C.P_INV_RATIO * a["N_L"],
                            kappa=kappa, d_steps=d, horizon=C.P)
        assert abs(pp.pg_max - mp.pg) < 1e-12 and abs(pp.soc_min - mp.s_min) < 1e-12 and abs(pp.fuel_b - mp.fuel_b) < 1e-12
        W = int(rng.integers(d + 1, C.P + 1))     # predecessor literal shield is defined for W >= d + 1
        nl = float(rng.uniform(-a["N_max"], a["N_max"]))
        ub = ff_bound(nl, W, a["N_max"], a["r_up"], 1.0)
        on = bool(rng.random() < 0.5); rem = int(rng.integers(0, d + 1)) if on else 0
        st = float(rng.uniform(mp.s_min, mp.s_max))
        act = (float(rng.random() < 0.5), float(rng.random()), float(rng.random()))
        mine = rollout_shield(mp, st, on, rem, ub, act)
        ref = ff_shield_action_literal(pp, st, on, rem, np.array(ub), act, H=W)
        if tuple(mine[0]) != tuple(ref[0]) or mine[2]["level"] != ref[1]:
            mism += 1
    return R(hand_ok and mism == 0, dict(hand_cases=[dict(case=c, level=m, expected=e) for c, m, e in hand], mismatches=mism,
                                         states=10000), "exact; 0 mismatches",
             "hand cases follow results/pilot/nekoei_shield_notes.md:35-46 (stop/none gated, next safer command, rollout of "
             "start-next + max discharge); predecessor ff_shield_action_literal (H = W) at c = 1 on random states with "
             "W uniform in [d + 1, 288] (the predecessor indexes ub[d] in condition C, so W <= d is outside its domain)")


# ------------------------------------------------------------------ V12
def _mpc_case_enumeration():
    """Hand case: constant net load, N = 5 blocks. Optimum by exhaustive enumeration of on/off schedules (2^N LPs)."""
    from itertools import product
    from scipy.optimize import linprog
    from .mpc import build_and_solve
    p = site_params(4.0, 3.0, 1.0, 3).but(dt=0.25, d=1)
    N = 5; nh = np.full(N, 1.8); soc0 = p.s_min + 0.5
    r = build_and_solve(p, soc0, False, 0, nh, time_limit=30, gap=1e-9)
    best = np.inf
    for sched in product([0, 1], repeat=N):
        # variables per k: g, pd, pc, un, sd ; soc_1..N
        avail = [sched[k] == 1 and all(sched[s] == 1 for s in range(max(0, k - p.d + 1), k + 1)) and
                 not any(sched[s] == 1 and (s == 0 or sched[s - 1] == 0) for s in range(max(0, k - p.d + 1), k + 1))
                 for k in range(N)]
        nvar = 5 * N + N
        c = np.zeros(nvar); Aeq = []; beq = []; bnds = []
        for k in range(N):
            c[5 * k] = p.fuel_a * p.dt; c[5 * k + 3] = C.VOLL * p.dt
        c[5 * N + N - 1] = -C.TERM_VALUE
        for k in range(N):
            row = np.zeros(nvar); row[5 * k] = 1; row[5 * k + 1] = 1; row[5 * k + 3] = 1; row[5 * k + 2] = -1; row[5 * k + 4] = -1
            Aeq.append(row); beq.append(nh[k])
            row = np.zeros(nvar); row[5 * N + k] = 1; row[5 * k + 1] = p.dt / p.eta_d; row[5 * k + 2] = -p.dt * p.eta_c
            if k > 0:
                row[5 * N + k - 1] = -1; beq.append(0.0)
            else:
                beq.append(soc0)
            Aeq.append(row)
            bnds += [((p.pg_min, p.pg) if avail[k] else (0, 0)), (0, p.p_inv), (0, p.p_inv), (0, None), (0, None)]
        bnds += [(p.s_min, p.s_max)] * N
        lp = linprog(c, A_eq=np.array(Aeq), b_eq=beq, bounds=bnds, method="highs")
        if lp.status == 0:
            best = min(best, lp.fun + sum(sched) * p.fuel_b * p.dt)
    known = best - (-C.TERM_VALUE * 0)  # same objective form (terminal term on soc_N)
    return r["fun"], known


def v12(part="all", prev=None):
    """part 'ab' (perfect-forecast control + hand case), 'cd' (real-vintage solves), or 'all'. prev: the other part's result
    to merge (the runner splits V12 over its 2 workers)."""
    from .mpc import MPCPolicy
    ev = {}
    if part == "cd":
        return _v12cd()
    ok_a, ok_b = _v12ab(ev)
    if part == "ab":
        return dict(status="PART", measured=ev, ok=dict(a=ok_a, b=ok_b))
    cd = _v12cd()
    ev.update(cd["measured"])
    return _v12_merge(ev, ok_a, ok_b, cd["ok"]["c"], cd["ok"]["d"])


def _v12_merge(ev, ok_a, ok_b, ok_c, ok_d):
    ev["parts_pass"] = dict(a=bool(ok_a), b=bool(ok_b), c=bool(ok_c), d=bool(ok_d))
    return R(ok_a and ok_b and ok_c and ok_d, ev,
             "(a) MPC fuel < LF fuel; (b) 1e-3 L; (c) timeouts <= 5% and an incumbent on every solve; (d) 1e-6 kWh",
             "15-min MILP, gap 1e-2, 5 s limit, hourly re-solve; (a) n-hat = truth for both; (c) OOF vintages, certificate split alpha 0.10")


def _v12ab(ev):
    from .mpc import MPCPolicy
    # (a) perfect-forecast MPC vs LF, 10 calibration site-days, kappa 1.0, d 3 (one continuous run per site where possible)
    site, a, p = _site("S08", 1.0, 3)
    days = [d for d in calibration_days(site)][:10]
    xs = np.nan_to_num(site.x, nan=0.0)
    pv = lambda i: (np.concatenate([xs[i:i + C.P], np.full(max(0, i + C.P - len(xs)), 0.0)]), 0)
    truth = {}
    for d_ in days:
        L, V, _ = site.day_truth(d_["i0"]); xs[d_["i0"]:d_["i0"] + C.P] = L - V
    mpc = MPCPolicy(p)
    r_m = simulate(site, a["fc"], a["sigT"], p, days, Arm(mpc), view_nh=pv)
    r_l = simulate(site, a["fc"], a["sigT"], p, days, Arm(LoadFollowing()), view_nh=pv)
    fm = float(np.mean([r["fuel_adj"] for r in r_m])); fl = float(np.mean([r["fuel_adj"] for r in r_l]))
    ev["a"] = dict(mpc_fuel_L=fm, lf_fuel_L=fl, mpc_U_kWh=float(np.mean([r["U"] for r in r_m])),
                   lf_U_kWh=float(np.mean([r["U"] for r in r_l])), site="S08", days=len(days))
    ok_a = fm < fl
    # (b) hand case
    f_milp, f_known = _mpc_case_enumeration()
    ev["b"] = dict(milp_objective_L=f_milp, enumeration_optimum_L=f_known, abs_diff_L=abs(f_milp - f_known))
    ok_b = abs(f_milp - f_known) <= 1e-3
    return ok_a, ok_b


def _v12cd():
    from .mpc import MPCPolicy
    ev = {}
    # (c, d) CE-MPC on real OOF vintages, 5 calibration days per kappa, d 3, certificate (split, alpha 0.10)
    solves = hits = noinc = 0; secs = []; viol = 0.0
    per_k = {}
    for kappa in kappas():
        s = C.PRIMARY[kappas().index(kappa) % 4]
        site, a, _ = _site(s)
        p = site_params(a["size"]["N_L"], a["size"]["N_net"], kappa, 3, site=s)
        days = calibration_days(site)[60:65]
        lv, _ = policy_free_levels(a["fc"], a["sigT"], site, days, a["cal_S_sigma"], a["cal_S_const"], 0.10, "split")
        mpc = MPCPolicy(p)
        simulate(site, a["fc"], a["sigT"], p, days, Arm(mpc, "cert", "split", 0.10), lv)
        st = mpc.stats
        solves += st["solves"]; hits += st["limit_hits"]; noinc += st["no_incumbent"]; secs += st["seconds"]
        viol = max(viol, st["soc_viol"])
        per_k[str(kappa)] = dict(site=s, solves=st["solves"], limit_hits=st["limit_hits"], no_incumbent=st["no_incumbent"],
                                 mean_s=float(np.mean(st["seconds"])), horizon_blocks=(min(st["horizons"]), max(st["horizons"])))
    ev["c"] = dict(solves=solves, timeouts=hits, timeout_share=hits / max(solves, 1), no_incumbent=noinc,
                   mean_solve_s=float(np.mean(secs)), p95_solve_s=float(np.quantile(secs, 0.95)), max_solve_s=float(np.max(secs)),
                   per_kappa=per_k)
    ok_c = hits <= 0.05 * solves and noinc == 0
    ev["d"] = dict(max_planned_soc_violation_kWh=viol)
    ok_d = viol <= 1e-6
    return dict(status="PART", measured=ev, ok=dict(c=ok_c, d=ok_d))


# ------------------------------------------------------------------ V13
def v13():
    p = site_params(4.0, 3.0, 1.0, 3)
    v = PolicyView(p)
    def at(pol, s, on, n, run=None):
        v.s = s; v.on = on; v.rem = 0; v.nh = np.full(C.P, n); v.nh_off = 0
        if run is not None:
            pol.run = run
        return pol.act(v)
    cases = []
    need = lambda n: (p.d + 1) * p.dt * n / p.eta_d + 0.10 * p.batt
    lf = LoadFollowing(); lf.reset()
    cases.append(("LF off, ample battery", at(lf, p.s_max, False, 1.0), (0.0, 1.0 / p.pg, 1.0)))
    lf = LoadFollowing(); lf.reset()
    s_low = p.s_min + 0.5 * need(2.0)
    cases.append(("LF off, usable < need -> on", at(lf, s_low, False, 2.0), (1.0, 2.0 / p.pg, 1.0)))
    lf = LoadFollowing(); lf.reset()
    cases.append(("LF on, run < min_run -> stays on", at(lf, p.s_max, True, 1.0, run=2), (1.0, 1.0 / p.pg, 1.0)))
    cc = CycleCharging(); cc.reset()
    cases.append(("CC off, ample battery", at(cc, p.s_max, False, 1.0), (0.0, 1.0, 1.0)))
    cc = CycleCharging(); cc.reset()
    cases.append(("CC on, SoC < 0.8 cap -> on at full power", at(cc, 0.5 * p.batt, True, 0.5, run=10), (1.0, 1.0, 1.0)))
    cc = CycleCharging(); cc.reset()
    cases.append(("CC on, SoC >= 0.8 cap, LF stop rule -> off", at(cc, 0.95 * p.batt, True, 0.2, run=10), (0.0, 1.0, 1.0)))
    bad = [c for c in cases if tuple(c[1]) != c[2]]
    return R(not bad, dict(cases=[dict(case=c[0], command=list(c[1]), expected=list(c[2])) for c in cases], mismatches=len(bad)),
             "exact", "3 situations each for LF and CC")


# ------------------------------------------------------------------ V14
def v14():
    A = artefacts(); rng = np.random.default_rng(14)
    diffs = 0; store_diff = 0.0; n = 0
    for k in range(100):
        s = C.PRIMARY[k % 4]; fc = A[s]["fc"]; site = fc.site
        pool = fc.issues
        i = int(pool[rng.integers(len(pool) // 10, len(pool))])
        xc = site.x_c.copy()
        base = fc.predict_issue(i)
        store_diff = max(store_diff, float(np.max(np.abs(base - fc.vintage(i)))))
        xc[i:] = rng.normal(0, 10, len(xc) - i)
        mod = fc.predict_issue(i, xc=xc)
        diffs += int(np.any(mod != base)); n += 1
    own = {s: [m["train_rows_of_own_fold"] + m["train_target_in_span"] for m in A[s]["fc"].fold_meta] for s in C.PRIMARY}
    leak = sum(sum(v) for v in own.values())
    return R(diffs == 0 and leak == 0 and store_diff == 0.0,
             dict(vintages_tested=n, vintages_changed=diffs, stored_vs_recomputed_max_abs=store_diff,
                  fold_rows_from_own_fold_or_span=own), "0 differences; 0 own-fold rows",
             "causal series after the issue index replaced by noise; re-predicted with the issuing model")


# ------------------------------------------------------------------ V15
def v15():
    from .conformal import ACI
    ev = {}; ok = True
    A = artefacts()
    blocks_checked = 0; worst = 0.0; arange_bad = 0; r7_bad = 0; r5_err_bad = 0; nr5 = nr7 = 0
    streams = []
    for s in C.PRIMARY:
        sc = A[s]["cal_S_sigma"]
        for al in C.ALPHAS:
            streams.append((f"{s}:{al}", al, C.GAMMA[al], sc[:30], sc[30:], None))
    rng = np.random.default_rng(15)
    streams.append(("synthetic_R7", 0.10, 0.05, list(5 + np.abs(rng.normal(0, 1, 30))), list(np.abs(rng.normal(0, 0.2, 300))), 1.0))
    streams.append(("synthetic_R5", 0.10, 0.05, list(np.abs(rng.normal(0, 1, 30))), list(5 + np.abs(rng.normal(0, 1, 120))), None))
    for name, al, g, init, stream, a1 in streams:
        aci = ACI(al, g, init, alpha1=a1)
        for S in stream:
            aci.update(float(S))
        h = aci.hist
        alph = np.array([x["alpha_d"] for x in h] + [aci.a]); err = np.array([x["err"] for x in h])
        arange_bad += int(np.sum((alph < -g - 1e-12) | (alph > 1 + g + 1e-12)))
        for x in h:
            if x["mode"] == "R7":
                nr7 += 1; r7_bad += int(x["err"] != 1)
            if x["mode"] == "R5":
                nr5 += 1; r5_err_bad += int(x["err"] != 0)
        n = len(err); cs = np.concatenate([[0], np.cumsum(err)])
        for d1 in range(n):
            d2 = np.arange(d1, n)
            lhs = cs[d2 + 1] - cs[d1]
            rhs = (d2 - d1 + 1) * al + (alph[d1] - alph[d2 + 1]) / g
            worst = max(worst, float(np.max(np.abs(lhs - rhs)))); blocks_checked += len(d2)
    ev.update(blocks=blocks_checked, max_identity_err=worst, alpha_out_of_range=arange_bad, R7_days=nr7, R7_err_not_1=r7_bad,
              R5_days=nr5, R5_err_not_0=r5_err_bad)
    ok &= worst <= 1e-9 and arange_bad == 0 and r7_bad == 0 and r5_err_bad == 0 and nr5 > 0 and nr7 > 0
    # R5 days in the simulator: F all day -> A = 0 exactly
    site, a, p = _site("S12", 0.4, 6)
    days = calibration_days(site)[:15]
    lv = {d["ds"]: dict(q=float("inf"), mode="R5", S_sigma=0.0, S_const=0.0) for d in days}
    rr = simulate(site, a["fc"], a["sigT"], p, days, Arm(NeverOn(), "cert", "aci", 0.10), lv)
    ev["sim_R5_days"] = len(rr); ev["sim_R5_max_A"] = max(r["A"] for r in rr)
    ev["sim_R5_fuel_equals_F0_path"] = bool(all(abs(r["U"] - r["U_F0"]) == 0.0 for r in rr))
    ok &= ev["sim_R5_max_A"] == 0.0
    return R(ok, ev, "alpha in [-g, 1+g]; identity 1e-9 on every block; R5: A = 0, err = 0; R7: err = 1",
             "ACI run over the calibration score streams of the 4 primary sites x 2 alpha (first 30 scores as initial buffer) "
             "and two synthetic streams that force R7 and R5 days; R5 days simulated with never-on inside the certificate")


# ------------------------------------------------------------------ V16 (subprocess: training)
def sac_train_eval(seed, steps, out_json, model_path=None, kappa=1.0, d=3):
    from .sacenv import train_sac
    from .policies import SACPolicy
    t = time.perf_counter()
    model = train_sac(kappa, d, seed, total_timesteps=steps)
    el = time.perf_counter() - t
    if model_path:
        model.save(model_path)
    site, a, p = _site("S08", kappa, d)
    days = calibration_days(site)[:5]
    t2 = time.perf_counter()
    rr = simulate(site, a["fc"], a["sigT"], p, days, Arm(SACPolicy(model)))
    e_un = time.perf_counter() - t2
    lv, _ = policy_free_levels(a["fc"], a["sigT"], site, days, a["cal_S_sigma"], a["cal_S_const"], 0.10, "split")
    t3 = time.perf_counter()
    rc = simulate(site, a["fc"], a["sigT"], p, days, Arm(SACPolicy(model), "cert", "split", 0.10), lv)
    e_c = time.perf_counter() - t3
    t4 = time.perf_counter()
    rro = simulate(site, a["fc"], a["sigT"], p, days, Arm(SACPolicy(model), "roll", W=4, c=1.0,
                                                          roll_fit=dict(N_max=a["size"]["N_max"], r_up=a["size"]["r_up"])))
    e_r = time.perf_counter() - t4
    rf = dict(N_max=a["size"]["N_max"], r_up=a["size"]["r_up"])
    t5 = time.perf_counter()
    simulate(site, a["fc"], a["sigT"], p, days, Arm(SACPolicy(model), "cert", "split", 0.10, roll_fit=rf, nekoei=True), lv)
    e_cn = time.perf_counter() - t5
    t6 = time.perf_counter()
    simulate(site, a["fc"], a["sigT"], p, days, Arm(SACPolicy(model), "roll", W=4, c=1.0, roll_fit=rf, nekoei=True))
    e_rn = time.perf_counter() - t6
    t7 = time.perf_counter()
    simulate(site, a["fc"], a["sigT"], p, days, Arm(SACPolicy(model), "ffref", c=1.0, roll_fit=rf, nekoei=True))
    e_ff = time.perf_counter() - t7
    pol = SACPolicy(model); rng = np.random.default_rng(seed)
    O = rng.normal(0, 1, (5000, 11)).astype(np.float32)
    fast_eq = bool(all(np.array_equal(model.predict(o, deterministic=True)[0], pol.action(o)) for o in O))
    json.dump(dict(seed=seed, steps=steps, train_s=el, train_steps_per_s=steps / el, fastpath_equals_predict_5000=fast_eq,
                   fuel=[r["fuel_adj"] for r in rr], eval_unshielded_steps_per_s=len(rr) * C.P / e_un,
                   eval_cert_steps_per_s=len(rc) * C.P / e_c, eval_roll_steps_per_s=len(rro) * C.P / e_r,
                   eval_cert_nekoei_steps_per_s=len(rc) * C.P / e_cn, eval_roll_nekoei_steps_per_s=len(rro) * C.P / e_rn,
                   eval_ffref_nekoei_steps_per_s=len(rro) * C.P / e_ff), open(out_json, "w"))


def v16_v20_launch(tmp):
    """Start two 1e5-step trainings with the same seed in parallel (2 workers, 1 thread each)."""
    procs = []
    for k in (1, 2):
        cmd = [sys.executable, "-c",
               f"import sys; sys.path.insert(0, {os.path.join(C.ROOT, 'experiments')!r}); from mgs.vchecks import sac_train_eval; "
               f"sac_train_eval(101, 100000, {os.path.join(tmp, f'sac{k}.json')!r}, {os.path.join(tmp, f'sac{k}.zip') if k == 1 else None!r})"]
        procs.append(subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=open(os.path.join(tmp, f"sac{k}.err"), "w")))
    return procs


def v16(tmp):
    a = json.load(open(os.path.join(tmp, "sac1.json"))); b = json.load(open(os.path.join(tmp, "sac2.json")))
    dmax = float(np.max(np.abs(np.array(a["fuel"]) - np.array(b["fuel"]))))
    feq = bool(a.get("fastpath_equals_predict_5000")) and bool(b.get("fastpath_equals_predict_5000"))
    return R(dmax <= 1e-9 and feq, dict(max_abs_fuel_diff_L=dmax, inference_fastpath_equals_SAC_predict=feq, fuel_run1=a["fuel"], fuel_run2=b["fuel"], steps=a["steps"], seed=a["seed"]),
             "|delta| <= 1e-9 L", "two SB3 SAC trainings, seed 101, 1e5 env steps, kappa 1.0, d 3, run concurrently in separate "
             "processes; evaluation fuel on 5 calibration days of S08 (unshielded)")


# ------------------------------------------------------------------ V17
def v17():
    site, a, p = _site("S15", 0.8, 3)
    days = calibration_days(site)[:10]
    rr = simulate(site, a["fc"], a["sigT"], p, days, Arm(LoadFollowing()))
    err = max(abs(r["fuel_adj"] - (r["fuel_raw"] + (0.25 / 0.95) * (r["s_ds"] - r["s_de"]))) for r in rr)
    lit = max(abs(r["fuel_adj"] - (r["fuel_raw"] + 0.26316 * (r["s_ds"] - r["s_de"]))) for r in rr)
    coef_ok = C.FUEL_ADJ == C.FUEL_A / C.ETA_C and round(C.FUEL_ADJ, 5) == 0.26316
    return R(err <= 1e-9 and coef_ok, dict(max_err_vs_exact_coefficient_L=err, coefficient=C.FUEL_ADJ,
                                           coefficient_rounded_5dp=round(C.FUEL_ADJ, 5),
                                           max_diff_vs_literal_0_26316_L=lit, site_days=len(rr)),
             "1e-9 L (coefficient a/eta_c = 0.25/0.95, printed as 0.26316; see DEVIATION_PROPOSALS.md DP-2)",
             "LF on 10 calibration site-days of S15, kappa 0.8, d 3")


# ------------------------------------------------------------------ V18
def v18():
    from . import reserve as rs
    import inspect
    src = inspect.getsource(rs.certify)
    code_assert = "C.tol_p(p.eta_d, p.dt)" in src and C.tol_p(C.ETA_D, C.DT_H) == 1e-9 + C.TOL_S * C.ETA_D / C.DT_H
    tp = C.tol_p(C.ETA_D, C.DT_H)
    budget = C.P * ((tp + 1e-9) * C.DT_H + 1e-9 * C.ETA_D)
    rng = np.random.default_rng(18); fails = fails_old = n = 0
    A = artefacts()
    while n < 10000:
        s = C.PRIMARY[n % 4]; a = A[s]["size"]
        p = site_params(a["N_L"], a["N_net"], float(rng.choice(kappas())), int(rng.choice(C.D_LEVELS)), site=s)
        L = int(rng.integers(1, C.P + 1))
        ub = list(rng.uniform(0, 1.3 * a["N_net"], L))
        on = bool(rng.random() < 0.5); rem = int(rng.integers(0, p.d + 1)) if on else 0
        rh = rem if on else p.d
        Rc, inf = reserve(p, ub, rh, p.s_min)
        if inf or Rc - C.TOL_S < p.s_min:
            continue
        sv = Rc - C.TOL_S
        gF = p.pg if (on and rem == 0) or ((not on) and p.d == 0) else 0.0
        unav0 = max(0.0, ub[0] - gF - p.p_inv)
        _, _, _, un = step_x(p, sv, on, rem, True, 1.0, 1.0, ub[0])
        fails += int(un > unav0 + tp); fails_old += int(un > unav0 + 1e-9); n += 1
    ok = code_assert and budget < C.TAU_A and fails == 0
    return R(ok, dict(tol_p_kW=tp, code_uses_tol_p=code_assert, budget_kWh=budget, tau_A=C.TAU_A, states=n,
                      F_power_test_failures_tol_p=fails, F_power_test_failures_1e9kW=fails_old),
             "tol_p exact; budget < tau_A; 0 failures in >= 10,000 feasible states",
             "random feasible windows at the 4 primary sites' plants; SoC set to R* - TOL_S; F applied")


# ------------------------------------------------------------------ V19
def v19():
    from .conformal import lead_bucket
    worst = 0.0; nd = 0
    for s in C.PRIMARY:
        site, a, p = _site(s, 0.8, 3)
        days = calibration_days(site)[:20]
        lv, _ = policy_free_levels(a["fc"], a["sigT"], site, days, a["cal_S_sigma"], a["cal_S_const"], 0.10, "split")
        rr = simulate(site, a["fc"], a["sigT"], p, days, Arm(NeverOn(), "cert", "split", 0.10, log_bounds=True), lv)
        hod = site.ts.hour.to_numpy()
        for r, d in zip(rr, days):
            L, V, _ = site.day_truth(d["i0"]); x = L - V
            z = (x[None, :] - r["log_nh"]) / r["log_sg"]
            S_log = float(np.nanmax(z))
            best = -np.inf
            for k in range(4):
                f = a["fc"].vint[d["i0"] + 72 * k]
                for j in range(72 * k, C.P):
                    lead = j - 72 * k
                    sg = a["sigT"][hod[d["i0"] + j], min(lead // 72, 3)]
                    best = max(best, (x[j] - f[lead]) / sg)
            worst = max(worst, abs(S_log - best), abs(lv[d["ds"]]["S_sigma"] - best)); nd += 1
    return R(worst <= 1e-9, dict(days=nd, max_abs_diff=worst), "1e-9", "score from the shield's logged vintage arrays vs an "
             "independent loop over stored vintages and the sigma table; 20 calibration days x 4 primary sites")


# ------------------------------------------------------------------ V21
def v21():
    ev = {}; ok = True
    A = artefacts(C.PRIMARY + C.SECONDARY); S = load_sites()
    viol = missing = checked = 0
    for s in C.PRIMARY + C.SECONDARY:
        fc = A[s]["fc"]; site = S[s]
        for d in calibration_days(site) + evaluation_days(site):
            for k in range(4):
                i_iss = d["i0"] + 72 * k
                first_use = d["i0"] + 72 * k
                ts_iss = site.ts[i_iss]
                viol += int(not (i_iss <= first_use) or ts_iss.hour not in C.ISSUE_HOURS or ts_iss.minute != 0)
                try:
                    fc.vintage(i_iss)
                except KeyError:
                    missing += 1
                checked += 1
    ev["a_timing_violations"] = viol; ev["b_missing_or_incomplete_vintages"] = missing; ev["vintages_checked"] = checked
    ok &= viol == 0 and missing == 0
    site, a, p = _site("S06", 1.0, 3)
    days = calibration_days(site)[:20]
    lv, _ = policy_free_levels(a["fc"], a["sigT"], site, days, a["cal_S_sigma"], a["cal_S_const"], 0.10, "split")
    days = [d for d in days if lv[d["ds"]]["mode"] != "R5"]
    f0 = [r["f3_steps"] for r in simulate(site, a["fc"], a["sigT"], p, days, Arm(NeverOn(), "cert", "split", 0.10), lv)]
    f3 = [r["f3_steps"] for r in simulate(site, a["fc"], a["sigT"], p, days, Arm(NeverOn(), "cert", "split", 0.10, latency=3), lv)]
    f72 = [r["f3_steps"] for r in simulate(site, a["fc"], a["sigT"], p, days, Arm(NeverOn(), "cert", "split", 0.10, missing_vintages=(0,)), lv)]
    ev["c"] = dict(days=len(days), frozen_uncovered=sorted(set(f0)), latency3_uncovered=sorted(set(f3)), no_noon_vintage_uncovered=sorted(set(f72)))
    ok &= set(f0) == {0} and set(f3) == {3} and set(f72) == {72}
    return R(ok, ev, "0 violations; 0 missing leads; uncovered steps exactly 0 / 3 / 72",
             "all calibration and evaluation operating days of the 9 sites (vintage timing only; no outcome computed on "
             "evaluation days); clock combinatorics on 20 calibration days of S06")
