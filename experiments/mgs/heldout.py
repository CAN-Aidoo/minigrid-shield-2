# SPDX-License-Identifier: MIT
"""Held-out loader (P4b, after G2; PROTOCOL section 3 splits, C6, 5.7; G2 decision D1; deviation 2026-12-31).

C6 (verbatim): "The held-out truth is built after G2 by the same pipeline with the held-out filter lifted (separate unlock
flag)." This module adds no data processing of its own:
  - build_cache() runs the frozen `data_prep.prepare(src, causal=True)` unchanged. The only thing lifted is the held-out cutoff
    `data_prep.HELDOUT`: the parquet read filter is raised to a far bound, and once the rows are read the grid end is set to the
    midnight after the last row (the frozen pipeline needs a grid that ends at a midnight). The constant is restored afterwards.
    The cache is written to heldout/ with the source hash, the data_prep.py hash and the grid end.
  - forecaster(): the FROZEN final forecaster of the site (fitted on calibration rows only, fit.py) issues the held-out vintages
    from the held-out causal series. Nothing is refitted; sigma, levels, sizing, r_up, N_max, c and kappa_low are the stored ones.
Every entry point calls heldout_unlocked() (gates.json G2 approved AND the separate env flag); nothing here runs without both.
The evaluation-stage code path never imports this module."""
import copy
import os
import pickle

import numpy as np
import pandas as pd

from . import config as C
from .data import CACHE_VERSION, HeldoutError, Site, code_hash, file_sha256, heldout_unlocked

HELDOUT_DIR = os.path.join(C.ROOT, "heldout")
FIRST_DS = C.HELDOUT + pd.Timedelta(hours=C.DAY_START_H)   # section 3: scored from 2024-09-01 12:00; 00:00-12:00 warm-up only
_READ_BOUND = pd.Timestamp("2100-01-01")                    # lifted read filter (any bound after the end of the file)


def _require_unlock(where):
    if not heldout_unlocked():
        raise HeldoutError(f"{where}: held-out stage locked (G2 approved in .lab/gates.json AND {C.HELDOUT_UNLOCK_ENV}=1 needed)")


def cache_path():
    return os.path.join(HELDOUT_DIR, f"sites_heldout_v{CACHE_VERSION}.pkl")


def build_cache(src=C.SRC, path=None):
    """The frozen pipeline over all rows (filter lifted). Same per-site layout as data.build_cache (no V8/V9 extras)."""
    _require_unlock("build_cache")
    import data_prep as dp
    sha = file_sha256(src)
    assert sha == C.SRC_SHA256, "data file hash differs from PROTOCOL section 3"
    real_load, real_cut = dp.load_dev, dp.HELDOUT
    end = {}

    def load_lifted(s):
        dp.HELDOUT = _READ_BOUND
        df, pv = real_load(s)
        last = df["timestamp_local"].max()
        end["grid_end"] = (last + pd.Timedelta("1D")).floor("D")
        end["last_row"] = last
        dp.HELDOUT = end["grid_end"]                         # grid end for to_grid / causal_series / the leak asserts
        return df, pv

    try:
        dp.load_dev = load_lifted
        frames, tables, info = dp.prepare(src, causal=True)
    finally:
        dp.load_dev, dp.HELDOUT = real_load, real_cut
    out = dict(meta=dict(src_sha256=sha, data_prep_sha256=code_hash(), version=CACHE_VERSION, stage="heldout",
                         grid_end=str(end["grid_end"]), last_row=str(end["last_row"]),
                         built_utc=pd.Timestamp.now(tz="UTC").isoformat()), sites={})
    for s, g in frames.items():
        t = tables[s]
        out["sites"][s] = dict(
            t0=g.index[0], load=(g["load_imp_W"].to_numpy(float) / 1000), pv=(g["pv_avail_W"].to_numpy(float) / 1000),
            load_c=(g["load_causal_W"].to_numpy(float) / 1000), pv_c=(g["pv_causal_W"].to_numpy(float) / 1000),
            outage=g["outage"].to_numpy(bool), usable_days=set(t.index[t["usable"].to_numpy(bool)]))
    path = path or cache_path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    pickle.dump(out, open(tmp, "wb"), protocol=4)
    os.replace(tmp, path)
    return out


_HO = None


def load_sites(codes=None):
    """Held-out Site objects (full series, same grid start as the development cache)."""
    global _HO
    _require_unlock("load_sites")
    if _HO is None:
        p = cache_path()
        if not os.path.exists(p):
            build_cache()
        d = pickle.load(open(p, "rb"))
        assert d["meta"]["src_sha256"] == C.SRC_SHA256 and d["meta"]["stage"] == "heldout"
        assert d["meta"]["data_prep_sha256"] == code_hash(), "held-out cache built by another data_prep.py"
        _HO = {s: Site(s, v, allow_heldout=True) for s, v in d["sites"].items()}
    codes = codes or list(_HO)
    return {s: _HO[s] for s in codes}


def days(site):
    """Held-out operating days: ds >= 2024-09-01 12:00 (the straddling day starting 2024-08-31 12:00 is never used)."""
    _require_unlock("days")
    assert getattr(site, "allow_heldout", False), "held-out days requested from a development Site"
    return site.operating_days(start=FIRST_DS)


def forecaster(fc, site):
    """Copy of the frozen forecaster bound to the held-out Site: development vintages kept as stored, every issue at or after
    2024-09-01 00:00 predicted by the frozen final model (no refit)."""
    _require_unlock("forecaster")
    dev = fc.site
    assert site.code == fc.code and site.t0 == dev.t0, "held-out grid does not extend the development grid"
    from .forecast import features, issue_indices
    h = copy.copy(fc)
    h.site = site
    h.issues = issue_indices(site)
    h.vint = dict(fc.vint)
    new = h.issues[site.ts[h.issues] >= C.HELDOUT]
    if len(new):
        X, _ = features(site, new)
        P = fc.final.predict(X).reshape(len(new), C.HORIZON)
        for j, i in enumerate(new):
            h.vint[int(i)] = P[j]
    return h


def stage_inputs(code, ar):
    """(held-out Site, artefact dict with the held-out-bound forecaster) for one site; all other artefacts as stored."""
    site = load_sites([code])[code]
    a = dict(ar)
    a["fc"] = forecaster(ar["fc"], site)
    return site, a


def boundary_check(code, dev_site):
    """Diagnostic for the manifest: max |difference| of the causal (policy/forecaster input) series between the development
    cache and the held-out build on the development range. The causal series is past-only, so 0 is expected; the truth series
    may differ near 2024-08-31 because its windows are two-sided (C6, disclosed)."""
    ho = load_sites([code])[code]
    n = dev_site.n
    out = {}
    for k, a, b in (("x_c", dev_site.x_c, ho.x_c[:n]), ("x_truth", dev_site.x, ho.x[:n])):
        both = np.isfinite(a) & np.isfinite(b)
        out[k] = dict(max_abs_diff=float(np.max(np.abs(a[both] - b[both]))) if both.any() else 0.0,
                      nan_pattern_diff=int((np.isfinite(a) != np.isfinite(b)).sum()))
    return out
