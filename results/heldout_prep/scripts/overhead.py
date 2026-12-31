"""D2 overhead: SAC101|cert_aci_0.10, S06, kappa 1.2, d 6, all 88 evaluation days; trace buffering on vs off, alternating, 3 reps."""
import os, pickle, sys, time, json
REPO = "/home/claude/minigrid-shield-2"; sys.path.insert(0, os.path.join(REPO, "experiments"))
assert os.environ.get("MGS2_HELDOUT_UNLOCK_POST_G2") is None
import run
from mgs.data import load_sites, evaluation_days
from mgs.fit import artefacts
from mgs.plant import site_params
from mgs.policies import SACPolicy
from mgs.sim import Arm, simulate
RAW = os.path.join(REPO, "results/raw")
s, k, d = "S06", 1.2, 6
ar = artefacts([s])[s]; site = load_sites()[s]
p = site_params(ar["size"]["N_L"], ar["size"]["N_net"], k, d, site=s)
LV = pickle.load(open(os.path.join(RAW, f"L_evaluation_{s}_a0.1", "levels.pkl"), "rb"))["aci"]
m = run.load_models(RAW, k, d, [101])[101]
days = evaluation_days(site)
res = {True: [], False: []}; out = {}
for rep in range(3):
    for tr in (True, False):
        arm = Arm(SACPolicy(m), "cert", "aci", 0.10, name="SAC101|cert_aci_0.10")
        arm.nekoei = True; arm.roll_fit = dict(N_max=ar["size"]["N_max"], r_up=ar["size"]["r_up"])
        arm.trace = tr; arm.trace_dir = "/tmp/eqcheck/ovh_traces"
        t0 = time.perf_counter(); recs = simulate(site, ar["fc"], ar["sigT"], p, days, arm, LV); res[tr].append(time.perf_counter() - t0)
        out[tr] = [{kk: v for kk, v in r.items() if kk != "ctl_time_s"} for r in recs]
import statistics as st
on, off = st.median(res[True]), st.median(res[False])
print(json.dumps(dict(days=len(days), steps=len(days) * 288, on_s=[round(x, 3) for x in res[True]], off_s=[round(x, 3) for x in res[False]],
                      median_on=round(on, 3), median_off=round(off, 3), overhead_pct=round(100 * (on - off) / off, 2),
                      overhead_us_per_step=round(1e6 * (on - off) / (len(days) * 288), 2), records_equal_on_vs_off=out[True] == out[False])))
