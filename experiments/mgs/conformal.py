# SPDX-License-Identifier: MIT
"""Bounds and levels (PROTOCOL 2.1, 4.3, 4.4).
sigma^v_h: per site, mean |out-of-fold error| by target hour of day (24) x lead bucket (0-6, 6-12, 12-18, 18-24 h), floored at
0.02 N_net. Window-level score of day delta: S = max over live vintages v (issued at ds, ds+6h, ds+12h, ds+18h) and
h in [max(tau_v, ds), de) of (x_h - nhat^v_h) / sigma^v_h (sigma = 1 kW for the constant-eps bound). Levels:
  const: the ceil((n+1)(1-alpha))-th smallest calibration score with sigma = 1 kW;  split: the same on sigma-scaled scores;
  ACI:   q = Qtilde(1 - alpha_d), Qtilde = empirical quantile ('higher', as theory/check_p1p2.py) of all past scores
         (calibration out-of-fold scores, then every day already run); +inf if 1 - alpha_d > 1 (R5: F all day), -inf if
         1 - alpha_d < 0 (R7: err = 1 booked, shield uses q_used = 0); alpha_{d+1} = alpha_d + gamma (alpha - err_d)."""
import math

import numpy as np
import pandas as pd

from . import config as C

STEPS_PER_ISSUE = 72        # 6 h


def lead_bucket(lead_steps):
    return np.minimum(np.asarray(lead_steps) // 72, 3)


def sigma_table(fc, N_net):
    """24 x 4 table and the count of cells where the floor binds."""
    site = fc.site
    hod = site.ts.hour.to_numpy()
    r = fc.oof_rows
    h = hod[r["tgt"]]
    b = lead_bucket(r["lead"])
    T = np.full((24, 4), np.nan)
    for i in range(24):
        for j in range(4):
            m = (h == i) & (b == j)
            if m.any():
                T[i, j] = float(np.mean(np.abs(r["err"][m])))
    floor = C.SIGMA_FLOOR_FRAC * N_net
    nfl = int(np.sum(~np.isfinite(T) | (T < floor)))
    T = np.where(np.isfinite(T) & (T >= floor), T, floor)
    return T, nfl


class DayVintages:
    """The four vintages live on one operating day (fixed-end window). Arrays over the day's steps [0, 288):
    nh[k] and sg[k] are vintage k's forecast and sigma on steps [72 k, 288) (NaN before its issue)."""

    def __init__(self, fc, sig_T, i0, issue_offsets=(0, 72, 144, 216), missing=(), constant_sigma=False):
        site = fc.site
        hod = site.ts.hour.to_numpy()
        self.i0 = i0
        self.taus = []
        self.nh = np.full((4, C.P), np.nan)
        self.sg = np.full((4, C.P), np.nan)
        for k, off in enumerate(issue_offsets):
            if k in missing:
                continue
            i_iss = i0 + 72 * k                      # issue index (frozen schedule: ds + 6 h k)
            f = fc.vintage(i_iss)                    # F2: KeyError if missing/incomplete
            start = max(off, 72 * k)                 # first step the vintage is usable (latency injected via off)
            lead = np.arange(C.P) - 72 * k           # lead of day step j for this vintage
            j = np.arange(start, C.P)
            assert (lead[j] >= 0).all() and (lead[j] < C.HORIZON).all()
            self.nh[k, j] = f[lead[j]]
            if constant_sigma:
                self.sg[k, j] = 1.0
            else:
                self.sg[k, j] = sig_T[hod[i0 + j], lead_bucket(lead[j])]
            self.taus.append((k, i_iss, start))

    def score(self, x):
        z = (x[None, :] - self.nh) / self.sg
        return float(np.nanmax(z))

    def bound(self, q):
        """Per-vintage bound u^v = nhat + q sigma (NaN where not live)."""
        return self.nh + q * self.sg

    def eff_versions(self, q):
        """Intersection rule: u^eff at step t = min over vintages usable at or before t. Returns list of
        (t_start, u_eff over [t_start, 288)) for every change point, plus the first usable step (F3: F before it)."""
        U = self.bound(q)
        starts = sorted(set(st for (_, _, st) in self.taus))
        out = []
        for st in starts:
            live = [k for (k, _, s0) in self.taus if s0 <= st]
            ue = np.nanmin(U[live][:, st:], axis=0) if live else None
            out.append((st, ue))
        return out


def conformal_index(n, alpha):
    return math.ceil((n + 1) * (1 - alpha))


def fixed_level(scores, alpha):
    s = np.sort(np.asarray(scores, float))
    k = conformal_index(len(s), alpha)
    return float(s[k - 1]) if k <= len(s) else float("inf")


class ACI:
    """One ACI state per site and alpha (shared by every kappa, d and policy)."""

    def __init__(self, alpha, gamma, cal_scores, alpha1=None):
        self.alpha = alpha
        self.gamma = gamma
        self.a = alpha if alpha1 is None else alpha1
        self.past = list(map(float, cal_scores))
        self.hist = []

    def level(self):
        beta = 1 - self.a
        if beta > 1:
            return float("inf"), "R5"
        if beta < 0:
            return float("-inf"), "R7"
        return float(np.quantile(self.past, beta, method="higher")), "normal"

    def update(self, S):
        q, mode = self.level()
        err = 1 if mode == "R7" else (0 if mode == "R5" else int(S > q))
        self.hist.append(dict(alpha_d=self.a, q=q, mode=mode, S=S, err=err))
        self.past.append(float(S))
        self.a = self.a + self.gamma * (self.alpha - err)
        return err


def q_used(q, mode):
    return 0.0 if mode == "R7" else q
