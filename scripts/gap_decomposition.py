# How much of each move in the gap was TIPS, and how much was the model?
# gap = model compensation (expected inflation + risk premium) - 10-year breakeven.
# A switch out of nominals into TIPS only earns the breakeven part. If the gap closes because
# the model's number falls (swaps and surveys come down to meet TIPS), the switch earns nothing.
import os
import pandas as pd
from common import RESULTS

d = pd.read_csv(os.path.join(RESULTS, "tips_vs_cleveland_model.csv"), index_col=0, parse_dates=True)
d["comp"] = d.expected_inflation_10y + d.inflation_risk_premium

def split(a, b):
    ga, gb = d.breakeven_gap[a], d.breakeven_gap[b]
    dc, dbe = d.comp[b] - d.comp[a], d.be10[b] - d.be10[a]
    return ga, gb, dc, dbe

print("Gap closing over the 12 months after each entry (episode first month at 0.7+) and each peak, points")
print("  start      gap -> 12m later   model compensation   10y breakeven   share of the closing from TIPS")
rows = []
for s in ["2003-01", "2007-06", "2008-09", "2008-11", "2015-09", "2016-01", "2018-12"]:
    a = pd.Timestamp(s + "-01")
    b = a + pd.DateOffset(months=12)
    ga, gb, dc, dbe = split(a, b)
    closed = ga - gb
    share = dbe / closed * 100 if closed > 0 else float("nan")
    rows.append(dict(start=s, gap_start=ga, gap_end=gb, model_change=dc, breakeven_change=dbe, tips_share_pct=share))
    print(f"  {s}   {ga:.2f} -> {gb:.2f}        {dc:+.2f}               {dbe:+.2f}           {share:5.0f}%")
pd.DataFrame(rows).round(3).to_csv(os.path.join(RESULTS, "gap_decomposition.csv"), index=False)
ent = pd.DataFrame(rows).iloc[[0, 1, 2, 4, 6]]
tot_closed = (ent.gap_start - ent.gap_end).sum()
print(f"  the five entries together: gap closed {tot_closed:.2f} points, breakevens supplied {ent.breakeven_change.sum():+.2f} "
      f"({ent.breakeven_change.sum()/tot_closed*100:.0f}%)")

print("\nThis widening, points")
for a, b in [("2026-06-01", "2026-11-01"), ("2026-09-01", "2026-11-01"), ("2025-11-01", "2026-11-01")]:
    ga, gb, dc, dbe = split(pd.Timestamp(a), pd.Timestamp(b))
    widened = gb - ga
    print(f"  {a[:7]} to {b[:7]}: gap {ga:.2f} -> {gb:.2f} (+{widened:.2f}); model {dc:+.2f}, breakeven {dbe:+.2f}; "
          f"TIPS cheapening is {-dbe/widened*100:.0f}% of the widening")
ei1 = pd.read_csv(os.path.join(RESULTS, "..", "data", "other", "cleveland_expected_inflation.csv"), index_col=0, parse_dates=True)
ei1.columns = [c.strip() for c in ei1.columns]
print(f"\nCleveland 1-year expected inflation, Nov 2026: {ei1['1 year Expected Inflation'].iloc[-1]*100:.2f}% (used as the market-anchored CPI path)")
for a in ("2025-11-01", "2026-06-01", "2026-09-01", "2026-11-01"):
    r = d.loc[a]
    print(f"  {a[:7]}: model expected inflation {r.expected_inflation_10y:.2f} + risk premium {r.inflation_risk_premium:.2f} = {r.comp:.2f}; breakeven {r.be10:.2f}")

# the same split at 30 years: model expected inflation only (it publishes no 30-year risk premium)
from common import fred
ei = pd.read_csv(os.path.join(RESULTS, "..", "data", "other", "cleveland_expected_inflation.csv"), index_col=0, parse_dates=True)
ei.columns = [c.strip() for c in ei.columns]
ei30 = ei["30 year Expected Inflation"] * 100
be30 = (fred("DGS30") - fred("DFII30")).resample("MS").mean()
g30 = (ei30 - be30).dropna()
print("\n30 years: model expected inflation minus 30-year breakeven (no risk premium), points")
for a, b in [("2025-11-01", "2026-11-01"), ("2026-06-01", "2026-11-01"), ("2026-09-01", "2026-11-01")]:
    a, b = pd.Timestamp(a), pd.Timestamp(b)
    w = g30[b] - g30[a]
    dm, dbe = ei30[b] - ei30[a], be30[b] - be30[a]
    print(f"  {a:%Y-%m} to {b:%Y-%m}: gap {g30[a]:.2f} -> {g30[b]:.2f} ({w:+.2f}); model {dm:+.2f}, breakeven {dbe:+.2f}; "
          f"TIPS share of the widening {(-dbe/w*100 if w > 0 else float('nan')):.0f}%")

g = d.breakeven_gap
print(f"\nSd of 3-month changes in the 10y gap since 2003: {(g - g.shift(3)).dropna().std():.2f} pts")
