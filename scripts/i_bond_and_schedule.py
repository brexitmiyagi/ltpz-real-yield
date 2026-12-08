# Sourced facts the piece quotes that aren't computed: the I Bond terms for Nov 2026 - Apr 2027
# (Treasury announcement as reported by Tipswatch and Wolf Street, 30 Oct 2026; TreasuryDirect itself
# refuses automated reading), and the TIPS dates in Treasury's tentative auction schedule.
import os
from common import DATA, fred, last_on_or_before

I_FIXED, I_COMPOSITE, I_LIMIT = 1.40, 5.51, 10000
r5 = last_on_or_before(fred("DFII5"), "2026-12-03")
print(f"I Bond, bought Nov 2026 - Apr 2027: fixed rate {I_FIXED:.2f}% for life, composite {I_COMPOSITE:.2f}% for the first six months; "
      f"limit ${I_LIMIT:,} a person a year; 1-year lock-up; last 3 months' interest lost if redeemed before 5 years")
print(f"  5-year TIPS real yield {r5:.2f} on 3 Dec 2026: {(r5 - I_FIXED)*100:+.0f} bp over the I Bond fixed rate")
sched = open(os.path.join(DATA, "other", "treasury_tentative_auction_schedule.txt")).read().splitlines()
for line in sched:
    if "TIPS" in line and ("Dec 17, 2026" in line or "Feb 11, 2027" in line or "Jan 14, 2027" in line):
        print("  schedule: " + " ".join(line.split()))

# Ladder gap years: no TIPS maturing in these years at the latest FedInvest date
import pandas as pd
p = pd.read_csv(os.path.join(DATA, "other", "fedinvest_tips_prices_history.csv"), parse_dates=["date", "maturity"])
g = p[p.date == p.date.max()]
have = set(g.maturity.dt.year)
print(f"TIPS maturity years with no bond outstanding, 2027-2056, at {p.date.max():%d %b %Y}: {[y for y in range(2027, 2057) if y not in have]}")
