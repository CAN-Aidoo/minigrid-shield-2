# SPDX-License-Identifier: MIT
"""Telemetry-only gradient-boosted net-load forecaster (PROTOCOL 4.4). Per site, one direct HistGradientBoostingRegressor over
all leads (squared error, max_iter 300, learning_rate 0.05, max_leaf_nodes 31, no early stopping, random_state 0).
Vintages are issued at 00:00, 06:00, 12:00, 18:00 local with 288 leads (24 h); lead l targets the 5-min bin starting at
issue + 5 l min. Features (all read from the CAUSAL series at bins < issue): lead (min), target hour of day, target day of
week, causal net load of the last bin, causal mean of the last 1 h and 24 h, causal x at target - 24 h and target - 7 d
(missing allowed). Target: truth x of the target bin.
Calibration: issues < 2024-06-01 12:00 and targets < 2024-06-01 12:00, 5 contiguous blocks of issue times; the fold-k model
is trained on rows whose issue is not in block k and whose target is outside block k's span [first issue, last issue + 24 h)
(purged). Out-of-fold vintages serve every calibration-day quantity; the model refit on all calibration rows issues every later
vintage. No refit after 2024-06-01 12:00."""
import warnings

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

from . import config as C
from .data import assert_before

FEATURES = ["lead_min", "target_hour", "target_dow", "x_last", "x_mean_1h", "x_mean_24h", "x_lag_24h", "x_lag_7d"]


def issue_indices(site):
    """Grid indices of every issue time (00/06/12/18 h) with at least 24 h of history and issue < HELDOUT."""
    ts = site.ts
    m = (ts.minute == 0) & np.isin(ts.hour, C.ISSUE_HOURS)
    idx = np.flatnonzero(m)
    return idx[idx >= 288]


def _calendar(site, extra=C.HORIZON):
    ts = pd.date_range(site.t0, periods=site.n + extra, freq="5min")
    return ts.hour.to_numpy(), ts.dayofweek.to_numpy()


def features(site, issues, xc=None):
    """Feature matrix (len(issues) * 288, 8) and target index array. xc: causal net load (default site.x_c); passing a
    modified copy is how V14 tests causality."""
    xc = site.x_c if xc is None else xc
    hod, dow = _calendar(site)
    n_i = len(issues)
    lead = np.arange(C.HORIZON)
    tgt = issues[:, None] + lead[None, :]
    X = np.empty((n_i, C.HORIZON, len(FEATURES)))
    X[:, :, 0] = 5.0 * lead[None, :]
    X[:, :, 1] = hod[tgt]
    X[:, :, 2] = dow[tgt]
    with np.errstate(invalid="ignore"), warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        last = np.array([xc[i - 1] for i in issues])
        m1 = np.array([np.nanmean(xc[i - 12:i]) if np.isfinite(xc[i - 12:i]).any() else np.nan for i in issues])
        m24 = np.array([np.nanmean(xc[i - 288:i]) if np.isfinite(xc[i - 288:i]).any() else np.nan for i in issues])
    X[:, :, 3] = last[:, None]
    X[:, :, 4] = m1[:, None]
    X[:, :, 5] = m24[:, None]
    l24 = tgt - 288
    l7 = tgt - 2016
    X[:, :, 6] = np.where(l24 >= 0, xc[np.clip(l24, 0, None)], np.nan)
    X[:, :, 7] = np.where(l7 >= 0, xc[np.clip(l7, 0, None)], np.nan)
    # causality guard: every causal index read is < its issue index
    assert (l24 < issues[:, None]).all() and (l7 < issues[:, None]).all()
    return X.reshape(-1, len(FEATURES)), tgt.reshape(-1)


def _target(site, tgt):
    y = np.full(len(tgt), np.nan)
    ok = tgt < site.n
    y[ok] = site.x[tgt[ok]]
    return y


class SiteForecaster:
    """Fitted forecaster of one site: fold models, final model, vintages (issue index -> 288 forecasts)."""

    def __init__(self, site):
        self.site = site
        self.code = site.code
        self.issues = issue_indices(site)
        ts = site.ts
        self.cal_issues = self.issues[ts[self.issues] < C.CAL_END]
        self.fold_meta = []
        self.max_target_ts = None

    def fit(self):
        s = self.site
        ts = s.ts
        iss = self.cal_issues
        X, tgt = features(s, iss)
        y = _target(s, tgt)
        tts = pd.DatetimeIndex(s.t0 + pd.to_timedelta(5 * tgt, unit="min"))
        row_issue = np.repeat(iss, C.HORIZON)
        keep = np.isfinite(y) & (tts < C.CAL_END)
        blocks = np.array_split(np.arange(len(iss)), C.N_FOLDS)
        fold_of_issue = np.empty(len(iss), int)
        for k, b in enumerate(blocks):
            fold_of_issue[b] = k
        self.fold_of = dict(zip(iss.tolist(), fold_of_issue.tolist()))
        row_fold = np.repeat(fold_of_issue, C.HORIZON)
        oof = np.full(len(y), np.nan)
        self.models = []
        for k, b in enumerate(blocks):
            lo = ts[iss[b[0]]]; hi = ts[iss[b[-1]]] + pd.Timedelta(hours=24)
            in_span = (tts >= lo) & (tts < hi)
            tr = keep & (row_fold != k) & ~in_span
            m = HistGradientBoostingRegressor(**C.GB_PARAMS).fit(X[tr], y[tr])
            self.models.append(m)
            te = row_fold == k
            oof[te] = m.predict(X[te])
            self.fold_meta.append(dict(fold=k, span=(str(lo), str(hi)), n_train=int(tr.sum()),
                                       train_rows_of_own_fold=int((row_fold[tr] == k).sum()),
                                       train_target_in_span=int(in_span[tr].sum()),
                                       max_train_target=str(tts[tr].max())))
        self.final = HistGradientBoostingRegressor(**C.GB_PARAMS).fit(X[keep], y[keep])
        self.max_target_ts = tts[keep].max()
        assert_before([self.max_target_ts], C.CAL_END, "forecaster fit")
        self.n_train = int(keep.sum())
        # OOF vintages for calibration issues
        self.vint = {}
        O = oof.reshape(len(iss), C.HORIZON)
        for j, i in enumerate(iss):
            self.vint[int(i)] = O[j]
        self.oof_rows = dict(err=(y - oof)[keep], tgt=tgt[keep], lead=(np.tile(np.arange(C.HORIZON), len(iss)))[keep])
        # persistence reference (descriptive): causal x at target - 24 h
        pers = X[:, 6]
        ok = keep & np.isfinite(pers)
        self.skill = dict(mae_gb=float(np.nanmean(np.abs((y - oof)[ok]))), mae_pers=float(np.nanmean(np.abs((y - pers)[ok]))))
        self.skill["skill"] = 1 - self.skill["mae_gb"] / self.skill["mae_pers"]
        # final-model vintages for every later issue (< HELDOUT by construction of the grid)
        later = self.issues[ts[self.issues] >= C.CAL_END]
        if len(later):
            XL, _ = features(s, later)
            PL = self.final.predict(XL).reshape(len(later), C.HORIZON)
            for j, i in enumerate(later):
                self.vint[int(i)] = PL[j]
        return self

    def vintage(self, i):
        """Forecast array (288) of the vintage issued at grid index i; KeyError if none (vintage failure, F2)."""
        v = self.vint[int(i)]
        if len(v) != C.HORIZON or not np.isfinite(v).all():
            raise KeyError(f"vintage {i} incomplete")
        return v

    def predict_issue(self, i, xc=None, model=None):
        """Re-predict one vintage from (possibly modified) causal data, with the model that issued it."""
        X, _ = features(self.site, np.array([i]), xc=xc)
        if model is None:
            ts = self.site.ts[i]
            model = self.models[self.fold_of[int(i)]] if ts < C.CAL_END else self.final
        return model.predict(X)
