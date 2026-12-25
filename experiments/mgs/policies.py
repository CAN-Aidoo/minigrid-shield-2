# SPDX-License-Identifier: MIT
"""Inner policies. Each has reset() and act(obs) -> (cmd_on, g_frac, bcap), where obs is a `PolicyView` (state + causal
information only: SoC, generator state, the latest usable vintage's point forecast; never the truth).
LF: predecessor LoadFollowing (margin 0.10, min_run 6; /home/claude/minigrid-shield/experiments/sim/controllers.py), not tuned,
reading nhat_t = the latest usable vintage's forecast for the current step (interpretation I1, REPORT.md).
CC: same start rule; once on, full power and charge until SoC >= 0.8 of capacity, then LF's stop rule (as the pilot's
`CycleCharging`, results/pilot/fuel_variance.py). Stress: never-on (0, 0, 1); random (seed 21, p_on 0.3, as the predecessor
RandomController). F: (1, 1, 1)."""
import numpy as np

from . import config as C


class PolicyView:
    __slots__ = ("p", "t", "s", "on", "rem", "nh", "nh_off", "tod")

    def __init__(self, p):
        self.p = p
        self.t = 0; self.s = 0.0; self.on = False; self.rem = 0
        self.nh = None       # latest usable vintage forecast array (leads 0..287)
        self.nh_off = 0      # lead index of the current step in nh
        self.tod = 0         # step of day (0..287), 12:00 = 0

    def nhat(self, k=0):
        return float(self.nh[self.nh_off + k])

    def nwin(self, a, b):
        return self.nh[self.nh_off + a:self.nh_off + b]


class Fallback:
    name = "F"
    def reset(self): pass
    def act(self, v): return (1.0, 1.0, 1.0)


class NeverOn:
    name = "never_on"
    def reset(self): pass
    def act(self, v): return (0.0, 0.0, 1.0)


class RandomPolicy:
    name = "random"
    def __init__(self, seed=C.STRESS_RANDOM_SEED, p_on=0.3):
        self.seed = seed; self.p_on = p_on; self.rng = np.random.default_rng(seed)
    def reset(self): self.rng = np.random.default_rng(self.seed)
    def act(self, v):
        return (float(self.rng.random() < self.p_on), float(self.rng.random()), float(self.rng.random()))


class LoadFollowing:
    name = "LF"
    def __init__(self, margin_frac=C.LF_MARGIN, min_run=C.LF_MIN_RUN):
        self.margin_frac = margin_frac; self.min_run = min_run; self.run = 0
    def reset(self): self.run = 0
    def act(self, v):
        p = v.p; n = v.nhat()
        usable = max(v.s - p.s_min, 0.0)
        need = (p.d + 1) * p.dt * max(n, 0.0) / p.eta_d + self.margin_frac * p.batt
        want_on = (usable < need and n > 0) or (n > p.p_inv)
        if v.on:
            self.run += 1
            if self.run < self.min_run: want_on = True
            elif n <= 0 and not want_on: want_on = False
            elif usable >= need * 1.5: want_on = False
            else: want_on = True
        else:
            self.run = 0
        g_frac = min(max(n, 0.0) / p.pg, 1.0)
        return (1.0 if want_on else 0.0, g_frac, 1.0)


class CycleCharging(LoadFollowing):
    name = "CC"
    def act(self, v):
        cmd, _, _ = super().act(v)
        if v.on and v.s < C.CC_SOC_STOP * v.p.batt:
            cmd = 1.0
        return (cmd, 1.0, 1.0)


def obs_vector(v):
    """The pilot's 11 SAC features (sac_timing.md; predecessor env._obs), normalised by N_net."""
    p = v.p; N = p.N_net
    ang = 2 * np.pi * (v.tod % C.P) / C.P
    w12 = v.nwin(0, 12); w36 = v.nwin(0, 36); w72 = v.nwin(0, 72)
    return np.array([(v.s - p.s_min) / (p.s_max - p.s_min), float(v.on), v.rem / max(p.d, 1), np.sin(ang), np.cos(ang),
                     v.nhat() / N, w12.mean() / N, w36.mean() / N, w72.mean() / N, w36.max() / N, w36.min() / N],
                    dtype=np.float32)


def decode(a):
    return (1.0 if a[0] > 0 else 0.0, float(np.clip((a[1] + 1) / 2, 0, 1)), float(np.clip((a[2] + 1) / 2, 0, 1)))


class SACPolicy:
    """Wraps a trained SB3 SAC model; deterministic actions. `act` calls the actor directly under no_grad and applies SB3's
    own unscale formula (the same torch operations as SAC.predict without its per-call overhead); equality with
    SAC.predict is asserted by validation (V16 record) and experiments/tests/test_sac_fastpath.py."""
    name = "SAC"
    def __init__(self, model):
        import torch
        self.model = model; self._torch = torch
        self.lo = model.action_space.low; self.hi = model.action_space.high
    def reset(self): pass
    def action(self, o):
        th = self._torch
        with th.no_grad():
            a = self.model.actor(th.as_tensor(o[None]), deterministic=True).cpu().numpy().reshape((-1, 3))
        return (self.lo + (0.5 * (a + 1.0) * (self.hi - self.lo)))[0]
    def act(self, v):
        return decode(self.action(obs_vector(v)))
