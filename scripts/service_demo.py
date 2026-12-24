"""Controlled service exercise, no marketplace records."""

import json
from pathlib import Path
from statistics import median
from time import perf_counter

from fastapi.testclient import TestClient

from grabsupply import api
from grabsupply.serving import Registry


def batch():
    return {
        "items": [
            {
                "zone": z,
                "target": "2024-12-25T09:00:00",
                "issued": "2024-12-25T08:00:00",
                "latest": "2024-12-25T07:00:00",
                "history": [n] * 671,
            }
            for z, n in zip((41, 74, 75, 166), (4, 20, 12, 3), strict=True)
        ]
    }


def supply():
    return dict(
        **batch(), active=[14, 1, 2, 5], eligible=[10, 1, 2, 5], consent=[8, 1, 1, 3]
    )


def audit():
    return dict(
        **batch(),
        as_of="2024-12-25T10:00:00",
        actual=[2, 18, 9, 3],
        zone_offers=[1, 8, 3, 4],
        group_offers=[2, 6, 4, 4],
        zone_eligible=[10] * 4,
        group_eligible=[10] * 4,
        roster=32,
        online=22,
        rides=18,
        km=6,
    )


def main():
    with TestClient(api.app) as c:

        def post(path, data):
            result = c.post("/v1/" + path, json=data)
            result.raise_for_status()
            return result.json()

        results = {
            "plan": post("plan", supply()),
            "evaluation": post("evaluate", audit()),
        }
        high = audit()
        for i in high["items"]:
            i["history"][-24:] = [120] * 24
        results["stress"] = post("evaluate", high)["metrics"]
        for name, data in [("forecast", batch()), ("plan", supply())]:
            times = []
            for _ in range(50):
                t = perf_counter()
                post(name, data)
                times.append((perf_counter() - t) * 1000)
            results[name + "_p50_p95_ms"] = [median(times), sorted(times)[47]]
        api.registry = Registry(Path("data/nonexistent-test-model"))
        results["fallback"] = post("forecast", batch())
        assert (
            results["plan"]["policy"] == "optimal-v1"
            and results["plan"]["predictions"][0]["model"] == "boost-v1"
        )
        Path("reports/service.json").write_text(json.dumps(results, indent=2))
        print(
            results["plan"],
            results["evaluation"]["metrics"],
            results["stress"],
            results["forecast_p50_p95_ms"],
            results["plan_p50_p95_ms"],
        )


if __name__ == "__main__":
    main()
