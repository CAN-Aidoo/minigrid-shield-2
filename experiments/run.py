# SPDX-License-Identifier: MIT
"""Scored-run entry point (PROTOCOL sections 4.1, 4.4, 4.6, 5.6, 8). NOT run in P2.

    python3 experiments/run.py --plan                  # print the cell plan (no data written)
    python3 experiments/run.py --guard                 # print the D4 / G2 guard verdict and exit
    python3 experiments/run.py --scored --all          # every cell of the evaluation stage, resumable (make run-scored)
    python3 experiments/run.py --scored --cell <id>    # one cell
    python3 experiments/run.py --scored --stage heldout --all     # held-out stage: refused unless G2 approved
    python3 experiments/run.py --dry-run               # tiny cells on calibration days -> results/pilot/dryrun/ only

Guards (checked before any scored cell, every invocation):
  D4 (G1 charter condition 3): PROTOCOL.md "## Deviations" must hold a code-freeze entry containing the sha256 of the current
  experiments/ code (validate.code_sha(), the working tree), results/validation.json must carry the same hash, and every check
  that is not PASS in that final validation must be named (e.g. "V9") in the freeze entry itself (the Deviations bullet that
  carries the hash). Held-out stage: .lab/gates.json G2 "approved"
  and the separate unlock flag (data.heldout_unlocked()).
Phases (dependencies): T (SAC training, 80 cells, order default_rng(1224).permutation) -> C (rollout c tuning, 32 cells) ->
  L (policy-free levels per stage, site, alpha; ACI state carried from the evaluation stage into held-out) -> E (evaluation arms
  per stage, site, kappa, d; order permuted with the same generator). Each cell writes results/raw/<cell>/... atomically and a
  done-marker last; a restart skips done cells (and done arms inside an E cell), so at most one cell (arm) is lost.
Crash rules (5.6): SAC exception or non-finite weights -> rerun once with the same seed, then reserve seed 111, then 112, every
  failure in results/RUNLOG.md; fewer than 8 valid policies of 10 in a (kappa, d) cell -> "insufficient" recorded. Simulation
  exception -> rerun once; a repeat is a deterministic bug -> stop with exit code 3 (AMBER, fix, dated deviation)."""
import argparse
import datetime
import glob
import hashlib
import json
import os
import pickle
import sys
import time
import traceback

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mgs import config as C  # noqa: E402

RAW = os.path.join(C.ROOT, "results/raw")
DRY = os.path.join(C.ROOT, "results/pilot/dryrun")
RUNLOG = os.path.join(C.ROOT, "results/RUNLOG.md")
MPC_EVAL_DAYS = 14                       # section 8: MPC evaluation stage = first 14 operating days of June 2024
PRED_FILES = ["experiments/sim/plant.py", "experiments/sim/reserve.py", "experiments/sim/controllers.py",
              "experiments/sim/mpc.py"]   # predecessor files the code re-implements (hashed in every manifest, section 3)


# ------------------------------------------------------------------ guards
class GuardError(SystemExit):
    pass


def d4_guard():
    import validate
    sha = validate.code_sha()
    vpath = os.path.join(C.ROOT, "results/validation.json")
    if not os.path.exists(vpath):
        raise GuardError("D4: results/validation.json missing; run make validate")
    v = json.load(open(vpath))
    proto = open(os.path.join(C.ROOT, "PROTOCOL.md")).read()
    dev = proto[proto.index("## Deviations"):] if "## Deviations" in proto else ""
    problems = []
    if v.get("code_sha256") != sha:
        problems.append(f"validation.json code_sha256 {v.get('code_sha256')} != working tree {sha}")
    if sha not in dev:
        problems.append(f"PROTOCOL.md Deviations has no code-freeze entry with sha256 {sha}")
    entry = freeze_entry(dev, sha)
    for k, r in v.get("checks", {}).items():
        if r.get("status") != "PASS" and k.upper() not in entry:
            problems.append(f"{k.upper()} is {r.get('status')} in the final validation and not named in the freeze entry")
    if problems:
        raise GuardError("refusing scored run (D4, G1 charter condition 3):\n  " + "\n  ".join(problems))
    return sha


def freeze_entry(dev, sha):
    """The top-level Deviations bullet ("- YYYY-...") that contains the code hash, with its sub-bullets; '' if none."""
    blocks, cur = [], []
    for line in dev.splitlines():
        if line.startswith("- ") and cur:
            blocks.append("\n".join(cur)); cur = []
        cur.append(line)
    blocks.append("\n".join(cur))
    hits = [b for b in blocks if sha in b]
    return hits[-1] if hits else ""


def heldout_guard():
    from mgs.data import heldout_unlocked
    if not heldout_unlocked():
        raise GuardError("refusing held-out stage: G2 not approved in .lab/gates.json or the unlock flag is unset")


# ------------------------------------------------------------------ io
def atomic_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    json.dump(obj, open(tmp, "w"), indent=1, default=str)
    os.replace(tmp, path)


def atomic_pickle(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    pickle.dump(obj, open(tmp, "wb"), protocol=4)
    os.replace(tmp, path)


def done(root, cid):
    return os.path.exists(os.path.join(root, cid, "DONE.json"))


def mark_done(root, cid, info):
    atomic_json(os.path.join(root, cid, "DONE.json"), info)


def runlog(root, line):
    path = RUNLOG if root == RAW else os.path.join(root, "RUNLOG.md")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a") as f:
        f.write(f"- {datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')} {line}\n")


HASH_METHOD = ("sha256 (hashlib) over the file's raw bytes read in 1 MiB chunks, lowercase hex (mgs.data.file_sha256); "
               "memoised per process on (path, size, mtime_ns); audit Issue 2, deviation 2026-12-31")
_FILE_SHA = {}


def file_sha(path):
    """sha256 of a file (HASH_METHOD); None if the file does not exist."""
    from mgs.data import file_sha256
    if not os.path.exists(path):
        return None
    st = os.stat(path)
    key = (os.path.abspath(path), st.st_size, st.st_mtime_ns)
    if key not in _FILE_SHA:
        _FILE_SHA[key] = file_sha256(path)
    return _FILE_SHA[key]


def input_hashes(stage=None, models=()):
    """Audit Issue 2: fitted-artefact cache, data cache(s) and every SAC model file a run used."""
    from mgs.data import CACHE_VERSION
    from mgs.fit import ART_VERSION
    art = os.path.join(C.CACHE, f"artefacts_v{ART_VERSION}.pkl")
    dat = os.path.join(C.CACHE, f"sites_v{CACHE_VERSION}.pkl")
    h = dict(hash_method=HASH_METHOD,
             artefact_cache=dict(path=art, sha256=file_sha(art)),
             data_cache=dict(path=dat, sha256=file_sha(dat)),
             sac_models={os.path.relpath(m, C.ROOT): file_sha(m) for m in sorted(set(models))})
    if stage == "heldout":
        from mgs.heldout import cache_path
        h["heldout_data_cache"] = dict(path=os.path.relpath(cache_path(), C.ROOT), sha256=file_sha(cache_path()))
    return h


def manifest(cell, seed=None, extra=None, stage=None, models=()):
    from provenance import manifest as m
    import validate
    ph = {}
    for f in PRED_FILES:
        p = os.path.join(C.PRED_REPO, f)
        ph[f] = hashlib.sha256(open(p, "rb").read()).hexdigest() if os.path.exists(p) else None
    e = dict(code_sha256=validate.code_sha(), data_sha256=C.SRC_SHA256, predecessor_sha256=ph,
             input_sha256=input_hashes(stage, models))
    if extra:
        e.update(extra)
    return m(seed=seed, cell=cell, extra=e)


def clean_records(recs):
    for r in recs:
        for k in ("log_nh", "log_sg", "log_ueff"):
            r.pop(k, None)
    return recs


# ------------------------------------------------------------------ plan
def plan(stage="evaluation"):
    from mgs.fit import kappas
    ks = kappas()
    rng = np.random.default_rng(C.ORDER_SEED)
    train = [(k, d, s) for k in ks for d in C.D_LEVELS for s in C.SAC_SEEDS]
    cells = [dict(id=f"T_k{train[j][0]}_d{train[j][1]}_s{train[j][2]}", kind="train", kappa=train[j][0], d=train[j][1],
                  seed=train[j][2]) for j in rng.permutation(len(train))]
    for k in ks:
        for d in C.D_LEVELS:
            for W in (d + 1, 3 * d):
                for a in C.ALPHAS:
                    cells.append(dict(id=f"C_k{k}_d{d}_W{W}_a{a}", kind="ctune", kappa=k, d=d, W=W, alpha=a))
    sites = C.PRIMARY + C.POOL_ADDED
    for s in sites:
        for a in C.ALPHAS:
            cells.append(dict(id=f"L_{stage}_{s}_a{a}", kind="levels", stage=stage, site=s, alpha=a))
    ev = [(s, k, d) for s in sites for k in ks for d in C.D_LEVELS]
    for j in rng.permutation(len(ev)):
        s, k, d = ev[j]
        cells.append(dict(id=f"E_{stage}_{s}_k{k}_d{d}", kind="eval", stage=stage, site=s, kappa=k, d=d))
    return cells


# ------------------------------------------------------------------ cells
def model_path(root, kappa, d, seed):
    return os.path.join(root, "models", f"sac_k{kappa}_d{d}_s{seed}.zip")


def cell_train(cell, root, steps=C.SAC["total_timesteps"], days=None):
    from mgs.sacenv import train_sac
    k, d, seed = cell["kappa"], cell["d"], cell["seed"]
    tries = [seed, seed] + list(C.SAC_RESERVE_SEEDS)
    used = None; fails = []
    for att, s in enumerate(tries):
        if s != seed and any(os.path.exists(model_path(root, k, d, r)) for r in C.SAC_RESERVE_SEEDS if r == s):
            continue                       # a reserve seed already used by another failed seed of this cell
        t0 = time.perf_counter()
        try:
            model = train_sac(k, d, s, total_timesteps=steps, days=days)
            import torch
            if not all(torch.isfinite(p).all() for p in model.policy.parameters()):
                raise FloatingPointError("non-finite SAC weights")
            os.makedirs(os.path.join(root, "models"), exist_ok=True)
            tmp = model_path(root, k, d, s) + ".tmp"
            model.save(tmp)
            os.replace(tmp + ".zip" if os.path.exists(tmp + ".zip") else tmp, model_path(root, k, d, s))
            used = s
            el = time.perf_counter() - t0
            break
        except Exception:
            fails.append(dict(attempt=att, seed=s, error=traceback.format_exc()[-800:]))
            runlog(root, f"{cell['id']}: training attempt {att} seed {s} FAILED")
    info = dict(cell=cell, seed_used=used, failures=fails, steps=steps,
                train_s=(el if used is not None else None),
                manifest=manifest(cell["id"], used, models=([model_path(root, k, d, used)] if used is not None else [])))
    atomic_json(os.path.join(root, cell["id"], "run.json"), info)
    mark_done(root, cell["id"], dict(status="ok" if used is not None else "failed", seed_used=used))
    runlog(root, f"{cell['id']}: done, seed used {used}, {len(fails)} failures")


def load_models(root, kappa, d, seeds):
    from stable_baselines3 import SAC
    out = {}
    for s in seeds:
        tid = f"T_k{kappa}_d{d}_s{s}"
        dj = os.path.join(root, tid, "DONE.json")
        if not os.path.exists(dj):
            continue
        used = json.load(open(dj)).get("seed_used")
        if used is not None:
            out[s] = SAC.load(model_path(root, kappa, d, used), device="cpu")
            out[s].mgs_path = model_path(root, kappa, d, used)        # hashed into manifests (audit Issue 2)
    return out


def _model_files(models):
    return [m.mgs_path for m in models.values() if getattr(m, "mgs_path", None)]


def tune_days(site):
    from mgs.data import calibration_days
    return [d for d in calibration_days(site) if d["ds"] >= C.C_TUNE_START]


def cell_ctune(cell, root, models=None, sites=C.PRIMARY, ladder=C.C_LADDER, days_fn=tune_days):
    """PROTOCOL 4.4: the smallest c in the ladder whose calibration Y rate (SAC seeds 101-105, union over seeds per site-day)
    on the last 31 calibration operating days is <= alpha; else c = 3 (reported). Same (kappa, d, W, alpha) for all 10 seeds."""
    from mgs.data import load_sites
    from mgs.fit import artefacts
    from mgs.plant import site_params
    from mgs.policies import SACPolicy
    from mgs.sim import Arm, simulate
    k, d, W, a = cell["kappa"], cell["d"], cell["W"], cell["alpha"]
    models = models if models is not None else load_models(root, k, d, C.SAC_SEEDS[:5])
    A = artefacts(); S = load_sites()
    tried = []; chosen = None
    for c in ladder:
        Y = {}; n_runs = 0
        for s in sites:
            ar = A[s]; site = S[s]
            p = site_params(ar["size"]["N_L"], ar["size"]["N_net"], k, d, site=s)
            rf = dict(N_max=ar["size"]["N_max"], r_up=ar["size"]["r_up"])
            days = days_fn(site)
            for seed, m in models.items():
                recs = simulate(site, ar["fc"], ar["sigT"], p, days, Arm(SACPolicy(m), "roll", W=W, c=c, roll_fit=rf))
                n_runs += 1
                for r in recs:
                    key = (s, str(r["ds"]))
                    Y[key] = max(Y.get(key, 0), r["AS"])
        rate = sum(Y.values()) / max(1, len(Y))
        tried.append(dict(c=c, Y_days=int(sum(Y.values())), site_days=len(Y), rate=rate, runs=n_runs))
        if rate <= a:
            chosen = c
            break
    out = dict(cell=cell, seeds=sorted(models), tried=tried, c=chosen if chosen is not None else 3.0,
               none_qualified=chosen is None, manifest=manifest(cell["id"], models=_model_files(models)))
    atomic_json(os.path.join(root, cell["id"], "ctune.json"), out)
    mark_done(root, cell["id"], dict(status="ok", c=out["c"], none_qualified=out["none_qualified"]))
    runlog(root, f"{cell['id']}: c = {out['c']} (none qualified: {out['none_qualified']})")
    return out


def stage_days(site, stage):
    from mgs.data import calibration_days, evaluation_days
    if stage == "evaluation":
        return evaluation_days(site)
    if stage == "heldout":
        heldout_guard()
        from mgs import heldout
        return heldout.days(site)              # site must be a held-out Site (heldout.stage_inputs); C6, deviation 2026-12-31
    if stage == "calibration_dryrun":
        return calibration_days(site)
    raise ValueError(stage)


def cell_levels(cell, root, days=None):
    """Policy-free per-day (q, mode, S) for the three bound types at one alpha. The ACI state (one per site and alpha) starts at
    alpha_1 = alpha on the first evaluation day; the held-out cell continues from the stored evaluation-stage state."""
    from mgs.conformal import ACI
    from mgs.data import load_sites
    from mgs.fit import artefacts
    from mgs.sim import policy_free_levels
    s, a, stage = cell["site"], cell["alpha"], cell["stage"]
    ar = artefacts([s])[s]; site = load_sites()[s]
    if stage == "heldout":
        heldout_guard()
        from mgs import heldout
        site, ar = heldout.stage_inputs(s, ar)  # frozen artefacts; the held-out vintages come from the frozen final model
    days = days if days is not None else stage_days(site, stage)
    if stage == "heldout":
        aci = pickle.load(open(os.path.join(root, f"L_evaluation_{s}_a{a}", "aci_state.pkl"), "rb"))
    else:
        aci = ACI(a, C.GAMMA[a], ar["cal_S_sigma"])
    out = {}
    for b in C.BOUND_TYPES:
        lv, aci_b = policy_free_levels(ar["fc"], ar["sigT"], site, days, ar["cal_S_sigma"], ar["cal_S_const"], a, b,
                                       aci=aci if b == "aci" else None)
        out[b] = lv
    alpha_d1 = aci.hist[0]["alpha_d"] if aci.hist else None
    atomic_pickle(os.path.join(root, cell["id"], "levels.pkl"), out)
    atomic_pickle(os.path.join(root, cell["id"], "aci_state.pkl"), aci)
    atomic_json(os.path.join(root, cell["id"], "levels.json"),
                dict(cell=cell, days=len(days), alpha_first_day=alpha_d1,
                     modes={b: {m: sum(v["mode"] == m for v in out[b].values()) for m in ("normal", "R5", "R7")} for b in out},
                     manifest=manifest(cell["id"], stage=stage)))
    mark_done(root, cell["id"], dict(status="ok", days=len(days)))


def cell_eval(cell, root, models=None, c_sel=None, days=None, levels_root=None, mpc_days=MPC_EVAL_DAYS):
    """Every arm of PROTOCOL 4.1 for one (stage, site, kappa, d). One JSON per arm (per-day records + manifest); a restart
    skips arms already written."""
    from mgs.data import load_sites
    from mgs.fit import artefacts
    from mgs.mpc import MPCPolicy
    from mgs.plant import site_params
    from mgs.sim import Arm, simulate
    s, k, d, stage = cell["site"], cell["kappa"], cell["d"], cell["stage"]
    ar = artefacts([s])[s]; site = load_sites()[s]
    if stage == "heldout":
        heldout_guard()
        from mgs import heldout
        site, ar = heldout.stage_inputs(s, ar)  # frozen artefacts; the held-out vintages come from the frozen final model
    p = site_params(ar["size"]["N_L"], ar["size"]["N_net"], k, d, site=s)
    days = days if days is not None else stage_days(site, stage)
    lr = levels_root or root
    LV = {a: pickle.load(open(os.path.join(lr, f"L_{stage}_{s}_a{a}", "levels.pkl"), "rb")) for a in C.ALPHAS}
    if models is None:
        models = load_models(root, k, d, C.SAC_SEEDS)
        if len(models) < 8:
            runlog(root, f"{cell['id']}: only {len(models)} valid SAC policies (< 8): cell 'insufficient' for SAC")
    if c_sel is None:
        c_sel = {}
        for W in (d + 1, 3 * d):
            for a in C.ALPHAS:
                c_sel[(W, a)] = json.load(open(os.path.join(root, f"C_k{k}_d{d}_W{W}_a{a}", "ctune.json")))["c"]
    rf = dict(N_max=ar["size"]["N_max"], r_up=ar["size"]["r_up"])
    arms = arms_for(s, k, d, stage, c_sel, rf, models)
    if s in C.PRIMARY and d == 3:
        mdays = days[:mpc_days] if stage == "evaluation" else days
        if stage == "evaluation":
            arms.append((Arm(MPCPolicy(p), name="MPC|none"), mdays))
        arms.append((Arm(MPCPolicy(p), "cert", "aci", 0.10, name="MPC|cert_aci_0.10"), mdays))
    n_new = 0
    for item in arms:
        arm, adays = item if isinstance(item, tuple) else (item, days)
        arm.nekoei = True                       # 2.1: Nekoei short-window metric for every arm (W = d + 1 and 3d)
        arm.roll_fit = arm.roll_fit or rf
        arm.trace_dir = os.path.join(root, cell["id"], "traces")   # D2 option A: written only for a clause-2 case
        path = os.path.join(root, cell["id"], arm.name.replace("|", "__") + ".json")
        if os.path.exists(path):
            continue
        lv = LV[arm.alpha][arm.bound] if arm.shield == "cert" else None
        t0 = time.perf_counter()
        for att in (0, 1):
            try:
                recs = simulate(site, ar["fc"], ar["sigT"], p, adays, arm, lv)
                break
            except Exception:
                runlog(root, f"{cell['id']} {arm.name}: simulation exception (attempt {att})\n{traceback.format_exc()[-600:]}")
                if att == 1:
                    raise SystemExit(3)
        extra = dict(seconds=time.perf_counter() - t0, days=len(adays))
        if isinstance(arm.policy, MPCPolicy):
            st = arm.policy.stats
            extra.update(mpc=dict(solves=st["solves"], limit_hits=st["limit_hits"], no_incumbent=st["no_incumbent"],
                                  mean_s=float(np.mean(st["seconds"])) if st["seconds"] else None,
                                  horizons=(min(st["horizons"]), max(st["horizons"])) if st["horizons"] else None))
        mfiles = [arm.policy.model.mgs_path] if getattr(getattr(arm.policy, "model", None), "mgs_path", None) else []
        atomic_json(path, dict(cell=cell, arm=arm.name, records=clean_records(recs),
                               manifest=manifest(cell["id"], extra=extra, stage=stage, models=mfiles)))
        n_new += 1
    mark_done(root, cell["id"], dict(status="ok", arms=len(arms)))
    runlog(root, f"{cell['id']}: {n_new} arms written ({len(arms)} total)")


def arms_for(site, kappa, d, stage, c_sel, roll_fit, models):
    """Arm list of PROTOCOL 4.1 (MPC arms are added by cell_eval). models: {seed: SB3 model}; c_sel: {(W, alpha): c}."""
    from mgs.policies import CycleCharging, Fallback, LoadFollowing, NeverOn, RandomPolicy, SACPolicy
    from mgs.sim import Arm
    primary = site in C.PRIMARY
    arms = []
    for seed, m in sorted(models.items()):
        if primary:
            arms += [Arm(SACPolicy(m), name=f"SAC{seed}|none"),
                     Arm(SACPolicy(m), "cert", "aci", 0.10, name=f"SAC{seed}|cert_aci_0.10"),
                     Arm(SACPolicy(m), "roll", W=d + 1, c=c_sel[(d + 1, 0.10)], roll_fit=roll_fit, nekoei=True,
                         name=f"SAC{seed}|roll_W{d+1}_0.10")]
        arms.append(Arm(SACPolicy(m), "cert", "aci", 0.05, name=f"SAC{seed}|cert_aci_0.05"))
        if primary and seed <= 105:
            for a in C.ALPHAS:
                arms += [Arm(SACPolicy(m), "cert", "const", a, name=f"SAC{seed}|cert_const_{a:.2f}"),
                         Arm(SACPolicy(m), "cert", "split", a, name=f"SAC{seed}|cert_split_{a:.2f}"),
                         Arm(SACPolicy(m), "roll", W=3 * d, c=c_sel[(3 * d, a)], roll_fit=roll_fit,
                             name=f"SAC{seed}|roll_W{3*d}_{a:.2f}")]
            arms += [Arm(SACPolicy(m), "roll", W=d + 1, c=c_sel[(d + 1, 0.05)], roll_fit=roll_fit,
                         name=f"SAC{seed}|roll_W{d+1}_0.05"),
                     Arm(SACPolicy(m), "ffref", c=1.0, roll_fit=roll_fit, name=f"SAC{seed}|ffref")]
    arms += [Arm(LoadFollowing(), name="LF"), Arm(Fallback(), name="F")]
    if primary:
        arms.append(Arm(CycleCharging(), name="CC"))
        if d == 6:
            arms += [Arm(NeverOn(), "cert", "aci", 0.10, name="never_on|cert_aci_0.10"),
                     Arm(RandomPolicy(), "cert", "aci", 0.10, name="random|cert_aci_0.10")]
    return arms


# ------------------------------------------------------------------ executors
def _exec(cell, root):
    {"train": cell_train, "ctune": cell_ctune, "levels": cell_levels, "eval": cell_eval}[cell["kind"]](cell, root)
    return cell["id"]


def run_cells(cells, root, workers=2):
    from multiprocessing import get_context
    for kind in ("train", "ctune", "levels", "eval"):
        todo = [c for c in cells if c["kind"] == kind and not done(root, c["id"])]
        if not todo:
            continue
        runlog(root, f"phase {kind}: {len(todo)} cells to run")
        with get_context("fork").Pool(workers) as pool:
            for cid in pool.imap_unordered(_run_one, [(c, root) for c in todo]):
                print("done", cid, flush=True)


def _run_one(args):
    return _exec(*args)


def dry_run(root=DRY):
    """Tiny cells on CALIBRATION days only, written to results/pilot/dryrun/ (never results/raw/):
    one SAC stub (seed 101, 3,000 steps), the c-tuning procedure on it (one (kappa, d, W, alpha), 4 primary sites, the real last 31
    calibration operating days, full ladder), levels and one evaluation cell on 5 calibration days of S08. Run twice: the
    second run must write nothing (resumability)."""
    from mgs.data import calibration_days, load_sites
    from mgs.fit import kappas
    assert root.startswith(os.path.join(C.ROOT, "results/pilot"))
    k, d, s = kappas()[-1], 3, "S08"
    t0 = time.perf_counter()
    tc = dict(id=f"T_k{k}_d{d}_s101", kind="train", kappa=k, d=d, seed=101)
    if not done(root, tc["id"]):
        cell_train(tc, root, steps=3000)
    models = load_models(root, k, d, [101])
    cc = dict(id=f"C_k{k}_d{d}_W{d+1}_a0.1", kind="ctune", kappa=k, d=d, W=d + 1, alpha=0.10)
    if not done(root, cc["id"]):
        cell_ctune(cc, root, models=models)
    c_sel = {(W, a): json.load(open(os.path.join(root, cc["id"], "ctune.json")))["c"] for W in (d + 1, 3 * d) for a in C.ALPHAS}
    days = calibration_days(load_sites([s])[s])[:5]
    for a in C.ALPHAS:
        lc = dict(id=f"L_calibration_dryrun_{s}_a{a}", kind="levels", stage="calibration_dryrun", site=s, alpha=a)
        if not done(root, lc["id"]):
            cell_levels(lc, root, days=days)
    ec = dict(id=f"E_calibration_dryrun_{s}_k{k}_d{d}", kind="eval", stage="calibration_dryrun", site=s, kappa=k, d=d)
    if not done(root, ec["id"]):
        cell_eval(ec, root, models=models, c_sel=c_sel, days=days, mpc_days=2)
    files = sorted(glob.glob(os.path.join(root, "**", "*"), recursive=True))
    print(f"dry run finished in {time.perf_counter() - t0:.0f} s; {len(files)} files under {os.path.relpath(root, C.ROOT)}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", action="store_true"); ap.add_argument("--guard", action="store_true")
    ap.add_argument("--scored", action="store_true"); ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--cell"); ap.add_argument("--all", action="store_true")
    ap.add_argument("--stage", default="evaluation", choices=["evaluation", "heldout"])
    ap.add_argument("--workers", type=int, default=2)
    a = ap.parse_args()
    if a.plan:
        cells = plan(a.stage); kinds = {}
        for c in cells:
            kinds[c["kind"]] = kinds.get(c["kind"], 0) + 1
        print(json.dumps(kinds), len(cells)); return
    if a.dry_run:
        dry_run(); return
    if a.guard:
        sha = d4_guard(); print("D4 guard PASS, code sha256", sha); return
    if not a.scored:
        sys.exit("nothing to do: use --plan, --guard, --dry-run or --scored")
    sha = d4_guard()
    if a.stage == "heldout":
        heldout_guard()
    cells = plan(a.stage)
    if a.stage == "heldout":
        cells = [c for c in cells if c["kind"] in ("levels", "eval")]
    if a.cell:
        cells = [c for c in cells if c["id"] == a.cell]
        if not cells:
            sys.exit(f"unknown cell {a.cell}")
    elif not a.all:
        sys.exit("give --cell <id> or --all")
    runlog(RAW, f"scored invocation, stage {a.stage}, code {sha}, {len(cells)} cells")
    run_cells(cells, RAW, a.workers)


if __name__ == "__main__":
    main()
