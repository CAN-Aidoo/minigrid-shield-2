# SPDX-License-Identifier: MIT
"""PILOT helpers. Imports the predecessor simulator read-only (synthetic data, DEV seeds only; no Renewvia, no heldout)."""
import os, sys
sys.dont_write_bytecode = True          # never write into the read-only predecessor tree
PRED = os.environ.get("PRED_REPO", "/home/claude/minigrid-shield")
sys.path.insert(0, PRED)
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "results", "pilot", "raw")
TRAIN_SEEDS = list(range(0, 40))        # predecessor DEV-train range
