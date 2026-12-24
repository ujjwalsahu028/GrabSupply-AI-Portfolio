"""Fixed research intents over immutable local evidence."""

import json
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict

from .serving import ZONES, Registry, plan

PIN = "346aa69937ef31ce3536748dd691c600ad23064088a8b92da5f922ad6ad257d9"
FILE = Path("reports/research.json")
TOOLS = ("Forecast", "Shortage", "Routing", "Incentives", "Quality", "Sequential")
QUESTIONS = {
    "Executive recommendation": TOOLS,
    "Where are shortages?": TOOLS[:2],
    "Compare routing": TOOLS[:3],
    "Review incentive fairness": ("Incentives",),
    "Check quality and drift": ("Quality",),
    "Explain RL selection": ("Sequential",),
}


class Query(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    question: str = "Executive recommendation"
    slot: str = "2024-12-25T09:00:00"
    active: tuple[int, int, int, int] = (14, 1, 2, 5)
    consent: tuple[int, int, int, int] = (8, 1, 1, 3)
    budget: int = 600
    scenario: Literal["normal", "shock", "traffic", "biased", "scarce"] = "normal"
    capacity: Literal[35] = 35
    rate: Literal[5] = 5
    experimental: Literal[False] = False


def load():
    raw = FILE.read_bytes()
    if sha256(raw).hexdigest() != PIN:
        raise ValueError
    return json.loads(raw)


def invoke(tool, q, d, reg):
    def result(source, note, message, **values):
        return {
            "tool": tool,
            "experiment": source,
            "assumption": note,
            "finding": message,
            "values": values,
        }

    p = d["slots"][q.slot]
    if tool == "Forecast":
        trend = {k: v for k, v in d["slots"].items() if k[:10] == q.slot[:10]}
        return result(
            "P2/boost-v1",
            "New York time, separately issued hourly predictions.",
            "Recorded pickups exclude unmet requests.",
            pickups=p,
            trend=trend,
            issue=(datetime.fromisoformat(q.slot) - timedelta(hours=1)).isoformat(),
        )
    if tool == "Shortage":
        gaps = [round(v - a, 2) for v, a in zip(p, q.active, strict=True)]
        i = gaps.index(max(gaps))
        return result(
            "P7/synthetic-v1",
            "One service per active driver.",
            f"Review zone {ZONES[i]} first. Forecast exceeds capacity by {gaps[i]:.2f} pickups."
            if gaps[i] > 0
            else "No positive forecast gap.",
            gaps=gaps,
            active=q.active,
        )
    if tool == "Routing":
        policy, flow, post, km, reason = plan(reg, q, list(map(round, p)))
        if reason:
            raise ValueError
        table = d["reposition"]["scenarios"][q.scenario]
        a, b = table["optimal"], table["shortage"]
        return result(
            "P3/optimal-v1",
            "Interactive flow uses rounded forecasts and synthetic travel. Archived means use separate rosters and buffered forecasts.",
            f"Archived {q.scenario} solver minus shortage: {a['rides'] - b['rides']:+.1f} rides and {a['empty_km'] - b['empty_km']:+.1f} empty km.",
            after=post,
            cost=km * 0.4,
            flow={f"{ZONES[i]} to {ZONES[j]}": v for (i, j), v in flow.items()},
            policy=policy,
            comparison=table,
        )
    if tool == "Incentives":
        r = d["incentives"]
        table = {
            k: dict(zip(r["columns"], v, strict=True)) for k, v in r["normal"].items()
        }
        c = table["combined"]
        return result(
            "P4/normal-v1",
            "Synthetic response and 14 independent snapshots. CU is synthetic currency.",
            f"Combined versus moves alone added {c['rides'] - table['moves']['rides']:.1f} simulated rides for {c['spend']:.1f} CU. Review the {c['group_gap_pp']:.2f} point offer gap before a pilot.",
            comparison=table,
        )
    if tool == "Quality":
        r = d["service"]
        return result(
            "P6/boost-v1",
            "December historical MAE and separate controlled service fixtures.",
            "Investigate access and drift alerts in the stress fixture. Current marketplace conditions are unknown.",
            reference=r["evaluation"]["metrics"],
            stress=r["stress"],
            status=reg.meta["status"],
            mae={k: v["mae"] for k, v in d["forecast"]["test"].items()},
        )
    if tool == "Sequential":
        r = d["sequential"]
        return result(
            "P5/sequential-v1",
            "Seven-cycle synthetic shifts.",
            "Retain OR-Tools. Q-learning did not lead on reference reward.",
            reward={
                k: r["normal"][k][0]
                for k in ("stay", "random", "shortage", "optimal", "Q")
            },
        )
    raise ValueError


def answer(**kwargs):
    now = datetime.now(UTC)
    try:
        q = Query(**kwargs)
        if not 0 <= q.budget <= 600 or any(
            not 0 <= c <= a <= 35 for c, a in zip(q.consent, q.active, strict=True)
        ):
            raise ValueError
        d = load()
        reg = Registry()
        if reg.tree is None or q.slot not in d["slots"]:
            raise ValueError
        records = [invoke(k, q, d, reg) for k in QUESTIONS[q.question]]
        return {
            "status": "review",
            "mode": "deterministic",
            "version": "research/replay-v1",
            "sha256": PIN,
            "generated": now.isoformat(),
            "expires": (now + timedelta(minutes=15)).isoformat(),
            "request": q.model_dump(mode="json"),
            "records": records,
        }
    except (ValueError, OSError, KeyError, TypeError, IndexError, RuntimeError):
        return {
            "status": "abstain",
            "records": [],
            "reason": "Invalid inputs, unsupported question or unavailable evidence. Only December 25-31, 2024 NYC replay is supported.",
        }


def current(report):
    try:
        start = datetime.fromisoformat(report["generated"])
        if (
            not start <= datetime.now(UTC) < start + timedelta(minutes=15)
            or report["expires"] != (start + timedelta(minutes=15)).isoformat()
        ):
            return False
        params = report["request"].copy()
        for k in ("active", "consent"):
            params[k] = tuple(params[k])
        fresh = answer(**params)
        return fresh["status"] == "review" and all(
            report[k] == fresh[k]
            for k in ("request", "records", "version", "sha256", "mode", "status")
        )
    except (KeyError, TypeError, ValueError, AttributeError, OverflowError):
        return False
