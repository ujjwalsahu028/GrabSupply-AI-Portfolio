# Phase 3
See [simulation denominators and weights](PHASE3.md). These are synthetic planning outcomes. The original measurement scope follows.

# Measurement contract
Let y be recorded pickups and f the lagged count. Pool all N = 4 x 168 zone-hours per evaluation week, including zero cells. Local midnight boundaries are half-open. Validation runs Jan 18-24 and test Jan 25-31, 2024.

- MAE = sum |y-f| / N, pickups per zone-hour. Equal weight per cell.
- RMSE = sqrt(sum (y-f)^2 / N), same units, more sensitive to spikes.
- WAPE = 100 x sum |y-f| / sum y, percent. Reject zero denominator.
- Synthetic availability = sum active counts / 672 simulated zone-hours over one scenario week, drivers per zone-hour. Each draw is independent.

Fulfillment, waiting time, earnings and incremental rides are outside the measurement scope. Not yet evaluated.
