# Does a wide gap close? Every month since 2003 where the Cleveland breakeven gap was wide,
# and what happened 6 and 12 months later. Months next to each other are the same episode,
# so I also group them and count each episode once (entry = first month above the line).
import os
import numpy as np
import pandas as pd
import statsmodels.api as sm
from common import RESULTS

d = pd.read_csv(os.path.join(RESULTS, "tips_vs_cleveland_model.csv"), index_col=0, parse_dates=True)
g, be = d.breakeven_gap, d.be10
for h in (6, 12):
    d[f"gap_chg_{h}m"] = g.shift(-h) - g
    d[f"be10_chg_{h}m"] = be.shift(-h) - be

print(f"Gap since {g.index[0]:%b %Y}: median {g.median():.2f}, now {g.iloc[-1]:.2f} ({g.index[-1]:%b %Y})")
print("\nAll months at or above the line (overlapping, so read with care)")
for th in (0.6, 0.7, 0.8):
    m = d[g >= th]
    for h in (6, 12):
        x = m[f"gap_chg_{h}m"].dropna()
        b = m[f"be10_chg_{h}m"].dropna()
        print(f"  gap >= {th:.1f}: {len(m):3d} months | {h:2d}m later: gap narrowed in {(x<0).mean()*100:3.0f}% "
              f"(n={len(x)}), median change {x.median():+.2f}; 10y breakeven rose in {(b>0).mean()*100:3.0f}%, median {b.median()*100:+.0f} bp")

print("\nEpisodes (entry = first month at or above 0.7 after at least 3 months below)")
rows = []
above = g >= 0.7
i = 0
idx = list(g.index)
while i < len(idx):
    if above.iloc[i] and (i < 3 or not above.iloc[i-3:i].any()):
        j = i
        while j + 1 < len(idx) and above.iloc[j + 1:j + 4].any():
            j += 1
        e = idx[i]
        peak = g.iloc[i:j + 1]
        row = dict(entry=e.strftime("%Y-%m"), last_month_above=idx[j].strftime("%Y-%m"), months=j - i + 1,
                   gap_at_entry=g.iloc[i], peak=peak.max(), peak_month=peak.idxmax().strftime("%Y-%m"))
        for h in (6, 12):
            row[f"gap_{h}m_later"] = g.iloc[i + h] if i + h < len(g) else np.nan
            row[f"be10_chg_{h}m_bp"] = (be.iloc[i + h] - be.iloc[i]) * 100 if i + h < len(g) else np.nan
        rows.append(row)
        i = j + 1
    else:
        i += 1
ep = pd.DataFrame(rows).round(2)
print(ep.to_string(index=False))
ep.to_csv(os.path.join(RESULTS, "gap_episodes.csv"), index=False)
done = ep.dropna(subset=["gap_12m_later"])
print(f"\n  episodes with 12 months of history: {len(done)}; gap lower 12m later in "
      f"{(done.gap_12m_later < done.gap_at_entry).sum()}; breakeven higher in {(done.be10_chg_12m_bp > 0).sum()}")

# the general pull back to the mean: 12m change in the gap on its level, HAC errors for the overlap
x = d.dropna(subset=["gap_chg_12m"])
res = sm.OLS(x.gap_chg_12m, sm.add_constant(x.breakeven_gap)).fit(cov_type="HAC", cov_kwds=dict(maxlags=12))
b0, b1 = res.params
print(f"\n12m change in gap = {b0:.2f} {b1:+.2f} x gap  (t on slope {res.tvalues.iloc[1]:.1f}, Newey-West 12 lags, n={len(x)}, R2 {res.rsquared:.2f})")
print(f"  at today's {g.iloc[-1]:.2f} that predicts a {b0 + b1*g.iloc[-1]:+.2f} pt change over 12 months")
print(f"  half-life of a gap shock: {np.log(0.5)/np.log(1+b1)*12:.0f} months" if -1 < b1 < 0 else "")

# year-end: does the gap widen into December and narrow in January?
mo = g.diff()
by = mo.groupby(mo.index.month)
print("\nAverage monthly change in the gap by calendar month (model months, 2003 on)")
for k in range(1, 13):
    s = by.get_group(k).dropna()
    print(f"  {k:2d}: {s.mean():+.3f}  (widened in {(s>0).mean()*100:.0f}% of {len(s)} years)")

# which side did the closing: the model's compensation or the breakeven, 12 months on
comp = d.expected_inflation_10y + d.inflation_risk_premium
print("\n12 months after each entry and each peak: change in model compensation vs change in the 10y breakeven")
for e in ["2003-01", "2007-06", "2008-09", "2008-11", "2015-09", "2016-01", "2018-12"]:
    i = d.index.get_loc(pd.Timestamp(e + "-01"))
    print(f"  {e}: gap {g.iloc[i]:.3f} -> {g.iloc[i+12]:.3f}, compensation {comp.iloc[i+12]-comp.iloc[i]:+.2f}, "
          f"breakeven {(be.iloc[i+12]-be.iloc[i])*100:+.0f} bp")
print("\n2020: gap and its parts")
print(pd.DataFrame({"gap": g, "be10": be, "compensation": comp}).loc["2020-01":"2020-06"].round(2).T.to_string())
