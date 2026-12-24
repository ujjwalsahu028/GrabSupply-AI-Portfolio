"""Guard the published, frozen Phase 2 comparison."""

import json
from pathlib import Path

import pytest


def read(name: str) -> dict:
    return json.loads(Path(f"reports/{name}.json").read_text())


def test_months():
    rows = read("months")
    assert list(rows) == [f"2024-{m:02}" for m in range(1, 13)]
    assert sum(r["days"] for r in rows.values()) == 366
    assert all(
        r["raw"] == r["accepted"] + r["excluded"] and r["accepted"] >= 0.95 * r["raw"]
        for r in rows.values()
    )
    assert rows["2024-01"]["sha256"] == read("results")["sha256"]


def test_selection():
    selection = read("selection")
    result = read("forecast")
    parity = read("parity")
    assert parity["spark_equal"]
    assert selection["manifest"] == result["manifest"] == parity["manifest"]
    assert set(selection["folds"]) == {"7", "9", "10"}
    for k, row in result["test"].items():
        mean = sum(f[k]["mae"] for f in selection["folds"].values()) / 3
        assert mean == pytest.approx(selection["mean_mae"][k])
        assert row["n"] == 2976 and row["actual"] == 25858
        assert row["mae"] == pytest.approx(
            sum(z["mae"] for z in row["zones"].values()) / 4
        )
    assert result["selected"] == min(
        selection["mean_mae"], key=selection["mean_mae"].get
    )
    assert 0 <= result["interval"]["coverage"] <= 1
