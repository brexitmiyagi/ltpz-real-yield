# The cheapness expressed as a breakeven trade: long 30-year TIPS, short 30-year nominals,
# matched by duration so a parallel move in yields washes out and only the breakeven matters.
# Breakeven = FRED DGS30 minus DFII30 (constant-maturity yields, daily).
# Entry is the latest close. The target is where the breakeven sat before the autumn sell-off
# (30 Sep 2026). The stop is one standard deviation of 3-month changes since 2010 below entry.
import os
import pandas as pd
from common import RESULTS, fred

be = (fred("DGS30") - fred("DFII30")).dropna()
be = be[be.index >= "2010-01-01"]
entry_d = be.index[-1]
entry = be.iloc[-1]
ch3 = (be.resample("ME").last().diff(3)).dropna()
sd = ch3.std()
sep30 = be[:"2026-09-30"].iloc[-1]
avg26 = be["2026"].mean()
target, stop = sep30, entry - sd
print(f"30-year breakeven: {entry:.2f} on {entry_d:%d %b %Y}; 30 Sep 2026 {sep30:.2f}; 2026 average {avg26:.2f}; "
      f"percentile since 2010 {(be <= entry).mean()*100:.0f}")
print(f"  sd of 3-month changes since 2010: {sd*100:.0f} bp")
print(f"  entry {entry:.2f}, target {target:.2f} (+{(target-entry)*100:.0f} bp), stop {stop:.2f} (-{sd*100:.0f} bp)")
# how often, from a reading this low relative to its own 1-year average, did the breakeven
# hit the target move before the stop within 6 months?
d = be.resample("W-FRI").last().dropna()
dev = d - d.rolling(52).mean()
now_dev = (be.iloc[-1] - be[be.index > entry_d - pd.DateOffset(years=1)].mean())
hits = []
for i in range(52, len(d) - 26):
    if dev.iloc[i] <= now_dev:
        path = d.iloc[i + 1:i + 27] - d.iloc[i]
        up = (path >= (target - entry)).idxmax() if (path >= (target - entry)).any() else None
        dn = (path <= -sd).idxmax() if (path <= -sd).any() else None
        out = "target" if up is not None and (dn is None or up < dn) else ("stop" if dn is not None else "neither")
        hits.append((d.index[i], out))
h = pd.DataFrame(hits, columns=["week", "outcome"]).set_index("week")
print(f"  weeks since 2011 with the breakeven at least {-now_dev*100:.0f} bp under its 1-year average: {len(h)}; "
      f"within 6 months target first {(h.outcome=='target').mean()*100:.0f}%, stop first {(h.outcome=='stop').mean()*100:.0f}%, "
      f"neither {(h.outcome=='neither').mean()*100:.0f}%; distinct years {sorted(set(h.index.year))}")
h.to_csv(os.path.join(RESULTS, "breakeven_trade_history.csv"))
