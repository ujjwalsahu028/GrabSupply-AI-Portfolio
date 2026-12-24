"""Sequential, fully synthetic driver transitions over a fixed demand tape."""

import json
from pathlib import Path
from random import Random
from time import perf_counter

import gymnasium as gym
import numpy as np

from .outlook import replay
from .routing import KM, State, check, decide

ACTIONS = ("stay", "shortage", "optimal", "random")
STRESS = ("normal", "shock", "bias", "scarce", "traffic", "weak")


class Fleet(gym.Env):
    metadata = {"render_modes": []}  # noqa: RUF012

    def __init__(self, tape=None, length=7, scenario="normal"):
        if (
            length < 1
            or scenario not in STRESS
            or (tape is not None and len(tape) < length)
        ):
            raise ValueError("configuration")
        self.tape = tape
        self.length = length
        self.scenario = scenario
        self.action_space = gym.spaces.Discrete(4)
        self.observation_space = gym.spaces.Box(0, 10000, (14,), dtype=np.float32)

    def reset(self, *, seed=None, options=None):
        super().reset(seed=seed)
        rng = self.np_random
        self.i = 0
        self.zone = np.arange(32) % 4
        self.online = np.zeros(32, bool)
        self.trips = np.zeros(32, int)
        self.cash = np.zeros(32)
        self.draw = rng.random((self.length, 7, 32))
        self.moves = Random(int(rng.integers(2**31)))
        if self.tape is None:
            d = rng.integers(1, 17, (self.length, 4))
            self.day = list(zip(d, rng.poisson(d), strict=True))
        else:
            self.day = self.tape
        return self.prepare(), {}

    def prepare(self):
        f = np.array(self.day[self.i][0])
        if self.scenario == "bias":
            f = f * [2, 0.5, 0.5, 2]
        d = np.maximum(0, np.rint(f)).astype(int)
        a, b, c, _, _, _, _ = self.draw[self.i]
        eligible = ~self.online
        score = (
            d[self.zone] - np.bincount(self.zone[self.online], minlength=4)[self.zone]
        )
        ids = np.flatnonzero(eligible & (score > 0))
        offers = np.zeros(32, bool)
        offers[ids[np.argsort(-score[ids] + b[ids])[:6]]] = True
        self.access = np.array(
            [
                [offers[self.zone == j].sum(), eligible[self.zone == j].sum()]
                for j in range(4)
            ]
        )
        p = np.where(self.online, 0.85, 0.45) + offers * (
            0.03 if self.scenario == "weak" else 0.25
        )
        self.online = a < p * (0.65 if self.scenario == "scarce" else 1)
        self.bonus = offers & self.online
        self.cash += self.bonus
        self.ready = self.online & (c < 0.65)
        rate = 5 if self.scenario != "traffic" else int(4 + 6 * b[0])
        counts = [
            tuple(int(np.sum(mask & (self.zone == j))) for j in range(4))
            for mask in (self.online, self.ready)
        ]
        self.state = State(
            *counts, tuple(map(int, d)), rate, cap=max(14, max(counts[0]))
        )
        return np.array(
            [*counts[0], *counts[1], *d, rate, self.length - self.i], np.float32
        )

    def step(self, action):
        if self.i >= self.length or not self.action_space.contains(action):
            raise ValueError("invalid step")
        flow, failed = decide(ACTIONS[action], self.state, self.moves)
        post, km = check(self.state, flow)
        _, _, _, priority, dest, delay, queue = self.draw[self.i]
        original = self.zone.copy()
        available = self.ready.copy()
        late = np.zeros(32, bool)
        for (i, j), n in flow.items():
            ids = np.flatnonzero((original == i) & available)
            take = ids[np.argsort(priority[ids])[:n]]
            available[take] = False
            self.zone[take] = j
            self.cash[take] -= 0.4 * KM[i][j]
            late[take] = (
                KM[i][j] * self.state.minutes_per_km
                + delay[take] * (60 if self.scenario == "traffic" else 8)
                > 60
            )
        if tuple(np.bincount(self.zone[self.online], minlength=4)) != post:
            raise ValueError("conservation")
        need = np.array(self.day[self.i][1], int).copy()
        if self.scenario == "shock":
            need[2] += 10
        served = np.zeros(32, bool)
        for j, n in enumerate(need):
            ids = np.flatnonzero(self.online & ~late & (self.zone == j))
            served[ids[np.argsort(queue[ids])[:n]]] = True
        self.zone[served] = (4 * dest[served]).astype(int)
        self.cash += 10 * served
        self.trips += served
        h, q, a, c = map(
            int, (served.sum(), need.sum(), self.online.sum(), self.bonus.sum())
        )
        wait = 5 * h + 20 * (q - h)
        net = 10 * h + c - 0.4 * km
        terms = np.array([h, -0.02 * wait, 0.2 * h, 0.02 * net, -0.25 * km, -0.5 * c])
        info = {
            "metrics": np.array([h, q, a, c, wait, net, km, failed, late.sum()]),
            "access": self.access,
            "terms": terms,
        }
        self.i += 1
        done = self.i == self.length
        return (
            (np.zeros(14, np.float32) if done else self.prepare()),
            float(terms.sum()),
            done,
            False,
            info,
        )


def bucket(o):
    diff = o[:4] - o[8:12]
    return int(diff.sum() > 0) + 2 * int(diff.max() > 1) + 4 * int(o[-1] <= 2)


def episode(env, seed, policy, q=None, rng=None, eps=0):
    o, _ = env.reset(seed=seed)
    total = np.zeros(9)
    access = np.zeros((4, 2))
    reward = 0
    start = perf_counter()
    for _ in range(env.length):
        s = bucket(o)
        action = policy if q is None else int(q[s].argmax())
        if rng is not None and rng.random() < eps:
            action = int(rng.integers(3))
        o, r, done, _, info = env.step(action)
        if rng is not None:
            q[s, action] += 0.12 * (
                r + (0.95 * q[bucket(o)].max() if not done else 0) - q[s, action]
            )
        reward += r
        total += info["metrics"]
        access += info["access"]
    ms = 1000 * (perf_counter() - start) / env.length
    h, n, a, c, w, net, k, failed, late = total
    return np.array(
        [
            reward,
            100 * h / max(n, 1),
            w / max(n, 1),
            net / max(2 * a, 1),
            k,
            c,
            100 * a / (32 * env.length),
            100 * np.ptp(access[:, 0] / np.maximum(1, access[:, 1])),
            ms,
            failed,
            late,
            100 * h / max(a, 1),
            reward - 0.25 * k,
        ]
    )


def train(seed):
    start = perf_counter()
    q = np.zeros((8, 3))
    rng = np.random.default_rng(seed)
    curve = []
    best = -np.inf
    for i in range(150):
        episode(Fleet(), seed * 1000 + i, None, q, rng, max(0.1, 1 - i / 120))
        if (i + 1) % 30 == 0:
            score = np.mean(
                [
                    episode(Fleet(scenario=s), j, None, q)[0]
                    for s in ("normal", "scarce")
                    for j in range(801, 811)
                ]
            )
            curve.append(float(score))
            if score > best:
                best = score
                saved = q.copy()
    return {
        "seed": seed,
        "seconds": perf_counter() - start,
        "curve": curve,
        "table": saved.tolist(),
    }


def main():
    models = [train(seed) for seed in (31, 32, 33)]
    out = {
        "models": models,
        "columns": [
            "reward",
            "fulfillment",
            "wait",
            "net_hour",
            "km",
            "spend",
            "active_pct",
            "gap_pp",
            "ms",
            "fallbacks",
            "late",
            "utilization",
            "double_distance_reward",
        ],
    }
    Path("reports/q_tables.json").write_text(json.dumps(models, indent=2))
    rows = replay()
    days = [[(f.estimate, y) for f, y in rows[i : i + 7]] for i in range(0, 49, 7)]
    for scenario in STRESS:

        def measure(action, q=None, scenario=scenario):
            return np.array(
                [
                    episode(Fleet(day, scenario=scenario), 9000 + 10 * j + k, action, q)
                    for j, day in enumerate(days)
                    for k in range(3)
                ]
            )

        runs = {name: measure(i) for i, name in enumerate(ACTIONS)}
        rl = np.array([measure(None, np.array(m["table"])) for m in models])
        runs["Q"] = rl.mean(0)
        out[scenario] = {p: np.round(v.mean(0), 5).tolist() for p, v in runs.items()}
        diff = (runs["Q"][:, 0] - runs["shortage"][:, 0]).reshape(7, 3).mean(1)
        draws = np.random.default_rng(42).choice(diff, (5000, 7)).mean(1)
        out[scenario]["ci"] = np.percentile(draws, [2.5, 97.5]).tolist()
        out[scenario]["seed_rewards"] = rl[:, :, 0].mean(1).tolist()
        print(
            scenario,
            out[scenario]
            if scenario == "normal"
            else [round(v[:, 0].mean(), 2) for v in runs.values()],
            flush=True,
        )
    Path("reports/sequential.json").write_text(
        json.dumps(out, indent=2, allow_nan=False)
    )


if __name__ == "__main__":
    main()
