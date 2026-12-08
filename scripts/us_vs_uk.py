# Is the cheapness American, or did inflation pricing fall everywhere?
# UK: Bank of England zero-coupon inflation spot curve (from index-linked gilts and nominal gilts, RPI-based).
# US: FRED breakevens (nominal minus TIPS real yield, par curve).
# The two aren't the same index (RPI vs CPI-U) and RPI is being aligned to CPIH from 2030, so the
# levels aren't comparable. Changes are.
import os
import pandas as pd
from common import DATA, RESULTS, fred, last_on_or_before

uk = pd.read_csv(os.path.join(DATA, "other", "boe_uk_inflation_spot_curve.csv"), index_col=0, parse_dates=True)
us = pd.DataFrame({"us_be_10y": fred("DGS10") - fred("DFII10"), "us_be_20y": fred("DGS20") - fred("DFII20"),
                   "us_be_30y": fred("DGS30") - fred("DFII30")})
END = "2026-12-03"
print(f"Breakeven changes, bp (UK RPI inflation spot curve vs US CPI breakevens), to {END}")
rows = []
for lab, start in [("since 31 Dec 2025", "2025-12-31"), ("since 30 Jun 2026", "2026-06-30"), ("since 30 Sep 2026", "2026-09-30")]:
    r = {"window": lab}
    for c in ("us_be_10y", "us_be_20y", "us_be_30y"):
        r[c] = (last_on_or_before(us[c].dropna(), END) - last_on_or_before(us[c].dropna(), start)) * 100
    for c in ("uk_be_10y", "uk_be_20y", "uk_be_30y"):
        r[c] = (last_on_or_before(uk[c].dropna(), END) - last_on_or_before(uk[c].dropna(), start)) * 100
    rows.append(r)
    print(f"  {lab:18s}: US 10y {r['us_be_10y']:+4.0f}, 20y {r['us_be_20y']:+4.0f}, 30y {r['us_be_30y']:+4.0f} | "
          f"UK 10y {r['uk_be_10y']:+4.0f}, 20y {r['uk_be_20y']:+4.0f}, 30y {r['uk_be_30y']:+4.0f}")
pd.DataFrame(rows).round(1).to_csv(os.path.join(RESULTS, "us_vs_uk_breakevens.csv"), index=False)

# how unusual is the US-minus-UK move? 3-month changes in the 20y spread, since 2010
both = pd.concat([us.us_be_20y, uk.uk_be_20y], axis=1).dropna()
spread = (both.us_be_20y - both.uk_be_20y) * 100
ch = (spread - spread.shift(63)).dropna()
now = spread.iloc[-1] - spread.loc[:"2026-09-30"].iloc[-1]
print(f"\nUS minus UK 20-year breakeven, change since 30 Sep: {now:+.0f} bp; "
      f"3-month changes since 2010: sd {ch.loc['2010':].std():.0f} bp, today's move at percentile {(ch.loc['2010':] < now).mean()*100:.0f}")
lvl = spread.loc["2010":]
print(f"  level now {spread.iloc[-1]:+.0f} bp; percentile since 2010 {(lvl < spread.iloc[-1]).mean()*100:.0f} (low = US cheap relative to UK)")
c = both.loc["2015":].resample("ME").last().diff().dropna()
print(f"  monthly changes since 2015 move together: correlation {c.us_be_20y.corr(c.uk_be_20y):.2f}")
cl = pd.read_csv(os.path.join(RESULTS, "tips_vs_cleveland_model.csv"), index_col=0, parse_dates=True)
comp = cl.expected_inflation_10y + cl.inflation_risk_premium
print(f"Cleveland 10y inflation compensation Sep -> Nov 2026: {comp['2026-09-01']:.2f} -> {comp['2026-11-01']:.2f}; "
      f"10y breakeven {cl.be10['2026-09-01']:.2f} -> {cl.be10['2026-11-01']:.2f}")
b = fred("DCOILBRENTEU")
print(f"Brent 30 Sep -> 1 Dec 2026: {last_on_or_before(b, '2026-09-30'):.2f} -> {last_on_or_before(b, '2026-12-01'):.2f}")
