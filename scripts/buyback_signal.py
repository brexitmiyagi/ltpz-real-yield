# Buyback offers as a gauge of how much dealers want to sell.
# In every buyback, dealers offer bonds and the Treasury takes up to a cap. Offers far above the cap
# mean a lot of supply looking for a home. Does that predict what breakevens do next?
# TIPS operations are few, so I also run the same test on long nominal operations.
import os
import numpy as np
import pandas as pd
from common import DATA, RESULTS, fred

b = pd.read_csv(os.path.join(DATA, "other", "treasury_buyback_operations.csv"), parse_dates=["operation_date"])
b = b[b.total_par_amt_accepted.notna() & b.total_par_amt_offered.notna()].copy()
for c in ("total_par_amt_offered", "max_par_amt_redeemed", "total_par_amt_accepted"):
    b[c] = pd.to_numeric(b[c], errors="coerce")  # already $bn
b["cover"] = b.total_par_amt_offered / b.max_par_amt_redeemed

be_long = ((fred("DGS20") - fred("DFII20")) + (fred("DGS30") - fred("DFII30"))).dropna() / 2
be5 = (fred("DGS5") - fred("DFII5")).dropna()
n30 = fred("DGS30")
idx = be_long.index

def chg(s, d, k):
    s = s.dropna()
    i = s.index.searchsorted(d)
    if i >= len(s) or i + k >= len(s) or i - k < 0:
        return np.nan
    return (s.iloc[i + k] - s.iloc[i]) * 100 if k > 0 else (s.iloc[i] - s.iloc[i + k]) * 100

tips = b[b.security_type.str.contains("TIPS", case=False)].copy()
tips["long"] = ~tips.maturity_bucket.str.match(r"^(1Y|1Mo)")
rows = []
for _, r in tips.iterrows():
    s = be_long if "30Y" in r.maturity_bucket else be5
    rows.append(dict(date=r.operation_date.date(), bucket=r.maturity_bucket, offered=r.total_par_amt_offered,
                     cap=r.max_par_amt_redeemed, accepted=r.total_par_amt_accepted, cover=r.cover,
                     be_prev20=chg(s, r.operation_date, -20), be_next5=chg(s, r.operation_date, 5),
                     be_next20=chg(s, r.operation_date, 20)))
t = pd.DataFrame(rows).sort_values("date")
t.round(3).to_csv(os.path.join(RESULTS, "tips_buyback_signal.csv"), index=False)
print(f"TIPS buyback operations with results: {len(t)} ({t.date.min()} to {t.date.max()})")
print(t[["date", "bucket", "offered", "cap", "accepted", "cover", "be_prev20", "be_next20"]].round(2).to_string(index=False))
done = t.dropna(subset=["be_next20"])
print(f"\n  correlation of offers/cap with the next 20 days' breakeven change: {done.cover.corr(done.be_next20):+.2f} (n={len(done)})")
print(f"  with the previous 20 days' change: {done.cover.corr(done.be_prev20):+.2f}")
hi = done[done.cover >= done.cover.median()]
lo = done[done.cover < done.cover.median()]
print(f"  above-median offers: next 20 days {hi.be_next20.mean():+.1f} bp (n={len(hi)}); below: {lo.be_next20.mean():+.1f} bp (n={len(lo)})")

nom = b[b.security_type.str.contains("Nominal", case=False) & b.maturity_bucket.str.contains("30Y")].copy()
nom = nom[nom.operation_type.str.contains("Liquidity", case=False)]
nom["be_next20"] = [chg(be_long, d, 20) for d in nom.operation_date]
nom["n30_next20"] = [chg(n30, d, 20) for d in nom.operation_date]
nd = nom.dropna(subset=["be_next20"])
print(f"\nLong nominal liquidity operations (20Y to 30Y and 10Y to 30Y buckets): {len(nd)} with 20 days after")
import statsmodels.api as sm
rr = sm.OLS(nd.be_next20, sm.add_constant(nd.cover)).fit(cov_type="HC1")
print(f"  slope {rr.params.iloc[1]:+.2f} bp per 1x of offers/cap (t {rr.tvalues.iloc[1]:+.1f}, robust errors)")
print(f"  correlation of offers/cap with next-20-day long breakeven change {nd.cover.corr(nd.be_next20):+.2f}, "
      f"with 30y yield change {nd.cover.corr(nd.n30_next20):+.2f}")
q = nd.cover.quantile([1/3, 2/3]).values
for lab, s in [("lowest third", nd[nd.cover <= q[0]]), ("highest third", nd[nd.cover > q[1]])]:
    print(f"  {lab} of offers/cap ({s.cover.min():.1f}-{s.cover.max():.1f}x): long breakeven next 20 days {s.be_next20.mean():+.1f} bp, "
          f"30y yield {s.n30_next20.mean():+.1f} bp (n={len(s)})")
recent = nom.sort_values("operation_date").tail(6)
print("  latest long nominal operations, offers/cap: " + ", ".join(f"{d:%d %b} {c:.1f}x" for d, c in zip(recent.operation_date, recent.cover)))
print(f"  median offers/cap across all {len(nom)} of them: {nom.cover.median():.1f}x")
print("  the same operations in $bn offered (cap went from $2bn to $6bn on 24 Sep, so the ratio alone misleads): "
      + ", ".join(f"{d:%d %b} {o:.1f}" for d, o in zip(recent.operation_date, recent.total_par_amt_offered)))
r2 = sm.OLS(nd.be_next20, sm.add_constant(nd.total_par_amt_offered)).fit(cov_type="HC1")
print(f"  using $bn offered instead: slope {r2.params.iloc[1]:+.2f} bp per $1bn (t {r2.tvalues.iloc[1]:+.1f}); "
      f"median offered {nom.total_par_amt_offered.median():.1f}bn")
last = t.iloc[-1]
print(f"\nLatest TIPS operation {last.date}: offered {last.offered:.2f}bn against a {last.cap:.2f}bn cap ({last.cover:.1f}x)")
