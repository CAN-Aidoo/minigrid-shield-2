"""Equivalence check (G2 charter conditions 2-3). Re-simulates a fixed sample of stored evaluation-stage arms with the NEW code by
calling run.cell_eval itself, with root in /tmp (never results/). Arms not in the sample get placeholder files so cell_eval
skips them (it skips any arm whose file exists). Models, c and levels are read from results/raw (frozen, read-only)."""
import json, os, sys, time
REPO = "/home/claude/minigrid-shield-2"
sys.path.insert(0, os.path.join(REPO, "experiments"))
assert os.environ.get("MGS2_HELDOUT_UNLOCK_POST_G2") is None
import run
from mgs import config as C

RAW = os.path.join(REPO, "results/raw")
OUT = "/tmp/eqcheck/root"
# Sample rule: 4 E cells, 4 sites (3 primary + 1 pool), 4 kappa values, both d; every arm family of 4.1 at least once.
SAMPLE = {
    "E_evaluation_S06_k1.2_d6": ["SAC101|cert_aci_0.10", "never_on|cert_aci_0.10", "random|cert_aci_0.10", "LF", "F"],
    "E_evaluation_S12_k0.4_d3": ["SAC105|none", "SAC105|roll_W4_0.10", "SAC103|cert_split_0.05", "CC", "MPC|cert_aci_0.10"],
    "E_evaluation_S08_k1.0_d3": ["SAC110|cert_aci_0.10", "SAC102|ffref", "SAC107|none", "SAC104|cert_const_0.10"],
    "E_evaluation_S09_k0.8_d6": ["SAC104|cert_aci_0.05", "LF"],
}
if __name__ == "__main__":
    only = sys.argv[1:] or list(SAMPLE)
    for cid in only:
        keep = {a.replace("|", "__") + ".json" for a in SAMPLE[cid]}
        stored = [f for f in os.listdir(os.path.join(RAW, cid)) if f.endswith(".json") and f != "DONE.json"]
        assert keep <= set(stored), keep - set(stored)
        od = os.path.join(OUT, cid); os.makedirs(od, exist_ok=True)
        for f in stored:
            if f not in keep and not os.path.exists(os.path.join(od, f)):
                open(os.path.join(od, f), "w").write("{}")          # placeholder: cell_eval skips this arm
        parts = cid.split("_")                                      # E, evaluation, S06, k1.2, d6
        cell = dict(id=cid, kind="eval", stage="evaluation", site=parts[2], kappa=float(parts[3][1:]), d=int(parts[4][1:]))
        k, d = cell["kappa"], cell["d"]
        models = run.load_models(RAW, k, d, C.SAC_SEEDS)
        c_sel = {(W, a): json.load(open(os.path.join(RAW, f"C_k{k}_d{d}_W{W}_a{a}", "ctune.json")))["c"]
                 for W in (d + 1, 3 * d) for a in C.ALPHAS}
        t0 = time.time()
        run.cell_eval(cell, OUT, models=models, c_sel=c_sel, levels_root=RAW)
        print(cid, "done", round(time.time() - t0), "s", flush=True)
