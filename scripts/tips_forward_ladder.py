# Two numbers built from the Treasury's own TIPS prices (FedInvest, every month-end since 2003):
# 1. The real forward rate for 2046-2056: what the TIPS curve charges for a 10-year real loan that
#    starts 20 years from now. If it sits far above any estimate of the neutral real rate, that is
#    where the excess yield lives.
# 2. The TIPS-ladder income rate: the real income per $100 a year that a ladder of TIPS maturing
#    every year for 30 (or 20) years buys today. A retiree's locked-in, inflation-proof withdrawal rate.
# Method: fit a smooth real discount curve (Nelson-Siegel, Svensson once there are enough bonds)
# directly to clean prices of every TIPS with 1.5 years or more left, errors weighted by 1/duration so
# they behave like yield errors. Continuous compounding on the curve. Prices are real (per 100 of
# unadjusted principal), so the curve is a real curve.
import os
import datetime as dt
import numpy as np
import pandas as pd
from scipy.optimize import least_squares
from common import DATA, RESULTS, fred


def _back(d):
    m = d.month - 6
    return dt.date(d.year - 1, m + 12, d.day) if m <= 0 else dt.date(d.year, m, d.day)


def flows(c, mat, settle):
    dates, d = [], mat
    while d > settle:
        dates.append(d)
        d = _back(d)
    prev = d
    dates = sorted(dates)
    t = np.array([(x - settle).days / 365.25 for x in dates])
    cf = np.array([c / 2 + (100 if x == mat else 0) for x in dates])
    ai = c / 2 * (settle - prev).days / (dates[0] - prev).days
    return t, cf, ai


def zero(t, p):
    t = np.maximum(t, 1e-4)
    b0, b1, b2, l1 = p[:4]
    x1 = t / l1
    f1 = (1 - np.exp(-x1)) / x1
    z = b0 + b1 * f1 + b2 * (f1 - np.exp(-x1))
    if len(p) == 6:
        b3, l2 = p[4:]
        x2 = t / l2
        f2 = (1 - np.exp(-x2)) / x2
        z = z + b3 * (f2 - np.exp(-x2))
    return z


def fit(bonds):
    def resid(p):
        out = []
        for t, cf, ai, clean, dur in bonds:
            model = (cf * np.exp(-zero(t, p) * t)).sum() - ai
            out.append((model - clean) / max(dur, 0.5))
        return np.array(out)
    best = None
    starts = [[0.02, -0.01, 0.0, 2.0], [0.01, 0.01, -0.01, 5.0], [0.03, -0.02, 0.02, 1.0]]
    six = len(bonds) >= 15
    for s in starts:
        s = s + ([0.0, 10.0] if six else [])
        lo = [-0.1, -0.2, -0.3, 0.3] + ([-0.3, 3.0] if six else [])
        hi = [0.15, 0.2, 0.3, 30.0] + ([0.3, 40.0] if six else [])
        try:
            r = least_squares(resid, s, bounds=(lo, hi))
        except Exception:
            continue
        if best is None or r.cost < best.cost:
            best = r
    return best.x, np.sqrt(np.mean(best.fun ** 2)) * 1e4  # rms error, bp of yield


px = pd.read_csv(os.path.join(DATA, "other", "fedinvest_tips_prices_history.csv"), parse_dates=["date", "maturity"])
px = px[~((px.date.dt.year == 2020) & (px.date.dt.month == 3) & (px.date.dt.day < 31))]
rows = []
for d, g in px.groupby("date"):
    settle = d.date() + dt.timedelta(days=1)
    g = g[(g.maturity - d).dt.days / 365.25 >= 1.5]
    if len(g) < 6:
        continue
    bonds = []
    for _, r in g.iterrows():
        t, cf, ai = flows(r.coupon, r.maturity.date(), settle)
        pv = cf * np.exp(-0.02 * t)
        bonds.append((t, cf, ai, r.eod, (pv * t).sum() / pv.sum()))
    p, rms = fit(bonds)
    longest = max(b[0][-1] for b in bonds)
    k = np.arange(1, 31)
    df = np.exp(-zero(k, p) * k)
    row = dict(date=d, bonds=len(bonds), longest=longest, rms_bp=rms,
               z5=zero(5.0, p) * 100, z10=zero(10.0, p) * 100, z20=zero(20.0, p) * 100, z30=zero(30.0, p) * 100)
    row["fwd_10_20"] = (20 * row["z20"] - 10 * row["z10"]) / 10
    row["fwd_20_30"] = (30 * row["z30"] - 20 * row["z20"]) / 10 if longest >= 28.5 else np.nan
    row["ladder20"] = 100 / df[:20].sum() if longest >= 19 else np.nan
    row["ladder30"] = 100 / df.sum() if longest >= 28.5 else np.nan
    rows.append(row)
x = pd.DataFrame(rows).set_index("date")
x.round(4).to_csv(os.path.join(RESULTS, "tips_forward_ladder.csv"))

now = x.iloc[-1]
print(f"Fitted real curve, {x.index[0]:%b %Y} to {x.index[-1]:%d %b %Y} ({len(x)} dates); fit error now {now.rms_bp/100:.1f} bp of yield, median {x.rms_bp.median()/100:.1f}")
print(f"  now: zero 5y {now.z5:.2f}, 10y {now.z10:.2f}, 20y {now.z20:.2f}, 30y {now.z30:.2f} (continuous)")
for col, lab in (("fwd_20_30", "real forward 2046-2056 (20y to 30y)"), ("fwd_10_20", "real forward 10y to 20y")):
    s = x[col].dropna()
    print(f"  {lab}: now {s.iloc[-1]:.2f}; median {s.median():.2f} ({s.index[0]:%Y}-); percentile {(s <= s.iloc[-1]).mean()*100:.0f}; "
          f"previous high {s.iloc[:-1].max():.2f} ({s.iloc[:-1].idxmax():%b %Y}); last at or above now before 2026: "
          f"{s[(s >= s.iloc[-1]) & (s.index < '2026-01-01')].index.max():%b %Y}" if (s[(s >= s.iloc[-1]) & (s.index < '2026-01-01')]).any()
          else f"  {lab}: now {s.iloc[-1]:.2f}; median {s.median():.2f} ({s.index[0]:%Y}-); percentile {(s <= s.iloc[-1]).mean()*100:.0f}; never this high before 2026 in this sample")
for col, n in (("ladder30", 30), ("ladder20", 20)):
    s = x[col].dropna()
    hi = s[s.index < "2026-01-01"]
    print(f"  {n}-year TIPS ladder, real income per $100 a year: now {s.iloc[-1]:.2f}; low {s.min():.2f} ({s.idxmin():%b %Y}); "
          f"median {s.median():.2f}; highest before 2026 {hi.max():.2f} ({hi.idxmax():%b %Y}); start of 2026 {s['2025-12'].iloc[-1]:.2f}; "
          f"sample from {s.index[0]:%b %Y}")
# cross-check against FRED constant-maturity par yields, and the nominal forward from the same approximation
def mdur(y, n):
    k = int(n * 2); cf = [(y / 2) / (1 + y / 200) ** i for i in range(1, k + 1)]; cf[-1] += 100 / (1 + y / 200) ** k
    return sum(i / 2 * v for i, v in enumerate(cf, 1)) / sum(cf) / (1 + y / 200)
def par_fwd(y20, y30):
    d20, d30 = mdur(y20, 20), mdur(y30, 30)
    return (d30 * y30 - d20 * y20) / (d30 - d20)
day = x.index[-1]
r20, r30 = fred("DFII20")[:day].iloc[-1], fred("DFII30")[:day].iloc[-1]
n20, n30 = fred("DGS20")[:day].iloc[-1], fred("DGS30")[:day].iloc[-1]
rf, nf = par_fwd(r20, r30), par_fwd(n20, n30)
print(f"  FRED constant-maturity par yields on {day:%d %b %Y} (the 20-year point is interpolated and sits below actual 19-21 year TIPS): real 20y {r20:.2f}, 30y {r30:.2f} -> 20-30 forward about {rf:.2f}; "
      f"nominal 20y {n20:.2f}, 30y {n30:.2f} -> {nf:.2f}; forward breakeven 2046-56 about {nf - rf:.2f}")
s30 = x.ladder30.dropna()
pre = s30["2010":"2025"]
print(f"  30-year ladder, 2010-2025: high {pre.max():.2f} ({pre.idxmax():%b %Y}), low {pre.min():.2f}; 2026 high {s30['2026'].max():.2f} ({s30['2026'].idxmax():%b %Y})")
f = x.fwd_10_20
print(f"  real forward 10y-20y (2036-2046): 2003-2007 median {f['2003':'2007'].median():.2f}; 2010-2025 high {f['2010':'2025'].max():.2f} ({f['2010':'2025'].idxmax():%b %Y}); 2003-2009 high {f['2003':'2009'].max():.2f} ({f['2003':'2009'].idxmax():%b %Y})")
