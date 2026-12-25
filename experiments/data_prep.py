"""PILOT data pipeline (development data only). SPDX-License-Identifier: MIT

Per site (coded S01..S16): 5-min load, PV, SoC, genset; clock correction; curtailment flags and
"reconstructed available PV"; load-censoring rule; site ranking; peak net load.

HELD-OUT RULE: every timestamp >= 2024-09-01 00:00 local is held out. Rows are filtered while the
parquet file is read, before any statistic, and asserted absent. Nothing held out is ever written.

Run from the repository root:  python3 experiments/data_prep.py [data/raw/vrmgeneration.parquet]
Downstream code:               from data_prep import prepare   # {code: 5-min DataFrame}, in memory
No site names are printed or written; codes follow experiments/data_check.py (sorted name order).
"""
import os
import sys

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

SRC = "data/raw/vrmgeneration.parquet"
OUT = "results/pilot"
HELDOUT = pd.Timestamp("2024-09-01 00:00:00")
SWITCH_DAY = pd.Timestamp("2024-03-11")  # logger clock jumps forward on this day at every site

# Pilot choices (to be fixed or changed in PROTOCOL.md)
FFILL_SLOTS = 3          # hold a 5-min value forward over at most 3 empty slots (samples <= 20 min apart)
COMPLETE = 0.95          # share of 5-min slots with load, PV and SoC for a "complete" day
NEAR_ZERO_W = 50.0       # total AC consumption below this is "near zero"
LOW_SOC = 30.0           # near-zero run with SoC <= this (or low-battery warning/alarm) is an outage
LONG_RUN_SLOTS = 12      # near-zero run of >= 60 min is an outage whatever the battery says
EXCLUDE_H = 1.0          # rule (a): drop a site-day with more outage hours than this
IMPUTE_MAX_H = 6.0       # rule (b): impute outage slots on days with at most this many outage hours
DONOR_DAYS = 14          # imputation donors: outage-free complete days within +/- this many days
SOC_FULL, SOC_HIGH, PLATEAU = 95.0, 90.0, 0.5   # curtailment: SoC>=95, or SoC>=90 and PV<0.5*envelope
Q_ENV, ENV_HALF_DAYS, ENV_HALF_SLOTS, ENV_MIN_N = 0.90, 30, 2, 8
FOLDS, SEED = 5, 0

LOAD = [f"System_overview_AC_Consumption_L{i}" for i in (1, 2, 3)]
GEN = [f"System_overview_Genset_L{i}" for i in (1, 2, 3)]
SOC = ["System_overview_Battery_SOC", "Battery_Monitor_State_of_charge"]
ALARM = "VE_Bus_System_Low_battery"


def pv_columns(names):
    return [n for n in names if (n.startswith("Solar_Charger_") and n.endswith("_PV_power")) or
            (n.startswith("PV_Inverter_") and n.endswith(("_L1_Power", "_L2_Power", "_L3_Power")))]


def load_dev(src):
    """Read only needed columns and only development rows."""
    pv = pv_columns(pq.ParquetFile(src).schema_arrow.names)
    cols = ["timestamp_local", "Project_Name", ALARM] + SOC + LOAD + GEN + pv
    df = pq.read_table(src, columns=cols, filters=[("timestamp_local", "<", HELDOUT)]).to_pandas()
    assert df["timestamp_local"].notna().all() and (df["timestamp_local"] < HELDOUT).all(), "held-out leak"
    names = sorted(df["Project_Name"].dropna().unique())
    assert len(names) == 16, "expected 16 sites (codes would not match data_check.py)"
    df["site"] = df.pop("Project_Name").map({s: f"S{i+1:02d}" for i, s in enumerate(names)})
    for c in SOC + LOAD + GEN + pv:
        df[c] = pd.to_numeric(df[c], errors="coerce").astype("float32")
    df["low_batt"] = df.pop(ALARM).map({"Ok": 0.0, "Warning": 1.0, "Alarm": 1.0}).astype("float32")
    return df, pv


def correct_clock(d, pv):
    """Stamps before the 2024-03-11 forward jump run behind local time. Offset (+1 h or +3 h) is inferred
    from the shift of the daily PV energy centroid across the jump."""
    d = d.sort_values("timestamp_local").reset_index(drop=True)
    t = d["timestamp_local"]
    gaps = t.diff()
    on_day = (t >= SWITCH_DAY) & (t < SWITCH_DAY + pd.Timedelta("1D"))
    i = gaps[on_day].idxmax()
    boundary, gap_h = t[i], gaps[i].total_seconds() / 3600
    p = d[pv].sum(axis=1, min_count=1)
    p.index = t
    p = p.resample("15min").mean().dropna()
    day = p.index.floor("D")
    cen = (p * (p.index.hour + p.index.minute / 60)).groupby(day).sum() / p.groupby(day).sum()
    cen = cen[p.groupby(day).count() > 30]
    before = cen[cen.index < SWITCH_DAY].tail(60).median()
    after = cen[cen.index > SWITCH_DAY].head(60).median()
    off = 3 if after - before > 2 else 1
    d.loc[t < boundary, "timestamp_local"] += pd.Timedelta(hours=off)
    assert (d["timestamp_local"] < HELDOUT).all(), "held-out leak after clock shift"
    return d, dict(offset_h=off, centroid_before_h=round(before, 2), centroid_after_h=round(after, 2),
                   jump_gap_h=round(gap_h, 2))


def to_grid(d, pv):
    d = d.set_index("timestamp_local")
    cols = SOC + LOAD + GEN + pv + ["low_batt"]
    idx = pd.date_range(d.index.min().floor("D"), HELDOUT, freq="5min", inclusive="left")
    g = d[cols].resample("5min").mean().reindex(idx)
    observed = g[pv].notna().any(axis=1)
    g = g.ffill(limit=FFILL_SLOTS)
    day = g.index.floor("D")

    def total(parts):
        # a phase/charger is required in a slot if it reported at all within +/- 7 days
        has = g[parts].notna().groupby(day).any().astype(float).rolling(15, center=True, min_periods=1).max()
        req = has.reindex(day).to_numpy() > 0
        ok = (g[parts].notna().to_numpy() | ~req).all(axis=1) & req.any(axis=1)
        return g[parts].sum(axis=1, min_count=1).where(ok)

    out = pd.DataFrame(index=idx)
    out["load_W"] = total(LOAD)
    out["pv_W"] = total(pv)
    out["soc"] = g[SOC[0]].fillna(g[SOC[1]])
    gen = g[GEN].sum(axis=1, min_count=1)
    out["gen_W"] = gen.fillna(0).where(out["load_W"].notna())  # genset is logged only when it has a value
    out["low_batt"] = g["low_batt"].fillna(0) > 0
    out["observed"] = observed
    return out


def classify_load(g):
    nz = g["load_W"] < NEAR_ZERO_W  # NaN is not near-zero (telemetry gap, not outage)
    run = (nz != nz.shift()).cumsum()
    dur = nz.groupby(run).transform("size")
    sig = (g["low_batt"] | (g["soc"] <= LOW_SOC)).groupby(run).transform("max").astype(bool)
    g["outage_batt"] = nz & sig
    g["outage_long"] = nz & ~sig & (dur >= LONG_RUN_SLOTS)
    g["outage"] = g["outage_batt"] | g["outage_long"]
    g["low_demand"] = nz & ~g["outage"]


def day_table(g):
    day = g.index.floor("D")
    present = g[["load_W", "pv_W", "soc"]].notna().all(axis=1)
    t = pd.DataFrame({"complete": present.groupby(day).mean() >= COMPLETE,
                      "outage_h": g["outage"].groupby(day).sum() / 12})
    return t


def impute_load(g, days):
    """Same clock hour, median of outage-free complete days within +/- DONOR_DAYS (fallback: all of them)."""
    day = g.index.floor("D")
    donors = days.index[days["complete"] & (days["outage_h"] == 0)]
    h = g["load_W"].where(day.isin(donors)).groupby([day, g.index.hour]).median().unstack()
    h = h.reindex(days.index)
    local = h.rolling(2 * DONOR_DAYS + 1, center=True, min_periods=3).median()
    allm = h.median() if len(donors) >= 3 else h.median() * np.nan
    local = local.fillna(allm)
    fill = local.to_numpy()[days.index.get_indexer(day), g.index.hour]
    ok = g["outage"] & day.isin(days.index[days["outage_h"] <= IMPUTE_MAX_H])
    g["load_imp_W"] = g["load_W"].astype(float).where(~g["outage"], np.nan)
    g.loc[ok, "load_imp_W"] = fill[ok.to_numpy()]
    return len(donors)


# ---------------------------------------------------------------- available PV
def envelope(M, train):
    """Q_ENV quantile of unflagged PV by (day, 5-min slot), pooled over +/- days and +/- slots.
    M: days x 288, NaN where flagged or missing. train: boolean per day."""
    n = len(M)
    Mt = np.where(train[:, None], M, np.nan)
    stack = np.stack([np.roll(Mt, k, axis=1) for k in range(-ENV_HALF_SLOTS, ENV_HALF_SLOTS + 1)])
    E = np.full_like(M, np.nan)
    for half in (ENV_HALF_DAYS, 3 * ENV_HALF_DAYS, n):
        for d in range(n):
            need = np.isnan(E[d])
            if not need.any():
                continue
            v = np.sort(stack[:, max(0, d - half):d + half + 1].reshape(-1, 288), axis=0)  # NaN sorts last
            c = (~np.isnan(v)).sum(axis=0)
            i = np.clip(np.round(Q_ENV * (c - 1)).astype(int), 0, None)
            q = v[i, np.arange(288)]
            E[d] = np.where(need & (c >= ENV_MIN_N), q, E[d])
    return E


def day_index(P, E, use, train):
    """Daily clear-sky index k = sum(P)/sum(E) over usable daylight slots; else median of training days."""
    u = use & ~np.isnan(P) & ~np.isnan(E)
    num, den, n = np.where(u, P, 0).sum(1), np.where(u, E, 0).sum(1), u.sum(1)
    k = np.where((n >= 6) & (den > 0), num / np.where(den > 0, den, 1), np.nan)
    med = np.nanmedian(k[train]) if np.isfinite(k[train]).any() else 1.0
    return np.where(np.isfinite(k), np.clip(k, 0.05, 1.5), med), med


def curtailment(P, S, train):
    full = S >= SOC_FULL
    E0 = envelope(np.where(full, np.nan, P), train)
    daylight = E0 > 0.05 * np.nanmax(E0)
    plateau = (S >= SOC_HIGH) & ~full & (P < PLATEAU * E0)
    flag = daylight & (full | plateau)
    return flag, daylight, plateau & daylight


def scores(pred, P, mask, daylight):
    """Errors over days with at least one masked observed slot. Daily energy = daylight energy with the
    masked slots replaced by predictions."""
    mask = mask & ~np.isnan(P) & ~np.isnan(pred)
    days = mask.any(axis=1)
    if not days.any():
        return dict(days=0)
    err = (pred - P)[mask]
    base = np.where(daylight & ~np.isnan(P), P, 0)
    e_true = base.sum(1)[days] / 12000
    e_err = np.where(mask, pred - P, 0).sum(1)[days] / 12000
    return dict(days=int(days.sum()),
                p_mae_kW=np.abs(err).mean() / 1000, p_nmae=np.abs(err).mean() / P[mask].mean(),
                p_bias=err.mean() / P[mask].mean(),
                e_mae_kWh=np.abs(e_err).mean(), e_nmae=np.abs(e_err).mean() / e_true.mean(),
                e_bias=e_err.mean() / e_true.mean())


def reconstruct(g, days):
    idx = days.index
    P = g["pv_W"].to_numpy(float).reshape(len(idx), 288)
    S = g["soc"].to_numpy(float).reshape(len(idx), 288)
    obs = g["observed"].to_numpy().reshape(len(idx), 288)
    everyone = np.ones(len(idx), bool)
    flag, daylight, plateau = curtailment(P, S, everyone)
    M = np.where(flag, np.nan, P)
    E = envelope(M, everyone)
    k, _ = day_index(P, E, daylight & ~flag, everyone)
    pred = k[:, None] * E
    avail = np.where(flag, np.fmax(P, pred), P)
    avail = np.where(np.isnan(P), np.nan, avail)
    g["curtail_flag"] = flag.ravel()
    g["pv_avail_W"] = avail.ravel()  # "reconstructed available PV"

    # ---- out-of-sample tests on development days
    comp = days["complete"].to_numpy()
    nd = daylight.sum(1)
    share = np.where(nd > 0, (flag & daylight).sum(1) / np.maximum(nd, 1), 1.0)
    clean = comp & (nd > 0) & (share <= 0.05)          # unflagged days
    curtailed = np.flatnonzero(comp & (share >= 0.20))  # donors of realistic masks
    rng = np.random.default_rng(SEED)
    fold = rng.integers(0, FOLDS, len(idx))
    obs_day = daylight & obs & ~np.isnan(P)
    u = obs_day & ~flag
    rank = np.cumsum(u, axis=1)
    tail = u & (rank > (u.sum(1) // 2)[:, None]) & (comp & (u.sum(1) >= 24))[:, None]
    donor = rng.choice(curtailed, len(idx)) if len(curtailed) else None

    pm, pw, pt = (np.full_like(P, np.nan) for _ in range(3))
    mask_m = np.zeros_like(flag)
    if donor is not None:
        mask_m = flag[donor] & obs_day & clean[:, None]
    for f in range(FOLDS):
        te, tr = fold == f, fold != f
        Ef = envelope(M, tr)
        if donor is not None:
            km, _ = day_index(P, Ef, u & ~mask_m, tr)
            pm[te] = (km[:, None] * Ef)[te]
        _, med = day_index(P, Ef, u, tr)
        pw[te] = (med * Ef)[te]
        kt, _ = day_index(P, Ef, u & ~tail, tr)
        pt[te] = (kt[:, None] * Ef)[te]

    res = {"mask": scores(pm, P, mask_m, daylight),
           "tail": scores(pt, P, tail, daylight),
           "whole_day": scores(pw, P, obs_day & clean[:, None], daylight)}
    # temporal block: last 28 days up to the last complete day, envelope from earlier days only
    if comp.any():
        end = np.flatnonzero(comp)[-1] + 1
        start = max(0, end - 28)
        tr = np.arange(len(idx)) < start
        block = np.zeros(len(idx), bool)
        block[start:end] = True
        Eb = envelope(M, tr)
        kb, _ = day_index(P, Eb, u & ~tail, tr)
        res["last4w_tail"] = scores(kb[:, None] * Eb, P, tail & block[:, None], daylight)
    day_w = daylight & ~np.isnan(P)
    ok = comp[:, None] & day_w
    stats = dict(curtail_share=(flag & ok).sum() / max(ok.sum(), 1),
                 plateau_only_share=(plateau & ok).sum() / max(ok.sum(), 1),
                 unflagged_days=int(clean.sum()), mask_donor_days=int(len(curtailed)),
                 recon_uplift=np.nansum(np.where(comp[:, None], avail - P, 0)) /
                 max(np.nansum(np.where(comp[:, None], P, 0)), 1))
    return stats, res


# ---------------------------------------------------------------- causal series (PROTOCOL C6, added in P2)
CAUSAL_DAYS = 28          # past-only envelope window (days before the current day), as the pilot's last4w_tail test
CAUSAL_REQ_DAYS = 14      # a phase/charger is required if it reported on any of the previous 14 days (trailing window)


def envelope_past(M, days=CAUSAL_DAYS):
    """Q_ENV quantile of M (days x 288, NaN = flagged/missing) over the previous `days` days only (never the current or a
    later day), pooled over +/- ENV_HALF_SLOTS slots; NaN where fewer than ENV_MIN_N values."""
    n = len(M)
    stack = np.stack([np.roll(M, k, axis=1) for k in range(-ENV_HALF_SLOTS, ENV_HALF_SLOTS + 1)])
    E = np.full_like(M, np.nan)
    for d in range(1, n):
        v = np.sort(stack[:, max(0, d - days):d].reshape(-1, 288), axis=0)   # NaN sorts last
        c = (~np.isnan(v)).sum(axis=0)
        i = np.clip(np.round(Q_ENV * (c - 1)).astype(int), 0, None)
        q = v[i, np.arange(288)]
        E[d] = np.where(c >= ENV_MIN_N, q, np.nan)
    return E


def causal_series(d, pv):
    """Past-only ("causal") 5-min load and available PV (W), the only versions a forecaster or policy may read
    (PROTOCOL section 3). The value of bin t uses rows of bins <= t only:
      - 5-min bin means, forward fill <= FFILL_SLOTS bins (past only);
      - a phase/charger is required if it reported on any of the previous CAUSAL_REQ_DAYS days (trailing window);
      - load: censored slots are left missing: every near-zero reading (< NEAR_ZERO_W) is set missing, because whether it
        is an outage is only known later; nothing is imputed;
      - PV: curtailment flags and the envelope use the previous CAUSAL_DAYS days only; the clear-sky index of a flagged slot is
        the running ratio over the day's unflagged daylight slots up to that slot (>= 6 slots), else the median index of the
        previous CAUSAL_DAYS days."""
    d = d.set_index("timestamp_local")
    cols = SOC + LOAD + pv
    idx = pd.date_range(d.index.min().floor("D"), HELDOUT, freq="5min", inclusive="left")
    g = d[cols].resample("5min").mean().reindex(idx).ffill(limit=FFILL_SLOTS)
    day = g.index.floor("D")

    def total(parts):
        has = g[parts].notna().groupby(day).any().astype(float)
        has = has.shift(1).rolling(CAUSAL_REQ_DAYS, min_periods=1).max().fillna(0.0)
        req = has.reindex(day).to_numpy() > 0
        ok = (g[parts].notna().to_numpy() | ~req).all(axis=1) & req.any(axis=1)
        return g[parts].sum(axis=1, min_count=1).where(ok)

    load = total(LOAD)
    load = load.where(load >= NEAR_ZERO_W)
    P = total(pv).to_numpy(float).reshape(-1, 288)
    S = g[SOC[0]].fillna(g[SOC[1]]).to_numpy(float).reshape(-1, 288)
    full = S >= SOC_FULL
    E0 = envelope_past(np.where(full, np.nan, P))
    rowmax = np.where(np.isfinite(E0).any(axis=1), np.nanmax(np.where(np.isfinite(E0), E0, -np.inf), axis=1), np.nan)
    with np.errstate(invalid="ignore"):
        daylight = E0 > 0.05 * rowmax[:, None]
        flag = daylight & (full | ((S >= SOC_HIGH) & ~full & (P < PLATEAU * E0)))
    E = envelope_past(np.where(flag, np.nan, P))
    u = daylight & ~flag & ~np.isnan(P) & ~np.isnan(E)
    cnum = np.cumsum(np.where(u, P, 0.0), axis=1)
    cden = np.cumsum(np.where(u, E, 0.0), axis=1)
    cn = np.cumsum(u, axis=1)
    kday = np.where((cn[:, -1] >= 6) & (cden[:, -1] > 0), cnum[:, -1] / np.where(cden[:, -1] > 0, cden[:, -1], 1), np.nan)
    kmed = np.full(len(P), np.nan)
    for i in range(1, len(P)):
        w = kday[max(0, i - CAUSAL_DAYS):i]
        if np.isfinite(w).any():
            kmed[i] = np.nanmedian(w)
    krun = np.where((cn >= 6) & (cden > 0), cnum / np.where(cden > 0, cden, 1), kmed[:, None])
    krun = np.clip(np.where(np.isfinite(krun), krun, 1.0), 0.05, 1.5)
    with np.errstate(invalid="ignore"):
        avail = np.where(flag & np.isfinite(E), np.fmax(P, krun * E), P)
    avail = np.where(np.isnan(P), np.nan, avail)
    return pd.DataFrame({"load_causal_W": load.to_numpy(float), "pv_causal_W": avail.ravel()}, index=idx)


def prepare(src=SRC, causal=False):
    """Return ({code: 5-min frame}, {code: day table}, {code: info}) for development data.
    causal=True adds the past-only columns load_causal_W, pv_causal_W (PROTOCOL C6); the truth columns are unchanged."""
    df, pv = load_dev(src)
    frames, tables, info = {}, {}, {}
    for code in sorted(df["site"].unique()):
        d = df[df["site"] == code]
        d, clock = correct_clock(d, pv)
        sp = [c for c in pv if d[c].notna().any()]
        g = to_grid(d, sp)
        assert (g.index < HELDOUT).all(), "held-out leak in grid"
        classify_load(g)
        days = day_table(g)
        donors = impute_load(g, days)
        stats, res = reconstruct(g, days)
        days["usable"] = days["complete"] & (days["outage_h"] <= IMPUTE_MAX_H) & (donors >= 3)
        if causal:
            c = causal_series(d, sp)
            assert (c.index == g.index).all()
            g["load_causal_W"] = c["load_causal_W"].to_numpy()
            g["pv_causal_W"] = c["pv_causal_W"].to_numpy()
        frames[code], tables[code] = g, days
        info[code] = dict(clock=clock, stats=stats, recon=res, n_pv=len(sp), donor_days=donors)
    return frames, tables, info


# ---------------------------------------------------------------- reporting
def md(df):
    def f(v):
        if isinstance(v, (float, np.floating)):
            return "n/a" if np.isnan(v) else f"{v:.3f}".rstrip("0").rstrip(".")
        return str(v)
    head = "| " + " | ".join(df.columns) + " |\n|" + "---|" * len(df.columns) + "\n"
    return head + "".join("| " + " | ".join(f(v) for v in r) + " |\n" for r in df.astype(object).values)


def main(src):
    frames, tables, info = prepare(src)
    clock, cens, rec, curt, peak = [], [], [], [], []
    for s in frames:
        g, t, i = frames[s], tables[s], info[s]
        c = t[t["complete"]]
        n = max(len(c), 1)
        in_c = g.index.floor("D").isin(c.index)
        x = g[in_c]
        nslot = max(int(x["load_W"].notna().sum()), 1)
        clock.append(dict(site=s, **i["clock"]))
        cens.append(dict(
            site=s, calendar_days=len(t), complete_days=len(c),
            near_zero_slots=(x["load_W"] < NEAR_ZERO_W).sum() / nslot,
            outage_lowbatt_slots=x["outage_batt"].sum() / nslot,
            outage_long_slots=x["outage_long"].sum() / nslot,
            low_demand_slots=x["low_demand"].sum() / nslot,
            nearzero_with_pv=((x["load_W"] < NEAR_ZERO_W) & (x["pv_W"] > 100)).sum() / nslot,
            days_any_outage=(c["outage_h"] > 0).sum() / n,
            excluded_a_days=int((c["outage_h"] > EXCLUDE_H).sum()),
            excluded_a_share=(c["outage_h"] > EXCLUDE_H).sum() / n,
            imputed_b_days=int(((c["outage_h"] > 0) & (c["outage_h"] <= IMPUTE_MAX_H)).sum()),
            excluded_b_days=int((c["outage_h"] > IMPUTE_MAX_H).sum()),
            excluded_b_share=(c["outage_h"] > IMPUTE_MAX_H).sum() / n,
            usable_days=int(t["usable"].sum()), donor_days=i["donor_days"]))
        curt.append(dict(site=s, pv_sources=i["n_pv"], **i["stats"]))
        for test, r in i["recon"].items():
            rec.append(dict(site=s, test=test, **r))
        u = g[g.index.floor("D").isin(t.index[t["usable"]])]
        net = (u["load_imp_W"] - u["pv_avail_W"]).clip(lower=0).dropna() / 1000
        obs_load = g["load_W"][in_c & ~g["outage"]].dropna() / 1000
        gen = g["gen_W"].dropna() / 1000
        q = lambda v, p: float(v.quantile(p)) if len(v) else np.nan
        peak.append(dict(site=s, usable_days=int(t["usable"].sum()), peak_net_kW=q(net, 1.0),
                         net_p999_kW=q(net, 0.999), net_p99_kW=q(net, 0.99),
                         peak_load_kW=q(obs_load, 1.0), load_p999_kW=q(obs_load, 0.999),
                         genset_max_kW=q(gen, 1.0)))
    cens, curt, rec, peak, clock = map(pd.DataFrame, (cens, curt, rec, peak, clock))

    # site ranking: more usable days, less censoring, less curtailment (equal-weight rank sum)
    r = cens[["site", "usable_days", "excluded_a_share"]].merge(curt[["site", "curtail_share", "unflagged_days"]])
    tail = rec[rec["test"] == "tail"][["site", "days", "e_nmae", "p_nmae"]].rename(
        columns={"days": "tail_days", "e_nmae": "tail_e_nmae", "p_nmae": "tail_p_nmae"})
    r = r.merge(tail, how="left")
    r["rank_sum"] = (r["usable_days"].rank(ascending=False) + r["excluded_a_share"].rank()
                     + r["curtail_share"].rank())
    r = r.sort_values(["rank_sum", "site"])
    # eligibility (pilot): enough days, few days dropped by rule (b), and a reconstruction tested on enough days
    r = r.merge(cens[["site", "excluded_b_share"]])
    elig = (r["usable_days"] >= 250) & (r["excluded_b_share"] <= 0.15) & (r["tail_days"] >= 50)
    r["set"] = np.where(elig, "primary",
                        np.where((r["usable_days"] >= 150) & (r["excluded_b_share"] <= 0.30),
                                 "secondary", "not proposed"))
    primary = r.loc[r["set"] == "primary", "site"].tolist()
    secondary = r.loc[r["set"] == "secondary", "site"].tolist()

    os.makedirs(OUT, exist_ok=True)
    for name, tab in [("clock", clock), ("censoring", cens), ("curtailment", curt),
                      ("reconstruction_error", rec), ("site_ranking", r), ("peak_net_load", peak)]:
        tab.round(4).to_csv(f"{OUT}/{name}.csv", index=False)

    test_names = {"mask": "curtailment-shaped masks on unflagged days",
                  "tail": "second half of each day's unflagged slots",
                  "whole_day": "whole unflagged day hidden",
                  "last4w_tail": "last 28 days, past-only envelope, second half"}
    pooled = []
    for k, label in test_names.items():
        x = rec[(rec["test"] == k) & (rec["days"] > 0)]
        if len(x):
            pooled.append(dict(test=k, meaning=label, sites=len(x), site_days=int(x["days"].sum()),
                               median_p_nmae=x["p_nmae"].median(), median_e_nmae=x["e_nmae"].median(),
                               worst_e_nmae=x["e_nmae"].max(), median_e_bias=x["e_bias"].median()))
    text = f"""# PILOT: data preparation (development data only; no scored result)

Generated by `experiments/data_prep.py` (do not edit by hand). Command, from the repository root:

    python3 experiments/data_prep.py data/raw/vrmgeneration.parquet

Held-out rule: rows with timestamp >= {HELDOUT} are filtered during the parquet read, asserted absent before and after
the clock shift and on the 5-min grid (all assertions passed in this run). Sites are codes only.

## 1. Clock, resampling, gaps
- Every site shows a forward clock jump on {SWITCH_DAY.date()}. Before it, stamps are behind local time; the script adds
  +1 h or +3 h, chosen from the shift in the daily PV energy centroid. INFERENCE: earlier rows were stamped in UTC, +3 h
  sites match UTC+3 (Kenya) and +1 h sites UTC+1 (Nigeria). After the jump stamps are used as local clock time.
  `data_check.py` did not correct this, so its hour-of-day statements mix two clocks.
- 5-min bin mean; a value is held forward over at most {FFILL_SLOTS} empty bins (20 min), longer gaps stay missing.
  Typical logging is about 15 min, so 5-min values are partly repeats. Errors below use observed bins only.
- A charger or phase that reported within +/-7 days is required, otherwise the slot total is missing.
- Genset power with no logged value is taken as 0 where load exists (assumption).

{md(clock)}
## 2. Load censoring rule (pilot)
- Near zero: total AC consumption < {NEAR_ZERO_W:.0f} W.
- Outage: a near-zero run with SoC <= {LOW_SOC:.0f}% or a VE.Bus low-battery warning/alarm anywhere in it, or lasting >= {LONG_RUN_SLOTS*5} min.
- Otherwise low true demand. Missing load is a telemetry gap, not an outage. VE.Bus state is empty in the file and
  output frequency stays near 50 Hz at zero load, so neither identifies outages.
- (a) Exclusion: drop a site-day with > {EXCLUDE_H:g} h of outage.
- (b) Imputation: on days with <= {IMPUTE_MAX_H:g} h, fill outage slots with the same-hour median of outage-free complete days within
  +/-{DONOR_DAYS} days (fallback: all such days); drop days above {IMPUTE_MAX_H:g} h. "usable" = complete and passes (b).
- Both rules remove or fill exactly the stressed days/hours, so demand is likely understated (selection bias).
  Donor windows are two-sided: offline use only, not a forecaster input.

Shares of days are over complete days; slot shares are over observed load slots on complete days.

{md(cens)}
## 3. Curtailment flags and reconstructed available PV
- Flag (daylight): SoC >= {SOC_FULL:.0f}%, or SoC >= {SOC_HIGH:.0f}% and PV < {PLATEAU} x envelope.
- Envelope: {Q_ENV} quantile of unflagged PV by 5-min slot, +/-{ENV_HALF_SLOTS} slots and +/-{ENV_HALF_DAYS} days (widened when sparse). No coordinates, no pvlib.
- Flagged slot: max(measured, k x envelope), k = the day's unflagged energy ratio. Output name: **reconstructed available PV**.

{md(curt)}
`recon_uplift` = reconstructed minus measured energy, as a share of measured (complete days).

## 4. Out-of-sample error ({FOLDS}-fold by day, seed {SEED})
nMAE = MAE / mean measured value over the scored slots (power) or days (daylight energy). In `mask` and `tail`,
unhidden slots are kept as measured in the daily energy, so daily errors are diluted by them.

{md(pd.DataFrame(pooled))}
Per site:

{md(rec)}
**Limit:** truth exists only on unflagged intervals, which are the lower-SoC (cloudier, higher-demand or morning) ones.
The error on truly curtailed intervals cannot be measured from this data.

## 5. Site ranking and proposed sets
Rank sum of usable days (more is better), share excluded by rule (a), and curtailment share (lower is better).
Primary: usable >= 250, share dropped by rule (b) <= 0.15, tail test on >= 50 days. Secondary: usable >= 150 and
rule (b) share <= 0.30. The rank sum only orders the table. These thresholds were chosen in this pilot AFTER
inspecting development data, so PROTOCOL.md must adopt or change them openly.
Reconstruction error is reported, not used as a cut (its threshold belongs to G1).

- **Primary:** {", ".join(primary) or "none"}
- **Secondary:** {", ".join(secondary) or "none"}

{md(r)}
## 6. Peak net load (for kappa sizing)
Net load = max(load after rule (b) - reconstructed available PV, 0), usable days, 5-min means.
`peak_load_kW` = observed load outside outages on complete days. Sub-5-min peaks are not captured.

{md(peak)}
## 7. Open issues found in this pilot
- Generator sites (those with non-zero genset): load is near zero for long stretches, also with healthy SoC and PV
  present. Whether this is scheduled supply, a lockout or load fed on an unmetered path is UNVERIFIED. They yield
  (almost) no usable days under rules (a)/(b), so no primary or secondary site has a logged genset.
- Reconstructed PV is mostly model output where `recon_uplift` is large; its error on curtailed intervals is unknown.
- S05 has no complete day (PV record too sparse).
- A charger that stops reporting for more than 7 days is no longer required, so a partial logger failure can look
  like low PV (seen at S04 from June 2024, where load is also missing).
"""
    with open(f"{OUT}/data_prep.md", "w") as fh:
        fh.write(text)
    print(md(r))
    print(md(pd.DataFrame(pooled)))
    print("primary:", primary, "secondary:", secondary)
    print("held-out assertions: PASS")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else SRC)
