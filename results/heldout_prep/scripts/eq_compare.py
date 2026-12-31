"""Compare re-simulated arms (/tmp/eqcheck/root) with stored results/raw arms. Excluded from the comparison: the manifest (new
input_sha256 field; time, load, git state differ by nature), the per-day wall-time field ctl_time_s (charter condition 3) and the
new optional trace fields (trace_steps, trace_path, trace). Everything else in the file (cell, arm, every record field) must be equal
after JSON load, and the canonical JSON bytes of the stripped records must hash equal."""
import hashlib, json, math, os, sys
sys.path.insert(0, "/tmp/eqcheck")
from eq_run import SAMPLE, RAW, OUT  # noqa: E402  (import has no side effect beyond definitions? see guard below)

DROP = {"ctl_time_s", "trace_steps", "trace_path", "trace"}


def strip(recs):
    return [{k: v for k, v in r.items() if k not in DROP} for r in recs]


def canon(x):
    return hashlib.sha256(json.dumps(x, sort_keys=True).encode()).hexdigest()


rows = []
for cid, arms in SAMPLE.items():
    for a in arms:
        f = a.replace("|", "__") + ".json"
        new_p = os.path.join(OUT, cid, f)
        if not os.path.exists(new_p) or os.path.getsize(new_p) < 10:
            rows.append((cid, a, "MISSING")); continue
        old, new = json.load(open(os.path.join(RAW, cid, f))), json.load(open(new_p))
        ro, rn = strip(old["records"]), strip(new["records"])
        extra_fields = sorted({k for r in new["records"] for k in r} - {k for r in old["records"] for k in r})
        same = (ro == rn) and old["cell"] == new["cell"] and old["arm"] == new["arm"]
        info = dict(n=len(ro), fields=len(ro[0]) if ro else 0, equal=same, sha_old=canon(ro)[:16], sha_new=canon(rn)[:16],
                    new_fields=extra_fields, new_manifest_keys=sorted(set(new["manifest"]) - set(old["manifest"])))
        if not same:
            nd, worst = 0, {}
            for x, y in zip(ro, rn):
                if x != y:
                    nd += 1
                    for k in x:
                        if x[k] != y.get(k) and isinstance(x[k], (int, float)) and isinstance(y.get(k), (int, float)):
                            worst[k] = max(worst.get(k, 0), abs(x[k] - y[k]))
                        elif x[k] != y.get(k):
                            worst[k] = "non-numeric differs"
            info.update(records_differing=nd, max_abs_diff={k: (round(v, 6) if isinstance(v, float) else v)
                                                              for k, v in sorted(worst.items())})
        rows.append((cid, a, info))
for r in rows:
    print(json.dumps(r))
