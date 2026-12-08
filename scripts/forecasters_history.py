# The who-was-right test again, with the professional forecasters in place of the Cleveland model.
# SPF median 10-year CPI (quarterly, middle month of the survey quarter) against T10YIE averaged
# over that month, then the CPI-U NSA that came over the next 10 years. Windows that end before
# 2020 only, so the 2021-22 surge can't do the work. T10YIE starts in 2003, which sets the start.
import os
import pandas as pd
import statsmodels.api as sm
from common import DATA, RESULTS, fred

spf = pd.read_excel(os.path.join(DATA, "other", "spf_median_cpi10.xlsx"))
spf.index = pd.to_datetime([f"{int(y)}-{3*int(q)-1:02d}-01" for y, q in zip(spf.YEAR, spf.QUARTER)])
spf = pd.to_numeric(spf.CPI10, errors="coerce").dropna()
be = fred("T10YIE").resample("MS").mean()
cpi = fred("CPIAUCNS")

rows = []
for d in spf.index:
    end = d + pd.DateOffset(years=10)
    if d in be.index and not pd.isna(be[d]) and d in cpi.index and end in cpi.index:
        rows.append(dict(start=d, spf=spf[d], breakeven=be[d], realized=((cpi[end] / cpi[d]) ** 0.1 - 1) * 100))
x = pd.DataFrame(rows).set_index("start")
x["spread"] = x.spf - x.breakeven
x["surprise"] = x.realized - x.breakeven
pre = x[x.index <= "2009-12-01"]
print(f"Forecasters (SPF 10-year CPI) vs T10YIE, 10-year windows ending before 2020: {len(pre)} quarterly starts, "
      f"{pre.index[0]:%b %Y} to {pre.index[-1]:%b %Y}")
print(f"  CPI beat the breakeven in {(pre.surprise > 0).mean()*100:.0f}% of all starts")
for th in (0.3, 0.2):
    hi = pre[pre.spread >= th]
    print(f"  with forecasters {th:.1f}+ above the breakeven: {len(hi)} starts ({', '.join(sorted(set(str(y) for y in hi.index.year)))}), "
          f"CPI beat it in {(hi.surprise > 0).mean()*100:.0f}%")
lo = pre[pre.spread < 0.2]
print(f"  with forecasters under 0.2 above: {len(lo)} starts, CPI beat it in {(lo.surprise > 0).mean()*100:.0f}%")
r = sm.OLS(pre.surprise, sm.add_constant(pre.spread)).fit()
print(f"  regression: CPI minus breakeven = {r.params.iloc[0]:+.2f} {r.params.iloc[1]:+.2f} x (forecasters minus breakeven); R2 {r.rsquared:.2f}")
now = spf.index[-1]
sp = spf[now] - be[now]
print(f"  now ({now:%b %Y}): forecasters {spf[now]:.2f}, breakeven {be[now]:.2f}, spread {sp:+.2f}; fit implies {r.params.iloc[0] + r.params.iloc[1]*sp:+.2f} a year")
print(f"  model test for comparison is in who_was_right.py (same windows, monthly)")
x.round(3).to_csv(os.path.join(RESULTS, "forecasters_history.csv"))
