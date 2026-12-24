# Full project setup
Use the [current installation commands](../README.md#reproducibility) for the complete suite. The steps below reproduce the initial data study.

# Clean reproduction
From the root use Python 3.12 and Java 17 (JAVA_HOME or the bundled jdk4py dependency). In PowerShell run

```powershell
py -3.12 -m venv .phase1
.\.phase1\Scripts\Activate.ps1
python -m pip install -e ".[dev,forecast,planning]"
python -m pip check
python -m pytest -q
python -m ruff check src tests scripts
python -m grabsupply.pipeline
python scripts/charts.py
```

Verify reports/results.json against README and require spark_equal true. Run notebooks 01-04 independently with fresh Python 3.12 kernels. They summarize precomputed metrics and do not require a live JVM. CI executes them as HTML. A checksum failure requires upstream review. A null parity field means Spark verification is outstanding.

Reproduction requires network access on first run, disk space for the Spark distribution and a working local loopback interface. No credentials required.
For current setup and full tests see [Phase 6](PHASE6.md).
See [Phase 7](PHASE7.md) for the dashboard, additional dependencies and final case study.
