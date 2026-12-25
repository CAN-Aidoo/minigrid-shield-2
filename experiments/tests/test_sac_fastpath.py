# SPDX-License-Identifier: MIT
"""SACPolicy.action equals SB3 SAC.predict(deterministic=True) bit for bit (untrained model; no data needed)."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def test_fastpath_identical():
    import gymnasium as gym
    import torch
    from stable_baselines3 import SAC
    from mgs.policies import SACPolicy
    torch.set_num_threads(1)
    class E(gym.Env):
        observation_space = gym.spaces.Box(-np.inf, np.inf, (11,), np.float32)
        action_space = gym.spaces.Box(-1.0, 1.0, (3,), np.float32)
        def reset(self, seed=None, options=None): return np.zeros(11, np.float32), {}
        def step(self, a): return np.zeros(11, np.float32), 0.0, False, True, {}
    m = SAC("MlpPolicy", E(), policy_kwargs=dict(net_arch=[128, 128]), seed=3, device="cpu")
    pol = SACPolicy(m)
    O = np.random.default_rng(0).normal(0, 2, (2000, 11)).astype(np.float32)
    assert all(np.array_equal(m.predict(o, deterministic=True)[0], pol.action(o)) for o in O)
