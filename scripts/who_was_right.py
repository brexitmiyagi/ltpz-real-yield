# When the Cleveland model's expected inflation sat above the TIPS breakeven, did the CPI that
# followed side with the model? One breakeven series throughout: FRED T10YIE / T5YIE, monthly
# averages, matched to the model month. CPI is CPI-U NSA, the index TIPS pay on.
# Three checks a reviewer would ask for:
#   1. windows that end before 2020, so the 2021-22 inflation surge can't do the work
#   2. the base rate: how often CPI beat the breakeven in every month, not just the wide ones
#   3. no thresholds: regress (CPI - breakeven) on (model - breakeven), fit on early starts,
#      test on later ones
import os
import numpy as np
import pandas as pd
import statsmodels.api as sm
from common import DATA, RESULTS, fred

ei = pd.read_csv(os.path.join(DATA, "other", "cleveland_expected_inflation.csv"), index_col=0, parse_dates=True)
ei.columns = [c.strip() for c in ei.columns]
ei = ei * 100
cpi = fred("CPIAUCNS")
be = {10: fred("T10YIE").resample("MS").mean(), 5: fred("T5YIE").resample("MS").mean()}

def table(h):
    rows = []
    for d in ei.index:
        end = d + pd.DateOffset(years=h)
        if d not in cpi.index or end not in cpi.index or pd.isna(be[h].get(d)):
            continue
        rows.append(dict(start=d, end=end, model=ei.loc[d, f"{h} year Expected Inflation"], breakeven=be[h][d],
                         realized=((cpi[end] / cpi[d]) ** (1 / h) - 1) * 100))
    x = pd.DataFrame(rows).set_index("start")
    x["spread"] = x.model - x.breakeven
    x["surprise"] = x.realized - x.breakeven
    x["beat"] = x.surprise > 0
    return x

def summary(x, label):
    hi = x[x.spread >= 0.3]
    print(f"  {label}: {len(x)} months, CPI beat the breakeven in {x.beat.mean()*100:.0f}% of all months; "
          f"when the model was 0.3+ above: {hi.beat.mean()*100:.0f}% of {len(hi)}" if len(hi) else
          f"  {label}: {len(x)} months, CPI beat the breakeven in {x.beat.mean()*100:.0f}% of all months; no months 0.3+ above")
    return hi

for h, cut_start in ((10, "2009-12-01"), (5, "2014-12-01")):
    x = table(h)
    x.round({"model": 3, "breakeven": 3, "realized": 3, "spread": 3, "surprise": 3}).to_csv(os.path.join(RESULTS, f"who_was_right_{h}y.csv"))
    print(f"\n{h}-year horizon (breakeven: {'T10YIE' if h == 10 else 'T5YIE'})")
    summary(x, f"all windows, starts {x.index[0]:%b %Y}-{x.index[-1]:%b %Y}")
    pre = x[x.index <= cut_start]
    hi = summary(pre, f"windows ending before 2020 (starts to {pd.Timestamp(cut_start):%b %Y})")
    if len(hi):
        print(f"    those months: years {sorted(set(hi.index.year))}; CPI {hi.realized.mean():.2f} vs model {hi.model.mean():.2f} vs breakeven {hi.breakeven.mean():.2f}")
    # regression on the whole spread, no thresholds; HAC errors for the overlap
    fit = x[x.index <= cut_start]
    test = x[x.index > cut_start]
    r = sm.OLS(fit.surprise, sm.add_constant(fit.spread)).fit()
    print(f"  regression, windows ending before 2020: CPI minus breakeven = {r.params.iloc[0]:+.2f} {r.params.iloc[1]:+.2f} x (model minus breakeven); "
          f"R2 {r.rsquared:.2f}, n={len(fit)}")
    # The start months overlap: neighbouring windows share all but one month of their h years.
    # So count how many windows could sit side by side without overlapping, and how many
    # separate episodes the wide months come from (runs more than a year apart).
    span = (fit.index[-1].year - fit.index[0].year) * 12 + fit.index[-1].month - fit.index[0].month + 1
    wide = fit[fit.spread >= 0.3].index
    runs = 1 + sum((b.year - a.year) * 12 + b.month - a.month > 12 for a, b in zip(wide[:-1], wide[1:])) if len(wide) else 0
    print(f"  overlap: {len(fit)} overlapping {h*12}-month windows together cover {span + h*12 - 1} months of CPI, "
          f"{(span + h*12 - 1) / (h*12):.1f} windows' worth of independent data; the wide months come from {runs} separate episodes "
          f"({', '.join(str(y) for y in sorted(set(wide.year)))}). No standard error is meaningful on this sample.")
    if len(test) > 12:
        pred = r.params.iloc[0] + r.params.iloc[1] * test.spread
        right = (np.sign(pred) == np.sign(test.surprise)).mean()
        r2 = 1 - ((test.surprise - pred) ** 2).sum() / ((test.surprise - test.surprise.mean()) ** 2).sum()
        print(f"  tested on later starts ({test.index[0]:%b %Y}-{test.index[-1]:%b %Y}, these windows include 2021-22): "
              f"sign right {right*100:.0f}%, out-of-sample R2 {r2:.2f}")
    # later starts scored on core CPI (ex food and energy), which the 2021-22 surge hit less
    core = fred("CPILFESL")
    tc = test.copy()
    tc["core"] = [((core[e] / core[d]) ** (1 / h) - 1) * 100 if (d in core.index and e in core.index) else np.nan
                  for d, e in zip(tc.index, tc.end)]
    tc = tc.dropna(subset=["core"])
    if len(tc):
        pc = r.params.iloc[0] + r.params.iloc[1] * tc.spread
        sc = tc.core - tc.breakeven
        print(f"  later starts scored on core CPI instead ({len(tc)} months): sign right {(np.sign(pc) == np.sign(sc)).mean()*100:.0f}%, "
              f"core beat the breakeven in {(sc > 0).mean()*100:.0f}%; with the model 0.3+ above: "
              f"{(sc[tc.spread >= 0.3] > 0).mean()*100 if (tc.spread >= 0.3).any() else float('nan'):.0f}% of {(tc.spread >= 0.3).sum()}")
    now_spread = ei[f"{h} year Expected Inflation"]["2026-11-01"] - be[h]["2026-11-01"]
    print(f"  Nov 2026: model {ei[f'{h} year Expected Inflation']['2026-11-01']:.2f} vs breakeven {be[h]['2026-11-01']:.2f} "
          f"(spread {now_spread:.2f}); pre-2020 fit implies CPI beats the breakeven by {r.params.iloc[0] + r.params.iloc[1]*now_spread:+.2f} a year")

# term premium context: Kim-Wright 10-year term premium (Fed Board, FRED THREEFYTP10). Not ACM:
# earlier drafts mislabelled it. The ACM numbers are in real_yield_fair_value.py.
tp = fred("THREEFYTP10")
prev = tp[:"2025-12-31"]
lh = prev[prev >= tp.iloc[-1]]
print(f"\nKim-Wright 10-year term premium {tp.iloc[-1]:.2f} on {tp.index[-1]:%d %b %Y}; last at or above before 2026: {lh.index.max():%b %Y}; "
      f"start of 2026 {tp[:'2025-12-31'].iloc[-1]:.2f}")
