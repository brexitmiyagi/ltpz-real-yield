# Are dealers stuck with their TIPS, or are they hedged?
# If the record TIPS position were one leg of a hedge against nominal Treasuries,
# dealers' long-dated nominal coupon positions should fall when their TIPS rise.
# The NY Fed data has no swaps or futures, so a hedge in those would not show here.
# I also look at TIPS financing: reverse repo (dealers lending cash against clients' TIPS)
# against repo (dealers borrowing cash against their own TIPS).
import os
import json
import pandas as pd
from common import DATA, RESULTS

raw = os.path.join(DATA, "other", "nyfed_pd")
series = {}
for f in sorted(os.listdir(raw)):
    rows = json.load(open(os.path.join(raw, f)))["pd"]["timeseries"]
    s = pd.Series({pd.Timestamp(r["asofdate"]): pd.to_numeric(r["value"], errors="coerce") for r in rows})
    series[f[:-5]] = s / 1000  # $bn
p = pd.DataFrame(series).sort_index()
p["tips_total"] = p[["PDPOSTIPS-L2", "PDPOSTIPS-G2", "PDPOSTIPS-G6L11", "PDPOSTIPS-G11"]].sum(axis=1, min_count=4)
p["tips_6y_plus"] = p[["PDPOSTIPS-G6L11", "PDPOSTIPS-G11"]].sum(axis=1, min_count=2)
p["nominal_7y_plus"] = p[["PDPOSGSC-G7L11", "PDPOSGSC-G11L21", "PDPOSGSC-G21"]].sum(axis=1, min_count=3)
p.round(3).to_csv(os.path.join(RESULTS, "dealer_hedge_test.csv"))
print(f"NY Fed primary dealer data, latest week {p.index[-1]:%Y-%m-%d}, $bn net (long minus short)")

x = p.dropna(subset=["nominal_7y_plus", "tips_total"])
d = x[["tips_total", "tips_6y_plus", "nominal_7y_plus"]].diff().dropna()
for lab, sub in [("2022 on", d), ("2026", d.loc["2026"])]:
    print(f"  weekly changes, {lab}: corr(TIPS total, nominal 7y+) {sub.tips_total.corr(sub.nominal_7y_plus):+.2f}, "
          f"corr(TIPS 6y+, nominal 7y+) {sub.tips_6y_plus.corr(sub.nominal_7y_plus):+.2f}  (n={len(sub)})")

def avg(a, b):
    return x.loc[a:b].mean()
for lab, a, b in [("2025 average", "2025-01-01", "2025-12-31"), ("Jan-Sep 2026", "2026-01-01", "2026-09-30"),
                  ("Oct-Nov 2026", "2026-10-01", "2026-11-30")]:
    m = avg(a, b)
    print(f"  {lab:13s}: TIPS {m.tips_total:6.1f}  TIPS 6y+ {m.tips_6y_plus:5.1f}  nominal 7y+ {m.nominal_7y_plus:6.1f}  "
          f"TIPS repo {m['PDSORA-UTSTTOT']:6.1f}  TIPS reverse repo {m['PDSIRRA-UTSTTOT']:6.1f}")
last = p.dropna(subset=["tips_total"]).iloc[-1]
print(f"  latest: TIPS {last.tips_total:.1f}, nominal 7y+ {last.nominal_7y_plus:.1f}, "
      f"TIPS repo {last['PDSORA-UTSTTOT']:.1f}, reverse repo {last['PDSIRRA-UTSTTOT']:.1f}")
mx = p["PDSIRRA-UTSTTOT"].dropna()
print(f"  TIPS reverse repo record: {mx.max():.1f} on {mx.idxmax():%Y-%m-%d}; latest rank among {len(mx)} weeks: "
      f"{(mx >= mx.iloc[-1]).sum()}")
mr = p["PDSORA-UTSTTOT"].dropna()
print(f"  TIPS repo record: {mr.max():.1f} on {mr.idxmax():%Y-%m-%d}; latest rank: {(mr >= mr.iloc[-1]).sum()}")

# short TIPS against short nominals: the bulk of the record is TIPS due in 2 years or less
dd = p.diff()
q = dd.loc["2022":]
print(f"  weekly changes 2022 on: corr(TIPS <=2y, nominal coupons <=2y) {q['PDPOSTIPS-L2'].corr(q['PDPOSGSC-L2']):+.2f}, "
      f"corr(TIPS <=2y, bills) {q['PDPOSTIPS-L2'].corr(q['PDPOSGS-B']):+.2f}")
for lab, a, b in [("2025 average", "2025-01-01", "2025-12-31"), ("Oct-Nov 2026", "2026-10-01", "2026-11-30")]:
    m = p.loc[a:b].mean()
    print(f"  {lab}: TIPS <=2y {m['PDPOSTIPS-L2']:.1f}, nominal coupons <=2y {m['PDPOSGSC-L2']:.1f}")

# does the Cleveland gap move with dealer inventory?
g = pd.read_csv(os.path.join(RESULTS, "tips_vs_cleveland_model.csv"), index_col=0, parse_dates=True).breakeven_gap
m = pd.concat([g, p.tips_total.resample("MS").mean()], axis=1).dropna()
print(f"  Cleveland gap vs dealer TIPS, monthly since {m.index[0]:%Y}: corr of levels {m.corr().iloc[0,1]:.2f}, "
      f"of 3-month changes {m.diff(3).dropna().corr().iloc[0,1]:.2f} (n={len(m)})")
a, b = p.loc["2025"].mean(), p.loc["2026-10":"2026-11"].mean()
print(f"  change, 2025 average to Oct-Nov 2026: TIPS <=2y {b['PDPOSTIPS-L2']-a['PDPOSTIPS-L2']:+.1f}, "
      f"nominal coupons <=2y {b['PDPOSGSC-L2']-a['PDPOSGSC-L2']:+.1f}")
