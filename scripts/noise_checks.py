# Checks on the TIPS noise index (tips_noise.py), and the same measure for nominal Treasuries.
# 1. Does it spike when it should? March 2020 day by day, against month-ends.
# 2. Is it just tracking how many bonds there are? Correlation with bond count, and a version
#    restricted to a fixed maturity band (5 to 25 years left).
# 3. Nominal notes and bonds (issued from 1985, so no callable bonds), quarter-ends since 2003:
#    if nominals are calm too, arbitrage capital isn't scarce anywhere.
import os
import datetime as dt
import numpy as np
import pandas as pd
from scipy.optimize import least_squares, brentq
from common import DATA, RESULTS


import calendar


def _back(d, eom):
    y, m = (d.year - 1, d.month + 6) if d.month <= 6 else (d.year, d.month - 6)
    last = calendar.monthrange(y, m)[1]
    return dt.date(y, m, last if eom else min(d.day, last))


def flows(c, mat, settle):
    # notes that mature on a month-end pay on month-ends
    eom = mat.day == calendar.monthrange(mat.year, mat.month)[1]
    dates, d = [], mat
    while d > settle:
        dates.append(d)
        d = _back(d, eom)
    prev, dates = d, sorted(dates)
    w = (dates[0] - settle).days / (dates[0] - prev).days
    t = np.arange(len(dates)) + w
    cf = np.full(len(dates), c / 2)
    cf[-1] += 100
    ai = c / 2 * (settle - prev).days / (dates[0] - prev).days
    return t, cf, ai


def ytm(p, c, mat, settle):
    t, cf, ai = flows(c, mat, settle)
    f = lambda y: (cf / (1 + y / 2) ** t).sum() - ai - p
    try:
        return brentq(f, -0.06, 0.30)
    except ValueError:
        return np.nan


def ns(t, b0, b1, b2, tau):
    x = t / tau
    f = (1 - np.exp(-x)) / x
    return b0 + b1 * f + b2 * (f - np.exp(-x))


def noise(g, lo=3, hi=30.5):
    g = g[(g.years > lo) & (g.years <= hi)].dropna(subset=["y"])
    if len(g) < 8:
        return np.nan, len(g)
    best = None
    for x0 in ([2, -1, 1, 3], [3, -2, 2, 1], [2, 1, -1, 8], [1, 1, 1, 15], [3, -1, -1, 5]):
        r = least_squares(lambda p: ns(g.years.values, *p) - g.y.values, x0=x0, bounds=([-5, -10, -10, 0.3], [15, 15, 15, 30]))
        best = r if best is None or r.cost < best.cost else best
    res = (g.y - ns(g.years.values, *best.x)) * 100
    return float(np.sqrt((res ** 2).mean())), len(g)


def prep(px):
    rows = []
    for d, g in px.groupby("date"):
        g = g.copy()
        g["years"] = (g.maturity - d).dt.days / 365.25
        g = g[g.years > 1]
        g["y"] = [ytm(r.eod, r.coupon, r.maturity.date(), d.date()) * 100 for _, r in g.iterrows()]
        rows.append((d, g))
    return rows

tp = pd.read_csv(os.path.join(DATA, "other", "fedinvest_tips_prices_history.csv"), parse_dates=["date", "maturity"])
T = prep(tp)
out = []
for d, g in T:
    n_all, c_all = noise(g)
    n_mid, c_mid = noise(g, 5, 25)
    out.append(dict(date=d, noise=n_all, bonds=c_all, noise_5_25=n_mid, bonds_5_25=c_mid))
t = pd.DataFrame(out).set_index("date")
t.round(3).to_csv(os.path.join(RESULTS, "tips_noise_checks.csv"))

print("1. March 2020, TIPS noise by day (bp)")
mar = t.loc["2020-03-01":"2020-03-31"]
print("   " + ", ".join(f"{d:%d %b} {v:.1f}" for d, v in mar.noise.items()))
me = t[~t.index.isin(mar.index[:-1])]
print(f"   peak {mar.noise.max():.1f} on {mar.noise.idxmax():%d %b}; the month-end reading was {mar.noise.iloc[-1]:.1f}")

me = t[(t.index.day >= 25) | (t.index >= "2026-12-01")]
print("\n2. Bond count and a fixed maturity band")
print(f"   corr(noise, number of bonds) {me.noise.corr(me.bonds):+.2f}; bonds {int(me.bonds.min())} to {int(me.bonds.max())}")
print(f"   5-25 year band: corr with the full index {me.noise.corr(me.noise_5_25):.2f}; now {me.noise_5_25.iloc[-1]:.1f} bp, "
      f"median {me.noise_5_25.median():.1f}, percentile {(me.noise_5_25 < me.noise_5_25.iloc[-1]).mean()*100:.0f}, "
      f"Nov 2008 {me.noise_5_25['2008-11'].iloc[0]:.1f}")
early = me[: "2009-12-31"]
late = me["2010-01-01":]
print(f"   with at least 20 bonds (2010 on): median {late.noise.median():.1f} bp, now {me.noise.iloc[-1]:.1f}, percentile {(late.noise < me.noise.iloc[-1]).mean()*100:.0f}")

npx = pd.read_csv(os.path.join(DATA, "other", "fedinvest_nominal_prices_quarterly.csv"), parse_dates=["date", "maturity"])
N = prep(npx)
nout = [dict(date=d, nominal_noise=noise(g)[0], nominal_bonds=noise(g)[1]) for d, g in N]
nn = pd.DataFrame(nout).set_index("date")
nn.round(3).to_csv(os.path.join(RESULTS, "nominal_noise.csv"))
q = nn[(nn.index.day >= 25) | (nn.index >= "2026-12-01")]
q = q[~((q.index.year == 2020) & (q.index.month == 3) & (q.index.day < 31))]
print("\n3. Nominal notes and bonds, same measure, quarter-ends")
print(f"   now {q.nominal_noise.iloc[-1]:.1f} bp ({int(q.nominal_bonds.iloc[-1])} bonds); median since 2003 {q.nominal_noise.median():.1f}; "
      f"percentile {(q.nominal_noise < q.nominal_noise.iloc[-1]).mean()*100:.0f}; max {q.nominal_noise.max():.1f} ({q.nominal_noise.idxmax():%b %Y})")
marn = nn.loc["2020-03-01":"2020-03-31"].nominal_noise
print("   March 2020 by day: " + ", ".join(f"{d:%d %b} {v:.1f}" for d, v in marn.items()))
jt = t.noise.reindex(q.index)
print(f"   corr with TIPS noise at the same quarter-ends: {q.nominal_noise.corr(jt):.2f}")
print("   by year (average of quarter-ends): " + ", ".join(f"{y} {v:.1f}" for y, v in q.nominal_noise.groupby(q.index.year).mean().items()))
