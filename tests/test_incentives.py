from datetime import datetime

import numpy as np

from grabsupply.incentives import (
    allocate,
    base,
    calibration,
    legal,
    profiles,
    response,
    run,
)
from grabsupply.outlook import HOUR, issue


def test_history_and_segments():
    x = profiles(2, 100)
    for seed in (0, 1):
        outcome = np.random.default_rng(seed).random(100) < base(x)
        assert outcome.shape == (100,)
        np.testing.assert_array_equal(profiles(2, 100)[:, 0] >= 0.5, x[:, 0] >= 0.5)
    assert np.allclose(calibration(np.array([0, 1]), np.array([0.2, 0.8])), 0.2)


def test_response():
    p = response(0.2, 0.8, np.arange(5))
    assert (
        p[0] == 0.2
        and np.all(np.diff(p) > 0)
        and np.all(np.diff(p, 2) < 0)
        and max(p) <= 1
    )


def test_offer():
    x = np.array([[0.3, 0.5, 1], [0.7, 0.4, 0.2], [0.6, 0.5, 0.9]])
    z = np.array([0, 1, 1])
    e = np.array([True, True, False])

    def plan(b):
        return allocate(
            "model",
            np.full(3, 0.2),
            x,
            e,
            z,
            np.array([4, 0, 0, 0]),
            b,
            np.random.default_rng(1),
        )

    assert list(plan(4)) == [2, 0, 0]
    assert not plan(0).any()
    assert not legal(np.array([0, 0, 1]), e, z, x[:, 0] >= 0.5, 4)
    assert not legal(np.array([2, 2, 0]), e, z, np.ones(3), 4)
    assert not legal(np.array([2, 2, 0]), e, z, x[:, 0] >= 0.5, 3)


def test_pairing():
    class Fixed:
        def predict_proba(self, x):
            return np.full((len(x), 2), 0.5)

    now = datetime(2024, 12, 25, 8)
    rows = [(issue(now, now - HOUR, (8,) * 4, (5,) * 4, (1,) * 4), (20,) * 4)]

    def trial():
        return run(rows, Fixed(), "normal", 42, "model", False)

    a = trial()
    np.testing.assert_array_equal(a[:9], trial()[:9])
    assert a[0] == a[1] and a[4] <= 12 and a[3] == 100 * a[1] / 80
