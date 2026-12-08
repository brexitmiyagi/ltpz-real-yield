# Does it matter which month you start the switch in? The carry is negative into March because
# November and December CPI usually fall before seasonal adjustment. If the market doesn't fully
# price that, starting in March should beat starting in December.
import os
import numpy as np
import pandas as pd
from common import RESULTS

bt = pd.read_csv(os.path.join(RESULTS, "switch_backtest.csv"), index_col=0)
bt.index = pd.PeriodIndex(bt.index, freq="M")
f = bt[["funds_ret_3m"]] if "funds_ret_3m" in bt else None

sw = pd.read_csv(os.path.join(RESULTS, "switch_monthly_funds.csv"), index_col=0).switch
sw.index = pd.PeriodIndex(sw.index, freq="M")

print("Switch on the funds, average return by calendar month, % per $100 of TLT replaced (Oct 2009 - Nov 2026)")
by = sw.groupby(sw.index.month)
for m in range(1, 13):
    s = by.get_group(m)
    print(f"  {m:2d}: {s.mean()*100:+.2f}  (positive {(s>0).mean()*100:3.0f}% of {len(s)})")
dec_feb = sw[sw.index.month.isin([12, 1, 2])]
mar_may = sw[sw.index.month.isin([3, 4, 5])]
print(f"  December to February: {dec_feb.mean()*100:+.2f} a month; March to May: {mar_may.mean()*100:+.2f} a month")

def fwd(series, start_month, h=12):
    out = []
    v = series
    for p in v.index:
        if p.month != start_month:
            continue
        w = v[(v.index > p) & (v.index <= p + h)]
        if len(w) == h:
            out.append((p, np.prod(1 + w.values) - 1))
    return pd.Series(dict(out))

print("\n12 months starting at the end of each month (entered at that month-end):")
for m, lab in [(11, "end of November (start in December)"), (2, "end of February (start in March)")]:
    r = fwd(sw, m) * 100
    print(f"  {lab:38s}: mean {r.mean():+.2f}, median {r.median():+.2f}, positive {(r>0).mean()*100:.0f}% of {len(r)}")
gap = bt["funds_signal"]
for m, lab in [(11, "Nov-end"), (2, "Feb-end")]:
    r = fwd(sw, m) * 100
    g = gap.reindex(r.index)
    print(f"  {lab}, years with the gap at 0.5 or wider: {', '.join(f'{p.year} {v:+.1f}' for p, v in r[g >= 0.5].items()) or 'none'}")
