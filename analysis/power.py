"""POWER: sample-size, precision and decision-rule arithmetic for PROTOCOL.md sections 4-5 (minigrid-shield-2).

Run from the repository root:  python3 -I analysis/power.py
numpy + scipy only. Deterministic (all Monte Carlo seeds fixed below). Prints every number used in analysis/POWER.md.

Data use (boundary): reads only
  results/datacheck/site_summary.csv   -> first/last DATE per site (to COUNT held-out calendar days; no held-out value is read)
  results/pilot/data_prep.md tables    -> development-only usable-day counts (via results/pilot/site_ranking.csv)
  results/pilot/peak_net_load.csv      -> development-only peak net load (scale for L/day conversion)
  results/pilot/sac_timing.md          -> compute-cost table (wall hours)
  predecessor files (BORROWED variance assumptions, labelled as such):
    /home/claude/minigrid-shield/analysis/design_calibration.json   (LF daily fuel mean/SD, paired shield-contrast SD)
    /home/claude/minigrid-shield/analysis/out/q5_p3.csv             (day SD of paired shield contrasts, LF mean)
No statistic of any held-out (>= 2024-09-01) value is computed. Nothing here is a result.
"""
import csv
import datetime as dt
import json
import os
import re
import sys

import numpy as np
from scipy import stats

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRED = "/home/claude/minigrid-shield"
HELDOUT_START = dt.date(2024, 9, 1)
DEV_START = dt.date(2023, 8, 29)
PRIMARY = ["S06", "S08", "S12", "S15"]
SECONDARY = ["S09", "S10", "S07", "S13", "S11"]
ALPHAS = [0.05, 0.10]
CONF = 0.95
SEED = 20261224


def hdr(s):
    print("\n" + "=" * 100 + "\n" + s + "\n" + "=" * 100)


# ----------------------------------------------------------------------------------------------------------------------
# Clopper-Pearson one-sided bounds (k may be non-integer for the effective-n version)
# ----------------------------------------------------------------------------------------------------------------------
def cp_upper(k, n, conf=CONF):
    if k >= n:
        return 1.0
    return float(stats.beta.ppf(conf, k + 1, n - k))


def cp_lower(k, n, conf=CONF):
    if k <= 0:
        return 0.0
    return float(stats.beta.ppf(1 - conf, k, n - k + 1))


def decide(k, n, a, conf=CONF):
    if cp_upper(k, n, conf) <= a:
        return "support"
    if cp_lower(k, n, conf) > a:
        return "refute"
    return "inconclusive"


def k_support_max(n, a):
    """largest k with CP upper <= a (or -1). CP upper is increasing in k."""
    ks = np.arange(0, n)
    ok = np.nonzero(stats.beta.ppf(CONF, ks + 1, n - ks) <= a)[0]
    return int(ok[-1]) if len(ok) else -1


def k_refute_min(n, a):
    """smallest k with CP lower > a (or None). CP lower is increasing in k."""
    ks = np.arange(1, n + 1)
    ok = np.nonzero(stats.beta.ppf(1 - CONF, ks, n - ks + 1) > a)[0]
    return int(ks[ok[0]]) if len(ok) else None


def oc(n, p, a):
    """exact operating characteristic of the 3-way rule with K ~ Bin(n, p): P(support), P(inconclusive), P(refute)."""
    ks, kr = k_support_max(n, a), k_refute_min(n, a)
    ps = stats.binom.cdf(ks, n, p) if ks >= 0 else 0.0
    pr = stats.binom.sf(kr - 1, n, p) if kr is not None else 0.0
    return ps, max(0.0, 1 - ps - pr), pr


def oc_eff(n, p, a, deff):
    """effective-n approximation: K_eff = K/deff ~ Bin(n/deff, p) treated via the CP rule on (k/deff, n/deff)."""
    ne = n / deff
    k = np.arange(0, n + 1)
    ke = k / deff
    up = np.where(ke < ne, stats.beta.ppf(CONF, ke + 1, np.maximum(ne - ke, 1e-12)), 1.0)
    lo = np.where(ke > 0, stats.beta.ppf(1 - CONF, np.maximum(ke, 1e-12), ne - ke + 1), 0.0)
    oks = np.nonzero(up <= a)[0]
    okr = np.nonzero(lo > a)[0]
    return (int(oks[-1]) if len(oks) else -1), (int(okr[0]) if len(okr) else None)


def n_min_support(k, a, nmax=5000):
    for n in range(k + 1, nmax):
        if cp_upper(k, n) <= a:
            return n
    return None


def n_power(p, a, target=0.8, which="refute", nmax=3000, stable=25):
    """smallest n such that P(which) >= target for n and the next `stable` n (discreteness sawtooth)."""
    run = 0
    for n in range(5, nmax):
        s, i, r = oc(n, p, a)
        v = r if which == "refute" else s
        run = run + 1 if v >= target else 0
        if run == stable:
            return n - stable + 1
    return None


# ----------------------------------------------------------------------------------------------------------------------
# Design effects
# ----------------------------------------------------------------------------------------------------------------------
def deff(m, rho=0.0, phi=0.0):
    """variance inflation of a mean over a block of m days with corr(i,j) = rho + (1-rho) phi^|i-j| (exact)."""
    k = np.arange(1, int(round(m)))
    serial = 2 * np.sum((1 - k / m) * phi ** k) if phi > 0 else 0.0
    return 1 + (m - 1) * rho + (1 - rho) * serial


# ----------------------------------------------------------------------------------------------------------------------
# Inputs
# ----------------------------------------------------------------------------------------------------------------------
def read_dates():
    out = {}
    with open(os.path.join(ROOT, "results/datacheck/site_summary.csv")) as f:
        for r in csv.DictReader(f):
            out[r["site"]] = (dt.date.fromisoformat(r["first"]), dt.date.fromisoformat(r["last"]))
    return out


def read_dev_usable():
    out = {}
    with open(os.path.join(ROOT, "results/pilot/site_ranking.csv")) as f:
        for r in csv.DictReader(f):
            out[r["site"]] = int(r["usable_days"])
    return out


def read_peak():
    out = {}
    with open(os.path.join(ROOT, "results/pilot/peak_net_load.csv")) as f:
        for r in csv.DictReader(f):
            out[r["site"]] = float(r["peak_net_kW"]) if r["peak_net_kW"] else None
    return out


def read_pred():
    with open(os.path.join(PRED, "analysis/design_calibration.json")) as f:
        pl = json.load(f)["planning"]
    q5 = []
    with open(os.path.join(PRED, "analysis/out/q5_p3.csv")) as f:
        for r in csv.DictReader(f):
            q5.append((r["kappa"] + " eps " + r["eps_kw"], r["d"], r["contrast"], float(r["sd_day"]),
                       float(r["LF_mean"]), float(r["sd_policy"])))
    return pl, q5


def read_sac_cost():
    txt = open(os.path.join(ROOT, "results/pilot/sac_timing.md")).read()
    rows = {}
    for line in txt.splitlines():
        m = re.match(r"\| (B\. retrain per kappa x d \(3x2\), trained unshielded, (\d+) seeds) \| (\d+) \| ([\d.]+) \| ([\d.]+) \| ([\d.]+) \| ([\d.]+) \|", line)
        if m:
            rows[int(m.group(2))] = dict(runs=int(m.group(3)), tf4_5e5=float(m.group(7)))
        m2 = re.match(r"\| 15 min, 24 h \| 0\.01 \| (\d+) \| ([\d.]+) \|", line)
        if m2:
            rows["mpc6"] = float(m2.group(2))
    return rows


# ----------------------------------------------------------------------------------------------------------------------
# 1. Held-out counts
# ----------------------------------------------------------------------------------------------------------------------
def section_counts():
    hdr("1. HELD-OUT SITE-DAYS AVAILABLE (dates only; held-out = local dates >= 2024-09-01, last date inclusive)")
    dates, usable, peak = read_dates(), read_dev_usable(), read_peak()
    dev_cal = {}
    rows = {}
    print("site  set        first       last        dev_cal_days  dev_usable  dev_usable_share  heldout_cal_days  projected_usable")
    for s in PRIMARY + SECONDARY:
        first, last = dates[s]
        dcal = (min(last, HELDOUT_START - dt.timedelta(days=1)) - first).days + 1
        hcal = max(0, (last - HELDOUT_START).days + 1)
        share = usable[s] / dcal
        rows[s] = dict(hcal=hcal, proj=hcal * share, share=share, peak=peak[s])
        dev_cal[s] = dcal
        print(f"{s}   {'primary  ' if s in PRIMARY else 'secondary'}  {first}  {last}  {dcal:12d}  {usable[s]:10d}  "
              f"{share:16.3f}  {hcal:16d}  {hcal * share:16.1f}")
    P = sum(rows[s]["hcal"] for s in PRIMARY)
    Pp = sum(rows[s]["proj"] for s in PRIMARY)
    A = sum(rows[s]["hcal"] for s in PRIMARY + SECONDARY)
    Ap = sum(rows[s]["proj"] for s in PRIMARY + SECONDARY)
    nsite_ho = sum(1 for s in PRIMARY + SECONDARY if rows[s]["hcal"] > 0)
    print(f"\nPrimary (4 sites): calendar {P}, projected usable {Pp:.1f}")
    print(f"Primary+secondary ({nsite_ho} sites with any held-out day of 9): calendar {A}, projected usable {Ap:.1f}")
    print("Per kappa cell: every kappa (and d) cell is evaluated on the SAME site-days, so n per cell = the totals above.")
    print("projected usable = held-out calendar days x development usable share (ASSUMED transfer; no held-out row read).")
    return rows, dict(P=P, Pp=Pp, A=A, Ap=Ap, nsite=nsite_ho)


# ----------------------------------------------------------------------------------------------------------------------
# 2. Q1 Clopper-Pearson
# ----------------------------------------------------------------------------------------------------------------------
def section_q1(N):
    hdr("2. Q1: THREE-WAY CLOPPER-PEARSON RULE (one-sided 95%; support if upper <= alpha, refute if lower > alpha)")
    for a in ALPHAS:
        print(f"\n-- alpha = {a} --")
        print("(a) smallest n at which k failures still allow SUPPORT:")
        print("    " + ", ".join(f"k={k}: n={n_min_support(k, a)}" for k in [0, 1, 2, 3, 5, 10]))
        print("(b) smallest n (stable over 25 consecutive n) with P(refute) >= 0.8 / 0.9 at true rate 2a, 3a:")
        for mult in [2, 3]:
            print(f"    p = {mult}a = {mult * a:.2f}: n80 = {n_power(mult * a, a, 0.8)}, n90 = {n_power(mult * a, a, 0.9)}")
        print("    smallest n with P(support) >= 0.8 at p = 0, a/4, a/2 (stable 25):")
        for p in [a / 4, a / 2]:
            print(f"      p = {p:.4f}: n80 = {n_power(p, a, 0.8, 'support')}")
        print("(c) operating characteristic P(support) / P(inconclusive) / P(refute), exact binomial (independent days):")
        ns = [60, 100, 150, 200, 300, int(round(N['Pp'])), N['P'], int(round(N['Ap'])), N['A']]
        ps = [0.0, 0.003, a / 4, a / 2, a, 2 * a, 3 * a]
        print("      n   " + "".join(f"{'p=' + format(p, '.4f'):>24s}" for p in ps))
        for n in ns:
            line = f"   {n:4d}  "
            for p in ps:
                s, i, r = oc(n, p, a)
                line += f"   {s:5.3f}/{i:5.3f}/{r:5.3f}  "
            print(line)
        for n in [int(round(N['Pp'])), int(round(N['Ap']))]:
            size = oc(n, a, a)[2]
            print(f"    false refutation at the boundary p = a, n = {n}: per kappa cell {size:.4f}; across 3 kappa cells "
                  f"<= {3 * size:.4f} (union bound), {1 - (1 - size) ** 3:.4f} if cells were independent")
        print("    k thresholds:  n: k_support_max / k_refute_min")
        print("    " + "; ".join(f"{n}: {k_support_max(n, a)}/{k_refute_min(n, a)}" for n in ns))


# ----------------------------------------------------------------------------------------------------------------------
# 3. Day dependence
# ----------------------------------------------------------------------------------------------------------------------
def markov_binary(rng, R, S, m, p, phi):
    """R reps x S sites x m days, stationary P(1)=p, lag-1 corr phi (two-state Markov chain)."""
    x = np.zeros((R, S, m), dtype=bool)
    x[:, :, 0] = rng.random((R, S)) < p
    p11 = p + phi * (1 - p)
    p01 = p * (1 - phi)
    for t in range(1, m):
        u = rng.random((R, S))
        x[:, :, t] = np.where(x[:, :, t - 1], u < p11, u < p01)
    return x


def section_dependence(rows, N):
    hdr("3. DAY DEPENDENCE: DESIGN EFFECT AND EFFECTIVE n (Q1)")
    m_p = N["Pp"] / 4
    m_cal = N["P"] / 4
    print(f"per-site block length m: projected {m_p:.1f} days, calendar {m_cal:.1f} days (primary mean)")
    print("DEFF(m, rho, phi) = 1 + (m-1) rho + (1-rho) 2 sum_k (1-k/m) phi^k; rho = between-day ICC within site,")
    print("phi = lag-1 autocorrelation of the daily shortfall indicator (AR(1)-type).")
    print("\n   rho \\ phi   " + "".join(f"{phi:>8.2f}" for phi in [0, 0.1, 0.2, 0.3, 0.5]))
    for rho in [0, 0.005, 0.01, 0.02, 0.05]:
        print(f"   {rho:8.3f}    " + "".join(f"{deff(m_p, rho, phi):8.2f}" for phi in [0, 0.1, 0.2, 0.3, 0.5]))
    print("\nEffective n = n / DEFF (sites fixed -> rho = 0; serial phi only), primary projected / primary+secondary projected:")
    for phi in [0, 0.1, 0.2, 0.3, 0.5]:
        d = deff(m_p, 0, phi)
        print(f"   phi={phi:.1f}: DEFF {d:.3f}  n_eff primary {N['Pp'] / d:6.1f}  primary+secondary {N['Ap'] / d:6.1f}")
    print("\nAnswerability at the recommended planning DEFF (rho = 0, phi = 0.3), effective-n CP on (k/DEFF, n/DEFF):")
    d = deff(m_p, 0, 0.3)
    for lab, n in [("primary projected", int(round(N["Pp"]))), ("primary+secondary projected", int(round(N["Ap"])))]:
        for a in ALPHAS:
            ks, kr = oc_eff(n, 0, a, d)
            ne = n / d
            # power on the effective scale
            pw_ref = [oc(int(round(ne)), mlt * a, a)[2] for mlt in (2, 3)]
            psup = {p: oc(int(round(ne)), p, a)[0] for p in (0.003, a / 4, a / 2)}
            print(f"   {lab:28s} n={n} alpha={a}: n_eff={ne:6.1f}; support iff raw k <= {ks}; refute iff raw k >= {kr}; "
                  f"P(refute|2a)={pw_ref[0]:.3f} P(refute|3a)={pw_ref[1]:.3f} P(support|p=0.003, a/4, a/2)="
                  + "/".join(f"{v:.3f}" for v in psup.values()) + " (eff. scale)")
    # Monte Carlo: Markov-dependent days, raw vs adjusted CP size
    print("\nMonte Carlo (20,000 reps; 4 sites x 76 days, two-state Markov days with lag-1 corr phi):")
    print("   size of the rule at the boundary p = alpha, raw CP vs effective-n CP with DEFF(76, 0, 0.3)")
    rng = np.random.default_rng(SEED)
    m = 76
    n = 4 * m
    dd = deff(m, 0, 0.3)
    for a in ALPHAS:
        ks_raw, kr_raw = k_support_max(n, a), k_refute_min(n, a)
        ks_adj, kr_adj = oc_eff(n, 0, a, dd)
        for phi in [0.0, 0.3, 0.5]:
            for p in [a, a / 2, 2 * a]:
                x = markov_binary(rng, 20000, 4, m, p, phi)
                K = x.sum(axis=(1, 2))
                print(f"   alpha={a} phi={phi:.1f} p={p:.3f}: raw P(sup)={np.mean(K <= ks_raw):.4f} P(ref)={np.mean(K >= kr_raw):.4f}"
                      f" | adj P(sup)={np.mean(K <= ks_adj):.4f} P(ref)={np.mean(K >= kr_adj):.4f}")
    return d


# ----------------------------------------------------------------------------------------------------------------------
# 4. ACI parameters
# ----------------------------------------------------------------------------------------------------------------------
def aci_run(scores, n_cal, a, g, a1, reset_at=None, reset_to=0.0):
    """vectorised ACI over reps. scores: (R, T). The first n_cal scores form the initial calibration history
    (no decisions). Days t = n_cal..T-1 are run. Returns err (R, T-n_cal), q_inf flags, alpha path, alpha at reset."""
    R, T = scores.shape
    at = np.full(R, a1, dtype=float)
    errs, qinf, apath = [], [], []
    a_at_reset = None
    srt = np.full((R, T), np.inf)
    srt[:, :n_cal] = np.sort(scores[:, :n_cal], axis=1)
    col = np.arange(T)[None, :]
    rr = np.arange(R)
    for t in range(n_cal, T):
        if reset_at is not None and t == reset_at:
            a_at_reset = at.copy()
            if reset_to is not None:
                at = np.full(R, reset_to)
        beta = 1 - at
        idx = np.clip(np.ceil(beta * t).astype(int) - 1, 0, t - 1)
        q = srt[rr, idx]
        q = np.where(beta > 1, np.inf, q)
        q = np.where(beta < 0, -np.inf, q)
        e = scores[:, t] > q
        errs.append(e)
        qinf.append(np.isinf(q) & (q > 0))
        apath.append(at.copy())
        at = at + g * (a - e)
        # insert today's score into the sorted history (incremental, exact)
        new = scores[:, t][:, None]
        pos = (srt < new).sum(axis=1)[:, None]
        shifted = np.concatenate([srt[:, :1], srt[:, :-1]], axis=1)
        srt = np.where(col < pos, srt, np.where(col == pos, new, shifted))
    return np.array(errs).T, np.array(qinf).T, np.array(apath).T, a_at_reset


def section_aci(N):
    hdr("4. ACI PARAMETERS gamma AND alpha_1")
    print("Block identity (theory/P1_P2_sketch.md:105-106): sum_{d1..d2} err = n alpha + (alpha_{d1} - alpha_{d2+1})/gamma,")
    print("with alpha_t in [-gamma, 1+gamma] (Lemma 4.1). Hence, with alpha_{d1} KNOWN at the block start:")
    print("   block err rate <= alpha + (alpha_{d1} + gamma)/(n gamma)   [worst case alpha_{d1} = 1+gamma gives (1+2gamma)/(n gamma)]")
    gs = [0.005, 0.01, 0.02, 0.05, 0.1, 0.2, 0.3]
    ns = [60, 76, 95, 100, 150]
    print("\n(i) worst-case slack (1+2g)/(n g):")
    print("   gamma  " + "".join(f"{'n=' + str(n):>9s}" for n in ns))
    for g in gs:
        print(f"   {g:5.3f}  " + "".join(f"{(1 + 2 * g) / (n * g):9.3f}" for n in ns))
    print("\n(ii) slack with alpha_{d1} reset to 0 at the block start: (0+g)/(n g) = 1/n  (independent of gamma):")
    print("   " + "  ".join(f"n={n}: {1 / n:.4f}" for n in ns))
    print("\n(iii) slack if alpha_{d1} = alpha (no reset, ACI at equilibrium): (alpha + g)/(n g):")
    for a in ALPHAS:
        print(f"   alpha={a}: " + "  ".join(f"g={g}: " + " ".join(f"{(a + g) / (n * g):.3f}" for n in [76, 95]) for g in gs)
              + "   (n=76 n=95)")
    print("\nPooling across S sites (one ACI per site) gives rate <= alpha + S*slack_site*n_site/n_total = alpha + slack_site:")
    print("pooling does not tighten the deterministic bound.")
    print("\n(iv) volatility: one miss at equilibrium alpha_t = alpha lowers alpha_t by g(1-alpha); q = +inf (fallback all day)")
    print("    follows iff g(1-alpha) > alpha, i.e. g > alpha/(1-alpha). Days of q=+inf after one such miss = (g(1-alpha)-alpha)/(g alpha);")
    print("    days to return to alpha after one miss = (1-alpha)/alpha (independent of g). Warm-up after a reset to 0: 1/g days.")
    for a in ALPHAS:
        thr = a / (1 - a)
        print(f"   alpha={a}: no-inf threshold g <= {thr:.4f}; recovery {(1 - a) / a:.1f} days; "
              + "; ".join(f"g={g}: inf-days {max(0.0, (g * (1 - a) - a) / (g * a)):.1f}, warm-up {1 / g:.0f}" for g in gs))
    # Monte Carlo
    print("\n(v) Monte Carlo (SYNTHETIC scores, not data): 1,000 reps; 270 calibration-history days, 270 days run (development"
          " stand-in), then a 95-day block; scores Student-t(3); 'drift' = scale x (1 + 0.5 sin(2 pi t/365)) and x1.3 in the block.")
    rng = np.random.default_rng(SEED + 1)
    R, ncal, ndev, nblk = 1000, 270, 270, 95
    T = ncal + ndev + nblk
    base = rng.standard_t(3, size=(R, T))
    tt = np.arange(T)
    drift = base * (1 + 0.5 * np.sin(2 * np.pi * tt / 365)) * np.where(tt >= ncal + ndev, 1.3, 1.0)
    print("   scen   alpha  gamma  mode     blk_err_mean  P(blk_err>alpha)  blk_err_p95  qinf_share_blk  max_viol_of_bound")
    for scen, sc in [("iid", base), ("drift", drift)]:
        for a in ALPHAS:
            for g in [0.005, 0.02, 0.05, 0.1, 0.3]:
                for mode in ["continue", "reset0"]:
                    e, qi, ap, a_d1 = aci_run(sc, ncal, a, g, a, reset_at=ncal + ndev,
                                              reset_to=(0.0 if mode == "reset0" else None))
                    blk = e[:, ndev:]
                    rate = blk.mean(axis=1)
                    a0 = a_d1 if mode == "continue" else np.zeros(R)
                    bound = a + (a0 + g) / (nblk * g)
                    viol = np.max(rate - bound)
                    print(f"   {scen:6s} {a:5.2f}  {g:5.3f}  {mode:8s} {rate.mean():12.4f}  {np.mean(rate > a):16.3f}  "
                          f"{np.quantile(rate, 0.95):11.4f}  {qi[:, ndev:].mean():14.4f}  {viol:17.2e}")
    print("   (max_viol_of_bound <= 0 in every row = the deterministic block bound held in every replicate.)")


# ----------------------------------------------------------------------------------------------------------------------
# 5. Q2 fuel vs load-following
# ----------------------------------------------------------------------------------------------------------------------
def borrowed_sd():
    pl, q5 = read_pred()
    lf_mean = pl["LF_kappa1.2"]["mean_l_per_day"]
    lf_sd = pl["LF_kappa1.2"]["sd_l_per_day"]
    proxy = pl["paired_day_sd_l_shield_contrast_proxy"]
    print("BORROWED (predecessor synthetic plant, 100 kW nominal peak net load; NOT Renewvia data):")
    print(f"   LF kappa1.2 daily fuel mean {lf_mean:.2f} L/day, SD {lf_sd:.2f} -> cv_level {lf_sd / lf_mean:.4f}")
    print(f"   LF kappa1.0 daily fuel mean {pl['LF_kappa1.0']['mean_l_per_day']:.2f}, SD {pl['LF_kappa1.0']['sd_l_per_day']:.2f}"
          f" -> cv {pl['LF_kappa1.0']['sd_l_per_day'] / pl['LF_kappa1.0']['mean_l_per_day']:.4f}")
    print(f"   paired shield-contrast day SD proxy {proxy:.2f} L -> cv {proxy / lf_mean:.4f}")
    for k, d, c, sdd, lfm, sdp in q5:
        print(f"   q5_p3 kappa {k} d {d} {c}: day SD {sdd:.2f} L ({sdd / lfm:.4f} of LF {lfm:.1f}); policy SD {sdp:.2f} L "
              f"({sdp / lfm:.4f})")
    return lf_mean, lf_sd, proxy, q5


def section_q2(rows, N, d_fuel_phis=(0.0, 0.3, 0.5)):
    hdr("5. Q2: CERTIFIED FUEL BELOW LOAD-FOLLOWING (paired by site-day)")
    lf_mean, lf_sd, proxy, q5 = borrowed_sd()
    big = max(sdd / lfm for _, _, c, sdd, lfm, _ in q5 if c.startswith("a_"))
    cvs = [round(proxy / lf_mean, 3), 0.10, round(lf_sd / lf_mean, 3), round(float(big), 3)]
    print(f"   day-SD of the paired difference, as a share of LF fuel, used below: cv_d in {cvs}")
    print("   (low = shield-contrast proxy; mid ~ R*C - ff day SD 0.094-0.104; high = LF level SD (unpaired-ish);")
    print("    extreme = largest predecessor day SD of (R*-certified RL - unshielded RL), where the certificate binds hardest)")
    scale = {s: lf_mean * rows[s]["peak"] / 100.0 for s in PRIMARY}
    wts = np.array([rows[s]["proj"] for s in PRIMARY])
    lf_site = float(np.sum(wts * np.array([scale[s] for s in PRIMARY])) / wts.sum())
    print("   ASSUMED L/day scale: LF fuel_site = predecessor LF mean x (site peak net load / 100 kW):")
    print("   " + ", ".join(f"{s} {scale[s]:.2f}" for s in PRIMARY) + f"; held-out-weighted primary mean {lf_site:.2f} L/day")
    zb = stats.norm.ppf(0.8)
    print("\n   MDD (one-sided, power 0.8) = (z_{1-a} + z_0.8) * LF * sqrt(DEFF cv_d^2 / n + cv_seed^2 / S)")
    print("   a = 0.05 (single), 0.025 (Holm, 2 policies), 0.05/6 (Holm first step, 2 policies x 3 kappa)")
    for lab, n in [("primary", N["Pp"]), ("primary+secondary", N["Ap"])]:
        m = n / (4 if lab == "primary" else N["nsite"])
        print(f"\n   {lab}: n = {n:.1f} projected site-days (m = {m:.1f} per site)")
        print("   arm            S   cv_seed  phi   " + "".join(f"{'cv_d=' + str(c):>22s}" for c in cvs))
        for arm, S, cvs_seed in [("MPC (no seed)", 1, [0.0]), ("SAC", 5, [0.02, 0.05, 0.10]), ("SAC", 10, [0.02, 0.05, 0.10])]:
            for cs in cvs_seed:
                for phi in d_fuel_phis:
                    D = deff(m, 0, phi)
                    line = f"   {arm:13s} {S:3d}  {cs:7.2f}  {phi:4.1f}  "
                    for c in cvs:
                        se_rel = np.sqrt(D * c ** 2 / n + (cs ** 2 / S if cs > 0 else 0))
                        mdd = [(stats.norm.ppf(1 - a) + zb) * se_rel for a in (0.05, 0.025, 0.05 / 6)]
                        line += f"  {100 * mdd[0]:5.2f}/{100 * mdd[1]:5.2f}/{100 * mdd[2]:5.2f}%"
                    print(line)
        print("   (entries: MDD as % of LF fuel at a = 0.05 / 0.025 / 0.0083; multiply by the L/day scale for litres)")
        c, phi = 0.10, 0.3
        D = deff(m, 0, phi)
        for arm, S, cs in [("MPC", 1, 0.0), ("SAC 5 seeds", 5, 0.05), ("SAC 10 seeds", 10, 0.05),
                           ("SAC 5 seeds", 5, 0.10), ("SAC 10 seeds", 10, 0.10)]:
            se_rel = np.sqrt(D * c ** 2 / n + (cs ** 2 / S if cs > 0 else 0))
            mdd = (stats.norm.ppf(1 - 0.05 / 6) + zb) * se_rel
            print(f"   central (cv_d 0.10, phi 0.3, cv_seed {cs}, a 0.05/6) {arm}: MDD {100 * mdd:.2f}% of LF = "
                  f"{mdd * lf_site:.2f} L/day at the ASSUMED {lf_site:.2f} L/day scale")
    return cvs, lf_site


# ----------------------------------------------------------------------------------------------------------------------
# 6. Q3 certificate vs rollout shield
# ----------------------------------------------------------------------------------------------------------------------
def mcnemar_power(n, p10, p01, a):
    """exact conditional one-sided McNemar (binomial on discordant pairs). p10 = P(rollout AS, cert not)."""
    pd = p10 + p01
    if pd <= 0:
        return 0.0
    pi = p10 / pd
    nd = np.arange(0, n + 1)
    w = stats.binom.pmf(nd, n, pd)
    pw = 0.0
    for j, ndj in enumerate(nd):
        if w[j] < 1e-15 or ndj == 0:
            continue
        # critical b: smallest b with P(Bin(ndj, .5) >= b) <= a
        bs = np.arange(0, ndj + 1)
        tail = stats.binom.sf(bs - 1, ndj, 0.5)
        ok = np.where(tail <= a)[0]
        if len(ok) == 0:
            continue
        bc = bs[ok[0]]
        pw += w[j] * stats.binom.sf(bc - 1, ndj, pi)
    return pw


def section_q3(N, cvs, lf_site):
    hdr("6. Q3: CERTIFICATE vs ROLLOUT SHIELD (kappa 0.8 < 1; kappa 1.0, 1.2 >= 1)")
    print("Avoidable-shortfall (AS) days: exact one-sided McNemar on site-day pairs (cert vs rollout, same inner policy).")
    print("Power, a = 0.05/3 (Bonferroni over 3 kappa cells), p01 = P(cert AS, rollout not):")
    deltas = [0.01, 0.02, 0.03, 0.05, 0.10]
    for lab, n in [("primary", int(round(N["Pp"]))), ("primary+secondary", int(round(N["Ap"])))]:
        for p01 in [0.0, 0.005, 0.01]:
            print(f"   {lab:18s} n={n} p01={p01:.3f}: " + "  ".join(
                f"Delta={dl:.2f}: {mcnemar_power(n, p01 + dl, p01, 0.05 / 3):.3f}" for dl in deltas))
    # MDD Delta at power 0.8
    for lab, n in [("primary", int(round(N["Pp"]))), ("primary+secondary", int(round(N["Ap"])))]:
        for p01 in [0.0, 0.005, 0.01]:
            for dl in np.arange(0.002, 0.2, 0.001):
                if mcnemar_power(n, p01 + dl, p01, 0.05 / 3) >= 0.8:
                    break
            print(f"   MDD Delta (power 0.8, a 0.05/3) {lab} n={n} p01={p01:.3f}: {dl:.3f} AS-day rate difference")
    print("   With p01 = 0 the test needs >= 6 discordant days at a = 0.05/3 (0.5^6 = %.4f)." % 0.5 ** 6)
    print("\nFuel with margin M (share of LF fuel). Paired within seed: the seed term is the policy-by-shield SD cv_c.")
    print("   Power to show UB_{1-a}(F_cert - F_roll) < M when the true difference is 0 (non-inferiority), a = 0.05/3;")
    print("   M_min = margin reachable at power 0.8 = (z_{1-a} + z_0.8) * SE.")
    zb = stats.norm.ppf(0.8)
    za = stats.norm.ppf(1 - 0.05 / 3)
    Ms = [0.01, 0.02, 0.05, 0.10]
    for lab, n, ns in [("primary", N["Pp"], 4), ("primary+secondary", N["Ap"], N["nsite"])]:
        m = n / ns
        print(f"   {lab} (n={n:.1f})")
        for phi in [0.0, 0.3]:
            for S, cvc in [(5, 0.005), (5, 0.02), (5, 0.08), (10, 0.005), (10, 0.02), (10, 0.08)]:
                D = deff(m, 0, phi)
                for c in cvs[:3]:
                    se = np.sqrt(D * c ** 2 / n + cvc ** 2 / S)
                    pw = [stats.norm.cdf(M / se - za) for M in Ms]
                    print(f"     phi {phi:.1f} S {S:2d} cv_c {cvc:.3f} cv_d {c:.3f}: M_min {100 * (za + zb) * se:5.2f}% "
                          f"({(za + zb) * se * lf_site:5.2f} L/day) | power at M=" +
                          " ".join(f"{100 * M:.0f}%:{p:.3f}" for M, p in zip(Ms, pw)))


# ----------------------------------------------------------------------------------------------------------------------
# 7. Seeds
# ----------------------------------------------------------------------------------------------------------------------
def section_seeds(N):
    hdr("7. SAC SEEDS: 5 vs 10")
    cost = read_sac_cost()
    n = N["Pp"]
    m = n / 4
    D = deff(m, 0, 0.3)
    print("Var(mean contrast)/LF^2 = DEFF cv_d^2/n + cv_seed^2/S  (seed and day terms crossed; day term shared by all seeds)")
    for cs in [0.02, 0.05, 0.10]:
        for c in [0.03, 0.10]:
            v5 = D * c ** 2 / n + cs ** 2 / 5
            v10 = D * c ** 2 / n + cs ** 2 / 10
            print(f"   Q2 (SAC vs LF) cv_seed {cs:.2f} cv_d {c:.2f}: SE5 {100 * np.sqrt(v5):.3f}% SE10 {100 * np.sqrt(v10):.3f}% "
                  f"ratio SE10/SE5 {np.sqrt(v10 / v5):.3f}; seed share of variance at S=5 {cs ** 2 / 5 / v5:.3f}")
    for cvc in [0.005, 0.02, 0.08]:
        c = 0.03
        v5 = D * c ** 2 / n + cvc ** 2 / 5
        v10 = D * c ** 2 / n + cvc ** 2 / 10
        print(f"   Q3 (cert vs rollout, paired in seed) cv_c {cvc:.3f} cv_d {c:.2f}: SE10/SE5 {np.sqrt(v10 / v5):.3f}")
    print(f"\n   compute (results/pilot/sac_timing.md, design B, tf4, N=5e5): 5 seeds {cost[5]['tf4_5e5']} h ({cost[5]['runs']} runs),"
          f" 10 seeds {cost[10]['tf4_5e5']} h ({cost[10]['runs']} runs); CE-MPC 6 arms {cost['mpc6']} h")
    print(f"   totals: 5 seeds {cost[5]['tf4_5e5'] + cost['mpc6']:.1f} h, 10 seeds {cost[10]['tf4_5e5'] + cost['mpc6']:.1f} h"
          " (training + MPC only; +/-50% timing noise per sac_timing.md)")


def main():
    print("analysis/power.py - minigrid-shield-2 POWER arithmetic (planning only; no result)")
    print(f"numpy {np.__version__}, scipy {__import__('scipy').__version__}, python {sys.version.split()[0]}")
    rows, N = section_counts()
    section_q1(N)
    section_dependence(rows, N)
    section_aci(N)
    cvs, lf_site = section_q2(rows, N)
    section_q3(N, cvs, lf_site)
    section_seeds(N)


if __name__ == "__main__":
    main()
