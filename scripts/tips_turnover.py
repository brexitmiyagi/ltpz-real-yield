# A level measure of TIPS liquidity: how often TIPS change hands compared with nominal coupons.
# Turnover = primary dealers' average daily transactions (NY Fed, weekly) / amount outstanding (MSPD, monthly).
# Relative turnover = TIPS turnover / nominal notes-and-bonds turnover. If TIPS trade much less than usual
# relative to nominals, a TIPS-wide liquidity discount is plausible even when the TIPS curve is smooth.
# Caveat: MSPD's TIPS line is face value, not inflation-adjusted principal, so TIPS turnover is a little
# overstated, and more so as accrued inflation builds up.
import os
import json
import pandas as pd
from common import DATA, RESULTS

V = os.path.join(DATA, "other", "nyfed_pd_volume")
def series(k):
    rows = json.load(open(os.path.join(V, k + ".json")))["pd"]["timeseries"]
    return pd.Series({pd.Timestamp(r["asofdate"]): pd.to_numeric(r["value"], errors="coerce") for r in rows}).sort_index()

tips_v = series("PDTIPSTOT")  # sum of the four TIPS maturity buckets; PDTRGST-TOT is all Treasuries despite its label
nom = sum(series(k) for k in ["PDTRGSC-L2", "PDTRGSC-G2L3", "PDTRGSC-G3L6", "PDTRGSC-G6L7", "PDTRGSC-G7L11"])
long_ = series("PDTRGSC-G11").add(series("PDTRGSC-G11L21").add(series("PDTRGSC-G21"), fill_value=0), fill_value=0)
nom = nom.add(long_, fill_value=0)

m = pd.DataFrame(json.load(open(os.path.join(DATA, "other", "mspd_table1_monthly_2013on.json")))["data"])
m["total"] = pd.to_numeric(m.total_mil_amt)
m["date"] = pd.to_datetime(m.record_date)
o = m.pivot_table(index="date", columns="security_class_desc", values="total", aggfunc="sum")
o.index = o.index.to_period("M")
tips_o = o["Treasury Inflation-Protected Securities"]
nom_o = o["Notes"] + o["Bonds"]

vm = pd.DataFrame({"tips": tips_v.resample("ME").mean(), "nom": nom.resample("ME").mean()})
vm.index = vm.index.to_period("M")
df = vm.join(pd.DataFrame({"tips_o": tips_o, "nom_o": nom_o}), how="inner").dropna()
df["tips_turn"] = df.tips / df.tips_o * 100   # % of outstanding traded per day
df["nom_turn"] = df.nom / df.nom_o * 100
df["relative"] = df.tips_turn / df.nom_turn
df.round(4).to_csv(os.path.join(RESULTS, "tips_turnover.csv"))

r = df.relative
now = r.iloc[-1]
print(f"TIPS turnover relative to nominal coupons (dealer daily volume / outstanding), {df.index[0]} to {df.index[-1]}")
print(f"  now {now:.2f} ({df.index[-1]}); median {r.median():.2f}; percentile {(r < now).mean()*100:.0f}; "
      f"2013-2019 average {r['2013':'2019'].mean():.2f}; low {r.min():.2f} ({r.idxmin()})")
print(f"  TIPS volume now ${df.tips.iloc[-1]/1000:.1f}bn a day, {df.tips_turn.iloc[-1]:.2f}% of outstanding; nominal coupons {df.nom_turn.iloc[-1]:.2f}%")
for lab, a, b in [("Mar 2020", "2020-03", "2020-03"), ("2022", "2022-01", "2022-12"), ("2025", "2025-01", "2025-12"), ("Sep-Nov 2026", "2026-09", "2026-11")]:
    print(f"  {lab}: relative turnover {r[a:b].mean():.2f}")
# long end: TIPS beyond 11 years vs nominal coupons beyond 11 years, volume only (no outstanding split)
lt = series("PDTRTIPS-G11").resample("ME").mean()
ln = long_.resample("ME").mean()
ls = (lt / ln * 100).dropna()
print(f"  long end: TIPS over 11 years as % of nominal coupons over 11 years, by volume: now {ls.iloc[-1]:.2f}%; "
      f"median since 2013 {ls.median():.2f}%; percentile {(ls < ls.iloc[-1]).mean()*100:.0f}; 2025 average {ls['2025'].mean():.2f}%")
ls.round(3).to_frame("long_end_share_pct").to_csv(os.path.join(RESULTS, "tips_long_end_share.csv"))
gap = pd.read_csv(os.path.join(RESULTS, "tips_vs_cleveland_model.csv"), index_col=0, parse_dates=True).breakeven_gap
gap.index = gap.index.to_period("M")
j = pd.concat([gap, r], axis=1).dropna()
j.columns = ["gap", "rel"]
print(f"  corr with the Cleveland gap since {j.index[0]}: levels {j.gap.corr(j.rel):+.2f}, 3-month changes {j.diff(3).dropna().gap.corr(j.diff(3).dropna().rel):+.2f}")
