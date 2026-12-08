# Step 2 of 2. Read the frozen rule and run it once on 2015-2026. One trade per episode.
# The switch is $82 LTPZ + $18 bills against $100 TLT. Returns come from the funds where they
# exist (Oct 2009 on) and from the yield rebuild (switch_backtest.py) for the earlier years.
# A stop exits at the end of the month in which the 20-year breakeven first closes beyond it.
import os
import json
import numpy as np
import pandas as pd
from common import RESULTS, fred

rule = json.load(open(os.path.join(RESULTS, "frozen_rule.json")))
T, STOP, H, RESET = rule["entry_gap"], rule["stop_bp"], rule["horizon_months"], rule["reset_months_below"]

gap = pd.read_csv(os.path.join(RESULTS, "tips_vs_cleveland_model.csv"), index_col=0, parse_dates=True).breakeven_gap
gap.index = gap.index.to_period("M")
funds = pd.read_csv(os.path.join(RESULTS, "switch_monthly_funds.csv"), index_col=0).switch
funds.index = pd.PeriodIndex(funds.index, freq="M")

# yield rebuild, same as switch_backtest.py part 2
r20, n20 = fred("DFII20").resample("ME").last(), fred("DGS20").resample("ME").last()
be_m = (n20 - r20).dropna()
be_m.index = be_m.index.to_period("M")
r20.index = r20.index.to_period("M")
y = r20.reindex(be_m.index) / 100
D = (1 - (1 + y / 2) ** -40) / y
cpi = fred("CPIAUCNS")
cpi.index = cpi.index.to_period("M")
rebuilt = (D.shift(1) * be_m.diff() / 100 + cpi.pct_change().shift(3).reindex(be_m.index) - be_m.shift(1) / 100 / 12).dropna()
be20 = (fred("DGS20") - fred("DFII20")).dropna()

def run(series, start, end, label):
    trades = []
    months = [p for p in gap.index if pd.Period(start, "M") <= p <= pd.Period(end, "M")]
    busy_until = None
    for m in months:
        prev = gap.loc[m - RESET:m - 1]
        if gap[m] < T or len(prev) < RESET or (prev >= T).any():
            continue
        p = m + 1  # decision month-end
        if busy_until is not None and p <= busy_until:
            continue
        window = series[(series.index > p) & (series.index <= p + H)]
        if len(window) < H:
            trades.append(dict(signal=str(m), gap=gap[m], entry=str(p), result=np.nan, exit="open", stopped=False))
            continue
        entry_day = be20[:p.to_timestamp(how="end")].index[-1]
        path = be20[entry_day:(p + H).to_timestamp(how="end")]
        hit = path[(path - path.iloc[0]) * 100 <= -STOP]
        stopped = len(hit) > 0
        last = hit.index[0].to_period("M") if stopped else p + H
        w = window[window.index <= last]
        trades.append(dict(signal=str(m), gap=round(gap[m], 2), entry=str(p), exit=str(last), stopped=stopped,
                           result=round((np.prod(1 + w.values) - 1) * 100, 1),
                           worst=round(min(0, (np.cumprod(1 + w.values).min() - 1) * 100), 1)))
        busy_until = last
    t = pd.DataFrame(trades)
    print(f"\n{label}: {start} to {end}")
    if t.empty:
        print("  no trades")
        return t
    print(t.to_string(index=False))
    done = t.dropna(subset=["result"])
    if len(done):
        print(f"  closed trades {len(done)}: average {done.result.mean():+.1f}, positive {(done.result>0).sum()} of {len(done)}, "
              f"stopped {done.stopped.sum()}")
    return t

print(f"Frozen rule: enter when the gap is at or above {T} (after {RESET} months below), hold {H} months, "
      f"stop if the 20-year breakeven falls {STOP} bp")
ins = run(rebuilt, "2003-01", "2014-12", "Built on (in sample, rebuilt from yields)")
oos_f = run(funds, "2015-01", "2026-11", "The test (out of sample, LTPZ and TLT themselves)")
oos_r = run(rebuilt, "2015-01", "2026-11", "Same test on the yield rebuild, as a check")

# confidence range by episode: resample closed trades with replacement
rng = np.random.default_rng(7)
allres = pd.concat([ins.dropna(subset=["result"]).result, oos_f.dropna(subset=["result"]).result]).values
for lab, arr in [("all closed episodes (in-sample rebuilt + out-of-sample funds)", allres),
                 ("out of sample only", oos_f.dropna(subset=["result"]).result.values)]:
    if len(arr) < 2:
        continue
    bs = np.array([rng.choice(arr, len(arr)).mean() for _ in range(20000)])
    print(f"\nBootstrap by episode, {lab}: n={len(arr)}, mean {arr.mean():+.1f}, "
          f"90% range {np.percentile(bs,5):+.1f} to {np.percentile(bs,95):+.1f}, "
          f"share of resamples above zero {(bs>0).mean()*100:.0f}%")
print(f"\nToday: gap {gap.iloc[-1]:.2f} ({gap.index[-1]}), rule threshold {T}; "
      f"months at or above in the current run: {int((gap.loc['2026-01':] >= T).sum())}")
pd.concat([ins.assign(period="in sample"), oos_f.assign(period="out of sample")]).to_csv(
    os.path.join(RESULTS, "frozen_rule_trades.csv"), index=False)
entry_day = be20[:pd.Period("2026-11", "M").to_timestamp(how="end")].index[-1]
lvl = be20[entry_day]
print(f"Open trade: 20-year breakeven at entry ({entry_day:%d %b %Y}) {lvl:.2f}%, frozen stop level {lvl - STOP/100:.2f}%; "
      f"latest {be20.iloc[-1]:.2f}% ({be20.index[-1]:%d %b %Y})")

# how many episodes would it take to tell?
res = pd.concat([ins.dropna(subset=["result"]).result, oos_f.dropna(subset=["result"]).result]).values
sd = res.std(ddof=1)
for effect in (2.0, 3.0):
    n = ((1.96 + 0.84) * sd / effect) ** 2
    print(f"Episodes needed to detect a true average of +{effect:.0f} points (80% power, 5% two-sided), with episode sd {sd:.1f}: about {n:.0f}")
print("  at roughly five episodes in 20 years, that is decades of history")
