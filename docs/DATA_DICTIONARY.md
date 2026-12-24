# Data dictionary
See reports/results.json for all raw column names and DuckDB types. Only two observed fields enter the aggregation.

| Field | Meaning |
|---|---|
| PULocationID / zone | TLC pickup area code, retain integers 1-263 |
| lpep_pickup_datetime / slot | Local wall clock, truncated to hour. January only, no daylight saving transition |
| pickups | Count of retained records per zone-hour. No deduplication without a reliable trip key |
| hourly | Selected zones combined by hour of day, 0-23, full month |
| zones | Monthly totals for fixed example IDs 41, 74, 75, 166 |
| synthetic_sample | First 24 simulated active driver counts, unrelated to observed trips |
| n / actual | Scored cells / total recorded pickups in window |

Null keys fail SQL filters. Missing groups become zero only in the selected panel, so reporting outages could bias scores.
