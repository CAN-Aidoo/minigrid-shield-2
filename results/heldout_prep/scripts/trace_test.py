"""Synthetic D2 test (in /tmp only). Forces clause-2 cases by monkeypatching tau_A to -1 kWh in this process, so every covered
day of a certified arm counts as 'A > tau_A'. Checks: (1) a trace file is written per such day, its path and step list are in
the record; (2) the trace is internally consistent with the day record (sum of unserved, fuel, end SoC); (3) every other record
field equals the unpatched run (the patch changes AS only); (4) with trace_dir None the trace is kept inline.
Also a real-threshold run on days where the certified arm has U > 0 on a covered day (A = 0 there): no trace is written."""
import json, os, pickle, shutil, sys
REPO = "/home/claude/minigrid-shield-2"
sys.path.insert(0, os.path.join(REPO, "experiments"))
assert os.environ.get("MGS2_HELDOUT_UNLOCK_POST_G2") is None
import run
from mgs import config as C
from mgs.data import load_sites, evaluation_days
from mgs.fit import artefacts
from mgs.plant import site_params
from mgs.policies import SACPolicy, NeverOn
from mgs.sim import Arm, simulate

RAW = os.path.join(REPO, "results/raw")
TD = "/tmp/eqcheck/traces"
shutil.rmtree(TD, ignore_errors=True)
s, k, d = "S06", 0.4, 6
ar = artefacts([s])[s]; site = load_sites()[s]
p = site_params(ar["size"]["N_L"], ar["size"]["N_net"], k, d, site=s)
LV = pickle.load(open(os.path.join(RAW, f"L_evaluation_{s}_a0.1", "levels.pkl"), "rb"))["aci"]
stored = json.load(open(os.path.join(RAW, f"E_evaluation_{s}_k{k}_d{d}", "never_on__cert_aci_0.10.json")))["records"]
# pick 4 consecutive evaluation days, preferring a covered day with U > 0 (shortfall steps exist, A = 0)
days_all = evaluation_days(site)
idx = next((n for n, r in enumerate(stored) if r["covered"] and r["U"] > 0), 0)
days = days_all[max(0, idx - 1): max(0, idx - 1) + 4]
print("days", [str(x["ds"]) for x in days], "stored U>0 covered day index", idx)

def go(tau=None, trace_dir=None, trace=True):
    old = C.TAU_A
    if tau is not None:
        C.TAU_A = tau
    try:
        arm = Arm(NeverOn(), "cert", "aci", 0.10, name="never_on|cert_aci_0.10")
        arm.nekoei = True; arm.roll_fit = dict(N_max=ar["size"]["N_max"], r_up=ar["size"]["r_up"])
        arm.trace_dir = trace_dir; arm.trace = trace
        return simulate(site, ar["fc"], ar["sigT"], p, days, arm, LV)
    finally:
        C.TAU_A = old

base = go()
print("real tau_A: AS per day", [r["AS"] for r in base], "covered", [r["covered"] for r in base],
      "U", [round(r["U"], 4) for r in base], "trace fields present:", any("trace_path" in r or "trace" in r for r in base),
      "files:", os.path.exists(TD))
forced = go(tau=-1.0, trace_dir=TD)
inline = go(tau=-1.0, trace_dir=None)
ok_all = True
for b, f, q in zip(base, forced, inline):
    other = {kk for kk in b if kk not in ("AS", "ctl_time_s")}
    same = all(b[kk] == f[kk] for kk in other)
    line = dict(ds=str(f["ds"]), covered=f["covered"], AS_forced=f["AS"], other_fields_equal=same,
                trace_path=f.get("trace_path"), trace_steps=f.get("trace_steps"))
    if f["covered"]:
        tr = json.load(open(os.path.join(REPO, f["trace_path"]) if not os.path.isabs(f["trace_path"]) else f["trace_path"]))
        F = tr["fields"]; st = tr["steps"]
        col = lambda name: [row[F.index(name)] for row in st]
        line.update(n_steps=len(st), sum_unserved_kWh=sum(col("unserved_kW")) * p.dt, rec_U=f["U"],
                    sum_fuel=sum(col("fuel_L")), rec_fuel_raw=f["fuel_raw"], last_s_next=col("s_next")[-1], rec_s_de=f["s_de"],
                    inline_equal=(q["trace"]["steps"] == st and q["trace_steps"] == f["trace_steps"]))
        consistent = (abs(line["sum_unserved_kWh"] - f["U"]) < 1e-9 and abs(line["sum_fuel"] - f["fuel_raw"]) < 1e-9
                      and line["last_s_next"] == f["s_de"] and len(st) == C.P and line["inline_equal"])
        line["consistent"] = consistent
        ok_all &= consistent
    ok_all &= same
    print(json.dumps(line, default=str))
print("files written:", sorted(os.listdir(TD)) if os.path.exists(TD) else [])
print("SYNTHETIC TRACE TEST", "PASS" if ok_all and os.path.exists(TD) else "FAIL")

# ---- part 2: toy plant (truth load scaled in this process only), real tau_A, levels unchanged -> covered days with real A > tau_A
import copy, types
print("--- part 2: toy plant")
res2 = None
for fac in (1.5, 2.0, 3.0):
    toy = copy.copy(site)
    real_dt = site.day_truth
    def dt_scaled(self, i0, _f=fac):
        L, V, nf = real_dt(i0)
        return L * _f, V, nf
    toy.day_truth = types.MethodType(dt_scaled, toy)
    arm = Arm(NeverOn(), "cert", "aci", 0.10, name=f"toy{fac}_never_on|cert_aci_0.10")
    arm.nekoei = True; arm.roll_fit = dict(N_max=ar["size"]["N_max"], r_up=ar["size"]["r_up"])
    arm.trace_dir = TD
    recs = simulate(toy, ar["fc"], ar["sigT"], p, days_all[:10], arm, LV)
    cases = [r for r in recs if r["covered"] and r["AS"]]
    print("factor", fac, "covered A>tau days", len(cases))
    if cases:
        r = cases[0]
        tr = json.load(open(os.path.join(REPO, r["trace_path"])))
        F = tr["fields"]; st = tr["steps"]
        su = sum(row[F.index("unserved_kW")] for row in st) * p.dt
        print(json.dumps(dict(ds=str(r["ds"]), A=r["A"], U=r["U"], U_F0=r["U_F0"], tau_A=C.TAU_A, trace_path=r["trace_path"],
                              n_shortfall_steps=len(r["trace_steps"]), first_steps=r["trace_steps"][:8],
                              sum_unserved_kWh=su, consistent=abs(su - r["U"]) < 1e-9 and r["trace_steps"] == tr["shortfall_steps"])))
        res2 = abs(su - r["U"]) < 1e-9
        break
print("TOY PLANT TRACE TEST", "PASS" if res2 else "NO CASE / FAIL")

# ---- part 3: toy certificate levels (q = 0, S = 0 -> 'covered' by construction, bound = point forecast) + scaled load
print("--- part 3: toy levels q=0, S=0")
res3 = None
LV0 = {ds: dict(v, q=0.0, mode="normal", S_sigma=0.0, S_const=0.0) for ds, v in LV.items()}
for fac in (1.5, 2.0, 3.0):
    toy = copy.copy(site)
    def dt_scaled(self, i0, _f=fac):
        L, V, nf = real_dt(i0)
        return L * _f, V, nf
    toy.day_truth = types.MethodType(dt_scaled, toy)
    arm = Arm(NeverOn(), "cert", "aci", 0.10, name=f"toyq0_{fac}_never_on|cert_aci_0.10")
    arm.nekoei = True; arm.roll_fit = dict(N_max=ar["size"]["N_max"], r_up=ar["size"]["r_up"])
    arm.trace_dir = TD
    recs = simulate(toy, ar["fc"], ar["sigT"], p, days_all[:10], arm, LV0)
    cases = [r for r in recs if r["covered"] and r["AS"]]
    print("factor", fac, "covered A>tau days", len(cases))
    if cases:
        r = cases[0]
        tr = json.load(open(os.path.join(REPO, r["trace_path"])))
        F = tr["fields"]; st = tr["steps"]
        su = sum(row[F.index("unserved_kW")] for row in st) * p.dt
        ex = st[r["trace_steps"][0]]
        print(json.dumps(dict(ds=str(r["ds"]), A=r["A"], U=r["U"], U_F0=r["U_F0"], tau_A=C.TAU_A, trace_path=r["trace_path"],
                              n_shortfall_steps=len(r["trace_steps"]), first_steps=r["trace_steps"][:8],
                              first_shortfall_row=dict(zip(F, ex)), sum_unserved_kWh=su,
                              consistent=abs(su - r["U"]) < 1e-9 and r["trace_steps"] == tr["shortfall_steps"])))
        res3 = abs(su - r["U"]) < 1e-9
        break
print("TOY LEVELS TRACE TEST", "PASS" if res3 else "NO CASE / FAIL")
