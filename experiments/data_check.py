"""Real-data go/no-go check (G0_novelty.md items 1-4). Site-level VRM telemetry only; no customer tables.
Site names are replaced by codes S01..; the name map is written to data/raw/ (gitignored) and never released."""
import sys, json, numpy as np, pandas as pd, pyarrow.parquet as pq
SRC = next((x for x in sys.argv[1:] if not x.startswith("--")), "data/raw/vrmgeneration.parquet")
OUT = "results/datacheck" if "--include-heldout" in sys.argv else "results/datacheck/dev_only"
import os; os.makedirs(OUT, exist_ok=True)
names = pq.ParquetFile(SRC).schema_arrow.names
pv_cols = [n for n in names if (n.startswith("Solar_Charger_") and n.endswith("_PV_power")) or
           (n.startswith("PV_Inverter_") and n.endswith(("_L1_Power", "_L2_Power", "_L3_Power")))]
load_cols = [f"System_overview_AC_Consumption_L{i}" for i in (1, 2, 3)]
gen_cols = [f"System_overview_Genset_L{i}" for i in (1, 2, 3)]
cols = ["timestamp_local", "Project_Name", "System_overview_Battery_SOC", "Battery_Monitor_State_of_charge",
        "Generator_start_stop_Generator_state", "System_overview_AC_Input"] + load_cols + gen_cols + pv_cols
df = pq.read_table(SRC, columns=cols).to_pandas()
for c in cols[2:]:
    if c != "Generator_start_stop_Generator_state":
        df[c] = pd.to_numeric(df[c], errors="coerce")
df["t"] = pd.to_datetime(df["timestamp_local"], errors="coerce")
# Held-out filter (G1 charter condition 4). This script first ran on 2026-12-24 before the held-out rule existed and then read all
# dates (counts only; disclosed in PROTOCOL.md). From now on it drops held-out rows unless --include-heldout is passed after G2.
# Note: uses the raw logger clock; the clock jump of 2024-03-11 is corrected in experiments/data_prep.py, not here.
HELDOUT_START = pd.Timestamp("2024-09-01 00:00")
if "--include-heldout" not in sys.argv:
    df = df[df["t"] < HELDOUT_START - pd.Timedelta(hours=3)].copy()   # 3 h margin covers the uncorrected clock offset
    assert (df["t"] < HELDOUT_START).all()
sites = sorted(df["Project_Name"].dropna().unique())
codes = {s: f"S{i+1:02d}" for i, s in enumerate(sites)}
json.dump(codes, open("data/raw/site_codes_PRIVATE.json", "w"), indent=1)
rows = []
for s in sites:
    d = df[df["Project_Name"] == s].sort_values("t")
    t = d["t"].dropna()
    step = t.diff().dt.total_seconds().median()
    days = (t.max() - t.min()).total_seconds() / 86400
    load = d[load_cols].sum(axis=1, min_count=1)
    pv = d[pv_cols].sum(axis=1, min_count=1)
    gen = d[gen_cols].sum(axis=1, min_count=1)
    soc = d["System_overview_Battery_SOC"].fillna(d["Battery_Monitor_State_of_charge"])
    # daily completeness at 15-min resolution: share of 15-min slots with both load and PV present
    q = pd.DataFrame({"t": d["t"], "load": load, "pv": pv}).dropna(subset=["t"]).set_index("t").resample("15min").mean()
    both = q["load"].notna() & q["pv"].notna()
    daycomp = both.groupby(both.index.date).mean()
    gstate = d["Generator_start_stop_Generator_state"].dropna().astype(str)
    rows.append(dict(site=codes[s], n=len(d), first=str(t.min())[:10], last=str(t.max())[:10], span_days=round(days),
                     median_step_s=step, load_present=round(load.notna().mean(), 3), pv_present=round(pv.notna().mean(), 3),
                     gen_present=round(gen.notna().mean(), 3), gen_nonzero=round((gen.fillna(0) > 100).mean(), 4),
                     gen_state_values="|".join(sorted(gstate.unique())[:4]), soc_present=round(soc.notna().mean(), 3),
                     soc_ge95=round((soc >= 95).mean(), 3), load_zero_share=round((load == 0).mean(), 3),
                     load_mean_kW=round(load.mean() / 1000, 2), load_p99_kW=round(load.quantile(0.99) / 1000, 2),
                     pv_max_kW=round(pv.max() / 1000, 1), gen_max_kW=round(gen.max() / 1000, 1) if gen.notna().any() else None,
                     days_ge95pct_complete=int((daycomp >= 0.95).sum())))
r = pd.DataFrame(rows)
r.to_csv(f"{OUT}/site_summary.csv", index=False)
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
print(r.to_string(index=False))
print("PV columns used:", len(pv_cols))
