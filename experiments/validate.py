# SPDX-License-Identifier: MIT
"""`make validate`: runs V1-V21 of PROTOCOL.md section 6 on development data and writes results/validation.json (per-check
status, measured value, tolerance, code commit) and results/validation/REPORT.md. No scored run; nothing under results/raw/.
Order: data cache and calibration artefacts (built if missing), then the two V16 SAC trainings alone on the 2 CPUs (their rate
feeds V20), then the other checks on 2 worker processes, then V20 (re-projection of the section 8 budget)."""
import datetime
import glob
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
from multiprocessing import get_context

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mgs import config as C  # noqa: E402

OUT_JSON = os.path.join(C.ROOT, "results/validation.json")
OUT_DIR = os.path.join(C.ROOT, "results/validation")

# section 8 table (PROTOCOL.md, rows and the rates they assume)
S8 = dict(sac_train_h=17.1, sac_rate_assumed=652.0, mpc_h=6.5, mpc_s_assumed=0.99, eval_h=6.4, pool_h=0.8, ctune_h=1.1,
          eval_rate_assumed=3000.0, fit_val_h=1.5, total=33.3, trigger=36.6)


def git(*a):
    try:
        return subprocess.run(["git", "-C", C.ROOT, *a], capture_output=True, text=True, timeout=20).stdout.strip()
    except Exception:
        return ""


def code_sha():
    h = hashlib.sha256()
    for f in sorted(glob.glob(os.path.join(C.ROOT, "experiments/**/*.py"), recursive=True)):
        if "/pilot/" in f or "__pycache__" in f:
            continue
        h.update(os.path.relpath(f, C.ROOT).encode()); h.update(open(f, "rb").read())
    return h.hexdigest()


def _run(name, *args):
    from mgs import vchecks as V
    t = time.perf_counter()
    try:
        r = getattr(V, name)(*args)
    except Exception as e:  # a crash is a FAIL with the traceback as evidence
        import traceback
        r = dict(status="FAIL", measured=None, tolerance=None, evidence="exception: " + traceback.format_exc()[-1500:])
    r["wall_s"] = round(time.perf_counter() - t, 1)
    return name, r


def v20(res, sac, t_total_h):
    rate_job = min(sac[0]["train_steps_per_s"], sac[1]["train_steps_per_s"])
    agg = sum(s["train_steps_per_s"] for s in sac)
    ev_rate = min(min(s["eval_cert_steps_per_s"] for s in sac), min(s["eval_roll_steps_per_s"] for s in sac))
    mpc_s = res["v12"]["measured"]["c"]["mean_solve_s"] if res["v12"]["measured"] else float("nan")
    # every evaluation arm carries the Nekoei metric (run.py cell_eval, PROTOCOL 2.1); of the 640 SAC runs per stage, 40 are
    # the full-window reference shield (ffref, 5 seeds x 4 kappa x 2 d), costed at their own measured rate
    nek = min(min(s["eval_cert_nekoei_steps_per_s"] for s in sac), min(s["eval_roll_nekoei_steps_per_s"] for s in sac))
    ff = min(s["eval_ffref_nekoei_steps_per_s"] for s in sac)
    rows = dict(
        sac_training=S8["sac_train_h"] * S8["sac_rate_assumed"] / agg,
        ce_mpc=S8["mpc_h"] * mpc_s / S8["mpc_s_assumed"],
        evaluation_primary=S8["eval_h"] * S8["eval_rate_assumed"] * (600 / 640 / nek + 40 / 640 / ff),
        pool_8_site=S8["pool_h"] * S8["eval_rate_assumed"] / nek,
        rollout_c_tuning=S8["ctune_h"] * S8["eval_rate_assumed"] / ev_rate,
        forecaster_fit_and_validation=max(S8["fit_val_h"], t_total_h))
    tot = sum(rows.values())
    return dict(status="PASS" if tot <= S8["trigger"] else "FAIL",
                measured=dict(rows_h={k: round(v, 2) for k, v in rows.items()}, total_h=round(tot, 2), trigger_h=S8["trigger"],
                              measured_rates=dict(sac_env_steps_per_s_per_job=round(rate_job, 1), sac_aggregate_2_jobs=round(agg, 1),
                                                  shielded_eval_with_sac_inference_steps_per_s=round(ev_rate, 1),
                                                  unshielded_eval_with_sac_steps_per_s=round(min(s["eval_unshielded_steps_per_s"] for s in sac), 1),
                                                  shielded_eval_with_nekoei_metric_steps_per_s=round(nek, 1),
                                                  ffref_with_nekoei_metric_steps_per_s=round(ff, 1),
                                                  mpc_mean_solve_s=round(mpc_s, 3))),
                tolerance=f"re-projected total <= {S8['trigger']} h (section 8 trigger) or the cut order applies",
                evidence="each section 8 row rescaled by (assumed rate / measured rate); SAC rate from the two concurrent V16 "
                         "trainings (1 thread each, no other job); evaluation rows use the slower of certificate and rollout arms "
                         "with SAC inference AND the Nekoei metric (every arm carries it), with the 40 of 640 SAC runs that are the "
                         "full-window reference shield at their own rate (S08, kappa 1.0, d 3, 5 days); c tuning without the metric "
                         "(as run.py); MPC from V12(c)")


def report(doc):
    L = ["# P2 validation report (V1-V21, PROTOCOL.md section 6)", "",
         "Generated by `make validate` (`experiments/validate.py`); do not edit by hand. Development data only (calibration "
         "operating days unless a check says otherwise); no scored run; nothing under `results/raw/`.", "",
         f"- Run: {doc['started_utc']} to {doc['finished_utc']} ({doc['wall_min']} min), host {doc['host']}",
         f"- Code: git HEAD `{doc['git_commit']}` (dirty: {doc['git_dirty']}); sha256 of experiments/**/*.py (pilot excluded) "
         f"`{doc['code_sha256']}`", f"- Data: sha256 `{C.SRC_SHA256}`", "",
         f"**Summary: {doc['n_pass']} PASS, {doc['n_fail']} FAIL of {len(doc['checks'])}.**", "",
         "| Check | Status | Tolerance | Key measured values | Wall s |", "|---|---|---|---|---|"]
    for k, r in doc["checks"].items():
        m = r.get("measured")
        short = json.dumps({kk: vv for kk, vv in m.items() if kk not in ("script", "real_code", "per_site", "fuel_run1",
                                                                           "fuel_run2", "artefact_max_target_ts", "centroid_shift")}
                           if isinstance(m, dict) else m, default=str)
        if len(short) > 420:
            short = short[:420] + " ..."
        L.append(f"| {k.upper()} | {r['status']} | {r.get('tolerance')} | `{short}` | {r.get('wall_s', '')} |")
    L += ["", "## Evidence per check", ""]
    for k, r in doc["checks"].items():
        L.append(f"### {k.upper()}: {r['status']}")
        L.append(f"- Method: {r.get('evidence')}")
        L.append("- Measured:")
        L.append("```")
        L.append(json.dumps(r.get("measured"), indent=1, default=str)[:6000])
        L.append("```")
    open(os.path.join(OUT_DIR, "REPORT.md"), "w").write("\n".join(L) + "\n")


def main():
    t0 = time.time()
    started = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    os.makedirs(OUT_DIR, exist_ok=True)
    from mgs import data, fit
    data.load_sites()
    fit.artefacts(C.PRIMARY + C.SECONDARY)
    from mgs import vchecks as V
    tmp = tempfile.mkdtemp(prefix="mgs2_val_", dir=C.CACHE)
    print("V16 trainings (2 x 1e5 steps) ...", flush=True)
    procs = V.v16_v20_launch(tmp)
    for p in procs:
        p.wait()
    sac = [json.load(open(os.path.join(tmp, f"sac{k}.json"))) for k in (1, 2)]
    jobs = [("v12", "cd"), ("v6",), ("v12", "ab"), ("v11",), ("v1",), ("v2",), ("v3",), ("v4",), ("v5",), ("v7",), ("v8",), ("v9",),
            ("v10", os.path.join(tmp, "sac1.zip")), ("v13",), ("v14",), ("v15",), ("v16", tmp), ("v17",), ("v18",),
            ("v19",), ("v21",)]
    print("checks on 2 workers ...", flush=True)
    with get_context("fork").Pool(2) as pool:
        lst = pool.starmap(_run, jobs, chunksize=1)
    out = {}
    v12p = {}
    for (name, r), job in zip(lst, jobs):
        if name == "v12":
            v12p[job[1]] = r
        else:
            out[name] = r
    ab, cd = v12p["ab"], v12p["cd"]
    if ab["status"] == "PART" and cd["status"] == "PART":
        ev = dict(ab["measured"]); ev.update(cd["measured"])
        out["v12"] = V._v12_merge(ev, ab["ok"]["a"], ab["ok"]["b"], cd["ok"]["c"], cd["ok"]["d"])
        out["v12"]["wall_s"] = round(ab["wall_s"] + cd["wall_s"], 1)
    else:
        out["v12"] = ab if ab["status"] != "PART" else cd
    res = {k: out[k] for k in sorted(out, key=lambda s: int(s[1:]))}
    res["v20"] = v20(res, sac, (time.time() - t0) / 3600)
    res = {k: res[k] for k in sorted(res, key=lambda s: int(s[1:]))}
    doc = dict(protocol="PROTOCOL.md section 6 (frozen at G1, commit 8a4c5c1)", started_utc=started,
               finished_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
               wall_min=round((time.time() - t0) / 60, 1), host=os.uname().nodename,
               git_commit=git("rev-parse", "HEAD"), git_dirty=bool(git("status", "--porcelain", "--", "experiments")),
               code_sha256=code_sha(), data_sha256=C.SRC_SHA256, heldout_unlock=False,
               checks=res, n_pass=sum(r["status"] == "PASS" for r in res.values()),
               n_fail=sum(r["status"] != "PASS" for r in res.values()))
    json.dump(doc, open(OUT_JSON, "w"), indent=1, default=str)
    report(doc)
    for k, r in res.items():
        print(k, r["status"])
    print(f"{doc['n_pass']} PASS / {doc['n_fail']} FAIL in {doc['wall_min']} min")


if __name__ == "__main__":
    main()
