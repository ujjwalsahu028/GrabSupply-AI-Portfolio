# Optimization discussion
Why did an optimal solution serve fewer rides? The exact objective trades forecast service for empty travel. The simulation measures realized proxy requests across several cycles. Why pair seeds? Holding eligibility and activation shocks fixed isolates policy differences. What would change the recommendation? Real travel costs, observed unmet demand, participation and driver-level earnings constraints.

# Forecasting discussion
Why choose boosting if PyTorch won two folds? The selection rule averages monthly error magnitudes. September was costly for PyTorch. Why bootstrap whole weeks? Nearby errors and different zones can share shocks. Only one test month limits inference. Why keep a four-week mean? Averaging weekly lags reduces dependence on one unusual week and provides an inexpensive fallback.

# Discussion prompts
- Statistics and business communication. Why can low pickups coexist with shortages? Service constrains observations.
- SQL and Spark. Why check every group? Equal totals can hide shifted zone or hour keys.
- Python. Why use a private seeded generator? It isolates a scenario from unrelated random calls.
- Forecasting. When is a rolling lag unavailable? Delayed ingestion can break the assumed cutoff.
- Deep learning. What would justify training? More history and sustained gains against both rules.
- Optimization. Which constraints protect drivers? Voluntary participation and earnings floors need evidence.
- RL. What could distort rewards? A simulator that ignores travel can reward impossible moves.
- Experimentation. Why avoid individual randomization? Drivers share a marketplace.
- MLOps. When should ingestion halt? A changed digest requires review.
- Agentic AI. How should a recommendation be bounded? Require validated evidence and human approval.
Why keep the solver? The compressed Q state discards geography. Better returns than shortage alone do not justify replacing the strongest baseline. Discuss common random draws, day-level pairing and the zone access gap.
Why use bounded tools? A closed intent list and a verified snapshot keep recommendations inspectable. Explain why unserved requests cannot be estimated from the pickup history alone.
