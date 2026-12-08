# The trade as a switch: own LTPZ instead of TLT, sized so the swap does not add rate risk.
# 1. How much real yields move when nominal yields move (beta), at 20-30 years.
# 2. Two ways to size it: same duration, and same expected rate exposure using the beta.
# 3. Entry, target and stop in breakeven terms, and what each is worth.
# 4. Carry: inflation accrual against the breakeven, using published CPI where it is known
#    and the average seasonal pattern of CPI where it is not.
import datetime as dt
import numpy as np
import pandas as pd
import statsmodels.api as sm
from common import fred, last_on_or_before

AS_OF = "2026-12-03"
D_LTPZ = 18.1          # ltpz_holdings.py, 30 Sep marks
D_TLT = 14.91          # iShares effective duration, 4 Dec 2026 (N-PORT check: 15.4 at 31 Aug, ytd_attribution.py 16.0 at 31 Dec 2025)
TLT_YTM = 5.43         # iShares, 4 Dec 2026

real = (fred("DFII20") + fred("DFII30")) / 2
nom = (fred("DGS20") + fred("DGS30")) / 2
df = pd.concat([real.rename("real"), nom.rename("nom")], axis=1, sort=True).dropna()
wk = df.resample("W-FRI").last().diff().dropna()
print("Real-yield beta to nominal yields, 20-30y average, weekly changes")
for lab, a in [("since 2010", "2010"), ("last 2 years", "2024-12-01"), ("2026", "2026")]:
    x = wk.loc[a:]
    r = sm.OLS(x.real, sm.add_constant(x.nom)).fit()
    print(f"  {lab:12s}: beta {r.params.iloc[1]:.2f}  (R2 {r.rsquared:.2f}, n={len(x)})")
beta = sm.OLS(wk.loc["2024-12-01":].real, sm.add_constant(wk.loc["2024-12-01":].nom)).fit().params.iloc[1]

print("\nSizing, per $100 taken out of TLT")
print(f"  same duration: ${100*D_TLT/D_LTPZ:.0f} of LTPZ, ${100-100*D_TLT/D_LTPZ:.0f} in bills")
print(f"  same expected rate exposure (beta {beta:.2f}): ${100*D_TLT/(D_LTPZ*beta):.0f} of LTPZ")

be20 = last_on_or_before(fred("DGS20") - fred("DFII20"), AS_OF)
be30 = last_on_or_before(fred("DGS30") - fred("DFII30"), AS_OF)
be = (be20 + be30) / 2
print(f"\nEntry: breakeven at LTPZ's maturities {be:.2f}% (20y {be20:.2f}, 30y {be30:.2f}) on {AS_OF}")
for lab, move in [("target", 0.25), ("stop", -0.25)]:
    print(f"  {lab}: {be+move:.2f}%  ({move*100:+.0f} bp) -> about {move*D_LTPZ:+.1f}% on the LTPZ leg against same-duration nominals")

# carry: the switch earns realised inflation and pays the breakeven
cpi = fred("CPIAUCNS")
mom = cpi.pct_change().dropna()
seas = mom["2010":"2025"]
seas = seas[~seas.index.year.isin([2020, 2021, 2022])]  # leave out the pandemic swings
avg_by_month = seas.groupby(seas.index.month).mean()
print("\nCPI-U NSA, average monthly change 2010-2025 (ex 2020-22), %:")
print("  " + "  ".join(f"{k}:{v*100:+.2f}" for k, v in avg_by_month.items()))

# reference CPI path: known through 1 Jan 2027 (October CPI), then month-ahead CPI from seasonals
# scaled so the year matches an assumed annual CPI rate
def ref_path(annual):
    # seasonal shape from history, level from the assumed annual rate
    month_chg = avg_by_month - avg_by_month.mean() + ((1 + annual) ** (1 / 12) - 1)
    lvl = {pd.Timestamp("2026-10-01"): cpi["2026-10-01"]}
    d = pd.Timestamp("2026-10-01")
    while d < pd.Timestamp("2028-01-01"):
        n = d + pd.offsets.MonthBegin(1)
        lvl[n] = lvl[d] * (1 + month_chg[n.month])
        d = n
    s = pd.Series(lvl)
    s.index = s.index + pd.offsets.DateOffset(months=3)  # three-month lag
    return pd.concat([cpi.shift(3, freq="MS")["2026-11-01":"2027-01-01"], s["2027-02-01":]])

def accrual(path, a, b):
    def at(day):
        day = pd.Timestamp(day)
        m0 = day.to_period("M").to_timestamp()
        m1 = m0 + pd.offsets.MonthBegin(1)
        f = (day - m0).days / (m1 - m0).days
        return path[m0] + (path[m1] - path[m0]) * f
    return at(b) / at(a) - 1

print(f"\nInflation accrual vs the {be:.2f}% breakeven (annual CPI assumption -> accrual, % of principal)")
for annual in (0.020, 0.025, 0.030):
    p = ref_path(annual)
    q1 = accrual(p, "2026-12-04", "2027-03-04")
    q2 = accrual(p, "2026-12-04", "2027-06-04")
    y1 = accrual(p, "2026-12-04", "2027-12-04")
    print(f"  CPI {annual*100:.1f}%: 3m {q1*100:+.2f} (vs {be/4:.2f} breakeven pro rata)  6m {q2*100:+.2f} (vs {be/2:.2f})  "
          f"12m {y1*100:+.2f} (vs {be:.2f})")
known = accrual(ref_path(0.025), "2026-12-04", "2027-01-01")
print(f"  already fixed by published CPI, 4 Dec to 1 Jan: {known*100:.2f}%")

# roll-down: a year older on today's curves
r20, r30 = last_on_or_before(fred("DFII20"), AS_OF), last_on_or_before(fred("DFII30"), AS_OF)
n20, n30 = last_on_or_before(fred("DGS20"), AS_OF), last_on_or_before(fred("DGS30"), AS_OF)
print(f"\nRoll-down over a year (slope between 20y and 30y): LTPZ {(r30-r20)/10*D_LTPZ:+.2f}%, TLT {(n30-n20)/10*D_TLT:+.2f}%")
print(f"Income: LTPZ real yield about 3.30% plus inflation, TLT yield to maturity {TLT_YTM:.2f}%")
