"""Bounded inference on numerical trees, no object deserialization."""

import json
import math
import os
from hashlib import sha256
from pathlib import Path
from random import Random

import numpy as np

from .routing import State, check, decide

ROOT = Path("registry/v1")
ZONES = (41, 74, 75, 166)
LAGS = (24, 168, 336, 504, 672, 2, 3, 4, 25, 169)
SCHEMA = (
    [f"lag_{i}" for i in LAGS]
    + [
        "hour",
        "weekday",
        "month",
        "weekend",
        "sin_hour",
        "cos_hour",
        "mean6",
        "std6",
        "mean24",
        "std24",
        "mean168",
        "std168",
    ]
    + [f"zone_{z}" for z in ZONES]
)


def vector(t, z, h):
    a = t.hour * math.pi / 12
    x = [h[672 - i] for i in LAGS] + [
        t.hour,
        t.weekday(),
        t.month,
        int(t.weekday() >= 5),
        float(np.sin(a)),
        float(np.cos(a)),
    ]
    for w in (6, 24, 168):
        v = h[-w:]
        m = sum(v) / w
        x.extend([m, float(np.std(v))])
    return x + [int(z == i) for i in ZONES]


def infer(tree, x):
    out = tree["bias"]
    for nodes in tree["trees"]:
        i = 0
        for _ in range(len(nodes)):
            value, j, t, l, r = nodes[i]
            if not l:
                out += value
                break
            i = l if x[j] <= t else r
        else:
            raise ValueError("cycle")
    return math.exp(out)


class Registry:
    def __init__(self, root=ROOT):
        self.tree = self.q = None
        self.reason = "missing"
        self.meta = {}
        try:
            raw = (root / "metadata.json").read_bytes()
            self.reason = "integrity"
            if (
                sha256(raw).hexdigest()
                != "c880f5ade46341cc18f3ba898178c53548e7838740dd93e3345835b91929765d"
            ):
                raise ValueError
            meta = json.loads(raw)
            if meta["schema"] != SCHEMA or meta["version"] != "boost-v1":
                raise ValueError
            self.meta = meta
            self.reason = "integrity"

            def load(name):
                data = (root / name).read_bytes()
                if sha256(data).hexdigest() != meta["checksums"][name]:
                    raise ValueError
                return json.loads(data)

            self.tree = load("trees.json")
            self.reason = None
            self.q = load("q.json")
        except (ValueError, OSError, KeyError, TypeError):
            pass

    def predict(self, x):
        fallback = sum(x[1:5]) / 4
        if self.tree is None:
            return fallback, self.reason
        try:
            p = infer(self.tree, x)
            if math.isfinite(p):
                return p, None
        except (ArithmeticError, KeyError, IndexError, TypeError, ValueError):
            pass
        return fallback, "inference"


def plan(reg, req, demand):
    state = State(
        tuple(req.active),
        tuple(req.consent),
        tuple(demand),
        req.rate,
        req.budget,
        req.capacity,
    )
    policy = "optimal"
    if req.experimental:
        if os.getenv("ALLOW_Q") != "1" or reg.q is None:
            raise ValueError
        delta = [a - b for a, b in zip(req.active, demand, strict=True)]
        row = reg.q[
            int(sum(delta) > 0) + 2 * int(max(delta) > 1) + 4 * int(req.remaining <= 2)
        ]
        policy = ("stay", "shortage", "optimal")[row.index(max(row))]
    try:
        flow, failed = decide(policy, state, Random(0))
        post, km = check(state, flow)
    except (RuntimeError, ValueError, ArithmeticError):
        return "stay", {}, state.active, 0, "constraint"
    return (
        ("stay" if failed else policy),
        flow,
        post,
        km,
        ("solver" if failed else None),
    )
