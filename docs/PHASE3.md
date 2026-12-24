# Voluntary repositioning experiment

## What is observed
The [source register](DATA_SOURCES.md) covers NYC TLC green taxis. The four-zone ordering is 41, 74, 75, 166. We use recorded hourly pickups as request counts in a hypothetical dispatch experiment. Rejected requests, wait, driver location, earnings, routes and assignment are unobserved. The same passenger pickup can be used as an input to later forecasts only after the Phase 2 availability lag. No actual individual driver data enter the system.

## Information at the decision
At local time t-1, forecast the hour starting t using slots through t-2. outlook.py retrains the frozen Phase 2 specification through October 31 at 22:00, checks the input manifest and reproduces both December MAEs. Version boost-v1-oct2024 uses November absolute residual radii. The issue interface uses mean4-v1 when a prediction is absent, negative or nonfinite. Invalid timing, version or backup values block use. The batch replication deliberately stops on model or data mismatch. The fallback inherits a planning buffer from boosting with no coverage guarantee.

Use D_i = round(f_i + 0.2 r_i) where r_i is the nominal 90% interval radius. The fraction is an illustrative shortage precaution, not a calibrated forecast quantile. The scenario week December 25-31 was excluded from fitting and calibration. It overlaps the previously reported December test and is not new external validation.

## Simulated roster and network
Each of seven days resets 32 synthetic identities offline, eight per zone. At local 06, 08, 10, 12, 14, 16 and 18 update availability and move consenting drivers. The following hour offers one service per active driver, ending in the same zone. Locations persist through inactivity until daily reset. No driver is counted in two simultaneous services. Active probability is 0.90 if previously online and 0.75 otherwise. Independent draws grant eligibility with probability 0.85 and consent with 0.70. Participation is redrawn per cycle. This is an aggregate welfare proxy with no individual earnings floor.

Synthetic line coordinates 0, 2, 4 and 6 km imply the following absolute differences. They are arbitrary test distances, unrelated to road measurements.

| Origin / destination | 41 | 74 | 75 | 166 |
|---|---:|---:|---:|---:|
| 41 | 0 | 2 | 4 | 6 |
| 74 | 2 | 0 | 2 | 4 |
| 75 | 4 | 2 | 0 | 2 |
| 166 | 6 | 4 | 2 | 0 |

Travel consumes 5 minutes/km and 0.40 synthetic currency units (CU)/km. Unused travel time remains idle. The traffic scenario draws a common 4, 6, 8 or 10 minutes/km uniformly before each decision. It models changing known conditions, not surprise delays en route.

## Integer model
Let A_i denote active drivers, W_i active eligible volunteers, d_ij distance, v minutes/km and C = max(15, max_i A_i). This illustrative staging limit accommodates existing stock. Create nonnegative integer x_ij only for distinct zones with d_ij <= 4 km and v d_ij <= 24 minutes. Define

- Outflow sum_j x_ij <= W_i <= A_i. Arrivals cannot be sent again in the cycle.
- B_i = A_i - sum_j x_ij + sum_j x_ji, with 0 <= B_i <= C. Thus sum B_i = sum A_i.
- Nonnegative integer planned services y_i <= min(B_i, D_i).
- Empty distance K = sum d_ij x_ij. Cost 40 K <= 600 synthetic cents per cycle.

Let Y = sum y_i. Maximize 145 Y - (13 + v) K points. The following explicit planning preferences give this simplified integer objective.

| Component | Points |
|---|---:|
| Fulfillment | 100 per served request |
| Avoided capped wait | 1 per minute saved, 15 per service |
| Utilization | 10 per utilized service slot |
| Net driver proxy | 2 per CU of (10 Y - 0.40 K) |
| Operating expense | minus 2 per CU of 0.40 K |
| Empty distance | minus 11.4 per km |
| Time burden | minus 1 per travel minute |

Service-related terms are correlated and distance is penalized from both operator and driver perspectives. These weights express preferences, not estimated economic values. CP-SAT uses one worker and a deterministic effort limit of 0.1. Invalid starting states or missing optimality certificates yield no moves with a failure flag. Invalid executable flows abort the evaluation. Valid states always admit zero moves. The optimizer is myopic and optimizes expected proxy service, not realized multicycle performance.

## Evaluation and acceptance
Use seeds 301-310 without policy tuning. Driver draws are indexed by the same roster order and time under all policies. Travel and random moves have separate streams. Compare staying, repeatedly sampling a feasible arc until none remains, greedily filling the largest shortage from forecast surpluses with distance tie-breaking, and CP-SAT. Random movement is deliberately aggressive. Additional stresses are ten surprise requests per cycle in zone 75, low supply (0.70 retention, 0.35 activation), changing travel rates, and biased forecasts (multiply by 2, 0.5, 0.5, 2 in zone order). Stress parameters are assumptions.

For each seed aggregate 49 cycles. R = proxy requests, S = sum of realized min(requests, post-move drivers) by zone and cycle, A = active driver-cycles, K = empty km. Report means of per-seed ratios and totals.

- Fulfillment = 100 S/R percent. Penalized wait = (5 S + 20 (R-S))/R minutes per request. This is a wait proxy with a 20-minute abandonment penalty.
- Service-slot utilization = 100 S/A percent. Net proxy per online hour = (10 S - 0.40 K)/(2 A) CU. Cost = 0.40 K CU. Undefined ratios return null.
- Runtime is wall-clock policy decision time excluding simulation, forecast computation and independent checks. Summarize median and p95 across all scenarios by policy.
- Require identity counts, capacity, budget, route limits and consent on every decision. An invalid flow stops the run before it can publish a successful result.
- The paired 95% percentile interval resamples ten seed-level fulfillment differences 5,000 times with seed 42. It omits uncertainty about geography, demand history and behavior.

## Reproduce
Use Python 3.12 and the setup in [Phase 2](PHASE2.md), adding the planning extra. The project root is the working directory.

```powershell
python -m pip install -e ".[dev,forecast,planning]"
python -m pip check
python -m grabsupply.history
python -m grabsupply.reposition
python scripts/reposition_chart.py
python -m pytest -q
ruff check src scripts tests
```

Run notebook 06 in a fresh kernel after generating the evidence. OR-Tools dependencies are isolated from the original environments. Timing varies. Only small synthetic four-zone instances were tested. Candidate arcs grow quadratically. No scaling guarantee or live dispatch capability is implied.
