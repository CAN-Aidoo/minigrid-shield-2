"""D1 loader test on a SYNTHETIC parquet (/tmp only; no real data file is opened). The unlock check is patched to True inside this
process only (the env flag stays unset); C.SRC_SHA256 is patched to the toy file's hash. Checks:
 (a) the frozen pipeline with the filter lifted reads rows >= 2024-09-01 and the grid ends at the midnight after the last row;
 (b) data_prep.HELDOUT and data_prep.load_dev are restored afterwards;
 (c) on the development range, the causal series of the held-out build equals the development build (past-only), the grid
     start is the same, and held-out days start at 2024-09-01 12:00;
 (d) heldout.forecaster keeps every stored vintage and issues new ones (>= 2024-09-01 00:00) with the frozen final model; a
     post-calibration development vintage recomputed from the held-out build equals the stored one."""
import hashlib, os, sys
import numpy as np, pandas as pd, pyarrow as pa, pyarrow.parquet as pq
REPO = "/home/claude/minigrid-shield-2"; sys.path.insert(0, os.path.join(REPO, "experiments"))
assert os.environ.get("MGS2_HELDOUT_UNLOCK_POST_G2") is None
os.environ["MGS2_CACHE"] = "/tmp/eqcheck/toycache"
from mgs import config as C, data, heldout
import data_prep as dp

src = "/tmp/eqcheck/toy.parquet"
rng = np.random.default_rng(0)
t = pd.date_range("2024-01-20", "2024-10-12 23:45", freq="15min")
rows = []
for k in range(16):
    hr = t.hour + t.minute / 60
    pvw = np.clip(np.sin((hr - 6) / 12 * np.pi), 0, None) * (2500 + 300 * k) * rng.uniform(0.7, 1.0, len(t))
    lo = 300 + 150 * np.cos((hr - 20) / 24 * 2 * np.pi) + rng.normal(0, 20, len(t))
    stamp = t.where(t >= pd.Timestamp("2024-03-11 02:00"), t - pd.Timedelta(hours=1))   # logger runs 1 h behind before the jump
    df = pd.DataFrame({"timestamp_local": stamp, "Project_Name": f"toy site {k:02d}", "VE_Bus_System_Low_battery": "Ok",
                       "System_overview_Battery_SOC": 60.0, "Battery_Monitor_State_of_charge": np.nan,
                       **{f"System_overview_AC_Consumption_L{i}": lo for i in (1, 2, 3)},
                       **{f"System_overview_Genset_L{i}": 0.0 for i in (1, 2, 3)}, "Solar_Charger_1_PV_power": pvw})
    rows.append(df)
pq.write_table(pa.Table.from_pandas(pd.concat(rows, ignore_index=True)), src)
sha = hashlib.sha256(open(src, "rb").read()).hexdigest()
C.SRC_SHA256 = sha
real_flag = data.heldout_unlocked
data.heldout_unlocked = heldout.heldout_unlocked = lambda: True          # this process only
H0, L0 = dp.HELDOUT, dp.load_dev
ho = heldout.build_cache(src=src, path="/tmp/eqcheck/toy_heldout.pkl")
print("(a) grid_end", ho["meta"]["grid_end"], "last_row", ho["meta"]["last_row"])
print("(b) restored:", dp.HELDOUT == H0 and dp.load_dev is L0, dp.HELDOUT)
dev = data.build_cache(src=src)                                         # frozen development build of the same toy file
code = "S01"
sd = data.Site(code, dev["sites"][code]); sh = data.Site(code, ho["sites"][code], allow_heldout=True)
n = sd.n
eq = lambda a, b: bool(np.array_equal(a, b, equal_nan=True))
print("(c) dev grid end", sd.ts[-1], "| held-out grid end", sh.ts[-1], "| same t0", sd.t0 == sh.t0,
      "| causal x_c equal on dev range", eq(sd.x_c, sh.x_c[:n]), "| truth x equal on dev range", eq(sd.x, sh.x[:n]),
      "| rows >= 2024-09-01 in held-out build", int((sh.ts >= C.HELDOUT).sum()))
hd = heldout.days(sh)
print("    held-out days", len(hd), "first", hd[0]["ds"], "last", hd[-1]["ds"], "| any < 2024-09-01 12:00:", any(x["ds"] < heldout.FIRST_DS for x in hd))
from mgs.forecast import SiteForecaster, features
import mgs.config as CC
CC.GB_PARAMS = dict(CC.GB_PARAMS, max_iter=20)                         # toy speed only
fc = SiteForecaster(sd).fit()
h = heldout.forecaster(fc, sh)
new = [i for i in h.vint if i not in fc.vint]
kept = all(h.vint[i] is fc.vint[i] for i in fc.vint)
last_dev = max(i for i in fc.vint if sd.ts[i] >= C.CAL_END)
X, _ = features(sh, np.array([last_dev]))
re = fc.final.predict(X)
print("(d) stored vintages kept", kept, "| new vintages", len(new), "first new issue", sh.ts[min(new)],
      "| all new issues >= 2024-09-01", all(sh.ts[i] >= C.HELDOUT for i in new),
      "| dev vintage recomputed from held-out build equal", bool(np.array_equal(re, fc.vint[last_dev])),
      "| fc.site still dev", fc.site is sd)
