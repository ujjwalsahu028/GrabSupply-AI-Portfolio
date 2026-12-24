"""As-of forecast contract for the December decision replay."""

import json
from dataclasses import dataclass
from datetime import datetime, timedelta
from hashlib import sha256
from math import isfinite
from pathlib import Path

VERSION = "boost-v1-oct2024"
WEEK = "mean4-v1"
HOUR = timedelta(hours=1)


def valid(values: tuple) -> bool:
    return len(values) == 4 and all(isfinite(v) and v >= 0 for v in values)


@dataclass(frozen=True)
class Outlook:
    issued: datetime
    target: datetime
    latest: datetime
    estimate: tuple
    radius: tuple
    model: str

    def verify(self, now: datetime) -> None:
        if (
            self.issued != now
            or self.target != now + HOUR
            or self.latest != now - HOUR
            or now.minute
            or now.second
            or now.microsecond
            or self.target.year != 2024
            or self.target.month != 12
            or self.model not in (VERSION, WEEK)
            or not valid(self.estimate)
            or not valid(self.radius)
        ):
            raise ValueError("stale or invalid forecast")


def issue(
    now: datetime, latest: datetime, boost: tuple | None, backup: tuple, radius: tuple
) -> Outlook:
    ok = boost is not None and valid(boost)
    f = Outlook(
        now,
        now + HOUR,
        latest,
        boost if ok else backup,
        radius,
        VERSION if ok else WEEK,
    )
    f.verify(now)
    return f


def replay() -> list:
    import numpy as np
    from threadpoolctl import threadpool_limits

    from .forecast import CLOCK, features, fit, masks
    from .history import MANIFEST, ZONES, prepare

    report = json.loads(Path("reports/forecast.json").read_text())
    _, groups = prepare()
    if (
        report["selected"] != "boost"
        or report["manifest"] != sha256(MANIFEST.read_bytes()).hexdigest()
    ):
        raise ValueError("unverified model or input snapshot")
    counts = np.array([[groups.get((z, str(t)), 0) for z in ZONES] for t in CLOCK])
    x, y, h, _ = features(counts)
    train, _ = masks(h, 11)
    _, test = masks(h, 12)
    with threadpool_limits(limits=1):
        tree = fit(x[train], y[train])[0]
        boosted = tree.predict(x[test])
    backup = x[test, 1:5].mean(1)
    for key, p in [("boost", boosted), ("four_week", backup)]:
        if not np.isclose(
            np.abs(y[test] - p).mean(), report["test"][key]["mae"], rtol=1e-6
        ):
            raise ValueError("Phase 2 replication failed")
    radius = tuple(report["interval"]["radius"][str(z)] for z in ZONES)
    rows = []
    for k in range(0, len(backup), 4):
        t = CLOCK[h[test][k]]
        if t.day >= 25 and t.hour in range(7, 20, 2):
            f = issue(
                t - HOUR,
                t - 2 * HOUR,
                tuple(boosted[k : k + 4]),
                tuple(backup[k : k + 4]),
                radius,
            )
            rows.append((f, tuple(map(int, counts[h[test][k]]))))
    return rows
