# Phase 6 | local service report

The independent replay matched all non-timing fields. Notebook 08 verification refreshed execution metadata. The December export initially missed one tree boundary. Using the training implementation's NumPy standard deviation and trigonometry restored parity on 2,976 rows within absolute tolerance 1e-9.

## Reproduce from the repository root
Use a clean Python 3.12 environment. No raw records or secrets are needed for the API.

```powershell
python -m pip install -r requirements-service.txt
$env:PYTHONPATH='src'
python scripts/smoke.py
python scripts/service_demo.py
python -m uvicorn grabsupply.api:app --host 127.0.0.1 --port 8000 --no-access-log --limit-concurrency 16
```

The smoke test starts and stops its own loopback server. The demo is a standalone process that writes a new timing report. Run notebook 09 from a fresh kernel. For the full research suite also install python -m pip install -e ".[dev,forecast,planning,rl]" then python -m pip check, python -m pytest -q and ruff check src scripts tests.

Docker verification pending. When available, run docker build -t fleet-local . then docker run --rm -p 127.0.0.1:8000:8000 fleet-local. Only service sources and JSON registry files enter the runtime. Direct package versions are pinned. Base image and transitive dependencies are not digest-locked. Hosted GitHub Actions and pip-audit remain unverified. CI checks code and notebooks, registry loading, loopback serving, dependency advisories and common secret patterns. No publishing or deployment job exists.

## Request flow
FastAPI middleware bounds bodies to 65,536 bytes and assigns X-Request-ID. Pydantic rejects extra keys, invalid ranges and wrong cutoffs. Error responses contain error and request_id. The response deadline is ten seconds. Cancellation cannot forcibly interrupt a running worker thread. CP-SAT also has the original 0.1 deterministic effort limit. Use /openapi.json for schema details. scripts/service_demo.py contains complete executable requests.

- GET /health reports process liveness. GET /ready reports ready or degraded-seasonal. GET /v1/models exposes registry metadata and process counters.
- POST /v1/forecast accepts items with zone, target, issued, latest and history. Each list of 671 integer counts runs chronologically from t-672 to t-2 inclusive. The latest field labels the final bin start. Issue at t-1. One to eight items, local naive December 2024 wall-clock hours only. Supplied history content and actual availability depend on the caller. The API checks the declared times and cannot verify provenance.
- The feature adapter reconstructs the training column order. It evaluates numerical tree nodes directly. The registry checks metadata against a code-pinned SHA-256 and validates payload hashes. No pickle, training or user paths at startup. An invalid forecast artifact or failed inference returns the mean of four weekly lags and a reason. Missing Q data disables the challenger. Version labels and approvals are local research designations.
- POST /v1/plan takes four simultaneous forecasts in order 41,74,75,166 plus integer active, eligible and consent lists with consent <= eligible <= active. Capacity applies per zone. Phase 3 CP-SAT uses rounded point estimates, synthetic distances, maximum 4 km, 24 minutes and up to 600 cents. Independent feasibility checks reject unsafe flows. Invalid requests return 422. Solver failures hold positions. The Q selector requires ALLOW_Q=1 and experimental=true. It uses seed 31 for demonstration without validation-based promotion. Outputs are hypothetical aggregate flows only.
- POST /v1/evaluate also takes as_of, optional actual, four positive denominators and offer counts for each of zone and historical-group slices, online, roster, rides and km. The four-group demonstration uses hypothetical strata, not the two Phase 4 cohorts. Errors are omitted until labels are supplied and the entire target hour has closed. WAPE is null when total pickups are zero. Earnings proxy = (10 rides - 0.4 km)/(2 online) CU per hour, excluding incentives. Participation = online/roster.

## Monitoring and risks
Compare latest available counts and model predictions separately with four prior weekly pickup counts using total variation (half the sum of absolute bin frequency differences). Bins start at 0, 5, 15 and 30. Flag values above 0.25. This is a seasonal proxy reference, not an archived distribution of prior model outputs. Flag maximum minus minimum offer rates above 20 percentage points. These are demonstration thresholds. The fixture triggered both access alerts, then both distribution alerts after increasing the last 24 counts. Tiny batches cannot diagnose sustained drift.

Counters track invalid requests including missing features, cumulative latency, fallback count per predictions, solver time, failures and constraint rejections. Process-local counters reset on restart and can lose concurrent updates. INFO logger grabsupply.audit emits ID, route name, version, status and latency without request bodies when enabled. Disable access logs to avoid logging URLs. No authentication, persistent audit store or external network actions are provided. Keep the service private.

## Registry maintenance
The approved v1 snapshot is write-once by the exporter. For independent reproduction use a disposable research checkout without registry/v1, run Phase 2 history preparation then python scripts/export_model.py with PYTHONPATH=src. Verify the generated trees against December predictions and compare payload hashes. Creation time changes metadata. Any new release requires review and a new pinned metadata digest. Protect repository write access. A checksum does not authenticate repository authors.

## Local evidence
45 tests passed, with one Starlette/AnyIO deprecation warning. Ruff and pip check passed. The ephemeral TCP test returned ready and post-move counts [8,7,3,4]. Notebook 09 executed once in a clean kernel. See reports/service.json for the fixture, controlled drift, degraded forecast and in-process 50-call benchmarks. No live service was deployed.
