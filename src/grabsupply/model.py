from datetime import datetime
from math import sqrt
from random import Random

START = datetime(2024, 1, 1)
HOURS = 31 * 24


def panel(rows: list, zones: list[int]) -> dict[int, list[int]]:
    counts = {z: [0] * HOURS for z in zones}
    for zone, slot, n in rows:
        h = (slot - START).total_seconds() / 3600
        if not (0 <= h < HOURS and h.is_integer() and n > 0 and 1 <= zone <= 263):
            raise ValueError("Invalid aggregate")
        if zone in counts:
            if counts[zone][int(h)]:
                raise ValueError("Duplicate")
            counts[zone][int(h)] = n
    if not counts or any(not sum(x[:408]) for x in counts.values()):
        raise ValueError("Missing training history")
    return counts


def score(
    series: dict[int, list[int]], start: int, end: int, lag: int
) -> dict[str, float]:
    if not 0 < lag <= start < end <= HOURS:
        raise ValueError("Invalid window")
    pairs = [(x[t], x[t - lag]) for x in series.values() for t in range(start, end)]
    errors = [abs(a - b) for a, b in pairs]
    total = sum(a for a, b in pairs)
    if not total:
        raise ValueError("Undefined WAPE")
    return {
        "n": len(errors),
        "actual": total,
        "mae": sum(errors) / len(errors),
        "rmse": sqrt(sum(e * e for e in errors) / len(errors)),
        "wape": 100 * sum(errors) / total,
    }


def simulate(seed: int, drivers: int, p: float, hours: int) -> list[int]:
    if drivers < 0 or hours < 1 or not 0 <= p <= 1:
        raise ValueError("Invalid scenario")
    rng = Random(seed)
    return [sum(rng.random() < p for _ in range(drivers)) for _ in range(hours)]
