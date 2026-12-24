# Hourly planning
A planner needs a reference for pickup volume before comparing it with staff availability. Underforecasting may leave passengers waiting. Overforecasting may create unpaid idle time. Neither cost is measured here.

Choose lag L in {24,168} minimizing validation mean absolute error over four fixed zones. Require nonnegative predictions and information available before each target hour. Compare both rules on the final week without tuning. A deployment decision would additionally need request logs, driver consent, travel times, budgets and earnings safeguards.
