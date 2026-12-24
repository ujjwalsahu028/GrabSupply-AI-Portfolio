"""Synthetic activation and constrained voluntary offers."""

import json
from pathlib import Path
from random import Random
from time import perf_counter

import numpy as np
from ortools.sat.python import cp_model
from sklearn.cluster import KMeans
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import adjusted_rand_score, log_loss, roc_auc_score
from threadpoolctl import threadpool_limits

from .reposition import State, Z, check, decide, observe, replay, target


def profiles(seed, n):
    r = np.random.default_rng(seed)
    a = r.uniform(0.15, 0.85, n)
    return np.column_stack([r.binomial(30, a) / 30, r.random(n), r.random(n)])


def base(x):
    return 1 / (1 + np.exp(2 - 3 * x[:, 0] - 0.6 * x[:, 1]))


def response(p, s, b):
    return p + (1 - p) * s * (1 - np.exp(-b))


def calibration(y, p):
    return sum(
        abs((y - p)[np.minimum((p * 10).astype(int), 9) == j].sum()) for j in range(10)
    ) / len(y)


def train():
    x = profiles(11, 6000)
    v = profiles(12, 3000)
    rng = np.random.default_rng(33)
    y = rng.random(len(x)) < base(x)
    t = rng.random(len(v)) < base(v)
    scores = {}
    models = {}
    for name, m in [
        ("constant", None),
        ("logistic", LogisticRegression()),
        ("boost", HistGradientBoostingClassifier(max_iter=50, random_state=1)),
    ]:
        p = m.fit(x, y).predict_proba(v)[:, 1] if m else np.full(len(v), y.mean())
        scores[name] = [
            float(log_loss(t, p)),
            float(np.mean((t - p) ** 2)),
            float(calibration(t, p)),
            float(roc_auc_score(t, p)),
        ]
        models[name] = m
    labels = []
    for data in (x, profiles(14, 6000)):
        labels.append(KMeans(2, n_init=10, random_state=42).fit(data).predict(v))
    groups = v[:, 0] >= 0.5
    segment = {}
    for name, g in [("rule", groups.astype(int)), ("cluster", labels[0])]:
        segment[name] = [v[g == i].mean(0).tolist() for i in range(2)]
    segment["stability_ari"] = adjusted_rand_score(*labels)
    segment["agreement"] = adjusted_rand_score(groups, labels[0])
    best = min(scores, key=lambda k: scores[k][0])
    return models[best], {"scores": scores, "selected": best, "segment": segment}


def legal(b, e, z, g, B):
    return bool(
        np.isin(b, [0, 1, 2]).all()
        and b.sum() <= B
        and not b[~e].any()
        and all(b[z == j].sum() <= B // 2 for j in Z)
        and all(b[g == j].sum() <= int(0.75 * B) for j in (0, 1))
    )


def allocate(policy, p, x, e, z, d, B, r):
    b = np.zeros(len(z), int)
    g = x[:, 0] >= 0.5
    if B < 2 or not np.isfinite(p).all() or policy == "none":
        return b
    gap = np.maximum(0, d - np.bincount(z, p, minlength=4))
    ids = np.flatnonzero(e)
    if policy == "model":
        m = cp_model.CpModel()
        a = {(i, k): m.new_bool_var(f"a{i}_{k}") for i in ids for k in (1, 2)}
        cost = sum(k * u for (i, k), u in a.items())
        m.add(cost <= B)
        for i in ids:
            m.add(a[i, 1] + a[i, 2] <= 1)
        for j in (0, 1):
            m.add(sum(k * u for (i, k), u in a.items() if g[i] == j) <= int(0.75 * B))
        gain = []
        for j in Z:
            m.add(sum(k * u for (i, k), u in a.items() if z[i] == j) <= B // 2)
            y = m.new_int_var(0, round(1000 * gap[j]), f"g{j}")
            m.add(
                y
                <= sum(
                    round(1000 * (response(p[i], x[i, 2], k) - p[i])) * u
                    for (i, k), u in a.items()
                    if z[i] == j
                )
            )
            gain.append(y)
        m.maximize(sum(gain) - 10 * cost)
        solver = cp_model.CpSolver()
        solver.parameters.num_search_workers = 1
        if solver.solve(m) != cp_model.OPTIMAL:
            return b
        for (i, k), u in a.items():
            b[i] += k * solver.value(u)
    else:
        order = r.permutation(ids)
        if policy == "shortage":
            order = sorted(order, key=lambda i: -gap[z[i]])
        for i in order:
            b[i] = r.integers(1, 3) if policy == "random" else 1
            if not legal(b, e, z, g, B):
                b[i] = 0
    return b if legal(b, e, z, g, B) else np.zeros_like(b)


def run(rows, model, scenario, seed, policy, move):
    r = np.random.default_rng(seed)
    choice = np.random.default_rng(seed + 500)
    B = 6 if scenario == "budget" else 12
    totals = np.zeros(7)
    groups = np.zeros(6)
    eligible = np.zeros(6)
    elapsed = 0
    for f, actual in rows:
        x = profiles(int(r.integers(1000000)), 32)
        z = np.arange(32) % 4
        p = model.predict_proba(x)[:, 1]
        d = np.array(target(f, f.issued))
        if scenario == "bias":
            d = d * np.array([2, 0.5, 0.5, 2])
        e = (r.random(32) < 0.85) & (r.random(32) < 0.8)
        start = perf_counter()
        b = allocate(policy, p, x, e, z, d, B, choice)
        elapsed += perf_counter() - start
        g = x[:, 0] >= 0.5
        if not legal(b, e, z, g, B):
            raise ValueError("offer constraint")
        for j, mask in enumerate([g, ~g] + [z == i for i in Z]):
            groups[j] += np.sum((b > 0) & mask)
            eligible[j] += np.sum(e & mask)
        s = 0.5 if scenario == "homogeneous" else x[:, 2]
        prob = response(
            base(x) * (0.6 if scenario == "scarce" else 1),
            s * (0.4 if scenario == "weak" else 1),
            b,
        )
        active = r.random(32) < prob
        willing = active & (r.random(32) < x[:, 1])
        count = lambda mask, z=z: tuple(int(sum(mask & (z == i))) for i in Z)
        state = State(count(active), count(willing), tuple(map(int, d)))
        flow, failed = decide("optimal" if move else "stay", state, Random(seed))
        if failed:
            raise ValueError("routing")
        post, km = check(state, flow)
        need = np.array(actual) + np.array([0, 0, 10 if scenario == "shock" else 0, 0])
        totals += [
            active.sum(),
            np.minimum(need, post).sum(),
            need.sum(),
            b[active].sum(),
            km,
            (b > 0).sum(),
            ((b > 0) & active).sum(),
        ]
    a, h, q, c, k, o, t = totals
    rates = groups / np.maximum(1, eligible)
    return np.array(
        [
            a,
            h,
            100 * a / (32 * len(rows)),
            observe(a, h, q, k)["fulfillment_pct"],
            c,
            (10 * h + c - 0.4 * k) / (2 * a),
            100 * t / max(o, 1),
            100 * np.ptp(rates[:2]),
            100 * np.ptp(rates[2:]),
            elapsed * 1000 / len(rows),
            k,
        ]
    )


def experiment():
    model, report = train()
    rows = [a for a in replay() if a[0].target.hour in (9, 17)]
    for scenario in (
        "normal",
        "weak",
        "budget",
        "scarce",
        "shock",
        "bias",
        "homogeneous",
    ):
        case = {}
        for name in (
            "none",
            "uniform",
            "random",
            "shortage",
            "model",
            "moves",
            "combined",
        ):
            data = np.array(
                [
                    run(
                        rows,
                        model,
                        scenario,
                        i,
                        {"moves": "none", "combined": "model"}.get(name, name),
                        name in ("moves", "combined"),
                    )
                    for i in range(401, 411)
                ]
            )
            if name == "none":
                ref = data
            diff = data - ref
            means = data.mean(0)
            gain = diff[:, 1].mean()
            ci = np.random.default_rng(2).choice(diff[:, 1], (5000, 10)).mean(1)
            case[name] = [
                round(float(u), 4)
                for u in [
                    *means,
                    diff[:, 0].mean(),
                    gain,
                    *np.percentile(ci, [2.5, 97.5]),
                ]
            ] + [round(means[4] / gain, 3) if gain > 0 else None]
        report[scenario] = case
    report["columns"] = [
        "active",
        "rides",
        "activation_pct",
        "fulfillment_pct",
        "spend",
        "net_hour",
        "participation_pct",
        "group_gap_pp",
        "zone_gap_pp",
        "ms",
        "km",
        "added_active",
        "added_rides",
        "low",
        "high",
        "cu_per_ride",
    ]
    Path("reports/incentives.json").write_text(json.dumps(report, indent=2))
    print(report["scores"], report["segment"], report["normal"])
    for key in ("weak", "budget", "scarce", "shock", "bias", "homogeneous"):
        print(key, report[key]["model"][12])


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        experiment()
