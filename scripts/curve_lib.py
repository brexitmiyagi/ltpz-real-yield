# Shared curve-fitting code for tips_forward_ladder.py and forward_robustness.py.
# (Originally in tips_forward_ladder.py.) Two numbers built from the Treasury's own TIPS prices (FedInvest, every month-end since 2003):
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




def curve_history(exclude=None, min_years=1.5):
    """Fit the real curve at every month-end. exclude(years_left_array) -> bool mask of bonds to drop.
    Returns a DataFrame of fitted parameters (b0, b1, b2, l1[, b3, l2]) plus bonds, longest, rms (bp)."""
    px = pd.read_csv(os.path.join(DATA, "other", "fedinvest_tips_prices_history.csv"), parse_dates=["date", "maturity"])
    px = px[~((px.date.dt.year == 2020) & (px.date.dt.month == 3) & (px.date.dt.day < 31))]
    out = []
    for d, g in px.groupby("date"):
        settle = d.date() + dt.timedelta(days=1)
        yrs = (g.maturity - d).dt.days / 365.25
        g = g[yrs >= min_years]
        yrs = yrs[yrs >= min_years]
        if exclude is not None:
            g = g[~exclude(yrs.values, g.maturity.dt.year.values)]
        if len(g) < 6:
            continue
        bonds = []
        for _, r in g.iterrows():
            t, cf, ai = flows(r.coupon, r.maturity.date(), settle)
            pv = cf * np.exp(-0.02 * t)
            bonds.append((t, cf, ai, r.eod, (pv * t).sum() / pv.sum()))
        p, rms = fit(bonds)
        row = dict(date=d, bonds=len(bonds), longest=max(b[0][-1] for b in bonds), rms_bp=rms / 100)
        for i, v in enumerate(p):
            row[f"p{i}"] = v
        out.append(row)
    return pd.DataFrame(out).set_index("date")


def params(row):
    p = [row[f"p{i}"] for i in range(6) if f"p{i}" in row and pd.notna(row[f"p{i}"])]
    return np.array(p)
