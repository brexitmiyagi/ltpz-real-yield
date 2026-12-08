# How much of the TIPS discount is liquidity? Two measures from the Treasury's own end-of-day prices
# (FedInvest), every month-end since April 2003.
# 1. Noise: fit a smooth real yield curve through every TIPS with 3 to 30 years left and measure how far
#    individual bonds sit from it (root mean square, bp). When arbitrage capital is short, yields scatter.
#    (The same idea as the "noise" measure Hu, Pan and Wang built for nominal Treasuries.)
#    Plain Nelson-Siegel throughout, because early years have too few bonds for a 6-parameter curve.
# 2. New-issue premium: how far the most recently auctioned 10-year TIPS sits from the curve (negative = rich).
# Then: does the Cleveland gap move with these liquidity measures, and how much of today's gap do they explain?
import os
import datetime as dt
import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.optimize import least_squares
from common import DATA, RESULTS


def _back(d):
    m = d.month - 6
    return dt.date(d.year - 1, m + 12, d.day) if m <= 0 else dt.date(d.year, m, d.day)


def price(y, c, mat, settle):
    dates, d = [], mat
    while d > settle:
        dates.append(d)
        d = _back(d)
    prev, dates = d, sorted(dates)
    w = (dates[0] - settle).days / (dates[0] - prev).days
    pv = sum((c / 2 + (100 if x == mat else 0)) / (1 + y / 2) ** (i + w) for i, x in enumerate(dates))
    return pv - c / 2 * (settle - prev).days / (dates[0] - prev).days


def ytm(p, c, mat, settle):
    lo, hi = -0.06, 0.25
    for _ in range(70):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if price(mid, c, mat, settle) > p else (lo, mid)
    return (lo + hi) / 2


def ns(t, b0, b1, b2, tau):
    x = t / tau
    f = (1 - np.exp(-x)) / x
    return b0 + b1 * f + b2 * (f - np.exp(-x))


px = pd.read_csv(os.path.join(DATA, "other", "fedinvest_tips_prices_history.csv"), parse_dates=["date", "maturity", "first_auction"])
# the file also holds daily prices for March 2020 (used in noise_checks.py); keep only 31 March here
px = px[~((px.date.dt.year == 2020) & (px.date.dt.month == 3) & (px.date.dt.day < 31))]
rows, onr = [], []
for d, g in px.groupby("date"):
    settle = d.date()
    g = g.copy()
    g["years"] = (g.maturity - d).dt.days / 365.25
    g = g[(g.years > 3) & (g.years <= 30.5)]
    if len(g) < 8:
        continue
    g["y"] = [ytm(r.eod, r.coupon, r.maturity.date(), settle) * 100 for _, r in g.iterrows()]
    best = None
    for x0 in ([2, -1, 1, 3], [3, -2, 2, 1], [2, 1, -1, 8], [1, 1, 1, 15], [3, -1, -1, 5]):  # several starts, keep the best fit
        r_ = least_squares(lambda p: ns(g.years.values, *p) - g.y.values, x0=x0,
                           bounds=([-5, -10, -10, 0.3], [10, 10, 10, 30]))
        if best is None or r_.cost < best.cost:
            best = r_
    res = best
    g["resid_bp"] = (g.y - ns(g.years.values, *res.x)) * 100
    rows.append(dict(date=d, bonds=len(g), noise_bp=float(np.sqrt((g.resid_bp ** 2).mean()))))
    ten = g[g.term.str.startswith("10-Year") | g.term.str.startswith("9-Year")]
    ten = ten[ten.first_auction <= d]
    if len(ten):
        newest = ten.sort_values("first_auction").iloc[-1]
        onr.append(dict(date=d, cusip=newest.cusip, new_10y_resid_bp=newest.resid_bp))
n = pd.DataFrame(rows).set_index("date")
o = pd.DataFrame(onr).set_index("date")
out = n.join(o)
out.round(3).to_csv(os.path.join(RESULTS, "tips_noise.csv"))

now = out.iloc[-1]
s = out.noise_bp
print(f"TIPS noise (RMS distance from a Nelson-Siegel curve, bonds with 3-30 years left), {out.index[0]:%b %Y} to {out.index[-1]:%d %b %Y}, {len(out)} dates")
print(f"  now {now.noise_bp:.1f} bp ({int(now.bonds)} bonds); median {s.median():.1f}; percentile {(s < now.noise_bp).mean()*100:.0f}; "
      f"max {s.max():.1f} ({s.idxmax():%b %Y})")
for y in (2003, 2005, 2008, 2009, 2012, 2016, 2019, 2020, 2022, 2024, 2025):
    v = s[s.index.year == y]
    if len(v):
        print(f"    {y}: average {v.mean():.1f} bp")
r = out.new_10y_resid_bp.dropna()
print(f"Newest 10-year TIPS against the curve (negative = rich): now {r.iloc[-1]:+.1f} bp; median since {r.index[0]:%Y} {r.median():+.1f}; "
      f"percentile {(r < r.iloc[-1]).mean()*100:.0f}")

# does the Cleveland gap move with liquidity?
gap = pd.read_csv(os.path.join(RESULTS, "tips_vs_cleveland_model.csv"), index_col=0, parse_dates=True).breakeven_gap
m = out.copy()
m.index = m.index.to_period("M").to_timestamp()
m = m[~m.index.duplicated(keep="last")]
j = pd.concat([gap, m.noise_bp, m.new_10y_resid_bp], axis=1).dropna()
j.columns = ["gap", "noise", "newprem"]
print(f"\nCleveland gap vs TIPS noise, monthly, {j.index[0]:%b %Y}-{j.index[-1]:%b %Y} (n={len(j)}): corr levels {j.gap.corr(j.noise):.2f}, "
      f"corr 3-month changes {j.diff(3).dropna().gap.corr(j.diff(3).dropna().noise):.2f}")
fit = j[: "2025-12-31"]
reg = sm.OLS(fit.gap, sm.add_constant(fit.noise)).fit(cov_type="HAC", cov_kwds=dict(maxlags=12))
pred_now = reg.params.iloc[0] + reg.params.iloc[1] * j.noise.iloc[-1]
print(f"  gap = {reg.params.iloc[0]:.2f} + {reg.params.iloc[1]:.3f} x noise (t {reg.tvalues.iloc[1]:.1f}, R2 {reg.rsquared:.2f}, fit to Dec 2025)")
print(f"  at today's noise ({j.noise.iloc[-1]:.1f} bp) that predicts a gap of {pred_now:.2f}; actual {j.gap.iloc[-1]:.2f} ({j.index[-1]:%b %Y}); "
      f"unexplained by liquidity {j.gap.iloc[-1] - pred_now:+.2f}")
for lab, a, b in [("2008-09 crisis", "2008-09", "2009-06"), ("2015-16", "2015-09", "2016-03"), ("now", "2026-10", "2026-11")]:
    w = j.loc[a:b]
    print(f"  {lab}: gap averaged {w.gap.mean():.2f}, noise {w.noise.mean():.1f} bp")

# within the wide-gap months of the realised-inflation test, did CPI beat the breakeven when liquidity was normal?
noise_m = m.noise_bp
for h in (10, 5):
    w = pd.read_csv(os.path.join(RESULTS, f"who_was_right_{h}y.csv"), index_col=0, parse_dates=True)
    cut = "2009-12-01" if h == 10 else "2014-12-01"
    w = w[(w.index <= cut) & (w.spread >= 0.3)].join(noise_m.rename("noise"), how="left")
    calm = w[w.noise < 8]
    stress = w[w.noise >= 8]
    print(f"{h}-year pre-2020 wide-gap months: calm TIPS market (noise under 8 bp) {len(calm)} months, CPI beat the breakeven in "
          f"{calm.beat.mean()*100 if len(calm) else float('nan'):.0f}%; stressed {len(stress)} months, {stress.beat.mean()*100 if len(stress) else float('nan'):.0f}%"
          f"; calm-month years {sorted(set(calm.index.year))}")
