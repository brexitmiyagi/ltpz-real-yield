# How much inflation LTPZ's bonds will accrue over the next few months, and how much of that is
# already known. TIPS principal follows the reference CPI: CPI-U NSA from three months earlier on
# the 1st of each month, interpolated daily between the 3-month and 2-month lagged prints.
# So on 8 Dec 2026, with October CPI out, the accrual to 1 Jan 2027 is fixed. November CPI
# (out 10 Dec) fixes it to 1 Feb, December CPI to 1 Mar.
# For the months not yet printed I use the seasonal pattern of NSA CPI: the average gap between
# the NSA and SA monthly change for that calendar month, 2015-2025, added to an SA trend.
import os
import calendar
import pandas as pd
from common import RESULTS, fred

nsa, sa = fred("CPIAUCNS"), fred("CPIAUCSL")
TODAY = pd.Timestamp("2026-12-08")

def ref_cpi(d, cpi):
    m3 = (d - pd.DateOffset(months=3)).replace(day=1)
    m2 = (d - pd.DateOffset(months=2)).replace(day=1)
    days = calendar.monthrange(d.year, d.month)[1]
    return cpi[m3] + (d.day - 1) / days * (cpi[m2] - cpi[m3])

print(f"Latest CPI-U NSA: {nsa.index[-1]:%b %Y} {nsa.iloc[-1]:.3f}; SA {sa.iloc[-1]:.3f}")
r_today = ref_cpi(TODAY, nsa)
r_jan = nsa[pd.Timestamp("2026-10-01")]
known = (r_jan / r_today - 1) * 100
days = (pd.Timestamp("2027-01-01") - TODAY).days
print(f"Reference CPI on 8 Dec 2026 {r_today:.3f}; on 1 Jan 2027 {r_jan:.3f} (October NSA)")
print(f"  known accrual 8 Dec to 1 Jan: {known:.3f}% over {days} days, {known * 365 / days:.2f}% annualised")

# seasonal factors: NSA minus SA month-on-month change, by calendar month, 2015-2025
# October 2025 CPI was never published (the shutdown), so only use true one-month changes
full = pd.date_range("2014-12-01", "2026-10-01", freq="MS")
n2, s2 = nsa.reindex(full), sa.reindex(full)
mom = pd.DataFrame({"nsa": n2.pct_change(fill_method=None) * 100, "sa": s2.pct_change(fill_method=None) * 100}).dropna()
mom = mom[(mom.index.year >= 2015) & (mom.index.year <= 2025)]
seas = (mom.nsa - mom.sa).groupby(mom.index.month).mean()
print("Average NSA minus SA monthly change, 2015-2025 (points): " +
      ", ".join(f"{calendar.month_abbr[m]} {seas[m]:+.2f}" for m in (11, 12, 1, 2, 3)))

last = sa.index[-1]
sa3 = ((sa[last] / sa[last - pd.DateOffset(months=3)]) ** 4 - 1) * 100
sa12 = ((sa[last] / sa[pd.Timestamp("2025-09-01")]) ** (12 / 13) - 1) * 100
print(f"SA trend: 3-month annualised {sa3:.2f}%; Sep 2025 to Oct 2026 annualised {sa12:.2f}% (no Oct 2025 print)")

rows = []
for trend_name, trend in (("3-month SA trend", sa3), ("13-month SA trend", sa12), ("3% a year", 3.0), ("2.5% a year", 2.5)):
    m_sa = (1 + trend / 100) ** (1 / 12) - 1
    nov = m_sa * 100 + seas[11]
    dec = m_sa * 100 + seas[12]
    total = ((r_jan / r_today) * (1 + nov / 100) * (1 + dec / 100) - 1) * 100
    d3 = (pd.Timestamp("2027-03-01") - TODAY).days
    rows.append(dict(trend=trend_name, nov_nsa=nov, dec_nsa=dec, accrual_to_mar=total, annualised=total * 365 / d3))
    print(f"  with {trend_name}: Nov NSA {nov:+.2f}%, Dec NSA {dec:+.2f}%; accrual 8 Dec to 1 Mar {total:.2f}% ({total*365/d3:.2f}% annualised)")

be20 = fred("DGS20") - fred("DFII20")
be30 = fred("DGS30") - fred("DFII30")
print(f"Breakevens on {be30.index[-1]:%d %b %Y}: 20-year {be20.iloc[-1]:.2f}, 30-year {be30.iloc[-1]:.2f}; "
      f"30-year breakeven over the same {d3} days {be30.iloc[-1]*d3/365:.2f}%")
pd.DataFrame(rows).round(3).to_csv(os.path.join(RESULTS, "inflation_accrual.csv"), index=False)
