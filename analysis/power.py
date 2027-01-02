"""POWER: sample-size, precision and decision-rule arithmetic for PROTOCOL.md sections 4-5 (minigrid-shield-2).

Run from the repository root:  python3 -I analysis/power.py
numpy + scipy only. Deterministic (all Monte Carlo seeds fixed below). Prints every number used in analysis/POWER.md.

Data use (boundary): reads only
  results/datacheck/site_summary.csv   -> first/last DATE per site (to COUNT held-out calendar days; no held-out value is read)
  results/pilot/data_prep.md tables    -> development-only usable-day counts (via results/pilot/site_ranking.csv)
  results/pilot/peak_net_load.csv      -> development-only peak net load (scale for L/day conversion)
  results/pilot/sac_timing.md          -> compute-cost table (wall hours)
  results/pilot/fuel_variance.csv      -> MEASURED calibration-day (<= 2024-06-01 12:00) fuel scale, cv_d, lag-1 (pooled rows)
                                          and avoidable-shortfall counts (as_summary rows); pilot arms, not the protocol design
  results/pilot/feasibility.md         -> operating-day usability rule C5 ("keeps 846 of 893 usable calendar days")
(v2, 2026-12-24: the predecessor's borrowed variances are no longer used.)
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
    Pp0 = sum(rows[s]["proj"] for s in PRIMARY)
    A = sum(rows[s]["hcal"] for s in PRIMARY + SECONDARY)
    Ap0 = sum(rows[s]["proj"] for s in PRIMARY + SECONDARY)
    txt = open(os.path.join(ROOT, "results/pilot/feasibility.md")).read()
    mm = re.search(r"keeps (\d+) of (\d+) usable calendar days", txt)
    c5 = int(mm.group(1)) / int(mm.group(2))
    Pp, Ap = Pp0 * c5, Ap0 * c5
    print(f"\nC5 operating-day rule (feasibility.md: keeps {mm.group(1)} of {mm.group(2)} usable calendar days on primary"
          f" calibration days): factor {c5:.4f}, applied to every site (ASSUMED transfer to secondary sites and to Sep-Dec)")
    print(f"v1 projection (calendar-day usability): primary {Pp0:.1f}, primary+secondary {Ap0:.1f}")
    nsite_ho = sum(1 for s in PRIMARY + SECONDARY if rows[s]["hcal"] > 0)
    print(f"\nPrimary (4 sites): calendar {P}, projected usable operating days (C5) {Pp:.1f}")
    print(f"Primary+secondary ({nsite_ho} sites with any held-out day of 9): calendar {A}, projected usable (C5) {Ap:.1f}")
    print("Per kappa cell: every kappa (and d) cell is evaluated on the SAME site-days, so n per cell = the totals above.")
    print("projected usable = held-out calendar days x development usable share x C5 factor (ASSUMED transfer; no held-out row read).")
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
            print(f"    false refutation at the boundary p = a, n = {n}: per kappa cell {size:.4f}; across 4 kappa cells "
                  f"(1.2, 1.0, 0.8, kappa_low) <= {4 * size:.4f} (union bound), {1 - (1 - size) ** 4:.4f} if independent")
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


def read_pilot():
    pooled, asum = [], []
    with open(os.path.join(ROOT, "results/pilot/fuel_variance.csv")) as f:
        for r in csv.DictReader(f):
            if r["section"] == "pooled":
                pooled.append(dict(sizing=r["sizing"], kappa=float(r["kappa"]), d=int(r["d"]), contrast=r["arm"],
                                   n=int(r["n_days"]), lf=float(r["LF_mean_L"]), cv_d=float(r["cv_d"]),
                                   lag1=float(r["lag1_diff"]), sd=float(r["sd_diff_within_L"])))
            elif r["section"] == "as_summary":
                asum.append(dict(sizing=r["sizing"], kappa=float(r["kappa"]), d=int(r["d"]), arm=r["arm"],
                                 site_days=int(float(r["site_days"] or r["n_days"])), as_days=int(float(r["AS_days"])),
                                 fuel=float(r["mean_fuel_L"])))
    return pooled, asum


SIZINGS = [("robust_p999_2h", "RECOMMENDED: p99.9 basis, 2 h battery (kappa_low 0.4)"),
           ("protocol_max", "DRAFTED: max basis, 4 h battery (kappa_low default 0.5)")]


def phi_plan():
    pooled, _ = read_pilot()
    return max(r["lag1"] for r in pooled if r["sizing"] == SIZINGS[0][0])


def section_dependence(rows, N):
    hdr("3. DAY DEPENDENCE: DESIGN EFFECT AND EFFECTIVE n (Q1)")
    PHI = phi_plan()
    print(f"planning phi for Q1 = max measured lag-1 of the paired daily fuel difference, recommended sizing, all kappa, d,"
          f" contrasts (fuel_variance.csv pooled rows): {PHI:.4f}  [stand-in: the lag-1 of the shortfall indicator itself is"
          f" not measurable on 1-3 AS days]")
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
    print(f"\nAnswerability at the planning DEFF (rho = 0, phi = {PHI:.3f}): DEFF(m_p) = {deff(m_p, 0, PHI):.3f};"
          " effective-n CP on (k/DEFF, n/DEFF):")
    d = deff(m_p, 0, PHI)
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
    print("\nMonte Carlo (20,000 reps; two-state Markov days with lag-1 corr phi):")
    m = int(round(m_p))
    print(f"   ({4 * m} days = 4 sites x {m}); size of the rule, raw CP vs effective-n CP with DEFF({m}, 0, {PHI:.3f})")
    rng = np.random.default_rng(SEED)
    n = 4 * m
    dd = deff(m, 0, PHI)
    for a in ALPHAS:
        ks_raw, kr_raw = k_support_max(n, a), k_refute_min(n, a)
        ks_adj, kr_adj = oc_eff(n, 0, a, dd)
        for phi in [0.0, round(PHI, 3), 0.5]:
            for p in [a, a / 2, 2 * a]:
                x = markov_binary(rng, 20000, 4, m, p, phi)
                K = x.sum(axis=(1, 2))
                print(f"   alpha={a} phi={phi:.3f} p={p:.3f}: raw P(sup)={np.mean(K <= ks_raw):.4f} P(ref)={np.mean(K >= kr_raw):.4f}"
                      f" | adj P(sup)={np.mean(K <= ks_adj):.4f} P(ref)={np.mean(K >= kr_adj):.4f}")
    return d


def section_d7(N):
    hdr("3b. D7 (G1 charter): MARKOV MONTE CARLO OF THE RAW-CP FALSE-REFUTATION RATE AT p = alpha, AND Q1-OVERALL SUPPORT")
    PHI = phi_plan()
    R = 100_000
    seed = SEED + 7
    rng = np.random.default_rng(seed)
    print(f"two-state Markov days per site (stationary P(1) = p, lag-1 corr phi = {PHI:.4f}); {R:,} replicates; seed {seed};")
    print("site blocks: n split as evenly as possible over the sites; decision = raw one-sided 95% CP lower bound > alpha.")
    out, support = {}, {}
    for a, n, S in [(0.10, int(round(N["Pp"])), 4), (0.05, int(round(N["Ap"])), N["nsite"])]:
        lens = [n // S + (1 if i < n % S else 0) for i in range(S)]
        kr = k_refute_min(n, a)
        ks_adj, _ = oc_eff(n, 0, a, deff(n / S, 0, PHI))
        K_ref = np.zeros(R, dtype=int)
        K_sup = np.zeros(R, dtype=int)
        for L in sorted(set(lens)):
            c = lens.count(L)
            K_ref += markov_binary(rng, R, c, L, a, PHI).sum(axis=(1, 2))
            K_sup += markov_binary(rng, R, c, L, a / 2, PHI).sum(axis=(1, 2))
        pr = float(np.mean(K_ref >= kr))
        se = np.sqrt(pr * (1 - pr) / R)
        ps = float(np.mean(K_sup <= ks_adj))
        ses = np.sqrt(ps * (1 - ps) / R)
        ind = oc(n, a, a)[2]
        out[a] = pr
        support[a] = dict(n=n, ks=ks_adj, ps=ps, ps_se=ses, all8_indep=ps ** 8, all8_identical=ps)
        print(f"\n alpha = {a}, n = {n} (site blocks {lens}): refute iff k >= {kr}")
        print(f"   per-cell false refutation at p = alpha: Markov {pr:.4f} (MC SE {se:.4f}); independent-days exact {ind:.4f}")
        for cells in (4, 8):
            print(f"   {cells} cells: union bound {min(1, cells * pr):.4f} (MC SE {cells * se:.4f}); if cells independent "
                  f"{1 - (1 - pr) ** cells:.4f}  [independent-days union bound {min(1, cells * ind):.4f}]")
        print(f"   per-cell P(support, effective-n rule, support iff k <= {ks_adj}) at p = alpha/2: Markov {ps:.4f} "
              f"(MC SE {ses:.4f}); all-8-cells support lies between {ps ** 8:.4f} (independent cells) and {ps:.4f} "
              f"(identical cells)")
    print("   (8 cells = 4 kappa x {SAC, MPC}; the alpha 0.05 secondary test is SAC only, 4 cells, shown with 8 for completeness)")
    return support


def kr_eff(n, a, D, conf):
    """smallest raw k with the CP lower bound on (k/D, n/D) at level conf > a (D = 1: raw CP)."""
    k = np.arange(1, n + 1)
    lo = stats.beta.ppf(1 - conf, k / D, n / D - k / D + 1)
    ok = np.nonzero(lo > a)[0]
    return int(k[ok[0]]) if len(ok) else None


def section_options(N):
    hdr("3c. Q1 REFUTATION RULE OPTIONS (A raw CP; B effective-n CP; C = B + Bonferroni over the Q1 cells)")
    PHI = phi_plan()
    R = 100_000
    seed = SEED + 8
    rng = np.random.default_rng(seed)
    print(f"Markov days, phi = {PHI:.4f}, {R:,} replicates, seed {seed}; independent days: exact binomial.")
    print("C uses one-sided level 1 - 0.05/c with c = 4 (one inner-policy class) or 8 (4 kappa x SAC, MPC); Holm's first step")
    print("is the same test, so for 'any cell refuted' Holm = Bonferroni.")
    out = {}
    for a, n, S in [(0.10, int(round(N["Pp"])), 4), (0.05, int(round(N["Ap"])), N["nsite"])]:
        lens = [n // S + (1 if i < n % S else 0) for i in range(S)]
        D = deff(n / S, 0, PHI)
        Ks = {}
        for mult in (1, 2, 3):
            K = np.zeros(R, dtype=int)
            for L in sorted(set(lens)):
                K += markov_binary(rng, R, lens.count(L), L, mult * a, PHI).sum(axis=(1, 2))
            Ks[mult] = K
        print(f"\n alpha = {a}, n = {n}, DEFF = {D:.3f}")
        print("   option        refute iff k >=   cell FR Markov (SE)  cell FR indep |  4 cells union/indep (Markov) |"
              "  8 cells union/indep (Markov) | P(ref|2a) Markov / indep | P(ref|3a) Markov / indep")
        opts = [("A raw", 1.0, 0.95, None), ("B eff-n", D, 0.95, None),
                ("C eff-n /4", D, 1 - 0.05 / 4, 4), ("C eff-n /8", D, 1 - 0.05 / 8, 8)]
        for lab, DD, conf, c in opts:
            kr = kr_eff(n, a, DD, conf)
            fr = float(np.mean(Ks[1] >= kr))
            se = np.sqrt(fr * (1 - fr) / R)
            fri = float(stats.binom.sf(kr - 1, n, a))
            pw = {m: float(np.mean(Ks[m] >= kr)) for m in (2, 3)}
            pwi = {m: float(stats.binom.sf(kr - 1, n, m * a)) for m in (2, 3)}
            fam = []
            for cells in (4, 8):
                fam.append(f"{min(1, cells * fr):.4f}/{1 - (1 - fr) ** cells:.4f}")
            out[(a, lab)] = dict(n=n, kr=kr, fr=fr, fr_se=se, fr_indep=fri, union4=min(1, 4 * fr), indep4=1 - (1 - fr) ** 4,
                                 union8=min(1, 8 * fr), indep8=1 - (1 - fr) ** 8)
            note = "" if c is None else f" (family designed for {c} cells)"
            print(f"   {lab:12s}  {kr:8d}        {fr:.4f} ({se:.4f})      {fri:.4f}   |  {fam[0]:>22s}       |"
                  f"  {fam[1]:>22s}       |  {pw[2]:.4f} / {pwi[2]:.4f}       |  {pw[3]:.4f} / {pwi[3]:.4f}{note}")
    return out


def familywise():
    """Q1 false-refutation rates of section 3c (PROTOCOL 4.1 line 120, table line 630; G1-5), for analysis/analyse.py.
    Same inputs, seed and code path as main(); printed output discarded."""
    import contextlib
    import io
    with contextlib.redirect_stdout(io.StringIO()):
        _, N = section_counts()
        return section_options(N)


def q1_support():
    """Section 3b (G1-5, POWER.md 2.6): per-cell P(support) at p = alpha/2 under the Markov model and the all-8-cells range.
    Same inputs, seed and code path as main(); printed output discarded."""
    import contextlib
    import io
    with contextlib.redirect_stdout(io.StringIO()):
        _, N = section_counts()
        return section_d7(N)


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
def cell_table(sizing):
    """per kappa: d-averaged LF mean and cv_d, max lag-1 over d, for CERT-LF and CC-LF."""
    pooled, _ = read_pilot()
    out = {}
    for k in sorted({r["kappa"] for r in pooled if r["sizing"] == sizing}, reverse=True):
        rr = [r for r in pooled if r["sizing"] == sizing and r["kappa"] == k]
        cell = dict(lf=float(np.mean([r["lf"] for r in rr if r["contrast"] == "CERT-LF"])))
        for c in ("CERT-LF", "CC-LF"):
            cc = [r for r in rr if r["contrast"] == c]
            cell[c] = (float(np.mean([r["cv_d"] for r in cc])), float(max(r["lag1"] for r in cc)))
        out[k] = cell
    return out


def section_q2(rows, N):
    hdr("5. Q2: CERTIFIED FUEL BELOW LOAD-FOLLOWING (paired by site-day) - MEASURED calibration-day variances")
    print("Inputs per kappa (fuel_variance.csv pooled rows; d = 3, 6 averaged for LF mean and cv_d, max over d for lag-1).")
    print("cv_d = within-site SD of the daily paired difference / pooled LF mean. CERT-LF (certified LF vs LF) is the Q2 proxy for")
    print("both certified inner policies; CC-LF shown as the low alternative. DEFF = AR(1) exact over m days per site at phi =")
    print("max(0, measured lag-1). cv_seed (SAC) is still ASSUMED. One-sided a = 0.05/(2 x n_kappa) (Holm first step) and 0.05.")
    zb = stats.norm.ppf(0.8)
    res = {}
    for sizing, lab in SIZINGS:
        tab = cell_table(sizing)
        fam = 2 * len(tab)
        a = 0.05 / fam
        za = stats.norm.ppf(1 - a)
        print(f"\n-- {lab} [{sizing}]; kappa cells {list(tab)}; Holm family {fam}, a = {a:.5f} --")
        for pool, n, ns in [("primary", N["Pp"], 4), ("primary+secondary", N["Ap"], N["nsite"])]:
            m = n / ns
            print(f"   {pool} n = {n:.1f} (m = {m:.1f}/site)")
            print("   kappa  LF_L/day  contrast  cv_d   lag1   DEFF  | MDD %LF (L/day) MPC  | SAC S5 cv_seed .02/.05/.10   "
                  "| SAC S10 cv_seed .02/.05/.10  | power(5% saving): MPC, SAC10@.05")
            for k, cell in tab.items():
                for c in ("CERT-LF", "CC-LF"):
                    cv, l1 = cell[c]
                    D = deff(m, 0, max(0.0, l1))
                    se0 = np.sqrt(D * cv ** 2 / n)
                    mdd_mpc = (za + zb) * se0
                    sac = {S: [(za + zb) * np.sqrt(se0 ** 2 + cs ** 2 / S) for cs in (0.02, 0.05, 0.10)] for S in (5, 10)}
                    pw_mpc = stats.norm.cdf(0.05 / se0 - za)
                    pw_sac = stats.norm.cdf(0.05 / np.sqrt(se0 ** 2 + 0.05 ** 2 / 10) - za)
                    print(f"   {k:4.1f}  {cell['lf']:8.3f}  {c:8s} {cv:5.3f}  {l1:6.3f}  {D:5.3f} | {100 * mdd_mpc:5.2f}% "
                          f"({mdd_mpc * cell['lf']:5.3f} L) | " + "/".join(f"{100 * v:5.2f}" for v in sac[5]) + "%   | "
                          + "/".join(f"{100 * v:5.2f}" for v in sac[10]) + f"%  | {pw_mpc:.3f}, {pw_sac:.3f}")
                    if pool == "primary" and c == "CERT-LF":
                        res[(sizing, k)] = dict(lf=cell["lf"], cv=cv, D=D, n=n, m=m)
    return res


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


def section_q3(N, res):
    hdr("6. Q3: CERTIFICATE vs ROLLOUT SHIELD")
    _, asum = read_pilot()
    print("Pilot AS-day counts on calibration days (4 primary sites, d = 3; inner policy never-on for ROLL, LF for CERT;")
    print("NOT the protocol arms, NOT SAC) - which kappa cells can show an AS difference at all:")
    for sizing, lab in SIZINGS:
        ks = sorted({r["kappa"] for r in asum if r["sizing"] == sizing}, reverse=True)
        line = []
        for k in ks:
            g = {r["arm"]: r for r in asum if r["sizing"] == sizing and r["kappa"] == k and r["d"] == 3}
            line.append(f"kappa {k}: CERT {g['CERT']['as_days']}/{g['CERT']['site_days']}, ROLL_GENOFF "
                        f"{g['ROLL_GENOFF']['as_days']}/{g['ROLL_GENOFF']['site_days']}")
        print(f"   {sizing}: " + "; ".join(line))
    nk = {sz: len({r["kappa"] for r in asum if r["sizing"] == sz}) for sz, _ in SIZINGS}
    a = 0.05 / nk[SIZINGS[0][0]]
    print(f"\nAS days: exact one-sided McNemar, a = 0.05/{nk[SIZINGS[0][0]]} = {a:.4f} (Bonferroni over kappa cells), power 0.8:")
    for lab, n in [("primary", int(round(N["Pp"]))), ("primary+secondary", int(round(N["Ap"])))]:
        for p01 in [0.0, 0.005, 0.01]:
            for dl in np.arange(0.002, 0.2, 0.001):
                if mcnemar_power(n, p01 + dl, p01, a) >= 0.8:
                    break
            print(f"   MDD Delta {lab} n={n} p01={p01:.3f}: {dl:.3f}")
    print("\nFuel, margin M = 5% of LF fuel and M_min (power 0.8, true difference 0), one-sided a as above.")
    print("cv_d proxy = measured CERT-LF (no certificate-vs-rollout paired difference was measured in the pilot); DEFF from its")
    print("lag-1; cv_c (policy-by-shield SD, SAC) ASSUMED 0.005 / 0.02 / 0.08; S = 5 / 10. Primary n.")
    zb = stats.norm.ppf(0.8)
    za = stats.norm.ppf(1 - a)
    for sizing, lab in SIZINGS:
        print(f"   -- {lab} --")
        for (sz, k), c in res.items():
            if sz != sizing:
                continue
            se0 = np.sqrt(c["D"] * c["cv"] ** 2 / c["n"])
            parts = []
            for S in (5, 10):
                for cvc in (0.005, 0.02, 0.08):
                    se = np.sqrt(se0 ** 2 + cvc ** 2 / S)
                    parts.append(f"S{S}/{cvc}: Mmin {100 * (za + zb) * se:5.2f}% ({(za + zb) * se * c['lf']:.3f} L) "
                                 f"P(M=5%) {stats.norm.cdf(0.05 / se - za):.3f}")
            print(f"   kappa {k:3.1f} LF {c['lf']:.3f} L cv_d {c['cv']:.3f} DEFF {c['D']:.3f}: " + " | ".join(parts))


def section_seeds(N, res):
    hdr("7. SAC SEEDS: 5 vs 10 (recommended sizing, measured cv_d)")
    cost = read_sac_cost()
    cvs = [c["cv"] for (sz, _), c in res.items() if sz == SIZINGS[0][0]]
    Ds = [c["D"] for (sz, _), c in res.items() if sz == SIZINGS[0][0]]
    n = N["Pp"]
    for cv, D in [(min(cvs), min(Ds)), (max(cvs), max(Ds))]:  # bracket: (lowest cv_d, lowest DEFF), (highest, highest)
        for cs in [0.02, 0.05, 0.10]:
            v5 = D * cv ** 2 / n + cs ** 2 / 5
            v10 = D * cv ** 2 / n + cs ** 2 / 10
            print(f"   Q2 bracket cv_d {cv:.3f} DEFF {D:.3f} cv_seed {cs:.2f}: SE5 {100 * np.sqrt(v5):.3f}% SE10 "
                  f"{100 * np.sqrt(v10):.3f}% ratio {np.sqrt(v10 / v5):.3f}; seed share at S=5 {cs ** 2 / 5 / v5:.3f}")
    print(f"\n   compute (sac_timing.md, design B, tf4, N=5e5): 5 seeds {cost[5]['tf4_5e5']} h, 10 seeds {cost[10]['tf4_5e5']} h"
          " (feasibility.md re-projects the full budget to 25.2 h with 10 seeds)")


def main():
    print("analysis/power.py - minigrid-shield-2 POWER arithmetic (planning only; no result)")
    print(f"numpy {np.__version__}, scipy {__import__('scipy').__version__}, python {sys.version.split()[0]}")
    rows, N = section_counts()
    section_q1(N)
    section_dependence(rows, N)
    section_d7(N)
    section_options(N)
    section_aci(N)
    res = section_q2(rows, N)
    section_q3(N, res)
    section_seeds(N, res)


if __name__ == "__main__":
    main()
