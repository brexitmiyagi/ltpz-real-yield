# Which TIPS sit off the curve, and are the ones the Fed owns most of expensive?
# Prices: the Treasury's end-of-day prices for every TIPS (FedInvest), month-ends since Dec 2023
# plus 1-4 Dec 2026. They are clean real prices per 100 of inflation-adjusted principal.
# Fed share of each bond: NY Fed SOMA, the Wednesday on or before each month-end.
# I fit a Nelson-Siegel curve through every TIPS with more than 3 years left (the short end is
# distorted by CPI seasonality), and call a bond cheap when its real yield is above the curve.
import os
import datetime as dt
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy.optimize import least_squares
from common import DATA, RESULTS


def _back(d):
    m = d.month - 6
    return dt.date(d.year - 1, m + 12, d.day) if m <= 0 else dt.date(d.year, m, d.day)


def price(y, c, mat, settle):
    prev, dates, d = None, [], mat
    while d > settle:
        dates.append(d)
        d = _back(d)
    prev, dates = d, sorted(dates)
    w = (dates[0] - settle).days / (dates[0] - prev).days
    pv = sum((c / 2 + (100 if x == mat else 0)) / (1 + y / 2) ** (i + w) for i, x in enumerate(dates))
    return pv - c / 2 * (settle - prev).days / (dates[0] - prev).days


def ytm(p, c, mat, settle):
    lo, hi = -0.05, 0.25
    for _ in range(80):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if price(mid, c, mat, settle) > p else (lo, mid)
    return (lo + hi) / 2


def ns(t, b0, b1, b2, tau):
    x = t / tau
    f = (1 - np.exp(-x)) / x
    return b0 + b1 * f + b2 * (f - np.exp(-x))


def svensson(t, b0, b1, b2, b3, t1, t2):
    # Nelson-Siegel plus a second hump; the plain version leaves a wave in the long end
    x1, x2 = t / t1, t / t2
    f1, f2 = (1 - np.exp(-x1)) / x1, (1 - np.exp(-x2)) / x2
    return b0 + b1 * f1 + b2 * (f1 - np.exp(-x1)) + b3 * (f2 - np.exp(-x2))


px = pd.read_csv(os.path.join(DATA, "other", "fedinvest_tips_prices.csv"), parse_dates=["date", "maturity"])
soma = pd.read_csv(os.path.join(DATA, "other", "soma_tips_monthly.csv"), parse_dates=["asof"])
base = pd.read_csv(os.path.join(DATA, "other", "tips_reference_cpi_dated_date.csv")).set_index("cusip").ref_cpi_on_dated_date
mspd = pd.read_csv(os.path.join(DATA, "other", "mspd_table3_2026-10-31.csv"))

rows = []
for d, g in px.groupby("date"):
    settle = d.date()
    s = soma[soma["asof"] <= d]
    s = s[s["asof"] == s["asof"].max()].set_index("cusip").pct_outstanding
    for _, r in g.iterrows():
        mat = r.maturity.date()
        yrs = (mat - settle).days / 365.25
        if yrs < 1:
            continue
        rows.append(dict(date=d, cusip=r.cusip, coupon=r.coupon, maturity=mat, years=yrs, price=r.eod,
                         real_yield=ytm(r.eod, r.coupon, mat, settle) * 100, fed_share=float(s.get(r.cusip, 0.0)) * 100))
df = pd.DataFrame(rows)

out = []
for d, g in df.groupby("date"):
    fit_set = g[g.years > 3]
    r0 = least_squares(lambda p: ns(fit_set.years.values, *p) - fit_set.real_yield.values,
                       x0=[3, -1, 1, 3], bounds=([-5, -10, -10, 0.3], [10, 10, 10, 30]))
    res = least_squares(lambda p: svensson(fit_set.years.values, *p) - fit_set.real_yield.values,
                        x0=[3, -1, 1, 1, 2, 10], bounds=([-5, -10, -10, -10, 0.3, 3], [10, 10, 10, 10, 15, 40]))
    g = g.copy()
    g["off_curve_ns_bp"] = (g.real_yield - ns(g.years.values, *r0.x)) * 100
    g["fitted"] = svensson(g.years.values, *res.x)
    g["off_curve_bp"] = (g.real_yield - g.fitted) * 100
    out.append(g)
df = pd.concat(out)
df.round(4).to_csv(os.path.join(RESULTS, "tips_curve_residuals.csv"), index=False)
# FedInvest marks vs LTPZ's own N-PORT marks at 30 Sep: a uniform ~0.3 point gap, same ranking


# 4 Dec 2026, long end
now = df[df.date == df.date.max()].copy()
ltpz = set(pd.read_csv(os.path.join(RESULTS, "ltpz_holdings_2026-09-30.csv")).maturity.str[:10])
long = now[now.years > 14].sort_values("maturity")
print(f"Svensson fit through {len(now[now.years>3])} TIPS on {now.date.max():%d %b %Y}; "
      f"fit error (sd of residuals) {now[now.years>3].off_curve_bp.std():.1f} bp")
print("Long TIPS: real yield, off the curve (bp, + = cheap), Fed share of the bond")
for _, r in long.iterrows():
    tag = "LTPZ" if str(r.maturity) in ltpz else "    "
    print(f"  {tag} {r.maturity}  {r.coupon:5.3f}%  price {r.price:6.2f}  yield {r.real_yield:.2f}%  "
          f"off curve {r.off_curve_bp:+5.1f} (plain Nelson-Siegel {r.off_curve_ns_bp:+5.1f})  Fed {r.fed_share:4.1f}%")
lsv = now[now.years > 14].off_curve_bp
print(f"  long bonds, Svensson: every one within {lsv.abs().max():.1f} bp of the curve; plain Nelson-Siegel leaves a wave "
      f"from {now[now.years>14].off_curve_ns_bp.max():+.1f} to {now[now.years>14].off_curve_ns_bp.min():+.1f}")

# the two Fed-heavy bonds against their neighbours, every month-end
print("\n2046 and 2048 against the average of their neighbours (2045/2047 and 2047/2049), bp, + = yields less (rich)")
key = {}
for y in (2045, 2046, 2047, 2048, 2049):
    key[y] = df[pd.to_datetime(df.maturity).dt.year.eq(y) & (pd.to_datetime(df.maturity).dt.month == 2)].set_index("date").real_yield
k = pd.DataFrame(key).dropna()
rich46 = ((k[2045] + k[2047]) / 2 - k[2046]) * 100
rich48 = ((k[2047] + k[2049]) / 2 - k[2048]) * 100
for lab, s in [("2046", rich46), ("2048", rich48)]:
    print(f"  {lab}: now {s.iloc[-1]:+.1f}; average over {len(s)} dates {s.mean():+.1f}; richer than neighbours on {(s>0).mean()*100:.0f}% of dates")
fed = df[df.date == df.date.max()].set_index(pd.to_datetime(df[df.date == df.date.max()].maturity).dt.year)
print(f"  Fed share now: 2045 {fed.loc[2045,'fed_share']:.1f}%, 2046 {fed.loc[2046,'fed_share']:.1f}%, 2047 {fed.loc[2047,'fed_share']:.1f}%, "
      f"2048 {fed.loc[2048,'fed_share']:.1f}%, 2049 {fed.loc[2049,'fed_share']:.1f}%")

# pooled: does Fed share explain off-curve yield among bonds with 10+ years, holding date, coupon and price level fixed?
L = df[df.years > 10].copy()
L["ratio"] = L.cusip.map(base)
L["low_price"] = (L.price < 60).astype(int)
L["d"] = L.date.dt.strftime("%Y-%m-%d")
m = smf.ols("off_curve_bp ~ fed_share + coupon + C(d)", data=L).fit(cov_type="cluster", cov_kwds={"groups": L.cusip})
print(f"\nPooled, TIPS with 10+ years, {L.d.nunique()} dates, {L.cusip.nunique()} bonds: off-curve bp on Fed share (%)")
print(f"  {m.params['fed_share']*10:+.2f} bp per 10 points of Fed ownership (t {m.tvalues['fed_share']:.1f}, clustered by bond); "
      f"coupon {m.params['coupon']:+.2f} bp per 1% (t {m.tvalues['coupon']:.1f})")
m2 = smf.ols("off_curve_bp ~ fed_share + coupon + price + C(d)", data=L).fit(cov_type="cluster", cov_kwds={"groups": L.cusip})
print(f"  adding price level: {m2.params['fed_share']*10:+.2f} bp per 10 points (t {m2.tvalues['fed_share']:.1f})")
# within-bond: when the Fed's share of a bond changes, does the bond richen?
m3 = smf.ols("off_curve_bp ~ fed_share + C(cusip) + C(d)", data=L).fit(cov_type="cluster", cov_kwds={"groups": L.cusip})
print(f"  within the same bond over time: {m3.params['fed_share']*10:+.2f} bp per 10 points (t {m3.tvalues['fed_share']:.1f})")

# LTPZ's weighted position on the curve
h = pd.read_csv(os.path.join(RESULTS, "ltpz_holdings_2026-09-30.csv"))
h["mat"] = h.maturity.str[:10]
w = h.set_index("mat").weight_pct
lz = long.set_index(long.maturity.astype(str))
common = w.index.intersection(lz.index)
print(f"\nLTPZ weighted off-curve position now: {(lz.loc[common,'off_curve_bp']*w[common]).sum()/w[common].sum():+.1f} bp")
cheapest = lz.loc[common].sort_values("off_curve_bp", ascending=False).head(3)
richest = lz.loc[common].sort_values("off_curve_bp").head(3)
print("  cheapest LTPZ bonds: " + ", ".join(f"{i[:4]} {r.off_curve_bp:+.1f}" for i, r in cheapest.iterrows()))
print("  richest LTPZ bonds: " + ", ".join(f"{i[:4]} {r.off_curve_bp:+.1f}" for i, r in richest.iterrows()))
