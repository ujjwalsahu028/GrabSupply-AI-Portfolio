# Annual extension
[Monthly records](../reports/months.json) cover all 366 dates of 2024 with per-file URLs, timestamps, schema, SHA-256 and quality counts. January was reused. Of 660,218 records, 2,043 were outside the monthly or zone filters. The original licensing caveats below apply to every month.

# Source register
[NYC Taxi and Limousine Commission trip records](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page) / [January 2024 green taxi Parquet](https://d37ci6vzurychx.cloudfront.net/trip-data/green_tripdata_2024-01.parquet). Retrieved 2026-12-22 by workspace clock. SHA-256 1512a953bed564ac68dcb622827424dfb4f68ad93c2a4572e50ef6ab0b09c1ad.

See [NYC terms](https://www.nyc.gov/home/terms-of-use.page). No separate file-specific redistribution license verified. Keep raw records local, link to the provider and review applicable terms before reuse. No endorsement or accuracy guarantee.

A row is a submitted trip record. Pickup counts depend on availability and reporting. Cancellations, unmet demand and online supply are unavailable. No extrapolation to Malaysian ride hailing. Synthetic activation is a scenario assumption independent of the source.


## Public snapshot

Source: NYC Taxi and Limousine Commission, 2024 Green Taxi Trip Records. The [Open Data catalogue](https://data.cityofnewyork.us/Transportation/2024-Green-Taxi-Trip-Data/52n8-nrhw) describes the series. This study used the TLC monthly Parquet versions identified in the manifest above. No equivalence of file checksums across portals is assumed.

We filtered invalid dates and locations, counted completed pickups by zone and hour, generated lagged features and trained original forecasting models. The published material comprises study summaries, original charts, synthetic scenarios, numerical model parameters and derived predictions. It excludes trip rows, vendor records and City branding. Results are independent, with no City endorsement. See the [NYC public data use policy](https://cityofnewyork.github.io/opendatatsm/publicpolicies.html). The code license does not relicense the source data.
