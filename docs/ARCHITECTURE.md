# Annual pipeline
history.py validates each file and collects only selected Spark groups. forecast.py independently recreates local counts and requires matching manifest evidence. selection.json precedes holdout scoring. forecast.json supplies the chart and notebook. See [contract](PHASE2.md).

# Execution boundaries
The repository root is the working directory. config/run.json fixes the source, example zones and synthetic assumptions. pipeline.py verifies the immutable input and checks types and a minimum 95% retention threshold. This threshold is a smoke test. Both engines run sql/hourly.sql on the same file. The UTC Spark session preserves naive clock labels for comparison.

The ordered aggregates are collected in memory for equality testing. This is suitable for one monthly sample. model.py handles panel construction, rolling predictions and simulation without engine dependencies. The JSON report records null parity until Spark succeeds. Notebooks read the report offline. CI regenerates it from the source.
For the local API request flow, failure handling and registry see [Phase 6](PHASE6.md).
