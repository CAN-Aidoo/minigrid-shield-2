# SPDX-License-Identifier: MIT
"""Data layer: the frozen pipeline (experiments/data_prep.py) run once, cached outside the repository, plus the held-out
guards of V4. HELD-OUT RULE (section 3): no row with timestamp >= 2024-09-01 00:00 local (after the clock fix) is read before
G2. `data_prep.load_dev` filters at the parquet read; every array here is asserted again on load.

Per site the cache holds the 5-min grid start, truth series (load after censoring rule (b), reconstructed available PV), the
causal series (C6) and the calendar-day usability table. Operating days (2.1, C5) are built here."""
import hashlib
import json
import os
import pickle
import sys

import numpy as np
import pandas as pd

from . import config as C

sys.path.insert(0, os.path.join(C.ROOT, "experiments"))
CACHE_VERSION = 3


class HeldoutError(RuntimeError):
    pass


def heldout_unlocked():
    """Post-G2 unlock: the separate flag must be set AND .lab/gates.json must record G2 approved."""
    if os.environ.get(C.HELDOUT_UNLOCK_ENV) != "1":
        return False
    try:
        g = json.load(open(os.path.join(C.ROOT, ".lab/gates.json")))
        return g.get("G2", {}).get("status") == "approved"
    except Exception:
        return False


def assert_dev(ts, where=""):
    """Raise HeldoutError if any timestamp (after the clock fix) is >= 2024-09-01 00:00 local, unless unlocked post-G2."""
    ts = pd.DatetimeIndex(np.atleast_1d(pd.to_datetime(ts)))
    if len(ts) and (ts >= C.HELDOUT).any() and not heldout_unlocked():
        raise HeldoutError(f"held-out timestamp read {where}: {ts[ts >= C.HELDOUT][0]}")
    return True


def assert_before(ts, limit, where=""):
    ts = pd.DatetimeIndex(np.atleast_1d(pd.to_datetime(ts)))
    if len(ts) and (ts >= limit).any():
        raise AssertionError(f"timestamp >= {limit} {where}")


def file_sha256(path, chunk=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(chunk)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def code_hash():
    p = os.path.join(C.ROOT, "experiments/data_prep.py")
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


class Site:
    """One site's development arrays (kW). Index i <-> timestamp t0 + i * 5 min."""

    def __init__(self, code, d, allow_heldout=False):
        self.code = code
        self.t0 = d["t0"]
        self.n = len(d["load"])
        self.ts = pd.date_range(self.t0, periods=self.n, freq="5min")
        self.allow_heldout = bool(allow_heldout) and heldout_unlocked()   # held-out Site: mgs/heldout.py only, post-G2
        assert_dev(self.ts[-1:], f"site {code}")
        assert self.ts[-1] < C.HELDOUT or self.allow_heldout
        self.load = d["load"]; self.pv = d["pv"]                      # truth
        self.load_c = d["load_c"]; self.pv_c = d["pv_c"]              # causal (policy/forecaster inputs only)
        self.outage = d["outage"]
        self.usable_days = d["usable_days"]                           # set of calendar-day Timestamps
        self.x = self.load - self.pv
        self.x_c = self.load_c - self.pv_c

    def idx(self, t):
        return int((pd.Timestamp(t) - self.t0) / pd.Timedelta("5min"))

    # ---------------------------------------------------------------- operating days (2.1, C5)
    def operating_days(self, start=None, end=None):
        """Usable operating days [D 12:00, D+1 12:00) with ds >= start and de <= end. Both calendar days usable (C5);
        truth gaps inside the day linearly interpolated (count returned). Returns list of dicts."""
        out = []
        for D in sorted(self.usable_days):
            if D + pd.Timedelta("1D") not in self.usable_days:
                continue
            ds = D + pd.Timedelta(hours=C.DAY_START_H); de = ds + pd.Timedelta("1D")
            if start is not None and ds < start:
                continue
            if end is not None and de > end:
                continue
            assert_dev([de - pd.Timedelta("5min")], "operating day")
            i0 = self.idx(ds)
            if i0 < 0 or i0 + C.P > self.n:
                continue
            out.append(dict(ds=ds, de=de, i0=i0))
        return out

    def day_truth(self, i0):
        """Truth load, pv, x for the day starting at index i0, residual NaN interpolated within the day (C5)."""
        L = self.load[i0:i0 + C.P].copy(); V = self.pv[i0:i0 + C.P].copy()
        nf = 0
        for a in (L, V):
            m = np.isnan(a)
            if m.any():
                nf += int(m.sum())
                if (~m).sum() == 0:
                    raise ValueError("empty truth day")
                a[m] = np.interp(np.flatnonzero(m), np.flatnonzero(~m), a[~m])
        return L, V, nf


def runs_of(days):
    """Maximal runs of consecutive operating days."""
    runs, cur = [], []
    for d in days:
        if cur and d["ds"] - cur[-1]["ds"] != pd.Timedelta("1D"):
            runs.append(cur); cur = []
        cur.append(d)
    if cur:
        runs.append(cur)
    return runs


def calibration_days(site):
    return site.operating_days(end=C.CAL_END)


def evaluation_days(site):
    return site.operating_days(start=C.EVAL_START, end=C.EVAL_LAST_DE)


# ---------------------------------------------------------------- build / load
def _cache_path():
    return os.path.join(C.CACHE, f"sites_v{CACHE_VERSION}.pkl")


def build_cache(src=C.SRC, repro_dir=None):
    """Run the frozen pipeline once (about 3-5 min, about 2-3 GB RSS), write the cache and reproduce the pilot tables
    (censoring.csv, clock.csv, reconstruction_error.csv) into repro_dir for V8/V9 without touching results/pilot."""
    import data_prep as dp
    sha = file_sha256(src)
    assert sha == C.SRC_SHA256, "data file hash differs from PROTOCOL section 3"
    frames, tables, info = dp.prepare(src, causal=True)
    os.makedirs(C.CACHE, exist_ok=True)
    out = dict(meta=dict(src_sha256=sha, data_prep_sha256=code_hash(), version=CACHE_VERSION), sites={})
    extra = {}
    for s, g in frames.items():
        assert (g.index < C.HELDOUT).all()
        t = tables[s]
        out["sites"][s] = dict(
            t0=g.index[0], load=(g["load_imp_W"].to_numpy(float) / 1000), pv=(g["pv_avail_W"].to_numpy(float) / 1000),
            load_c=(g["load_causal_W"].to_numpy(float) / 1000), pv_c=(g["pv_causal_W"].to_numpy(float) / 1000),
            outage=g["outage"].to_numpy(bool), usable_days=set(t.index[t["usable"].to_numpy(bool)]))
        # V8/V9 extras: raw load and pv (W) for the censoring and clock checks
        extra[s] = dict(t0=g.index[0], load_W=g["load_W"].to_numpy(np.float32), pv_W=g["pv_W"].to_numpy(np.float32),
                        load_imp_W=g["load_imp_W"].to_numpy(np.float32), outage=g["outage"].to_numpy(bool),
                        curtail_flag=g["curtail_flag"].to_numpy(bool), pv_avail_W=g["pv_avail_W"].to_numpy(np.float32),
                        soc=g["soc"].to_numpy(np.float32), observed=g["observed"].to_numpy(bool),
                        days=t.copy(), info=info[s])
    pickle.dump(out, open(_cache_path(), "wb"), protocol=4)
    pickle.dump(extra, open(os.path.join(C.CACHE, f"extra_v{CACHE_VERSION}.pkl"), "wb"), protocol=4)
    if repro_dir:
        os.makedirs(repro_dir, exist_ok=True)
        real_prepare, real_out = dp.prepare, dp.OUT
        try:
            dp.prepare = lambda _src: (frames, tables, info)
            dp.OUT = repro_dir
            import contextlib, io
            with contextlib.redirect_stdout(io.StringIO()):
                dp.main(src)
        finally:
            dp.prepare, dp.OUT = real_prepare, real_out
    return out


_SITES = None


def load_sites(codes=None):
    global _SITES
    if _SITES is None:
        p = _cache_path()
        if not os.path.exists(p):
            build_cache(repro_dir=os.path.join(C.CACHE, "pilot_repro"))
        d = pickle.load(open(p, "rb"))
        assert d["meta"]["src_sha256"] == C.SRC_SHA256
        if d["meta"]["data_prep_sha256"] != code_hash():
            build_cache(repro_dir=os.path.join(C.CACHE, "pilot_repro"))
            d = pickle.load(open(p, "rb"))
        _SITES = {s: Site(s, v) for s, v in d["sites"].items()}
    codes = codes or list(_SITES)
    return {s: _SITES[s] for s in codes}


def load_extra():
    p = os.path.join(C.CACHE, f"extra_v{CACHE_VERSION}.pkl")
    if not os.path.exists(p):
        load_sites()
    return pickle.load(open(p, "rb"))
