# Has the switch ever worked? The trade is $82 of LTPZ plus $18 of bills in place of $100 of TLT.
# Part 1 runs it on the funds themselves (total returns, distributions reinvested, since Sep 2009).
# Part 2 rebuilds the same switch from Treasury yields so it reaches back to 2004 and covers
# the 2007 and 2008 episodes, and checks the rebuild against the funds where both exist.
# Part 3 asks which of a breakeven target and stop gets hit first, using daily FRED breakevens.
# The signal is the Cleveland gap for month m; I only act at the end of month m+1, after the
# model for month m would have been out, so nothing here uses data before it existed.
import os
import numpy as np
import pandas as pd
from common import DATA, RESULTS, fred

W_LTPZ, W_CASH = 0.82, 0.18

gap = pd.read_csv(os.path.join(RESULTS, "tips_vs_cleveland_model.csv"), index_col=0, parse_dates=True).breakeven_gap
gap.index = gap.index.to_period("M")
signal = gap.shift(1)  # gap known at the end of the following month

# ---------- Part 1: the funds ----------
tr = pd.read_csv(os.path.join(DATA, "other", "ltpz_tlt_total_return_monthly.csv"), index_col=0, parse_dates=True)
tr.index = tr.index.to_period("M")
tr = tr[~tr.index.duplicated(keep="last")]
ret = tr.pct_change().dropna()
bill = (fred("DTB3").resample("MS").mean() / 100 / 12)
bill.index = bill.index.to_period("M")
sw = W_LTPZ * ret.ltpz_tr + W_CASH * bill.reindex(ret.index) - ret.tlt_tr
sw = sw.dropna()
sw = sw[sw.index <= pd.Period("2026-11", "M")]  # last full month
sw.rename("switch").to_frame().round(5).to_csv(os.path.join(RESULTS, "switch_monthly_funds.csv"))

def forward(series, h):
    """compounded return over the next h months and the worst point along the way, from each month-end."""
    out = []
    v = series.values
    for i in range(len(v)):
        if i + h > len(v):
            out.append((np.nan, np.nan))
            continue
        path = np.cumprod(1 + v[i:i + h])
        out.append((path[-1] - 1, min(0, path.min() - 1)))
    return pd.DataFrame(out, index=series.index, columns=[f"ret_{h}m", f"worst_{h}m"])

f6, f12 = forward(sw, 6), forward(sw, 12)
fw = pd.concat([f6, f12], axis=1)
# forward returns start the month after the decision month
fw = fw.shift(-1)
fw["signal"] = signal.reindex(fw.index)

print("Part 1. The switch on the funds, Oct 2009 to Nov 2026 (per $100 of TLT replaced, %)")
print(f"  months: {len(sw)}; average month {sw.mean()*100:+.2f}; monthly volatility {sw.std()*100:.2f}; "
      f"annualised {sw.std()*np.sqrt(12)*100:.1f}")
print(f"  whole period, compounded: {(np.prod(1+sw)-1)*100:+.1f}")
for lab, m in [("all months", fw.signal.notna()), ("gap >= 0.5", fw.signal >= 0.5), ("gap >= 0.6", fw.signal >= 0.6),
               ("gap >= 0.7", fw.signal >= 0.7)]:
    x = fw[m]
    for h in (6, 12):
        r = x[f"ret_{h}m"].dropna() * 100
        w = x[f"worst_{h}m"].dropna() * 100
        if len(r) == 0:
            print(f"  {lab:11s} {h:2d}m: no complete windows")
            continue
        print(f"  {lab:11s} {h:2d}m: n={len(r):3d}  mean {r.mean():+5.1f}  median {r.median():+5.1f}  "
              f"positive {(r>0).mean()*100:3.0f}%  worst along the way: median {w.median():+5.1f}, worst {w.min():+5.1f}")
wide = fw[fw.signal >= 0.6]
print("  months with gap >= 0.6 (signal month, forward 12m %, worst along the way %):")
for p, r in wide.iterrows():
    print(f"    {p}  gap {r.signal:.2f}  6m {r.ret_6m*100:+5.1f}  12m {r.ret_12m*100:+5.1f}  worst12 {r.worst_12m*100:+5.1f}"
          if pd.notna(r.ret_12m) else f"    {p}  gap {r.signal:.2f}  (window not complete)")

# ---------- Part 2: rebuilt from yields, back to 2004 ----------
# duration-matched long 20y TIPS / short 20y nominal: monthly return ~ D x change in breakeven
# + (inflation accrual - breakeven/12). D is the duration of a 20-year par bond at the real yield.
r20, n20 = fred("DFII20").resample("ME").last(), fred("DGS20").resample("ME").last()
be = (n20 - r20).dropna()
be.index = be.index.to_period("M")
r20.index = r20.index.to_period("M")
y = r20.reindex(be.index) / 100
D = (1 - (1 + y / 2) ** -40) / y
cpi = fred("CPIAUCNS")
cpi.index = cpi.index.to_period("M")
accrual = cpi.pct_change().shift(3)  # reference CPI runs three months behind; month-average approximation
recon = (D.shift(1) * be.diff() / 100 + accrual.reindex(be.index) - be.shift(1) / 100 / 12).dropna()
both = pd.concat([recon.rename("rebuilt"), sw.rename("funds")], axis=1).dropna()
print(f"\nPart 2. Rebuilt from 20-year yields, {recon.index[0]} to {recon.index[-1]}")
print(f"  check against the funds, {both.index[0]} to {both.index[-1]}: correlation of monthly returns {both.corr().iloc[0,1]:.2f}, "
      f"volatility rebuilt {both.rebuilt.std()*100:.2f} vs funds {both.funds.std()*100:.2f}")
g6, g12 = forward(recon, 6), forward(recon, 12)
rw = pd.concat([g6, g12], axis=1).shift(-1)
rw["signal"] = signal.reindex(rw.index)
for lab, m in [("all months", rw.signal.notna()), ("gap >= 0.6", rw.signal >= 0.6), ("gap >= 0.7", rw.signal >= 0.7),
               ("gap >= 0.8", rw.signal >= 0.8)]:
    x = rw[m]
    for h in (6, 12):
        r = x[f"ret_{h}m"].dropna() * 100
        w = x[f"worst_{h}m"].dropna() * 100
        print(f"  {lab:11s} {h:2d}m: n={len(r):3d}  mean {r.mean():+5.1f}  median {r.median():+5.1f}  "
              f"positive {(r>0).mean()*100:3.0f}%  worst along the way: median {w.median():+5.1f}, worst {w.min():+5.1f}")
ep = rw[rw.signal >= 0.7].dropna(subset=["ret_12m"])
print("  by decision month, gap >= 0.7:")
for p, r in ep.iterrows():
    print(f"    {p}  gap {r.signal:.2f}  6m {r.ret_6m*100:+6.1f}  12m {r.ret_12m*100:+6.1f}  worst12 {r.worst_12m*100:+6.1f}")
pd.concat([fw.add_prefix("funds_"), rw.add_prefix("rebuilt_")], axis=1).round(4).to_csv(os.path.join(RESULTS, "switch_backtest.csv"))

# ---------- Part 3: breakeven volatility, and target vs stop ----------
long_be = ((fred("DGS20") - fred("DFII20")) + (fred("DGS30") - fred("DFII30"))) / 2
long_be = long_be.dropna()
be20 = (fred("DGS20") - fred("DFII20")).dropna()
print(f"\nPart 3. Long breakeven (avg of 20y and 30y), daily since {long_be.index[0]:%Y-%m-%d}")
for lab, s in [("long (20y+30y)", long_be), ("20y only, from 2004", be20)]:
    for h in (63, 252):
        ch = (s.shift(-h) - s).dropna() * 100
        print(f"  {lab:20s} {h:3d}-day changes: sd {ch.std():5.1f} bp, middle half {ch.quantile(.25):+.0f} to {ch.quantile(.75):+.0f} bp, "
              f"5th-95th {ch.quantile(.05):+.0f} to {ch.quantile(.95):+.0f} bp")

def first_hit(s, start_idx, up, down, horizon=252):
    base = s.iloc[start_idx]
    path = s.iloc[start_idx + 1:start_idx + 1 + horizon] - base
    hu = path[path >= up / 100]
    hd = path[path <= -down / 100]
    tu = hu.index[0] if len(hu) else None
    td = hd.index[0] if len(hd) else None
    if tu is None and td is None:
        return "neither"
    if td is None or (tu is not None and tu < td):
        return "target"
    return "stop"

be_m = long_be.copy()
idx_by_month = {}
for i, d in enumerate(be_m.index):
    idx_by_month[d.to_period("M")] = i  # last trading day of each month
months = [m for m in sorted(idx_by_month) if m in signal.index and pd.notna(signal[m])]
print("  which comes first within 12 months, deciding at each month-end (long breakeven):")
rows = []
for up, down in [(25, 25), (35, 35), (25, 40), (40, 40)]:
    for lab, cond in [("all months", lambda g: True), ("gap >= 0.6", lambda g: g >= 0.6), ("gap >= 0.7", lambda g: g >= 0.7)]:
        res = []
        for m in months:
            i = idx_by_month[m]
            if i + 252 >= len(be_m) or not cond(signal[m]):
                continue
            res.append(first_hit(be_m, i, up, down))
        if not res:
            continue
        r = pd.Series(res).value_counts()
        n = len(res)
        rows.append(dict(target_bp=up, stop_bp=down, sample=lab, n=n, target=r.get("target", 0), stop=r.get("stop", 0),
                         neither=r.get("neither", 0)))
        print(f"    +{up}/-{down} bp, {lab:10s}: n={n:3d}  target first {r.get('target',0)/n*100:3.0f}%  "
              f"stop first {r.get('stop',0)/n*100:3.0f}%  neither {r.get('neither',0)/n*100:3.0f}%")
pd.DataFrame(rows).to_csv(os.path.join(RESULTS, "target_stop_first.csv"), index=False)

# the rebuilt record without the 2008-09 crisis, which dominates it
xc = ep[(ep.index < pd.Period("2008-09", "M")) | (ep.index > pd.Period("2009-12", "M"))]
print(f"\n  rebuilt, gap >= 0.7, leaving out Sep 2008 - Dec 2009: n={len(xc)}  12m mean {xc.ret_12m.mean()*100:+.1f}  "
      f"positive {(xc.ret_12m>0).sum()} of {len(xc)}  worst along the way {xc.worst_12m.min()*100:+.1f}; "
      f"6m positive {(xc.ret_6m>0).sum()} of {len(xc)}")
wf = fw[(fw.signal >= 0.6)].dropna(subset=["ret_12m"])
print(f"  funds, gap >= 0.6: 6m positive {(wf.ret_6m>0).sum()} of {len(wf)}, 12m positive {(wf.ret_12m>0).sum()} of {len(wf)}")
