# How high are long real yields, against their own history, against every
# long TIPS auction, and against the Fed's own long-run rate.
import os
import pandas as pd
from common import DATA, RESULTS, fred, last_on_or_before

AS_OF = "2026-12-03"  # last day FRED had all the real yields when I pulled

r30, r20, r10 = fred("DFII30"), fred("DFII20"), fred("DFII10")
n30, n20, n10 = fred("DGS30"), fred("DGS20"), fred("DGS10")

print(f"Real yields on {AS_OF}")
for name, s, since in [("30y", r30, "2010"), ("20y", r20, "2004"), ("10y", r10, "2003")]:
    v = last_on_or_before(s, AS_OF)
    hist = s[:AS_OF]
    at_or_above = hist[hist >= v]
    years = at_or_above.index.year.value_counts().sort_index().to_dict()
    print(f"  {name}: {v:.2f}%  (series from {hist.index[0].date()}; days at or above, by year: {years})")
    print(f"       end-2025 {last_on_or_before(s,'2025-12-31'):.2f}%  max {hist.max():.2f}% on {hist.idxmax().date()}")

print("\nNominal yields and breakevens")
for name, n, r in [("30y", n30, r30), ("20y", n20, r20), ("10y", n10, r10)]:
    be = (n - r).dropna()
    print(f"  {name}: nominal {last_on_or_before(n,AS_OF):.2f}%  breakeven end-2025 "
          f"{last_on_or_before(be,'2025-12-31'):.2f}  30 Sep {last_on_or_before(be,'2026-09-30'):.2f}  "
          f"now {last_on_or_before(be,AS_OF):.2f}")

# every long TIPS auction (20y and 30y bonds) against today's 30-year real yield
auc = pd.read_csv(os.path.join(DATA, "other", "tips_bond_auctions.csv"))
auc["high_yield"] = pd.to_numeric(auc.high_yield, errors="coerce")
today30 = last_on_or_before(r30, AS_OF)
above = auc[auc.high_yield >= today30].sort_values("auction_date")
print(f"\nLong TIPS auctions 1998-2026: {len(auc)}. Priced at or above today's {today30:.2f}%: {len(above)}")
print(f"  most recent of those: {above.auction_date.iloc[-1]} at {above.high_yield.iloc[-1]:.3f}%")
last = auc.sort_values("auction_date").iloc[-1]
print(f"  latest long auction: {last.auction_date} {last.security_term} at {last.high_yield:.3f}%, "
      f"bid-to-cover {last.bid_to_cover_ratio}, ${float(last.total_accepted)/1e9:.2f}bn")
auc[["auction_date", "security_term", "maturity_date", "high_yield"]].sort_values("auction_date").to_csv(
    os.path.join(RESULTS, "long_tips_auctions.csv"), index=False)

# the Fed's own long-run real rate: longer-run fed funds median minus its 2% target
lr = fred("FEDTARMDLR")
rows = []
for d, v in lr.items():
    rows.append(dict(sep=d.date(), longer_run=v, real_neutral=v - 2,
                     real30=last_on_or_before(r30, d), gap30=round(last_on_or_before(r30, d) - (v - 2), 2)))
rows.append(dict(sep=pd.Timestamp(AS_OF).date(), longer_run=lr.iloc[-1], real_neutral=lr.iloc[-1] - 2,
                 real30=today30, gap30=round(today30 - (lr.iloc[-1] - 2), 2)))
g = pd.DataFrame(rows)
g.to_csv(os.path.join(RESULTS, "real30_vs_fed_neutral.csv"), index=False)
print(f"\nFed longer-run median {lr.iloc[-1]:.1f}% (SEP {lr.index[-1].date()}), real neutral {lr.iloc[-1]-2:.1f}%")
print(f"  30y real minus that, now: {g.gap30.iloc[-1]:.2f} pts; previous high {g.gap30.iloc[:-1].max():.2f} "
      f"({g.sep.iloc[g.gap30.iloc[:-1].idxmax()]}); first SEP {g.gap30.iloc[0]:.2f} ({g.sep.iloc[0]})")
print(f"  longer-run median at start of 2026: {last_on_or_before(lr,'2025-12-31'):.1f}%")

# CBO's potential growth for the next ten years
gp = fred("GDPPOT")
cagr = (gp["2036-10-01"] / gp["2026-10-01"]) ** 0.1 - 1
print(f"\nCBO real potential GDP growth, 2026Q4 to 2036Q4: {cagr*100:.2f}% a year")
print(f"  10y real yield minus that: {last_on_or_before(r10,AS_OF) - cagr*100:.2f} pts")
