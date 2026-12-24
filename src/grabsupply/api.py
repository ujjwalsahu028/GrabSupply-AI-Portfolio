"""Loopback-only decision support."""

import asyncio
import json
import logging
import time
import uuid
from collections import Counter
from datetime import datetime, timedelta
from typing import Annotated, Literal

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, model_validator
from starlette.exceptions import HTTPException

from .monitor import evaluate
from .serving import ZONES, Registry, plan, vector

Count = Annotated[int, Field(strict=True, ge=0, le=10000)]
Four = Annotated[list[Count], Field(min_length=4, max_length=4)]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Series(Input):
    zone: Literal[41, 74, 75, 166]
    target: datetime
    issued: datetime
    latest: datetime
    history: Annotated[list[Count], Field(min_length=671, max_length=671)]

    @model_validator(mode="after")
    def timing(self):
        t = self.target
        if (
            (t.year, t.month, t.minute, t.second, t.microsecond, t.tzinfo)
            != (2024, 12, 0, 0, 0, None)
            or self.issued != t - timedelta(hours=1)
            or self.latest != t - timedelta(hours=2)
        ):
            raise ValueError
        return self


class Batch(Input):
    items: Annotated[list[Series], Field(min_length=1, max_length=8)]


class Supply(Batch):
    active: Four
    eligible: Four
    consent: Four
    capacity: Count = 35
    rate: Annotated[int, Field(strict=True, ge=1, le=60)] = 5
    budget: Annotated[int, Field(strict=True, ge=0, le=600)] = 600
    experimental: Annotated[bool, Field(strict=True)] = False
    remaining: Annotated[int, Field(strict=True, ge=1, le=7)] = 7

    @model_validator(mode="after")
    def valid(self):
        if (
            tuple(x.zone for x in self.items) != ZONES
            or len({x.target for x in self.items}) != 1
            or not all(
                c <= e <= a <= self.capacity <= 100
                for a, e, c in zip(
                    self.active, self.eligible, self.consent, strict=True
                )
            )
        ):
            raise ValueError
        return self


class Audit(Batch):
    as_of: datetime
    actual: list[Count] | None = None
    zone_offers: Four
    zone_eligible: Four
    group_offers: Four
    group_eligible: Four
    online: Annotated[int, Field(strict=True, ge=1, le=100)]
    roster: Annotated[int, Field(strict=True, ge=1, le=100)]
    rides: Count
    km: Annotated[int, Field(strict=True, ge=0, le=15)]

    @model_validator(mode="after")
    def valid(self):
        if self.as_of.tzinfo or not self.rides <= self.online <= self.roster:
            raise ValueError
        if self.actual is not None and (
            len(self.actual) != len(self.items)
            or any(self.as_of < i.target + timedelta(hours=1) for i in self.items)
        ):
            raise ValueError
        for o, e in [
            (self.zone_offers, self.zone_eligible),
            (self.group_offers, self.group_eligible),
        ]:
            if any(a > b or not b for a, b in zip(o, e, strict=True)):
                raise ValueError
        return self


class Status(BaseModel):
    status: str
    version: str = "local-v1"


class Point(BaseModel):
    zone: int
    target: datetime
    pickups: float
    model: str
    fallback: str | None


class Forecast(BaseModel):
    predictions: list[Point]
    target_type: str = "Observed pickup proxy only. Latent demand unknown."


class Decision(Forecast):
    synthetic: bool = True
    policy: str
    fallback: str | None
    moves: dict[str, int]
    post: list[int]
    cost_cu: float
    constraints_valid: bool = True
    solver_ms: float


class Result(Forecast):
    metrics: dict


class Error(BaseModel):
    error: str
    request_id: str


app = FastAPI(docs_url=None, redoc_url=None, responses={422: {"model": Error}})
registry = Registry()
stats = Counter()
log = logging.getLogger("grabsupply.audit")


def reject(req, status):
    return JSONResponse(
        Error(
            error={
                422: "invalid_input",
                413: "too_large",
                504: "timeout",
                503: "unavailable",
            }.get(status, "request_failed"),
            request_id=req.state.id,
        ).model_dump(),
        status_code=status,
    )


@app.exception_handler(RequestValidationError)
async def invalid(req: Request, exc: Exception):
    return reject(req, 422)


@app.exception_handler(HTTPException)
async def http(req: Request, exc: HTTPException):
    return reject(req, exc.status_code)


@app.middleware("http")
async def audit(req: Request, call_next):
    start = time.perf_counter()
    req.state.id = uuid.uuid4().hex

    async def dispatch():
        size = 0
        async for chunk in req.stream():
            size += len(chunk)
            if size > 65536:
                return reject(req, 413)
            # buffer bounded bytes for the downstream request
            parts.append(chunk)
        req._body = b"".join(parts)
        return await call_next(req)

    parts = []
    try:
        response = await asyncio.wait_for(dispatch(), 10)
    except TimeoutError:
        response = reject(req, 504)
    except Exception:  # noqa: BLE001
        response = reject(req, 500)
    response.headers["X-Request-ID"] = req.state.id
    status = response.status_code
    stats["requests"] += 1
    stats["invalid"] += int(status == 422)
    ms = round((time.perf_counter() - start) * 1000, 3)
    stats["latency_ms_total"] += ms
    log.info(
        json.dumps(
            {
                "id": req.state.id,
                "status": status,
                "ms": ms,
                "operation": getattr(req.scope.get("route"), "name", "unknown"),
                "version": "local-v1",
            }
        )
    )
    return response


@app.get("/health")
def health() -> Status:
    return Status(status="ok")


@app.get("/ready")
def ready() -> Status:
    return Status(status="ready" if registry.tree else "degraded-seasonal")


class Catalog(BaseModel):
    registry: dict
    counters: dict
    fallback_reason: str | None


@app.get("/v1/models")
def models() -> Catalog:
    return {
        "registry": registry.meta,
        "counters": dict(stats),
        "fallback_reason": registry.reason,
    }


@app.post("/v1/forecast")
def forecast(data: Batch) -> Forecast:
    points = []
    for item in data.items:
        p, reason = registry.predict(vector(item.target, item.zone, item.history))
        stats["predictions"] += 1
        stats["fallbacks"] += int(reason is not None)
        points.append(
            Point(
                zone=item.zone,
                target=item.target,
                pickups=p,
                model="mean4-v1" if reason else "boost-v1",
                fallback=reason,
            )
        )
    return Forecast(predictions=points)


@app.post("/v1/plan")
def planning(data: Supply) -> Decision:
    f = forecast(data)
    start = time.perf_counter()
    try:
        policy, moves, post, km, reason = plan(
            registry, data, [round(i.pickups) for i in f.predictions]
        )
    except ValueError:
        raise HTTPException(422) from None
    ms = 1000 * (time.perf_counter() - start)
    stats["solver_ms_total"] += ms
    stats["solver_failures"] += int(reason == "solver")
    stats["constraint_violations"] += int(reason == "constraint")
    return Decision(
        predictions=f.predictions,
        policy=("q31-v1/" if data.experimental else "") + policy + "-v1",
        fallback=reason,
        moves={f"{ZONES[i]}>{ZONES[j]}": n for (i, j), n in moves.items()},
        post=list(post),
        cost_cu=0.4 * km,
        solver_ms=ms,
    )


@app.post("/v1/evaluate")
def evaluation(data: Audit) -> Result:
    f = forecast(data)
    return Result(
        predictions=f.predictions,
        metrics=evaluate(data, [p.pickups for p in f.predictions]),
    )
