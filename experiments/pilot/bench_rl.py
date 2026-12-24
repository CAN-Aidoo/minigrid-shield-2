# SPDX-License-Identifier: MIT
"""PILOT timing only (not a result): wall-clock rates of SAC / PPO / env stepping on the predecessor env.
usage: python -B bench_rl.py ALGO(env|sac|ppo) UNITS TRAIN_FREQ SECONDS SHIELD(0|1) THREADS TAG"""
import json, os, sys, time
from common import OUT, TRAIN_SEEDS
import numpy as np, torch
from stable_baselines3 import SAC, PPO
from stable_baselines3.common.callbacks import BaseCallback
from experiments.sim import MinigridEnv, MinigridParams

algo, units, tf, secs, shield, threads, tag = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6]), sys.argv[7]
assert secs <= 240
torch.set_num_threads(threads)
p = MinigridParams()
env = MinigridEnv(p, seeds=TRAIN_SEEDS, shield=bool(shield))
for s in TRAIN_SEEDS: env._scenario(s)            # pre-generate scenarios, excluded from timing
res = dict(label="PILOT", algo=algo, units=units, train_freq=tf, shield=shield, threads=threads, load_start=os.getloadavg()[0])


class Stop(BaseCallback):
    """Clock starts at step `warm`; stops `secs` later."""
    def __init__(self, warm): super().__init__(); self.warm = warm; self.t0 = None
    def _on_step(self):
        if self.t0 is None and self.num_timesteps >= self.warm: self.t0 = time.perf_counter(); self.n0 = self.num_timesteps
        return self.t0 is None or time.perf_counter() - self.t0 < secs


if algo == "env":
    env.reset(seed=0); rng = np.random.default_rng(0); n = 0; t0 = time.perf_counter()
    while time.perf_counter() - t0 < secs:
        _, _, _, done, _ = env.step(rng.uniform(-1, 1, 3)); n += 1
        if done: env.reset()
    wall = time.perf_counter() - t0
    res.update(steps=n, wall_s=wall, steps_per_s=n / wall)
else:
    kw = dict(policy_kwargs=dict(net_arch=[units, units]), seed=0, device="cpu", gamma=0.995, verbose=0)
    if algo == "sac":
        m = SAC("MlpPolicy", env, train_freq=tf, gradient_steps=1, batch_size=256, buffer_size=200_000, learning_starts=1000, **kw)
        cb = Stop(1100)
    else:
        m = PPO("MlpPolicy", env, n_steps=2048, batch_size=256, n_epochs=5, **kw)
        cb = Stop(1)                       # PPO learns every 2048 steps; see end-of-rollout accounting below
        class Roll(Stop):
            def _on_rollout_start(self):   # clock: whole rollout+update cycles only
                now = time.perf_counter()
                if self.t0 is None: self.t0 = now; self.n0 = self.num_timesteps
                self.last = (now, self.num_timesteps)
            def _on_step(self): return time.perf_counter() - self.t0 < secs
        cb = Roll(0)
    m.learn(total_timesteps=10**9, callback=cb)
    if algo == "sac":
        wall = time.perf_counter() - cb.t0; n = m.num_timesteps - cb.n0
        res.update(steps=n, wall_s=wall, steps_per_s=n / wall, updates_per_s=n / tf / wall)
        t0 = time.perf_counter(); g = 0
        while time.perf_counter() - t0 < 10: m.train(gradient_steps=50, batch_size=256); g += 50
        res["pure_updates_per_s"] = g / (time.perf_counter() - t0)
    else:
        t, nn = cb.last; wall = t - cb.t0; n = nn - cb.n0
        res.update(steps=n, wall_s=wall, steps_per_s=n / wall, updates_per_s=(n / 2048) * 5 * 8 / wall)
res["load_end"] = os.getloadavg()[0]
json.dump(res, open(os.path.join(OUT, tag + ".json"), "w"), indent=1)
print(tag, {k: (round(v, 1) if isinstance(v, float) else v) for k, v in res.items() if k != "label"})
