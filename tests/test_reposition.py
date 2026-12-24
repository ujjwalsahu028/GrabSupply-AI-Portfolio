from dataclasses import replace
from datetime import datetime
from random import Random

import pytest

from grabsupply.outlook import HOUR, VERSION, WEEK, issue
from grabsupply.reposition import episode, evaluate, observe, target
from grabsupply.routing import KM, POLICIES, State, check, decide

BASE = State((4, 0, 0, 0), (3, 0, 0, 0), (1, 2, 1, 0), cap=4)
NOW = datetime(2024, 12, 25, 6)
F = issue(NOW, NOW - HOUR, (4, 12, 8, 3), (1, 1, 1, 1), (5, 5, 5, 5))


def test_optimum():
    flow, failed = decide("optimal", BASE, Random(1))
    assert not failed and flow == {(0, 1): 2, (0, 2): 1}
    assert check(BASE, flow) == ((1, 2, 1, 0), 8)
    assert KM[0][3] == 6 and all(n >= 0 for row in KM for n in row)


@pytest.mark.parametrize("policy", POLICIES)
def test_constraints(policy):
    for rate in [5, 9, 15]:
        state = replace(BASE, minutes_per_km=rate, budget=80)
        flow, _ = decide(policy, state, Random(1))
        post, km = check(state, flow)
        assert sum(post) == 4 and min(post) >= 0 and max(post) <= 4 and km <= 2
        if rate == 15:
            assert not flow


def test_reject():
    for s, flow in [
        (BASE, {(0, 3): 1}),
        (BASE, {(0, 1): 4}),
        (replace(BASE, budget=10), {(0, 1): 1}),
        (replace(BASE, active=(4, 4, 0, 0)), {(0, 1): 1}),
        (BASE, {(0, 1): -1}),
    ]:
        with pytest.raises(ValueError):
            check(s, flow)
    assert decide("optimal", replace(BASE, cap=2), Random(2)) == ({}, True)


def test_interface():
    assert F.model == VERSION and target(F, NOW) == (5, 13, 9, 4)
    for bad in (None, (-1, 2, 3, 4), (float("nan"), 0, 0, 0)):
        assert issue(NOW, NOW - HOUR, bad, F.estimate, F.radius).model == WEEK
    for f in (
        replace(F, latest=NOW),
        replace(F, model="unknown"),
        replace(F, radius=(-1,) * 4),
        replace(F, target=NOW),
        replace(F, estimate=(1,)),
    ):
        with pytest.raises(ValueError):
            target(f, NOW)
    with pytest.raises(ValueError):
        target(F, NOW + HOUR)


def test_metrics():
    row = observe(4, 2, 8, 5)
    assert row["fulfillment_pct"] == 25 and row["wait_min"] == 16.25
    assert (
        row["net_per_hour"] == 2.25
        and row["cost"] == 2
        and row["utilization_pct"] == 50
    )
    assert observe(0, 0, 0, 0)["wait_min"] is None


def test_reproduction():
    rows = [
        (F, (4, 13, 7, 2)),
        (
            replace(F, issued=NOW + 2 * HOUR, target=NOW + 3 * HOUR, latest=NOW + HOUR),
            (4, 10, 7, 2),
        ),
    ]
    a = evaluate(rows, (2, 4))
    b = evaluate(rows, (2, 4))
    assert a["scenarios"] == b["scenarios"] and a["checks"] == 80
    assert episode(rows, 2, "normal", "stay")["empty_km"] == 0
    assert all(
        len({p["requests"] for p in s.values()}) == 1 for s in a["scenarios"].values()
    )
