# The risk side of a five-year Buy.
# 1. How often have real yields risen by more than the zero-real-return line (1.07 points for
#    LTPZ, from real_yield_fair_value.py) over five years? Monthly, overlapping windows.
# 2. LTPZ's worst peak-to-trough fall, monthly total return (Seeking Alpha series in data/other).
# 3. The base rate for the rates view: how often the 30-year real yield was lower 13 months later.
# 4. What the 30-year real yield did after the first hikes of 2015 and 2022, and since Sep 2026.
import os
import pandas as pd
from common import DATA, fred

LINE = 1.07
for s, start in (("DFII30", "2010-02-01"), ("DFII10", "2003-01-01")):
    m = fred(s).resample("MS").mean()
    m = m[m.index >= start]
    ch5 = (m.shift(-60) - m).dropna()
    print(f"{s}: 5-year changes, {len(ch5)} monthly starts {ch5.index[0]:%b %Y}-{ch5.index[-1]:%b %Y}: "
          f"rose more than {LINE:.2f} in {(ch5 > LINE).mean()*100:.0f}%; rose at all in {(ch5 > 0).mean()*100:.0f}%; "
          f"largest rise {ch5.max():+.2f} (from {ch5.idxmax():%b %Y}); median {ch5.median():+.2f}")
    big = ch5[ch5 > LINE]
    if len(big):
        print(f"  those starts: years {sorted(set(big.index.year))}, starting real yields {m[big.index].min():.2f} to {m[big.index].max():.2f}")
    hi = m >= m.quantile(0.9)
    ch5h = ch5[hi.reindex(ch5.index).fillna(False)]
    if len(ch5h):
        print(f"  starting from the top tenth of levels ({len(ch5h)} starts): rose more than {LINE:.2f} in {(ch5h > LINE).mean()*100:.0f}%, median {ch5h.median():+.2f}")
    ch13 = (m.shift(-13) - m).dropna()
    print(f"  13 months later: lower in {(ch13 < 0).mean()*100:.0f}% of {len(ch13)} months")

tr = pd.read_csv(os.path.join(DATA, "other", "ltpz_tlt_total_return_monthly.csv"), index_col=0, parse_dates=True)
for c in ("ltpz_tr", "tlt_tr"):
    x = tr[c]
    dd = x / x.cummax() - 1
    trough = dd.idxmin()
    peak = x[:trough].idxmax()
    rec = x[trough:][x[trough:] >= x[peak]]
    print(f"{c[:-3].upper()}: worst fall {dd.min()*100:.1f}% from {peak:%b %Y} to {trough:%b %Y}; "
          f"{'recovered ' + format(rec.index[0], '%b %Y') if len(rec) else 'not yet recovered by ' + format(x.index[-1], '%d %b %Y') + f' ({x.iloc[-1]/x[peak]*100-100:+.1f}% from the peak)'}")

r30 = fred("DFII30")
print("30-year real yield after first hikes:")
for d in ("2015-12-16", "2022-03-17", "2026-09-17"):
    d = pd.Timestamp(d)
    a = r30[:d].iloc[-1]
    end = d + pd.DateOffset(years=1)
    b, lab = (r30[:end].iloc[-1], "12 months later") if end <= r30.index[-1] else (r30.iloc[-1], f"to {r30.index[-1]:%d %b %Y}")
    print(f"  {d:%d %b %Y}: {a:.2f} -> {b:.2f} ({b-a:+.2f}, {lab})")
