# SPDX-License-Identifier: MIT
"""SAC training environment (PROTOCOL 4.4): SB3 SAC, MLP [128, 128], batch 256, train_freq 4, gradient_steps 1, lr 3e-4,
buffer 1e6, gamma 0.995, learning_starts 1e4, N = 5e5 env steps, 1 torch thread. Episodes: one calibration operating day of a
primary site drawn uniformly (pooled over the 4 primary sites; each site's own plant at kappa x its N_net), initial SoC uniform in
[0.4, 1.0] of capacity, generator off; observation = the pilot's 11 features normalised by N_net, forecast summaries from
out-of-fold vintages; reward -(fuel + 5 x unserved kWh) per step, terminal value 0.30 L/kWh of the stored-energy change.
Trained unshielded; final checkpoint used; no selection on any outcome. The day sampler is seeded by the SAC seed."""
import numpy as np
import gymnasium as gym

from . import config as C
from .data import calibration_days, load_sites
from .fit import artefacts
from .plant import site_params, step
from .policies import PolicyView, decode, obs_vector
from .sim import latest_vintage


class CalDay:
    __slots__ = ("site", "p", "L", "V", "nh", "off", "tod")


def build_days(kappa, d, codes=C.PRIMARY):
    S = load_sites(codes); A = artefacts(codes)
    days = []
    for s in codes:
        a = A[s]; site = S[s]; fc = a["fc"]
        p = site_params(a["size"]["N_L"], a["size"]["N_net"], kappa, d, site=s)
        for day in calibration_days(site):
            assert day["de"] <= C.CAL_END
            L, V, _ = site.day_truth(day["i0"])
            cd = CalDay(); cd.site = s; cd.p = p; cd.L = L; cd.V = V
            cd.nh = []; cd.off = []; cd.tod = []
            for j in range(C.P):
                i = day["i0"] + j
                f, o = latest_vintage(fc, i)
                cd.nh.append(f); cd.off.append(o); cd.tod.append(i % C.P)
            days.append(cd)
    return days


class MinigridDayEnv(gym.Env):
    metadata = {"render_modes": []}

    def __init__(self, days, seed=0):
        self.days = days
        self.observation_space = gym.spaces.Box(-np.inf, np.inf, (11,), np.float32)
        self.action_space = gym.spaces.Box(-1.0, 1.0, (3,), np.float32)
        self.rng = np.random.default_rng(seed)
        self.day = None

    def _obs(self):
        v = self.v; cd = self.day
        v.t = self.j; v.tod = cd.tod[self.j]; v.nh = cd.nh[self.j]; v.nh_off = cd.off[self.j]
        v.s = self.s; v.on = self.on; v.rem = self.rem
        return obs_vector(v)

    def reset(self, seed=None, options=None):
        if seed is not None:
            self.rng = np.random.default_rng(seed)
        self.day = self.days[int(self.rng.integers(len(self.days)))]
        p = self.day.p
        self.v = PolicyView(p)
        self.s = float(self.rng.uniform(0.4, 1.0)) * p.batt
        self.s = min(max(self.s, p.s_min), p.s_max)
        self.s0 = self.s; self.on = False; self.rem = 0; self.j = 0
        return self._obs(), {}

    def step(self, action):
        cd = self.day; p = cd.p; j = self.j
        cmd, gf, bc = decode(np.asarray(action, float))
        o = step(p, self.s, self.on, self.rem, cmd > 0.5, gf, bc, cd.L[j], cd.V[j])
        self.s, self.on, self.rem = o[0], o[1], o[2]
        r = -(o[8] + C.VOLL * o[6] * p.dt)
        self.j += 1
        trunc = self.j >= C.P
        if trunc:
            r += C.TERM_VALUE * (self.s - self.s0)
            self.j = C.P - 1
        obs = self._obs()
        if trunc:
            self.j = C.P
        return obs, float(r), False, trunc, {}


def train_sac(kappa, d, seed, total_timesteps=C.SAC["total_timesteps"], days=None, verbose=0):
    import torch
    from stable_baselines3 import SAC
    torch.set_num_threads(C.SAC["torch_threads"])
    days = days if days is not None else build_days(kappa, d)
    env = MinigridDayEnv(days, seed=seed)
    model = SAC("MlpPolicy", env, policy_kwargs=dict(net_arch=list(C.SAC["net_arch"])), batch_size=C.SAC["batch_size"],
                train_freq=C.SAC["train_freq"], gradient_steps=C.SAC["gradient_steps"], learning_rate=C.SAC["learning_rate"],
                buffer_size=C.SAC["buffer_size"], gamma=C.SAC["gamma"], learning_starts=C.SAC["learning_starts"],
                seed=seed, device="cpu", verbose=verbose)
    model.learn(total_timesteps=total_timesteps, progress_bar=False)
    return model
