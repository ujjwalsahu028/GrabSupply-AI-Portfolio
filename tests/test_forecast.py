import numpy as np
import pytest
import torch
from threadpoolctl import threadpool_limits

from grabsupply.forecast import CLOCK, COLUMNS, features, fit, masks, metrics, predict


def test_future_blind():
    data = np.arange(len(CLOCK) * 4).reshape(-1, 4)
    x, _, h, _ = features(data)
    t = 2000
    i = np.flatnonzero(h == t)[0]
    assert x[i, 0] == data[t - 24, 0]
    assert x[i, COLUMNS.index("mean6")] == data[t - 7 : t - 1, 0].mean()
    data[t - 1 :] = 999999
    altered = features(data)[0]
    np.testing.assert_array_equal(x[h <= t], altered[h <= t])


def test_folds():
    _, _, h, _ = features(np.ones((8784, 4)))
    for m in (7, 9, 10, 11, 12):
        train, val = masks(h, m)
        assert h[train].max() < h[val].min() - 1
        assert all(CLOCK[t].month == m for t in h[val])
    assert val.sum() == 2976
    assert all((CLOCK[t].month, CLOCK[t].day) not in [(3, 10), (11, 3)] for t in h)


def test_quality():
    with pytest.raises(ValueError):
        features(np.full((8784, 4), np.nan))
    assert metrics(np.array([0, 2]), np.array([1, 1]))["wape"] == 100
    assert metrics(np.zeros(2), np.ones(2))["wape"] is None


def test_learners():
    torch.set_num_threads(1)
    x = np.random.default_rng(1).uniform(size=(128, len(COLUMNS)))
    with threadpool_limits(limits=1):
        a = predict(fit(x, x[:, 0] + 1), x)
        b = predict(fit(x, x[:, 0] + 1), x)
    for k, v in a.items():
        assert v.shape == (128,) and np.all(v >= 0)
        np.testing.assert_allclose(v, b[k])
    np.testing.assert_array_equal(a["week"], x[:, 1])
    np.testing.assert_allclose(a["four_week"], x[:, 1:5].mean(1))
