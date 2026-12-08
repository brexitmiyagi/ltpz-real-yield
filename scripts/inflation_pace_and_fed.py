# Two questions for the bull and bear case.
# 1. Inflation is running faster lately. How fast, headline and core, and how much of the
#    autumn fall in breakevens does oil explain?
# 2. The Fed is hiking. What did the 10-year breakeven and CPI do in the year after the first
#    hike of past cycles?
import numpy as np
import pandas as pd
from common import fred

sa, core = fred("CPIAUCSL"), fred("CPILFESL")
last = sa.index[-1]
def ann(s, months, base=None):
    b = s[base] if base is not None else s[last - pd.DateOffset(months=months)]
    return ((s[last] / b) ** (12 / months) - 1) * 100
print(f"CPI through {last:%b %Y}, seasonally adjusted, annualised:")
print(f"  headline: 3 months {ann(sa, 3):.1f}%, 6 months {ann(sa, 6):.1f}%, Sep 2025 to Oct 2026 {ann(sa, 13, pd.Timestamp('2025-09-01')):.1f}%")
print(f"  core:     3 months {ann(core, 3):.1f}%, 6 months {ann(core, 6):.1f}%, Sep 2025 to Oct 2026 {ann(core, 13, pd.Timestamp('2025-09-01')):.1f}%")
print("  (October 2025 CPI was never published, so the year-long figure runs 13 months from September 2025)")
mom = sa.pct_change(fill_method=None).dropna() * 100
mom = mom[mom.index >= "2015-01-01"]
three = mom.rolling(3).sum().dropna() * 4
print(f"  how often a 3-month annualised headline rate since 2015 has been at least {ann(sa,3):.1f}%: {(three >= ann(sa,3)-0.05).mean()*100:.0f}% of months")

# oil and breakevens: monthly change in T10YIE on monthly % change in Brent, 2010 to 2025
be = fred("T10YIE").resample("ME").mean()
brent = fred("DCOILBRENTEU").resample("ME").mean()
x = pd.DataFrame({"dbe": be.diff(), "doil": np.log(brent).diff() * 100}).dropna()
fit = x["2010":"2025"]
beta = np.polyfit(fit.doil, fit.dbe, 1)[0]
r2 = fit.doil.corr(fit.dbe) ** 2
b_sep, b_nov = brent["2026-09"].iloc[0], brent["2026-11"].iloc[0]
be_sep, be_nov = be["2026-09"].iloc[0], be["2026-11"].iloc[0]
oil_move = np.log(b_nov / b_sep) * 100
print(f"\nOil: 10y breakeven moves {beta*10:.3f} points per 10% move in Brent (monthly, 2010-2025, R2 {r2:.2f})")
print(f"  Sep to Nov 2026 average: Brent {b_sep:.2f} -> {b_nov:.2f} ({oil_move:+.1f}% log), breakeven {be_sep:.2f} -> {be_nov:.2f} ({be_nov-be_sep:+.2f})")
print(f"  Brent November average vs September average: {(b_nov/b_sep-1)*100:+.1f}%")
print(f"  oil alone predicts {beta*oil_move:+.2f}; share of the fall explained {beta*oil_move/(be_nov-be_sep)*100:.0f}%")

# Fed hikes: first hike of each cycle (a rise after 12+ months without one)
tgt = pd.concat([fred("DFEDTAR")[:"2008-12-15"], fred("DFEDTARU")["2008-12-16":]])
ch = tgt.diff()
hikes = ch[ch > 0].index
firsts = [h for i, h in enumerate(hikes) if i == 0 or (h - hikes[i - 1]).days > 365]
be_d = fred("T10YIE")
cpi = fred("CPIAUCNS")
print("\nFirst hike of each cycle since T10YIE starts (2003), and the year after")
for h in firsts:
    if h < pd.Timestamp("2003-01-02"):
        continue
    b0 = be_d[:h].iloc[-1]
    b1 = be_d[:h + pd.DateOffset(years=1)].iloc[-1] if h + pd.DateOffset(years=1) <= be_d.index[-1] else np.nan
    m0 = h.replace(day=1)
    m1 = m0 + pd.DateOffset(years=1)
    c = (cpi[m1] / cpi[m0] - 1) * 100 if m1 in cpi.index and m0 in cpi.index else np.nan
    print(f"  {h:%d %b %Y}: breakeven {b0:.2f} -> {b1:.2f} ({b1-b0:+.2f}); CPI over the year {c:.1f}%" if not np.isnan(b1)
          else f"  {h:%d %b %Y}: breakeven {b0:.2f} -> now {be_d.iloc[-1]:.2f} ({be_d.iloc[-1]-b0:+.2f}, to {be_d.index[-1]:%d %b %Y})")
