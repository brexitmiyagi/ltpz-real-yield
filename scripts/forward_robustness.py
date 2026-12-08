# Is the 2036-2046 real forward real, or a curve-fitting artefact? Three versions:
#   1. fit_all:   the fitted curve through every TIPS (curve_params_base.csv)
#   2. fit_nogap: the same fit with the bonds that pin the 10-14 year stretch removed
#                 (curve_params_nogap.csv: no bonds with 9.5-14.5 years left, none maturing 2036-2040)
#   3. two_bond:  no curve at all. Take the TIPS nearest 10 years and nearest 20 years to maturity,
#                 and back out the forward between their Macaulay durations:
#                 f = (y2*D2 - y1*D1) / (D2 - D1). Today that pair is July 2036 and February 2046.
# Then: what happened after the forward was in its top tenth (signal test), and how much of the
# 2025-26 rise lines up with the ACM model's expected-rate path versus its term premium.
import os
import datetime as dt
import numpy as np
import pandas as pd
from common import DATA, RESULTS, fred
from curve_lib import zero, flows, params

base = pd.read_csv(os.path.join(RESULTS, "curve_params_base.csv"), index_col=0, parse_dates=True)
nogap = pd.read_csv(os.path.join(RESULTS, "curve_params_nogap.csv"), index_col=0, parse_dates=True)

def z(row, t):
    return zero(np.array([t], dtype=float), params(row))[0] * 100

def fwd(row, a, b):
    return (b * z(row, b) - a * z(row, a)) / (b - a)

out = pd.DataFrame(index=base.index)
out["fit_all"] = [fwd(r, 10, 20) for _, r in base.iterrows()]
out["fit_nogap"] = pd.Series([fwd(r, 10, 20) for _, r in nogap.iterrows()], index=nogap.index)
out["fit_all_20_30"] = [fwd(r, 20, 30) if r.longest >= 28.5 else np.nan for _, r in base.iterrows()]

# two-bond forward from actual bond yields
px = pd.read_csv(os.path.join(DATA, "other", "fedinvest_tips_prices_history.csv"), parse_dates=["date", "maturity"])
px = px[~((px.date.dt.year == 2020) & (px.date.dt.month == 3) & (px.date.dt.day < 31))]

def ytm_mac(clean, c, mat, settle):
    t, cf, ai = flows(c, mat, settle)
    dirty = clean + ai
    lo, hi = -0.06, 0.25
    for _ in range(80):
        mid = (lo + hi) / 2
        pv = (cf / (1 + mid / 2) ** (2 * t)).sum()
        lo, hi = (mid, hi) if pv > dirty else (lo, mid)
    y = (lo + hi) / 2
    pv = cf / (1 + y / 2) ** (2 * t)
    return y * 100, (pv * t).sum() / pv.sum()

tb, pairs = {}, {}
for d, g in px.groupby("date"):
    settle = d.date() + dt.timedelta(days=1)
    g = g.assign(yrs=(g.maturity - d).dt.days / 365.25)
    a = g.iloc[(g.yrs - 10).abs().argsort()[:1]].iloc[0]
    b = g.iloc[(g.yrs - 20).abs().argsort()[:1]].iloc[0]
    if abs(a.yrs - 10) > 1.5 or abs(b.yrs - 20) > 1.5:
        continue
    y1, d1 = ytm_mac(a.eod, a.coupon, a.maturity.date(), settle)
    y2, d2 = ytm_mac(b.eod, b.coupon, b.maturity.date(), settle)
    tb[d] = (y2 * d2 - y1 * d1) / (d2 - d1)
    pairs[d] = (a.maturity, b.maturity, d1, d2, y1, y2)
out["two_bond"] = pd.Series(tb)
out.round(4).to_csv(os.path.join(RESULTS, "forward_robustness.csv"))

now = out.index[-1]
a_, b_, d1, d2, y1, y2 = pairs[now]
print(f"2036-46 real forward on {now:%d %b %Y}, three ways:")
for col, lab in (("fit_all", "curve through every TIPS"), ("fit_nogap", "curve without the 9.5-14.5 year bonds"), ("two_bond", "two bonds, no curve")):
    s = out[col].dropna()
    pre = s[s.index < "2026-01-01"]
    print(f"  {lab}: now {s.iloc[-1]:.2f}; median {s.median():.2f}; 2003-07 median {s['2003':'2007'].median():.2f}; "
          f"highest 2003-2025 {pre.max():.2f} ({pre.idxmax():%b %Y}); now above every month 2003-2025: {'yes' if s.iloc[-1] > pre.max() else 'no'}")
print(f"  two-bond pair now: {a_:%b %Y} (yield {y1:.2f}, duration {d1:.1f}) and {b_:%b %Y} (yield {y2:.2f}, duration {d2:.1f})")
print(f"  largest gap between the three versions now: {out.loc[now, ['fit_all', 'fit_nogap', 'two_bond']].max() - out.loc[now, ['fit_all', 'fit_nogap', 'two_bond']].min():.2f}")

# normal gap between the forward and neutral: HLW r* in CPI terms (CPI minus PCE from SPF, 0.26 now)
hlw = pd.read_excel(os.path.join(DATA, "other", "hlw_rstar_estimates.xlsx"), "HLW Estimates", header=None).iloc[6:, [0, 10]].dropna()
hlw = pd.Series(hlw[10].astype(float).values, index=pd.to_datetime(hlw[0]))
fq = out.fit_all.resample("QE").mean()
hq = hlw.copy(); hq.index = hq.index.to_period("Q").to_timestamp("Q")
gap = (fq - (hq - 0.26)).dropna()
print(f"Forward minus HLW neutral (CPI terms), quarterly {gap.index[0]:%Y}-{gap.index[-1]:%Y}: median {gap.median():.2f}; latest {gap.iloc[-1]:.2f} "
      f"({gap.index[-1]:%Y} Q{(gap.index[-1].month-1)//3+1}); 2003-07 median {gap['2003':'2007'].median():.2f}")

# signal test: after months in the top tenth of the forward, what did the 20-year real zero do,
# and what did a 20-year real zero-coupon TIPS earn over cash (3-month bill less CPI inflation)?
mon = base.resample("ME").last().dropna(subset=["p0"])
f = pd.Series([fwd(r, 10, 20) for _, r in mon.iterrows()], index=mon.index)
cut = f.quantile(0.9)
bill = fred("DTB3").resample("ME").mean()
cpi = fred("CPIAUCNS"); cpi.index = cpi.index + pd.offsets.MonthEnd(0)
res = []
for i, d in enumerate(mon.index):
    for h in (12, 36, 60):
        if i + h >= len(mon):
            continue
        e = mon.index[i + h]
        if (e - d).days > h * 31 + 40:
            continue
        r0, r1 = mon.loc[d], mon.loc[e]
        zr = np.exp(z(r0, 20) / 100 * 20 - z(r1, 20 - h / 12) / 100 * (20 - h / 12)) - 1
        b = bill[d:e].iloc[1:]
        cash = np.prod(1 + b.values / 1200) / (cpi.asof(e) / cpi.asof(d)) - 1
        ann = lambda x: ((1 + x) ** (12 / h) - 1) * 100
        res.append(dict(date=d, h=h, top=f[d] >= cut, dz20=z(r1, 20) - z(r0, 20), excess=ann(zr) - ann(cash)))
r = pd.DataFrame(res)
print(f"\nSignal test: top tenth of the 2036-46 forward is {cut:.2f} or higher ({(f >= cut).sum()} of {len(f)} months; "
      f"years {sorted(set(f[f >= cut].index.year))})")
for h in (12, 36, 60):
    t_, a_ = r[(r.h == h) & r.top], r[r.h == h]
    if len(t_):
        print(f"  {h//12} year{'s' if h > 12 else ''} after: {len(t_)} top-tenth starts (years {sorted(set(t_.date.dt.year))}); 20y real yield median change {t_.dz20.median():+.2f} "
              f"(all months {a_.dz20.median():+.2f}); 20y TIPS minus cash, a year, median {t_.excess.median():+.1f} (all months {a_.excess.median():+.1f}); "
              f"TIPS beat cash in {(t_.excess > 0).mean()*100:.0f}%")
    else:
        print(f"  {h//12} years after: no top-tenth starts with that much history")
r.to_csv(os.path.join(RESULTS, "forward_signal_test.csv"), index=False)

# the 2025-26 rise: monthly changes in the forward against changes in ACM's expected 10-year rate
# path and its 10-year term premium, fitted 2003-2024, applied to Dec 2024 -> Nov 2026
acm = pd.read_excel(os.path.join(DATA, "other", "acm_term_premium.xls"))
acm.index = pd.to_datetime(acm.DATE, format="%d-%b-%Y") + pd.offsets.MonthEnd(0)
fm = f.copy(); fm.index = fm.index + pd.offsets.MonthEnd(0)
x = pd.DataFrame({"f": fm, "rn": acm.ACMRNY10, "tp": acm.ACMTP10}).dropna()
dx = x.diff().dropna()
fit_ = dx[dx.index <= "2024-12-31"]
import statsmodels.api as sm
m = sm.OLS(fit_.f, sm.add_constant(fit_[["rn", "tp"]])).fit()
a0, a1 = pd.Timestamp("2024-12-31"), x.index[-1]
ch = x.loc[a1] - x.loc[a0]
print(f"\nForward change {a0:%b %Y} -> {a1:%b %Y}: {ch.f:+.2f}; ACM expected-rate path {ch.rn:+.2f}, ACM term premium {ch.tp:+.2f}")
print(f"  monthly fit 2003-2024: forward change = {m.params['rn']:.2f} x path + {m.params['tp']:.2f} x term premium (R2 {m.rsquared:.2f})")
print(f"  explained: path {m.params['rn']*ch.rn:+.2f}, term premium {m.params['tp']*ch.tp:+.2f}, left over {ch.f - m.params['rn']*ch.rn - m.params['tp']*ch.tp - m.params['const']*len(x.loc[a0:a1].iloc[1:]):+.2f}")
tb_ = out.two_bond.dropna()
ex = tb_[(tb_.index < "2026-01-01") & ~((tb_.index >= "2008-09-01") & (tb_.index <= "2009-06-30"))]
print(f"\nTwo-bond version outside the Sep 2008-Jun 2009 crisis months: highest 2003-2025 {ex.max():.2f} ({ex.idxmax():%b %Y}); now above it: {'yes' if tb_.iloc[-1] > ex.max() else 'no'}")
crisis = tb_["2008-09":"2009-06"]
print(f"  crisis months above today's {tb_.iloc[-1]:.2f}: {', '.join(f'{i:%b %Y} {v:.2f}' for i, v in crisis[crisis > tb_.iloc[-1]].items())}")

# was the 2025-26 rise real-specific? nominal 10-20 forward from FRED par yields over the same window
def mdur(y, n):
    k = int(n * 2); cf = [(y / 2) / (1 + y / 200) ** i for i in range(1, k + 1)]; cf[-1] += 100 / (1 + y / 200) ** k
    return sum(i / 2 * v for i, v in enumerate(cf, 1)) / sum(cf) / (1 + y / 200)
def pf(y1, y2):
    d1, d2 = mdur(y1, 10), mdur(y2, 20)
    return (d2 * y2 - d1 * y1) / (d2 - d1)
n10, n20 = fred("DGS10").resample("ME").mean(), fred("DGS20").resample("ME").mean()
nf = pd.Series([pf(a, b) for a, b in zip(n10, n20)], index=n10.index)
print(f"Nominal 10-20 forward (FRED par yields, approximate): Dec 2024 {nf['2024-12'].iloc[0]:.2f} -> Nov 2026 {nf['2026-11'].iloc[0]:.2f} ({nf['2026-11'].iloc[0]-nf['2024-12'].iloc[0]:+.2f}); "
      f"real 10-20 forward {x.loc[a0, 'f']:.2f} -> {x.loc[a1, 'f']:.2f} ({ch.f:+.2f}); implied 10-20 forward breakeven change {nf['2026-11'].iloc[0]-nf['2024-12'].iloc[0]-ch.f:+.2f}")

# Fed direction at each top-tenth start: change in the fed funds target (upper bound after 2008)
# over the previous six months. Easing < 0, hold = 0, hiking > 0.
tgt = pd.concat([fred("DFEDTAR")[:"2008-12-15"], fred("DFEDTARU")["2008-12-16":]])
def direction(d):
    ch = tgt[:d].iloc[-1] - tgt[:d - pd.DateOffset(months=6)].iloc[-1]
    return "easing" if ch < 0 else ("hiking" if ch > 0 else "on hold")
top = f[f >= cut]
dirs = pd.Series({d: direction(d) for d in top.index})
print(f"\nFed direction at the {len(top)} top-tenth months: " + ", ".join(f"{k} {v}" for k, v in dirs.value_counts().items()))
for k in ("easing", "on hold", "hiking"):
    yrs = sorted(set(dirs[dirs == k].index.year))
    if yrs:
        print(f"  {k}: years {yrs}")
r["dir"] = r.date.map(lambda d: dirs.get(d, None))
for h in (12, 36, 60):
    for k in ("easing", "on hold"):
        t_ = r[(r.h == h) & r.top & (r.dir == k)]
        if len(t_):
            print(f"  {h//12}y after, {k}: {len(t_)} starts, TIPS beat cash in {(t_.excess > 0).mean()*100:.0f}%, median {t_.excess.median():+.1f} a year")
print(f"  today ({f.index[-1]:%b %Y}): {direction(f.index[-1])}; top-tenth months with the Fed hiking before 2026: {int(((dirs == 'hiking') & (dirs.index < '2026-01-01')).sum())}")
print(f"  top-tenth months before 2026: {int((top.index < '2026-01-01').sum())}; in 2026: {int((top.index >= '2026-01-01').sum())}")
print(f"  series start: fit {out.fit_all.dropna().index[0]:%b %Y}, nogap {out.fit_nogap.dropna().index[0]:%b %Y}, two-bond {out.two_bond.dropna().index[0]:%b %Y}")
for col in ("fit_all", "two_bond"):
    s26 = out[col]["2026"].dropna()
    print(f"  2026 high, {col}: {s26.max():.2f} ({s26.idxmax():%b %Y}); months in 2026 above today: {', '.join(f'{i:%b} {v:.2f}' for i, v in s26[s26 > s26.iloc[-1]].items())}")
