import json
import logging
import shutil
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from grabsupply import api, serving
from grabsupply.monitor import evaluate
from scripts.service_demo import audit, batch, supply

client = TestClient(api.app)


def test_health():
    for path in ("/health", "/ready", "/v1/models"):
        r = client.get(path)
        assert r.status_code == 200 and r.headers["X-Request-ID"]
    assert client.get("/ready").json()["status"] == "ready"
    assert api.registry.meta["verified"] == 2976 and api.registry.q


def test_forecast():
    a, b = [client.post("/v1/forecast", json=batch()).json() for _ in range(2)]
    assert a == b and a["predictions"][0]["pickups"] == pytest.approx(5.56421719)
    assert len(a["predictions"]) == 4
    assert client.post("/v1/forecast", content=b"x" * 65537).status_code == 413


@pytest.mark.parametrize(
    "k,v",
    [
        ("history", [1]),
        ("latest", "2024-12-25T08:00:00"),
        ("issued", "2024-12-25T07:00:00"),
        ("zone", 99),
        ("path", "PRIVATE_FIXTURE"),
    ],
)
def test_reject(k, v, caplog):
    d = batch()
    d["items"][0][k] = v
    with caplog.at_level(logging.INFO, logger="grabsupply.audit"):
        r = client.post("/v1/forecast", json=d)
    assert r.status_code == 422 and r.headers["X-Request-ID"] == r.json()["request_id"]
    assert (
        "PRIVATE_FIXTURE" not in caplog.text + r.text
        and r.json()["request_id"] in caplog.text
    )


@pytest.mark.parametrize("file", ["metadata.json", "trees.json", None])
def test_fail_closed(tmp_path, monkeypatch, file):
    if file:
        shutil.copytree(serving.ROOT, tmp_path, dirs_exist_ok=True)
        (tmp_path / file).write_text("{}")
    monkeypatch.setattr(api, "registry", serving.Registry(tmp_path))
    r = client.post("/v1/forecast", json=batch()).json()["predictions"][1]
    assert r["model"] == "mean4-v1" and r["pickups"] == 20 and r["fallback"]


def test_plan(monkeypatch):
    d = supply()
    r = client.post("/v1/plan", json=d).json()
    assert r["policy"] == "optimal-v1" and sum(r["post"]) == 22 and r["cost_cu"] <= 6
    d["experimental"] = True
    monkeypatch.delenv("ALLOW_Q", raising=False)
    assert client.post("/v1/plan", json=d).status_code == 422
    monkeypatch.setenv("ALLOW_Q", "1")
    assert client.post("/v1/plan", json=d).json()["policy"].startswith("q31-v1")
    d["capacity"] = 2
    assert client.post("/v1/plan", json=d).status_code == 422
    monkeypatch.setattr(serving, "decide", lambda *args: ({}, True))
    r = client.post("/v1/plan", json=supply()).json()
    assert r["fallback"] == "solver" and not r["moves"]
    monkeypatch.setattr(serving, "decide", lambda *args: ({(0, 3): 9}, False))
    assert client.post("/v1/plan", json=supply()).json()["fallback"] == "constraint"


def test_monitor():
    d = audit()
    a = evaluate(api.Audit(**d), [3, 17, 8, 4])
    assert a["mae"] == a["rmse"] == 1 and a["wape"] == 12.5
    assert a["zone_gap_pp"] == 70 and "group_gap_pp" in a["alerts"]
    d["as_of"] = "2024-12-25T09:00:00"
    assert client.post("/v1/evaluate", json=d).status_code == 422
    del d["actual"]
    for row in d["items"]:
        row["history"][-24:] = [120] * 24
    metrics = client.post("/v1/evaluate", json=d).json()["metrics"]
    assert (
        "mae" not in metrics
        and "feature_tv" in metrics["alerts"]
        and "prediction_tv" in metrics["alerts"]
    )


def test_evidence():
    r = json.loads(Path("reports/service.json").read_text())
    assert r["plan"]["policy"] == "optimal-v1"
    assert r["fallback"]["predictions"][0]["pickups"] == 4
    assert r["evaluation"]["metrics"]["mae"] == pytest.approx(2.32284858)
