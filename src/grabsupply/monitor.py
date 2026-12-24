from math import sqrt
from statistics import mean


def gap(offers, eligible):
    rates = [a / b for a, b in zip(offers, eligible, strict=True)]
    return 100 * (max(rates) - min(rates))


def evaluate(data, p):
    # Fixed bins against the caller's prior four weekly slots and last-week proxy.
    def drift(x, y):
        def hist(a):
            return [
                sum(low <= v < high for v in a) / len(a)
                for low, high in [(0, 5), (5, 15), (15, 30), (30, float("inf"))]
            ]

        return sum(abs(a - b) for a, b in zip(hist(x), hist(y), strict=True)) / 2

    h = [i.history for i in data.items]
    ref = [a[672 - lag] for a in h for lag in (168, 336, 504, 672)]
    result = {
        "feature_tv": drift([a[-1] for a in h], ref),
        "prediction_tv": drift(p, ref),
        "zone_gap_pp": gap(data.zone_offers, data.zone_eligible),
        "group_gap_pp": gap(data.group_offers, data.group_eligible),
        "participation": data.online / data.roster,
        "cost": 0.4 * data.km,
        "net_hour": (10 * data.rides - 0.4 * data.km) / (2 * data.online),
    }
    result["alerts"] = [
        k
        for k in ("feature_tv", "prediction_tv", "zone_gap_pp", "group_gap_pp")
        if result[k] > (0.25 if k.endswith("tv") else 20)
    ]
    if data.actual is not None:
        errors = [abs(a - b) for a, b in zip(data.actual, p, strict=True)]
        result.update(
            mae=mean(errors),
            rmse=sqrt(mean(x * x for x in errors)),
            wape=100 * sum(errors) / sum(data.actual) if sum(data.actual) else None,
        )
    return result
