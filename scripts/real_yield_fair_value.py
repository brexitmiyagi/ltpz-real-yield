# Is a 3.3% 30-year real yield good value? A real yield is the average real short rate people
# expect, plus a term premium for holding something long. So: four estimates of the expected
# real short rate, a measure of what the term premium normally is, and the two added up.
#
# Expected real short rate, CPI terms (TIPS pay CPI):
#   1. Fed's longer-run dot (FRED FEDTARMDLR) minus its 2% PCE target, less the gap between CPI
#      and PCE the forecasters expect over 10 years (SPF CPI10 minus PCE10, Q4 2026: 2.49 - 2.23)
#   2. Holston-Laubach-Williams r* (NY Fed), latest quarter, same CPI adjustment
#   3. Forecasters: SPF 10-year T-bill (asked each Q1) minus SPF 10-year CPI from the same survey
#   4. Market: the ACM model's risk-neutral 10-year yield (expected average short rate, NY Fed)
#      minus the SPF 10-year CPI
# Term premium: the 30-year (and 10-year) TIPS yield minus estimate 4, quarterly since 2010.
import os
import pandas as pd
from common import DATA, RESULTS, fred

CPI_PCE = 2.49 - 2.23   # SPF Q4 2026 medians, 10-year CPI and PCE (Philadelphia Fed release, 16 Nov 2026)
DAY = "2026-12-03"
r30, r10, r20 = (fred(s)[:DAY].iloc[-1] for s in ("DFII30", "DFII10", "DFII20"))

dot = fred("FEDTARMDLR")
hlw = pd.read_excel(os.path.join(DATA, "other", "hlw_rstar_estimates.xlsx"), "HLW Estimates", header=None).iloc[6:, [0, 10]].dropna()
hlw.columns = ["date", "rstar"]
hlw = hlw.set_index(pd.to_datetime(hlw.date)).rstar.astype(float)

def spf(name, col):
    x = pd.read_excel(os.path.join(DATA, "other", name))
    x.index = pd.to_datetime([f"{int(y)}-{3*int(q)-1:02d}-01" for y, q in zip(x.YEAR, x.QUARTER)])
    return pd.to_numeric(x[col], errors="coerce").dropna()
bill10, cpi10 = spf("spf_median_bill10.xlsx", "BILL10"), spf("spf_median_cpi10.xlsx", "CPI10")

acm = pd.read_excel(os.path.join(DATA, "other", "acm_term_premium.xls"))
acm.index = pd.to_datetime(acm.DATE, format="%d-%b-%Y")
rn10 = acm.ACMRNY10
tp10 = acm.ACMTP10

q1 = bill10.index[-1]
est = {
    f"Fed longer-run dot ({dot.index[-1]:%b %Y}) {dot.iloc[-1]:.1f} minus 2.0, less CPI-PCE {CPI_PCE:.2f}": dot.iloc[-1] - 2.0 - CPI_PCE,
    f"HLW r* ({hlw.index[-1]:%Y} Q{(hlw.index[-1].month-1)//3+1}) {hlw.iloc[-1]:.2f}, less CPI-PCE": hlw.iloc[-1] - CPI_PCE,
    f"forecasters' 10-year bill {bill10[q1]:.2f} minus 10-year CPI {cpi10[q1]:.2f} ({q1:%Y} Q1 survey)": bill10[q1] - cpi10[q1],
    f"ACM expected 10-year short rate {rn10.iloc[-1]:.2f} ({rn10.index[-1]:%d %b %Y}) minus forecasters' CPI {cpi10.iloc[-1]:.2f}": rn10.iloc[-1] - cpi10.iloc[-1],
}
print(f"TIPS real yields on {pd.Timestamp(DAY):%d %b %Y}: 10y {r10:.2f}, 20y {r20:.2f}, 30y {r30:.2f}")
print("Expected real short rate, CPI terms:")
for k, v in est.items():
    print(f"  {k}: {v:.2f}")
lo, hi = min(est.values()), max(est.values())

# term premium history: TIPS yield minus the market's expected real short rate (estimate 4)
q = pd.DataFrame({"rn10": rn10.resample("QE").last(), "r30": fred("DFII30").resample("QE").last(),
                  "r10": fred("DFII10").resample("QE").last()})
c = cpi10.copy(); c.index = c.index.to_period("Q").to_timestamp("Q")
q["cpi10"] = c.reindex(q.index)
q = q.dropna()
q = q[q.index >= "2010-03-31"]
q["tp30"] = q.r30 - (q.rn10 - q.cpi10)
q["tp10"] = q.r10 - (q.rn10 - q.cpi10)
now_tp30 = r30 - est[list(est)[3]]
print(f"\nReal term premium, TIPS yield minus market expected real short rate, quarterly {q.index[0]:%Y}-{q.index[-1]:%Y} ({len(q)}):")
print(f"  30y: now {now_tp30:.2f}; median {q.tp30.median():.2f}; percentile {(q.tp30 <= now_tp30).mean()*100:.0f}; range {q.tp30.min():.2f} to {q.tp30.max():.2f}")
print(f"  10y: now {r10 - est[list(est)[3]]:.2f}; median {q.tp10.median():.2f}; percentile {(q.tp10 <= r10 - est[list(est)[3]]).mean()*100:.0f}")
print(f"  ACM 10-year nominal term premium {tp10.iloc[-1]:.2f} on {tp10.index[-1]:%d %b %Y}; median since 2010 {tp10['2010':].median():.2f}")
kw = fred("THREEFYTP10")
print(f"  Kim-Wright 10-year nominal term premium (Fed Board, FRED THREEFYTP10) {kw.iloc[-1]:.2f} on {kw.index[-1]:%d %b %Y}; median since 2010 {kw['2010':].median():.2f}")

fv_lo, fv_hi = lo + q.tp30.median(), hi + q.tp30.median()
print("\nMixed method, superseded (the premium was measured against the ACM path only, so only the 2.59 end is consistent):")
print(f"  fair 30-year real yield = expected real short rate {lo:.2f} to {hi:.2f} + median 30y term premium {q.tp30.median():.2f} = {fv_lo:.2f} to {fv_hi:.2f}")
print(f"  30y TIPS at {r30:.2f}: {(r30-fv_hi)*100:+.0f} to {(r30-fv_lo)*100:+.0f} bp above that range; midpoint {(lo+hi)/2 + q.tp30.median():.2f}, {(r30-((lo+hi)/2 + q.tp30.median()))*100:+.0f} bp")
q.round(3).to_csv(os.path.join(RESULTS, "real_yield_fair_value.csv"))

# The 2010s were the QE years, which held term premiums down. The 10-year TIPS goes back to 2003,
# so check the 10-year measure with the pre-QE years in.
q2 = pd.DataFrame({"rn10": rn10.resample("QE").last(), "r10": fred("DFII10").resample("QE").last()})
q2["cpi10"] = c.reindex(q2.index)
q2 = q2.dropna()
q2 = q2[q2.index >= "2003-03-31"]
q2["tp10"] = q2.r10 - (q2.rn10 - q2.cpi10)
n10 = r10 - est[list(est)[3]]
print(f"  10y since 2003 ({len(q2)} quarters): median {q2.tp10.median():.2f}; 2003-2007 median {q2['2003':'2007'].tp10.median():.2f}; now {n10:.2f}, percentile {(q2.tp10 <= n10).mean()*100:.0f}")

# What happened next, historically, from a term premium this high? 12-month change in the
# 30-year real yield after quarters with the 30y term premium at or above today's percentile.
q["r30_next"] = q.r30.shift(-4) - q.r30
top = q[q.tp30 >= q.tp30.quantile(0.75)].dropna(subset=["r30_next"])
print(f"  after quarters with the 30y term premium in its top quarter ({len(top)} with a year of data): "
      f"30y real yield 12 months later median {top.r30_next.median():+.2f}, fell in {(top.r30_next < 0).mean()*100:.0f}%; "
      f"years {sorted(set(top.index.year))}")

# Curve: what each maturity pays per year of duration, for a par bond at today's real yield
def mod_dur(y, n):
    c_, k = y, int(n * 2)
    cf = [(c_ / 2) / (1 + y / 200) ** i for i in range(1, k + 1)]
    cf[-1] += 100 / (1 + y / 200) ** k
    mac = sum((i / 2) * v for i, v in enumerate(cf, 1)) / sum(cf)
    return mac / (1 + y / 200)
print("\nCurve, par bonds at today's real yields:")
for n, y in ((10, r10), (20, r20), (30, r30)):
    d = mod_dur(y, n)
    print(f"  {n}y: real yield {y:.2f}, duration {d:.1f}, yield rise that wipes a year of real yield {y/d*100:.0f} bp")
print(f"  30y over 10y: +{(r30-r10)*100:.0f} bp of real yield for {mod_dur(r30,30)/mod_dur(r10,10):.1f}x the duration")
r5 = fred("DFII5")[:DAY].iloc[-1]
print(f"  5y: real yield {r5:.2f}, duration {mod_dur(r5, 5):.1f}; held to maturity it locks {r5:.2f} real for five years")

# Five years in LTPZ, real terms. LTPZ keeps its duration near 18 years by rolling, so treat it
# as a par 28-year real bond (duration 18.2, close to LTPZ's 18.1 from N-PORT) that is repriced at the end of
# each year and rolled. Real return per year = real yield, minus the 0.20% fee, plus the price
# change when the real yield moves. Moves are spread evenly over the five years.
def price(c, y, n):
    k = int(n * 2)
    return sum(c / 2 / (1 + y / 200) ** i for i in range(1, k + 1)) + 100 / (1 + y / 200) ** k
def five_years(y0, move, n=28, fee=0.20):
    val, y = 100.0, y0
    for _ in range(5):
        y1 = y + move / 5
        val *= (price(y, y1, n - 1) + y) / 100 * (1 - fee / 100)  # bought at par at y, sold a year later at y1
        y = y1
    return (val / 100) ** (1 / 5) * 100 - 100
print(f"\nFive years in LTPZ, real return a year, starting at {r30:.2f}:")
for mv in (0.0, -(r30 - fv_hi), +0.5, +1.0):
    print(f"  real yield {mv:+.2f} over five years: {five_years(r30, mv):+.1f}% a year")
lo_, hi_ = 0.0, 3.0
for _ in range(60):
    mid = (lo_ + hi_) / 2
    lo_, hi_ = (mid, hi_) if five_years(r30, mid) > 0 else (lo_, mid)
print(f"  real return goes to zero if real yields rise {lo_:.2f} over the five years")
# a 2022-style repeat: the 30-year real yield rose 1.58 in the year after the March 2022 first hike
one = (price(r30, r30 + 1.58, 27) + r30) / 100 * (1 - 0.0020) * 100 - 100
print(f"  a 2022-style +1.58 in one year: about {one:.0f}% real in that year; spread over five years: {five_years(r30, 1.58):+.1f}% a year")
print(f"  LTPZ at unchanged yields earns about {five_years(r30, 0.0) - r5:+.2f} a year more than the 5-year TIPS held to maturity")

# ---------------------------------------------------------------------------------------------
# Consistent version. The normal premium above was measured against the ACM path only, so it
# can only be added back to the ACM path. And a 30-year bond should be compared with a 30-year
# path. So: expected real short rate over 30 years = years 1-10 from ACM (risk-neutral 10-year
# yield minus forecasters' 10-year CPI), years 11-30 from a long-run anchor (HLW r*, or the
# Fed's longer-run dot minus 2%, each moved to CPI terms with the forecasters' CPI-minus-PCE gap).
# The premium is measured against that same path, every quarter, and its median added back.
pce10 = spf("spf_median_pce10.xlsx", "PCE10")
def qe(s):
    s = s.copy(); s.index = s.index.to_period("Q").to_timestamp("Q"); return s
gap_cp = (qe(cpi10) - qe(pce10)).dropna()
hq = hlw.copy(); hq.index = hq.index.to_period("Q").to_timestamp("Q")
dq = dot.resample("QE").last().dropna()
base = pd.DataFrame({"rn10": rn10.resample("QE").last(), "cpi10": qe(cpi10), "gap": gap_cp,
                     "hlw": hq, "fed_dot": dq, "r30": fred("DFII30").resample("QE").last()})
base[["hlw", "fed_dot", "gap"]] = base[["hlw", "fed_dot", "gap"]].ffill()   # HLW lags a quarter; dots are quarterly
base = base.dropna(subset=["rn10", "cpi10", "r30", "gap", "hlw"])
base = base[base.index >= "2010-03-31"]
first10 = base.rn10 - base.cpi10
for name, lr in (("HLW", base.hlw - base.gap), ("dot", base.fed_dot - 2.0 - base.gap)):
    path = (10 * first10 + 20 * lr) / 30
    prem = (base.r30 - path).dropna()
    now_first10 = rn10.iloc[-1] - cpi10.iloc[-1]
    now_lr = (hlw.iloc[-1] if name == "HLW" else dot.iloc[-1] - 2.0) - CPI_PCE
    now_path = (10 * now_first10 + 20 * now_lr) / 30
    now_prem = r30 - now_path
    fv = now_path + prem.median()
    print(f"\nConsistent 30-year fair value, long-run anchor {name} ({len(prem)} quarters from {prem.index[0]:%Y}):")
    print(f"  30-year expected real short rate now: years 1-10 {now_first10:.2f}, years 11-30 {now_lr:.2f}, average {now_path:.2f}")
    print(f"  premium over that path: now {now_prem:.2f}; median {prem.median():.2f}; percentile {(prem <= now_prem).mean()*100:.0f}")
    print(f"  fair 30-year real yield {fv:.2f}; 30y TIPS {r30:.2f} is {(r30 - fv)*100:+.0f} bp above")
    base[f"prem_{name}"] = base.r30 - path

# What's cheap: the real premium against the nominal term premium. If TIPS were no cheaper
# than nominals, the real 10-year excess would match the ACM nominal term premium excess.
tpn = tp10.resample("QE").last()
tpn_ex = tp10.iloc[-1] - tpn["2010":].median()
tpr_ex = (r10 - est[list(est)[3]]) - q.tp10.median()
print(f"\nWhat is cheap, 10-year, against medians since 2010: real premium excess {tpr_ex:+.2f}; ACM nominal term premium excess {tpn_ex:+.2f}; "
      f"left for TIPS specifically (breakeven cheapness, liquidity) {tpr_ex - tpn_ex:+.2f}")
base.round(3).to_csv(os.path.join(RESULTS, "real_yield_fair_value_30y.csv"))

# Where LTPZ falls behind the 5-year TIPS held to maturity, and how often real yields have risen that much
lo_, hi_ = -1.0, 2.0
for _ in range(60):
    mid = (lo_ + hi_) / 2
    lo_, hi_ = (mid, hi_) if five_years(r30, mid) > r5 else (lo_, mid)
m30 = fred("DFII30").resample("MS").mean()
ch5 = (m30.shift(-60) - m30).dropna()
print(f"LTPZ falls behind the 5-year TIPS if the 30-year real yield rises more than {lo_:.2f} over five years; "
      f"since 2010 that happened in {(ch5 > lo_).mean()*100:.0f}% of five-year windows")
