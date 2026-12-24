"""Paired, synthetic two-hour planning cycles. No dispatch interface."""

import json
from dataclasses import replace
from datetime import timedelta
from pathlib import Path
from random import Random
from time import perf_counter_ns

import numpy as np

from .outlook import VERSION, Outlook, replay
from .routing import POLICIES, State, Z, check, decide

SCENARIOS = ("normal", "shock", "scarce", "traffic", "biased")
SEEDS = tuple(range(301, 311))


def observe(active: int, served: int, requests: int, km: int) -> dict:
    if not 0 <= served <= min(active, requests) or km < 0:
        raise ValueError("invalid totals")
    return {
        "fulfillment_pct": 100 * served / requests if requests else None,
        "wait_min": (5 * served + 20 * (requests - served)) / requests
        if requests
        else None,
        "empty_km": km,
        "utilization_pct": 100 * served / active if active else None,
        "net_per_hour": (10 * served - 0.4 * km) / (2 * active) if active else None,
        "cost": 0.4 * km,
        "rides": served,
        "requests": requests,
    }


def target(f: Outlook, now) -> tuple:
    f.verify(now)
    return tuple(round(p + 0.2 * r) for p, r in zip(f.estimate, f.radius, strict=True))


def episode(rows: list, seed: int, scenario: str, policy: str) -> dict:
    if scenario not in SCENARIOS:
        raise ValueError(scenario)
    weather = Random(seed + 10000)
    supply = Random(seed)
    actions = Random(seed + 20000)
    total = served = km = requests = failures = moves = 0
    latency = []
    previous = None
    for f, actual in rows:
        now = f.target - timedelta(hours=1)
        if previous is None or previous.date() != now.date():
            zone = [i % 4 for i in range(32)]
            online = [False] * 32
        elif now - previous != timedelta(hours=2):
            raise ValueError("nonsequential cycle")
        previous = now
        if scenario == "biased":
            f = replace(
                f,
                estimate=tuple(
                    p * factor
                    for p, factor in zip(f.estimate, (2, 0.5, 0.5, 2), strict=True)
                ),
            )
        demand = target(f, now)
        rate = weather.choice([4, 6, 8, 10]) if scenario == "traffic" else 5
        willing = [[] for _ in Z]
        counts = [0] * 4
        for d, i in enumerate(zone):
            threshold = (
                (0.7 if online[d] else 0.35)
                if scenario == "scarce"
                else (0.9 if online[d] else 0.75)
            )
            online[d] = supply.random() < threshold
            eligible = supply.random() < 0.85
            consent = supply.random() < 0.7
            if online[d]:
                counts[i] += 1
                if eligible and consent:
                    willing[i].append(d)
        state = State(
            tuple(counts),
            tuple(map(len, willing)),
            demand,
            rate,
            cap=max(15, max(counts)),
        )
        start = perf_counter_ns()
        flow, failed = decide(policy, state, actions)
        latency.append((perf_counter_ns() - start) / 1e6)
        post, distance = check(state, flow)
        failures += int(failed)
        for (i, j), n in flow.items():
            for _ in range(n):
                zone[willing[i].pop()] = j
                moves += 1
        if (
            tuple(
                sum(on and loc == i for loc, on in zip(zone, online, strict=True))
                for i in Z
            )
            != post
        ):
            raise ValueError("identity mismatch")
        need = list(actual)
        if scenario == "shock":
            need[2] += 10
        total += sum(counts)
        requests += sum(need)
        served += sum(min(a, b) for a, b in zip(post, need, strict=True))
        km += distance
    return {
        **observe(total, served, requests, km),
        "moves": moves,
        "fallbacks": failures,
        "latency": latency,
    }


def evaluate(rows: list, seeds: tuple = SEEDS) -> dict:
    output = {}
    timings = {p: [] for p in POLICIES}
    for scenario in SCENARIOS:
        results = {}
        paired = {}
        for p in POLICIES:
            runs = [episode(rows, s, scenario, p) for s in seeds]
            for run in runs:
                timings[p].extend(run.pop("latency"))
            paired[p] = np.array([r["fulfillment_pct"] for r in runs])
            results[p] = {k: float(np.mean([r[k] for r in runs])) for k in runs[0]}
        rng = np.random.default_rng(42)
        indices = rng.integers(len(seeds), size=(5000, len(seeds)))
        for p in POLICIES:
            gains = (paired["optimal"] - paired[p])[indices].mean(1)
            results[p]["optimizer_gain_pp_95"] = np.quantile(
                gains, [0.025, 0.975]
            ).tolist()
        output[scenario] = results
    return {
        "version": VERSION,
        "cycles": len(rows),
        "seeds": seeds,
        "scenarios": output,
        "checks": sum(map(len, timings.values())),
        "violations": 0,
        "policy_ms_p50_p95": {
            p: np.percentile(t, [50, 95]).tolist() for p, t in timings.items()
        },
    }


if __name__ == "__main__":
    report = evaluate(replay())
    Path("reports/reposition.json").write_text(
        json.dumps(report, indent=2, allow_nan=False)
    )
    print(report["checks"], report["policy_ms_p50_p95"])
