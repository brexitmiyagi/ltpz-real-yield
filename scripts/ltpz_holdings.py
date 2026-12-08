# What LTPZ owned at the end of September, priced bond by bond.
# Real yield and duration come from the fund's own marks in N-PORT,
# coupons from the NY Fed SOMA file, Fed ownership from the same file.
import os
import datetime as dt
import pandas as pd
from common import DATA, RESULTS, nport_holdings, nport_flows, real_yield, mod_duration

SETTLE = dt.date(2026, 9, 30)

h, xml = nport_holdings("2026-09-30")
soma = pd.read_csv(os.path.join(DATA, "other", "soma_tips_2026-12-02.csv"))
soma = soma.set_index("cusip")

rows = []
for _, r in h.iterrows():
    s = soma.loc[r.cusip]
    coupon = float(s.coupon) / 100
    mat = dt.date.fromisoformat(r.maturity)
    price = r.value / r.balance * 100  # per 100 of inflation-adjusted principal
    y = real_yield(price, coupon, mat, SETTLE)
    rows.append(dict(
        cusip=r.cusip, maturity=r.maturity, coupon_pct=coupon * 100,
        market_value=r.value, price=price, real_yield_pct=y * 100,
        mod_duration=mod_duration(y, coupon, mat, SETTLE),
        fed_share_pct=float(s.percentOutstanding) * 100,
    ))

df = pd.DataFrame(rows)
df["weight_pct"] = df.market_value / df.market_value.sum() * 100
w = df.weight_pct / 100

print("LTPZ at 30 Sep 2026 (N-PORT)")
print(f"  TIPS held: {len(df)}, maturities {df.maturity.min()} to {df.maturity.max()}")
print(f"  TIPS market value: ${df.market_value.sum()/1e6:,.1f}m")
print(f"  weighted real yield: {(w*df.real_yield_pct).sum():.2f}%")
print(f"  weighted modified duration: {(w*df.mod_duration).sum():.1f} years")
print(f"  weighted price per 100 of adjusted principal: {(w*df.price).sum():.1f}")
print(f"  weighted coupon: {(w*df.coupon_pct).sum():.2f}%")
print(f"  Fed share of these bonds, fund-weighted: {(w*df.fed_share_pct).sum():.1f}%")
top = df.sort_values("fed_share_pct", ascending=False).head(3)
for _, r in top.iterrows():
    print(f"    Fed owns {r.fed_share_pct:.1f}% of the {r.maturity[:4]} bond")
print(f"  bonds the Fed changed in the last year: "
      f"{(soma.loc[df.cusip].changeFromPriorYear.astype(float) != 0).sum()}")

# fund flows, last four quarters
print("\nLTPZ share sales and redemptions by quarter (N-PORT B.6), $m")
for q in ["2025-12-31", "2026-03-31", "2026-06-30", "2026-09-30"]:
    _, x = nport_holdings(q)
    flows, rets, net = nport_flows(x)
    sales = sum(f[1] for f in flows) / 1e6
    red = sum(f[2] for f in flows) / 1e6
    qret = 1.0
    for r_ in rets:
        qret *= 1 + r_ / 100
    print(f"  {q}: sales {sales:7.1f}  redemptions {red:6.1f}  net {sales-red:7.1f}  "
          f"quarter return {(qret-1)*100:6.2f}%  net assets {net/1e6:8.1f}")

out = df[["maturity", "coupon_pct", "weight_pct", "price", "real_yield_pct", "mod_duration", "fed_share_pct"]].round(2)
out["coupon_pct"] = df.coupon_pct.round(3)
out.to_csv(os.path.join(RESULTS, "ltpz_holdings_2026-09-30.csv"), index=False)
