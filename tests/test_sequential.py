import json
from pathlib import Path

import numpy as np
import pytest
from gymnasium.utils.env_checker import check_env

from grabsupply.sequential import ACTIONS, STRESS, Fleet, episode


def test_gym():
    check_env(Fleet(), skip_render_check=True)
    with pytest.raises(ValueError):
        Fleet(length=0)


@pytest.mark.parametrize("a", range(4))
def test_transition(a):
    env = Fleet(scenario="traffic")
    env.reset(seed=90)
    cash = trips = 0
    for i in range(7):
        obs, r, done, cut, info = env.step(a)
        h, q, n, c, _w, net, k, fail, late = info["metrics"]
        trips += h
        cash += net
        assert h <= min(n - late, q) and c <= 6 and k * 0.4 <= 6 and not fail
        assert done == (i == 6) and not cut and r == pytest.approx(sum(info["terms"]))
        assert len(env.zone) == 32 and min(env.zone) >= 0 and max(env.zone) < 4
        assert env.observation_space.contains(obs)
    assert sum(env.cash) == pytest.approx(cash) and sum(env.trips) == trips
    with pytest.raises(ValueError):
        env.step(a)
    x = episode(env, 90, a)
    np.testing.assert_allclose(np.delete(x, 8), np.delete(episode(env, 90, a), 8))


def test_evidence():
    r = json.loads(Path("reports/sequential.json").read_text())
    assert len(r["models"]) == 3
    for case in STRESS:
        for policy in (*ACTIONS, "Q"):
            row = r[case][policy]
            assert len(row) == len(r["columns"]) and row[9] == 0
            assert row[12] == pytest.approx(row[0] - 0.25 * row[4], abs=0.00002)
        assert np.mean(r[case]["seed_rewards"]) == pytest.approx(
            r[case]["Q"][0], abs=0.00001
        )
