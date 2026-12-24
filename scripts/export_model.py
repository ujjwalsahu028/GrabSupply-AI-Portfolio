import json
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path

import numpy as np
from threadpoolctl import threadpool_limits

from grabsupply.forecast import CLOCK, COLUMNS, features, fit, masks
from grabsupply.history import MANIFEST, ZONES, prepare
from grabsupply.serving import SCHEMA, infer, vector


def export():
    _, panel = prepare()
    a = np.array([[panel.get((z, str(t)), 0) for z in ZONES] for t in CLOCK])
    x, y, h, z = features(a)
    train, _ = masks(h, 11)
    _, test = masks(h, 12)
    model = fit(x[train], y[train])[0]
    tree = {
        "bias": float(model._baseline_prediction.item()),
        "trees": [
            [
                [
                    float(n["value"]),
                    int(n["feature_idx"]),
                    float(n["num_threshold"]),
                    int(n["left"]),
                    int(n["right"]),
                ]
                for n in stage[0].nodes
            ]
            for stage in model._predictors
        ],
    }
    assert COLUMNS == SCHEMA
    predictions = []
    for k in np.flatnonzero(test):
        i, j = h[k], z[k]
        row = vector(CLOCK[i], ZONES[j], a[i - 672 : i - 1, j].tolist())
        np.testing.assert_allclose(row, x[k], atol=1e-10)
        predictions.append(infer(tree, row))
    np.testing.assert_allclose(predictions, model.predict(x[test]), atol=1e-9, rtol=0)
    report = json.loads(Path("reports/forecast.json").read_text())
    assert report["manifest"] == sha256(MANIFEST.read_bytes()).hexdigest()
    assert np.isclose(
        np.mean(abs(y[test] - predictions)), report["test"]["boost"]["mae"]
    )
    root = Path("registry/v1")
    root.mkdir(parents=True, exist_ok=False)
    hashes = {}
    for name, obj in [
        ("trees.json", tree),
        ("q.json", json.loads(Path("reports/q_tables.json").read_text())[0]["table"]),
    ]:
        raw = json.dumps(obj, separators=(",", ":")).encode()
        (root / name).write_bytes(raw)
        hashes[name] = sha256(raw).hexdigest()
    meta = {
        "version": "boost-v1",
        "created": datetime.now(UTC).isoformat(),
        "schema": SCHEMA,
        "checksums": hashes,
        "data": report["manifest"],
        "config": model.get_params(),
        "metrics": report["test"]["boost"],
        "status": {
            "boost-v1": "default",
            "mean4-v1": "validated",
            "optimal-v1": "default",
            "q31-v1": "challenger",
            "torch": "research",
        },
        "command": "python scripts/export_model.py",
        "verified": len(predictions),
    }
    (root / "metadata.json").write_text(json.dumps(meta, indent=2))
    print(len(predictions), hashes)


with threadpool_limits(limits=1):
    export()
