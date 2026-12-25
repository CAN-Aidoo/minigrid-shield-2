# SPDX-License-Identifier: MIT
"""Calibration artefacts (PROTOCOL 4.4, "everything fitted, on calibration days only"). Per site: N_L, N_net (C1, 99.9th
percentiles of 5-min truth load and net load on usable calibration operating days), N_max (maximum x), r_up (largest 5-min
rise of x within a calibration operating day), forecaster, sigma table, calibration scores (sigma-scaled and constant), the
constant-eps and split-conformal levels per alpha. Per design: kappa_low (C3 rule). Every artefact stores the maximum target
timestamp it was fitted on (V4, C6). Cached in config.CACHE (gitignored); rebuilt if missing."""
import os
import pickle

import numpy as np
import pandas as pd

from . import config as C
from .conformal import DayVintages, fixed_level, sigma_table
from .data import assert_before, calibration_days, load_sites
from .forecast import SiteForecaster

ART_VERSION = 3


def longest_run(mask):
    best = cur = 0
    for v in mask:
        cur = cur + 1 if v else 0
        best = best if best > cur else cur
    return best


def sizing(site):
    days = calibration_days(site)
    Ls, Xs = [], []
    for d in days:
        L, V, _ = site.day_truth(d["i0"])
        Ls.append(L); Xs.append(L - V)
    L = np.concatenate(Ls); X = np.vstack(Xs)
    x = X.ravel()
    last_de = max(d["de"] for d in days)
    assert last_de <= C.CAL_END
    return dict(N_L=float(np.quantile(L, C.Q_SIZE)), N_net=float(np.quantile(x, C.Q_SIZE)), N_max=float(x.max()),
                r_up=float(np.diff(X, axis=1).max()), n_cal_days=len(days),
                max_target_ts=str(last_de - pd.Timedelta("5min"))), X


def kappa_low(Xs, sizes, codes=C.PRIMARY):
    """C3 rule: the largest kappa in the ladder such that at every primary site the median calibration day has a run of
    >= 19 consecutive steps with x > kappa N_net; default 0.3."""
    table = {}
    for k in C.KAPPA_LOW_LADDER:
        med = {s: float(np.median([longest_run(row > k * sizes[s]["N_net"]) for row in Xs[s]])) for s in codes}
        table[k] = med
        if all(v >= C.RUN_MIN for v in med.values()):
            return k, True, table
    return C.KAPPA_LOW_DEFAULT, False, table


def site_artefacts(site, size):
    fc = SiteForecaster(site).fit()
    sigT, nfloor = sigma_table(fc, size["N_net"])
    days = calibration_days(site)
    Ss, Sc = [], []
    for d in days:
        L, V, _ = site.day_truth(d["i0"])
        x = L - V
        Ss.append(DayVintages(fc, sigT, d["i0"]).score(x))
        Sc.append(DayVintages(fc, sigT, d["i0"], constant_sigma=True).score(x))
    levels = {a: dict(const=fixed_level(Sc, a), split=fixed_level(Ss, a)) for a in C.ALPHAS}
    assert_before([fc.max_target_ts], C.CAL_END, "forecaster")
    return dict(fc=fc, sigT=sigT, sigma_floor_cells=nfloor, cal_S_sigma=np.array(Ss), cal_S_const=np.array(Sc),
                cal_days=[d["ds"] for d in days], levels=levels, size=size,
                max_target_ts=dict(forecaster=str(fc.max_target_ts), sigma=str(fc.max_target_ts),
                                   levels=str(max(d["de"] for d in days) - pd.Timedelta("5min")),
                                   sizing=size["max_target_ts"]))


_ART = None


def artefacts(codes=None, rebuild=False):
    """{site: artefact dict} plus '_design' (kappa_low). Fits the requested sites (primary always, for kappa_low)."""
    global _ART
    path = os.path.join(C.CACHE, f"artefacts_v{ART_VERSION}.pkl")
    if _ART is None and os.path.exists(path) and not rebuild:
        _ART = pickle.load(open(path, "rb"))
    _ART = _ART or {}
    codes = list(dict.fromkeys(C.PRIMARY + (codes or [])))
    need = [s for s in codes if s not in _ART]
    if need or "_design" not in _ART:
        S = load_sites()
        Xs = {}
        for s in sorted(set(need) | set(C.PRIMARY)):
            size, X = sizing(S[s])
            Xs[s] = X
            if s in need:
                _ART[s] = site_artefacts(S[s], size)
        if "_design" not in _ART:
            kl, ok, table = kappa_low({s: Xs[s] for s in C.PRIMARY}, {s: _ART[s]["size"] for s in C.PRIMARY})
            _ART["_design"] = dict(kappa_low=kl, qualified=ok, table=table, max_target_ts=str(C.CAL_END - pd.Timedelta("5min")))
        os.makedirs(C.CACHE, exist_ok=True)
        pickle.dump(_ART, open(path, "wb"), protocol=4)
    return _ART


def kappas():
    kl = artefacts()["_design"]["kappa_low"]
    ks = list(C.KAPPA_FIXED)
    if kl not in ks:
        ks.append(kl)
    return ks
