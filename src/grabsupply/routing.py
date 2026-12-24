"""Integer flow decisions and independent feasibility checks."""

from dataclasses import dataclass
from random import Random

from ortools.sat.python import cp_model

Z = range(4)
KM = ((0, 2, 4, 6), (2, 0, 2, 4), (4, 2, 0, 2), (6, 4, 2, 0))
POLICIES = ("stay", "random", "shortage", "optimal")


@dataclass(frozen=True)
class State:
    active: tuple
    willing: tuple
    demand: tuple
    minutes_per_km: int = 5
    budget: int = 600
    cap: int = 35

    def routes(self) -> list:
        return [
            (i, j)
            for i in Z
            for j in Z
            if 0 < KM[i][j] <= 4 and KM[i][j] * self.minutes_per_km <= 24
        ]

    def valid(self) -> bool:
        return (
            all(
                len(v) == 4 and all(type(n) is int and 0 <= n <= 100000 for n in v)
                for v in (self.active, self.willing, self.demand)
            )
            and all(self.willing[i] <= self.active[i] <= self.cap for i in Z)
            and self.budget >= 0
            and self.minutes_per_km > 0
        )


def check(s: State, flow: dict) -> tuple:
    if not s.valid():
        raise ValueError("invalid initial state")
    after = list(s.active)
    left = list(s.willing)
    distance = 0
    for (i, j), n in flow.items():
        if (i, j) not in s.routes() or type(n) is not int or n < 0:
            raise ValueError("route")
        left[i] -= n
        after[i] -= n
        after[j] += n
        distance += KM[i][j] * n
    if (
        min(left) < 0
        or max(after) > s.cap
        or sum(after) != sum(s.active)
        or 40 * distance > s.budget
    ):
        raise ValueError("infeasible plan")
    return tuple(after), distance


def optimize(s: State) -> tuple:
    model = cp_model.CpModel()
    x = {(i, j): model.new_int_var(0, s.willing[i], f"x{i}_{j}") for i, j in s.routes()}
    km = sum(KM[a][b] * v for (a, b), v in x.items())
    model.add(40 * km <= s.budget)
    served = []
    for i in Z:
        out = sum(v for (a, b), v in x.items() if a == i)
        incoming = sum(v for (a, b), v in x.items() if b == i)
        model.add(out <= s.willing[i])
        post = s.active[i] + incoming - out
        model.add(post <= s.cap)
        y = model.new_int_var(0, s.demand[i], f"service{i}")
        model.add(y <= post)
        served.append(y)
    model.maximize(145 * sum(served) - (13 + s.minutes_per_km) * km)
    solver = cp_model.CpSolver()
    solver.parameters.num_search_workers = 1
    solver.parameters.max_deterministic_time = 0.1
    if solver.solve(model) != cp_model.OPTIMAL:
        return {}, True
    return {k: solver.value(v) for k, v in x.items() if solver.value(v)}, False


def decide(policy: str, s: State, rng: Random) -> tuple:
    if policy not in POLICIES:
        raise ValueError(policy)
    if not s.valid():
        return {}, True
    if policy == "optimal":
        return optimize(s)
    flow = {}
    if policy == "stay":
        return flow, False
    while True:
        post, km = check(s, flow)
        options = [
            (i, j)
            for i, j in s.routes()
            if post[j] < s.cap
            and sum(n for (a, b), n in flow.items() if a == i) < s.willing[i]
            and 40 * (km + KM[i][j]) <= s.budget
        ]
        if policy == "shortage":
            options = [
                (i, j)
                for i, j in options
                if post[i] > s.demand[i] and post[j] < s.demand[j]
            ]
        if not options:
            return flow, False
        arc = (
            rng.choice(options)
            if policy == "random"
            else min(
                options, key=lambda a: (post[a[1]] - s.demand[a[1]], KM[a[0]][a[1]], a)
            )
        )
        flow[arc] = flow.get(arc, 0) + 1
