"""Held-out lock tests with the unlock flag UNSET (no data row >= 2024-09-01 is read: every call below raises first)."""
import os, sys
REPO = "/home/claude/minigrid-shield-2"; sys.path.insert(0, os.path.join(REPO, "experiments"))
assert os.environ.get("MGS2_HELDOUT_UNLOCK_POST_G2") is None
import run
from mgs import heldout, data
print("gates G2 approved, flag unset -> heldout_unlocked():", data.heldout_unlocked())
for name, fn in [("run.heldout_guard()", run.heldout_guard),
                 ("run.stage_days(<any site>, 'heldout')", lambda: run.stage_days(object(), "heldout")),
                 ("heldout.build_cache()", heldout.build_cache), ("heldout.load_sites()", heldout.load_sites),
                 ("heldout.days(<site>)", lambda: heldout.days(object())),
                 ("heldout.forecaster(...)", lambda: heldout.forecaster(None, None)),
                 ("run.cell_levels(L_heldout_S06_a0.1)", lambda: run.cell_levels(dict(id="L_heldout_S06_a0.1", kind="levels",
                                                     stage="heldout", site="S06", alpha=0.10), "/tmp/eqcheck/ho_should_not_exist"))]:
    try:
        fn(); print("NOT REFUSED:", name)
    except (run.GuardError, data.HeldoutError) as e:
        print("refused:", name, "->", type(e).__name__, str(e)[:110])
print("heldout/ listing unchanged (names only):", sorted(os.listdir(os.path.join(REPO, "heldout"))))
print("/tmp/eqcheck/ho_should_not_exist exists:", os.path.exists("/tmp/eqcheck/ho_should_not_exist"))
