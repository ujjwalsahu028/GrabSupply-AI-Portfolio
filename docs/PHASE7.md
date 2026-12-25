# Phase 7 | Local research assistant

## Public replay

[Launch the Streamlit dashboard](https://grabsupply-ai-portfolio-anktvz98dfxtr3asf536pd.streamlit.app/). Streamlit Community Cloud runs [dashboard/app.py](../dashboard/app.py) on main using the [dashboard dependencies](../dashboard/requirements.txt). No API server or secret is needed. Use the top-left sidebar on narrow screens. The time selector is New York local time.

If Streamlit reports that the app is asleep, select **Yes, get this app back up!** and wait for the four zone cards to appear.

Anonymous Chrome checks covered the four-zone brief at desktop and mobile widths, all six question views and the JSON evidence download. The historical window is December 25–31, 2024. Change the synthetic roster to explore alternatives. No dispatch or payment is sent.

## Research provenance
The service was verified with 45 tests, Ruff, notebook 09, FastAPI smoke testing and historical forecast parity. No external LLM use was authorized. The application uses deterministic Python tools with no provider calls or token charges.

## Trust boundary
The six exact questions select predefined tool sequences. No user-controlled paths, SQL, shell, dynamic code, external requests, dispatch, payment or approval mechanism is exposed. The only output action is a user-directed evidence download. Read the findings as human review prompts.

The snapshot script calls the Phase 6 forecast function on each hour of December 25-31, 2024. The model saw 671 completed observations per zone ending two hours before the target. The daily chart combines distinct rolling issues. It cannot serve as a day-ahead prediction. The envelope includes a UTC review timestamp, 15-minute review window, local target, version, SHA-256, input state and experiment-specific assumptions. A fresh render rechecks the registry and snapshot and recomputes the brief. Expired exports are invalid for reuse. An idle browser does not auto-refresh. Offline timestamps are not cryptographically authenticated.

The signed-off reference is a pinned digest in src/grabsupply/assistant.py. Missing or modified data, unsupported requests and invalid rosters cause abstention. This is integrity checking under a trusted checkout. The application cannot verify actual consent or protect against a compromised repository.

## Tool scope
- Forecast and gap use boost-v1 pickup proxies and one service slot per synthetic driver.
- Routing uses the Phase 6 planner with 35 staging spaces, 5 min/km, 4 km and 24 minute limits, whole synthetic CU budget converted to cents, and eligible willing counts. Only the illustrative plan responds to changes. Archived Phase 3 averages follow docs/PHASE3.md.
- Incentive access is from the independent Phase 4 normal case. Sequential reward comes from Phase 5. Quality shows historical errors and Phase 6 stress fixtures, never live conditions.

## Reproduction
Use README for a fresh dashboard environment. For full research dependencies use Phase 6 setup with requirements-dashboard.txt added. The checked-in snapshot includes archived timing fields. To replicate, use a separate checkout with original reports and monthly data, run scripts/research_snapshot.py with PYTHONPATH=src where reports/research.json does not exist. Review any changed digest before approving new evidence. Notebook 10 reads only this frozen bundle. CI runs the deterministic assistant tests and Streamlit AppTest without credentials.
