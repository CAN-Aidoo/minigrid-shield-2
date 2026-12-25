# SPDX-License-Identifier: MIT
"""Fast unit tests (no data needed). Run: python3 -m pytest -q experiments/tests"""
import os
import sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from mgs import config as C  # noqa: E402
from mgs.data import HeldoutError, assert_dev  # noqa: E402
from mgs.plant import site_params, step  # noqa: E402
from mgs.reserve import WindowReserve, certify, reserve  # noqa: E402
from mgs.conformal import ACI, fixed_level  # noqa: E402


def test_heldout_guard():
    with pytest.raises(HeldoutError):
        assert_dev([C.HELDOUT])
    assert assert_dev([C.HELDOUT - pd.Timedelta("5min")])


def test_bus_identity_and_delay():
    p = site_params(3.0, 2.0, 1.0, 3)
    s, on, rem = p.s_min + 1, False, 0
    for j in range(10):
        o = step(p, s, on, rem, True, 1.0, 1.0, 1.5, 0.3)
        assert abs(0.3 + o[3] + o[4] - (1.5 - o[6] + o[5] + o[7])) <= 1e-12
        assert (o[3] == 0.0) == (j < 3)
        s, on, rem = o[0], o[1], o[2]


def test_tolerance_rule():
    assert C.tol_p(0.95, 1 / 12) == 1e-9 + 1e-9 * 0.95 / (1 / 12)
    assert C.P * ((C.tol_p(0.95, 1 / 12) + 1e-9) / 12 + 1e-9 * 0.95) < C.TAU_A


def test_cached_reserve_bit_identical():
    rng = np.random.default_rng(0)
    p = site_params(4.0, 3.5, 0.8, 6)
    for _ in range(300):
        ub = list(rng.uniform(-2, 6, int(rng.integers(2, 288))))
        wr = WindowReserve(p, ub, p.s_min)
        t = int(rng.integers(0, len(ub) - 1)); rh = int(rng.integers(0, 7))
        assert wr.R(t, rh) == reserve(p, ub[t + 1:], rh, p.s_min)
        a = (float(rng.random() < .5), float(rng.random()), float(rng.random()))
        s = float(rng.uniform(p.s_min, p.s_max))
        assert wr.certify(t, s, False, 0, a)[:2] == certify(p, s, False, 0, ub[t:], p.s_min, a)[:2]


def test_conformal_level_and_aci_modes():
    assert fixed_level([1, 2, 3, 4], 0.10) == float("inf")      # ceil(5 * 0.9) = 5 > 4
    assert fixed_level(list(range(1, 20)), 0.10) == 18.0
    a = ACI(0.10, 0.05, [1.0, 2.0], alpha1=1.2)
    assert a.level()[1] == "R7" and a.update(0.0) == 1
    b = ACI(0.10, 0.05, [1.0, 2.0], alpha1=-0.01)
    assert b.level() == (float("inf"), "R5") and b.update(99.0) == 0
