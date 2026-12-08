# Do long TIPS cheapen into their own auctions and recover after?
# Every 20- and 30-year TIPS auction (new issues and reopenings) since March 2010, when the
# 30-year real yield series starts. Day 0 is the auction day. I look at the 30-year real yield
# and the 30-year breakeven (nominal minus real), in trading days around day 0.
import os
import numpy as np
import pandas as pd
from common import DATA, RESULTS, fred

a = pd.read_csv(os.path.join(DATA, "other", "tips_bond_auctions.csv"), parse_dates=["auction_date"])
a = a[a.auction_date >= "2010-03-01"].sort_values("auction_date")
r30 = fred("DFII30")
be30 = (fred("DGS30") - fred("DFII30")).dropna()
r30 = r30.reindex(be30.index)
idx = be30.index

def window(s, day, k):
    i = idx.searchsorted(day)
    if i >= len(idx) or idx[i] != day or i - k < 0 or i + k >= len(idx):
        return None
    return s.iloc[i - k:i + k + 1].values - s.iloc[i]

rows = []
for _, r in a.iterrows():
    d = pd.Timestamp(r.auction_date)
    i = idx.searchsorted(d)
    if i - 10 < 0 or i + 10 >= len(idx) or idx[i] != d:
        continue
    rows.append(dict(auction=d.date(), term=r.security_term,
                     real_pre5=(r30.iloc[i] - r30.iloc[i - 5]) * 100, real_post5=(r30.iloc[i + 5] - r30.iloc[i]) * 100,
                     be_pre5=(be30.iloc[i] - be30.iloc[i - 5]) * 100, be_post5=(be30.iloc[i + 5] - be30.iloc[i]) * 100,
                     be_pre10=(be30.iloc[i] - be30.iloc[i - 10]) * 100, be_post10=(be30.iloc[i + 10] - be30.iloc[i]) * 100,
                     tail_bp=np.nan))
ev = pd.DataFrame(rows)
ev.round(2).to_csv(os.path.join(RESULTS, "auction_cycle.csv"), index=False)

# a comparison: the same windows around every day, to see what's normal
def base(s, k):
    return (s - s.shift(k)).dropna() * 100

print(f"Long TIPS auctions since March 2010 with full windows: {len(ev)}")
for col, lab in [("real_pre5", "30y real yield, 5 days before"), ("real_post5", "30y real yield, 5 days after"),
                 ("be_pre5", "30y breakeven, 5 days before"), ("be_post5", "30y breakeven, 5 days after"),
                 ("be_pre10", "30y breakeven, 10 days before"), ("be_post10", "30y breakeven, 10 days after")]:
    x = ev[col]
    t = x.mean() / (x.std() / np.sqrt(len(x)))
    print(f"  {lab:32s}: mean {x.mean():+5.1f} bp  median {x.median():+5.1f}  t {t:+.1f}  rose in {(x>0).mean()*100:.0f}%")
b5 = base(be30, 5)
print(f"  for comparison, any 5-day change in the 30y breakeven since 2010: mean {b5.loc['2010-03':].mean():+.2f} bp, sd {b5.loc['2010-03':].std():.1f}")

# swing: what you'd have made buying the breakeven on day 0 vs day -5, held to day +5
gain = ev.be_post5
print(f"  buying at the auction instead of 5 days earlier saved {-ev.be_pre5.mean():+.1f} bp on average "
      f"(x 18.1 duration = {-ev.be_pre5.mean()/100*18.1*82/100:+.2f} points per $100 of TLT switched)")
print("  by year, mean 5-day breakeven change before / after:")
ev["year"] = pd.to_datetime(ev.auction).dt.year
for (lo, hi) in [(2010, 2014), (2015, 2019), (2020, 2023), (2024, 2026)]:
    s = ev[(ev.year >= lo) & (ev.year <= hi)]
    print(f"    {lo}-{hi}: n={len(s):2d}  before {s.be_pre5.mean():+5.1f}  after {s.be_post5.mean():+5.1f}")

# the auction day itself, and the recent record
day0 = []
for _, r in ev.iterrows():
    i = idx.searchsorted(pd.Timestamp(r.auction))
    day0.append((be30.iloc[i] - be30.iloc[i - 1]) * 100)
ev["be_day0"] = day0
t0 = ev.be_day0.mean() / (ev.be_day0.std() / np.sqrt(len(ev)))
print(f"  auction day itself (close-to-close): mean {ev.be_day0.mean():+.1f} bp, t {t0:+.1f}, fell in {(ev.be_day0<0).mean()*100:.0f}%")
print(f"  10 days after, last 6 auctions: {', '.join(f'{v:+.0f}' for v in ev.be_post10.tail(6))} bp")
