# Is the market's inflation price below what forecasters expect, and when it
# was before, who turned out closer? 10-year breakeven vs the Philadelphia Fed
# SPF median 10-year CPI forecast, scored against the CPI that actually came.
import os
import numpy as np
import pandas as pd
from common import DATA, RESULTS, fred

spf = pd.read_csv(os.path.join(DATA, "other", "spf_median_cpi10.csv"))
spf["date"] = pd.PeriodIndex.from_fields(year=spf.YEAR, quarter=spf.QUARTER, freq="Q").to_timestamp()
be = fred("T10YIE")
cpi = fred("CPIAUCNS")

rows = []
for _, r in spf.iterrows():
    # SPF deadlines fall in the middle month of the quarter, so I use the
    # average breakeven over that month
    m = r.date + pd.DateOffset(months=1)
    s = be[(be.index >= m) & (be.index < m + pd.DateOffset(months=1))]
    if not len(s):
        continue
    start = m - pd.DateOffset(months=1)
    end = start + pd.DateOffset(months=120)
    realized = np.nan
    if start in cpi.index and end in cpi.index:
        realized = ((cpi[end] / cpi[start]) ** 0.1 - 1) * 100
    rows.append(dict(quarter=r.date.date(), spf=r.CPI10, breakeven=s.mean(), realized=realized))

d = pd.DataFrame(rows)
d["gap"] = d.spf - d.breakeven
d.round(3).to_csv(os.path.join(RESULTS, "breakeven_vs_spf.csv"), index=False)

now = d.iloc[-1]
latest_be = be.iloc[-1]
print(f"SPF {now.quarter}: median 10-year CPI {now.spf:.2f}%")
print(f"  10y breakeven, survey-month average {now.breakeven:.2f}%, latest {latest_be:.2f}% ({be.index[-1].date()})")
print(f"  gap now {now.spf - latest_be:.2f} pts")
higher = spf[spf.CPI10 > now.spf]
print(f"  last time the SPF median was higher: {higher.date.max().date()} ({higher.CPI10.iloc[-1]:.2f})")

t = d.dropna()
t = t.assign(spf_err=(t.realized - t.spf).abs(), be_err=(t.realized - t.breakeven).abs(),
             be_miss=t.realized - t.breakeven)
print(f"\nScored quarters: {len(t)} ({t.quarter.iloc[0]} to {t.quarter.iloc[-1]}), 10 years of CPI after each")
print(f"  forecasters closer in {(t.spf_err < t.be_err).mean()*100:.0f}% of them")
print(f"  correlation of the gap with (realized minus breakeven): {t.gap.corr(t.be_miss):.2f}")
wide = t[t.gap >= 0.3]
print(f"  quarters with breakeven 0.3+ below forecasters: {len(wide)}")
print(f"    realized CPI beat the breakeven by {wide.be_miss.mean():.2f} pts a year on average")
print(f"    forecasters closer in {(wide.spf_err < wide.be_err).mean()*100:.0f}% of them")
print(f"    realized below breakeven in {(wide.be_miss < 0).sum()} of them")
print(f"    years covered: {sorted(set(pd.to_datetime(wide.quarter).dt.year))}")
