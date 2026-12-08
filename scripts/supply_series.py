# Supply, done properly: quarterly since QT began, long TIPS and long nominal Treasuries side by side.
# "Long" = 15 or more years left on that date. Face values.
# Fed holdings: NY Fed SOMA, quarter-end Wednesdays (data/other/soma_q).
# Amount outstanding: for every CUSIP the Fed holds, par / percentOutstanding (exact on that date,
# buybacks included). For CUSIPs the Fed doesn't hold (some issues after QT began), the auction
# totals up to that date (FiscalData auctions_query; offering amount if the total isn't posted yet).
import os
import glob
import json
import numpy as np
import pandas as pd
from common import DATA, RESULTS

def auctions(path):
    a = pd.DataFrame(json.load(open(os.path.join(DATA, "other", path)))["data"])
    tot = pd.to_numeric(a.total_accepted, errors="coerce")
    if "offering_amt" in a:
        tot = tot.fillna(pd.to_numeric(a.offering_amt, errors="coerce"))
    a["amt"] = tot / 1e9
    a["issue_date"] = pd.to_datetime(a.issue_date)
    a["maturity_date"] = pd.to_datetime(a.maturity_date)
    return a

nom_auc = auctions("nominal_auctions_2020on.json")
tips_auc = auctions("tips_auctions_all.json")

rows = []
for f in sorted(glob.glob(os.path.join(DATA, "other", "soma_q", "*.json"))):
    d = pd.Timestamp(os.path.basename(f)[:10])
    h = pd.DataFrame(json.load(open(f))["soma"]["holdings"])
    h["par"] = pd.to_numeric(h.parValue) / 1e9
    h["pct"] = pd.to_numeric(h.percentOutstanding, errors="coerce")
    h["mat"] = pd.to_datetime(h.maturityDate)
    for kind, st, auc in (("TIPS", "TIPS", tips_auc), ("nominal", "NotesBonds", nom_auc)):
        x = h[(h.securityType == st) & ((h.mat - d).dt.days / 365.25 >= 15)]
        held = x[x.pct > 0]
        out_held = (held.par / held.pct).sum()
        fed = held.par.sum()
        a = auc[(auc.issue_date <= d) & ((auc.maturity_date - d).dt.days / 365.25 >= 15) & (~auc.cusip.isin(held.cusip))]
        out_not = a.groupby("cusip").amt.sum().sum()
        total = out_held + out_not
        rows.append(dict(date=d, kind=kind, total=total, fed=fed, private=total - fed, fed_share=fed / total))
    rows.append(dict(date=d, kind="all_coupons_fed", fed=h[h.securityType.isin(["NotesBonds", "TIPS"])].par.sum()))
s = pd.DataFrame(rows)
s.round(4).to_csv(os.path.join(RESULTS, "supply_series.csv"), index=False)

print("Long (15+ years left) Treasuries, face value, $bn: Fed share and private float")
for kind in ("TIPS", "nominal"):
    k = s[s.kind == kind].set_index("date")
    first, last = k.iloc[0], k.iloc[-1]
    print(f"  {kind}: Fed share {first.fed_share*100:.0f}% ({k.index[0]:%b %Y}) -> {last.fed_share*100:.0f}% ({k.index[-1]:%b %Y}); "
          f"private ${first.private:,.0f}bn -> ${last.private:,.0f}bn ({(last.private/first.private-1)*100:+.0f}%); "
          f"total {(last.total/first.total-1)*100:+.0f}%")
    yr = k.private.resample("YE").last()
    print("    private float by year-end: " + ", ".join(f"{i:%Y} {v:,.0f}" for i, v in yr.items()))
f = s[s.kind == "all_coupons_fed"].set_index("date").fed
print(f"Fed coupon holdings (notes, bonds, TIPS), $bn: " + ", ".join(f"{i:%b %Y} {v:,.0f}" for i, v in f.items() if i.month in (6, 12) or i == f.index[-1]))
lo = f.idxmin()
print(f"  low {f.min():,.0f} ({lo:%b %Y}); change from {f.index[f.index >= '2025-12-01'][0]:%b %Y} to {f.index[-1]:%b %Y}: "
      f"{f.iloc[-1] - f[f.index >= '2025-12-01'].iloc[0]:+,.0f}bn")

# does the 2036-46 forward track the private float of long TIPS over time?
fw = pd.read_csv(os.path.join(RESULTS, "forward_robustness.csv"), index_col=0, parse_dates=True)["fit_all"] \
    if os.path.exists(os.path.join(RESULTS, "forward_robustness.csv")) else None
if fw is not None:
    k = s[s.kind == "TIPS"].set_index("date")
    m = pd.DataFrame({"fwd": fw.resample("QE").last(), "priv": k.private.resample("QE").last(),
                      "share": k.fed_share.resample("QE").last()}).dropna()
    print(f"\n2036-46 forward against the long-TIPS private float, quarterly {m.index[0]:%b %Y}-{m.index[-1]:%b %Y} ({len(m)}):")
    print("  " + ", ".join(f"{i:%b%y} fwd {r.fwd:.2f} float {r.priv:,.0f}" for i, r in m.iterrows()))
    dm = m.diff().dropna()
    print(f"  correlation of levels {m.fwd.corr(m.priv):+.2f}; of quarterly changes {dm.fwd.corr(dm.priv):+.2f} (n={len(dm)})")
    pre = m[m.index <= "2025-06-30"]
    print(f"  Jun 2022 to Jun 2025: float {(pre.priv.iloc[-1]/pre.priv.iloc[0]-1)*100:+.0f}%, forward {pre.fwd.iloc[-1]-pre.fwd.iloc[0]:+.2f}; "
          f"Jun 2025 to now: float {(m.priv.iloc[-1]/pre.priv.iloc[-1]-1)*100:+.0f}%, forward {m.fwd.iloc[-1]-pre.fwd.iloc[-1]:+.2f}")
