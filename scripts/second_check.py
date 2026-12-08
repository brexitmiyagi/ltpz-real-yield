# A second, independent look at how cheap breakevens are: the Philadelphia Fed's
# professional forecasters (10-year CPI, median) against the 10-year breakeven,
# averaged over the survey's middle month. No swaps, no Cleveland model.
import os
import pandas as pd
from common import DATA, RESULTS, fred

spf = pd.read_csv(os.path.join(DATA, "other", "spf_median_cpi10.csv")).dropna()
spf["date"] = pd.to_datetime(spf.YEAR.astype(int).astype(str) + "-" + ((spf.QUARTER.astype(int) - 1) * 3 + 2).astype(str) + "-01")
spf = spf.set_index("date").CPI10.astype(float)
be = fred("T10YIE").resample("MS").mean()
g = (spf - be.reindex(spf.index)).dropna()
g = g["2003":]
now = g.iloc[-1]
print(f"Forecasters' 10y CPI minus 10y breakeven (survey middle-month average), {g.index[0]:%Y} to {g.index[-1]:%Y-%m}")
print(f"  now {now:.2f} (SPF {spf.iloc[-1]:.2f}, breakeven {be.reindex(spf.index).iloc[-1]:.2f}); median {g.median():.2f}; "
      f"percentile {(g < now).mean()*100:.0f}")
prev = g.iloc[:-1]
lh = prev[prev >= now]
print(f"  last quarter at or above: {lh.index.max():%Y-%m}" if len(lh) else "  never higher")
print(f"  quarters at or above since 2003: {len(lh)} of {len(prev)}; years: {sorted(set(lh.index.year))}")

cl = pd.read_csv(os.path.join(RESULTS, "tips_vs_cleveland_model.csv"), index_col=0, parse_dates=True).breakeven_gap
both = pd.concat([g.rename("spf_gap"), cl.reindex(g.index).rename("cleveland_gap")], axis=1).dropna()
print(f"  correlation with the Cleveland gap, same quarters: {both.corr().iloc[0,1]:.2f} (n={len(both)})")
both.round(3).to_csv(os.path.join(RESULTS, "spf_vs_cleveland_gap.csv"))
