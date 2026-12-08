# LTPZ's own real yield and duration, not a constant-maturity proxy: the holdings in its latest
# N-PORT filing (30 Sep 2026), each priced at the latest FedInvest end-of-day price, weighted by
# market value. Real yield is the semiannual yield to maturity on the real (unadjusted) price.
import os
import datetime as dt
import numpy as np
import pandas as pd
from common import DATA, nport_holdings
from curve_lib import flows

h, _ = nport_holdings("2026-09-30")
px = pd.read_csv(os.path.join(DATA, "other", "fedinvest_tips_prices_history.csv"), parse_dates=["date", "maturity"])
last = px.date.max()
p = px[px.date == last].set_index("cusip")
settle = last.date() + dt.timedelta(days=1)
rows = []
for _, r in h.iterrows():
    if r.cusip not in p.index:
        continue
    b = p.loc[r.cusip]
    t, cf, ai = flows(b.coupon, b.maturity.date(), settle)
    dirty = b.eod + ai
    lo, hi = -0.06, 0.25
    for _ in range(80):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if (cf / (1 + mid / 2) ** (2 * t)).sum() > dirty else (lo, mid)
    y = (lo + hi) / 2
    pv = cf / (1 + y / 2) ** (2 * t)
    mac = (pv * t).sum() / pv.sum()
    rows.append(dict(cusip=r.cusip, maturity=b.maturity, value=r.value, y=y * 100, dur=mac / (1 + y / 2), yrs=t[-1]))
x = pd.DataFrame(rows)
w = x.value / x.value.sum()
print(f"LTPZ holdings at 30 Sep 2026 ({len(x)} of {len(h)} bonds priced), FedInvest prices of {last:%d %b %Y}: "
      f"real yield {(w * x.y).sum():.2f}%, modified duration {(w * x.dur).sum():.1f}, average maturity {(w * x.yrs).sum():.1f} years; "
      f"bond yields {x.y.min():.2f} to {x.y.max():.2f}")

# Accumulation level: what LTPZ price would put its holdings at a 3.5% real yield?
target = 3.5
shift = target - (w * x.y).sum()
chg = []
for _, r in x.iterrows():
    b = p.loc[r.cusip]
    t, cf, ai = flows(b.coupon, b.maturity.date(), settle)
    d0 = (cf / (1 + r.y / 200) ** (2 * t)).sum()
    d1 = (cf / (1 + (r.y + shift) / 200) ** (2 * t)).sum()
    chg.append(d1 / d0 - 1)
pct = (w * np.array(chg)).sum() * 100
px_ = pd.read_csv(os.path.join(DATA, "other", "ltpz_daily_nasdaq.csv"), parse_dates=["date"]).sort_values("date").iloc[-1]
print(f"  a {target:.1f}% real yield on the holdings needs yields {shift*100:+.0f} bp higher, about {pct:.1f}% on price; "
      f"from the {px_.date:%d %b %Y} close of ${px_.close:.2f} that is about ${px_.close * (1 + pct/100):.2f}")

# short end of my fitted curve, for comparison with short TIPS fund yields
from curve_lib import zero, params
cp = pd.read_csv(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results", "curve_params_base.csv"), index_col=0, parse_dates=True).iloc[-1]
print("My curve, zero real yields: " + ", ".join(f"{m} {zero(np.array([m]), params(cp))[0]*100:.2f}" for m in (2.0, 2.4, 3.0)))

# Why 3.5%: where it sits against long TIPS auctions since 1998 and this year's peak in the 30-year real yield
from common import fred
auc = pd.read_csv(os.path.join(DATA, "other", "tips_bond_auctions.csv"), parse_dates=["auction_date"])
auc["y"] = pd.to_numeric(auc.high_yield, errors="coerce")
hi = auc[auc.y >= target]
r30 = fred("DFII30")
print(f"3.5% check: long TIPS auctions since 1998 at or above {target:.1f}%: {len(hi)} of {len(auc)}"
      + (f", most recent {hi.auction_date.max():%b %Y} at {hi.loc[hi.auction_date.idxmax(), 'y']:.3f}%" if len(hi) else "")
      + f"; 30-year real yield 2026 high {r30['2026'].max():.2f} ({r30['2026'].idxmax():%d %b}), series high since {r30.index[0]:%Y} {r30.max():.2f}")
