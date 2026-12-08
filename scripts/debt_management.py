# Is Treasury debt management holding nominal long yields down against TIPS?
# Test: on days the Treasury buys back long nominal bonds, do breakevens fall?
# Daily changes since January 2024, regressed on $bn accepted that day.
# This could have come out either way.
import os
import numpy as np
import pandas as pd
from common import DATA, RESULTS, fred

d = pd.DataFrame({k: fred(s) for k, s in [("n30", "DGS30"), ("r30", "DFII30"), ("n20", "DGS20"),
                                          ("r20", "DFII20"), ("n10", "DGS10"), ("r10", "DFII10")]}).dropna()["2024-01-01":]
d["be30"], d["be20"], d["be10"] = d.n30 - d.r30, d.n20 - d.r20, d.n10 - d.r10
dd = d.diff().dropna() * 100  # basis points

b = pd.read_csv(os.path.join(DATA, "other", "treasury_buyback_operations.csv"))
b["date"] = pd.to_datetime(b.operation_date)
b = b[b.date >= "2024-01-01"]
nom = b[b.security_type.str.contains("Nominal") & b.maturity_bucket.isin(["10Y to 20Y", "20Y to 30Y"])]
nom = nom.groupby("date").total_par_amt_accepted.sum()
tips = b[b.security_type.str.contains("TIPS")].groupby("date").total_par_amt_accepted.sum()
X = pd.DataFrame({"nom": nom, "tips": tips}).reindex(dd.index).fillna(0)

print(f"Long nominal buyback days since Jan 2024: {int((X.nom > 0).sum())}, ${nom.sum():.1f}bn accepted; "
      f"since 24 Sep 2026 ${nom['2026-09-24':].sum():.1f}bn")
print("Same-day effect per $1bn bought back (OLS, constant + nominal $bn + TIPS $bn), bp:")
rows = []
for y in ["n30", "r30", "be30", "be20", "be10"]:
    A = np.c_[np.ones(len(X)), X.nom, X.tips]
    beta = np.linalg.lstsq(A, dd[y], rcond=None)[0]
    e = dd[y] - A @ beta
    cov = (e @ e) / (len(e) - 3) * np.linalg.inv(A.T @ A)
    t = beta / np.sqrt(np.diag(cov))
    rows.append((y, beta[1], t[1], beta[2], t[2]))
    print(f"  {y}: {beta[1]:+.3f} (t {t[1]:+.2f}) per $1bn long nominal; {beta[2]:+.2f} (t {t[2]:+.2f}) per $1bn TIPS")
r = pd.DataFrame(rows, columns=["series", "bp_per_bn_nominal", "t_nominal", "bp_per_bn_tips", "t_tips"]).set_index("series")
lo, hi = r.loc[["be30", "be20"], "bp_per_bn_nominal"].max(), r.loc[["be30", "be20"], "bp_per_bn_nominal"].min()
print(f"  implied same-day breakeven drag from the ${nom['2026-09-24':].sum():.1f}bn since 24 Sep: "
      f"{lo*nom['2026-09-24':].sum():.1f} to {hi*nom['2026-09-24':].sum():.1f} bp (if none of it reversed)")
r.round(3).to_csv(os.path.join(RESULTS, "buyback_event_study.csv"))

# issuance mix: bills up, TIPS down as a share of marketable debt (MSPD, 31 October each year)
m = pd.read_csv(os.path.join(DATA, "other", "mspd_table1_history.csv"))
print("\nMarketable debt mix, 31 October (MSPD table 1)")
for _, x in m.iterrows():
    print(f"  {x.record_date}: bills {x.bills_bn/x.total_marketable_bn*100:.1f}%, TIPS {x.tips_bn/x.total_marketable_bn*100:.2f}%")

# put it next to the oil split for the same window, 30 Sep to 1 Dec 2026 (30-year breakeven)
win = nom["2026-10-01":"2026-12-01"].sum()
be30_move = (d.be30[:"2026-12-01"].iloc[-1] - d.be30[:"2026-09-30"].iloc[-1]) * 100
b30 = r.loc["be30", "bp_per_bn_nominal"]
print(f"\n30 Sep - 1 Dec 2026: 30y breakeven moved {be30_move:+.0f} bp; long nominal buybacks in the window ${win:.1f}bn "
      f"-> same-day drag {b30*win:+.1f} bp at the 30y coefficient")
cl = pd.read_csv(os.path.join(RESULTS, "tips_vs_cleveland_model.csv"), index_col=0, parse_dates=True).breakeven_gap
print(f"Cleveland gap: median since 2003 {cl.median():.2f}, Sep 2026 {cl['2026-09-01']:.2f}, Nov 2026 {cl['2026-11-01']:.2f}")
