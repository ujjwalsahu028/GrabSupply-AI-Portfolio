# Hourly pickup forecast v2

## Contract fixed before evaluation
The label is recorded TLC green taxi pickups in zone 41, 74, 75 or 166 during local hour [t,t+1). Issue at t-1 for a one-hour lead. The latest available bin is [t-2,t-1). Assume immediate internal reporting of completed bins. The public release is retrospective. A slower feed requires a larger gap and retraining.

Treat timestamps as New York wall-clock labels. Spark uses UTC to avoid relabeling naive timestamps. Preserve a 24-slot calendar with zeros for missing groups and pool repeated hour labels. Exclude targets on March 10 and November 3 because the clock changes. Those days still affect later lag values. The contract does not resolve individual offset-aware events.

Read one monthly file at a time with sql/month.sql. Keep in-month pickup timestamps and zones 1-263. Require 95% retention, all dates represented, valid key types and all four example zones. No unique trip key is assumed. Spark and DuckDB compare every nonempty selected group before modeling. Raw files remain local. reports/months.json records original retrieval times from local file modification times in UTC and pins checksums after first validation. Rerun to resume at file boundaries. Investigate digest mismatches before changing the manifest.

## Design
Use the previous 28 days. Lag counts use offsets 2, 3, 4, 24, 25, 168, 169, 336, 504 and 672 hours. Means and population standard deviations cover 6, 24 and 168 completed slots through t-2. Additional inputs are hour, cyclical hour, weekday, weekend, month and zone indicators. No observed fares, weather or future outcomes.

After warmup use expanding training windows ending two hours before July 1, September 1 and October 1 respectively. Evaluate each full corresponding month. Lag observations update hourly. Parameters remain frozen within folds. Compare a daily lag, weekly lag, mean of four weekly lags, histogram gradient boosting with Poisson loss and a two-hidden-layer PyTorch network with Softplus output and absolute loss. Fit scaling on training only. Fixed settings and seed 42, no random validation. Select the smallest equally weighted mean of the three monthly MAEs. Separately select the strongest seasonal rule using the same criterion.

Refit through October 31 at 22:00. Keep weights fixed through November calibration and December testing. December never determines settings or selection. It supplies prior completed observations as the forecast clock advances. An operational promotion requires consistent validation improvement and a positive lower bound for average error reduction against the seasonal reference. Even then, use shadow evaluation before staffing decisions.

## Diagnostics
MAE and RMSE use pickups per zone-hour. WAPE is 100 times total absolute error divided by recorded pickups, undefined for zero totals. Peak MAE pools local hours starting 07-09 and 16-19 inclusive. These are predefined commute windows. Zone reports weight hours equally.

Estimate nominal 90% intervals with the ceiling of 0.9 times (n+1) ranked November absolute residual per zone. Clip lower endpoints at zero. Serial dependence and holiday shifts preclude guaranteed coverage. Measure empirical December coverage and average width.

Bootstrap the paired daily MAE advantage over the strongest seasonal rule with 5,000 circular seven-day block draws truncated to 31 days, seed 42. Report 2.5 and 97.5 percentiles. This short sample has few independent weeks. Intervals are descriptive and conditional on fitted models. Sensitivity shifts one feature by a calendar day within the November evaluation array, wrapping at boundaries. This is an offline perturbation only. Correlation and implausible combinations limit attribution.

Time all five forecasts together on four precomputed rows in one CPU process after one warmup, 100 repetitions. Exclude ETL, features and transport. This is a microbenchmark.

## Reproduce
Use Python 3.12 with Java 17 or jdk4py. From the root in a fresh environment run

```powershell
python -m pip install -e ".[dev,forecast]"
python -m pip check
python -m grabsupply.history
python -m pytest -q
python -m grabsupply.forecast
python scripts/forecast_chart.py
```

 See config/windows-py312.txt and config/forecast-windows.txt. CPU libraries may change floating-point results and timing. A rerun is a replication on a known holdout. Use a new period for subsequent model changes.
