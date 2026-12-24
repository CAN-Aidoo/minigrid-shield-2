# SPDX-License-Identifier: MIT
"""PILOT (calibration days only; never a scored result): fuel-variance re-estimate for analysis/POWER.md section 4
("Re-estimate before G1") plus the feasibility measurements quoted in results/pilot/feasibility.md.

What it does, per primary site (S06, S08, S12, S15), on usable CALIBRATION operating days only (12:00-12:00 local, ending
<= 2024-06-01 12:00; nothing at or after that instant is kept in memory past the first slice):
  1. Sizing exactly as PROTOCOL.md section 3 (draft rev. 2): N_L = calibration peak load, N_net = calibration peak net load
     (max of 5-min means), battery 4 h x N_L, SoC 20-100 %, P_inv = 1.2 x N_L, P_g = kappa x N_net, min load 30 %,
     fuel 0.25 L/kWh + 0.08 L/h per kW rated. Robust alternatives (p99.9, median daily peak) are printed for comparison.
  2. The kappa_low rule of PROTOCOL 4.1 (median calibration day must have a run of >= 19 steps with x > kappa N_net).
  3. Data-resolution diagnostics (share of 5-min steps that repeat the previous value; 5-min vs 15-min ramps).
  4. Continuous simulation of the predecessor plant (read-only import of /home/claude/minigrid-shield/experiments/sim) over
     maximal runs of consecutive usable operating days, s0 = 0.6 x capacity, generator off, with three arms:
        LF   predecessor LoadFollowing (margin 0.10, min_run 6)
        CC   cycle charging as PROTOCOL 4.4 (LF start rule; once on, full power until SoC >= 0.8; then LF's stop rule)
        CERT LF inside the predecessor (R*, C) shield, constant-eps bound (alpha = 0.10), fixed-end window to de
     PILOT simplifications (stated in the report): LF/CC read last measured net load (persistence) as nhat; the certificate's
     forecast is the site's in-sample 5-min-slot median profile of calibration days (one vintage per day), not the protocol's
     gradient-boosted forecaster, which does not exist yet.
  5. Per site x kappa x d: mean/SD of daily adjusted fuel (L/day), SD of paired daily differences vs LF, lag-1 autocorrelation
     of daily fuel and of the paired difference within consecutive-day runs, avoidable-shortfall day counts vs F0.
  6. CE-MPC timing at the protocol's settings (15-min model, 24 h, gap 1e-2, 5 s limit) on real calibration states.

Run from the repository root:
    python3 -B experiments/pilot/fuel_variance.py
Outputs: results/pilot/fuel_variance.csv, results/pilot/fuel_variance.md (both overwritten). A pickle cache of the
calibration slice is kept in /tmp (outside the repository; --no-cache to rebuild).
"""
import argparse, math, os, pickle, sys, time
from multiprocessing import Pool

import numpy as np
import pandas as pd

sys.dont_write_bytecode = True
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PRED = os.environ.get("PRED_REPO", "/home/claude/minigrid-shield")
sys.path.insert(0, os.path.join(ROOT, "experiments"))
sys.path.insert(0, PRED)
from experiments.sim import MinigridParams, plant_step, shield_action, LoadFollowing, FALLBACK_ACTION, GenOff  # noqa: E402
from experiments.sim.reserve import ff_bound, ff_shield_action_literal  # noqa: E402
from experiments.sim.mpc import RobustMPC  # noqa: E402

PRIMARY = ["S06", "S08", "S12", "S15"]
CAL_END = pd.Timestamp("2024-06-01 12:00:00")    # calibration: timestamps < this (PROTOCOL 3, Splits)
HELDOUT = pd.Timestamp("2024-09-01 00:00:00")
P = 288
KAPPA_FIXED = [1.2, 1.0]
KAPPA_LOW_LADDER = [0.8, 0.7, 0.6, 0.5]
KAPPA_LOW_EXT = [0.8, 0.7, 0.6, 0.5, 0.4, 0.3]   # proposed extension (feasibility.md)
ARMS = ("LF", "CC", "CERT", "GENOFF", "ROLL_GENOFF")
SIZINGS = ("protocol_max", "robust_p999", "robust_p999_2h")
D_LEVELS = [3, 6]
RUN_MIN = 3 * 6 + 1                                # 3 d_max + 1 = 19 steps (PROTOCOL 4.1)
ALPHA = 0.10
FUEL_ADJ = 0.25 / 0.95
TAU_A = 1e-6
S0_FRAC = 0.6
CACHE = "/tmp/mgs2_fuel_variance_cal_cache.pkl"
BLOCK_M = 76                                       # POWER.md: per-site held-out block length ~76 usable days


# ------------------------------------------------------------------------------------------------ data
def load_calibration(src, use_cache=True):
    if use_cache and os.path.exists(CACHE):
        return pickle.load(open(CACHE, "rb"))
    from data_prep import prepare
    frames, tables, _ = prepare(src)
    out = {}
    for s in PRIMARY:
        g, days = frames[s], tables[s]
        assert (g.index < HELDOUT).all(), "held-out leak"
        g = g.loc[g.index < CAL_END, ["load_imp_W", "pv_avail_W"]].copy()
        assert g.index.max() < CAL_END
        usable = days["usable"]
        usable = usable[usable.index < CAL_END.floor("D") + pd.Timedelta("1D")]
        out[s] = dict(g=g, usable=usable)
    if use_cache:
        pickle.dump(out, open(CACHE, "wb"))
    return out


def operating_days(site):
    """Usable calibration operating days [D 12:00, D+1 12:00): both calendar days usable and D+1 12:00 <= CAL_END.
    Returns list of (start timestamp, load kW[288], pv kW[288], n_filled)."""
    g, usable = site["g"], site["usable"]
    ok = set(usable.index[usable.to_numpy(bool)])
    res = []
    for D in sorted(ok):
        if D + pd.Timedelta("1D") not in ok:
            continue
        ds = D + pd.Timedelta("12h")
        de = ds + pd.Timedelta("1D")
        if de > CAL_END:
            continue
        w = g.loc[(g.index >= ds) & (g.index < de)]
        if len(w) != P:
            continue
        L = w["load_imp_W"].to_numpy(float) / 1000
        V = w["pv_avail_W"].to_numpy(float) / 1000
        nf = int(np.isnan(L).sum() + np.isnan(V).sum())
        for a in (L, V):                           # residual gaps on usable days: linear interpolation (PILOT rule)
            m = np.isnan(a)
            if m.any():
                a[m] = np.interp(np.flatnonzero(m), np.flatnonzero(~m), a[~m])
        res.append((ds, L, V, nf))
    return res


def runs_of(days):
    """Split operating days into maximal runs of consecutive days."""
    runs, cur = [], []
    for item in days:
        if cur and item[0] - cur[-1][0] != pd.Timedelta("1D"):
            runs.append(cur); cur = []
        cur.append(item)
    if cur:
        runs.append(cur)
    return runs


def longest_run(mask):
    best = cur = 0
    for v in mask:
        cur = cur + 1 if v else 0
        best = max(best, cur)
    return best


# ------------------------------------------------------------------------------------------------ controllers
class Shim:
    """Minimal env view for the predecessor controllers: p, t, soc, gen_on, rem, scn.nhat."""
    class _S:
        pass

    def __init__(self, p, nhat):
        self.p = p; self.t = 0; self.soc = 0.0; self.gen_on = False; self.rem = 0
        self.scn = Shim._S(); self.scn.nhat = nhat


class CycleCharging(LoadFollowing):
    """PROTOCOL 4.4: LF's start rule; once on, full power and charge until SoC >= 0.8 of capacity, then LF's stop rule."""
    name = "cycle_charging"

    def act(self, env):
        cmd, _, _ = super().act(env)
        if env.gen_on and env.soc < 0.8 * env.p.batt_kwh:
            cmd = 1.0
        return (cmd, 1.0, 1.0)


def params(sz, kappa, d):
    return MinigridParams(load_peak_kw=sz["N_net"], batt_kwh=sz.get("bh", 4.0) * sz["N_L"], p_inv_kw=1.2 * sz["N_L"], kappa=kappa,
                          d_steps=d, eps_frac=0.0, horizon=P)


def fallback_unserved(p, soc, gen_on, rem, L, V):
    u = 0.0
    for k in range(P):
        o = plant_step(p, soc, gen_on, rem, True, 1.0, 1.0, V[k], L[k])
        u += o["unserved"] * p.dt_h
        soc, gen_on, rem = o["soc"], o["gen_on"], o["rem"]
    return u


def simulate_run(p, run, arm, clim=None, eps=None, roll=None):
    """Continuous run over consecutive operating days. Returns per-day records."""
    L = np.concatenate([r[1] for r in run]); V = np.concatenate([r[2] for r in run]); x = L - V
    nhat = np.r_[p.load_peak_kw, x[:-1]]           # persistence: last measured net load (t = 0: N_net, conservative)
    env = Shim(p, nhat); env.soc = S0_FRAC * p.batt_kwh
    ctl = CycleCharging() if arm == "CC" else GenOff() if arm in ("GENOFF", "ROLL_GENOFF") else LoadFollowing()
    W = p.d_steps + 1
    ctl.reset(env)
    pad = np.zeros(p.d_steps + 2)
    recs = []
    for j, r in enumerate(run):
        s_ds, g_ds, rem_ds = env.soc, env.gen_on, env.rem
        uF0 = fallback_unserved(p, s_ds, g_ds, rem_ds, r[1], r[2])
        bypass = arm == "CERT" and not np.isfinite(eps)
        if arm == "CERT" and not bypass:
            ubday = np.r_[clim + eps, pad]
        fuel = uns = 0.0; starts = interv = forced = 0
        for i in range(P):
            t = j * P + i
            env.t = t
            a = ctl.act(env)
            if arm == "CERT":
                if bypass:
                    a, lvl = FALLBACK_ACTION, 3
                else:
                    a, lvl, info = shield_action(p, env.soc, env.gen_on, env.rem, ubday[i:], a, H=P - i)
                    forced += int(bool(info.get("fallback_cannot_certify")))
                interv += int(lvl > 0)
            elif arm == "ROLL_GENOFF":               # Nekoei-style rollout, W = d + 1, c = 1 (PILOT; c not tuned)
                n_last = x[t - 1] if t > 0 else roll["N_max"]
                ub_ff = ff_bound(n_last, W, roll["N_max"], roll["r_up"])
                a, lvl, info = ff_shield_action_literal(p, env.soc, env.gen_on, env.rem, ub_ff, a, H=W)
                interv += int(lvl > 0)
            o = plant_step(p, env.soc, env.gen_on, env.rem, a[0] > 0.5, a[1], a[2], V[t], L[t])
            env.soc, env.gen_on, env.rem = o["soc"], o["gen_on"], o["rem"]
            fuel += o["fuel"]; uns += o["unserved"] * p.dt_h; starts += o["started"]
        recs.append(dict(day=r[0], fuel_raw=fuel, fuel_adj=fuel + FUEL_ADJ * (s_ds - env.soc), unserved=uns,
                         A=max(0.0, uns - uF0), starts=starts, interventions=interv, cannot_certify=forced,
                         soc_ds=s_ds, soc_de=env.soc, bypass=int(bypass)))
    return recs


def job(args):
    sizing, site, kappa, d, arm = args
    D = DATA[sizing.split("@")[0]][site]
    size = dict(D["size"], bh=float(sizing.split("@")[1][:-1])) if "@" in sizing else D["size"]
    p = params(size, kappa, d)
    t0 = time.perf_counter()
    recs = []
    for k, run in enumerate(D["runs"]):
        for r in simulate_run(p, run, arm, D["clim"], D["eps"], D["roll"]):
            r["run"] = k; recs.append(r)
    dt = time.perf_counter() - t0
    return (sizing, site, kappa, d, arm), recs, dt, len(recs) * P


# ------------------------------------------------------------------------------------------------ statistics
def lag1(df, col):
    """Pooled within-run lag-1 autocorrelation around the site-cell mean; consecutive-day pairs inside a run only."""
    v = df[col].to_numpy(float); m = v.mean(); c = v - m
    den = float((c ** 2).sum())
    if den <= 0:
        return float("nan"), 0
    num, n = 0.0, 0
    for _, g in df.groupby("run"):
        cc = g[col].to_numpy(float) - m
        if len(cc) > 1:
            num += float((cc[1:] * cc[:-1]).sum()); n += len(cc) - 1
    return (num / den if n else float("nan")), n


def deff(m, phi):
    if not np.isfinite(phi) or phi <= 0:
        return 1.0
    k = np.arange(1, m)
    return float(1 + 2 * np.sum((1 - k / m) * phi ** k))


def md_table(df, cols, fmt=None):
    fmt = fmt or {}
    def f(c, v):
        if isinstance(v, float):
            if np.isnan(v): return "n/a"
            return fmt.get(c, "{:.3f}").format(v)
        return str(v)
    s = "| " + " | ".join(cols) + " |\n|" + "---|" * len(cols) + "\n"
    for _, r in df[cols].iterrows():
        s += "| " + " | ".join(f(c, r[c]) for c in cols) + " |\n"
    return s


# ------------------------------------------------------------------------------------------------ main
DATA = {}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=os.path.join(ROOT, "data/raw/vrmgeneration.parquet"))
    ap.add_argument("--no-cache", action="store_true")
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--mpc-solves", type=int, default=24)
    a = ap.parse_args()
    T0 = time.perf_counter()
    cal = load_calibration(a.src, use_cache=not a.no_cache)
    t_load = time.perf_counter() - T0

    size_rows, diag_rows, klow_rows = [], [], []
    SITE = {}
    for s in PRIMARY:
        days = operating_days(cal[s])
        assert all(r[0] + pd.Timedelta("1D") <= CAL_END for r in days)
        Ld = np.concatenate([r[1] for r in days]); V = np.concatenate([r[2] for r in days]); x = Ld - V
        X = x.reshape(-1, P)
        clim = np.median(X, axis=0)
        S = (X - clim).max(axis=1)                 # window-level score with sigma = 1 kW, whole day
        n = len(S); kq = math.ceil((n + 1) * (1 - ALPHA))
        eps = float(np.sort(S)[kq - 1]) if kq <= n else float("inf")
        runs = runs_of(days)
        dx = np.diff(X, axis=1)
        roll = dict(N_max=float(x.max()), r_up=float(dx.max()))     # PROTOCOL 4.4 rollout inputs (c = 1 here)
        dmax = X.max(axis=1)
        SITE[s] = dict(runs=runs, clim=clim, eps=eps, roll=roll)
        rob = dict(N_L=float(np.quantile(Ld, 0.999)), N_net=float(np.quantile(x, 0.999)))
        sizes = {"protocol_max": dict(N_L=float(Ld.max()), N_net=float(x.max())), "robust_p999": rob,
                 "robust_p999_2h": dict(rob, bh=2.0)}
        for sz_name, sz in sizes.items():
            DATA.setdefault(sz_name, {})[s] = dict(size=sz, **SITE[s])
            size_rows.append(dict(sizing=sz_name, site=s, op_days=len(days), runs=len(runs),
                                  longest_run=max(len(r) for r in runs), filled_slots=sum(r[3] for r in days),
                                  N_L_kW=sz["N_L"], N_net_kW=sz["N_net"], battery_kWh=sz.get("bh", 4.0) * sz["N_L"], P_inv_kW=1.2 * sz["N_L"],
                                  net_max_kW=float(x.max()), net_p999_kW=float(np.quantile(x, 0.999)),
                                  net_p99_kW=float(np.quantile(x, 0.99)), median_daily_peak_net_kW=float(np.median(dmax)),
                                  median_daily_pos_net_kWh=float(np.median(np.clip(X, 0, None).sum(axis=1) / 12)),
                                  clim_eps_kW=eps))
        rep = float(np.mean(np.diff(x) == 0)); repL = float(np.mean(np.diff(Ld) == 0))
        d15 = X[:, 3:] - X[:, :-3]
        diag_rows.append(dict(site=s, repeat_share_net=rep, repeat_share_load=repL, r_up_5min_kW=float(dx.max()),
                              r_up_15min_kW=float(d15.max()), r_up_5min_p999_kW=float(np.quantile(dx, 0.999)),
                              N_max_kW=float(x.max()), net_p999_kW=float(np.quantile(x, 0.999))))
        for kappa in KAPPA_LOW_EXT + [0.2]:
            for base, val in (("N_net (max)", float(x.max())), ("net p99.9", float(np.quantile(x, 0.999))),
                              ("median daily peak", float(np.median(dmax)))):
                lr = [longest_run(row > kappa * val) for row in X]
                klow_rows.append(dict(site=s, kappa=kappa, base=base, median_longest_run_steps=float(np.median(lr)),
                                      share_days_ge19=float(np.mean(np.array(lr) >= RUN_MIN))))
    size_df = pd.DataFrame(size_rows); diag_df = pd.DataFrame(diag_rows); klow_df = pd.DataFrame(klow_rows)

    def rule(base, ladder, default):
        for kappa in ladder:
            sub = klow_df[(np.isclose(klow_df.kappa, kappa)) & (klow_df.base == base)]
            if (sub.median_longest_run_steps >= RUN_MIN).all():
                return kappa, True
        return default, False
    KLOW = {"protocol_max": rule("N_net (max)", KAPPA_LOW_LADDER, 0.5),
            "robust_p999": rule("net p99.9", KAPPA_LOW_EXT, 0.3)}
    KLOW["robust_p999_2h"] = KLOW["robust_p999"]
    KAPPAS = {z: KAPPA_FIXED + sorted({KLOW[z][0], 0.8}, reverse=True) for z in SIZINGS}

    jobs = [(z, s, k, d, arm) for z in SIZINGS for s in PRIMARY for k in KAPPAS[z] for d in D_LEVELS for arm in ARMS]
    jobs.sort(key=lambda j: j[4] != "CERT")       # long jobs first
    T1 = time.perf_counter()
    with Pool(a.workers) as pool:
        out = pool.map(job, jobs, chunksize=1)
    t_sim = time.perf_counter() - T1
    BH = [1.0]                                     # battery-hours sensitivity (robust sizing; 4 h and 2 h are main runs)
    bjobs = [(f"robust_p999@{h:g}h", s, k, 3, arm) for h in BH for s in PRIMARY for k in (KLOW["robust_p999"][0], 0.8, 1.0)
             for arm in ("LF", "GENOFF", "ROLL_GENOFF")]
    T2 = time.perf_counter()
    with Pool(a.workers) as pool:
        bout = pool.map(job, bjobs, chunksize=1)
    t_sim += time.perf_counter() - T2
    brow = []
    for key, recs, _, _ in bout + [o for o in out if o[0][0] in ("robust_p999", "robust_p999_2h") and o[0][3] == 3
                                   and o[0][4] in ("LF", "GENOFF", "ROLL_GENOFF")
                                   and o[0][2] in (KLOW["robust_p999"][0], 0.8, 1.0)]:
        df = pd.DataFrame(recs)
        bh = float(key[0].split("@")[1][:-1]) if "@" in key[0] else (2.0 if key[0].endswith("_2h") else 4.0)
        brow.append(dict(battery_h=bh, site=key[1], kappa=key[2], d=key[3], arm=key[4], n_days=len(df),
                         AS_days=int((df.A > TAU_A).sum()), mean_fuel_L=df.fuel_adj.mean(), sd_fuel_L=df.fuel_adj.std(ddof=1)))
    bh_df = pd.DataFrame(brow).groupby(["battery_h", "kappa", "arm"]).agg(
        site_days=("n_days", "sum"), AS_days=("AS_days", "sum"), mean_fuel_L=("mean_fuel_L", "mean")).reset_index()
    rec = {}
    timing = []
    for key, recs, dt, steps in out:
        rec[key] = pd.DataFrame(recs)
        timing.append(dict(sizing=key[0], site=key[1], kappa=key[2], d=key[3], arm=key[4], seconds=dt, steps=steps))
    tim = pd.DataFrame(timing)

    rows = []
    for z in SIZINGS:
        for s in PRIMARY:
            for k in KAPPAS[z]:
                for d in D_LEVELS:
                    lf = rec[(z, s, k, d, "LF")]
                    for arm in ARMS:
                        df = rec[(z, s, k, d, arm)]
                        assert (df["day"].to_numpy() == lf["day"].to_numpy()).all()
                        ph, npairs = lag1(df, "fuel_adj")
                        r = dict(sizing=z, site=s, kappa=k, d=d, arm=arm, n_days=len(df), pairs_lag1=npairs,
                                 mean_fuel_L=df.fuel_adj.mean(), sd_fuel_L=df.fuel_adj.std(ddof=1),
                                 mean_fuel_raw_L=df.fuel_raw.mean(), zero_fuel_share=float((df.fuel_raw <= 0).mean()),
                                 lag1_fuel=ph, mean_unserved_kWh=df.unserved.mean(), AS_days=int((df.A > TAU_A).sum()),
                                 starts_per_day=df.starts.mean(), interventions_per_day=df.interventions.mean(),
                                 bypass_days=int(df.bypass.sum()))
                        if arm in ("CC", "CERT"):
                            diff = df.fuel_adj.to_numpy() - lf.fuel_adj.to_numpy()
                            dd = pd.DataFrame(dict(diff=diff, run=df.run.to_numpy()))
                            pd_, _ = lag1(dd, "diff")
                            r.update(mean_diff_L=float(diff.mean()), sd_diff_L=float(diff.std(ddof=1)),
                                     cv_d=float(diff.std(ddof=1) / lf.fuel_adj.mean()) if lf.fuel_adj.mean() > 0 else float("nan"),
                                     lag1_diff=pd_)
                        rows.append(r)
    res = pd.DataFrame(rows)

    # pooled over sites (sites as strata): within-site SDs pooled, divided by pooled LF mean
    pooled = []
    for z in SIZINGS:
        for k in KAPPAS[z]:
            for d in D_LEVELS:
                for arm in ("CC", "CERT"):
                    sel = (res.sizing == z) & (np.isclose(res.kappa, k)) & (res.d == d)
                    sub = res[sel & (res.arm == arm)]; lfm = res[sel & (res.arm == "LF")]
                    w = sub.n_days - 1
                    sd_pool = float(np.sqrt((w * sub.sd_diff_L ** 2).sum() / w.sum()))
                    lf_mean = float((lfm.mean_fuel_L * lfm.n_days).sum() / lfm.n_days.sum())
                    lf_sd_pool = float(np.sqrt(((lfm.n_days - 1) * lfm.sd_fuel_L ** 2).sum() / (lfm.n_days - 1).sum()))
                    def pw(frame, col):
                        m = frame[col].notna()
                        return float((frame[col][m] * frame.pairs_lag1[m]).sum() / frame.pairs_lag1[m].sum()) if m.any() else float("nan")
                    phi = pw(sub, "lag1_diff"); phiL = pw(lfm, "lag1_fuel")
                    pooled.append(dict(sizing=z, kappa=k, d=d, contrast=f"{arm}-LF", n_days=int(sub.n_days.sum()),
                                       LF_mean_L=lf_mean, LF_sd_within_L=lf_sd_pool,
                                       LF_cv_level=lf_sd_pool / lf_mean if lf_mean > 0 else float("nan"), LF_lag1=phiL,
                                       mean_diff_L=float((sub.mean_diff_L * sub.n_days).sum() / sub.n_days.sum()),
                                       sd_diff_within_L=sd_pool, cv_d=sd_pool / lf_mean if lf_mean > 0 else float("nan"),
                                       lag1_diff=phi, DEFF_76=deff(BLOCK_M, phi)))
    pool_df = pd.DataFrame(pooled)
    as_df = res[res.arm.isin(["GENOFF", "ROLL_GENOFF", "LF", "CC", "CERT"])].groupby(["sizing", "kappa", "d", "arm"]).agg(
        site_days=("n_days", "sum"), AS_days=("AS_days", "sum"), mean_unserved_kWh=("mean_unserved_kWh", "mean"),
        mean_fuel_L=("mean_fuel_L", "mean")).reset_index()

    # CE-MPC timing at protocol settings on real calibration states (kappa 1.0, d 3, perfect-forecast block average)
    mpc_rows = []
    rng = np.random.default_rng(1224)
    per_site = max(1, a.mpc_solves // len(PRIMARY))
    for s in PRIMARY:
        D = DATA["protocol_max"][s]; p5 = params(D["size"], 1.0, 3)
        p15 = p5.but(dt_h=0.25, steps_per_day=96, d_steps=1, horizon=96)
        mpc = RobustMPC(N=96, time_limit=5.0, gap=1e-2)
        long = max(D["runs"], key=len)
        L = np.concatenate([r[1] for r in long]); V = np.concatenate([r[2] for r in long]); x = L - V
        if len(x) < 2 * P:
            continue
        for t in sorted(rng.choice(len(x) - P, per_site, replace=False)):
            soc = float(rng.uniform(0.3, 1.0)) * p5.batt_kwh
            ub = x[t:t + P].reshape(-1, 3).mean(1)
            r, _, dt, _ = mpc.solve(p15, soc, False, 0, ub)
            mpc_rows.append(dict(site=s, t=int(t), seconds=dt, status=int(r.status), incumbent=r.x is not None))
    mpc_df = pd.DataFrame(mpc_rows)
    t_total = time.perf_counter() - T0

    # ---------------------------------------------------------------- write
    res["section"] = "per_site"; pool_df["section"] = "pooled"
    as_df["section"] = "as_summary"; bh_df["section"] = "battery_hours"
    csv = pd.concat([res, pool_df.rename(columns={"contrast": "arm"}), as_df, bh_df], ignore_index=True)
    csv.to_csv(os.path.join(ROOT, "results/pilot/fuel_variance.csv"), index=False, float_format="%.6g")

    W = []
    W.append("# PILOT: fuel-variance re-estimate on calibration days (POWER.md section 4) and feasibility measurements\n")
    W.append("**PILOT, calibration days only (operating days ending <= 2024-06-01 12:00). Not a result; never reported as one.** "
             "Every number below is MEASURED by `experiments/pilot/fuel_variance.py` (generated file; do not edit by hand).\n")
    W.append("Command, from the repository root:\n\n    python3 -B experiments/pilot/fuel_variance.py\n")
    W.append(f"Wall time: data load {t_load:.0f} s (cache: {'used' if (not a.no_cache and t_load < 30) else 'rebuilt'}), "
             f"simulation {t_sim:.0f} s on {a.workers} workers, total {t_total:.0f} s. Held-out rows are never read "
             "(`data_prep.prepare` filters at the parquet read); the calibration slice is cut at 2024-06-01 12:00 and asserted.\n")
    W.append("Pilot simplifications (not the protocol design): LF and CC read the last measured net load as n̂ (persistence); "
             "CERT = LF inside the predecessor (R*, C) shield with a constant-ε bound (α = 0.10) on an in-sample "
             "5-min-slot median profile of calibration days (one vintage per day, fixed-end window to de; C checked only inside "
             "the window), because the protocol's gradient-boosted telemetry forecaster does not exist yet. GENOFF = never-on "
             "stress policy, unshielded. ROLL_GENOFF = never-on inside the predecessor literal rollout shield with W = d + 1, "
             "c = 1 (not tuned), N_max = max x and r_up = max 5-min rise of x on calibration days (PROTOCOL 4.4 inputs). Residual "
             "missing 5-min slots on usable days are linearly interpolated (count in table 1). Fuel = adjusted day fuel of "
             "PROTOCOL 2.1 (fuel + 0.25/0.95 × (s_ds − s_de)). AS day = A_δ > 1e-6 kWh against F0_δ from the arm's own state at ds.\n")
    W.append("Sizings: `protocol_max` = PROTOCOL section 3 as drafted (N_L, N_net = max of 5-min means); `robust_p999` = the "
             "change proposed in `results/pilot/feasibility.md` (N_L, N_net = 99.9th percentile of 5-min means), same ratios "
             "(battery 4 h × N_L, P_inv 1.2 × N_L, P_g = κ × N_net); `robust_p999_2h` = the same with a 2 h battery.\n")
    W.append("## 1. Plant sizing per site (calibration days)\n")
    W.append(md_table(size_df, list(size_df.columns), {"op_days": "{}", "runs": "{}", "longest_run": "{}", "filled_slots": "{}"}))
    W.append("\n## 2. κ_low rule (PROTOCOL 4.1): median over calibration days of the longest run of x > κ·base (steps); the rule needs ≥ 19 at every primary site\n")
    piv = klow_df.pivot_table(index=["base", "kappa"], columns="site", values="median_longest_run_steps").reset_index()
    piv.columns = [str(c) for c in piv.columns]
    W.append(md_table(piv, list(piv.columns), {"kappa": "{:.1f}"}))
    piv2 = klow_df.pivot_table(index=["base", "kappa"], columns="site", values="share_days_ge19").reset_index()
    piv2.columns = [str(c) for c in piv2.columns]
    W.append("\nShare of calibration days with such a run ≥ 19 steps:\n\n" + md_table(piv2, list(piv2.columns), {"kappa": "{:.1f}"}))
    for z in SIZINGS:
        kz, okz = KLOW[z]
        W.append(f"\nκ_low rule, sizing `{z}` (ladder {KAPPA_LOW_LADDER if z == 'protocol_max' else KAPPA_LOW_EXT}): κ_low = {kz} "
                 f"({'a level qualifies' if okz else 'NO level qualifies; default used'}). κ levels simulated: {KAPPAS[z]}.")
    W.append("\n## 3. Data resolution (calibration days)\n")
    W.append(md_table(diag_df, list(diag_df.columns)))
    W.append("\n## 4. Avoidable-shortfall days and unserved energy, summed over the 4 primary sites\n")
    W.append(md_table(as_df, list(as_df.columns), {"site_days": "{}", "AS_days": "{}", "d": "{}", "kappa": "{:.1f}"}))
    W.append("\n## 5. Pooled fuel statistics over the 4 primary sites (sites as strata; within-site SDs pooled, divided by the pooled LF mean)\n")
    W.append(md_table(pool_df, ["sizing", "kappa", "d", "contrast", "n_days", "LF_mean_L", "LF_sd_within_L", "LF_cv_level", "LF_lag1",
                                "mean_diff_L", "sd_diff_within_L", "cv_d", "lag1_diff", "DEFF_76"],
                      {"n_days": "{}", "d": "{}", "kappa": "{:.1f}"}))
    W.append("\nBorrowed planning values for comparison (POWER.md §4): cv_d 0.032 / 0.10 / 0.165 / 0.428, φ_fuel 0.3, "
             "LF scale 20.55 L/day (ASSUMED). DEFF_76 = 1 + 2Σ_{k<76}(1 − k/76)φ^k at the measured lag-1 of the paired difference.\n")
    W.append("## 6. Daily fuel per sizing, site, κ, d and arm (L per operating day)\n")
    cols = ["sizing", "site", "kappa", "d", "arm", "n_days", "mean_fuel_L", "sd_fuel_L", "zero_fuel_share", "lag1_fuel", "mean_diff_L",
            "sd_diff_L", "cv_d", "lag1_diff", "AS_days", "mean_unserved_kWh", "starts_per_day", "bypass_days"]
    W.append(md_table(res[res.arm.isin(["LF", "CC", "CERT"])], cols,
                      {"n_days": "{}", "d": "{}", "AS_days": "{}", "bypass_days": "{}", "kappa": "{:.1f}"}))
    W.append("\n## 6b. Battery-hours sensitivity (robust_p999 N_L and N_net, d = 3; battery = h × N_L, all else unchanged; AS days summed over the 4 sites; fuel = mean of site means)\n")
    W.append(md_table(bh_df, list(bh_df.columns), {"site_days": "{}", "AS_days": "{}", "kappa": "{:.1f}", "battery_h": "{:.0f}"}))
    W.append("\n## 7. Simulation speed (this harness; pure-Python predecessor plant, LF and shields; includes the F0 meter)\n")
    ts = tim.groupby("arm").apply(lambda g: pd.Series(dict(steps=int(g.steps.sum()), seconds=float(g.seconds.sum()),
                                                            steps_per_s=float(g.steps.sum() / g.seconds.sum()))),
                                  include_groups=False).reset_index()
    W.append(md_table(ts, list(ts.columns), {"steps": "{}", "steps_per_s": "{:.0f}", "seconds": "{:.1f}"}))
    W.append("\n## 8. CE-MPC solve time at the protocol settings (15-min model, N = 96, gap 1e-2, limit 5 s, sizing protocol_max, "
             "κ 1.0, d 3, n̂ = block-averaged truth, random SoC in [0.3, 1.0] of capacity, generator off)\n")
    if len(mpc_df):
        q = mpc_df.seconds
        W.append(f"solves {len(q)}; median {q.median():.2f} s; mean {q.mean():.2f} s; p95 {q.quantile(.95):.2f} s; max {q.max():.2f} s; "
                 f"time-limit hits {int((mpc_df.status == 1).sum())}; no incumbent {int((~mpc_df.incumbent).sum())}. "
                 f"Per site mean: " + ", ".join(f"{s} {g.seconds.mean():.2f} s" for s, g in mpc_df.groupby("site")) + ".\n")
    open(os.path.join(ROOT, "results/pilot/fuel_variance.md"), "w").write("\n".join(W))
    print(f"done in {t_total:.0f} s; kappa_low={KLOW}")


if __name__ == "__main__":
    main()
