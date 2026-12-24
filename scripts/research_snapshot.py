"""Create a reviewed aggregate evidence bundle from Phase 6 checkpoint inputs."""

import json
from datetime import datetime, timedelta
from hashlib import sha256
from pathlib import Path

from grabsupply.api import Batch, forecast
from grabsupply.history import ZONES, prepare
from grabsupply.serving import ROOT


def main():
    _, panel = prepare()
    data = {}
    for key in ("forecast", "incentives", "reposition", "sequential", "service"):
        data[key] = json.loads(Path(f"reports/{key}.json").read_text())
    data["registry"] = sha256((ROOT / "metadata.json").read_bytes()).hexdigest()
    data["slots"] = {}
    for i in range(168):
        t = datetime(2024, 12, 25) + timedelta(hours=i)
        rows = [
            {
                "zone": z,
                "target": t,
                "issued": t - timedelta(hours=1),
                "latest": t - timedelta(hours=2),
                "history": [
                    panel.get((z, str(t - timedelta(hours=h))), 0)
                    for h in range(672, 1, -1)
                ],
            }
            for z in ZONES
        ]
        points = forecast(Batch(items=rows)).predictions
        assert all(p.model == "boost-v1" for p in points)
        data["slots"][t.isoformat()] = [p.pickups for p in points]
    raw = json.dumps(
        data, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode()
    with Path("reports/research.json").open("xb") as f:
        f.write(raw)
    print(sha256(raw).hexdigest(), data["slots"]["2024-12-25T09:00:00"])


if __name__ == "__main__":
    main()
