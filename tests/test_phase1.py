from datetime import timedelta
from pathlib import Path

import duckdb
import pytest

from grabsupply.model import START, panel, score, simulate


def test_sql():
    db = duckdb.connect()
    db.execute("""create table trips(PULocationID integer,lpep_pickup_datetime timestamp);
    insert into trips values (41,'2024-01-01'),(41,'2024-01-01 00:59:59'),
    (264,'2024-01-01'),(41,NULL),(NULL,'2024-01-01'),(41,'2024-02-01'),
    (41,'2023-12-31')""")
    rows = db.sql(Path("sql/hourly.sql").read_text()).fetchall()
    assert rows == [(41, START, 2)]
    assert panel(rows, [41])[41] == [2] + [0] * 743


@pytest.mark.parametrize(
    "bad",
    [(1, START, 0), (1, START + timedelta(minutes=1), 1), (0, START, 1), (1, START, 1)],
)
def test_invalid(bad):
    with pytest.raises(ValueError):
        panel([(1, START, 1), bad], [1])


def test_rolling():
    x = [1] * 744
    x[408] = 3
    for lag in (24, 168):
        result = score({1: x}, 408, 576, lag)
        assert result["n"] == 168
        assert result["mae"] == pytest.approx((4 if lag == 24 else 2) / 168)
        x[600] = 900
        assert score({1: x}, 408, 576, lag) == result
    with pytest.raises(ValueError):
        score({1: x}, 408, 576, 0)
    with pytest.raises(ValueError):
        score({1: [0] * 744}, 576, 744, 24)


def test_supply():
    x = simulate(42, 15, 0.6, 672)
    assert x == simulate(42, 15, 0.6, 672)
    assert 0 <= min(x) < max(x) <= 15
    assert abs(sum(x) / 672 - 9) < 0.4
    assert simulate(1, 10, 0, 2) == [0, 0]
    assert simulate(1, 10, 1, 2) == [10, 10]
    with pytest.raises(ValueError):
        simulate(42, 1, 2, 1)
