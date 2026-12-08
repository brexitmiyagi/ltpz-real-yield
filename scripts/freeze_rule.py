# Step 1 of 2. Set the trading rule using only data up to December 2014, and write it to disk.
# Nothing in here looks at returns. Every parameter comes from the distribution of the signal
# and of breakeven moves in 2003-2014, chosen this way before any test:
#   entry:   the Cleveland gap at or above its 90th percentile of 2003-2014 months
#   stop:    the 20-year breakeven falls by two standard deviations of its 3-month changes, 2004-2014
#   horizon: 12 months, no profit target (fewer knobs, less room to fit the past)
#   one trade per episode: a new trade needs the gap to have been below the line for 3 months
# test_rule.py then reads this file and runs the rule once on 2015-2026.
import os
import json
import pandas as pd
from common import RESULTS, fred

CUTOFF = "2014-12-31"
gap = pd.read_csv(os.path.join(RESULTS, "tips_vs_cleveland_model.csv"), index_col=0, parse_dates=True).breakeven_gap
ins = gap[:CUTOFF]
be20 = (fred("DGS20") - fred("DFII20")).dropna()[:CUTOFF]
ch3 = (be20 - be20.shift(63)).dropna() * 100

rule = {
    "frozen_with_data_to": CUTOFF,
    "entry_gap": round(float(ins.quantile(0.90)), 2),
    "stop_bp": round(float(2 * ch3.std())),
    "horizon_months": 12,
    "reset_months_below": 3,
    "breakeven_for_stop": "20-year (DGS20 - DFII20); the 30-year real yield series only starts in 2010",
    "act_after": "the end of the month after the gap reading, when it would have been published",
    "in_sample_months": int(len(ins)),
    "in_sample_gap_median": round(float(ins.median()), 2),
}
with open(os.path.join(RESULTS, "frozen_rule.json"), "w") as f:
    json.dump(rule, f, indent=2)
print("Frozen rule (data to Dec 2014 only):")
for k, v in rule.items():
    print(f"  {k}: {v}")
