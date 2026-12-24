"""Numerical attempt to break P1 and P2 (theory/P1_P2_sketch.md). numpy only, synthetic arrays only, fixed seeds.
Reads no file. Never touches data/raw or heldout/. Run: python3 -I theory/check_p1p2.py

Model: the predecessor single-bus plant and (R*, C) shield (minigrid-shield experiments/sim/{plant,reserve}.py), re-implemented
here with three changes that the sketch states as rules: (i) a general terminal value r_L for the reserve recursion, (ii) a window
whose recursion clips at s_max is rejected (forced fallback) instead of assumed away (replaces predecessor A5), (iii) candidates
are de-duplicated on exact tuples, so the exact fallback F is always the last candidate (removes predecessor A7).
Synthetic plant at 15-min steps (T = 96 per day) to keep pure-Python run time short. Every value is synthetic and ASSUMED.
"""
import time
import numpy as np

TAU_A = 1e-6          # kWh, avoidable-shortfall decision tolerance (as predecessor)
NEG = -1e3            # finite stand-in for Q(beta) = -inf (score never below NEG/2 here)
POS = 1e6             # stand-in for q = +inf; by rule D2 the shield is bypassed and F is applied all day
TOL_S = 1e-9          # kWh, reserve-test tolerance (as predecessor)


class Par:
    def __init__(self, kappa=0.8, d=2, p_inv=120.0, batt=400.0):
        self.dt = 0.25; self.T = 96
        self.p_inv = p_inv; self.eta_c = 0.95; self.eta_d = 0.95
        self.s_min = 0.2 * batt; self.s_max = batt
        self.pg = kappa * 100.0; self.pg_min = 0.3 * self.pg; self.d = d


# ------------------------------------------------------------------ plant (same equations as predecessor plant.py)
def plant(p, s, on, rem, cmd, gf, bc, x):
    if cmd:
        if not on: on, rem = True, p.d
    else:
        on, rem = False, 0
    if on and rem == 0:
        g = min(max(gf * p.pg, p.pg_min), p.pg)
    else:
        g = 0.0
    net = x - g
    un = 0.0
    if net > 0:
        cap = min(bc * p.p_inv, max(0.0, (s - p.s_min) * p.eta_d / p.dt))
        pd = min(net, cap); un = net - pd; s2 = s - pd / p.eta_d * p.dt
    else:
        cap = min(p.p_inv, max(0.0, (p.s_max - s) / (p.eta_c * p.dt)))
        s2 = s + min(-net, cap) * p.eta_c * p.dt
    rem2 = rem - 1 if (on and rem > 0) else rem
    return s2, on, rem2, un


def rho(p, on, rem):
    return rem if on else p.d


def reserve(p, u, rh, r_term):
    """Backward recursion r_L = r_term, r_k = min(s_max, max(s_min, r_{k+1} + c_k)); returns (r_0, infeasible). O(len(u))."""
    r = r_term; inf = r_term > p.s_max + 1e-12
    for k in range(len(u) - 1, -1, -1):
        D = u[k] - (p.pg if k >= rh else 0.0)
        c = min(D, p.p_inv) * p.dt / p.eta_d if D > 0 else -min(-D, p.p_inv) * p.dt * p.eta_c
        r = r + c
        if r < p.s_min: r = p.s_min
        elif r > p.s_max: r = p.s_max; inf = True
    return r, inf


def commitment_ok(p, on, rem, rem2, on2, ub):
    m = rem2 if on2 else p.d
    rem_now = rem if on else p.d
    for j in range(1, min(m, len(ub) - 1) + 1):
        v = ub[j] - p.p_inv
        if v > 0:
            fb = v - (p.pg if j >= rem_now else 0.0)
            if v > max(fb, 0.0) + 1e-9: return False
    return True


def shield(p, s, on, rem, ub, r_term, a):
    """ub[0] = bound at current step, ub[1:] = rest of window; r_term = terminal reserve at window end.
    Returns (action, admitted?)."""
    cmd, gf, bc = a
    cands = [(cmd, gf, bc), (cmd, gf, 1.0), (1.0, gf, 1.0), (1.0, 1.0, 1.0)]
    seen = []
    gF = p.pg if (on and rem == 0) or ((not on) and p.d == 0) else 0.0
    unav0 = max(0.0, ub[0] - gF - p.p_inv)
    tol_p = 1e-9 + TOL_S * p.eta_d / p.dt          # D4: power tolerance >= reserve tolerance * eta_d / dt
    for c in cands:
        key = (c[0] > 0.5, c[1], c[2])
        if key in seen: continue
        seen.append(key)
        s2, on2, rem2, un = plant(p, s, on, rem, c[0] > 0.5, c[1], c[2], ub[0])
        R, inf = reserve(p, ub[1:], rho(p, on2, rem2), r_term)
        if inf: continue                                   # rule (ii): infeasible window never certifies
        if s2 >= R - TOL_S and un <= unav0 + tol_p and commitment_ok(p, on, rem, rem2, on2, ub):
            return c, True
    return (1.0, 1.0, 1.0), False


# ------------------------------------------------------------------ synthetic profiles
def day_profile(rng):
    T = 96; h = (np.arange(T) + 0.5) * 0.25
    load = 25 + 15 * np.exp(-((h - 7.5) / 1.2) ** 2) + rng.uniform(50, 85) * np.exp(-((h - 20) / 1.6) ** 2)
    pv = 160 * rng.uniform(0.2, 1.0) * np.clip(np.sin(np.pi * (h - 6) / 12), 0, None)
    return load - pv


def hourly(rng, lo, hi, T=96):
    return np.repeat(rng.uniform(lo, hi, T // 4), 4)        # hour-varying, constant within each hour


POLICIES = ["random", "never_on", "ration", "minload_flicker", "late_on"]


def propose(name, t, rng):
    if name == "random": return (float(rng.random() < 0.5), float(rng.random()), float(rng.random()))
    if name == "never_on": return (0.0, 0.0, 1.0)
    if name == "ration": return (0.0, 0.0, 0.0)
    if name == "minload_flicker": return (float(t % 2), 0.0, 0.5)
    if name == "late_on": return (float(t >= 84), 1.0, 1.0)


def errors_inside(u, mode, rng, scale):
    """x <= u at every step (one-sided coverage), adversarial shapes."""
    T = len(u)
    if mode == "worst": return u.copy()
    if mode == "random": return u - rng.uniform(0, 2 * scale, T)
    if mode == "bang": return u - 2 * scale * (rng.random(T) < 0.5)
    if mode == "evening": return np.where(np.arange(T) >= 68, u, u - 2 * scale)
    if mode == "drop": return u - 3 * scale * rng.random() - rng.uniform(0, scale, T)


# ------------------------------------------------------------------ one-day episode (scored setting of predecessor)
def run_day(p, x, ub_of_t, s0, pol, rng, on0=False, rem0=0, r_term_of_t=None, k_reissue=None, stats=None):
    """ub_of_t(t) -> bound array for steps t..window end; r_term_of_t(t) -> terminal value (default s_min).
    Returns (U_C, U_F0, n_admitted, forced_after_first_admission, end_state)."""
    s, on, rem = s0, on0, rem0
    sF, onF, remF = s0, on0, rem0
    UC = UF = 0.0; nadm = 0; forced_after = 0; first = None
    for t in range(len(x)):
        ub = ub_of_t(t)
        rt = p.s_min if r_term_of_t is None else r_term_of_t(t)
        if pol == "F_all_day": a, adm = (1.0, 1.0, 1.0), False
        else: a, adm = shield(p, s, on, rem, ub, rt, propose(pol, t, rng))
        if adm:
            nadm += 1
            if first is None: first = t
        elif first is not None:
            forced_after += 1
            if stats is not None and k_reissue and t % k_reissue == 0: stats["forced_at_reissue"] += 1
        s, on, rem, un = plant(p, s, on, rem, a[0] > 0.5, a[1], a[2], x[t]); UC += un * p.dt
        sF, onF, remF, unF = plant(p, sF, onF, remF, True, 1.0, 1.0, x[t]); UF += unF * p.dt
    return UC, UF, nadm, forced_after, (s, on, rem)


# ================================================================== CHECKS
def check_P1i(rng, n=1500):
    """P1(i): per-step hour-varying eps_t, x <= nhat + eps_t everywhere -> A <= TAU_A, for any inner policy."""
    worst = 0.0; viol = 0; cnt = 0; adm = 0
    for i in range(n):
        p = Par(kappa=rng.choice([0.6, 0.8, 1.0, 1.2]), d=int(rng.choice([0, 1, 2, 4])), p_inv=float(rng.choice([120, 90, 60])))
        nh = day_profile(rng); eps = hourly(rng, 0, 30); u = nh + eps
        x = errors_inside(u, ["worst", "random", "bang", "evening", "drop"][i % 5], rng, eps.max() + 1)
        UC, UF, na, _, _ = run_day(p, x, lambda t: u[t:], rng.uniform(p.s_min, p.s_max), POLICIES[i % 5], rng)
        A = UC - UF; worst = max(worst, A); viol += A > TAU_A; cnt += 1; adm += na
    return dict(episodes=cnt, violations=int(viol), max_A_kWh=worst, admitted_steps=adm)


def check_P1i_EF(rng, n=300):
    """Expected failure: errors exceed eps_t on evening steps (x = u + delta)."""
    brk = 0; worst = 0.0
    for i in range(n):
        p = Par(kappa=0.6, d=2)
        nh = day_profile(rng); eps = hourly(rng, 0, 30); u = nh + eps
        x = u + np.where(np.arange(96) >= 70, rng.uniform(10, 60), 0.0)
        UC, UF, _, _, _ = run_day(p, x, lambda t: u[t:], rng.uniform(p.s_min, p.s_max), POLICIES[i % 5], rng)
        brk += (UC - UF) > TAU_A; worst = max(worst, UC - UF)
    return dict(episodes=n, broke=int(brk), max_A_kWh=worst)


def check_monotone(rng, n=3000):
    """R* is non-decreasing in each eps_k with slope in [0, dt/eta_d] (feasible windows)."""
    p = Par(); bad = 0; tested = 0
    for _ in range(n):
        u = day_profile(rng) + hourly(rng, 0, 30); rh = int(rng.integers(0, 5)); k = int(rng.integers(0, 96)); dl = rng.uniform(0, 20)
        r0, i0 = reserve(p, u, rh, p.s_min); u2 = u.copy(); u2[k] += dl; r1, i1 = reserve(p, u2, rh, p.s_min)
        if i0 or i1: continue
        tested += 1
        if r1 < r0 - 1e-12 or r1 - r0 > dl * p.dt / p.eta_d + 1e-12: bad += 1
    return dict(pairs=tested, violations=bad)


def window_score(x, nh, sig):
    return float(np.max((x - nh) / sig))


def aci_quantile(past, beta):
    if beta > 1: return POS
    if beta < 0: return NEG
    return float(np.quantile(past, beta, method="higher")) if len(past) else POS


def check_P1ii(rng, N=600, alpha=0.1, gamma=0.05, shift="drift"):
    """ACI on days with window-level score max_h (x_h - nhat_h)/sigma_h; eps_t = q_d sigma_t. Arbitrary (non-exchangeable) error
    sequence. Checks: (a) A_d > TAU_A implies err_d = 1; (b) Prop 4.1 bound; (c) interval bound for every contiguous block."""
    p = Par(kappa=0.8, d=2)
    a_t = alpha; past = list(np.abs(rng.normal(0, 1.5, 30)))  # synthetic calibration scores (initial state)
    errs = []; Apos = []; bad_a = 0; n_qinf = 0; qinf_bad = 0
    for dday in range(N):
        nh = day_profile(rng); sig = hourly(rng, 3, 12)
        q = aci_quantile(past[-200:], 1 - a_t)
        u = nh + q * sig
        if shift == "drift": scale = 1.0 + 1.5 * np.sin(2 * np.pi * dday / 150) ** 2 + (2.0 if 300 <= dday < 360 else 0.0)
        else: scale = 3.0 if (dday // 40) % 2 else 0.5           # regime switches
        z = rng.standard_t(3, 96) * scale
        x = nh + z * sig
        S = window_score(x, nh, sig); err = int(S > q)
        s0 = rng.uniform(p.s_min, p.s_min + 120)
        if q >= POS:                                        # rule D2: q = +inf -> apply F all day
            UC, UF, _, _, _ = run_day(p, x, lambda t: u[t:], s0, "F_all_day", rng); n_qinf += 1
        else:
            UC, UF, _, _, _ = run_day(p, x, lambda t: u[t:], s0, POLICIES[dday % 5], rng)
        Ad = UC - UF > TAU_A
        if q >= POS: qinf_bad += int(Ad or err)
        bad_a += int(Ad and not err); errs.append(err); Apos.append(int(Ad)); past.append(S)
        a_t = a_t + gamma * (alpha - err)
    e = np.array(errs); bound = (max(alpha, 1 - alpha) + gamma) / (N * gamma)
    c = np.concatenate([[0], np.cumsum(e)]); worst_ex = 0.0
    for i in range(N):
        n = np.arange(1, N - i + 1); ex = (c[i + 1:] - c[i]) - n * alpha
        worst_ex = max(worst_ex, float(ex.max()))
    return dict(days=N, alpha=alpha, gamma=gamma, shift=shift, err_rate=float(e.mean()), shortfall_day_rate=float(np.mean(Apos)),
                shortfall_without_err=bad_a, prop41_gap=abs(float(e.mean()) - alpha), prop41_bound=bound,
                worst_block_excess_count=worst_ex, block_bound=(1 + 2 * gamma) / gamma,
                q_inf_days=n_qinf, q_inf_days_with_A_or_err=qinf_bad)


def check_per_step_not_enough(rng, N=2000, alpha=0.1):
    """Expected failure: per-step (marginal) 1-alpha bounds give window-level miscoverage far above alpha."""
    z = rng.standard_normal((N, 96)); qs = np.quantile(z[: N // 2], 1 - alpha, axis=0)
    miss = np.mean(np.any(z[N // 2:] > qs, axis=1))
    return dict(days=N // 2, per_step_alpha=alpha, window_miss_rate=float(miss))


# ------------------------------------------------------------------ P2: re-issued forecasts
def vintages_for_day(rng, nh_true, k, mode):
    """Vintages issued every k steps; each covers to day end. mode 'honest': forecasts scatter around truth;
    'optimistic_old': early vintages under-forecast the evening, later ones correct it (upward revision)."""
    V = []
    for tau in range(0, 96, k):
        if mode == "optimistic_old":
            bias = np.where(np.arange(96) >= 64, -rng.uniform(20, 50) * (1 - tau / 96), 0.0)
        else:
            bias = rng.normal(0, 8, 96)
        V.append(dict(tau=tau, nh=nh_true + bias, sig=hourly(rng, 3, 10)))
    return V


def eff_bound(V, t, q, rule):
    live = [v for v in V if v["tau"] <= t]
    bounds = [v["nh"][t:] + q * v["sig"][t:] for v in live]
    return bounds[-1] if rule == "latest" else np.min(bounds, axis=0)


def all_vintage_cover(V, q):
    """Pointwise min over vintages of their bound from their issue time on (the joint coverage event of the sketch)."""
    out = np.full(96, np.inf)
    for v in V:
        b = v["nh"] + q * v["sig"]; out[v["tau"]:] = np.minimum(out[v["tau"]:], b[v["tau"]:])
    return out


def check_P2_reissue(rng, n=800):
    res = {}
    for rule in ["latest", "intersection"]:
        viol = 0; worst = 0.0; forced = 0; ep = 0; st = dict(forced_at_reissue=0)
        for i in range(n):
            p = Par(kappa=rng.choice([0.6, 0.8, 1.0]), d=int(rng.choice([1, 2, 4])))
            nh = day_profile(rng); k = int(rng.choice([4, 8, 24])); q = rng.uniform(0.5, 3)
            V = vintages_for_day(rng, nh, k, "optimistic_old" if i % 2 else "honest")
            cov = all_vintage_cover(V, q)
            x = errors_inside(cov, ["worst", "random", "bang", "evening", "drop"][i % 5], rng, 10.0)
            UC, UF, na, fa, _ = run_day(p, x, lambda t: eff_bound(V, t, q, rule), rng.uniform(p.s_min, p.s_max), POLICIES[i % 5], rng,
                                     k_reissue=k, stats=st)
            A = UC - UF; viol += A > TAU_A; worst = max(worst, A); forced += fa; ep += 1
        res[rule] = dict(episodes=ep, violations=int(viol), max_A_kWh=worst, forced_steps_after_first_admission=forced,
                         forced_steps_at_reissue_steps=st["forced_at_reissue"])
    return res


def check_P2_EF_latest_only(rng, n=600):
    """Expected failure: x inside only the LATEST vintage's bound (not the older ones it relied on)."""
    brk = 0; worst = 0.0
    for i in range(n):
        p = Par(kappa=0.6, d=2); nh = day_profile(rng); q = 1.0; k = 24
        V = vintages_for_day(rng, nh, k, "optimistic_old")
        x = np.array([eff_bound(V, t, q, "latest")[0] for t in range(96)])
        UC, UF, _, _, _ = run_day(p, x, lambda t: eff_bound(V, t, q, "latest"), rng.uniform(p.s_min, p.s_min + 150), POLICIES[i % 5], rng)
        brk += (UC - UF) > TAU_A; worst = max(worst, UC - UF)
    return dict(episodes=n, broke=int(brk), max_A_kWh=worst)


# ------------------------------------------------------------------ P2: terminal condition, continuous multi-day operation
def periodic_reserve(p, ubar):
    """Closed-form terminal reserve: clipped backward recursion over TWO periods of the envelope, generator available,
    terminal s_min; returns per-phase R_bar[0..P-1] and infeasible flag. Exact for the infinite horizon if the per-period sum of
    c_k is <= 0 (sketch, Lemma T); +inf if it is > 0."""
    P = len(ubar); c = np.where(ubar - p.pg > 0, np.minimum(ubar - p.pg, p.p_inv) * p.dt / p.eta_d,
                                -np.minimum(p.pg - ubar, p.p_inv) * p.dt * p.eta_c)
    if c.sum() > 0: return np.full(P, np.inf), True
    r = p.s_min; out = np.zeros(2 * P); inf = False
    cc = np.concatenate([c, c])
    for k in range(2 * P - 1, -1, -1):
        r = r + cc[k]
        if r < p.s_min: r = p.s_min
        elif r > p.s_max: r = p.s_max; inf = True
        out[k] = r
    return out[:P], inf


def check_periodic_closed_form(rng, n=400):
    p = Par(kappa=0.8); maxdiff = 0.0; agree = 0; tested = 0
    for _ in range(n):
        ubar = day_profile(rng) + hourly(rng, 0, 40)
        Rb, inf = periodic_reserve(p, ubar)
        if np.isinf(Rb).any(): continue
        long_r, long_inf = reserve(p, np.tile(ubar, 60), 0, p.s_min)
        tested += 1; agree += (inf == long_inf)
        if not inf: maxdiff = max(maxdiff, abs(long_r - Rb[0]))
    return dict(envelopes=tested, flag_agreement=agree, max_abs_diff_kWh=maxdiff)


def run_continuous(p, rng, days, Lv, k, terminal, pol, envelope_ok=True):
    """Continuous operation, SoC and generator state carried across days. Vintage issued every k steps covering Lv steps
    (Lv < remaining episode). Reserve window = rest of latest vintage; terminal value s_min ('naive') or periodic R_bar
    ('periodic'). Day accounting A_d = U^C_d - U^{F0_d}, F0_d = fallback from the controller's actual state at day start."""
    T = 96; Ntot = days * T
    nh = np.concatenate([day_profile(rng) for _ in range(days + 2)])
    sig = 6.0
    mbar = np.max(nh.reshape(-1, T), axis=0)      # synthetic hour-of-day envelope (max of profiles) for the tail
    q = 1.0
    ubar = mbar + q * sig + 5.0
    Rb, Rinf = periodic_reserve(p, ubar)
    iss = {}
    for tau in range(0, Ntot, k): iss[tau] = nh[tau: tau + Lv] + rng.normal(0, 4, Lv)
    def latest(t): return max(tau for tau in iss if tau <= t)
    # true net load: inside the latest-vintage bound (one vintage per instant), inside the envelope on tail steps
    x = np.zeros(Ntot)
    for t in range(Ntot):
        tau = latest(t); b = iss[tau][t - tau] + q * sig
        for tau2 in iss:   # all live vintages that cover t (joint event)
            if tau2 <= t < tau2 + Lv: b = min(b, iss[tau2][t - tau2] + q * sig)
        b = min(b, ubar[t % T]) if envelope_ok else b
        x[t] = b - rng.uniform(0, 3)
    s, on, rem = rng.uniform(p.s_min, p.s_max), False, 0
    Ads = []
    for dd in range(days):
        sF, onF, remF = s, on, rem; UC = UF = 0.0
        for t in range(dd * T, (dd + 1) * T):
            tau = latest(t); ub = iss[tau][t - tau:] + q * sig
            if len(ub) < p.d + 2: ub = np.concatenate([ub, ubar[(np.arange(len(ub), p.d + 2) + t) % T]])
            end = t + len(ub)
            rt = p.s_min if terminal == "naive" else (Rb[end % T] if not Rinf else POS)
            a, _ = shield(p, s, on, rem, ub, rt, propose(pol, t % T, rng))
            s, on, rem, un = plant(p, s, on, rem, a[0] > 0.5, a[1], a[2], x[t]); UC += un * p.dt
            sF, onF, remF, unF = plant(p, sF, onF, remF, True, 1.0, 1.0, x[t]); UF += unF * p.dt
        Ads.append(UC - UF)
    return np.array(Ads), Rinf


def check_P2_terminal(rng, runs=30, days=6, Lv=8, k=2, kappas=(0.4, 0.5)):
    out = {}
    for term in ["naive", "periodic"]:
        dviol = 0; nd = 0; worst = 0.0; skipped = 0
        for i in range(runs):
            p = Par(kappa=float(rng.choice(kappas)), d=2)
            A, Rinf = run_continuous(p, rng, days, Lv=Lv, k=k, terminal=term, pol=POLICIES[i % 5])
            if term == "periodic" and Rinf: skipped += 1
            dviol += int(np.sum(A > TAU_A)); nd += len(A); worst = max(worst, float(A.max()))
        out[term] = dict(runs=runs, site_days=nd, days_with_A_gt_tau=dviol, max_A_d_kWh=worst, runs_with_infeasible_tail=skipped)
    return out


# ================================================================== REVISION 2026-12-24 (review D1-D7, theory/REVIEW_P1P2.md)
def run_cont2(p, rng, days, Lv, k, rule, qs, ubase, sigbar, pol, x_mode, revision="upward", r4=False, d6=True):
    """Continuous operation, re-issued vintages (every k steps, horizon Lv), day-wise q_d, periodic tail ubar = ubase + q sigbar.
    rule: 'latest' | 'intersection' (vintages issued <= t and live on the day, D5). r4: clip the bound at ubar (D3 rule).
    d6: on days where T2/T3 fail for ubar(q_d), use a window to the day end with terminal s_min (D6 rule); otherwise the window
    ends at the latest vintage horizon with terminal R_bar. q_d = POS -> F all day (D2 rule).
    x_mode 'above_tail': x inside every live vintage bound, ABOVE ubar where no vintage... (adversarial for D1);
           'inside_all': x inside every live vintage bound and inside ubar.
    Returns per-day records."""
    T = 96; Ntot = days * T
    base = np.concatenate([day_profile(rng) for _ in range(days + 3)])
    V = []
    for tau in range(0, Ntot, k):
        hh = np.arange(tau, tau + Lv)
        if revision == "upward":   # later vintages see a higher evening; early ones are optimistic
            ph = (hh % T); bias = np.where(ph >= 64, 25.0 * ((tau % T) / T) - 15.0, 0.0)
        else:
            bias = rng.normal(0, 4, Lv)
        V.append(dict(tau=tau, end=tau + Lv, nh=base[hh] + bias, sig=hourly(rng, 3, 8, T=((Lv + 3) // 4) * 4)[:Lv]))
    recs = []
    s, on, rem = rng.uniform(p.s_min, p.s_max), False, 0
    for dd in range(days):
        ds, de = dd * T, (dd + 1) * T; q = qs[dd]
        ubar = ubase + (q if q < POS else 0.0) * sigbar
        Rb, Rinf = periodic_reserve(p, ubar)
        switch = d6 and Rinf
        live = [v for v in V if (v["tau"] <= ds < v["end"]) or (ds <= v["tau"] < de)]
        last_at_ds = max([v for v in live if v["tau"] <= ds], key=lambda v: v["tau"])
        live = [v for v in live if v["tau"] >= last_at_ds["tau"]]
        def vb(v, h): return v["nh"][h - v["tau"]] + q * v["sig"][h - v["tau"]]
        # true net load for the day
        x = np.zeros(T)
        for i, h in enumerate(range(ds, de)):
            cov = [vb(v, h) for v in live if v["tau"] <= h < v["end"]]
            c = min(cov) if cov else np.inf
            if x_mode == "inside_all": c = min(c, ubar[h % T])
            elif x_mode == "above_tail": c = c if cov else ubar[h % T]
            x[i] = c - rng.uniform(0, 1.0)
            if x_mode == "above_tail" and cov: x[i] = max(x[i], ubar[h % T] + 5.0) if c > ubar[h % T] + 6.0 else x[i]
        # scores: narrow (sketch v1) and wide (revision)
        vt = max(((x[h - ds] - v["nh"][h - v["tau"]]) / v["sig"][h - v["tau"]])
                 for v in live for h in range(max(v["tau"], ds), min(v["end"], de)))
        tail = (x - ubase) / sigbar[np.arange(ds, de) % T] if np.ndim(sigbar) else (x - ubase) / sigbar
        covered = np.array([any(v["tau"] <= h < v["end"] for v in live if v["tau"] <= h) for h in range(ds, de)])
        narrow = max(vt, float(np.max(tail[~covered])) if (~covered).any() else -np.inf)
        wide_start = 0 if (r4 or switch) else max(0, min(v["end"] for v in live) - ds)
        wide = max(vt, float(np.max(tail[wide_start:])) if wide_start < T else -np.inf)
        sF, onF, remF = s, on, rem; UC = UF = 0.0; first = None; forced_after = 0
        for i, t in enumerate(range(ds, de)):
            if q >= POS:
                a, adm = (1.0, 1.0, 1.0), False
            else:
                iss = [v for v in live if v["tau"] <= t]
                lat = max(iss, key=lambda v: v["tau"])
                end = de if switch else lat["end"]
                if end - t < p.d + 2: end = t + p.d + 2
                ub = np.empty(end - t)
                for j, h in enumerate(range(t, end)):
                    if rule == "latest":
                        b = vb(lat, h) if h < lat["end"] else ubar[h % T]
                    else:
                        cv = [vb(v, h) for v in iss if h < v["end"]]
                        b = min(cv) if cv else ubar[h % T]
                    ub[j] = min(b, ubar[h % T]) if r4 else b
                rt = p.s_min if switch else Rb[end % T]
                a, adm = shield(p, s, on, rem, ub, rt, propose(pol, i, rng))
                if adm and first is None: first = i
                elif (not adm) and first is not None: forced_after += 1
            s, on, rem, un = plant(p, s, on, rem, a[0] > 0.5, a[1], a[2], x[i]); UC += un * p.dt
            sF, onF, remF, unF = plant(p, sF, onF, remF, True, 1.0, 1.0, x[i]); UF += unF * p.dt
        recs.append(dict(A=UC - UF, err_n=narrow > q, err_w=wide > q, switch=bool(switch), qinf=q >= POS,
                         forced_after=forced_after, end_below_F0=s < sF - 1e-6))
    return recs


def summarise(recs):
    A = np.array([r["A"] for r in recs]); en = np.array([r["err_n"] for r in recs]); ew = np.array([r["err_w"] for r in recs])
    bad = A > TAU_A
    return dict(site_days=len(recs), days_A_gt_tau=int(bad.sum()), max_A_kWh=round(float(A.max()), 3),
                A_days_with_narrow_err0=int((bad & ~en).sum()), A_days_with_wide_err0=int((bad & ~ew).sum()),
                wide_err_rate=round(float(ew.mean()), 3), switch_days=int(sum(r["switch"] for r in recs)),
                qinf_days=int(sum(r["qinf"] for r in recs)), forced_after_first=int(sum(r["forced_after"] for r in recs)),
                days_ending_below_F0_soc=int(sum(r["end_below_F0"] for r in recs)))


def check_D1(rng, runs=40, days=4):
    """D1: old-vintage certificates rely on the tail ubar inside the latest horizon. Adversarial: upward revision, x above ubar
    inside the latest vintage's horizon. Narrow score misses shortfall days; the wide score must catch every one."""
    out = {}
    for rule in ["latest", "intersection"]:
        recs = []
        for i in range(runs):
            p = Par(kappa=float(rng.choice([0.4, 0.5])), d=2)
            ub0 = 0.55 * np.max(np.stack([day_profile(rng) for _ in range(5)]), axis=0)
            recs += run_cont2(p, rng, days, Lv=12, k=4, rule=rule, qs=[1.0] * days, ubase=ub0, sigbar=np.full(96, 4.0),
                              pol=POLICIES[i % 5], x_mode="above_tail")
        out[rule] = summarise(recs)
    return out


def check_D3(rng, runs=40, days=4):
    """D3: intersection rule, x covered by everything (wide score <= q). Without the ubar clip (r4) the receding window's new
    last step can exceed ubar and F can be rejected; with r4 recursive feasibility within the day must hold (0 forced)."""
    out = {}
    for r4 in [False, True]:
        recs = []
        for i in range(runs):
            p = Par(kappa=float(rng.choice([0.4, 0.5])), d=2)
            ub0 = 0.8 * np.max(np.stack([day_profile(rng) for _ in range(5)]), axis=0)
            recs += run_cont2(p, rng, days, Lv=12, k=4, rule="intersection", qs=[1.0] * days, ubase=ub0,
                              sigbar=np.full(96, 4.0), pol=POLICIES[i % 5], x_mode="inside_all", revision="noise", r4=r4)
        out["r4" if r4 else "no_r4"] = summarise(recs)
    return out


def check_D6_D2(rng, runs=40, days=5):
    """D6: day-wise q, large envelope so T2/T3 fail on high-q days -> switch to day-end window. D2: some q = +inf days -> F all
    day. x inside everything; check no A>tau day with wide err = 0. Also D7 deferred-harm indicator."""
    recs = []
    for i in range(runs):
        p = Par(kappa=float(rng.choice([0.5, 0.6])), d=2)
        ub0 = np.max(np.stack([day_profile(rng) for _ in range(5)]), axis=0)
        qs = list(rng.choice([0.5, 1.0, 6.0, 15.0, POS], size=days))
        recs += run_cont2(p, rng, days, Lv=12, k=4, rule="latest", qs=qs, ubase=ub0, sigbar=np.full(96, 6.0),
                          pol=POLICIES[i % 5], x_mode="inside_all", revision="noise")
    return summarise(recs)


def check_D2_counterexample():
    """D2: u = +inf (stand-in) on a short window does not clip, so 'q = +inf makes every window infeasible' is false."""
    p = Par()
    out = {}
    for L in (5, 9, 35):
        R, inf = reserve(p, np.full(L, POS), 0, p.s_min); out[f"L-1={L}"] = dict(R_star_kWh=round(R, 2), infeasible=inf)
    return out


# ================================================================== V6c (PROTOCOL.md 4.3): fixed-end window, 6-h vintages, R7
def check_fixed_end(rng, runs=400, days=2):
    """PROTOCOL 4.3 design: day window with FIXED end at de, terminal s_min; vintages issued at ds, ds+6h, ds+12h, ds+18h
    (every 24 steps here), each with a 24 h horizon so each covers [tau, de); no tail envelope, R4 off. Continuous operation:
    SoC and generator state carried across days. Upward revisions (early vintages optimistic in the evening). x inside every
    vintage issued on the day. Counts: A > tau days, forced steps after the first admission (recursive feasibility)."""
    out = {}
    for rule in ["intersection", "latest"]:
        nd = 0; bad = 0; worst = 0.0; forced = 0; st = dict(forced_at_reissue=0)
        for i in range(runs):
            p = Par(kappa=float(rng.choice([0.6, 0.8, 1.0])), d=int(rng.choice([1, 2, 4]))); q = rng.uniform(0.5, 3)
            s, on, rem = rng.uniform(p.s_min, p.s_max), False, 0
            for dd in range(days):
                nh = day_profile(rng)
                V = []
                for tau in (0, 24, 48, 72):
                    bias = np.where(np.arange(96) >= 64, -rng.uniform(10, 40) * (1 - tau / 96), 0.0) if i % 2 else rng.normal(0, 6, 96)
                    V.append(dict(tau=tau, b=nh + bias + q * hourly(rng, 3, 10)))
                cov = all_vintage_cover([dict(tau=v["tau"], nh=v["b"], sig=np.ones(96)) for v in V], 0.0)
                x = errors_inside(cov, ["worst", "random", "bang", "evening", "drop"][(i + dd) % 5], rng, 10.0)
                def ubf(t, V=V):
                    bs = [v["b"][t:] for v in V if v["tau"] <= t]
                    return bs[-1] if rule == "latest" else np.min(bs, axis=0)
                UC, UF, na, fa, (s, on, rem) = run_day(p, x, ubf, s, POLICIES[(i + dd) % 5], rng, on0=on, rem0=rem,
                                                       k_reissue=24, stats=st)
                A = UC - UF; bad += A > TAU_A; worst = max(worst, A); forced += fa; nd += 1
        out[rule] = dict(site_days=nd, days_A_gt_tau=int(bad), max_A_kWh=worst, forced_steps_after_first_admission=forced,
                         forced_at_reissue_steps=st["forced_at_reissue"])
    return out


def check_R7(rng, N=600, alpha=0.1, gamma=0.05, a1=1.0):
    """R7: q = -inf (alpha_d > 1) -> err_d = 1 in the ACI bookkeeping, shield uses q_used = 0 (bound = point forecast).
    Low-error regime and alpha_1 = 1 so that alpha_d > 1 occurs. Checks: alpha_d in [-gamma, 1+gamma]; Prop 4.1 one-sided bound;
    A_d > tau implies err_d = 1; clause 2 (S_d <= q_used and A_d > tau) never happens; R5 days A = 0."""
    p = Par(kappa=0.8, d=2)
    a_t = a1; past = list(5.0 + np.abs(rng.normal(0, 1.5, 30)))   # over-wide initial buffer -> ACI over-covers early
    errs = []; amin = amax = a_t; n_r7 = n_r5 = 0; bad_link = 0; bad_clause2 = 0; bad_r5 = 0; n_A = 0
    for dday in range(N):
        nh = day_profile(rng); sig = hourly(rng, 3, 12)
        beta = 1 - a_t
        if beta < 0: q_used, mode = 0.0, "R7"; n_r7 += 1
        elif beta > 1: q_used, mode = POS, "R5"; n_r5 += 1
        else: q_used, mode = float(np.quantile(past[-200:], beta, method="higher")), "normal"
        scale = 0.05 if dday < 100 else (0.3 if (dday // 60) % 3 else 2.5)
        x = nh + rng.standard_t(3, 96) * scale * sig
        S = window_score(x, nh, sig)
        err = 1 if mode == "R7" else (0 if mode == "R5" else int(S > q_used))
        u = nh + q_used * sig; s0 = rng.uniform(p.s_min, p.s_min + 120)
        UC, UF, _, _, _ = run_day(p, x, lambda t: u[t:], s0, "F_all_day" if mode == "R5" else POLICIES[dday % 5], rng)
        A = UC - UF > TAU_A; n_A += A
        bad_link += int(A and not err); bad_clause2 += int(A and S <= q_used and mode != "R5")
        if mode == "R5": bad_r5 += int(A)
        errs.append(err); past.append(S); a_t = a_t + gamma * (alpha - err); amin = min(amin, a_t); amax = max(amax, a_t)
    e = np.array(errs)
    return dict(days=N, R7_days=n_r7, R5_days=n_r5, alpha_range=(round(amin, 4), round(amax, 4)), gamma=gamma,
                err_rate=float(e.mean()), one_sided_bound=alpha + (a1 + gamma) / (N * gamma), shortfall_days=int(n_A),
                shortfall_without_err=bad_link, clause2_violations=bad_clause2, R5_days_with_A=bad_r5)


def check_R7_days(rng, N=300):
    """R7 stress: N days run as R7 days (q_used = 0, bound = point forecast). Clause 2 must hold with q_used: a day with
    S_d <= 0 (errors inside the issued bound) has A <= tau. Days with S_d > 0 may break (err = 1 is booked anyway)."""
    p = Par(kappa=0.6, d=2); inside = bad = brk_out = 0
    for dday in range(N):
        nh = day_profile(rng); sig = hourly(rng, 3, 12)
        x = nh + (rng.uniform(-3, 0, 96) if dday % 2 else rng.standard_t(3, 96) * 3) * sig
        S = window_score(x, nh, sig); u = nh.copy()
        UC, UF, _, _, _ = run_day(p, x, lambda t: u[t:], rng.uniform(p.s_min, p.s_min + 120), POLICIES[dday % 5], rng)
        A = UC - UF > TAU_A
        if S <= 0: inside += 1; bad += int(A)
        else: brk_out += int(A)
    return dict(R7_days=N, days_inside_q_used=inside, inside_days_with_A=bad, outside_days_with_A=brk_out)


def vacuity_table():
    rows = []
    for g in [0.005, 0.01, 0.05, 0.1, 0.3, 0.5]:
        rows.append((g, [round((1 + 2 * g) / (n * g), 3) for n in (60, 100, 150)]))
    return rows


if __name__ == "__main__":
    t0 = time.time(); R = {}
    R["P1i_sound"] = check_P1i(np.random.default_rng(1))
    R["P1i_EF_outside_bound"] = check_P1i_EF(np.random.default_rng(2))
    R["P1i_monotone_in_eps_k"] = check_monotone(np.random.default_rng(3))
    R["P1ii_aci_drift"] = check_P1ii(np.random.default_rng(4), shift="drift")
    R["P1ii_aci_regime"] = check_P1ii(np.random.default_rng(5), shift="regime", alpha=0.05, gamma=0.01)
    R["P1ii_EF_per_step_bounds"] = check_per_step_not_enough(np.random.default_rng(6))
    R["P2_reissue"] = check_P2_reissue(np.random.default_rng(7))
    R["P2_EF_latest_only_cover"] = check_P2_EF_latest_only(np.random.default_rng(8))
    R["P2_periodic_closed_form"] = check_periodic_closed_form(np.random.default_rng(9))
    R["P2_terminal_short_window"] = check_P2_terminal(np.random.default_rng(10))
    R["P2_terminal_long_window"] = check_P2_terminal(np.random.default_rng(11), Lv=40, k=8, kappas=(0.6, 0.8))
    R["REV_D1_wide_tail_score"] = check_D1(np.random.default_rng(12))
    R["REV_D3_intersection_r4"] = check_D3(np.random.default_rng(13))
    R["REV_D6_D2_switch_and_qinf"] = check_D6_D2(np.random.default_rng(14))
    R["REV_D2_counterexample"] = check_D2_counterexample()
    R["V6c_fixed_end_window"] = check_fixed_end(np.random.default_rng(15))
    R["V6c_R7"] = check_R7(np.random.default_rng(16))
    R["V6c_R7_stress"] = check_R7_days(np.random.default_rng(17))
    for kk, v in R.items(): print(kk, v)
    print("ACI block-excess bound (1+2g)/(n g) on the day-level rate, n = 60/100/150 days:")
    for g, r in vacuity_table(): print("  gamma", g, r)
    print("runtime_s", round(time.time() - t0, 1))
