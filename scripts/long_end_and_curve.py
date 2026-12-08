# Three questions about where on the curve the trade sits.
# 1. Fair value at the long end. The Cleveland model publishes expected inflation at every
#    maturity but the risk premium only at 10 years, so I compare like with like: expected
#    inflation minus the breakeven, with no risk premium, at 10, 20 and 30 years.
# 2. The 20-year kink. The 20-year nominal bond has traded cheap to the 10s and 30s for years,
#    which pushes up the 20-year breakeven. How big is that now?
# 3. Curve risk in the switch, and a hedge that matches where LTPZ's bonds sit.
# Plus the out-of-sample test of the gap regression.
import os
import datetime as dt
import numpy as np
import pandas as pd
import statsmodels.api as sm
from common import DATA, RESULTS, fred

ei = pd.read_csv(os.path.join(DATA, "other", "cleveland_expected_inflation.csv"), parse_dates=["Model Output Date"]).set_index("Model Output Date")
ei.columns = [c.strip() for c in ei.columns]
ei = ei * 100

def mavg(s):
    return fred(s).resample("MS").mean()

be = {10: mavg("DGS10") - mavg("DFII10"), 20: mavg("DGS20") - mavg("DFII20"), 30: mavg("DGS30") - mavg("DFII30")}
print("1. Expected inflation (Cleveland) minus the breakeven, no risk premium, monthly averages")
rows = []
for m in (10, 20, 30):
    g = (ei[f"{m} year Expected Inflation"] - be[m]).dropna()
    now = g.iloc[-1]
    prev = g.iloc[:-1]
    lh = prev[prev >= now]
    rows.append(dict(maturity=m, now=now, median=g.median(), pct=(g < now).mean() * 100, since=g.index[0]))
    print(f"  {m}y: {now:.2f} in {g.index[-1]:%b %Y} (EI {ei[f'{m} year Expected Inflation'].iloc[-1]:.2f}, breakeven {be[m].dropna().iloc[-1]:.2f}); "
          f"median since {g.index[0]:%Y} {g.median():.2f}; percentile {(g < now).mean()*100:.0f}; "
          f"last at or above: {lh.index.max():%b %Y}" if len(lh) else f"  {m}y: {now:.2f}, highest in the series since {g.index[0]:%Y}")
pd.DataFrame(rows).round(2).to_csv(os.path.join(RESULTS, "ei_minus_breakeven_by_maturity.csv"), index=False)  # noqa

print("\n2. The 20-year kink, daily, bp: 20y minus the average of 10y and 30y")
d = {k: fred(k) for k in ["DGS10", "DGS20", "DGS30", "DFII10", "DFII20", "DFII30"]}
nk = (d["DGS20"] - (d["DGS10"] + d["DGS30"]) / 2).dropna() * 100
rk = (d["DFII20"] - (d["DFII10"] + d["DFII30"]) / 2).dropna() * 100
bk = (nk - rk).dropna()
for lab, s in [("nominal", nk), ("real (TIPS)", rk), ("breakeven", bk)]:
    s2 = s["2010-02-22":]
    print(f"  {lab:11s}: now {s.iloc[-1]:+5.1f}  median since Feb 2010 {s2.median():+5.1f}  percentile {(s2 < s.iloc[-1]).mean()*100:3.0f}")
be20_now = (d["DGS20"] - d["DFII20"]).dropna().iloc[-1]
be30_now = (d["DGS30"] - d["DFII30"]).dropna().iloc[-1]
be10_now = (d["DGS10"] - d["DFII10"]).dropna().iloc[-1]
excess = bk.iloc[-1] - bk["2010-02-22":].median()
print(f"  breakevens now: 10y {be10_now:.2f}, 20y {be20_now:.2f}, 30y {be30_now:.2f}; 20y kink above its median by {excess:.1f} bp")
print(f"  entry without the kink: 30y alone {be30_now:.2f}; 20y with its median kink {be20_now - excess/100:.2f}; "
      f"average {((be20_now - excess/100) + be30_now)/2:.2f}")

print("\n   Do long breakevens move with the 10-year? 12-month changes, bp (month-end)")
b10 = (fred("DGS10") - fred("DFII10")).resample("ME").last()
b20 = (fred("DGS20") - fred("DFII20")).resample("ME").last()
b30 = (fred("DGS30") - fred("DFII30")).resample("ME").last()
ch = pd.concat([b10.diff(12), b20.diff(12), b30.diff(12)], axis=1, keys=["be10", "be20", "be30"]).dropna()
for k in ("be20", "be30"):
    r = sm.OLS(ch[k], sm.add_constant(ch.be10)).fit()
    print(f"  {k} on be10 since {ch.index[0]:%Y}: beta {r.params.iloc[1]:.2f}, R2 {r.rsquared:.2f}")
gap = pd.read_csv(os.path.join(RESULTS, "tips_vs_cleveland_model.csv"), index_col=0, parse_dates=True).breakeven_gap
fw = pd.concat([b10.shift(-12) - b10, b20.shift(-12) - b20], axis=1, keys=["be10", "be20"]) * 100
fw.index = fw.index.to_period("M")
gp = gap.copy(); gp.index = gp.index.to_period("M")
sel = fw[gp.reindex(fw.index) >= 0.7].dropna()
y10 = fred("DFII10").iloc[-1] / 100
d10 = (1 - (1 + y10 / 2) ** -20) / y10  # 10-year par TIPS at today's real yield
print(f"  months with gap >= 0.7 (n={len(sel)}): next-12m change, 10y breakeven mean {sel.be10.mean():+.0f} bp, 20y {sel.be20.mean():+.0f} bp; "
      f"P&L per $100 at {d10:.1f} vs 18.1 years of duration: {sel.be10.mean()/100*d10:+.1f} vs {sel.be20.mean()/100*18.1:+.1f} points")

print("\n3. Curve risk in the switch (monthly fund returns, %, on yield changes in bp)")
sw = pd.read_csv(os.path.join(RESULTS, "switch_monthly_funds.csv"), index_col=0).switch
sw.index = pd.PeriodIndex(sw.index, freq="M")
m = lambda s: fred(s).resample("ME").last()
x = pd.DataFrame({"long_be": (((m("DGS20") - m("DFII20")) + (m("DGS30") - m("DFII30"))) / 2).diff() * 100,
                  "n30": m("DGS30").diff() * 100, "curve_10s30s": (m("DGS30") - m("DGS10")).diff() * 100})
x.index = x.index.to_period("M")
dfr = pd.concat([sw * 100, x], axis=1).dropna()
r = sm.OLS(dfr.switch, sm.add_constant(dfr[["long_be", "n30", "curve_10s30s"]])).fit(cov_type="HC1")
for k in ("long_be", "n30", "curve_10s30s"):
    print(f"  {k:13s}: {r.params[k]:+.3f} per bp (t {r.tvalues[k]:+.1f})")
print(f"  R2 {r.rsquared:.2f}, n={len(dfr)}; a 25 bp move in 10s30s alone is worth {r.params['curve_10s30s']*25:+.1f} points")

# where LTPZ's and TLT's rate risk sits, by years to maturity (dollar duration shares)
def dd_buckets(path, settle, real):
    import re
    x = open(path).read()
    g = lambda b, t: (re.search(f"<{t}>(.*?)</{t}>", b, re.S) or [None, ""])[1]
    out = {"under 20y": 0.0, "20y and over": 0.0}
    for b in re.findall(r"<invstOrSec>(.*?)</invstOrSec>", x, re.S):
        if not g(b, "maturityDt"):
            continue
        if real and "INFL" not in g(b, "title").upper():
            continue
        mat = dt.date.fromisoformat(g(b, "maturityDt"))
        yrs = (mat - settle).days / 365.25
        v = float(g(b, "valUSD"))
        dur = yrs * 0.75 if real else yrs * 0.6  # rough; only the split matters
        out["under 20y" if yrs < 20 else "20y and over"] += v * dur
    t = sum(out.values())
    return {k: v / t * 100 for k, v in out.items()}
ltpz_b = dd_buckets(os.path.join(DATA, "sec", "ltpz_nport_2026-09-30.xml"), dt.date(2026, 9, 30), True)
tlt_b = dd_buckets(os.path.join(DATA, "sec", "tlt_nport_2026-08-31.xml"), dt.date(2026, 8, 31), False)
print(f"  share of rate risk in bonds under 20 years to maturity: LTPZ {ltpz_b['under 20y']:.0f}%, TLT {tlt_b['under 20y']:.0f}%")
ch_ = pd.read_csv(os.path.join(DATA, "other", "ishares_fund_characteristics_2026-12-04.csv"), index_col=0)
D_L, D_T, D_H = 18.1, ch_.loc["TLT", "effective_duration_yrs"], ch_.loc["TLH", "effective_duration_yrs"]
short_share = ltpz_b["under 20y"] / 100
tlh = 82 * D_L * short_share / D_H
tlt = 82 * D_L * (1 - short_share) / D_T
print(f"  bucket-matched hedge for $82 of LTPZ: about ${tlh:.0f} of TLH (duration {D_H}) and ${tlt:.0f} of TLT (duration {D_T})")

print("\n4. The gap regression, in and out of sample (12-month change in gap on its level)")
g = gap.copy()
g3 = g.rolling(3).mean()
for lab, s in [("monthly gap", g), ("3-month average gap", g3)]:
    y = s.shift(-12) - s
    dfm = pd.concat([s.rename("x"), y.rename("y")], axis=1).dropna()
    tr, te = dfm[:"2014-12"], dfm["2015-01":]
    fit = sm.OLS(tr.y, sm.add_constant(tr.x)).fit(cov_type="HAC", cov_kwds=dict(maxlags=12))
    pred = fit.params.iloc[0] + fit.params.iloc[1] * te.x
    oos_r2 = 1 - ((te.y - pred) ** 2).sum() / ((te.y - te.y.mean()) ** 2).sum()
    hit = (np.sign(pred) == np.sign(te.y)).mean()
    fit2 = sm.OLS(te.y, sm.add_constant(te.x)).fit(cov_type="HAC", cov_kwds=dict(maxlags=12))
    wide = te[te.x >= 0.6]
    print(f"  {lab}: 2003-2014 slope {fit.params.iloc[1]:+.2f} (t {fit.tvalues.iloc[1]:.1f}); 2015 on, refit slope {fit2.params.iloc[1]:+.2f} "
          f"(t {fit2.tvalues.iloc[1]:.1f}); out-of-sample R2 {oos_r2:.2f}; direction right {hit*100:.0f}% of {len(te)} months; "
          f"when >= 0.6 after 2015 the gap narrowed in {(wide.y<0).mean()*100:.0f}% of {len(wide)}")
    if lab == "monthly gap":
        print(f"    applied to today's {g.iloc[-1]:.2f}: pre-2015 fit predicts {fit.params.iloc[0] + fit.params.iloc[1]*g.iloc[-1]:+.2f}")
