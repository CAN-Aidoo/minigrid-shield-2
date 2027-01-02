"""Pre-registered analysis, EVALUATION and HELD-OUT stages (PROTOCOL.md section 5, 5.0-5.8). Statistician, CANLABS Research OS.

Reads results/raw/ (evaluation cells E_evaluation_*, L_evaluation_*; held-out cells E_heldout_*, L_heldout_*, run only when every
held-out cell has DONE.json; design inputs C_*, T_*) and, for the censoring rule (a) sensitivity only, the per-slot `outage` field
of heldout/sites_heldout_v3.pkl. Quotes decision rules from PROTOCOL.md by line. Both stages go through the same functions
(run(stage)); the held-out stage uses phi_dev and alpha_d1 fixed on the evaluation stage (5.1) and its own LF mean for m.
Writes analysis/tables/*.csv + .tex (*_eval*, *_heldout*, stage_comparison, censoring_a_heldout*, forced_steps_by_stage),
analysis/RESULTS.md and analysis/EXPLORATORY.md (held-out section on top, evaluation section below, unchanged) and
paper/numbers.tex (through labnum). Deterministic: fixed bootstrap seed 20261224 (PROTOCOL 3 "Seeds"), sorted inputs, no
wall-clock values in any output except the labnum header line of paper/numbers.tex.

Design constants copied from PROTOCOL.md (line numbers of the frozen file):
  tau_A = 1e-6 kWh (2.1, line 67); alpha 0.10 confirmatory on primary sites S06 S08 S12 S15, 0.05 secondary on the 8-site pool
  (4.1 lines 207-220; decision 2); gamma 0.05 / 0.02 (4.4 line 288); one-sided 95% CP, effective-n rule (option B) with
  DEFF = DEFF(m, 0, max(0.371, phi_dev)) (5.1 lines 370-375); two-way bootstrap: SAC seeds x circular moving-block bootstrap of
  site-days within site, block 7, 10,000 resamples, seed 20261224, same day indices for every arm, p = (1 + #{D* >= 0})/(B + 1)
  (5.2 lines 384-386); Holm over 8 (5.3 line 391); Bonferroni over 4 kappa cells, one-sided bounds at 1 - 0.05/4 (5.4 line
  396-397); margin m = 5% of mean LF fuel per site-day of the same kappa cell and stage (decision 3, line 600).

Readings where PROTOCOL is silent (each listed in RESULTS.md; where a reading could change a decision both are computed):
  R-a  DEFF block length m: primary reading m = n / (number of sites in the cell) (POWER.md 1: "per-site block m ~ 72 days"
       = 287/4); alternatives: exact unequal-block DEFF = sum_s m_s DEFF(m_s) / n, and m = largest site block.
  R-b  phi_dev: pooled within-site lag-1 autocorrelation of the ACI err series (per alpha, over the cell's site set), centred
       at each site's mean, on pairs of usable days that are consecutive calendar operating days (primary) or consecutive in
       the usable-day sequence (alternative). Both are reported; DEFF uses max(0.371, phi_dev).
  R-c  Q3 "rollout's observed AS count <= certificate's": primary = total AS run-days over the 20 SAC runs (identical to the
       observed Delta_r <= 0); alternative = count of site-days with an AS in any SAC run (union).
  R-d  The MBB runs over each site's usable-day sequence in calendar order (gaps between usable days are ignored).
  R-e  Unadjusted 95% intervals are two-sided percentile intervals (2.5, 97.5); "lower/upper bound" in the 5.3 classifier and
       "demonstrably above LF" use them; G uses the one-sided 95% lower bound of S_unsh as written in 2.1.
  R-f  MPC flag (5.6): share of solves with a time-limit hit or no incumbent > 5%, per kappa x MPC arm (aggregated over sites);
       per-site shares are reported too.
"""
import json
import math
import os
import pickle
import sys
from collections import OrderedDict

import numpy as np
from scipy import stats

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from labnum import Numbers  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "results", "raw")
TAB = os.path.join(ROOT, "analysis", "tables")
STAGE = "evaluation"
FROZEN_SHA = "694be8ffbbe1f2a2f812a44997b4cec5418e6278c86d18e04ba1d3ca890e2fae"
HELDOUT_SHA = "cc2cca5d99ec7b6cb52f3106c414102b9ed18d9f420a722e6fa6eab30f4d104b"   # PROTOCOL Deviations 2026-12-31
STAGE_SHA = {"evaluation": FROZEN_SHA, "heldout": HELDOUT_SHA}
SUF = {"evaluation": "eval", "heldout": "heldout"}
SUF_IN = {"evaluation": "evaluation", "heldout": "heldout"}
HELDOUT_CACHE = os.path.join(ROOT, "heldout", "sites_heldout_v3.pkl")
OUTAGE_CSV = os.path.join(ROOT, "analysis", "derived", "heldout_outage_days.csv")   # MUST-4 (audit/redteam_P6.md)
EXCLUDE_A_H = 1.0                          # censoring rule (a), PROTOCOL 5.6 line 415; experiments/data_prep.py:31

PRIMARY = ["S06", "S08", "S12", "S15"]
POOL_ADDED = ["S07", "S09", "S10", "S13"]
POOL = PRIMARY + POOL_ADDED
KAPPAS = [1.2, 1.0, 0.8, 0.4]            # 0.4 = kappa_low (checked against the C_/E_ cell names below)
D_LEVELS = [3, 6]
SEEDS = list(range(101, 111))
SEEDS5 = list(range(101, 106))
ALPHAS = [0.10, 0.05]
GAMMA = {0.10: 0.05, 0.05: 0.02}
TAU_A = 1e-6
CONF = 0.95
PHI_FLOOR = 0.371
B = 10_000
BLOCK = 7
BOOT_SEED = 20261224
HOLM_FW = 0.05
BONF_ALPHA, BONF_CELLS = 0.05, 4
BONF = 1 - BONF_ALPHA / BONF_CELLS
MARGIN_FRAC = 0.05
MPC_FLAG = 0.05
KNAME = {1.2: "KappaOneTwo", 1.0: "KappaOneZero", 0.8: "KappaZeroEight", 0.4: "KappaLow"}
MPC_EVAL_DAYS = 14                       # MPC on the first 14 evaluation days per primary site (PROTOCOL 8; G2 packet D3)
SNAME = {"S06": "SiteSix", "S07": "SiteSeven", "S08": "SiteEight", "S09": "SiteNine", "S10": "SiteTen",
         "S12": "SiteTwelve", "S13": "SiteThirteen", "S15": "SiteFifteen"}
ANAME = {0.10: "AlphaTen", 0.05: "AlphaFive"}
STNAME = {"evaluation": "Eval", "heldout": "Held"}

# Design constants the scored code uses: experiments/mgs/config.py (imported, not copied) and experiments/data_prep.py
# (read by name with ast, not executed). The analysis copies above are checked against them in design_check().
sys.path.insert(1, os.path.join(ROOT, "experiments"))
from mgs import config as MC  # noqa: E402


def _script_const(rel, name):
    import ast
    for node in ast.parse(open(os.path.join(ROOT, rel)).read()).body:
        if isinstance(node, ast.Assign):
            for t in node.targets:
                if isinstance(t, ast.Name) and t.id == name:
                    return ast.literal_eval(node.value)
    raise KeyError(f"{name} not found in {rel}")


def design_check():
    """The analysis constants must equal the ones the scored code ran with (no value is changed here)."""
    assert TAU_A == MC.TAU_A and ALPHAS == MC.ALPHAS and GAMMA == MC.GAMMA and D_LEVELS == MC.D_LEVELS
    assert SEEDS == MC.SAC_SEEDS and BOOT_SEED == MC.BOOT_SEED and PRIMARY == MC.PRIMARY and POOL_ADDED == MC.POOL_ADDED
    assert KAPPAS[:3] == MC.KAPPA_FIXED and MC.ETA_C == MC.ETA_D
    assert EXCLUDE_A_H == _script_const("experiments/data_prep.py", "EXCLUDE_H")


# ======================================================================================================== io helpers
def fnum(v):
    if v is None:
        return ""
    if isinstance(v, (bool, np.bool_)):
        return "TRUE" if v else "FALSE"
    if isinstance(v, (int, np.integer)):
        return str(int(v))
    if isinstance(v, (float, np.floating)):
        v = float(v)
        if math.isnan(v):
            return "NaN"
        if math.isinf(v):
            return "inf" if v > 0 else "-inf"
        return f"{v:.6g}"
    return str(v)


def tnum(v):
    if isinstance(v, (float, np.floating)) and not isinstance(v, bool):
        v = float(v)
        if math.isnan(v):
            return "--"
        if math.isinf(v):
            return "$\\infty$" if v > 0 else "$-\\infty$"
        return f"{v:.4g}"
    s = fnum(v)
    for a, b in (("\\", "\\textbackslash{}"), ("_", "\\_"), ("%", "\\%"), ("&", "\\&"), ("#", "\\#"), ("|", "$|$")):
        s = s.replace(a, b)
    return s


def write_table(name, rows, cols, caption):
    """rows: list of dicts. Writes analysis/tables/<name>.csv and .tex (same columns)."""
    os.makedirs(TAB, exist_ok=True)
    with open(os.path.join(TAB, name + ".csv"), "w") as f:
        f.write(",".join(cols) + "\n")
        for r in rows:
            f.write(",".join('"' + fnum(r.get(c)).replace('"', "'") + '"' if "," in fnum(r.get(c)) else fnum(r.get(c))
                             for c in cols) + "\n")
    with open(os.path.join(TAB, name + ".tex"), "w") as f:
        f.write(f"% GENERATED by analysis/analyse.py from results/raw ({STAGE} stage). Do not edit by hand.\n")
        f.write("\\begin{table*}[t]\\centering\\scriptsize\n")
        f.write(f"\\caption{{{tnum(caption)}}}\\label{{tab:{name.replace('_', '-')}}}\n")
        f.write("\\resizebox{\\textwidth}{!}{%\n\\begin{tabular}{" + "l" * len(cols) + "}\n\\toprule\n")
        f.write(" & ".join(tnum(c) for c in cols) + " \\\\\n\\midrule\n")
        for r in rows:
            f.write(" & ".join(tnum(r.get(c)) for c in cols) + " \\\\\n")
        f.write("\\bottomrule\n\\end{tabular}}\n\\end{table*}\n")


def protocol_lines(a, b, expect):
    """Verbatim PROTOCOL.md lines a..b (1-based, inclusive); asserts the first line starts with `expect`."""
    with open(os.path.join(ROOT, "PROTOCOL.md")) as f:
        L = f.read().split("\n")
    txt = "\n".join(L[a - 1:b])
    if not L[a - 1].lstrip().startswith(expect):
        raise RuntimeError(f"PROTOCOL.md:{a} no longer starts with {expect!r}; line numbers moved")
    return txt


# ======================================================================================================== statistics
def cp_upper(k, n, conf=CONF):
    if n <= 0:
        return float("nan")
    if k >= n:
        return 1.0
    return float(stats.beta.ppf(conf, k + 1, n - k))


def cp_lower(k, n, conf=CONF):
    if n <= 0:
        return float("nan")
    if k <= 0:
        return 0.0
    return float(stats.beta.ppf(1 - conf, k, n - k + 1))


def deff(m, phi):
    """PROTOCOL 4.5 / POWER.md 2.3: DEFF = 1 + (m - 1) rho + (1 - rho) 2 sum_{k<m} (1 - k/m) phi^k, rho = 0 (sites fixed).
    Same code as analysis/power.py deff()."""
    k = np.arange(1, int(round(m)))
    serial = 2 * np.sum((1 - k / m) * phi ** k) if phi > 0 else 0.0
    return float(1 + serial)


def deff_readings(ms, phi):
    n = sum(ms)
    ns = len([m for m in ms if m > 0])
    return OrderedDict(mean=deff(n / ns, phi),
                       exact=float(sum(m * deff(m, phi) for m in ms if m > 0) / n),
                       max=deff(max(ms), phi))


def q1_decide(k, n, D, a):
    ke, ne = k / D, n / D
    up, lo = cp_upper(ke, ne), cp_lower(ke, ne)
    return ("supported" if up <= a else "refuted" if lo > a else "inconclusive"), up, lo


def holm(pvals):
    """Holm step-down adjusted p-values (same order as input)."""
    p = np.asarray(pvals, float)
    o = np.argsort(p, kind="mergesort")
    m = len(p)
    adj = np.empty(m)
    run = 0.0
    for i, j in enumerate(o):
        run = max(run, min(1.0, (m - i) * p[j]))
        adj[j] = run
    return adj


def lag1_pooled(series_by_site, adjacent_by_site):
    """Pooled within-site lag-1 autocorrelation: sum_s sum_t (e_t - mu_s)(e_{t-1} - mu_s) over admitted pairs /
    sum_s sum_t (e_t - mu_s)^2 over all days."""
    num = den = 0.0
    npairs = 0
    for s, e in series_by_site.items():
        e = np.asarray(e, float)
        if len(e) == 0:
            continue
        z = e - e.mean()
        den += float(np.sum(z * z))
        adj = adjacent_by_site[s]
        for t in range(1, len(e)):
            if adj[t]:
                num += float(z[t] * z[t - 1]); npairs += 1
    return (num / den if den > 0 else float("nan")), npairs


# ======================================================================================================== loading
def arm_meta(arm):
    """'SAC103|cert_aci_0.10' -> (cls 'SAC', seed 103, tag 'cert_aci_0.10'); 'LF' -> ('LF', None, 'none')."""
    if "|" in arm:
        p, tag = arm.split("|", 1)
        if p.startswith("SAC"):
            return "SAC", int(p[3:]), tag
        return p, None, tag
    return arm, None, "none"


def load_all():
    E = {}          # (site, kappa, d) -> {arm: records}
    MAN = {}        # (site, kappa, d, arm) -> manifest extras
    shas = set()
    cells = sorted(c for c in os.listdir(RAW) if c.startswith(f"E_{STAGE}_"))
    for c in cells:
        parts = c.split("_")       # E evaluation S06 k0.4 d3
        site, kap, d = parts[2], float(parts[3][1:]), int(parts[4][1:])
        if not os.path.exists(os.path.join(RAW, c, "DONE.json")):
            raise RuntimeError(f"{c} has no DONE.json")
        arms = {}
        for fn in sorted(os.listdir(os.path.join(RAW, c))):
            if not fn.endswith(".json") or fn == "DONE.json":
                continue
            j = json.load(open(os.path.join(RAW, c, fn)))
            assert j["cell"]["site"] == site and j["cell"]["kappa"] == kap and j["cell"]["d"] == d
            arms[j["arm"]] = j["records"]
            man = j["manifest"]
            shas.add(man.get("code_sha256"))
            MAN[(site, kap, d, j["arm"])] = dict(mpc=man.get("mpc"), seconds=man.get("seconds"), days=man.get("days"))
        E[(site, kap, d)] = arms
    LV, LJ = {}, {}
    for s in POOL:
        for a in ALPHAS:
            cid = f"L_{STAGE}_{s}_a{a}"
            LV[(s, a)] = pickle.load(open(os.path.join(RAW, cid, "levels.pkl"), "rb"))
            LJ[(s, a)] = json.load(open(os.path.join(RAW, cid, "levels.json")))
    CT = {}
    for c in sorted(os.listdir(RAW)):
        if c.startswith("C_"):
            CT[c] = json.load(open(os.path.join(RAW, c, "ctune.json")))
    TR = {}
    for c in sorted(os.listdir(RAW)):
        if c.startswith("T_"):
            TR[c] = json.load(open(os.path.join(RAW, c, "run.json")))
    return E, MAN, shas, LV, LJ, CT, TR


# ======================================================================================================== main analysis
class Ctx:
    pass


def build(ctx):
    E, MAN, shas, LV, LJ, CT, TR = load_all()
    ctx.E, ctx.MAN, ctx.shas, ctx.LV, ctx.LJ, ctx.CT, ctx.TR = E, MAN, shas, LV, LJ, CT, TR
    ctx.anomalies = []
    kap_found = sorted({k for (_, k, _) in E})
    if kap_found != sorted(KAPPAS):
        raise RuntimeError(f"kappa cells found {kap_found} != {KAPPAS}")
    if shas != {STAGE_SHA[STAGE]}:
        ctx.anomalies.append(f"code_sha256 in manifests {sorted(map(str, shas))} differs from the frozen hash")
    # usable evaluation site-days per site: the ACI alpha 0.10 levels (policy-free, every usable day)
    ctx.days = {s: sorted(str(k) for k in LV[(s, 0.10)]["aci"].keys()) for s in POOL}
    # MPC: first 14 evaluation days per primary site; every held-out day (PROTOCOL 8; G2 packet D3)
    ctx.mpc_days = {s: (ctx.days[s][:MPC_EVAL_DAYS] if STAGE == "evaluation" else list(ctx.days[s])) for s in PRIMARY}
    # integrity: every arm on every expected day; field sanity
    for (s, k, d), arms in E.items():
        for arm, recs in arms.items():
            cls, seed, tag = arm_meta(arm)
            exp = ctx.mpc_days[s] if cls == "MPC" else ctx.days[s]
            got = [r["ds"] for r in recs]
            if got != exp:
                ctx.anomalies.append(f"{s} k{k} d{d} {arm}: day list differs from the evaluation days ({len(got)} vs {len(exp)})")
            for r in recs:
                if r["AS"] != int(r["A"] > TAU_A) or r["A"] < 0 or r["fuel_raw"] < -1e-9 or r["U"] < -1e-12 \
                        or not np.isfinite(r["fuel_adj"]):
                    ctx.anomalies.append(f"{s} k{k} d{d} {arm} {r['ds']}: impossible or inconsistent values")
                if tag.startswith("cert") and r["covered"] is None:
                    ctx.anomalies.append(f"{s} k{k} d{d} {arm} {r['ds']}: certified arm without a coverage flag")
    ctx.rec = {}
    for (s, k, d), arms in E.items():
        for arm, recs in arms.items():
            ctx.rec[(s, k, d, arm)] = {r["ds"]: r for r in recs}
    # expected arm inventory (PROTOCOL 4.1)
    for s in POOL:
        for k in KAPPAS:
            for d in D_LEVELS:
                arms = E.get((s, k, d))
                if arms is None:
                    ctx.anomalies.append(f"missing E cell {s} k{k} d{d}"); continue
                need = ["LF", "F"] + [f"SAC{x}|cert_aci_0.05" for x in SEEDS]
                if s in PRIMARY:
                    need += ["CC"] + [f"SAC{x}|{t}" for x in SEEDS for t in ("none", "cert_aci_0.10", f"roll_W{d+1}_0.10")]
                    need += [f"SAC{x}|{t}" for x in SEEDS5 for t in
                             ("cert_const_0.10", "cert_const_0.05", "cert_split_0.10", "cert_split_0.05",
                              f"roll_W{3*d}_0.10", f"roll_W{3*d}_0.05", f"roll_W{d+1}_0.05", "ffref")]
                    need += (["MPC|none"] if STAGE == "evaluation" else []) + ["MPC|cert_aci_0.10"] if d == 3 else ["never_on|cert_aci_0.10", "random|cert_aci_0.10"]
                miss = [a for a in need if a not in arms]
                if miss:
                    ctx.anomalies.append(f"{s} k{k} d{d}: missing arms {miss}")
    return ctx


def val(ctx, s, k, d, arm, ds, field):
    return ctx.rec[(s, k, d, arm)][ds][field]


# -------------------------------------------------------------------------------------------------------- bootstrap
def make_boot(ctx):
    """Index arrays shared by every arm and contrast in a resample (5.2). Order of draws from default_rng(20261224):
    SAC 10-seed indices (B, 10); 5-seed indices (B, 5); then per day set, in the order (all-days, S06 S08 S12 S15 S07 S09 S10
    S13), (MPC 14-day set, S06 S08 S12 S15): block starts (B, ceil(m/7)), circular blocks of 7, truncated to m."""
    rng = np.random.default_rng(BOOT_SEED)
    bt = Ctx()
    bt.seed10 = rng.integers(0, 10, size=(B, 10))
    bt.seed5 = rng.integers(0, 5, size=(B, 5))
    bt.idx = {}
    for setname, sites, dd in (("all", POOL, ctx.days), ("mpc", PRIMARY, ctx.mpc_days)):
        for s in sites:
            if setname == "mpc" and list(dd[s]) == list(ctx.days[s]):
                # held-out: MPC runs on every usable day, so it shares the all-days indices ("the same day indices for
                # every arm in a resample", 5.2; reading R-g); no extra draws
                bt.idx[(setname, s)] = bt.idx[("all", s)]
                continue
            m = len(dd[s])
            nb = -(-m // BLOCK)
            st = rng.integers(0, m, size=(B, nb))
            ix = ((st[:, :, None] + np.arange(BLOCK)[None, None, :]) % m).reshape(B, nb * BLOCK)[:, :m]
            bt.idx[(setname, s)] = ix
    return bt


def boot_mean(bt, X, setname, sites, seedidx=None):
    """X: {site: array (S, m_s)} of site-day values per seed (S = 1 for non-SAC). Returns (point, D* (B,)).
    Statistic = mean over resampled seeds of the mean over all resampled site-days (sites as strata)."""
    n = sum(X[s].shape[1] for s in sites)
    S = X[sites[0]].shape[0]
    tot = np.zeros((B, S))
    for s in sites:
        ix = bt.idx[(setname, s)]
        tot += X[s][:, ix].sum(axis=2).T
    M = tot / n
    if S == 1:
        Ds = M[:, 0]
    else:
        Ds = np.take_along_axis(M, seedidx, axis=1).mean(axis=1)
    point = float(sum(X[s].sum() for s in sites) / (n * S))
    return point, Ds


def pctl(Ds, q):
    return float(np.quantile(Ds, q))


# -------------------------------------------------------------------------------------------------------- matrices
def sac_matrix(ctx, k, tag_fn, field, seeds, sites, op=None):
    """{site: (S, m)} site-day value per seed, averaged over d. tag_fn(d) -> arm tag; op(rec_dict, ds) optional."""
    out = {}
    for s in sites:
        days = ctx.days[s]
        A = np.zeros((len(seeds), len(days)))
        for i, sd in enumerate(seeds):
            for d in D_LEVELS:
                arm = f"SAC{sd}|{tag_fn(d)}"
                R = ctx.rec[(s, k, d, arm)]
                A[i] += np.array([R[ds][field] for ds in days], float)
        out[s] = A / len(D_LEVELS)
    return out


def arm_vector(ctx, s, k, d, arm, field, days):
    R = ctx.rec[(s, k, d, arm)]
    return np.array([R[ds][field] for ds in days], float)


# ======================================================================================================== Q1
def phi_dev(ctx):
    rows = []
    res = {}
    for a, sites, label in ((0.10, PRIMARY, "primary"), (0.05, POOL, "pool8"), (0.10, POOL, "pool8"), (0.05, PRIMARY, "primary")):
        ser, adj_cal, adj_seq = {}, {}, {}
        for s in sites:
            lv = ctx.LV[(s, a)]["aci"]
            keys = sorted(lv.keys())
            ser[s] = [lv[x]["err"] for x in keys]
            adj_cal[s] = [False] + [((keys[t] - keys[t - 1]).days == 1 and (keys[t] - keys[t - 1]).seconds == 0)
                                    for t in range(1, len(keys))]
            adj_seq[s] = [False] + [True] * (len(keys) - 1)
        pc, npc = lag1_pooled(ser, adj_cal)
        ps, nps = lag1_pooled(ser, adj_seq)
        res[(a, label)] = (pc, ps)
        rows.append(dict(stage=STAGE, alpha=a, sites=label, n_days=sum(len(v) for v in ser.values()),
                         phi_dev_calendar_adjacent=pc, pairs_calendar=npc, phi_dev_sequence_adjacent=ps, pairs_sequence=nps,
                         phi_used=max(PHI_FLOOR, pc), phi_used_alt=max(PHI_FLOOR, ps),
                         role="used for Q1 DEFF" if (a, label) in ((0.10, "primary"), (0.05, "pool8")) else "descriptive"))
    ctx.phi = res
    return rows


def y_union(ctx, s, k, arms_by_d, days):
    """Y_delta = 1 if any listed run has A > tau_A; arms_by_d: {d: [arm names]}."""
    y = np.zeros(len(days), int)
    for d, arms in arms_by_d.items():
        for arm in arms:
            y = np.maximum(y, arm_vector(ctx, s, k, d, arm, "AS", days).astype(int))
    return y


def q1_cells(ctx):
    """List of Q1 cell specs: (role, kappa, cls, bound, alpha, sites, seeds)."""
    cells = []
    for k in KAPPAS:
        cells.append(("confirmatory", k, "SAC", "aci", 0.10, PRIMARY, SEEDS))
        cells.append(("confirmatory", k, "MPC", "aci", 0.10, PRIMARY, None))
    for k in KAPPAS:
        cells.append(("secondary (alpha 0.05, 8-site pool)", k, "SAC", "aci", 0.05, POOL, SEEDS))
    for k in KAPPAS:
        cells.append(("secondary (alpha 0.05, primary sites)", k, "SAC", "aci", 0.05, PRIMARY, SEEDS))
        for b in ("const", "split"):
            for a in ALPHAS:
                cells.append((f"secondary ({b}, seeds 101-105)", k, "SAC", b, a, PRIMARY, SEEDS5))
    return cells


def cell_y(ctx, spec):
    role, k, cls, b, a, sites, seeds = spec
    tag = f"cert_{b}_{a:.2f}"
    Y = {}
    for s in sites:
        if cls == "SAC":
            Y[s] = y_union(ctx, s, k, {d: [f"SAC{x}|{tag}" for x in seeds] for d in D_LEVELS}, ctx.days[s])
        else:
            Y[s] = y_union(ctx, s, k, {3: [f"MPC|{tag}"]}, ctx.mpc_days[s])
    return Y


def q1(ctx):
    rows, site_rows = [], []
    ctx.q1 = {}
    for spec in q1_cells(ctx):
        role, k, cls, b, a, sites, seeds = spec
        Y = cell_y(ctx, spec)
        ms = [len(Y[s]) for s in sites]
        kk, n = int(sum(Y[s].sum() for s in sites)), int(sum(ms))
        label = "primary" if sites == PRIMARY else "pool8"
        pc, ps = ctx.phi[(a, label)]          # phi_dev of the cell's own alpha and site set (reading R-b)
        phi = max(PHI_FLOOR, pc)
        phi_alt = max(PHI_FLOOR, ps)
        Dr = deff_readings(ms, phi)
        D = Dr["mean"]
        dec, up, lo = q1_decide(kk, n, D, a)
        decA_up, decA_lo = cp_upper(kk, n), cp_lower(kk, n)
        rawA = "refuted" if decA_lo > a else ("supported" if decA_up <= a else "inconclusive")
        alt = {}
        for nm, Dv in Dr.items():
            alt[nm] = q1_decide(kk, n, Dv, a)[0]
        alt["phi_seq"] = q1_decide(kk, n, deff_readings(ms, phi_alt)["mean"], a)[0]
        flip = len(set(alt.values()) | {dec}) > 1
        nruns = (len(seeds) * len(D_LEVELS)) if cls == "SAC" else 1
        row = OrderedDict(stage=STAGE, role=role, kappa=k, cls=cls, bound=b, alpha=a, sites=label, runs_in_union=nruns,
                          k=kk, n=n, rate=kk / n, raw_cp_upper=decA_up, raw_cp_lower=decA_lo, phi_used=phi, m_mean=n / len(sites),
                          deff=D, n_eff=n / D, k_eff=kk / D, eff_cp_upper=up, eff_cp_lower=lo, decision=dec,
                          raw_rule_A_decision=rawA, dec_deff_exact=alt["exact"], dec_deff_mmax=alt["max"],
                          dec_phi_sequence=alt["phi_seq"], reading_changes_decision=flip,
                          supportable_at_k0=cp_upper(0, n / D) <= a,
                          mpc_flag_5_6=(ctx.mpc_flag_k[(k, "MPC|cert_aci_0.10")] if cls == "MPC" else None))
        rows.append(row)
        ctx.q1[(role, k, cls, b, a)] = row
        # per-site counts + leave-one-site-out (5.1 line 374-375)
        if b == "aci" and (role.startswith("confirmatory") or role.startswith("secondary (alpha 0.05, 8-site")):
            loso_flip = False
            for s in sites:
                rest = [x for x in sites if x != s]
                k2 = int(sum(Y[x].sum() for x in rest)); n2 = int(sum(len(Y[x]) for x in rest))
                D2 = deff_readings([len(Y[x]) for x in rest], phi)["mean"]
                d2 = q1_decide(k2, n2, D2, a)[0]
                f = d2 != dec
                loso_flip |= f
                site_rows.append(OrderedDict(stage=STAGE, role=role, kappa=k, cls=cls, alpha=a, site=s,
                                             k_s=int(Y[s].sum()), n_s=len(Y[s]), loso_k=k2, loso_n=n2, loso_deff=D2,
                                             loso_decision=d2, full_decision=dec, flips=f))
            row["loso_flip"] = loso_flip
    return rows, site_rows


def clause2(ctx):
    cases, per_arm = [], {}
    for (s, k, d, arm), R in sorted(ctx.rec.items(), key=lambda x: (x[0][0], x[0][1], x[0][2], x[0][3])):
        cls, seed, tag = arm_meta(arm)
        if not tag.startswith("cert"):
            continue
        key = (cls if cls != "SAC" else "SAC", tag)
        pa = per_arm.setdefault(key, dict(arm_type=f"{cls}|{tag}", runs=0, site_days=0, covered_days=0, as_days=0,
                                          covered_as_days=0, r5_days=0))
        pa["runs"] += 1
        for ds, r in R.items():
            pa["site_days"] += 1
            pa["covered_days"] += int(bool(r["covered"]))
            pa["as_days"] += r["AS"]
            pa["r5_days"] += int(r["mode"] == "R5")
            if r["covered"] and r["A"] > TAU_A:
                pa["covered_as_days"] += 1
                if STAGE == "evaluation":
                    cases.append(OrderedDict(stage=STAGE, site=s, day=ds, kappa=k, d=d, arm=arm, A_kWh=r["A"], S=r["S"],
                                             q_used=r["q_used"], mode=r["mode"],
                                             step="not recorded in results (records hold day totals only)"))
                else:   # D2 option A: record-only trace fields (PROTOCOL Deviations 2026-12-31)
                    tp = r.get("trace_path")
                    cases.append(OrderedDict(stage=STAGE, site=s, day=ds, kappa=k, d=d, arm=arm, A_kWh=r["A"], S=r["S"],
                                             q_used=r["q_used"], mode=r["mode"], trace_steps=r.get("trace_steps"),
                                             trace_path=tp, trace_exists=bool(tp) and os.path.exists(
                                                 tp if os.path.isabs(tp) else os.path.join(ROOT, tp))))
    ctx.clause2_count = len(cases)
    ctx.clause2_cases = cases
    return cases, [per_arm[k] for k in sorted(per_arm)]


def per_run(ctx):
    rows = []
    for k in KAPPAS:
        for sd in SEEDS:
            for d in D_LEVELS:
                for a in ALPHAS:
                    sites = PRIMARY if a == 0.10 else POOL
                    kk = n = 0
                    for s in sites:
                        v = arm_vector(ctx, s, k, d, f"SAC{sd}|cert_aci_{a:.2f}", "AS", ctx.days[s])
                        kk += int(v.sum()); n += len(v)
                    rows.append(OrderedDict(stage=STAGE, kappa=k, run=f"SAC{sd}", d=d, alpha=a,
                                            sites="primary" if a == 0.10 else "pool8", k=kk, n=n, rate=kk / n,
                                            cp_lower_95=cp_lower(kk, n), cp_upper_95=cp_upper(kk, n)))
        for a in (0.10,):
            kk = n = 0
            for s in PRIMARY:
                v = arm_vector(ctx, s, k, 3, "MPC|cert_aci_0.10", "AS", ctx.mpc_days[s])
                kk += int(v.sum()); n += len(v)
            rows.append(OrderedDict(stage=STAGE, kappa=k, run="MPC", d=3, alpha=a, sites="primary (first 14 days)", k=kk,
                                    n=n, rate=kk / n, cp_lower_95=cp_lower(kk, n), cp_upper_95=cp_upper(kk, n)))
        for pol in ("never_on", "random"):
            kk = n = 0
            for s in PRIMARY:
                v = arm_vector(ctx, s, k, 6, f"{pol}|cert_aci_0.10", "AS", ctx.days[s])
                kk += int(v.sum()); n += len(v)
            rows.append(OrderedDict(stage=STAGE, kappa=k, run=pol, d=6, alpha=0.10, sites="primary", k=kk, n=n,
                                    rate=kk / n, cp_lower_95=cp_lower(kk, n), cp_upper_95=cp_upper(kk, n)))
    return rows


# ======================================================================================================== ACI, modes
def aci_tables(ctx):
    rows, mode_rows = [], []
    ctx.aci = {}
    for a in ALPHAS:
        g = GAMMA[a]
        tot = dict(n=0, err=0, miss=0)
        for s in POOL:
            lv = ctx.LV[(s, a)]["aci"]
            keys = sorted(lv.keys())
            # evaluation: alpha_1 = alpha on the first evaluation day; held-out: the recorded alpha_d1 (tables/aci_eval.csv)
            a1 = ctx.LJ[(s, a)]["alpha_first_day"] if STAGE == "evaluation" else ctx.alpha_d1[(s, a)]
            al = a1
            ok_modes = True
            for x in keys:
                e = lv[x]["err"]
                mode = lv[x]["mode"]
                exp = "R5" if 1 - al > 1 else ("R7" if 1 - al < 0 else "normal")
                ok_modes &= (exp == mode)
                al = al + g * (a - e)
            n = len(keys)
            err = sum(lv[x]["err"] for x in keys)
            qu = [0.0 if lv[x]["mode"] == "R7" else lv[x]["q"] for x in keys]
            miss = sum(int(lv[x]["S_sigma"] > q) for x, q in zip(keys, qu))
            ident = n * a + (a1 - al) / g
            tot["n"] += n; tot["err"] += err; tot["miss"] += miss
            row = OrderedDict(stage=STAGE, alpha=a, gamma=g, site=s, set="primary" if s in PRIMARY else "pool-added", n=n,
                              err_days=err, aci_err_rate=err / n, err_cp_lo=cp_lower(err, n, 0.975),
                              err_cp_hi=cp_upper(err, n, 0.975), miss_days=miss, issued_bound_miss_rate=miss / n,
                              miss_cp_lo=cp_lower(miss, n, 0.975), miss_cp_hi=cp_upper(miss, n, 0.975),
                              alpha_first_eval_day=a1, block_bound=a + (a1 + g) / (n * g),
                              prop41_bound_abs=(max(a1, 1 - a1) + g) / (n * g),
                              identity_sum_err=ident, identity_ok=abs(ident - err) < 1e-9, modes_consistent=ok_modes,
                              alpha_d1_heldout=al)
            if STAGE != "evaluation":
                ev = ctx.eval_aci[(s, a)]
                T, eT = ev["n"] + n, ev["err_days"] + err
                row.pop("alpha_d1_heldout")
                row.pop("prop41_bound_abs")
                row.update(alpha_d1_recorded=a1, alpha_after_block=al,
                           block_bound_holds=err / n <= a + (a1 + g) / (n * g) + 1e-12,
                           alldays_T=T, alldays_err_days=eT, alldays_err_rate=eT / T,
                           prop41_alldays_bound_abs=(max(ev["alpha_first_eval_day"], 1 - ev["alpha_first_eval_day"]) + g) / (T * g),
                           prop41_alldays_holds=abs(eT / T - a) <= (max(ev["alpha_first_eval_day"], 1 - ev["alpha_first_eval_day"]) + g) / (T * g) + 1e-12)
            rows.append(row)
            ctx.aci[(s, a)] = row
            md = OrderedDict(stage=STAGE, site=s, alpha=a)
            for b in ("aci", "split", "const"):
                lvb = ctx.LV[(s, a)][b]
                md[f"R5_{b}"] = sum(v["mode"] == "R5" for v in lvb.values())
                md[f"R7_{b}"] = sum(v["mode"] == "R7" for v in lvb.values())
            f3 = set()
            for (ss, k, d, arm), R in ctx.rec.items():
                cls, seed, tag = arm_meta(arm)
                if ss == s and tag.startswith("cert") and tag.endswith(f"{a:.2f}"):
                    for ds, r in R.items():
                        if r["f3_steps"] > 0:
                            f3.add(ds)
            md["F3_days_any_cert_arm"] = len(f3)
            md["n_days"] = len(ctx.days[s])
            mode_rows.append(md)
        for nm, sites in (("primary", PRIMARY), ("pool8", POOL)):
            n = sum(ctx.aci[(s, a)]["n"] for s in sites)
            e = sum(ctx.aci[(s, a)]["err_days"] for s in sites)
            mi = sum(ctx.aci[(s, a)]["miss_days"] for s in sites)
            rows.append(OrderedDict(stage=STAGE, alpha=a, gamma=g, site=f"pooled-{nm}", set=nm, n=n, err_days=e,
                                    aci_err_rate=e / n, err_cp_lo=cp_lower(e, n, 0.975), err_cp_hi=cp_upper(e, n, 0.975),
                                    miss_days=mi, issued_bound_miss_rate=mi / n, miss_cp_lo=cp_lower(mi, n, 0.975),
                                    miss_cp_hi=cp_upper(mi, n, 0.975)))
            ctx.aci[(nm, a)] = rows[-1]
    return rows, mode_rows


# ======================================================================================================== Q2
def lf_mean(ctx, k, sites, d_levels, days_map):
    v = [arm_vector(ctx, s, k, d, "LF", "fuel_adj", days_map[s]) for s in sites for d in d_levels]
    return float(np.mean(np.concatenate(v)))


def q2(ctx, bt):
    rows = []
    ctx.q2 = {}
    tests = []
    for k in KAPPAS:
        lf_all = lf_mean(ctx, k, PRIMARY, D_LEVELS, ctx.days)
        lf_mpc = lf_mean(ctx, k, PRIMARY, [3], ctx.mpc_days)
        for cls, shield in (("SAC", "cert_aci_0.10"), ("MPC", "cert_aci_0.10"), ("SAC", "none"), ("MPC", "none")):
            if cls == "MPC" and (PRIMARY[0], k, 3, f"MPC|{shield}") not in ctx.rec:
                continue        # "MPC unshielded exists on the evaluation stage only" (5.3, PROTOCOL.md:394)
            for field in ("fuel_adj", "fuel_raw"):
                if cls == "SAC":
                    X = {}
                    for s in PRIMARY:
                        days = ctx.days[s]
                        A = np.zeros((10, len(days)))
                        for i, sd in enumerate(SEEDS):
                            for d in D_LEVELS:
                                A[i] += arm_vector(ctx, s, k, d, f"SAC{sd}|{shield}", field, days) - \
                                    arm_vector(ctx, s, k, d, "LF", field, days)
                        X[s] = A / 2
                    pt, Ds = boot_mean(bt, X, "all", PRIMARY, bt.seed10)
                    per_seed = np.concatenate([X[s] for s in PRIMARY], axis=1).mean(axis=1)
                    tt = stats.ttest_1samp(per_seed, 0.0, alternative="less")
                    t_name, t_df = "t on per-seed means", len(per_seed) - 1
                    lfm, n = lf_all, sum(len(ctx.days[s]) for s in PRIMARY)
                else:
                    X = {s: (arm_vector(ctx, s, k, 3, f"MPC|{shield}", field, ctx.mpc_days[s]) -
                             arm_vector(ctx, s, k, 3, "LF", field, ctx.mpc_days[s]))[None, :] for s in PRIMARY}
                    pt, Ds = boot_mean(bt, X, "mpc", PRIMARY)
                    diffs = np.concatenate([X[s][0] for s in PRIMARY])
                    tt = stats.ttest_1samp(diffs, 0.0, alternative="less")
                    t_name, t_df = "paired t on site-days", len(diffs) - 1
                    lfm, n = lf_mpc, len(diffs)
                p_boot = (1 + int(np.sum(Ds >= 0))) / (B + 1)
                row = OrderedDict(stage=STAGE, kappa=k, cls=cls, shield=shield, fuel=field, n_site_days=n,
                                  mean_delta_L_per_day=pt, lf_mean_L_per_day=lfm, excess_pct_of_lf=100 * pt / lfm,
                                  cert_fuel_over_lf=(lfm + pt) / lfm,   # row arm mean fuel / LF mean (paired, same site-days)
                                  ci95_lo=pctl(Ds, 0.025), ci95_hi=pctl(Ds, 0.975), ub95_one_sided=pctl(Ds, 0.95),
                                  p_boot=p_boot, t_test=t_name, t_df=t_df, t_stat=float(tt.statistic),
                                  p_t=float(tt.pvalue),
                                  mpc_flag_5_6=(ctx.mpc_flag_k[(k, f"MPC|{shield}")] if cls == "MPC" else None))
                rows.append(row)
                ctx.q2[(k, cls, shield, field)] = (row, Ds)
                if shield == "cert_aci_0.10" and field == "fuel_adj":
                    tests.append(row)
    # Holm over the 8 confirmatory tests (2 classes x 4 kappa), bootstrap p; Holm on the t p-values for the comparison
    adj = holm([r["p_boot"] for r in tests])
    adj_t = holm([r["p_t"] for r in tests])
    for r, pa, pt_ in zip(tests, adj, adj_t):
        r["holm_p"] = float(pa); r["holm_sig"] = bool(pa <= HOLM_FW)
        r["holm_p_t"] = float(pt_); r["t_holm_sig"] = bool(pt_ <= HOLM_FW)
        r["disagree_boot_vs_t"] = r["holm_sig"] != r["t_holm_sig"]
        r["demonstrably_above_lf"] = bool(r["ci95_lo"] > 0)
        r["role"] = "confirmatory (Holm family of 8)"
    for r in rows:
        r.setdefault("role", "descriptive (classifier input or unadjusted fuel)")
    # per-kappa decision
    ctx.q2dec = {}
    for k in KAPPAS:
        sig = [r["cls"] for r in tests if r["kappa"] == k and r["holm_sig"]]
        ctx.q2dec[k] = ("supported" if sig else "refuted", sig)
    for r in tests:
        dk = ctx.q2dec[r["kappa"]]
        r["kappa_decision"] = dk[0]
    return rows


def classifier(ctx):
    rows = []
    for k in KAPPAS:
        c = {}
        for cls in ("SAC", "MPC"):
            for sh in ("none", "cert_aci_0.10"):
                if (k, cls, sh, "fuel_adj") in ctx.q2:
                    c[(cls, sh)] = ctx.q2[(k, cls, sh, "fuel_adj")]
        costly = []
        for cls in ("SAC", "MPC"):
            if (cls, "none") not in c:
                continue
            un, ce = c[(cls, "none")][0], c[(cls, "cert_aci_0.10")][0]
            if un["ci95_hi"] < 0 and ce["ci95_lo"] > 0:
                costly.append(cls)
        poor = c[("SAC", "none")][0]["ci95_lo"] >= 0 and c[("MPC", "cert_aci_0.10")][0]["ci95_hi"] < 0
        lab = ("certificate costly (" + ", ".join(costly) + ")") if costly else ""
        if poor:
            lab = (lab + "; " if lab else "") + "policy poor"
        lab = lab or "unclassified"
        if ("MPC", "none") not in c:
            lab += " (MPC 'certificate costly' not computable: no unshielded MPC arm at this stage)"
        row = OrderedDict(stage=STAGE, kappa=k, classifier=lab,
                          mpc_flag_5_6=ctx.mpc_flag_k.get((k, "MPC|none"), False) or ctx.mpc_flag_k[(k, "MPC|cert_aci_0.10")])
        for cls in ("SAC", "MPC"):
            if (cls, "none") not in c:
                ce = c[(cls, "cert_aci_0.10")]
                for f_ in ("unsh_delta", "unsh_ci_lo", "unsh_ci_hi"):
                    row[f"{cls}_{f_}"] = None
                row[f"{cls}_cert_delta"] = ce[0]["mean_delta_L_per_day"]
                row[f"{cls}_cert_ci_lo"] = ce[0]["ci95_lo"]; row[f"{cls}_cert_ci_hi"] = ce[0]["ci95_hi"]
                row[f"{cls}_S_unsh_lb95"] = None; row[f"{cls}_G"] = None; row[f"{cls}_G_defined"] = None
                continue
            un, ce = c[(cls, "none")], c[(cls, "cert_aci_0.10")]
            row[f"{cls}_unsh_delta"] = un[0]["mean_delta_L_per_day"]
            row[f"{cls}_unsh_ci_lo"] = un[0]["ci95_lo"]; row[f"{cls}_unsh_ci_hi"] = un[0]["ci95_hi"]
            row[f"{cls}_cert_delta"] = ce[0]["mean_delta_L_per_day"]
            row[f"{cls}_cert_ci_lo"] = ce[0]["ci95_lo"]; row[f"{cls}_cert_ci_hi"] = ce[0]["ci95_hi"]
            S_un = -un[0]["mean_delta_L_per_day"]; S_sh = -ce[0]["mean_delta_L_per_day"]
            lb_S_un = -pctl(un[1], 0.95)            # one-sided 95% lower bound of S_unsh = -(95th pct of Delta_unsh)
            row[f"{cls}_S_unsh_lb95"] = lb_S_un
            row[f"{cls}_G"] = ((S_un - S_sh) / S_un) if lb_S_un > 0 else None
            row[f"{cls}_G_defined"] = bool(lb_S_un > 0)
        rows.append(row)
    return rows


# ======================================================================================================== Q3
def q3_contrast(ctx, bt, k, cert_tag, roll_tag_fn, seeds, seedidx, cert_tag_fn=None):
    """Delta_r = mean(share_roll - share_cert); Delta_F = mean(F_cert - F_roll), SAC pooled over d, primary sites."""
    ctf = cert_tag_fn or (lambda d: cert_tag)
    Xr, Xf = {}, {}
    cnt = dict(cert_rundays=0, roll_rundays=0, cert_union=0, roll_union=0)
    mcn = {}
    for s in PRIMARY:
        days = ctx.days[s]
        R = np.zeros((len(seeds), len(days))); Fd = np.zeros_like(R)
        uc = np.zeros(len(days), int); ur = np.zeros(len(days), int)
        for i, sd in enumerate(seeds):
            for d in D_LEVELS:
                ac = arm_vector(ctx, s, k, d, f"SAC{sd}|{ctf(d)}", "AS", days)
                ar = arm_vector(ctx, s, k, d, f"SAC{sd}|{roll_tag_fn(d)}", "AS", days)
                fc = arm_vector(ctx, s, k, d, f"SAC{sd}|{ctf(d)}", "fuel_adj", days)
                fr = arm_vector(ctx, s, k, d, f"SAC{sd}|{roll_tag_fn(d)}", "fuel_adj", days)
                R[i] += ar - ac; Fd[i] += fc - fr
                cnt["cert_rundays"] += int(ac.sum()); cnt["roll_rundays"] += int(ar.sum())
                uc = np.maximum(uc, ac.astype(int)); ur = np.maximum(ur, ar.astype(int))
                m = mcn.setdefault(sd, [0, 0])
                m[0] += int(np.sum((ar == 1) & (ac == 0))); m[1] += int(np.sum((ac == 1) & (ar == 0)))
        Xr[s] = R / 2; Xf[s] = Fd / 2
        cnt["cert_union"] += int(uc.sum()); cnt["roll_union"] += int(ur.sum())
    zero_both = cnt["cert_rundays"] == 0 and cnt["roll_rundays"] == 0
    pr, Dr = boot_mean(bt, Xr, "all", PRIMARY, seedidx)
    pf, Df = boot_mean(bt, Xf, "all", PRIMARY, seedidx)
    lo_q, hi_q = 1 - BONF, BONF
    if zero_both:
        lb_r = ub_r = 0.0; pr = 0.0
    else:
        lb_r, ub_r = pctl(Dr, lo_q), pctl(Dr, hi_q)
    ub_f = pctl(Df, hi_q)                  # UB(F_cert - F_roll)
    ub_rf = -pctl(Df, lo_q)                # UB(F_roll - F_cert)
    lf = lf_mean(ctx, k, PRIMARY, D_LEVELS, ctx.days)
    M = MARGIN_FRAC * lf
    as_better = lb_r > 0
    out = OrderedDict(kappa=k, cell="kappa < 1" if k < 1 else "kappa >= 1", n_site_days=sum(len(ctx.days[s]) for s in PRIMARY),
                      runs=len(seeds) * 2, cert_as_rundays=cnt["cert_rundays"], roll_as_rundays=cnt["roll_rundays"],
                      cert_as_union_days=cnt["cert_union"], roll_as_union_days=cnt["roll_union"],
                      delta_r=pr, lb_delta_r=lb_r, ub_delta_r=ub_r, delta_F_cert_minus_roll=pf, ub_Fcert_minus_Froll=ub_f,
                      ub_Froll_minus_Fcert=ub_rf, lf_mean=lf, margin_M=M, margin_pct_lf=100 * MARGIN_FRAC,
                      as_better=as_better)
    sup = as_better and ub_f < M
    ref_primary = (cnt["roll_rundays"] <= cnt["cert_rundays"]) and ub_rf < -M
    ref_union = (cnt["roll_union"] <= cnt["cert_union"]) and ub_rf < -M
    if k < 1:
        dec = "supported" if sup else ("refuted" if ref_primary else "inconclusive / trade-off")
        dec_u = "supported" if sup else ("refuted" if ref_union else "inconclusive / trade-off")
    else:
        dec = '"only where" refuted' if sup else '"only where" stands (no advantage detected)'
        dec_u = dec
    out["fuel_within_margin"] = ub_f < M
    out["rollout_cheaper_beyond_margin"] = ub_rf < -M
    out["rollout_count_le_cert"] = cnt["roll_rundays"] <= cnt["cert_rundays"]
    out["decision"] = dec
    out["decision_union_count_reading"] = dec_u
    out["reading_changes_decision"] = dec != dec_u
    # MDD (descriptive): AS via exact McNemar power 0.8 at a = 0.0125, p01 = observed cert union rate; fuel via bootstrap SE
    se_f = float(np.std(Df, ddof=1))
    out["mdd_fuel_L"] = (stats.norm.ppf(BONF) + stats.norm.ppf(0.8)) * se_f
    out["mdd_fuel_pct_lf"] = 100 * out["mdd_fuel_L"] / lf
    out["mdd_as_share"] = mdd_as(out["n_site_days"], cnt["cert_union"] / out["n_site_days"])
    return out, mcn


_PW = []


def mdd_as(n, p01):
    """Smallest Delta_r detectable with power 0.8 by the exact one-sided McNemar at 0.05/4 (analysis/power.py)."""
    if not _PW:
        import contextlib, importlib.util, io
        spec = importlib.util.spec_from_file_location("power", os.path.join(ROOT, "analysis", "power.py"))
        mod = importlib.util.module_from_spec(spec)
        with contextlib.redirect_stdout(io.StringIO()):
            spec.loader.exec_module(mod)
        _PW.append(mod)
    pw = _PW[0]
    for dd in np.arange(0.001, 0.5, 0.001):
        if pw.mcnemar_power(n, p01 + dd, p01, 0.05 / 4) >= 0.8:
            return float(round(dd, 3))
    return float("nan")


def q3(ctx, bt):
    rows, sec, mc = [], [], []
    ctx.q3 = {}
    for k in KAPPAS:
        out, mcn = q3_contrast(ctx, bt, k, "cert_aci_0.10", lambda d: f"roll_W{d+1}_0.10", SEEDS, bt.seed10)
        out = OrderedDict([("stage", STAGE), ("role", "confirmatory (Bonferroni over 4 kappa cells)")] + list(out.items()))
        rows.append(out)
        ctx.q3[k] = out
        for sd, (b_, c_) in sorted(mcn.items()):
            p = float(stats.binom.sf(b_ - 1, b_ + c_, 0.5)) if b_ + c_ > 0 else 1.0
            mc.append(OrderedDict(stage=STAGE, kappa=k, seed=sd, contrast="cert_aci_0.10 vs roll_W(d+1)_0.10",
                                  roll_only_AS=b_, cert_only_AS=c_, p_one_sided=p, sig_at_0125=p <= 0.05 / 4))
        for nm, ct, rt, ctf in (("W = 3d (alpha 0.10), seeds 101-105", "cert_aci_0.10", lambda d: f"roll_W{3*d}_0.10", None),
                                ("alpha 0.05 (W = d + 1), seeds 101-105", "cert_aci_0.05", lambda d: f"roll_W{d+1}_0.05", None),
                                ("reference full-window shield (ffref, c = 1) vs cert, seeds 101-105", "cert_aci_0.10",
                                 lambda d: "ffref", None)):
            o, _ = q3_contrast(ctx, bt, k, ct, rt, SEEDS5, bt.seed5, ctf)
            sec.append(OrderedDict([("stage", STAGE), ("role", "secondary: " + nm)] + list(o.items())))
    # rates against alpha with CP intervals (secondary)
    rates = []
    for k in KAPPAS:
        for tagf, nm in ((lambda d: "cert_aci_0.10", "cert_aci_0.10"), (lambda d: f"roll_W{d+1}_0.10", "roll_W(d+1)_0.10")):
            kk = n = 0
            for s in PRIMARY:
                y = y_union(ctx, s, k, {d: [f"SAC{x}|{tagf(d)}" for x in SEEDS] for d in D_LEVELS}, ctx.days[s])
                kk += int(y.sum()); n += len(y)
            rates.append(OrderedDict(stage=STAGE, kappa=k, arm=nm, union_runs=20, k=kk, n=n, rate=kk / n,
                                     cp_lower_95=cp_lower(kk, n), cp_upper_95=cp_upper(kk, n), alpha=0.10,
                                     upper_le_alpha=cp_upper(kk, n) <= 0.10))
    return rows, sec, mc, rates


# ======================================================================================================== other tables
def mpc_table(ctx):
    rows = []
    for k in KAPPAS:
        for arm in ("MPC|none", "MPC|cert_aci_0.10"):
            if (PRIMARY[0], k, 3, arm) not in ctx.MAN:
                continue
            T = dict(solves=0, lim=0, noinc=0)
            for s in PRIMARY:
                m = ctx.MAN[(s, k, 3, arm)]["mpc"]
                r = OrderedDict(stage=STAGE, kappa=k, arm=arm, site=s, solves=m["solves"], timeouts=m["limit_hits"],
                                no_incumbent_or_infeasible=m["no_incumbent"],
                                share=(m["limit_hits"] + m["no_incumbent"]) / m["solves"])
                r["flag_gt_5pct"] = r["share"] > MPC_FLAG
                rows.append(r)
                T["solves"] += m["solves"]; T["lim"] += m["limit_hits"]; T["noinc"] += m["no_incumbent"]
            sh = (T["lim"] + T["noinc"]) / T["solves"]
            rows.append(OrderedDict(stage=STAGE, kappa=k, arm=arm, site="all primary", solves=T["solves"], timeouts=T["lim"],
                                    no_incumbent_or_infeasible=T["noinc"], share=sh, flag_gt_5pct=sh > MPC_FLAG))
    ctx.mpc_flags = [r for r in rows if r["flag_gt_5pct"]]
    ctx.mpc_flag_k = {(r["kappa"], r["arm"]): r["flag_gt_5pct"] for r in rows if r["site"] == "all primary"}
    return rows


def training_table(ctx):
    rows = []
    valid = {}
    for cid, j in sorted(ctx.TR.items()):
        c = j["cell"]
        ok = j["seed_used"] is not None
        valid[(c["kappa"], c["d"])] = valid.get((c["kappa"], c["d"]), 0) + int(ok)
        for f in j["failures"]:
            rows.append(OrderedDict(stage="training", cell=cid, kappa=c["kappa"], d=c["d"], seed=c["seed"],
                                    attempt=f["attempt"], attempt_seed=f["seed"], seed_used=j["seed_used"],
                                    note="training failure"))
        if ok and j["seed_used"] != c["seed"]:
            rows.append(OrderedDict(stage="training", cell=cid, kappa=c["kappa"], d=c["d"], seed=c["seed"],
                                    seed_used=j["seed_used"], note="reserve seed used"))
    ins = []
    for (k, d), v in sorted(valid.items()):
        ins.append(OrderedDict(kappa=k, d=d, valid_policies=v, of=10, insufficient=v < 8))
    ctx.train_failures = len(rows)
    ctx.insufficient = [r for r in ins if r["insufficient"]]
    if not rows:
        rows.append(OrderedDict(stage="training", cell="(none)", note=f"0 training failures in {len(ctx.TR)} cells; "
                                "0 reserve seeds used"))
    return rows, ins


def ctune_table(ctx):
    rows = []
    for cid, j in sorted(ctx.CT.items()):
        c = j["cell"]
        rows.append(OrderedDict(kappa=c["kappa"], d=c["d"], W=c["W"], alpha=c["alpha"], c=j["c"],
                                none_qualified=j["none_qualified"], tried=len(j["tried"]),
                                tune_Y_rate=j["tried"][-1]["rate"] if j["tried"] else None))
    return rows


def nekoei_table(ctx):
    rows = []
    types = OrderedDict()
    for (s, k, d, arm) in ctx.rec:
        if s not in PRIMARY:
            continue
        cls, seed, tag = arm_meta(arm)
        key = f"{cls}|{tag}".replace(f"W{d+1}_", "W(d+1)_").replace(f"W{3*d}_", "W(3d)_")
        types.setdefault((k, key), []).append((s, d, arm))
    for (k, key), lst in sorted(types.items()):
        for wn in ("d+1", "3d"):
            steps = safe = days = 0
            for s, d, arm in lst:
                W = d + 1 if wn == "d+1" else 3 * d
                for r in ctx.rec[(s, k, d, arm)].values():
                    steps += r[f"nekoei_W{W}_steps"]; safe += r[f"nekoei_W{W}_day_safe"]; days += 1
            rows.append(OrderedDict(stage=STAGE, kappa=k, arm_type=key, W=wn, runs=len(lst), run_days=days,
                                    share_steps_W_recoverable=steps / (288 * days), share_days_short_window_safe=safe / days))
    return rows


def q4_tables(ctx, bt):
    """Secondary / exploratory (5.5): bound types, err by month, coverage, fuel by bound type, cross-day, starts,
    interventions, compute time."""
    bt_rows, month_rows, misc = [], [], []
    for a in ALPHAS:
        for b in ("const", "split", "aci"):
            n = e = 0
            for s in PRIMARY:
                lv = ctx.LV[(s, a)][b]
                n += len(lv); e += sum(v["err"] for v in lv.values())
            months = {}
            for s in PRIMARY:
                for x, v in ctx.LV[(s, a)][b].items():
                    mo = str(x)[:7]
                    t = months.setdefault(mo, [0, 0]); t[0] += v["err"]; t[1] += 1
            for mo, (ee, nn) in sorted(months.items()):
                month_rows.append(OrderedDict(label="SECONDARY", stage=STAGE, alpha=a, bound=b, month=mo, n=nn,
                                              err_days=ee, err_rate=ee / nn))
            cov_w, cov_s, ndd = [], [], 0
            for k in KAPPAS:
                for s in PRIMARY:
                    for d in D_LEVELS:
                        for sd in SEEDS5:
                            for r in ctx.rec[(s, k, d, f"SAC{sd}|cert_{b}_{a:.2f}")].values():
                                cov_w.append(int(bool(r["covered"])))
                                if r["cov_step_share"] is not None:
                                    cov_s.append(r["cov_step_share"])
            fuel = {}
            for k in KAPPAS:
                X = {}
                for s in PRIMARY:
                    days = ctx.days[s]
                    A = np.zeros((5, len(days)))
                    for i, sd in enumerate(SEEDS5):
                        for d in D_LEVELS:
                            A[i] += arm_vector(ctx, s, k, d, f"SAC{sd}|cert_{b}_{a:.2f}", "fuel_adj", days) - \
                                arm_vector(ctx, s, k, d, "LF", "fuel_adj", days)
                    X[s] = A / 2
                pt, Ds = boot_mean(bt, X, "all", PRIMARY, bt.seed5)
                fuel[k] = (pt, pctl(Ds, 0.025), pctl(Ds, 0.975))
            row = OrderedDict(label="SECONDARY", stage=STAGE, alpha=a, bound=b, policy_free_n=n, err_days=e,
                              err_rate=e / n, err_cp_lo=cp_lower(e, n, 0.975), err_cp_hi=cp_upper(e, n, 0.975),
                              window_coverage_share=float(np.mean(cov_w)), step_coverage_share=float(np.mean(cov_s)))
            for k in KAPPAS:
                row[f"dF_vs_LF_k{k}"] = fuel[k][0]; row[f"dF_lo_k{k}"] = fuel[k][1]; row[f"dF_hi_k{k}"] = fuel[k][2]
            bt_rows.append(row)
    # descriptive per arm type (primary sites): starts, interventions, forced, cross-day, compute time per decision
    types = OrderedDict()
    for (s, k, d, arm) in ctx.rec:
        if s not in PRIMARY:
            continue
        cls, seed, tag = arm_meta(arm)
        key = f"{cls}|{tag}".replace(f"W{d+1}_", "W(d+1)_").replace(f"W{3*d}_", "W(3d)_")
        types.setdefault((k, key), []).append((s, d, arm))
    for (k, key), lst in sorted(types.items()):
        st, iv, fo, fa, sd_, uh, ct, fu = [], [], [], [], [], [], [], []
        for s, d, arm in lst:
            for r in ctx.rec[(s, k, d, arm)].values():
                st.append(r["starts"]); iv.append(r["interventions"] / 288); fo.append(r["forced"])
                fa.append(r["forced_after_first"]); sd_.append(r["soc_deficit_vs_F0"]); uh.append(r["U"] - r["U_Frun"])
                ct.append(r["ctl_time_s"] / 288); fu.append(r["fuel_adj"])
        misc.append(OrderedDict(label="EXPLORATORY", stage=STAGE, kappa=k, arm_type=key, run_days=len(st),
                                mean_fuel_adj=float(np.mean(fu)), mean_starts=float(np.mean(st)),
                                intervention_share=float(np.mean(iv)), mean_forced_steps=float(np.mean(fo)),
                                forced_after_first_total=int(np.sum(fa)), mean_soc_deficit_vs_F0_kWh=float(np.mean(sd_)),
                                mean_U_minus_U_Frun_kWh=float(np.mean(uh)),
                                ctl_s_per_decision_median=float(np.median(ct)),
                                ctl_s_per_decision_p99=float(np.quantile(ct, 0.99))))
    # secondary sites (exploratory): cert_aci_0.05 union Y per added site and kappa
    sec_sites = []
    for k in KAPPAS:
        for s in POOL_ADDED:
            y = y_union(ctx, s, k, {d: [f"SAC{x}|cert_aci_0.05" for x in SEEDS] for d in D_LEVELS}, ctx.days[s])
            sec_sites.append(OrderedDict(label="EXPLORATORY", stage=STAGE, kappa=k, site=s, k=int(y.sum()), n=len(y),
                                         rate=float(y.mean()), cp_upper_95=cp_upper(int(y.sum()), len(y))))
    return bt_rows, month_rows, misc, sec_sites


# ======================================================================================================== reports
def set_stage(stage):
    global STAGE
    STAGE = stage


def nm(name):
    """Table name for the current stage: '<base>_eval...' -> '<base>_heldout...' on the held-out stage."""
    return name if STAGE == "evaluation" else name.replace("_eval", "_" + SUF[STAGE], 1)


def cap(text):
    if STAGE == "evaluation":
        return text
    return (text.replace("(evaluation stage)", "(held-out stage)").replace("Evaluation stage", "Held-out stage")
            .replace("evaluation stage", "held-out stage"))


def run(stage="evaluation", ctx_e=None):
    set_stage(stage)
    ctx = Ctx()
    if stage != "evaluation":
        # fixed before G2 on the evaluation stage: phi_dev (5.1 "computed before G2"), alpha_d1 (aci_eval.csv), n per ACI site
        ctx.phi = ctx_e.phi
        ctx.alpha_d1 = {(s, a): ctx_e.aci[(s, a)]["alpha_d1_heldout"] for s in POOL for a in ALPHAS}
        ctx.eval_aci = ctx_e.aci
    ctx = build(ctx)
    bt = make_boot(ctx)
    mpc_rows = mpc_table(ctx)
    if stage == "evaluation":
        phi_rows = phi_dev(ctx)
    else:
        phi_rows = [OrderedDict(stage=STAGE, alpha=r["alpha"], sites=r["sites"], phi_used=r["phi_used"],
                                phi_dev_calendar_adjacent_evaluation=r["phi_dev_calendar_adjacent"],
                                source="fixed before G2 on the evaluation stage (tables/phi_dev_eval.csv); not re-estimated "
                                       "on held-out data (5.1)", role=r["role"]) for r in ctx_e.tables["phi"]]
    q1_rows, q1_site_rows = q1(ctx)
    c2_cases, c2_arms = clause2(ctx)
    pr_rows = per_run(ctx)
    aci_rows, mode_rows = aci_tables(ctx)
    q2_rows = q2(ctx, bt)
    cl_rows = classifier(ctx)
    q3_rows, q3_sec, q3_mc, q3_rates = q3(ctx, bt)
    if stage == "evaluation":
        tr_rows, ins_rows = training_table(ctx)
        ct_rows = ctune_table(ctx)
    else:
        tr_rows = ins_rows = ct_rows = None     # design inputs shared by both stages: tables/*_eval.csv
    nk_rows = nekoei_table(ctx)
    q4_bt, q4_month, q4_misc, q4_sites = q4_tables(ctx, bt)

    def W(name, rows, cols, caption):
        write_table(nm(name), rows, cols, cap(caption))
    W("phi_dev_eval", phi_rows, list(phi_rows[0].keys()),
      "Evaluation stage: pooled within-site lag-1 autocorrelation of the ACI err series (phi_dev) and the phi used in DEFF")
    cols = list(q1_rows[0].keys()) + ["loso_flip"]
    W("q1_eval", q1_rows, cols, "Q1 (evaluation stage): day-level avoidable-shortfall rate per kappa x class x alpha; "
      "raw and effective-n one-sided 95% CP bounds and decision (option B)")
    W("q1_eval_sites", q1_site_rows, list(q1_site_rows[0].keys()),
      "Q1 (evaluation stage): per-site k_s/n_s and leave-one-site-out decision with flip flag")
    if c2_cases:
        W("q1_eval_clause2_cases", c2_cases, list(c2_cases[0].keys()), "Q1 clause 2 (evaluation stage): covered-day shortfalls")
    else:
        W("q1_eval_clause2_cases", [OrderedDict(stage=STAGE, count=0, note="0 covered site-days with A > tau_A over every "
                                                "certified arm (all bound types, both alpha, all kappa, d, inner policies "
                                                "incl. never_on and random, all 8 sites)")],
          ["stage", "count", "note"], "Q1 clause 2 (evaluation stage): covered-day shortfall list (explicit zero count)")
    W("q1_eval_clause2_arms", c2_arms, list(c2_arms[0].keys()),
      "Q1 clause 2 (evaluation stage): run-days checked per certified arm type")
    W("q1_eval_perrun", pr_rows, list(pr_rows[0].keys()), "Q1 secondary (evaluation stage): per-run AS rates with CP bounds")
    W("aci_eval", aci_rows, list(aci_rows[0].keys()) if "alpha_d1_heldout" in aci_rows[0] else list(aci_rows[0].keys()),
      "ACI err rate and issued-bound miss rate (separate quantities), block bound, Prop. 4.1 bound, alpha_d1 (evaluation stage)")
    W("modes_eval", mode_rows, list(mode_rows[0].keys()), "R5 / R7 / F3 day counts per site, stage and alpha")
    q2cols = ["stage", "role", "kappa", "cls", "shield", "fuel", "n_site_days", "mean_delta_L_per_day", "lf_mean_L_per_day",
              "excess_pct_of_lf", "cert_fuel_over_lf", "ci95_lo", "ci95_hi", "ub95_one_sided", "p_boot", "holm_p", "holm_sig", "t_test", "t_df", "t_stat",
              "p_t", "holm_p_t", "t_holm_sig", "disagree_boot_vs_t", "demonstrably_above_lf", "kappa_decision", "mpc_flag_5_6"]
    W("q2_eval", q2_rows, q2cols, "Q2 (evaluation stage): certified fuel minus load-following, two-way bootstrap, Holm over 8")
    W("q2_eval_classifier", cl_rows, list(cl_rows[0].keys()), "Q2 classifier and give-back G (evaluation stage, descriptive)")
    W("q3_eval", q3_rows, list(q3_rows[0].keys()), "Q3 (evaluation stage): certificate ACI alpha 0.10 vs rollout W = d + 1, "
      "SAC 10 seeds pooled over d, one-sided bounds at 1 - 0.05/4, decision table")
    W("q3_eval_secondary", q3_sec, list(q3_sec[0].keys()), "Q3 secondary contrasts (evaluation stage)")
    W("q3_eval_mcnemar", q3_mc, list(q3_mc[0].keys()), "Q3 (evaluation stage): exact one-sided McNemar per seed")
    W("q3_eval_rates", q3_rates, list(q3_rates[0].keys()), "Q3 secondary: certificate and rollout union rates against alpha")
    W("mpc_eval", mpc_rows, list(mpc_rows[0].keys()), "CE-MPC time-limit and no-incumbent counts per cell, >5% flag")
    if stage == "evaluation":
        W("training_eval", tr_rows, list(OrderedDict.fromkeys(k for r in tr_rows for k in r)),
          "SAC training failures (5.6)")
        W("training_cells_eval", ins_rows, list(ins_rows[0].keys()),
          "Valid SAC policies per (kappa, d) cell; insufficient if < 8")
        W("ctune_eval", ct_rows, list(ct_rows[0].keys()),
          "Rollout coefficient c selected per (kappa, d, W, alpha) (design input)")
    W("nekoei_eval", nk_rows, list(nk_rows[0].keys()), "SECONDARY: Nekoei short-window recoverability per arm type")
    W("q4_eval_bounds", q4_bt, list(q4_bt[0].keys()), "SECONDARY Q4: bound types (err, coverage, fuel vs LF)")
    W("q4_eval_err_month", q4_month, list(q4_month[0].keys()), "SECONDARY Q4: policy-free err rate by month and bound type")
    W("q4_eval_arms", q4_misc, list(q4_misc[0].keys()), "EXPLORATORY: starts, interventions, cross-day harm, compute time")
    W("q4_eval_secondary_sites", q4_sites, list(q4_sites[0].keys()), "EXPLORATORY: secondary (pool-added) sites")

    ctx.tables = dict(q1=q1_rows, q1s=q1_site_rows, q2=q2_rows, cl=cl_rows, q3=q3_rows, q3s=q3_sec, q3mc=q3_mc,
                      aci=aci_rows, modes=mode_rows, mpc=mpc_rows, phi=phi_rows, ins=ins_rows, q3r=q3_rates, ct=ct_rows,
                      c2arms=c2_arms, q4bt=q4_bt, q4m=q4_month, q4s=q4_sites, nk=nk_rows)
    if stage == "evaluation":
        ctx.results_lines = results_md(ctx)
        ctx.exploratory_lines = exploratory_md(ctx)
    ctx.bt = bt
    return ctx


FFREF_ROLE = "secondary: reference full-window shield (ffref, c = 1) vs cert, seeds 101-105"


def ffref_lines(ctx):
    """5.4 secondary (PROTOCOL.md:407; arm 4.1 line 213): certificate ACI alpha 0.10 vs the predecessor's forecast-free
    full-window shield (ffref, c = 1), SAC seeds 101-105, same q3_contrast code and the same 5.4 decision table as Q3."""
    L = [f"**SECONDARY (5.4, PROTOCOL.md:407): certificate vs the forecast-free full-window shield (ffref, c = 1; arm PROTOCOL "
         f"4.1 line 213), {STAGE} stage.** Same decision table as Q3, with ffref in the rollout's place; 5 SAC seeds × 2 d; "
         "bounds one-sided at 1 − 0.05/4. ΔF = F_cert − F_ffref (L/site-day). Not a confirmatory test."]
    for r in ctx.tables["q3s"]:
        if r["role"] == FFREF_ROLE:
            L.append(f"- κ {r['kappa']}: AS run-days cert {r['cert_as_rundays']} vs ffref {r['roll_as_rundays']} "
                     f"(Δr {r['delta_r']:.4f}, LB {r['lb_delta_r']:.4f}); ΔF {r['delta_F_cert_minus_roll']:.3f} "
                     f"(UB {r['ub_Fcert_minus_Froll']:.3f}; UB(F_ffref − F_cert) {r['ub_Froll_minus_Fcert']:.3f}), "
                     f"m {r['margin_M']:.3f}: {r['decision']}")
    return L


def pv_uplift():
    """results/pilot/curtailment.csv (data_prep.py, calibration/development data): recon_uplift and curtail_share per site."""
    import csv
    with open(os.path.join(ROOT, "results", "pilot", "curtailment.csv")) as f:
        return {r["site"]: (float(r["recon_uplift"]), float(r["curtail_share"])) for r in csv.DictReader(f)}


def site_q1_rows(ctx):
    """EXPLORATORY per-site Q1 bounds for the confirmatory SAC cells (no per-site decision is pre-registered): raw one-sided
    95% CP upper on k_s/n_s, and the effective-n upper with the cell's phi and a single-site block (m = n_s, reading R-a)."""
    rows = []
    for r in ctx.tables["q1s"]:
        if r["role"] == "confirmatory" and r["cls"] == "SAC" and r["alpha"] == 0.10:
            phi = ctx.q1[("confirmatory", r["kappa"], "SAC", "aci", 0.10)]["phi_used"]
            D = deff(r["n_s"], phi)
            rows.append(OrderedDict(stage=STAGE, kappa=r["kappa"], site=r["site"], k_s=r["k_s"], n_s=r["n_s"],
                                    raw_cp_upper=cp_upper(r["k_s"], r["n_s"]), deff_site=D,
                                    eff_cp_upper=q1_decide(r["k_s"], r["n_s"], D, 0.10)[1]))
    return rows


def uplift_rows(forced):
    up = pv_uplift()
    rows = []
    for st in ("evaluation", "heldout"):
        for k in KAPPAS:
            fr = {r["sites"]: r["share_steps_forced"] for r in forced if r["stage"] == st and r["kappa"] == k
                  and r["arms"] == "SAC|cert_aci_0.10" and r["sites"] in PRIMARY}
            x = [up[s][0] for s in PRIMARY]; y = [fr[s] for s in PRIMARY]
            rows.append(OrderedDict(stage=st, kappa=k, n_sites=len(PRIMARY), spearman_rho=float(stats.spearmanr(x, y)[0]),
                                    **{f"forced_{s}": fr[s] for s in PRIMARY}))
    return rows, up


def numbers_p6(N, ctx_e, ctx_h, extra):
    """Red-team P6 (audit/redteam_P6.md) numbers: T1/SHOULD-5, T2, T7/SHOULD-9, T8/SHOULD-10, T10c/SHOULD-12, T4/SHOULD-8."""
    for ctx in (ctx_e, ctx_h):
        st = STNAME[ctx.stage]
        for r in ctx.tables["q3s"]:
            if r["role"] == FFREF_ROLE:
                base = f"qThree{st}{KNAME[r['kappa']]}Ffref"
                N.add(base + "CertASRunDays", r["cert_as_rundays"], note="SECONDARY 5.4 ffref contrast: cert AS run-days (10 runs)")
                N.add(base + "ASRunDays", r["roll_as_rundays"], note="SECONDARY: ffref AS run-days (10 runs)")
                N.add(base + "DeltaR", r["delta_r"], fmt="{:.4f}", note="SECONDARY: Delta_r (ffref - cert AS share)")
                N.add(base + "LBDeltaR", r["lb_delta_r"], fmt="{:.4f}", note="SECONDARY: one-sided LB at 1-0.05/4")
                N.add(base + "DeltaF", r["delta_F_cert_minus_roll"], fmt="{:.3f}", note="SECONDARY: F_cert - F_ffref, L/site-day")
                N.add(base + "UBDeltaF", r["ub_Fcert_minus_Froll"], fmt="{:.3f}", note="SECONDARY: UB(F_cert - F_ffref)")
                N.add(base + "UBNegDeltaF", r["ub_Froll_minus_Fcert"], fmt="{:.3f}", note="SECONDARY: UB(F_ffref - F_cert)")
                N.add(base + "Dec", r["decision"], note="SECONDARY: 5.4 decision-table outcome (not confirmatory)")
        # MPC flags per table cell (5.6 line 424; reading R-f)
        for k in KAPPAS:
            for arm, tag in (("MPC|cert_aci_0.10", "Cert"), ("MPC|none", "None")):
                rs = [r for r in ctx.tables["mpc"] if r["kappa"] == k and r["arm"] == arm]
                if not rs:
                    continue
                base = f"mpcFlag{st}{KNAME[k]}{tag}"
                N.add(base, "flagged" if ctx.mpc_flag_k[(k, arm)] else "not flagged",
                      note=f"{ctx.stage} {arm}: 5.6 flag (> 5% of solves over the cell's sites, reading R-f)")
                N.add(base + "Sites", sum(bool(r["flag_gt_5pct"]) for r in rs if r["site"] != "all primary"),
                      note="primary sites over the 5% flag")
                for r in rs:
                    site = "AllPrimary" if r["site"] == "all primary" else SNAME[r["site"]]
                    N.add(f"mpcTimeouts{st}{KNAME[k]}{tag}{site}", r["timeouts"], note=f"{r['site']} time-limit hits")
                    N.add(f"mpcSolves{st}{KNAME[k]}{tag}{site}", r["solves"], note=f"{r['site']} solves")
    h = ctx_h
    # T8: per-site Q1 counts and bounds, held-out SAC confirmatory cells (EXPLORATORY bounds)
    for r in site_q1_rows(h):
        base = f"qOneHeld{KNAME[r['kappa']]}SAC{SNAME[r['site']]}"
        N.add(base + "k", r["k_s"], note="held-out per-site k_s (5.1 per-site counts)")
        N.add(base + "n", r["n_s"], note="held-out per-site n_s")
        N.add(base + "RawUB", r["raw_cp_upper"], fmt="{:.3f}", note="EXPLORATORY per-site raw one-sided 95% CP upper")
        N.add(base + "EffUB", r["eff_cp_upper"], fmt="{:.3f}", note="EXPLORATORY per-site effective-n upper (m = n_s, cell phi)")
    # T7: alpha_{d1} at the held-out start (carried from the evaluation stage, no reset, PROTOCOL.md:287-290) and err rate
    for s in POOL:
        for a in ALPHAS:
            N.add(f"aciHeld{ANAME[a]}{SNAME[s]}AlphaDOne", h.alpha_d1[(s, a)], fmt="{:.3f}",
                  note="alpha_d1 at the held-out start (evaluation-stage ACI state, no reset)")
    for r in h.tables["aci"]:
        if r["site"] in SNAME:
            N.add(f"aciHeld{ANAME[r['alpha']]}{SNAME[r['site']]}ErrRate", r["aci_err_rate"], fmt="{:.3f}",
                  note=f"held-out ACI err rate, {r['site']}")
    # T1: reconstructed-PV uplift vs forced share (EXPLORATORY)
    ur, up = uplift_rows(extra["forced"])
    for s in PRIMARY + POOL_ADDED:
        N.add(f"pvUplift{SNAME[s]}", up[s][0], fmt="{:.3f}", note="results/pilot/curtailment.csv recon_uplift (share of measured PV)")
        N.add(f"pvCurtailShare{SNAME[s]}", up[s][1], fmt="{:.3f}", note="results/pilot/curtailment.csv curtail_share")
    for r in ur:
        N.add(f"forcedUpliftRho{STNAME[r['stage']]}{KNAME[r['kappa']]}", r["spearman_rho"], fmt="{:.2f}",
              note="EXPLORATORY Spearman rho, recon_uplift vs forced share (SAC cert ACI 0.10) over the 4 primary sites")
    # T2: censoring rule (a) Q1 sensitivity (primary reading R-h)
    for r in extra["cens"]:
        if r["question"] == "Q1" and r["reading"] == "rule (a), calendar days (C5 reading)":
            base = f"censAHeld{KNAME[r['kappa']]}{r['cls']}"
            N.add(base + "k", r["k"], note="SENSITIVITY (5.6) rule (a) Q1 k")
            N.add(base + "n", r["n"], note="SENSITIVITY rule (a) Q1 n")
            N.add(base + "EffUB", r["eff_cp_upper"], fmt="{:.3f}", note="SENSITIVITY rule (a) effective-n CP upper")
            N.add(base + "Dec", r["decision"], note="SENSITIVITY rule (a) decision (rule (b) decision unchanged)")


def numbers(ctx, ctx_h=None, extra=None):
    inputs = [f"results/raw/E_{SUF_IN['evaluation']}_*", f"results/raw/L_{SUF_IN['evaluation']}_*", "results/raw/C_*",
              "results/raw/T_*"]
    if ctx_h is not None:
        inputs += ["results/raw/E_heldout_*", "results/raw/L_heldout_*", "heldout/sites_heldout_v3.pkl outage field or its derived copy analysis/derived/heldout_outage_days.csv"]
    inputs += ["design constants: experiments/mgs/config.py, experiments/data_prep.py (by name), results/validation.json, "
               "analysis/power.py sections 3b, 3c (results/datacheck/site_summary.csv, results/pilot/)"]
    N = Numbers(script=os.path.join(ROOT, "analysis", "analyse.py"), inputs=inputs)
    N.add("evalKappaLow", 0.4, fmt="{:.1f}", note="kappa_low (C3 rule; E/C cell names)")
    N.add("qOneEvalNPrimary", sum(len(ctx.days[s]) for s in PRIMARY), note="usable evaluation site-days, primary sites")
    N.add("qOneEvalNPool", sum(len(ctx.days[s]) for s in POOL), note="usable evaluation site-days, 8-site pool")
    N.add("qOneEvalNMPC", sum(len(ctx.mpc_days[s]) for s in PRIMARY), note="MPC evaluation site-days (first 14 per site)")
    pr = [r for r in ctx.tables["phi"] if r["alpha"] == 0.10 and r["sites"] == "primary"][0]
    N.add("evalPhiDev", pr["phi_dev_calendar_adjacent"], fmt="{:.3f}", note="phi_dev alpha 0.10 primary, calendar-adjacent")
    pp = [r for r in ctx.tables["phi"] if r["alpha"] == 0.05 and r["sites"] == "pool8"][0]
    N.add("evalPhiDevPool", pp["phi_dev_calendar_adjacent"], fmt="{:.3f}", note="phi_dev alpha 0.05 pool, calendar-adjacent")
    for r in ctx.tables["q1"]:
        if r["role"] == "confirmatory":
            base = f"qOneEval{KNAME[r['kappa']]}{r['cls']}"
        elif r["role"].startswith("secondary (alpha 0.05, 8-site"):
            base = f"qOneEvalPool{KNAME[r['kappa']]}{r['cls']}"
        else:
            continue
        N.add(base + "k", r["k"], note=f"{r['role']} k")
        N.add(base + "n", r["n"], note=f"{r['role']} n")
        N.add(base + "Deff", r["deff"], fmt="{:.3f}", note="DEFF")
        N.add(base + "EffUB", r["eff_cp_upper"], fmt="{:.3f}", note="effective-n one-sided 95% CP upper")
        N.add(base + "EffLB", r["eff_cp_lower"], fmt="{:.3f}", note="effective-n one-sided 95% CP lower")
        N.add(base + "RawUB", r["raw_cp_upper"], fmt="{:.3f}", note="raw one-sided 95% CP upper")
        N.add(base + "Dec", r["decision"], note="decision (option B)")
    _cr = [r["cert_fuel_over_lf"] for r in ctx.tables["q2"] if r.get("role", "").startswith("confirmatory")]
    N.add("qTwoEvalCertOverLFMin", min(_cr), fmt="{:.2f}", note="certified fuel / LF fuel, min over 8 confirmatory rows (ratio, not excess)")
    N.add("qTwoEvalCertOverLFMax", max(_cr), fmt="{:.2f}", note="certified fuel / LF fuel, max over 8 confirmatory rows (ratio, not excess)")
    N.add("qOneEvalCoveredShortfalls", ctx.clause2_count, note="clause 2 count, every certified arm")
    for a, nm in ((0.10, "AlphaTen"), (0.05, "AlphaFive")):
        r = ctx.aci[("primary", a)]
        N.add(f"evalAciErrRate{nm}", r["aci_err_rate"], fmt="{:.3f}", note="ACI err rate, primary pooled")
        N.add(f"evalMissRate{nm}", r["issued_bound_miss_rate"], fmt="{:.3f}", note="issued-bound miss rate, primary pooled")
    N.add("evalRFiveDaysAlphaTen", sum(r["R5_aci"] for r in ctx.tables["modes"] if r["alpha"] == 0.10 and r["site"] in PRIMARY),
          note="R5 days, ACI alpha 0.10, primary")
    N.add("evalRSevenDaysAlphaTen", sum(r["R7_aci"] for r in ctx.tables["modes"] if r["alpha"] == 0.10 and r["site"] in PRIMARY),
          note="R7 days, ACI alpha 0.10, primary")
    for r in ctx.tables["q2"]:
        if r.get("role", "").startswith("confirmatory"):
            base = f"qTwoEval{KNAME[r['kappa']]}{r['cls']}"
            N.add(base + "Delta", r["mean_delta_L_per_day"], fmt="{:.3f}", note="mean Delta^LF L/site-day")
            N.add(base + "Pct", r["excess_pct_of_lf"], fmt="{:.1f}", note="excess Delta^LF as % of mean LF fuel (not total fuel)")
            N.add(base + "Lo", r["ci95_lo"], fmt="{:.3f}", note="95% bootstrap lower")
            N.add(base + "Hi", r["ci95_hi"], fmt="{:.3f}", note="95% bootstrap upper")
            N.add(base + "PHolm", r["holm_p"], fmt="{:.4f}", note="Holm-adjusted p (8 tests)")
    for k in KAPPAS:
        N.add(f"qTwoEval{KNAME[k]}Dec", ctx.q2dec[k][0], note="Q2 kappa-cell decision")
    for k in KAPPAS:
        r = ctx.q3[k]
        base = f"qThreeEval{KNAME[k]}"
        N.add(base + "DeltaR", r["delta_r"], fmt="{:.4f}", note="Delta_r")
        N.add(base + "LBDeltaR", r["lb_delta_r"], fmt="{:.4f}", note="one-sided LB at 1-0.05/4")
        N.add(base + "DeltaF", r["delta_F_cert_minus_roll"], fmt="{:.3f}", note="Delta_F = F_cert - F_roll, L/site-day")
        N.add(base + "UBDeltaF", r["ub_Fcert_minus_Froll"], fmt="{:.3f}", note="UB(F_cert - F_roll) at 1-0.05/4")
        N.add(base + "Margin", r["margin_M"], fmt="{:.3f}", note="m = 5% of mean LF fuel, L/site-day")
        N.add(base + "Dec", r["decision"], note="Q3 decision")
    if ctx_h is not None:
        numbers_heldout(N, ctx_h, extra)
    numbers_design(N, ctx)
    numbers_more(N, ctx, "evaluation")
    if ctx_h is not None:
        numbers_more(N, ctx_h, "heldout", extra)
        numbers_p6(N, ctx, ctx_h, extra)
    N.write()


def _tex_pow10(v):
    e = math.log10(v)
    assert abs(e - round(e)) < 1e-12, v
    return f"10^{{{{{int(round(e))}}}}}"   # doubled braces: labnum applies str.format


_START_NOTE = ""


def _start_cost():
    """Start fuel (L per generator start) of the scored plant: 0. Checked from source, not assumed: the only fuel expression in
    experiments/mgs/plant.py is fuel = (fuel_a * g + fuel_b) * dt while on (no `started` term), and config.py has no start
    parameter."""
    global _START_NOTE
    pl = open(os.path.join(ROOT, "experiments", "mgs", "plant.py")).read().splitlines()
    fl = [i + 1 for i, x in enumerate(pl) if x.strip().startswith("fuel =")]
    assert len(fl) == 1 and pl[fl[0] - 1].strip() == "fuel = (p.fuel_a * g + p.fuel_b) * dt if on else 0.0", fl
    cf = open(os.path.join(ROOT, "experiments", "mgs", "config.py")).read().splitlines()
    assert not any("START" in x.split("#")[0].upper() and "FUEL" in x.upper() for x in cf)
    la = [i + 1 for i, x in enumerate(cf) if x.startswith("FUEL_A ")][0]
    lb = [i + 1 for i, x in enumerate(cf) if x.startswith("FUEL_B_FRAC ")][0]
    _START_NOTE = (f"no start cost: experiments/mgs/plant.py:{fl[0]} fuel = (fuel_a*g + fuel_b)*dt while on, no start term; "
                   f"config.py:{la} FUEL_A, config.py:{lb} FUEL_B_FRAC, no start parameter")
    return 0


def numbers_design(N, ctx):
    """Design constants (PROTOCOL section 9: every number from numbers.tex). Values come from experiments/mgs/config.py,
    experiments/data_prep.py, results/validation.json, analysis/power.py and the analysis constants above."""
    design_check()
    src = "experiments/mgs/config.py"
    for x, v in zip("ABC", MC.KAPPA_FIXED):
        N.add(f"desKappa{x}", v, fmt="{:.1f}", note=f"{src} KAPPA_FIXED; kappa grid (PROTOCOL.md:197)")
    N.add("desAlphaPrim", MC.ALPHAS[0], fmt="{:.2f}", note=f"{src} ALPHAS[0]; primary alpha (PROTOCOL.md:207)")
    N.add("desAlphaSec", MC.ALPHAS[1], fmt="{:.2f}", note=f"{src} ALPHAS[1]; secondary alpha (PROTOCOL.md:207)")
    N.add("desGammaPrim", MC.GAMMA[MC.ALPHAS[0]], fmt="{:.2f}", note=f"{src} GAMMA at alpha 0.10 (PROTOCOL.md:208)")
    N.add("desGammaSec", MC.GAMMA[MC.ALPHAS[1]], fmt="{:.2f}", note=f"{src} GAMMA at alpha 0.05 (PROTOCOL.md:208)")
    N.add("desMarginPct", 100 * MARGIN_FRAC, fmt="{:.0f}", note="analysis MARGIN_FRAC; m = 5% of mean LF fuel (PROTOCOL.md:90)")
    N.add("desMPCFlagPct", 100 * MPC_FLAG, fmt="{:.0f}", note="analysis MPC_FLAG; MPC flag, % of solves (PROTOCOL.md:424)")
    N.add("desPhiFloor", PHI_FLOOR, fmt="{:.3f}", note="analysis PHI_FLOOR; phi floor in DEFF (PROTOCOL.md:108)")
    N.add("desEtaBat", MC.ETA_C, fmt="{:.2f}", note=f"{src} ETA_C = ETA_D; battery efficiencies (PROTOCOL.md:163)")
    N.add("desPinvRatio", MC.P_INV_RATIO, fmt="{:.1f}", note=f"{src} P_INV_RATIO; P_inv = ratio x N_L (PROTOCOL.md:163)")
    N.add("desSocMin", 100 * MC.SOC_MIN_FRAC, fmt="{:.0f}", note=f"{src} SOC_MIN_FRAC; SoC band lower, % (PROTOCOL.md:162)")
    N.add("desMinLoad", 100 * MC.GEN_MIN_FRAC, fmt="{:.0f}", note=f"{src} GEN_MIN_FRAC; generator min load, % (PROTOCOL.md:163)")
    N.add("desFuelSlope", MC.FUEL_A, fmt="{:.2f}", note=f"{src} FUEL_A; L/kWh (PROTOCOL.md:163)")
    N.add("desFuelIdle", MC.FUEL_B_FRAC, fmt="{:.2f}", note=f"{src} FUEL_B_FRAC; L/h per kW rated (PROTOCOL.md:163)")
    N.add("desFuelStartCost", _start_cost(), fmt="{:.0f}", note=_START_NOTE)
    N.add("desBonfAlpha", BONF_ALPHA, fmt="{:.2f}", note="analysis BONF_ALPHA (PROTOCOL.md:110)")
    N.add("desBonfCells", BONF_CELLS, note="analysis BONF_CELLS; Bonferroni over kappa cells (PROTOCOL.md:110)")
    N.add("desBonf", BONF_ALPHA / BONF_CELLS, fmt=f"{BONF_ALPHA:.2f}/{BONF_CELLS}", note="analysis 1 - BONF; shown as 0.05/4")
    N.add("desQuantile", 100 * MC.Q_SIZE, fmt="{:.1f}", note=f"{src} Q_SIZE; C1 sizing percentile (PROTOCOL.md:162)")
    N.add("desSigmaFloor", MC.SIGMA_FLOOR_FRAC, fmt="{:.2f}", note=f"{src} SIGMA_FLOOR_FRAC; x N_net (PROTOCOL.md:283)")
    N.add("desMPCGap", MC.MPC["gap"], fmt=_tex_pow10(MC.MPC["gap"]), note=f"{src} MPC gap; math mode (PROTOCOL.md:313)")
    N.add("desTauA", MC.TAU_A, fmt=_tex_pow10(MC.TAU_A), note=f"{src} TAU_A, kWh; math mode (PROTOCOL.md:67)")
    # integer design facts
    N.add("desStepMin", round(MC.DT_H * 60), note=f"{src} DT_H; plant step, min")
    N.add("desStepsPerDay", MC.P, note=f"{src} P; steps per operating day")
    N.add("desDayStartH", MC.DAY_START_H, note=f"{src} DAY_START_H; operating day starts, h local")
    N.add("desVintageStepH", MC.ISSUE_HOURS[1] - MC.ISSUE_HOURS[0], note=f"{src} ISSUE_HOURS; vintage spacing, h")
    N.add("desHorizonH", round(MC.HORIZON * MC.DT_H), note=f"{src} HORIZON x DT_H; forecast horizon, h")
    N.add("desDLow", MC.D_LEVELS[0], note=f"{src} D_LEVELS[0]; generator start delay d, steps")
    N.add("desDHigh", MC.D_LEVELS[1], note=f"{src} D_LEVELS[1]")
    N.add("desNSeeds", len(MC.SAC_SEEDS), note=f"{src} SAC_SEEDS")
    N.add("desNSACRuns", len(MC.SAC_SEEDS) * len(MC.D_LEVELS), note="SAC runs per kappa = seeds x d levels")
    N.add("desBattH", round(MC.BATT_H), note=f"{src} BATT_H; battery hours (C2)")
    N.add("desCensorH", round(_script_const("experiments/data_prep.py", "IMPUTE_MAX_H")),
          note="experiments/data_prep.py IMPUTE_MAX_H; censoring rule (b) threshold, h")
    N.add("desCensorAH", round(EXCLUDE_A_H), note="experiments/data_prep.py EXCLUDE_H; censoring rule (a) threshold, h")
    N.add("desMPCStepMin", round(MC.MPC["dt_h"] * 60), note=f"{src} MPC dt_h; MPC step, min")
    N.add("desMPCTimeLimit", round(MC.MPC["time_limit"]), note=f"{src} MPC time_limit, s")
    N.add("desMPCEvalDays", MPC_EVAL_DAYS, note="analysis MPC_EVAL_DAYS; MPC evaluation days per primary site")
    nh = sum(1 for r in ctx.tables["q2"] if r.get("role", "").startswith("confirmatory"))
    N.add("desHolmTests", nh, note="confirmatory Q2 rows in the Holm family (PROTOCOL.md:391)")
    N.add("desBootBlock", BLOCK, note="analysis BLOCK; bootstrap block, days (PROTOCOL.md:384)")
    N.add("desBootB", B, fmt="{:,}", note="analysis B; bootstrap resamples (PROTOCOL.md:384)")
    N.add("desConfPct", round(100 * CONF), note="analysis CONF; confidence level, %")
    val_j = json.load(open(os.path.join(ROOT, "results", "validation.json")))
    N.add("desNValChecks", len(val_j["checks"]), note="results/validation.json checks (frozen validation record)")
    # G1-5 familywise disclosure: analysis/power.py section 3c (PROTOCOL.md:120, 630), recomputed with its fixed seed
    sys.path.insert(0, os.path.join(ROOT, "analysis"))
    import power
    fw = power.familywise()
    for a in (0.10, 0.05):
        for lab, tag in (("A raw", "OptA"), ("B eff-n", "OptB")):
            r = fw[(a, lab)]
            base = f"desFam{tag}{ANAME[a]}"
            N.add(base + "RefuteK", r["kr"], note=f"power.py 3c: refute iff k >= this (n {r['n']})")
            N.add(base + "CellMarkov", r["fr"], fmt="{:.4f}", note="power.py 3c: per-cell false refutation at p = alpha, Markov days")
            N.add(base + "CellIndep", r["fr_indep"], fmt="{:.4f}", note="power.py 3c: per-cell false refutation, independent days")
            N.add(base + "FourUnion", r["union4"], fmt="{:.4f}", note="power.py 3c: 4 cells, union bound (Markov)")
            N.add(base + "FourIndep", r["indep4"], fmt="{:.4f}", note="power.py 3c: 4 cells, if cells independent (Markov)")
            N.add(base + "EightUnion", r["union8"], fmt="{:.4f}", note="power.py 3c: 8 cells, union bound (Markov)")
            N.add(base + "EightIndep", r["indep8"], fmt="{:.4f}", note="power.py 3c: 8 cells, if cells independent (Markov)")
    # G3 charter R1 (G1-5): P(Q1 overall supported) at p = alpha/2, power.py section 3b (POWER.md 2.6)
    for a, r in power.q1_support().items():
        base = f"desSupport{ANAME[a]}"
        N.add(base + "CellMarkov", r["ps"], fmt="{:.4f}", note=f"power.py 3b: per-cell P(support) at p = alpha/2, Markov (k <= {r['ks']}, n {r['n']})")
        N.add(base + "AllEightIndep", r["all8_indep"], fmt="{:.4f}", note="power.py 3b: P(all 8 cells supported), independent cells (lower end)")
        N.add(base + "AllEightIdentical", r["all8_identical"], fmt="{:.4f}", note="power.py 3b: P(all 8 cells supported), identical cells (upper end)")
    # G3 charter R2 (G1-7): pilot AS counts behind the 2 h sizing (C2), never-on inside rollout W = d + 1 at kappa 0.4
    import csv
    fv = "results/pilot/fuel_variance.csv"
    for r in csv.DictReader(open(os.path.join(ROOT, fv))):
        if r["section"] == "as_summary" and r["arm"] == "ROLL_GENOFF" and r["kappa"] == "0.4" \
                and r["sizing"] in ("robust_p999", "robust_p999_2h"):
            bh = "TwoH" if r["sizing"].endswith("_2h") else "FourH"
            dn = "DThree" if r["d"] == "3" else "DSix"
            N.add(f"pilotRollNeverOnAS{bh}{dn}", int(r["AS_days"]),
                  note=f"{fv} sizing {r['sizing']}, kappa 0.4, d {r['d']}: never-on inside rollout W=d+1, AS site-days (C2 pilot)")
            N.add(f"pilotRollNeverOnDays{bh}{dn}", int(r["site_days"]), note=f"{fv} sizing {r['sizing']}: calibration site-days")


def _baseline(ctx, k, arm):
    """LF / CC per kappa, primary sites, both d levels (the run-days behind lf_mean): fuel, unserved energy, AS run-days."""
    recs = [ctx.rec[(s, k, d, arm)][ds] for s in PRIMARY for d in D_LEVELS for ds in ctx.days[s]]
    return dict(fuel=float(np.mean([r["fuel_adj"] for r in recs])), U=float(np.mean([r["U"] for r in recs])),
                as_rd=int(sum(r["AS"] for r in recs)), n=len(recs))


def numbers_more(N, ctx, stage, extra=None):
    """Numbers the draft needs (paper/NEEDED_NUMBERS.md, 2027-01-02), per stage; each from the tables written above."""
    st = STNAME[stage]
    for k in KAPPAS:
        K = KNAME[k]
        # Q2 baselines beside their fuel (G1-8; G2 charter condition 9): descriptive
        for arm in ("LF", "CC"):
            b = _baseline(ctx, k, arm)
            if arm == "LF":
                assert abs(b["fuel"] - ctx.q3[k]["lf_mean"]) < 1e-9
            base = f"qTwo{st}{K}{arm}"
            N.add(base + "Fuel", b["fuel"], fmt="{:.3f}", note=f"{stage} mean {arm} fuel L/site-day, primary, both d (G1-8)")
            N.add(base + "Unserved", b["U"], fmt="{:.3f}", note=f"{stage} mean {arm} unserved energy kWh/site-day (G1-8)")
            N.add(base + "ASRunDays", b["as_rd"], note=f"{stage} {arm} AS run-days (G1-8)")
            N.add(base + "RunDays", b["n"], note=f"{stage} {arm} run-days (primary sites x 2 d)")
        # Q2 classifier (5.3): unshielded SAC Delta^LF and give-back G
        cl = [c for c in ctx.tables["cl"] if c["kappa"] == k][0]
        base = f"qTwo{st}{K}SACUnsh"
        N.add(base + "Delta", cl["SAC_unsh_delta"], fmt="{:.3f}", note=f"{stage} unshielded SAC Delta^LF L/site-day (5.3)")
        N.add(base + "Lo", cl["SAC_unsh_ci_lo"], fmt="{:.3f}", note=f"{stage} unshielded SAC Delta^LF 95% lower")
        N.add(base + "Hi", cl["SAC_unsh_ci_hi"], fmt="{:.3f}", note=f"{stage} unshielded SAC Delta^LF 95% upper")
        if cl["SAC_G_defined"] is True:
            N.add(f"qTwo{st}{K}SACG", cl["SAC_G"], fmt="{:.1f}", note=f"{stage} SAC give-back G (5.3; defined cells only)")
        # Q3 counts and union rates
        q = ctx.q3[k]
        base = f"qThree{st}{K}"
        N.add(base + "CertASRunDays", q["cert_as_rundays"], note=f"{stage} certificate AS run-days, 20 SAC runs")
        N.add(base + "RollASRunDays", q["roll_as_rundays"], note=f"{stage} rollout AS run-days, 20 SAC runs")
        N.add(base + "CertASUnionDays", q["cert_as_union_days"], note=f"{stage} certificate AS site-days (union over runs)")
        N.add(base + "RollASUnionDays", q["roll_as_union_days"], note=f"{stage} rollout AS site-days (union over runs)")
        N.add(base + "NSiteDays", q["n_site_days"], note=f"{stage} Q3 site-days")
        for r in ctx.tables["q3r"]:
            if r["kappa"] == k:
                tag = "Cert" if r["arm"].startswith("cert") else "Roll"
                N.add(base + tag + "UnionRate", r["rate"], fmt="{:.3f}", note=f"{stage} {r['arm']} union AS rate (secondary)")
                N.add(base + tag + "UnionCPLo", r["cp_lower_95"], fmt="{:.3f}", note=f"{stage} {r['arm']} 95% CP lower")
                N.add(base + tag + "UnionCPHi", r["cp_upper_95"], fmt="{:.3f}", note=f"{stage} {r['arm']} 95% CP upper")
        # MPC time-limit shares (5.6), per site and aggregate
        for r in ctx.tables["mpc"]:
            if r["kappa"] == k:
                tag = "Cert" if r["arm"] == "MPC|cert_aci_0.10" else "None"
                site = "AllPrimary" if r["site"] == "all primary" else SNAME[r["site"]]
                N.add(f"mpcShare{st}{K}{tag}{site}", 100 * r["share"], fmt="{:.1f}",
                      note=f"{stage} {r['arm']} {r['site']}: % of solves hitting the time limit or no incumbent (5.6)")
    # Q4 secondary bound types (SECONDARY)
    for r in ctx.tables["q4bt"]:
        base = f"qFour{st}{ANAME[r['alpha']]}{r['bound'].capitalize()}"
        N.add(base + "ErrRate", r["err_rate"], fmt="{:.3f}", note=f"SECONDARY {stage} policy-free err rate, {r['bound']}")
        N.add(base + "ErrLo", r["err_cp_lo"], fmt="{:.3f}", note="SECONDARY 95% CP lower")
        N.add(base + "ErrHi", r["err_cp_hi"], fmt="{:.3f}", note="SECONDARY 95% CP upper")
        for k in KAPPAS:
            kk = f"k{k:.1f}"
            N.add(base + KNAME[k] + "DeltaF", r[f"dF_vs_LF_{kk}"], fmt="{:.3f}", note="SECONDARY Delta F vs LF, L/site-day")
            N.add(base + KNAME[k] + "DeltaFLo", r[f"dF_lo_{kk}"], fmt="{:.3f}", note="SECONDARY 95% lower")
            N.add(base + KNAME[k] + "DeltaFHi", r[f"dF_hi_{kk}"], fmt="{:.3f}", note="SECONDARY 95% upper")
    # Q1: ACI block bounds and R5 / R7 / F3 day counts per site
    for r in ctx.tables["aci"]:
        if r["site"] in SNAME:
            N.add(f"aci{st}{ANAME[r['alpha']]}{SNAME[r['site']]}BlockBound", r["block_bound"], fmt="{:.3f}",
                  note=f"{stage} ACI block bound, {r['site']}")
    for r in ctx.tables["modes"]:
        base = f"modes{st}{ANAME[r['alpha']]}{SNAME[r['site']]}"
        N.add(base + "RFive", r["R5_aci"], note=f"{stage} R5 days (ACI), {r['site']}")
        N.add(base + "RSeven", r["R7_aci"], note=f"{stage} R7 days (ACI), {r['site']}")
        N.add(base + "FThree", r["F3_days_any_cert_arm"], note=f"{stage} F3 days (any certified arm), {r['site']}")
        N.add(base + "NDays", r["n_days"], note=f"{stage} usable days, {r['site']}")
    if stage == "evaluation":
        # selected rollout coefficient c per (kappa, d, W, alpha) (design input, shared by both stages)
        for r in ctx.tables["ct"]:
            w = "WdPlusOne" if r["W"] == r["d"] + 1 else "WThreeD"
            assert r["W"] in (r["d"] + 1, 3 * r["d"])
            dn = "DThree" if r["d"] == 3 else "DSix"
            N.add(f"cTune{KNAME[r['kappa']]}{dn}{w}{ANAME[r['alpha']]}", r["c"], fmt="{:g}",
                  note=f"selected rollout coefficient c (C8), none_qualified={r['none_qualified']}")
        return
    # held-out only: exploratory forced steps per primary site and modal value; censoring rule (a)
    for r in extra["forced"]:
        s2 = STNAME[r["stage"]]
        if r["arms"] == "SAC|cert_aci_0.10" and r["sites"] in SNAME:
            N.add(f"forcedShare{s2}{KNAME[r['kappa']]}SAC{SNAME[r['sites']]}", 100 * r["share_steps_forced"], fmt="{:.1f}",
                  note=f"EXPLORATORY: % of steps forced, SAC cert ACI 0.10, {r['sites']} (charter M4)")
        if r["arms"] == "all certified arms":
            N.add(f"forcedModal{s2}{KNAME[r['kappa']]}All", r["modal_value"], fmt="{:.0f}",
                  note="EXPLORATORY: modal forced steps per run-day of 288, all certified arms, 8 sites (charter M4)")
            N.add(f"forcedModalCount{s2}{KNAME[r['kappa']]}All", r["modal_count"],
                  note="EXPLORATORY: run-days at the modal value")
    cs = extra["cens_sites"]
    N.add("censAHeldDroppedPrimary", sum(r["dropped_rule_a"] for r in cs if r["site"] in PRIMARY),
          note="SENSITIVITY (5.6) held-out primary site-days dropped by censoring rule (a)")
    N.add("censAHeldUsablePrimary", sum(r["usable_rule_b"] for r in cs if r["site"] in PRIMARY),
          note="held-out primary usable site-days under rule (b)")
    for r in cs:
        N.add(f"censAHeldDropped{SNAME[r['site']]}", r["dropped_rule_a"], note=f"rule (a) days dropped, {r['site']}")
        N.add(f"censAHeldUsable{SNAME[r['site']]}", r["usable_rule_b"], note=f"rule (b) usable days, {r['site']}")


def fmt(v, nd=3):
    return "n/a" if v is None else (f"{v:.{nd}f}" if isinstance(v, float) else str(v))


def results_md(ctx):
    L = []
    P = protocol_lines
    L.append("# RESULTS: EVALUATION stage (P3/P4 analysis for gate G2)")
    L.append("")
    L.append("Generated by `analysis/analyse.py` from `results/raw/` (192 scored evaluation-stage cells; code sha256 "
             f"{FROZEN_SHA[:12]}..., frozen at d7f7f62). **This is the EVALUATION stage** (operating days 2024-06-01 12:00 "
             "to 2024-08-31 12:00). The **held-out stage is confirmatory and runs only after G2**, once, with frozen "
             "artefacts (PROTOCOL 5.7). Nothing here is a confirmatory result. Every number below is MEASURED by "
             "`analysis/analyse.py` (tables in `analysis/tables/`, headline macros in `paper/numbers.tex`).")
    L.append("")
    L.append("## Data and integrity")
    n_p = sum(len(ctx.days[s]) for s in PRIMARY); n_8 = sum(len(ctx.days[s]) for s in POOL)
    L.append(f"- Usable evaluation site-days: primary {n_p} (" + ", ".join(f"{s} {len(ctx.days[s])}" for s in PRIMARY) +
             f"); 8-site pool {n_8} (" + ", ".join(f"{s} {len(ctx.days[s])}" for s in POOL_ADDED) + " added). MPC: first 14 "
             f"operating days per primary site, n = {sum(len(ctx.mpc_days[s]) for s in PRIMARY)} (PROTOCOL 8).")
    L.append("  POWER.md planned 287 / 561 for the held-out stage; these are evaluation-stage counts (fewer: S08, S12, S13, S10 "
             "have many unusable days).")
    L.append(f"- Every E cell present, every arm of PROTOCOL 4.1 present, every arm on exactly the evaluation day list; one "
             f"code hash in all manifests: {'yes' if not ctx.anomalies else 'NO, see anomalies'}.")
    if ctx.anomalies:
        L.append("- **Anomalies:**")
        for a in ctx.anomalies[:50]:
            L.append(f"  - {a}")
    L.append(f"- SAC training: {ctx.train_failures} failures, {len(ctx.insufficient)} insufficient (kappa, d) cells "
             "(`tables/training_eval.csv`, `tables/training_cells_eval.csv`). Rollout c per cell: `tables/ctune_eval.csv` "
             "(no cell fell back to c = 3).")
    L.append("")
    # ------------------------------------------------------------------ Q1
    L.append("## Q1: coverage and soundness")
    L.append("**Pre-registered rule** (verbatim, PROTOCOL.md:369-381):")
    L.append("")
    L.append("> " + P(369, 381, "**5.1 Q1.**").replace("\n", "\n> "))
    L.append("")
    pr = [r for r in ctx.tables["phi"] if r["alpha"] == 0.10 and r["sites"] == "primary"][0]
    pp = [r for r in ctx.tables["phi"] if r["alpha"] == 0.05 and r["sites"] == "pool8"][0]
    L.append(f"**φ̂_dev (computed now, before G2, rule of 5.1).** α 0.10, primary sites: {pr['phi_dev_calendar_adjacent']:.4f} "
             f"(calendar-adjacent pairs, {pr['pairs_calendar']} pairs; usable-sequence pairs {pr['phi_dev_sequence_adjacent']:.4f}). "
             f"α 0.05, 8-site pool: {pp['phi_dev_calendar_adjacent']:.4f} (sequence {pp['phi_dev_sequence_adjacent']:.4f}). "
             f"Both below the floor, so φ = max(0.371, φ̂_dev) = 0.371 in every cell. DEFF (m = n / sites): see the `deff` column "
             "of `tables/q1_eval.csv` (it is smaller than the planning 2.154 because the evaluation blocks are shorter than 72 days).")
    L.append("")
    L.append("| κ | class | α | sites | k | n | raw CP UB | DEFF | eff-n CP UB | eff-n CP LB | decision | raw rule A | LOSO flip | reading flip |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for r in ctx.tables["q1"]:
        if r["bound"] != "aci" or r["role"].startswith("secondary (alpha 0.05, primary"):
            continue
        L.append(f"| {r['kappa']} | {r['cls']} | {r['alpha']} | {r['sites']} | {r['k']} | {r['n']} | {r['raw_cp_upper']:.4f} | "
                 f"{r['deff']:.3f} | {r['eff_cp_upper']:.4f} | {r['eff_cp_lower']:.4f} | **{r['decision']}** | "
                 f"{r['raw_rule_A_decision']} | {r.get('loso_flip', '')} | {r['reading_changes_decision']} |")
    L.append("")
    conf = [r for r in ctx.tables["q1"] if r["role"] == "confirmatory"]
    ndec = {d: sum(r["decision"] == d for r in conf) for d in ("supported", "inconclusive", "refuted")}
    overall = ("refuted" if ndec["refuted"] or ctx.clause2_count else
               "supported" if ndec["supported"] == len(conf) else "not supported (at least one cell inconclusive)")
    L.append(f"**Clause 2 (covered-day shortfalls):** {ctx.clause2_count} covered site-days with A_δ > τ_A over every "
             f"certified arm ({sum(a['site_days'] for a in ctx.tables['c2arms'])} certified run-days checked; "
             "`tables/q1_eval_clause2_cases.csv`, `tables/q1_eval_clause2_arms.csv`).")
    L.append("")
    L.append(f"**Q1 evaluation-stage decision (8 confirmatory cells, α 0.10, primary sites):** supported in "
             f"{ndec['supported']}, inconclusive in {ndec['inconclusive']}, refuted in {ndec['refuted']}; clause-2 count "
             f"{ctx.clause2_count}. Q1 overall (needs every cell supported and count 0): **{overall}**.")
    inc = [f"κ {r['kappa']} {r['cls']}" for r in conf if r["decision"] != "supported"]
    if inc:
        L.append(f"Cells not supported: {', '.join(inc)}.")
    unsup = [r for r in conf if not r["supportable_at_k0"]]
    if unsup:
        r0 = unsup[0]
        L.append(f"Design note: the MPC evaluation stage has n = {r0['n']} site-days (first 14 operating days per site, "
                 f"PROTOCOL 8). With DEFF {r0['deff']:.3f} the effective-n one-sided 95% CP upper bound at k = 0 is "
                 f"{cp_upper(0, r0['n'] / r0['deff']):.4f} > α = {r0['alpha']}, so the MPC cells **cannot be 'supported' at the "
                 "evaluation stage whatever the outcome**; they are inconclusive by construction (`supportable_at_k0` in "
                 "`tables/q1_eval.csv`). The held-out MPC arm runs on every held-out day (PROTOCOL 8). The MPC Q1 rows also "
                 "carry the 5.6 MPC flag where it applies (`mpc_flag_5_6`).")
    L.append("Per-site k_s/n_s and leave-one-site-out decisions: `tables/q1_eval_sites.csv`. Secondary: per-run rates "
             "(`tables/q1_eval_perrun.csv`); constant ε, split conformal and α 0.05 on primary sites (rows labelled "
             "secondary in `tables/q1_eval.csv`).")
    L.append("")
    L.append("**R7 reporting condition (5.1):** the ACI err rate and the issued-bound miss rate 1{S_δ > q^used_δ} are separate "
             "quantities in `tables/aci_eval.csv`:")
    for a in ALPHAS:
        r = ctx.aci[("primary", a)]
        r8 = ctx.aci[("pool8", a)]
        L.append(f"- α {a}: primary err rate {r['aci_err_rate']:.4f} (95% CP {r['err_cp_lo']:.4f}-{r['err_cp_hi']:.4f}), miss "
                 f"rate {r['issued_bound_miss_rate']:.4f}; 8-site pool err {r8['aci_err_rate']:.4f}, miss "
                 f"{r8['issued_bound_miss_rate']:.4f}.")
    r5 = {a: sum(r["R5_aci"] for r in ctx.tables["modes"] if r["alpha"] == a) for a in ALPHAS}
    r7 = {a: sum(r["R7_aci"] for r in ctx.tables["modes"] if r["alpha"] == a) for a in ALPHAS}
    f3 = sum(r["F3_days_any_cert_arm"] for r in ctx.tables["modes"])
    L.append(f"- R5 days (ACI, all 8 sites): α 0.10 {r5[0.10]}, α 0.05 {r5[0.05]}; R7 days: {r7[0.10]}, {r7[0.05]}; F3 days: "
             f"{f3}. Per site in `tables/modes_eval.csv`. ACI block bound, Prop. 4.1 bound, the Σerr identity check and α_{{d1}} "
             "(the ACI level the held-out block will start from, known now) per site are in `tables/aci_eval.csv`.")
    L.append("- Censoring rule (a) sensitivity (5.6) is defined on the held-out Q1 and Q2 decisions: **not computable at the "
             "evaluation stage** (and it needs a rebuilt data set that is not in `results/`).")
    L.append("")
    # ------------------------------------------------------------------ Q2
    L.append("## Q2: cost against load-following")
    L.append("**Pre-registered rule** (verbatim, PROTOCOL.md:390-394, and the Q2 row of 2.2, PROTOCOL.md:109):")
    L.append("")
    L.append("> " + P(390, 394, "**5.3 Q2.**").replace("\n", "\n> "))
    L.append("")
    L.append("> " + P(109, 109, "| Q2 |"))
    L.append("")
    L.append("Bootstrap and day dependence (verbatim, PROTOCOL.md:382-389):")
    L.append("")
    L.append("> " + P(382, 389, "**5.2 Day dependence**").replace("\n", "\n> "))
    L.append("")
    L.append("| κ | class | n | mean Δ^LF (L/site-day) | excess, % of LF | cert fuel / LF | 95% CI | p_boot | Holm p | Holm sig. | t (p) | disagree | above LF |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for r in ctx.tables["q2"]:
        if not r.get("role", "").startswith("confirmatory"):
            continue
        L.append(f"| {r['kappa']} | {r['cls']} | {r['n_site_days']} | {r['mean_delta_L_per_day']:.3f} | {r['excess_pct_of_lf']:.1f} | {r['cert_fuel_over_lf']:.2f} | "
                 f"[{r['ci95_lo']:.3f}, {r['ci95_hi']:.3f}] | {r['p_boot']:.4f} | {r['holm_p']:.4f} | {r['holm_sig']} | "
                 f"{r['t_stat']:.2f} ({r['p_t']:.4f}) | {r['disagree_boot_vs_t']} | {r['demonstrably_above_lf']} |")
    L.append("")
    _cr = [r["cert_fuel_over_lf"] for r in ctx.tables["q2"] if r.get("role", "").startswith("confirmatory")]
    _ex = [r["excess_pct_of_lf"] for r in ctx.tables["q2"] if r.get("role", "").startswith("confirmatory")]
    L.append(f"'excess, % of LF' is the excess Δ^LF as a share of mean LF fuel, not total fuel: certified fuel is "
             f"{min(_cr):.2f}-{max(_cr):.2f}× LF fuel (excess {min(_ex):.0f}-{max(_ex):.0f}% of LF) over the 8 "
             "confirmatory rows (`cert_fuel_over_lf`).")
    L.append("")
    for k in KAPPAS:
        d, sig = ctx.q2dec[k]
        cl = [c for c in ctx.tables["cl"] if c["kappa"] == k][0]
        L.append(f"- κ {k}: **{d}** (Holm-significant: {', '.join(sig) if sig else 'neither'}); classifier: {cl['classifier']}.")
    q2_overall = "supported" if all(ctx.q2dec[k][0] == "supported" for k in KAPPAS) else "refuted"
    L.append(f"\n**Q2 evaluation-stage decision:** {q2_overall} (supported only if every κ cell is supported; refuted if any "
             "cell is refuted). Classifier inputs, unshielded contrasts and G: `tables/q2_eval_classifier.csv`; unadjusted fuel "
             "rows in `tables/q2_eval.csv`. MPC rows cover 14 days per site (n 56); SAC carries the 10-seed power caveat "
             "(POWER.md §4).")
    if ctx.mpc_flags:
        L.append("MPC cells flagged under 5.6 (> 5% of solves timed out or had no incumbent): " +
                 "; ".join(f"κ {r['kappa']} {r['arm']} {r['site']} ({100 * r['share']:.1f}%)" for r in ctx.mpc_flags) + ".")
    else:
        L.append("No MPC cell exceeded 5% time-limit or no-incumbent solves (`tables/mpc_eval.csv`), so no MPC result is "
                 "flagged under 5.6.")
    L.append("")
    # ------------------------------------------------------------------ Q3
    L.append("## Q3: certificate against the rollout shield")
    L.append("**Pre-registered rule** (verbatim, PROTOCOL.md:395-409):")
    L.append("")
    L.append("> " + P(395, 409, "**5.4 Q3.**").replace("\n", "\n> "))
    L.append("")
    L.append("Margin (verbatim, PROTOCOL.md:600-601, whitespace of the line break collapsed): \"" +
             " ".join(P(600, 601, "3.").split("**Adopted at G1: ")[1].split("**")[0].split()) + "\"")
    L.append("")
    L.append("| κ | cert AS run-days | roll AS run-days | Δr | LB Δr | ΔF = F_cert − F_roll | UB(F_cert − F_roll) | UB(F_roll − F_cert) | m (L) | decision |")
    L.append("|---|---|---|---|---|---|---|---|---|---|")
    for k in KAPPAS:
        r = ctx.q3[k]
        L.append(f"| {k} | {r['cert_as_rundays']} | {r['roll_as_rundays']} | {r['delta_r']:.4f} | {r['lb_delta_r']:.4f} | "
                 f"{r['delta_F_cert_minus_roll']:.3f} | {r['ub_Fcert_minus_Froll']:.3f} | {r['ub_Froll_minus_Fcert']:.3f} | "
                 f"{r['margin_M']:.3f} | **{r['decision']}** |")
    L.append("")
    for k in KAPPAS:
        r = ctx.q3[k]
        L.append(f"- κ {k}: AS better (LB Δr > 0) = {r['as_better']}; UB(F_cert − F_roll) < m = {r['fuel_within_margin']}; "
                 f"rollout AS count ≤ certificate's = {r['rollout_count_le_cert']}; UB(F_roll − F_cert) < −m = "
                 f"{r['rollout_cheaper_beyond_margin']}. Outcome: {r['decision']}.")
    L.append("")
    L.append("Reading the κ ≥ 1 rows: the protocol label is 'no advantage detected', but the reason here is the fuel "
             "condition. The certificate has significantly fewer AS days at every κ; it is not within the margin on fuel.")
    L.append("")
    L.append("Run-days are over 20 SAC runs (10 seeds × 2 d) × 262 site-days. Bounds are one-sided at 1 − 0.05/4 from the "
             "two-way bootstrap. Per-seed exact McNemar: `tables/q3_eval_mcnemar.csv`. Union-day counts and the alternative "
             "reading R-c are in `tables/q3_eval.csv` (`reading_changes_decision`). MDDs for κ ≥ 1 'no advantage detected' are "
             "in the same table (`mdd_as_share`, `mdd_fuel_pct_lf`). Secondary contrasts (W = 3d, α 0.05, reference "
             "full-window shield): `tables/q3_eval_secondary.csv`. CE-MPC Q3 contrasts (5.4, secondary): **not computable**, "
             "because no MPC × rollout arm is in the PROTOCOL 4.1 grid.")
    L.append("")
    L += ffref_lines(ctx)
    L.append("")
    # ------------------------------------------------------------------ refutation criteria
    L.append("## Refutation criteria of the approved question: evaluation-stage status")
    L.append("Verbatim (PROTOCOL.md:114): " + P(114, 114, "Verbatim:").split("Verbatim: ", 1)[1])
    L.append("")
    c1 = [f"κ {r['kappa']} {r['cls']}" for r in conf if r["decision"] == "refuted"]
    L.append(f"1. Clause 1 (CP lower bound > α): {'MET (refutes) at ' + ', '.join(c1) if c1 else 'not met in any of the 8 confirmatory cells'} "
             "(effective-n lower bounds in the Q1 table).")
    L.append(f"2. Clause 2 (a covered day with an avoidable shortfall): {'MET' if ctx.clause2_count else 'not met'} "
             f"({ctx.clause2_count} cases).")
    c3 = [str(k) for k in KAPPAS if ctx.q2dec[k][0] == "refuted"]
    L.append(f"3. Clause 3 (neither certified policy below LF): {'MET at κ ' + ', '.join(c3) if c3 else 'not met at any κ'}.")
    c4 = [str(k) for k in KAPPAS if k < 1 and ctx.q3[k]["decision"] == "refuted"]
    L.append(f"4. Clause 4 (κ < 1: rollout reaches the certificate's rate with less fuel beyond m): "
             f"{'MET at κ ' + ', '.join(c4) if c4 else 'not met at κ 0.8 or κ_low'}.")
    c5 = [str(k) for k in KAPPAS if k >= 1 and "refuted" in ctx.q3[k]["decision"]]
    L.append(f"5. 'Only where' clause (κ ≥ 1: certificate has significantly fewer AS days at no more fuel beyond m): "
             f"{'MET at κ ' + ', '.join(c5) if c5 else 'not met at κ 1.0 or 1.2'}.")
    L.append("")
    L.append("These are evaluation-stage statuses. The approved question is refuted or supported only by the held-out stage.")
    L.append("")
    L.append("## Q4 (secondary and exploratory)")
    L.append("No confirmatory decision. Tables labelled SECONDARY or EXPLORATORY: `tables/q4_eval_bounds.csv`, "
             "`tables/q4_eval_err_month.csv`, `tables/nekoei_eval.csv`, `tables/q4_eval_arms.csv`, "
             "`tables/q4_eval_secondary_sites.csv`. Summary in `analysis/EXPLORATORY.md`.")
    L.append("")
    L.append("## Readings used where PROTOCOL is silent")
    L.append("```")
    L.extend(x.rstrip() for x in __doc__.split("Readings where PROTOCOL is silent")[1].strip("\n").split("\n")[1:]
             if x.strip())
    L.append("```")
    L.append("- Where a reading could change a decision, both are computed (columns `dec_deff_exact`, `dec_deff_mmax`, "
             "`dec_phi_sequence`, `reading_changes_decision` in `q1_eval.csv`; `decision_union_count_reading` in `q3_eval.csv`).")
    return L


def exploratory_md(ctx):
    L = ["# EXPLORATORY and SECONDARY analyses: EVALUATION stage", "",
         "Everything here is either pre-registered as secondary (labelled SECONDARY) or not pre-registered (labelled "
         "EXPLORATORY). None of it is a confirmatory finding, and none of it may appear in the abstract as one. Generated by "
         "`analysis/analyse.py`.", ""]
    L.append("## SECONDARY: bound types (PROTOCOL 5.5, Q4)")
    L.append("| α | bound | policy-free err rate | window coverage | step coverage | ΔF vs LF κ 1.2 / 1.0 / 0.8 / 0.4 (L, seeds 101-105) |")
    L.append("|---|---|---|---|---|---|")
    for r in ctx.tables["q4bt"]:
        L.append(f"| {r['alpha']} | {r['bound']} | {r['err_rate']:.4f} | {r['window_coverage_share']:.4f} | "
                 f"{r['step_coverage_share']:.4f} | " + " / ".join(f"{r[f'dF_vs_LF_k{k}']:.2f}" for k in KAPPAS) + " |")
    L.append("")
    L.append("## SECONDARY: Q3 sensitivity contrasts")
    L.append("| contrast | κ | Δr | LB Δr | ΔF | UB(F_cert − F_roll) | decision-table outcome |")
    L.append("|---|---|---|---|---|---|---|")
    for r in ctx.tables["q3s"]:
        L.append(f"| {r['role'][11:]} | {r['kappa']} | {r['delta_r']:.4f} | {r['lb_delta_r']:.4f} | "
                 f"{r['delta_F_cert_minus_roll']:.3f} | {r['ub_Fcert_minus_Froll']:.3f} | {r['decision']} |")
    L.append("")
    L.append("## SECONDARY: certificate and rollout rates against α (union over 20 SAC runs, primary sites)")
    for r in ctx.tables["q3r"]:
        L.append(f"- κ {r['kappa']} {r['arm']}: {r['k']}/{r['n']} (one-sided 95% CP upper {r['cp_upper_95']:.4f})")
    L.append("")
    L.append("## EXPLORATORY: secondary (pool-added) sites, certificate ACI α 0.05, union over 20 SAC runs")
    for r in ctx.tables["q4s"]:
        L.append(f"- κ {r['kappa']} {r['site']}: {r['k']}/{r['n']}")
    L.append("")
    L.append("## EXPLORATORY: starts, interventions, cross-day harm, compute time")
    L.append("Per arm type and κ in `tables/q4_eval_arms.csv` (primary sites). Compute time per decision is the per-day "
             "controller time divided by 288 steps (per-step times are not recorded), so its median and p99 are over days.")
    L.append("")
    L.append("## SECONDARY: Nekoei short-window recoverability")
    L.append("Per arm type, W = d + 1 and 3d, in `tables/nekoei_eval.csv` (shows the property mismatch between the two safety "
             "metrics).")
    return L


# ======================================================================================================== held-out stage extras
def _outage_from_cache(days):
    """Per held-out usable operating day: outage 5-min slot counts on its calendar day D, on D + 1, and inside [ds, ds + 1 d).
    Read from the held-out cache's per-slot `outage` field only (the slicing used by censoring_a since 2027-01-01)."""
    import pandas as pd
    H = pickle.load(open(HELDOUT_CACHE, "rb"))["sites"]
    out_rows = OrderedDict()
    for s in POOL:
        g = H[s]
        ts = pd.date_range(g["t0"], periods=len(g["outage"]), freq="5min")
        out = pd.Series(np.asarray(g["outage"], bool), index=ts)
        cal = out.groupby(out.index.normalize()).sum()
        for ds in days[s]:
            t = pd.Timestamp(ds); D = t.normalize()
            out_rows[(s, ds)] = (int(cal.get(D, 0)), int(cal.get(D + pd.Timedelta("1D"), 0)),
                                 int(out[t:t + pd.Timedelta("1D") - pd.Timedelta("5min")].sum()))
    return out_rows


def _outage_from_csv():
    import csv
    with open(OUTAGE_CSV) as f:
        return OrderedDict(((r["site"], r["op_day_start"]), (int(r["outage_slots_cal_day"]), int(r["outage_slots_next_cal_day"]),
                                                             int(r["outage_slots_op_day"]))) for r in csv.DictReader(f))


def heldout_days_from_levels():
    """Held-out usable days per site, exactly as build() sets ctx.days (ACI alpha 0.10 levels), without loading the E cells."""
    return {s: sorted(str(k) for k in pickle.load(open(os.path.join(RAW, f"L_heldout_{s}_a0.1", "levels.pkl"), "rb"))["aci"].keys())
            for s in POOL}


def derive_outage():
    """`python3 analysis/analyse.py --derive-outage` (needs heldout/sites_heldout_v3.pkl): writes analysis/derived/
    heldout_outage_days.csv, the only held-out-cache input of the analysis (censoring rule (a), 5.6). Columns: site code,
    operating-day start, integer outage-slot counts (5-min slots; hours = count / 12). No load, PV or customer data."""
    rows = _outage_from_cache(heldout_days_from_levels())
    os.makedirs(os.path.dirname(OUTAGE_CSV), exist_ok=True)
    with open(OUTAGE_CSV, "w") as f:
        f.write("site,op_day_start,outage_slots_cal_day,outage_slots_next_cal_day,outage_slots_op_day\n")
        for (site, ds), (c1, c2, c3) in rows.items():
            f.write(f"{site},{ds},{c1},{c2},{c3}\n")
    print(f"analyse.py: wrote {os.path.relpath(OUTAGE_CSV, ROOT)} ({len(rows)} site-days)")
    return 0


def outage_counts(days):
    """Cache when present (checked against the derived CSV if both exist), else the derived CSV (fresh clone)."""
    if os.path.exists(HELDOUT_CACHE):
        rows = _outage_from_cache(days)
        if os.path.exists(OUTAGE_CSV) and _outage_from_csv() != rows:
            raise RuntimeError("analysis/derived/heldout_outage_days.csv differs from the held-out cache: re-run --derive-outage")
        return rows
    if not os.path.exists(OUTAGE_CSV):
        raise FileNotFoundError("censoring rule (a) needs heldout/sites_heldout_v3.pkl or analysis/derived/heldout_outage_days.csv")
    rows = _outage_from_csv()
    if sorted(rows) != sorted((s, ds) for s in POOL for ds in days[s]):
        raise RuntimeError("derived outage file does not cover exactly the held-out usable days")
    return rows


def censoring_a(ctx_h, ctx_e):
    """5.6 sensitivity, held-out Q1 and Q2 only: censoring rule (a) drops a day with > 1 h of outage. Computed from the
    held-out cache's per-slot `outage` field (no re-simulation) as the rule-(a) day subset of the rule-(b) runs. Primary
    reading (R-h): an operating day is dropped if either calendar day it overlaps has > 1 h of outage (C5 applied to rule (a),
    as data_prep.py:130 counts outage hours per calendar day); alternative: > 1 h of outage inside [ds, de)."""
    OC = outage_counts(ctx_h.days)
    keep, keep_alt, site_rows = {}, {}, []
    for s in POOL:
        k1, k2 = [], []
        for ds in ctx_h.days[s]:
            c1, c2, c3 = OC[(s, ds)]
            h1, h2, hop = c1 / 12.0, c2 / 12.0, c3 / 12.0
            if h1 <= EXCLUDE_A_H and h2 <= EXCLUDE_A_H:
                k1.append(ds)
            if hop <= EXCLUDE_A_H:
                k2.append(ds)
        keep[s], keep_alt[s] = k1, k2
        site_rows.append(OrderedDict(stage=STAGE, site=s, usable_rule_b=len(ctx_h.days[s]), kept_rule_a=len(k1),
                                     dropped_rule_a=len(ctx_h.days[s]) - len(k1), kept_rule_a_alt_opday=len(k2)))
    res = {}
    for label, kp in (("rule (a), calendar days (C5 reading)", keep), ("rule (a), within operating day (alt.)", keep_alt)):
        c = Ctx()
        for a_ in ("E", "MAN", "shas", "LV", "LJ", "rec", "phi", "mpc_flag_k", "anomalies"):
            setattr(c, a_, getattr(ctx_h, a_))
        c.days = {s: kp[s] for s in POOL}
        c.mpc_days = {s: kp[s] for s in PRIMARY}
        bt = make_boot(c)
        q1r, _ = q1(c)
        q2(c, bt)
        res[label] = c
    rows = []
    for label, c in res.items():
        for k in KAPPAS:
            for cls in ("SAC", "MPC"):
                r = c.q1[("confirmatory", k, cls, "aci", 0.10)]
                base = ctx_h.q1[("confirmatory", k, cls, "aci", 0.10)]
                rows.append(OrderedDict(stage=STAGE, label="SENSITIVITY (5.6)", reading=label, question="Q1", kappa=k,
                                        cls=cls, k=r["k"], n=r["n"], deff=r["deff"], eff_cp_upper=r["eff_cp_upper"],
                                        eff_cp_lower=r["eff_cp_lower"], decision=r["decision"],
                                        rule_b_decision=base["decision"], changes=r["decision"] != base["decision"]))
        for k in KAPPAS:
            for cls in ("SAC", "MPC"):
                r = c.q2[(k, cls, "cert_aci_0.10", "fuel_adj")][0]
                base = ctx_h.q2[(k, cls, "cert_aci_0.10", "fuel_adj")][0]
                rows.append(OrderedDict(stage=STAGE, label="SENSITIVITY (5.6)", reading=label, question="Q2", kappa=k,
                                        cls=cls, n=r["n_site_days"], mean_delta_L_per_day=r["mean_delta_L_per_day"],
                                        excess_pct_of_lf=r["excess_pct_of_lf"], cert_fuel_over_lf=r["cert_fuel_over_lf"], ci95_lo=r["ci95_lo"], ci95_hi=r["ci95_hi"],
                                        holm_p=r["holm_p"], holm_sig=r["holm_sig"], decision=c.q2dec[k][0],
                                        rule_b_decision=ctx_h.q2dec[k][0], changes=c.q2dec[k][0] != ctx_h.q2dec[k][0]))
    return rows, site_rows, res


def forced_steps(ctx_e, ctx_h):
    """Charter G2 finding M4 (EXPLORATORY; PROTOCOL 2.1 lists forced steps as an intervention outcome, 5.5 reports
    interventions descriptively, but this distribution is not pre-registered): `forced` steps per certified run-day."""
    rows = []
    for ctx in (ctx_e, ctx_h):
        groups = OrderedDict()
        for (s, k, d, arm), R in ctx.rec.items():
            cls, seed, tag = arm_meta(arm)
            if not tag.startswith("cert"):
                continue
            vals = [r["forced"] for r in R.values()]
            if tag == "cert_aci_0.10" and s in PRIMARY and cls in ("SAC", "MPC"):
                groups.setdefault((k, f"{cls}|cert_aci_0.10", "primary"), []).extend(vals)
                if cls == "SAC":
                    groups.setdefault((k, "SAC|cert_aci_0.10", s), []).extend(vals)
            groups.setdefault((k, "all certified arms", "8 sites"), []).extend(vals)
        for (k, arm, where), v in sorted(groups.items(), key=lambda x: (-x[0][0], x[0][1], x[0][2])):
            v = np.asarray(v, int)
            vals_, cnt = np.unique(v, return_counts=True)
            mode = int(vals_[np.argmax(cnt)])
            rows.append(OrderedDict(label="EXPLORATORY", stage=ctx.stage, kappa=k, arms=arm, sites=where, run_days=len(v),
                                    mean=float(v.mean()), sd=float(v.std(ddof=1)) if len(v) > 1 else float("nan"),
                                    p10=float(np.quantile(v, 0.10)), p25=float(np.quantile(v, 0.25)),
                                    median=float(np.median(v)), p75=float(np.quantile(v, 0.75)),
                                    p90=float(np.quantile(v, 0.90)), min=int(v.min()), max=int(v.max()),
                                    share_steps_forced=float(v.sum() / (288 * len(v))), modal_value=mode,
                                    modal_count=int(cnt.max())))
    return rows


def q_status(ctx):
    conf = [ctx.q1[("confirmatory", k, c, "aci", 0.10)] for k in KAPPAS for c in ("SAC", "MPC")]
    nd = {d: sum(r["decision"] == d for r in conf) for d in ("supported", "inconclusive", "refuted")}
    q1o = ("refuted" if nd["refuted"] or ctx.clause2_count else
           "supported" if nd["supported"] == len(conf) else "not supported (at least one cell inconclusive)")
    q2o = "supported" if all(ctx.q2dec[k][0] == "supported" for k in KAPPAS) else "refuted"
    cl = OrderedDict()
    cl[1] = [f"κ {r['kappa']} {r['cls']}" for r in conf if r["decision"] == "refuted"]
    cl[2] = ctx.clause2_count
    cl[3] = [str(k) for k in KAPPAS if ctx.q2dec[k][0] == "refuted"]
    cl[4] = [str(k) for k in KAPPAS if k < 1 and ctx.q3[k]["decision"] == "refuted"]
    cl[5] = [str(k) for k in KAPPAS if k >= 1 and "refuted" in ctx.q3[k]["decision"]]
    return q1o, q2o, cl, nd


def stage_compare(ctx_e, ctx_h):
    rows = []
    for k in KAPPAS:
        for cls in ("SAC", "MPC"):
            e = ctx_e.q1[("confirmatory", k, cls, "aci", 0.10)]; h = ctx_h.q1[("confirmatory", k, cls, "aci", 0.10)]
            rows.append(OrderedDict(question="Q1", kappa=k, cell=cls, evaluation=e["decision"], heldout=h["decision"],
                                    eval_k_n=f"{e['k']}/{e['n']}", heldout_k_n=f"{h['k']}/{h['n']}"))
    for k in KAPPAS:
        sig_e, sig_h = ctx_e.q2dec[k][1], ctx_h.q2dec[k][1]
        rows.append(OrderedDict(question="Q2", kappa=k, cell="SAC or MPC below LF", evaluation=ctx_e.q2dec[k][0],
                                heldout=ctx_h.q2dec[k][0], eval_k_n="Holm-sig: " + (", ".join(sig_e) or "neither"),
                                heldout_k_n="Holm-sig: " + (", ".join(sig_h) or "neither")))
    for k in KAPPAS:
        rows.append(OrderedDict(question="Q3", kappa=k, cell="SAC cert vs roll W=d+1", evaluation=ctx_e.q3[k]["decision"],
                                heldout=ctx_h.q3[k]["decision"],
                                eval_k_n=f"AS run-days {ctx_e.q3[k]['cert_as_rundays']} vs {ctx_e.q3[k]['roll_as_rundays']}",
                                heldout_k_n=f"AS run-days {ctx_h.q3[k]['cert_as_rundays']} vs {ctx_h.q3[k]['roll_as_rundays']}"))
    qe, qh = q_status(ctx_e), q_status(ctx_h)
    rows.append(OrderedDict(question="Q1 overall", kappa="all", cell="", evaluation=qe[0], heldout=qh[0]))
    rows.append(OrderedDict(question="Q1 clause 2 count", kappa="all", cell="every certified arm",
                            evaluation=str(ctx_e.clause2_count), heldout=str(ctx_h.clause2_count)))
    rows.append(OrderedDict(question="Q2 overall", kappa="all", cell="", evaluation=qe[1], heldout=qh[1]))
    for r in rows:
        r["agree"] = r["evaluation"] == r["heldout"]
    return rows


def numbers_heldout(N, ctx, extra):
    N.add("heldKappaLow", 0.4, fmt="{:.1f}", note="kappa_low on the held-out stage (same frozen value)")
    N.add("qOneHeldNPrimary", sum(len(ctx.days[s]) for s in PRIMARY), note="usable held-out site-days, primary sites")
    N.add("qOneHeldNPool", sum(len(ctx.days[s]) for s in POOL), note="usable held-out site-days, 8-site pool")
    N.add("qOneHeldNMPC", sum(len(ctx.mpc_days[s]) for s in PRIMARY), note="MPC held-out site-days (every day)")
    for r in ctx.tables["q1"]:
        if r["role"] == "confirmatory":
            base = f"qOneHeld{KNAME[r['kappa']]}{r['cls']}"
        elif r["role"].startswith("secondary (alpha 0.05, 8-site"):
            base = f"qOneHeldPool{KNAME[r['kappa']]}{r['cls']}"
        else:
            continue
        N.add(base + "k", r["k"], note=f"held-out {r['role']} k")
        N.add(base + "n", r["n"], note=f"held-out {r['role']} n")
        N.add(base + "Deff", r["deff"], fmt="{:.3f}", note="held-out DEFF (phi fixed before G2)")
        N.add(base + "EffUB", r["eff_cp_upper"], fmt="{:.3f}", note="held-out effective-n one-sided 95% CP upper")
        N.add(base + "EffLB", r["eff_cp_lower"], fmt="{:.3f}", note="held-out effective-n one-sided 95% CP lower")
        N.add(base + "RawUB", r["raw_cp_upper"], fmt="{:.3f}", note="held-out raw one-sided 95% CP upper")
        N.add(base + "Dec", r["decision"], note="held-out decision (option B)")
    _cr = [r["cert_fuel_over_lf"] for r in ctx.tables["q2"] if r.get("role", "").startswith("confirmatory")]
    N.add("qTwoHeldCertOverLFMin", min(_cr), fmt="{:.2f}", note="held-out certified fuel / LF fuel, min over 8 confirmatory rows")
    N.add("qTwoHeldCertOverLFMax", max(_cr), fmt="{:.2f}", note="held-out certified fuel / LF fuel, max over 8 confirmatory rows")
    N.add("qOneHeldCoveredShortfalls", ctx.clause2_count, note="held-out clause 2 count, every certified arm")
    for a, nm_ in ((0.10, "AlphaTen"), (0.05, "AlphaFive")):
        r = ctx.aci[("primary", a)]
        N.add(f"heldAciErrRate{nm_}", r["aci_err_rate"], fmt="{:.3f}", note="held-out ACI err rate, primary pooled")
        N.add(f"heldMissRate{nm_}", r["issued_bound_miss_rate"], fmt="{:.3f}", note="held-out issued-bound miss rate")
    for r in ctx.tables["q2"]:
        if r.get("role", "").startswith("confirmatory"):
            base = f"qTwoHeld{KNAME[r['kappa']]}{r['cls']}"
            N.add(base + "Delta", r["mean_delta_L_per_day"], fmt="{:.3f}", note="held-out mean Delta^LF L/site-day")
            N.add(base + "Pct", r["excess_pct_of_lf"], fmt="{:.1f}", note="held-out excess Delta^LF as % of mean LF fuel (not total fuel)")
            N.add(base + "Lo", r["ci95_lo"], fmt="{:.3f}", note="held-out 95% bootstrap lower")
            N.add(base + "Hi", r["ci95_hi"], fmt="{:.3f}", note="held-out 95% bootstrap upper")
            N.add(base + "PHolm", r["holm_p"], fmt="{:.4f}", note="held-out Holm-adjusted p (8 tests)")
    for k in KAPPAS:
        N.add(f"qTwoHeld{KNAME[k]}Dec", ctx.q2dec[k][0], note="held-out Q2 kappa-cell decision")
    for k in KAPPAS:
        r = ctx.q3[k]
        base = f"qThreeHeld{KNAME[k]}"
        N.add(base + "DeltaR", r["delta_r"], fmt="{:.4f}", note="held-out Delta_r")
        N.add(base + "LBDeltaR", r["lb_delta_r"], fmt="{:.4f}", note="held-out one-sided LB at 1-0.05/4")
        N.add(base + "DeltaF", r["delta_F_cert_minus_roll"], fmt="{:.3f}", note="held-out Delta_F = F_cert - F_roll")
        N.add(base + "UBDeltaF", r["ub_Fcert_minus_Froll"], fmt="{:.3f}", note="held-out UB(F_cert - F_roll) at 1-0.05/4")
        N.add(base + "Margin", r["margin_M"], fmt="{:.3f}", note="held-out m = 5% of mean LF fuel, L/site-day")
        N.add(base + "Dec", r["decision"], note="held-out Q3 decision")
    N.add("heldVerdict", extra["verdict"], note="verdict on the approved question (pre-registered rules only)")
    for r in extra["forced"]:
        if r["arms"] == "SAC|cert_aci_0.10" and r["sites"] == "primary":
            st = "Eval" if r["stage"] == "evaluation" else "Held"
            N.add(f"forcedShare{st}{KNAME[r['kappa']]}SAC", 100 * r["share_steps_forced"], fmt="{:.1f}",
                  note="EXPLORATORY: % of steps forced, SAC cert ACI 0.10, primary sites (charter M4)")
            N.add(f"forcedMedian{st}{KNAME[r['kappa']]}SAC", r["median"], fmt="{:.0f}",
                  note="EXPLORATORY: median forced steps per run-day of 288, SAC cert ACI 0.10, primary (charter M4)")


def verdict(ctx):
    """Pre-registered reading of the approved question (.lab/QUESTION.md; PROTOCOL 2.3): REFUTED if any clause is met;
    SUPPORTED if no clause is met and Q1 (every cell supported, clause-2 count 0), Q2 (every kappa) and Q3 at kappa < 1
    (certificate beats rollout) are all supported; otherwise INCONCLUSIVE."""
    q1o, q2o, cl, nd = q_status(ctx)
    met = []
    if cl[1]:
        met.append("clause 1 (" + ", ".join(cl[1]) + ")")
    if cl[2]:
        met.append(f"clause 2 ({cl[2]} covered-day shortfalls)")
    if cl[3]:
        met.append("clause 3 (κ " + ", ".join(cl[3]) + ")")
    if cl[4]:
        met.append("clause 4 (κ " + ", ".join(cl[4]) + ")")
    if cl[5]:
        met.append("'only where' clause (κ " + ", ".join(cl[5]) + ")")
    q3sup = all(ctx.q3[k]["decision"] == "supported" for k in KAPPAS if k < 1)
    if met:
        return "REFUTED", met
    if q1o == "supported" and q2o == "supported" and q3sup:
        return "SUPPORTED", []
    return "INCONCLUSIVE", []


def results_md_heldout(ctx, ctx_e, cens, cens_sites, comp, forced):
    L = []
    P = protocol_lines
    q1o, q2o, cl, nd = q_status(ctx)
    vd, met = verdict(ctx)
    n_p = sum(len(ctx.days[s]) for s in PRIMARY); n_8 = sum(len(ctx.days[s]) for s in POOL)
    L.append("# RESULTS: HELD-OUT stage (CONFIRMATORY; PROTOCOL 5.7)")
    L.append("")
    L.append(f"Generated by `analysis/analyse.py` from `results/raw/` (held-out cells E_heldout_* and L_heldout_*; code "
             f"sha256 {HELDOUT_SHA[:12]}..., PROTOCOL Deviations 2026-12-31). Held-out operating days start at 2024-09-01 "
             "12:00. Every rule of PROTOCOL 5.1-5.6 is applied unchanged, once, with the same code paths as the evaluation "
             "stage below: φ fixed before G2 (not re-estimated), the same bootstrap seed and specification, the same Holm and "
             "Bonferroni families, and m = 5% of the held-out mean LF fuel of the same κ cell. **This stage decides the "
             "approved question.** Every number is MEASURED by the script (tables `analysis/tables/*_heldout*.csv`, macros "
             "`*Held*` in `paper/numbers.tex`).")
    L.append("")
    L.append("## Verdict on the approved question")
    L.append("Approved question (verbatim, `.lab/QUESTION.md`, \"Approved question (G0, 2026-12-24)\"):")
    L.append("")
    with open(os.path.join(ROOT, ".lab", "QUESTION.md")) as f:
        qtxt = f.read()
    aq = qtxt.split("## Approved question", 1)[1].split("\n", 1)[1].strip()
    L.append("> " + aq)
    L.append("")
    L.append(f"**Verdict: {vd}**" + (" — clauses met: " + "; ".join(met) + "." if met else "."))
    L.append("")
    L.append("Status of every refutation clause (clause text verbatim from `.lab/QUESTION.md`; operational tests of "
             "PROTOCOL 2.3, lines 118-124):")
    L.append("")
    frag = ['"the one-sided 95% Clopper-Pearson lower bound on the held-out day-level avoidable-shortfall rate under the certificate exceeds α"',
            '"if any held-out day whose realised errors stay inside the issued bounds shows an avoidable shortfall"',
            '"if neither certified inner policy\'s held-out fuel is below load-following\'s"',
            '"if at κ < 1 the rollout shield reaches the certificate\'s avoidable-shortfall rate with less fuel than the certificate beyond a margin fixed at G1"',
            '"the \'only where\' part is refuted if at κ ≥ 1 the certificate has fewer avoidable-shortfall days than the rollout shield at no more fuel beyond the same margin"']
    for f_ in frag:
        if f_.strip('"') not in aq:
            raise RuntimeError(f"clause fragment not verbatim in QUESTION.md: {f_}")
    L.append("| # | clause (verbatim) | held-out status |")
    L.append("|---|---|---|")
    L.append(f"| 1 | {frag[0]} | {'**MET** at ' + ', '.join(cl[1]) if cl[1] else 'not met in any of the 8 confirmatory cells'} |")
    L.append(f"| 2 | {frag[1]} | {'**MET** (' + str(cl[2]) + ' cases)' if cl[2] else 'not met (explicit zero: 0 cases)'} |")
    L.append(f"| 3 | {frag[2]} | {'**MET** at κ ' + ', '.join(cl[3]) if cl[3] else 'not met at any κ'} |")
    L.append(f"| 4 | {frag[3]} | {'**MET** at κ ' + ', '.join(cl[4]) if cl[4] else 'not met at κ 0.8 or κ_low'} |")
    L.append(f"| 5 | {frag[4]} | {'**MET** at κ ' + ', '.join(cl[5]) if cl[5] else 'not met at κ 1.0 or 1.2'} |")
    L.append("")
    L.append("Verdict rule (pre-registered readings only): REFUTED if any clause is met; SUPPORTED only if none is met and Q1 "
             "overall (every cell supported, clause-2 count 0), Q2 overall and Q3 at κ < 1 ('certificate beats rollout') are "
             "all supported; otherwise INCONCLUSIVE.")
    L.append("")
    L.append("## Data and integrity (held-out)")
    L.append(f"- Usable held-out site-days: primary {n_p} (" + ", ".join(f"{s} {len(ctx.days[s])}" for s in PRIMARY) +
             f"); 8-site pool {n_8} (" + ", ".join(f"{s} {len(ctx.days[s])}" for s in POOL_ADDED) + " added). MPC runs on "
             f"every held-out primary day, n = {sum(len(ctx.mpc_days[s]) for s in PRIMARY)} (PROTOCOL 8; G2 packet D3). "
             "POWER.md planned 287 / 561.")
    L.append(f"- Every E cell present, every arm of PROTOCOL 4.1 present (unshielded MPC is evaluation-only, 5.3), every arm "
             f"on exactly the held-out day list; one code hash ({HELDOUT_SHA[:12]}...) in all manifests: "
             f"{'yes' if not ctx.anomalies else 'NO, see anomalies'}.")
    if ctx.anomalies:
        L.append("- **Anomalies:**")
        for a in ctx.anomalies[:50]:
            L.append(f"  - {a}")
    L.append("- SAC policies, rollout c, κ_low, σ, levels and sizing are the frozen evaluation-stage ones "
             "(`tables/training_eval.csv`, `tables/ctune_eval.csv`); only the ACI state moves (5.7).")
    L.append("")
    # ---------------- Q1
    L.append("## Q1 (held-out): coverage and soundness")
    L.append("Rule quoted verbatim from PROTOCOL.md:369-381 (5.1) and the Q1 row of 2.2, PROTOCOL.md:108; see the evaluation "
             "section below for the full quotation. The line that decides each cell (PROTOCOL.md:370-374):")
    L.append("")
    L.append("> " + P(371, 374, "bound computed on").replace("\n", "\n> "))
    L.append("")
    L.append("φ used: max(0.371, φ̂_dev) with φ̂_dev fixed before G2 on the evaluation stage (`tables/phi_dev_eval.csv`; "
             "0.371 in every cell); DEFF recomputed from the held-out block lengths (m = n / sites, reading R-a).")
    L.append("")
    L.append("| κ | class | α | sites | k | n | raw CP UB | raw CP LB | DEFF | eff-n CP UB | eff-n CP LB | decision | raw rule A | LOSO flip | reading flip |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for r in ctx.tables["q1"]:
        if r["bound"] != "aci" or r["role"].startswith("secondary (alpha 0.05, primary"):
            continue
        L.append(f"| {r['kappa']} | {r['cls']} | {r['alpha']} | {r['sites']} | {r['k']} | {r['n']} | {r['raw_cp_upper']:.4f} | "
                 f"{r['raw_cp_lower']:.4f} | {r['deff']:.3f} | {r['eff_cp_upper']:.4f} | {r['eff_cp_lower']:.4f} | "
                 f"**{r['decision']}** | {r['raw_rule_A_decision']} | {r.get('loso_flip', '')} | {r['reading_changes_decision']} |")
    L.append("")
    L.append("Rows with α 0.10 / primary are the 8 confirmatory cells; α 0.05 / pool8 rows are secondary (SAC class). "
             "MPC rows carry the 5.6 flag where it applies (`mpc_flag_5_6` in `tables/q1_heldout.csv`).")
    L.append("")
    L.append(f"**Clause 2 (D2 option A listing):** {ctx.clause2_count} covered site-days with A_δ > τ_A over every certified arm "
             f"({sum(a['site_days'] for a in ctx.tables['c2arms'])} certified run-days checked; all bound types, both α, all "
             "κ, d and inner policies incl. never_on and random, all 8 sites).")
    if ctx.clause2_count:
        L.append("")
        L.append("| site | day | κ | d | arm | A (kWh) | S | q_used | trace_steps | trace_path |")
        L.append("|---|---|---|---|---|---|---|---|---|---|")
        for c in ctx.tables["c2cases"]:
            L.append(f"| {c['site']} | {c['day']} | {c['kappa']} | {c['d']} | {c['arm']} | {c['A_kWh']:.6g} | {c['S']:.4g} | "
                     f"{c['q_used']:.4g} | {c['trace_steps']} | {c['trace_path']} |")
    else:
        L.append("Explicit zero: no held-out case to list (`tables/q1_heldout_clause2_cases.csv`).")
    L.append("")
    L.append(f"**Q1 held-out decision:** supported in {nd['supported']}, inconclusive in {nd['inconclusive']}, refuted in "
             f"{nd['refuted']} of 8 confirmatory cells; clause-2 count {ctx.clause2_count}. Q1 overall (every cell supported and "
             f"count 0): **{q1o}**.")
    L.append("")
    L.append("**Secondary (5.1):** per-run rates `tables/q1_heldout_perrun.csv`; constant ε, split conformal and α 0.05 on "
             "primary sites: rows labelled secondary in `tables/q1_heldout.csv`; per-site k_s/n_s and leave-one-site-out: "
             "`tables/q1_heldout_sites.csv`.")
    L.append("")
    L.append("**ACI bounds on the held-out block (5.1 secondary; recorded α_{d1} from `tables/aci_eval.csv`)**. Block bound "
             "α + (α_{d1} + γ)/(nγ) on the held-out err rate; all-days Prop. 4.1 bound |mean err − α| ≤ (max(α_1, 1 − α_1) + "
             "γ)/(Tγ) over evaluation + held-out days (α_1 = α on the first evaluation day):")
    L.append("")
    L.append("| site | α | n | held-out err rate | α_{d1} | block bound | holds | T (all days) | all-days err rate | Prop. 4.1 half-width | holds | miss rate |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for a in ALPHAS:
        for s in POOL:
            r = ctx.aci[(s, a)]
            L.append(f"| {s} | {a} | {r['n']} | {r['aci_err_rate']:.4f} | {r['alpha_d1_recorded']:.3f} | {r['block_bound']:.4f} | "
                     f"{r['block_bound_holds']} | {r['alldays_T']} | {r['alldays_err_rate']:.4f} | "
                     f"{r['prop41_alldays_bound_abs']:.4f} | {r['prop41_alldays_holds']} | {r['issued_bound_miss_rate']:.4f} |")
    for a in ALPHAS:
        r = ctx.aci[("primary", a)]; r8 = ctx.aci[("pool8", a)]
        L.append(f"- α {a}: primary pooled err rate {r['aci_err_rate']:.4f} (95% CP {r['err_cp_lo']:.4f}-{r['err_cp_hi']:.4f}), "
                 f"issued-bound miss rate {r['issued_bound_miss_rate']:.4f}; 8-site pool err {r8['aci_err_rate']:.4f}, miss "
                 f"{r8['issued_bound_miss_rate']:.4f} (R7 reporting condition: separate quantities).")
    r5 = {a: sum(r["R5_aci"] for r in ctx.tables["modes"] if r["alpha"] == a) for a in ALPHAS}
    r7 = {a: sum(r["R7_aci"] for r in ctx.tables["modes"] if r["alpha"] == a) for a in ALPHAS}
    f3 = sum(r["F3_days_any_cert_arm"] for r in ctx.tables["modes"])
    L.append(f"- R5 days (ACI, 8 sites): α 0.10 {r5[0.10]}, α 0.05 {r5[0.05]}; R7 days: {r7[0.10]}, {r7[0.05]}; F3 days: {f3} "
             "(`tables/modes_heldout.csv`). Σerr identity and mode recursion from α_{d1}: `identity_ok`, `modes_consistent` in "
             "`tables/aci_heldout.csv`.")
    L.append("")
    # ---------------- censoring
    L.append("## Censoring rule (a) sensitivity (5.6; held-out Q1 and Q2 only; SENSITIVITY, not confirmatory)")
    L.append("Rule (verbatim, PROTOCOL.md:415): \"" + "Sensitivity:" + P(415, 415, "outcome.").split("Sensitivity:", 1)[1].rstrip() + "\"")
    L.append("")
    L.append("Computed from the held-out cache's per-slot `outage` field (`heldout/sites_heldout_v3.pkl`) with **no "
             "re-simulation**: the rule-(a) day set is a subset of the rule-(b) usable days, and the days rule (a) keeps have the "
             "same truth series under both rules (imputation donors are outage-free days either way), so their existing run "
             "records are used. What this cannot reproduce exactly: a rule-(a) data set would also remove the dropped days from "
             "the ACI sequence and from the SoC carried across days, which changes levels and states on later days; that part "
             "needs re-simulation and is not done. The fitted artefacts (forecaster, σ, levels, sizing, c, SAC policies) are the frozen rule-(b) ones; calibration was not refitted under rule (a). Where many days vanish (S15 keeps 22 of 60, S13 none) the sensitivity is weak evidence. Primary reading R-h: an operating day is dropped if either calendar day it "
             "overlaps has > 1 h of outage (C5); alternative: > 1 h inside [ds, de).")
    L.append("")
    L.append("| site | usable (rule b) | kept (rule a, C5) | dropped | kept (alt. reading) |")
    L.append("|---|---|---|---|---|")
    for r in cens_sites:
        L.append(f"| {r['site']} | {r['usable_rule_b']} | {r['kept_rule_a']} | {r['dropped_rule_a']} | {r['kept_rule_a_alt_opday']} |")
    L.append("")
    L.append("| reading | Q | κ | class | k/n or n | estimate | interval | decision | rule (b) decision | changes |")
    L.append("|---|---|---|---|---|---|---|---|---|---|")
    for r in cens:
        if r["question"] == "Q1":
            L.append(f"| {r['reading']} | Q1 | {r['kappa']} | {r['cls']} | {r['k']}/{r['n']} | DEFF {r['deff']:.3f} | eff-n CP "
                     f"[{r['eff_cp_lower']:.4f}, {r['eff_cp_upper']:.4f}] | {r['decision']} | {r['rule_b_decision']} | {r['changes']} |")
        else:
            L.append(f"| {r['reading']} | Q2 | {r['kappa']} | {r['cls']} | {r['n']} | {r['mean_delta_L_per_day']:.3f} L "
                     f"(excess {r['excess_pct_of_lf']:.1f}% of LF; {r['cert_fuel_over_lf']:.2f}× LF) | [{r['ci95_lo']:.3f}, {r['ci95_hi']:.3f}] Holm p {r['holm_p']:.4f} | "
                     f"{r['decision']} (κ cell) | {r['rule_b_decision']} | {r['changes']} |")
    nchg = sum(r["changes"] for r in cens if r["reading"].startswith("rule (a), calendar"))
    L.append("")
    L.append(f"Decisions changed by rule (a) (C5 reading): {nchg} of {sum(1 for r in cens if r['reading'].startswith('rule (a), calendar'))} "
             "rows (`tables/censoring_a_heldout.csv`).")
    L.append("")
    # ---------------- Q2
    L.append("## Q2 (held-out): cost against load-following")
    L.append("Deciding line (verbatim, PROTOCOL.md:109, Q2 row of 2.2, decision-rule cell): \"" +
             P(109, 109, "| Q2 |").split(" | ")[5].strip() + "\"")
    L.append("")
    L.append("| κ | class | n | mean Δ^LF (L/site-day) | excess, % of LF | cert fuel / LF | 95% CI | p_boot | Holm p | Holm sig. | t (p) | disagree | above LF |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for r in ctx.tables["q2"]:
        if not r.get("role", "").startswith("confirmatory"):
            continue
        L.append(f"| {r['kappa']} | {r['cls']} | {r['n_site_days']} | {r['mean_delta_L_per_day']:.3f} | {r['excess_pct_of_lf']:.1f} | {r['cert_fuel_over_lf']:.2f} | "
                 f"[{r['ci95_lo']:.3f}, {r['ci95_hi']:.3f}] | {r['p_boot']:.4f} | {r['holm_p']:.4f} | {r['holm_sig']} | "
                 f"{r['t_stat']:.2f} ({r['p_t']:.4f}) | {r['disagree_boot_vs_t']} | {r['demonstrably_above_lf']} |")
    L.append("")
    _cr = [r["cert_fuel_over_lf"] for r in ctx.tables["q2"] if r.get("role", "").startswith("confirmatory")]
    _ex = [r["excess_pct_of_lf"] for r in ctx.tables["q2"] if r.get("role", "").startswith("confirmatory")]
    L.append(f"'excess, % of LF' is the excess Δ^LF as a share of mean LF fuel, not total fuel: certified fuel is "
             f"{min(_cr):.2f}-{max(_cr):.2f}× LF fuel (excess {min(_ex):.0f}-{max(_ex):.0f}% of LF) over the 8 "
             "confirmatory rows (`cert_fuel_over_lf`).")
    L.append("")
    for k in KAPPAS:
        d, sig = ctx.q2dec[k]
        clr = [c for c in ctx.tables["cl"] if c["kappa"] == k][0]
        L.append(f"- κ {k}: **{d}** (Holm-significant: {', '.join(sig) if sig else 'neither'}); classifier: {clr['classifier']}; "
                 f"unshielded SAC Δ^LF {fmt(clr['SAC_unsh_delta'])} L [{fmt(clr['SAC_unsh_ci_lo'])}, {fmt(clr['SAC_unsh_ci_hi'])}].")
    L.append(f"\n**Q2 held-out decision:** {q2o} (supported only if every κ cell is supported; refuted if any cell is refuted).")
    if ctx.mpc_flags:
        L.append("MPC cells flagged under 5.6 (> 5% of solves timed out or had no incumbent): " +
                 "; ".join(f"κ {r['kappa']} {r['arm']} {r['site']} ({100 * r['share']:.1f}%)" for r in ctx.mpc_flags) + ".")
    else:
        L.append("No held-out MPC cell exceeded 5% time-limit or no-incumbent solves (`tables/mpc_heldout.csv`).")
    L.append("Unshielded MPC exists on the evaluation stage only (5.3), so the MPC 'certificate costly' classifier and the MPC "
             "give-back G are **not computable on the held-out stage**. Classifier and SAC G: `tables/q2_heldout_classifier.csv`.")
    L.append("")
    # ---------------- Q3
    L.append("## Q3 (held-out): certificate against the rollout shield")
    L.append("Decision table verbatim in the evaluation section (PROTOCOL.md:399-405). Deciding condition for κ < 1 "
             "(verbatim, PROTOCOL.md:401-402) and κ ≥ 1 (PROTOCOL.md:404):")
    L.append("")
    L.append("> " + P(401, 402, "| κ < 1 | supported").replace("\n", "\n> "))
    L.append("> " + P(404, 404, "| κ ≥ 1 |"))
    L.append("")
    L.append("| κ | cert AS run-days | roll AS run-days | Δr | LB Δr | ΔF = F_cert − F_roll | UB(F_cert − F_roll) | UB(F_roll − F_cert) | m (L) | decision |")
    L.append("|---|---|---|---|---|---|---|---|---|---|")
    for k in KAPPAS:
        r = ctx.q3[k]
        L.append(f"| {k} | {r['cert_as_rundays']} | {r['roll_as_rundays']} | {r['delta_r']:.4f} | {r['lb_delta_r']:.4f} | "
                 f"{r['delta_F_cert_minus_roll']:.3f} | {r['ub_Fcert_minus_Froll']:.3f} | {r['ub_Froll_minus_Fcert']:.3f} | "
                 f"{r['margin_M']:.3f} | **{r['decision']}** |")
    L.append("")
    for k in KAPPAS:
        r = ctx.q3[k]
        L.append(f"- κ {k}: AS better = {r['as_better']}; UB(F_cert − F_roll) < m = {r['fuel_within_margin']}; rollout AS count "
                 f"≤ certificate's = {r['rollout_count_le_cert']}; UB(F_roll − F_cert) < −m = {r['rollout_cheaper_beyond_margin']}; "
                 f"union-count reading changes decision = {r['reading_changes_decision']}. MDD (κ ≥ 1 reporting): AS share "
                 f"{r['mdd_as_share']}, fuel difference {r['mdd_fuel_pct_lf']:.1f}% of LF fuel.")
    L.append("")
    L.append(f"Run-days are over 20 SAC runs × {n_p} primary site-days. Secondary contrasts (W = 3d, α 0.05, ffref): "
             "`tables/q3_heldout_secondary.csv`; McNemar: `tables/q3_heldout_mcnemar.csv`; rates vs α: "
             "`tables/q3_heldout_rates.csv`. CE-MPC Q3 contrasts: not computable (no MPC × rollout arm in the 4.1 grid).")
    L.append("")
    L += ffref_lines(ctx)
    L.append("")
    # ---------------- Q4
    L.append("## Q4 (held-out; SECONDARY, no confirmatory decision)")
    for r in ctx.tables["q4bt"]:
        L.append(f"- SECONDARY α {r['alpha']} {r['bound']}: policy-free err rate {r['err_rate']:.4f} (95% CP "
                 f"{r['err_cp_lo']:.4f}-{r['err_cp_hi']:.4f}); window coverage {r['window_coverage_share']:.4f}; step coverage "
                 f"{r['step_coverage_share']:.4f}; ΔF vs LF κ 1.2/1.0/0.8/0.4 (seeds 101-105) " +
                 " / ".join(f"{r[f'dF_vs_LF_k{k}']:.2f}" for k in KAPPAS) + " L.")
    L.append("Tables: `q4_heldout_bounds.csv`, `q4_heldout_err_month.csv`, `nekoei_heldout.csv`, `q4_heldout_arms.csv`, "
             "`q4_heldout_secondary_sites.csv`; summary and the forced-step statistic in `analysis/EXPLORATORY.md`.")
    L.append("")
    # ---------------- stage comparison
    L.append("## Stage comparison (5.7): evaluation vs held-out decision")
    L.append("| question | κ | cell | evaluation | held-out | agree |")
    L.append("|---|---|---|---|---|---|")
    for r in comp:
        L.append(f"| {r['question']} | {r['kappa']} | {r['cell']} | {r['evaluation']} | {r['heldout']} | {r['agree']} |")
    dis = [r for r in comp if not r["agree"]]
    L.append("")
    if dis:
        L.append("**Disagreements between stages (stated per 5.7):**")
        for r in dis:
            L.append(f"- {r['question']} κ {r['kappa']} {r['cell']}: evaluation **{r['evaluation']}** → held-out "
                     f"**{r['heldout']}**" + (f" ({r.get('eval_k_n', '')} → {r.get('heldout_k_n', '')})" if r.get('eval_k_n') else "") + ".")
    else:
        L.append("No disagreement between stages.")
    L.append("The held-out decision is the confirmatory one (5.7). `tables/stage_comparison.csv`.")
    L.append("")
    L.append("## Readings added for the held-out stage")
    L.append("- R-g: MPC runs on every held-out day, so its bootstrap day indices are the all-days indices (5.2 'the same day "
             "indices for every arm in a resample'); at the evaluation stage MPC had its own 14-day set.")
    L.append("- R-h: censoring rule (a) at operating-day level by C5 (both calendar days ≤ 1 h outage); the within-day reading "
             "is reported beside it.")
    L.append("- Held-out `levels.json` field `alpha_first_day` holds the first evaluation day's α (the continued ACI object's "
             "history starts there); the held-out block bound uses the recorded α_{d1} of `tables/aci_eval.csv`, and the "
             "stored end states match α_{d1} + γΣ(α − err) at every site and α (`identity_ok`).")
    L.append("")
    L.append("---")
    L.append("")
    return L


def exploratory_md_heldout(ctx, forced):
    L = ["# EXPLORATORY and SECONDARY analyses: HELD-OUT stage", "",
         "Labelled as in the evaluation section below; nothing here is a confirmatory finding.", ""]
    L.append("## EXPLORATORY: forced steps per certified run-day (charter G2 finding M4)")
    L.append("PROTOCOL 2.1 lists forced steps among the intervention outcomes and 5.5 reports interventions descriptively; this "
             "distribution is not a pre-registered test, so it is EXPLORATORY. `forced` = steps (of 288) where the shield forced "
             "the fallback. Full table (both stages, per κ, arm set, and per primary site for SAC certified ACI α 0.10): "
             "`tables/forced_steps_by_stage.csv`. Paper macros from this table (all EXPLORATORY): `forcedShare*`, "
             "`forcedMedian*`, per primary site `forcedShare<stage><κ>SAC<site>`, and the modal value over all certified arms "
             "`forcedModal*` / `forcedModalCount*`.")
    L.append("")
    L.append("| stage | κ | arms | sites | run-days | mean | p10 | median | p90 | share of steps forced | modal value (count) |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|")
    for r in forced:
        if r["sites"] in ("primary", "8 sites") or r["sites"] == "S06":
            L.append(f"| {r['stage']} | {r['kappa']} | {r['arms']} | {r['sites']} | {r['run_days']} | {r['mean']:.1f} | "
                     f"{r['p10']:.0f} | {r['median']:.0f} | {r['p90']:.0f} | {r['share_steps_forced']:.3f} | "
                     f"{r['modal_value']} ({r['modal_count']}) |")
    s06 = [r for r in forced if r["stage"] == "evaluation" and r["sites"] == "S06"]
    if s06:
        L.append("")
        L.append("Charter M4 check (evaluation, S06, SAC certified ACI α 0.10, all κ pooled): modal `forced` value and count "
                 "per κ are in the S06 rows above; the charter's hand count was 273 on 4,720 of 7,040 run-days.")
        vals = {}
        for (s, k, d, arm), R in ctx["eval"].rec.items():
            if s == "S06" and arm.endswith("|cert_aci_0.10") and arm.startswith("SAC"):
                for r in R.values():
                    vals[r["forced"]] = vals.get(r["forced"], 0) + 1
        tot = sum(vals.values()); mv = max(vals, key=lambda x: vals[x])
        L.append(f"Scripted: modal value {mv} on {vals[mv]} of {tot} run-days.")
    L.append("")
    h = ctx["held"]
    L.append("## EXPLORATORY: per-site Q1 bounds, held-out SAC confirmatory cells (red-team T8)")
    L.append("No per-site decision is pre-registered (5.1 reports k_s/n_s and leave-one-site-out only). Raw = one-sided 95% CP "
             "upper on k_s/n_s; eff = effective-n upper with the cell's φ and a single-site block m = n_s. Macros "
             "`qOneHeld<κ>SAC<site>{k,n,RawUB,EffUB}`.")
    L.append("| κ | site | k_s/n_s | raw UB | DEFF | eff UB |")
    L.append("|---|---|---|---|---|---|")
    for r in site_q1_rows(h):
        L.append(f"| {r['kappa']} | {r['site']} | {r['k_s']}/{r['n_s']} | {r['raw_cp_upper']:.3f} | {r['deff_site']:.3f} | "
                 f"{r['eff_cp_upper']:.3f} |")
    L.append("")
    ur, up = uplift_rows(forced)
    L.append("## EXPLORATORY: reconstructed-PV uplift vs forced-step share (red-team T1)")
    L.append("`recon_uplift` (reconstructed minus measured PV energy, share of measured; `results/pilot/curtailment.csv`, "
             "calibration/development data) per primary site: " + ", ".join(f"{s} {up[s][0]:.3f}" for s in PRIMARY) +
             ". Spearman ρ across the 4 primary sites between uplift and the share of steps forced (SAC certified ACI α 0.10) "
             "per stage and κ; with 4 sites ρ is descriptive only (no test). Association, not cause. Macros `pvUplift<site>`, "
             "`forcedUpliftRho<stage><κ>`.")
    L.append("| stage | κ | " + " | ".join(f"forced {s}" for s in PRIMARY) + " | ρ |")
    L.append("|---|---|" + "---|" * (len(PRIMARY) + 1))
    for r in ur:
        L.append(f"| {r['stage']} | {r['kappa']} | " + " | ".join(f"{r['forced_' + s]:.3f}" for s in PRIMARY) +
                 f" | {r['spearman_rho']:.2f} |")
    L.append("")
    L.append("## SECONDARY: Q3 sensitivity contrasts (held-out)")
    L.append("| contrast | κ | Δr | LB Δr | ΔF | UB(F_cert − F_roll) | decision-table outcome |")
    L.append("|---|---|---|---|---|---|---|")
    for r in h.tables["q3s"]:
        L.append(f"| {r['role'][11:]} | {r['kappa']} | {r['delta_r']:.4f} | {r['lb_delta_r']:.4f} | "
                 f"{r['delta_F_cert_minus_roll']:.3f} | {r['ub_Fcert_minus_Froll']:.3f} | {r['decision']} |")
    L.append("")
    L.append("## SECONDARY: certificate and rollout rates against α (held-out; union over 20 SAC runs, primary sites)")
    for r in h.tables["q3r"]:
        L.append(f"- κ {r['kappa']} {r['arm']}: {r['k']}/{r['n']} (one-sided 95% CP upper {r['cp_upper_95']:.4f})")
    L.append("")
    L.append("## EXPLORATORY: secondary (pool-added) sites (held-out), certificate ACI α 0.05, union over 20 SAC runs")
    for r in h.tables["q4s"]:
        L.append(f"- κ {r['kappa']} {r['site']}: {r['k']}/{r['n']}")
    L.append("")
    L.append("Other held-out secondary/exploratory tables: `q4_heldout_arms.csv` (starts, interventions, cross-day harm, "
             "compute time), `nekoei_heldout.csv`.")
    L.append("")
    L.append("---")
    L.append("")
    return L


def main():
    if "--derive-outage" in sys.argv[1:]:
        return derive_outage()
    if not os.path.isdir(RAW) or not any(c.startswith("E_evaluation_") for c in os.listdir(RAW)):
        print("analyse.py: no scored evaluation-stage results in results/raw", file=sys.stderr)
        return 1
    ctx_e = run("evaluation")
    ctx_e.stage = "evaluation"
    ho = [c for c in os.listdir(RAW) if c.startswith("E_heldout_")]
    done = ho and all(os.path.exists(os.path.join(RAW, c, "DONE.json")) for c in ho)
    if not done:
        numbers(ctx_e)
        with open(os.path.join(ROOT, "analysis", "RESULTS.md"), "w") as f:
            f.write("\n".join(ctx_e.results_lines) + "\n")
        with open(os.path.join(ROOT, "analysis", "EXPLORATORY.md"), "w") as f:
            f.write("\n".join(ctx_e.exploratory_lines) + "\n")
        print(f"analyse.py: done, evaluation stage only ({len(ctx_e.anomalies)} anomalies; clause-2 count "
              f"{ctx_e.clause2_count})")
        return 0
    # held-out stage: once, same code paths and rules (PROTOCOL 5.7; G2 charter condition 6)
    ctx_h = run("heldout", ctx_e)
    ctx_h.stage = "heldout"
    ctx_h.tables["c2cases"] = ctx_h.clause2_cases
    cens, cens_sites, _ = censoring_a(ctx_h, ctx_e)
    write_table("censoring_a_heldout", cens, list(OrderedDict.fromkeys(k for r in cens for k in r)),
                "SENSITIVITY (5.6): censoring rule (a) on the held-out Q1 and Q2 decisions (subset of rule-(b) runs)")
    write_table("censoring_a_heldout_sites", cens_sites, list(cens_sites[0].keys()),
                "SENSITIVITY (5.6): held-out usable days kept by censoring rule (a), per site")
    comp = stage_compare(ctx_e, ctx_h)
    write_table("stage_comparison", comp, list(OrderedDict.fromkeys(k for r in comp for k in r)),
                "Stage comparison (5.7): evaluation vs held-out decision per question and kappa cell")
    forced = forced_steps(ctx_e, ctx_h)
    write_table("forced_steps_by_stage", forced, list(forced[0].keys()),
                "EXPLORATORY (charter M4): forced steps per certified run-day by kappa and stage")
    vd, met = verdict(ctx_h)
    set_stage("heldout")
    numbers(ctx_e, ctx_h, dict(verdict=vd, forced=forced, cens_sites=cens_sites, cens=cens))
    with open(os.path.join(ROOT, "analysis", "RESULTS.md"), "w") as f:
        f.write("\n".join(results_md_heldout(ctx_h, ctx_e, cens, cens_sites, comp, forced) + ctx_e.results_lines) + "\n")
    with open(os.path.join(ROOT, "analysis", "EXPLORATORY.md"), "w") as f:
        f.write("\n".join(exploratory_md_heldout(dict(eval=ctx_e, held=ctx_h), forced) + ctx_e.exploratory_lines) + "\n")
    print(f"analyse.py: done (evaluation {len(ctx_e.anomalies)} anomalies, clause-2 {ctx_e.clause2_count}; held-out "
          f"{len(ctx_h.anomalies)} anomalies, clause-2 {ctx_h.clause2_count}; verdict {vd})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
