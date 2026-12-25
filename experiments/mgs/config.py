# SPDX-License-Identifier: MIT
"""Design constants copied from PROTOCOL.md (frozen at G1). Section numbers in comments. Nothing here is fitted."""
import os
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.path.join(ROOT, "data/raw/vrmgeneration.parquet")
SRC_SHA256 = "aaf1534a359bc2b0ab931fcdb0c96fd5ce9884fa7ae9e92fafba4754b7736f95"          # section 3 Data
CACHE = os.environ.get("MGS2_CACHE", "/tmp/mgs2_cache")                                    # gitignored intermediate
PRED_REPO = os.environ.get("PRED_REPO", "/home/claude/minigrid-shield")                    # predecessor (read-only)

# Splits (section 3)
CAL_END = pd.Timestamp("2024-06-01 12:00:00")
EVAL_START = CAL_END
EVAL_LAST_DE = pd.Timestamp("2024-08-31 12:00:00")       # last scored evaluation operating day ends here
HELDOUT = pd.Timestamp("2024-09-01 00:00:00")
HELDOUT_UNLOCK_ENV = "MGS2_HELDOUT_UNLOCK_POST_G2"        # separate unlock flag (C6); must be unset before G2

PRIMARY = ["S06", "S08", "S12", "S15"]
SECONDARY = ["S07", "S09", "S10", "S11", "S13"]
POOL_ADDED = ["S07", "S09", "S10", "S13"]                 # 8-site pool = PRIMARY + these (S11: no held-out day)

# Operating day (2.1)
P = 288
DT_H = 1.0 / 12.0
DAY_START_H = 12
TAU_A = 1e-6                                              # kWh
FUEL_ADJ = 0.25 / 0.95                                    # L/kWh (V17: 0.26316)

# Plant (section 3; decisions 5-6)
Q_SIZE = 0.999            # C1: 99.9th percentile of 5-min means on usable calibration operating days
BATT_H = 2.0              # C2
P_INV_RATIO = 1.2
SOC_MIN_FRAC, SOC_MAX_FRAC = 0.20, 1.00
ETA_C = ETA_D = 0.95
GEN_MIN_FRAC = 0.30
FUEL_A = 0.25             # L/kWh
FUEL_B_FRAC = 0.08        # L/h per kW rated
S0_FRAC = 0.6             # continuous-run start SoC
VOLL = 5.0                # L/kWh (reward)
TERM_VALUE = 0.30         # L/kWh (reward terminal value)

# Factors (4.1)
KAPPA_FIXED = [1.2, 1.0, 0.8]
KAPPA_LOW_LADDER = [0.8, 0.7, 0.6, 0.5, 0.4, 0.3]
KAPPA_LOW_DEFAULT = 0.3
D_LEVELS = [3, 6]
D_MAX = 6
RUN_MIN = 3 * D_MAX + 1   # 19 steps
ALPHAS = [0.10, 0.05]
GAMMA = {0.10: 0.05, 0.05: 0.02}
BOUND_TYPES = ["const", "split", "aci"]
C_LADDER = [0.1, 0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0]    # C8
C_TUNE_START = pd.Timestamp("2024-05-01 12:00:00")       # last 31 calibration operating days

# Forecaster (4.4)
ISSUE_HOURS = [0, 6, 12, 18]
HORIZON = 288                                             # 24 h of 5-min leads
GB_PARAMS = dict(loss="squared_error", max_iter=300, learning_rate=0.05, max_leaf_nodes=31, early_stopping=False,
                 random_state=0)
N_FOLDS = 5
SIGMA_FLOOR_FRAC = 0.02
LEAD_BUCKETS_H = [0, 6, 12, 18, 24]

# Shield tolerances (4.3, D4)
TOL_S = 1e-9              # kWh
def tol_p(eta_d, dt):     # kW
    return 1e-9 + TOL_S * eta_d / dt

# Seeds (section 3)
SAC_SEEDS = list(range(101, 111))
SAC_RESERVE_SEEDS = [111, 112]
STRESS_RANDOM_SEED = 21
BOOT_SEED = 20261224
ORDER_SEED = 1224

# SAC (4.4)
SAC = dict(net_arch=[128, 128], batch_size=256, train_freq=4, gradient_steps=1, learning_rate=3e-4, buffer_size=int(1e6),
           gamma=0.995, learning_starts=int(1e4), total_timesteps=int(5e5), torch_threads=1)

# CE-MPC (4.4)
MPC = dict(dt_h=0.25, N=96, gap=1e-2, time_limit=5.0, resolve_every_steps=12)   # hourly on the 5-min plant

# LF (4.4)
LF_MARGIN, LF_MIN_RUN = 0.10, 6
CC_SOC_STOP = 0.8
