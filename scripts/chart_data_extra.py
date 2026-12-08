# Data for three extra charts in the piece:
#   1. the TIPS curve on 4 Dec 2026, every bond, my fitted zero curve and the forward curve under it,
#      with the 2037-39 hole marked
#   2. how the 2036-46 real forward got from Dec 2024 to Nov 2026, split into nominal and breakeven
#      (Fed Board curves)
#   3. every month since 2003: the forward at the start against what a 20y TIPS did vs cash over the
#      next three years, coloured by what the Fed was doing at the start
import os
import datetime as dt
import numpy as np
import pandas as pd
from common import fred
from curve_lib import zero, params

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "..", "results")
DAY = "2026-12-04"

# 1. curve and hole
p = params(pd.read_csv(os.path.join(RES, "curve_params_base.csv"), index_col=0).loc[DAY])
z = lambda t: zero(np.asarray(t, float), p) * 100
fwd = lambda t: (z(np.asarray(t) + 0.01) * (np.asarray(t) + 0.01) - z(np.asarray(t) - 0.01) * (np.asarray(t) - 0.01)) / 0.02
b = pd.read_csv(os.path.join(RES, "tips_curve_residuals.csv"))
b = b[(b.date == DAY) & (b.years >= 1)][["years", "maturity", "real_yield"]]
grid = pd.DataFrame({"years": np.round(np.arange(1, 30.01, 0.25), 2)})
c = pd.concat([grid, b[["years", "real_yield"]].round({"years": 2})]).groupby("years", as_index=False).first().sort_values("years")
c["Fitted zero curve"] = z(c.years).round(3)
c["Instantaneous forward"] = fwd(c.years).round(3)
c = c.rename(columns={"years": "Years to maturity", "real_yield": "Each TIPS (yield to maturity)"})
# bonds under 2 years are left off the chart: their yields jump around with seasonal CPI
c = c[c["Years to maturity"] >= 2]
c[["Years to maturity", "Each TIPS (yield to maturity)", "Fitted zero curve", "Instantaneous forward"]].to_csv(
    os.path.join(RES, "chart_curve_hole.csv"), index=False)
d0 = dt.date(2026, 12, 4)
yrs = lambda d: (d - d0).days / 365.25
before = b[b.years < yrs(dt.date(2037, 1, 1))].sort_values("years").iloc[-1]
after = b[b.years > yrs(dt.date(2039, 12, 31))].sort_values("years").iloc[0]
print(f"Curve {DAY}: {len(b)} bonds over 1 year; last before the hole {before.maturity} ({before.years:.2f}y), "
      f"first after {after.maturity} ({after.years:.2f}y); hole shaded {yrs(dt.date(2037,1,1)):.2f}-{yrs(dt.date(2040,1,1)):.2f} years")
print(f"  zero 10y {z(10):.2f}, 20y {z(20):.2f}; 2036-46 forward {(20*z(20)-10*z(10))/10:.2f}; "
      f"instantaneous forward at 10, 12, 15, 20y: {fwd(10):.2f} {fwd(12):.2f} {fwd(15):.2f} {fwd(20):.2f}")

# 2. decomposition, Fed Board curves
fb = pd.read_csv(os.path.join(RES, "fedboard_forwards.csv"), parse_dates=["Date"]).set_index("Date")
w = fb["2024-12-31":"2026-11-30"]
d = (w - w.iloc[0]).round(3)
out = pd.DataFrame({"date": d.index.strftime("%Y-%m-%d"),
                    "Real forward (TIPS)": d.real.values,
                    "Nominal forward": d.nominal.values,
                    "Breakeven forward": d.breakeven.values})
out.to_csv(os.path.join(RES, "chart_decomposition.csv"), index=False)
print(f"Decomposition Dec 2024 -> Nov 2026: real {d.real.iloc[-1]:+.2f}, nominal {d.nominal.iloc[-1]:+.2f}, "
      f"breakeven {d.breakeven.iloc[-1]:+.2f}; nominal minus breakeven {d.nominal.iloc[-1]-d.breakeven.iloc[-1]:+.2f}")

# 3. signal scatter
f = pd.read_csv(os.path.join(RES, "chart_forward_2036_46.csv"), parse_dates=["date"]).set_index("date").fit_all
f = f.groupby(f.index.to_period("M")).last()
s = pd.read_csv(os.path.join(RES, "forward_signal_test.csv"), parse_dates=["date"])
s = s[s.h == 36].set_index("date").excess
tgt = pd.concat([fred("DFEDTAR")[:"2008-12-15"], fred("DFEDTARU")["2008-12-16":]])
def direction(x):
    ch = tgt[:x].iloc[-1] - tgt[:x - pd.DateOffset(months=6)].iloc[-1]
    return "Fed cutting" if ch < 0 else ("Fed hiking" if ch > 0 else "Fed on hold")
sc = pd.DataFrame({"forward": f.reindex(s.index.to_period("M")).values, "excess": s.values}, index=s.index).dropna()
sc["fed"] = [direction(x) for x in sc.index]
sc = sc.reset_index().rename(columns={"date": "Month"})
sc["Month"] = sc.Month.dt.strftime("%b %Y")
sc = sc.rename(columns={"forward": "2036-46 real forward at the start, %",
                        "excess": "20y TIPS minus cash over next 3 years, pts a year", "fed": "Fed at the start"})
sc.round(2).to_csv(os.path.join(RES, "chart_signal_scatter.csv"), index=False)
top = sc[sc.iloc[:, 1] >= 2.95]
print(f"Scatter: {len(sc)} months with a 3-year result; at 2.95%+: {len(top)}, "
      + ", ".join(f"{k} {v}" for k, v in top['Fed at the start'].value_counts().items())
      + f"; all beat cash: {(top.iloc[:, 2] > 0).all()}; median {top.iloc[:, 2].median():.1f}")
print(f"  hiking months anywhere in the sample: {(sc['Fed at the start'] == 'Fed hiking').sum()}, "
      f"highest forward among them {sc[sc['Fed at the start'] == 'Fed hiking'].iloc[:, 1].max():.2f}; "
      f"their 3-year result median {sc[sc['Fed at the start'] == 'Fed hiking'].iloc[:, 2].median():+.1f}, "
      f"beat cash {(sc[sc['Fed at the start'] == 'Fed hiking'].iloc[:, 2] > 0).mean()*100:.0f}%")
