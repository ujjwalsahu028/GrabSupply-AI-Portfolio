# GrabSupply AI — Marketplace Supply Planning & Decision Intelligence

Forecast hourly pickups and compare the cost of moving drivers, leaving shortages uncovered or offering incentives in a simulated marketplace.

**[Live Demo](https://grabsupply-ai-portfolio-anktvz98dfxtr3asf536pd.streamlit.app/)** · [GitHub Source](https://github.com/ujjwalsahu028/GrabSupply-AI-Portfolio) · [Executive Case Study](notebooks/10_executive_case_study.ipynb)

[Dashboard walkthrough](#interactive-dashboard) · [Architecture](#architecture) · [Installation](#reproducibility) · [Research notebooks](#research-notebooks)

## Executive summary

**Business problem** — When drivers and riders are in different places, how much empty travel is worth paying for better coverage?

**Methodology** — Forecast completed green taxi pickups one hour ahead in four NYC zones using 2024 records. Give competing policies the same synthetic driver scenarios and compare rides served, distance and access to offers.

**Measurable results** — Boosting reduced [December forecast error by 17.5%](reports/forecast.json). In a [simulated reference week](reports/reposition.json), the constrained planner saved **20.4 empty km** versus a shortage rule but served **13 fewer rides**.

**Recommendations** — Use the shortage rule as the coverage benchmark. Choose constrained planning when travel limits matter. Investigate [unequal access to offers](reports/incentives.json) before testing incentives with people.

Independent portfolio research. No Grab affiliation, real driver records or measured operating impact.

## Business problem and stakeholders

Marketplace operators need a coverage plan, analysts need a credible comparison and drivers need control over participation.

At 09:00 one zone may have idle drivers while another faces a shortage. Moving a willing driver takes time and leaves fewer drivers at the origin. An activation offer costs money and can concentrate opportunity among drivers who already work more often. A forecast error can reverse the apparent shortage.

Completed pickups measure observed activity. They omit rejected and unmet requests, so the study cannot estimate total latent demand.

## Key research findings

| Evidence | Result and comparison |
|---|---|
| [Historical forecasting](reports/forecast.json) | December 2024 MAE fell from 3.1622 to 2.6086 pickups per zone-hour, a **17.5%** reduction against the four-week mean. |
| [Serving parity](docs/PHASE6.md) | **2,976/2,976** historical predictions matched within 1e-9. This checks export fidelity. |
| [Phase 3 · simulated repositioning](reports/reposition.json) | OR-Tools versus shortage heuristic, mean reference week across ten seeds — **−20.4 empty km, −13 rides**. |
| [Phase 4 · synthetic activation](reports/incentives.json) | Logistic regression ROC AUC **0.6999** on an independent simulated population. |
| [Phase 4 · synthetic incentives](reports/incentives.json) | Combined policy averaged **192.4 rides** versus 164.6 with moves alone (**+27.8**) and 160.4 without intervention (**+32.0**). Incentive spend averaged **114.9 synthetic currency units (CU)**, excluding movement cost. |
| [Phase 5 · sequential simulation](reports/sequential.json) | Mean normal-scenario reward **94.77** for OR-Tools versus **93.81** for Q-learning. |
| [Local verification](docs/RELEASE.md) | **54 tests passed** in the research environment. [Hosted runs](https://github.com/ujjwalsahu028/GrabSupply-AI-Portfolio/actions) have separate logs. |

## Dataset and licensing

The forecasting panel covers NYC green taxi zones 41, 74, 75 and 166. Availability, response to offers, routes and earnings are synthetic.

[MIT](LICENSE) covers original project software only. Data, model artifacts and third-party materials are excluded. See [dependency notices](docs/RELEASE.md).

Source — [NYC Taxi and Limousine Commission, Green Taxi Trip Records](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page), January–December 2024. [Monthly provenance](reports/months.json) documents retrieval and checksums. Consult [NYC terms](https://www.nyc.gov/main/terms-of-use) before redistribution. Raw trip files are excluded.

## Methodology and baselines

- **Historical** — Expand training before July, September and October validation folds. Calibrate uncertainty in November. Score December across four zones × 744 hours with equal weight per zone-hour. Relative MAE reduction uses the unrounded seasonal error as denominator.
- **Independent snapshots** — [Phase 3](docs/PHASE3.md) pairs seeds 301–310. [Phase 4](docs/PHASE4.md) pairs seeds 401–410 at 09:00 and 17:00. A synthetic response curve determines activation. Combined versus no intervention yielded a paired bootstrap interval of 29.2–34.8 additional rides.
- **Persistent shifts** — [Phase 5](docs/PHASE5.md) tracks driver trajectories. Bootstrap comparisons resample seven days. The December 25–31 period was previously analyzed, so prospective validation is still needed.

Compare policies within each protocol. Intervals capture only the variation represented by the resampling design.

| Decision | Evidence | Selection |
|---|---|---|
| [Pickup forecasting](reports/forecast.json) | December MAE — seasonal 3.16, PyTorch 2.69, boosting 2.61 | Boosting also led expanding-window validation. |
| [Activation](reports/incentives.json) | Logistic vs boosting — AUC 0.6999 vs 0.6744, log loss 0.6291 vs 0.6450 | Logistic fits the simulated response structure. |
| [Movement](reports/reposition.json) | Shortage served more rides. OR-Tools used less empty travel. | Choose according to the cost of missed coverage. |
| [Sequential control](reports/sequential.json) | OR-Tools led Q-learning by 0.95 reward units before rounding. | Keep Q-learning experimental. |

![Historical model comparison](reports/forecast.svg)
![Simulated repositioning trade-offs](reports/reposition.svg)

## Architecture

~~~mermaid
flowchart TD
 A[NYC TLC completed trips] --> B[Validate files and dates]
 B --> C[DuckDB SQL and Spark]
 C --> D[Hourly pickup forecasts]
 D --> E[Synthetic driver supply]
 E --> F[OR-Tools repositioning]
 F --> G[Incentive experiments]
 G --> H[Sequential policy evaluation]
 D --> I[FastAPI forecast and planning]
 F --> I
 H -. Experimental policy only .-> I
 I --> J[Monitoring and replay checks]
 J --> K[Frozen evidence]
 G --> K
 H --> K
 K --> L[Streamlit decision dashboard]
~~~

The arrows show research dependencies. The dashboard reads frozen evidence and runs local planning tools. It needs no live API.

| Boundary | Responsibility |
|---|---|
| [Processing](docs/ARCHITECTURE.md) | Validate monthly files and reconcile hourly counts across engines. [28,263 groups matched](reports/parity.json). |
| [Training](docs/PHASE2.md) | Build time, zone, lag and historical rolling features available at issuance. Compare seasonal, boosted and neural models. |
| [Serving](docs/PHASE6.md) | Validate requests and checksum versioned exports in [registry/v1](registry/v1). No startup training. |
| [Planning](docs/PHASE3.md) | CP-SAT allocates integer moves. Unsafe plans fall back to no movement. [Q-learning](docs/PHASE5.md) requires experimental opt-in. |
| [Decision support](docs/PHASE7.md) | Six deterministic tools retrieve bounded evidence, check replay validity and abstain when unsupported. No external LLM inference. |

## Business decision framework

- Retain boosting for historical replay. Keep the four-week mean as an interpretable fallback when model artifacts are unavailable and valid history exists.
- Default to OR-Tools for explicit travel, consent, capacity and budget constraints. Track rides forgone alongside kilometers saved. Q-learning did not improve reference reward.
- Run a shadow evaluation before operational use. Record proposed actions without executing them. Compare forecasts with matured outcomes and audit offer eligibility before designing a randomized incentive trial.

### Fairness and responsible AI

In the [combined reference scenario](reports/incentives.json), the mean highest-minus-lowest offer rate differed by **21.95 percentage points across history groups** and **16.30 points across zones**. Denominators include eligible, consenting opportunities. Spending caps still allowed unequal access. Check those gaps under alternative allocation rules. No real dispatch, payments or causal treatment effects are established.

## Interactive dashboard

[Open the live replay](https://grabsupply-ai-portfolio-anktvz98dfxtr3asf536pd.streamlit.app/) · [Deployment notes](docs/PHASE7.md) · [Dashboard source](dashboard/app.py)

![Four-zone replay with synthetic roster controls, forecast gaps and a decision brief](docs/dashboard.png)

If Streamlit reports that the app is asleep, select **Yes, get this app back up!** and wait for the four zone cards to appear.

**Try a budget stress test.** Open the sidebar (top left on mobile), select December 25 at 09:00, change willing-driver counts and set the movement budget to zero. Inspect shortages and the constrained plan. Archived policy comparisons and fairness gaps remain fixed. Review historical error and controlled monitoring alerts, then download the JSON brief with its evidence trace.

## Reproducibility

Run from the repository root in a fresh Python 3.12 environment. The dashboard uses tracked registry and replay files, including [research.json](reports/research.json). No raw downloads required for this path.

~~~bash
python -m pip install -r dashboard/requirements.txt
python -m pip check
python -m streamlit run dashboard/app.py --server.address 127.0.0.1 --browser.gatherUsageStats false
~~~

For research and API work use a separate environment with Java 17 for Spark.

~~~bash
python -m pip install -e ".[dev,forecast,planning,rl]" -r requirements-service.txt -r requirements-dashboard.txt
python -m pip check
python -m pytest -q
python -m ruff check src dashboard scripts tests
python -m uvicorn grabsupply.api:app --host 127.0.0.1 --no-access-log
~~~

For a full data rebuild, run `python -m grabsupply.pipeline` then `python -m grabsupply.history` to acquire and validate [TLC files](docs/DATA_SOURCES.md). Follow [reproduction instructions](docs/REPRODUCIBILITY.md) and [annual training steps](docs/PHASE2.md) in a separate checkout because regeneration writes evidence files.

~~~bash
docker build -t grabsupply-local .
docker run --rm -p 127.0.0.1:8000:8000 grabsupply-local
~~~

The standalone dashboard passed a clean Windows install. Linux wheel resolution passed a cross-platform dry run. The public replay also rendered in anonymous Chrome sessions. Hosted concurrency and production-scale capacity have not been measured.

## Automated tests and CI

This is **production-style research engineering**. [FastAPI](src/grabsupply/api.py) exposes GET `/health`, `/ready`, `/v1/models` and POST `/v1/forecast`, `/v1/plan`, `/v1/evaluate`. Monitoring separates observed forecast errors from drift, latency, fallback and fairness signals. [Research CI](.github/workflows/check.yml) and [service CI](.github/workflows/service.yml) cover testing and artifact checks. The service workflow verifies a non-root Docker container. See [workflow results](https://github.com/ujjwalsahu028/GrabSupply-AI-Portfolio/actions).

## Research notebooks

| Notebook | Business question |
|---|---|
| [01 business understanding](notebooks/01_business_understanding.ipynb) | What decisions can the data support? |
| [02 data exploration](notebooks/02_data_exploration.ipynb) | Where and when are trips recorded? |
| [03 SQL Spark analysis](notebooks/03_sql_spark_analysis.ipynb) | Do both processing engines agree? |
| [04 demand forecasting](notebooks/04_demand_forecasting.ipynb) | How well does seasonality predict activity? |
| [04b advanced forecasting](notebooks/04b_advanced_forecasting.ipynb) | Does additional model complexity reduce error? |
| [05 driver segmentation](notebooks/05_driver_segmentation.ipynb) | Which synthetic drivers are likely to activate? |
| [06 supply optimization](notebooks/06_supply_optimization.ipynb) | What does extra coverage cost in empty travel? |
| [07 incentive optimization](notebooks/07_incentive_optimization.ipynb) | How does a fixed budget change access? |
| [08 reinforcement learning](notebooks/08_reinforcement_learning.ipynb) | Do learned decisions outperform planning across shifts? |
| [09 MLOps and monitoring](notebooks/09_mlops_and_monitoring.ipynb) | Can the service reproduce research outputs safely? |
| [**10 Executive case study**](notebooks/10_executive_case_study.ipynb) | Which decisions deserve further testing? |

## Repository structure

~~~text
src/grabsupply/   Research, serving and decision tools
config/   sql/    Study settings and hourly aggregation
registry/v1/      Versioned inference artifacts
reports/          Metrics, charts and frozen replay
dashboard/        Streamlit application
notebooks/        Eleven research narratives
scripts/  tests/  Export, smoke checks and verification
docs/             Protocols and evidence reviews
~~~

## Skills demonstrated

[Job mapping](docs/JD_SKILL_MAPPING.md) · [Interview guide](docs/INTERVIEW_PREPARATION.md)

- **Data engineering** — Python, DuckDB SQL and Spark parity.
- **Machine learning** — Time-series validation, gradient boosting, PyTorch and calibration.
- **Optimization** — OR-Tools CP-SAT and constrained trade-offs.
- **Experimentation** — Simulation, paired uncertainty and fairness.
- **MLOps** — FastAPI, Docker, GitHub Actions, monitoring and artifact integrity.
- **Decision intelligence** — Streamlit workflows and evidence provenance.

## Research limitations

Four NYC zones cannot establish performance in Singapore or Malaysia. Recorded trips omit unmet demand. Driver behavior and incentive effects are synthetic. The dashboard covers 168 historical hours. Offer disparities remain unresolved. There is no production deployment or verified production-scale performance.

## Future work

Validate consent and availability with appropriate data, compare fairness-constrained plans, run prospective shadow forecasts and design randomized incentive experiments. Add authentication and infrastructure controls before any external service. Monitor independently matured outcomes.

## Author and contact

**Ujjwal Sahu** · [GitHub](https://github.com/ujjwalsahu028) · [LinkedIn](https://www.linkedin.com/in/ujjwal-sahu-14a938363/) · [Portfolio](https://ujjwalsahu028.github.io/)
