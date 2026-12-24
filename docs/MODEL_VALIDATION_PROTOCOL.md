# Annual experiment
See [Phase 2 protocol](PHASE2.md). The January design below is preserved separately.

# Frozen evaluation
History Jan 1-17 provides lags. Select by validation MAE Jan 18-24. Test once on Jan 25-31. At hour t predict y[t-L] with L in hours. Earlier evaluation outcomes can become inputs after observation. This assumes timely internal data, unlike the public monthly release. No full-week forecast issued in advance.

Reject invalid windows, empty training zones and zero WAPE denominators. Compare with hand-computed errors and mutate future observations in tests. Full-month exploration is descriptive only. No statistical superiority claim from one week. Use new months for future model promotion.
