# GrabSupply AI
## Business Problem
Which zones may run short of voluntary drivers, and when is moving them worth the empty travel? This independent portfolio uses NYC green taxi records and simulated decisions. No Grab affiliation or endorsement.

## Methodology
Forecast recorded pickups one hour ahead in four zones. Compare constrained routing, incentive rules and sequential policies on matched simulated scenarios. A local Streamlit assistant uses six approved analytical tools and checks the evidence before displaying recommendations. No external LLM is connected.

## Measurable Results
| Evidence | Result | Interpretation |
|---|---|---|
| Historical forecast | December MAE 2.61 versus 3.16 pickups per zone-hour | Boosting beat the four-week mean by 17.5% |
| Simulated repositioning | Solver saved 20.4 empty km but served 13 fewer rides per reference week | The shortage rule favored coverage |
| Simulated offers | Adding incentives to moves yielded 27.8 more rides for 114.9 synthetic CU | Historical-group offer rates differed by 21.95 percentage points |
| Sequential simulation | OR-Tools reward 94.77 versus Q-learning 93.81 | Keep the solver as benchmark |
| Local serving | All 2,976 December forecasts matched within 1e-9 | Verified export on historical replay |

## Recommendations
Review forecast gaps with a human planner. Use the shortage rule as the coverage benchmark and OR-Tools when empty travel matters. Investigate unequal offer access before a pilot. Recorded pickups omit unmet requests. Simulated outcomes cannot establish business uplift or Malaysian driver behavior.
[Executive case study](../notebooks/10_executive_case_study.ipynb) | [Research assistant](PHASE7.md)
