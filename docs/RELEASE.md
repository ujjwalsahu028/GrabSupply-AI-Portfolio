# Release review

## Scope and provenance
The local branch contains original research code, executed notebooks, tests, numerical model exports, charts and aggregate evidence. It is independent of Grab. This snapshot contains no upstream Git history. Model version labels and the replay digest were regenerated for publication. Numerical results are unchanged.

The [NYC Taxi and Limousine Commission](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page) provides the green taxi records. See the [source register](DATA_SOURCES.md), [monthly provenance](../reports/months.json) and [NYC terms](https://www.nyc.gov/main/terms-of-use). No blanket raw redistribution permission is asserted. Download provider files locally with the history pipeline. Raw Parquet and driver records are excluded. Released results are aggregate analyses, model parameters, forecasts or simulations. They do not establish unmet demand or actual operating outcomes.

The [model registry](../registry/v1/metadata.json) binds the historical data manifest, configuration and payload hashes. The Q table comes from the seed 31 experiment. The [frozen replay](../reports/research.json) uses the Phase 6 checkpoint and generated forecasts. It contains no operational driver identities. See [research protocol](PHASE7.md).

## License review
The [MIT license](../LICENSE) covers original software only. Data, model artifacts and third-party materials are excluded. Dependencies retain their own licenses. The repository references separately installed packages and does not vendor their distributions.

| Direct dependency group | License family from package metadata |
|---|---|
| FastAPI, HTTPX, Pydantic, DuckDB, Gymnasium, pytest | MIT |
| NumPy, pandas, scikit-learn, PyTorch, Uvicorn, Starlette | BSD family |
| Streamlit, PySpark, OR-Tools | Apache 2.0 |
| jdk4py | GPL v2 classifier, review bundled runtime notices before redistribution |

This summary is not a full transitive license clearance or permission to redistribute binaries. Review upstream notices before shipping an image. No separately licensed external code assets were identified in the reviewed project changes.

## Local assurance and limits
- 54 tests passed. Ruff and pip check passed. Starlette emitted an AnyIO deprecation warning.
- The independently refitted model matched all 2,976 December forecasts within absolute tolerance 1e-9. The loopback server and API integration tests ran locally.
- Eleven notebook files validated as nbformat 4 with saved non-error outputs. Notebook 10 was rerun in a fresh kernel.
- Chrome rendered the dashboard at 1440 and 390 pixels wide. The desktop screenshot is included. The JSON download contained six evidence records. Wide mobile tables require scrolling.
- Pattern scans of the working files and reachable Git blobs found no confirmed credentials. Pattern searches cannot rule out every sensitive value. The repository ignores local credentials and raw inputs.
- Both workflow YAML files parsed locally. The research workflow needs internet access to the public TLC source. See the public Actions tab for this snapshot. Docker was unavailable locally. The container definition specifies UID 10001. There is no deployment step.
