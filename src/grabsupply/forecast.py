"""Rolling one-hour-ahead forecasts, using only completed local hours."""

import json
from datetime import datetime, timedelta
from hashlib import sha256
from pathlib import Path
from time import perf_counter_ns

import numpy as np
import torch
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from .history import MANIFEST, ZONES, prepare
from .model import score

START = datetime(2024, 1, 1)
CLOCK = [START + timedelta(hours=i) for i in range(366 * 24)]
NAMES = ["day", "week", "four_week", "boost", "torch"]
LAGS = [24, 168, 336, 504, 672, 2, 3, 4, 25, 169]
COLUMNS = (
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


def features(y: np.ndarray) -> tuple:
    if y.shape != (len(CLOCK), len(ZONES)) or not np.isfinite(y).all() or (y < 0).any():
        raise ValueError("Invalid panel")
    # Suppress the two transition days, including their ambiguous issuance times.
    times = np.array(
        [
            i
            for i, t in enumerate(CLOCK)
            if i >= 672 and (t.month, t.day) not in {(3, 10), (11, 3)}
        ]
    )
    h, z = np.repeat(times, 4), np.tile(np.arange(4), len(times))
    hour = h % 24
    dow = h // 24 % 7
    cols = [y[h - l, z] for l in LAGS] + [
        hour,
        dow,
        np.array([CLOCK[t].month for t in h]),
        dow >= 5,
        np.sin(hour * np.pi / 12),
        np.cos(hour * np.pi / 12),
    ]
    for width in (6, 24, 168):
        windows = np.lib.stride_tricks.sliding_window_view(y, width, axis=0)[
            h - width - 1, z
        ]
        cols.extend([windows.mean(1), windows.std(1)])
    cols.extend(z == j for j in range(4))
    return np.column_stack(cols), y[h, z], h, z


def masks(h: np.ndarray, m: int) -> tuple:
    start = (datetime(2024, m, 1) - START).days * 24
    end = (datetime(2024 + m // 12, m % 12 + 1, 1) - START).days * 24
    return h < start - 1, (h >= start) & (h < end)


def fit(x: np.ndarray, y: np.ndarray) -> tuple:
    tree = HistGradientBoostingRegressor(
        loss="poisson",
        max_iter=120,
        max_leaf_nodes=15,
        learning_rate=0.07,
        l2_regularization=2,
        early_stopping=False,
        random_state=42,
    ).fit(x, y)
    scaler = StandardScaler().fit(x)
    a = torch.tensor(scaler.transform(x), dtype=torch.float32)
    b = torch.tensor(y, dtype=torch.float32)
    torch.manual_seed(42)
    nn = torch.nn
    net = nn.Sequential(
        nn.Linear(x.shape[1], 64),
        nn.ReLU(),
        nn.Linear(64, 32),
        nn.ReLU(),
        nn.Linear(32, 1),
        nn.Softplus(),
    )
    optimizer = torch.optim.AdamW(net.parameters(), lr=0.004)
    for _ in range(20):
        for idx in torch.randperm(len(b)).split(512):
            optimizer.zero_grad()
            loss = nn.functional.l1_loss(net(a[idx]).flatten(), b[idx])
            loss.backward()
            optimizer.step()
    return tree, scaler, net.eval()


@torch.inference_mode()
def predict(models: tuple, x: np.ndarray) -> dict:
    tree, scaler, net = models
    outputs = [
        x[:, 0],
        x[:, 1],
        x[:, 1:5].mean(1),
        tree.predict(x),
        net(torch.tensor(scaler.transform(x), dtype=torch.float32)).flatten().numpy(),
    ]
    if any(not np.isfinite(p).all() or (p < 0).any() for p in outputs):
        raise ValueError("invalid forecast")
    return dict(zip(NAMES, outputs, strict=True))


def metrics(y: np.ndarray, p: np.ndarray) -> dict:
    e = np.abs(y - p)
    return {
        "mae": float(e.mean()),
        "rmse": float(np.sqrt(np.mean(e**2))),
        "wape": float(100 * e.sum() / y.sum()) if y.sum() else None,
        "n": len(y),
        "actual": int(y.sum()),
    }


def evaluate(y: np.ndarray, p: np.ndarray, h: np.ndarray, z: np.ndarray) -> dict:
    peak = np.isin(h % 24, [7, 8, 9, 16, 17, 18, 19])
    return dict(
        **metrics(y, p),
        peak_mae=float(np.abs(y - p)[peak].mean()),
        zones={
            str(zone): metrics(y[z == j], p[z == j]) for j, zone in enumerate(ZONES)
        },
    )


def main() -> None:
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    _, panel = prepare()
    digest = sha256(MANIFEST.read_bytes()).hexdigest()
    parity = json.loads(Path("reports/parity.json").read_text())
    if parity["manifest"] != digest or not parity["spark_equal"]:
        raise ValueError("verify Spark before evaluation")
    counts = np.array([[panel.get((zone, str(t)), 0) for zone in ZONES] for t in CLOCK])
    original = json.loads(Path("reports/results.json").read_text())
    for lag in (24, 168):
        for split, a, b in [("validation", 408, 576), ("test", 576, 744)]:
            if (
                score(dict(enumerate(counts[:744].T.tolist())), a, b, lag)
                != original[split][str(lag)]
            ):
                raise ValueError("January changed")
    x, y, h, z = features(counts)
    folds = {}
    for m in (7, 9, 10):
        train, val = masks(h, m)
        models = fit(x[train], y[train])
        folds[m] = {
            k: evaluate(y[val], p, h[val], z[val])
            for k, p in predict(models, x[val]).items()
        }
    avg = {k: float(np.mean([f[k]["mae"] for f in folds.values()])) for k in NAMES}
    reference = min(NAMES[:3], key=avg.get)
    winner = min(NAMES, key=avg.get)
    report = {
        "manifest": digest,
        "folds": folds,
        "mean_mae": avg,
        "reference": reference,
        "selected": winner,
    }
    print(json.dumps(avg), winner, flush=True)
    Path("reports/selection.json").write_text(json.dumps(report, indent=2))
    train, cal = masks(h, 11)
    _, test = masks(h, 12)
    models = fit(x[train], y[train])
    residual = np.abs(y[cal] - predict(models, x[cal])[winner])
    radius = {
        j: float(
            np.sort(residual[z[cal] == j])[
                int(np.ceil(0.9 * ((z[cal] == j).sum() + 1))) - 1
            ]
        )
        for j in range(4)
    }
    preds = predict(models, x[test])
    truth = y[test]
    results = {k: evaluate(truth, p, h[test], z[test]) for k, p in preds.items()}
    delta = (
        (np.abs(truth - preds[reference]) - np.abs(truth - preds[winner]))
        .reshape(31, 96)
        .mean(1)
    )
    starts = np.random.default_rng(42).integers(31, size=(5000, 5, 1))
    draws = delta[(starts + np.arange(7)) % 31].reshape(5000, 35)[:, :31].mean(1)
    radii = np.array([radius[j] for j in z[test]])
    p = preds[winner]
    lower = np.maximum(0, p - radii)
    upper = p + radii
    interval = {
        "radius": {str(ZONES[j]): r for j, r in radius.items()},
        "coverage": float(((truth >= lower) & (truth <= upper)).mean()),
        "mean_width": float((upper - lower).mean()),
    }
    batch = x[test][:4]
    timings = []
    for _ in range(101):
        start = perf_counter_ns()
        predict(models, batch)
        timings.append((perf_counter_ns() - start) / 1e6)
    change = {}
    for col, name in enumerate(COLUMNS):
        altered = x[cal].copy()
        altered[:, col] = np.roll(altered[:, col], 96)
        change[name] = float(
            np.abs(y[cal] - predict(models, altered)[winner]).mean() - residual.mean()
        )
    result = {
        "test": results,
        "selected": winner,
        "reference": reference,
        "manifest": digest,
        "mae_gain_ci": np.quantile(draws, [0.025, 0.975]).tolist(),
        "interval": interval,
        "all_models_ms_p50_p95": np.percentile(timings[1:], [50, 95]).tolist(),
        "calibration_shift_mae": change,
    }
    Path("reports/forecast.json").write_text(json.dumps(result, indent=2))
    print(json.dumps({k: round(v["mae"], 4) for k, v in results.items()}), interval)


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        main()
