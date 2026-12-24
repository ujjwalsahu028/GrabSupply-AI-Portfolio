# Phase 3 additions
Operations research and software testing are demonstrated in src/grabsupply/routing.py, outlook.py and reposition.py. Notebook 06 and tests/test_reposition.py cover the decision experiment. The solver used 132.2 empty km per simulated reference week with 60.09% fulfillment. Actual dispatch behavior and large-scale performance remain unverified.

# Phase 2 additions
Notebook 04b summarizes the comparison. See reports/selection.json and reports/forecast.json.

| Skill | Source | Test | Evidence | Remaining gap |
|---|---|---|---|---|
| Python, SQL, Spark and ETL | history.py and sql/month.sql | verify and test_months | 28,263 matching groups | distributed benchmark |
| Temporal features | forecast.py features | test_future_blind and test_folds | 3 expanding folds | real arrival delays |
| PyTorch | forecast.py fit | test_learners | 2.69 December MAE | multiple seeds |
| Boosting and validation | forecast.py main | test_selection | 2.61 December MAE | external period |
| Decision communication | README and 04b | test_evidence.py | 89.2% coverage | live feedback |

## Original Phase 1 assessment

# Supply planning role evidence
Mapped to the supplied Malaysia role brief. Notebook numbers refer to the README. This independent exercise cannot establish industry experience.

| Skill | Component and source | Notebook | Check | Evidence | Gap |
|---|---|---|---|---|---|
| Python and engineering | src/grabsupply/model.py | 01,04 | tests/test_phase1.py | 7 tests across suite | broader inputs |
| SQL | sql/hourly.sql | 03 | test_sql | 16,388 groups | query scaling |
| Spark | pipeline.py spark_rows | 03 | full comparison | reports/results.json spark_equal | cluster runs |
| ETL | pipeline.py acquire, run | 03 | digest, schema, retention | 56,408 retained | incremental updates |
| EDA | pipeline.py hourly | 02 | report totals | 2,180 at 17h | more months |
| Demand modeling | model.py score | 04 | test_rolling | weekly MAE 2.72 | requests unavailable |
| Supply modeling | model.py simulate | 01 | test_supply | synthetic mean 8.93 | calibration |
| ML lifecycle and testing | .github/workflows/check.yml | 03,04 | pytest | local suite passed | model registry |
| Communication | README.md | 01-04 | compare JSON | two rules | stakeholder feedback |
| Experimentation | docs/EXPERIMENTATION_PROTOCOL.md | none | none | Not yet evaluated. | randomized trials |
| PyTorch | none | none | none | Not yet evaluated. | future phase |
| Optimization | none | none | none | Not yet evaluated. | future phase |
| Reinforcement learning | none | none | none | Not yet evaluated. | future phase |
| Deployment | none | none | none | Not yet evaluated. | future phase |
| Monitoring dashboards | none | none | none | Not yet evaluated. | future phase |
| Driver segmentation | none | none | none | Not yet evaluated. | future phase |
Phase 5 RL and simulation evidence in src/grabsupply/sequential.py, notebook 08 and tests/test_sequential.py. Q reward 93.81 versus solver 94.77. External validation remains open.
Phase 6 local MLOps | api.py, serving.py, monitor.py | 09 | test_api.py | 2,976 parity checks | hosted validation pending
Phase 7 | decision support, stakeholder communication and testing | assistant.py and dashboard/app.py | Notebook 10 | test_assistant.py | 168 replay hours | no external model or operational trial.
