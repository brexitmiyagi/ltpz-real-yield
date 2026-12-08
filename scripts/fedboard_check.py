# An independent check on the 2036-2046 real forward, from the Federal Reserve Board's own
# published curves (Gurkaynak, Sack and Wright): the TIPS curve (feds200805.csv, zero yields
# TIPSY02-TIPSY20) and the nominal Treasury curve (feds200628.csv, SVENY01-SVENY30). Both are
# continuously compounded zero-coupon yields, so the 10-to-20-year forward is
# (20*y20 - 10*y10)/10 on each, and real and nominal are measured the same way.
# The Board files are staff research products, updated with a lag; the latest date is printed.
import os
import pandas as pd
from common import DATA, RESULTS

def board(name):
    path = os.path.join(DATA, "other", name)
    lines = open(path).read().splitlines()
    hdr = next(i for i, l in enumerate(lines) if l.startswith("Date,"))
    x = pd.read_csv(path, skiprows=hdr, index_col=0, parse_dates=True, na_values=["NA"])
    return x

tips = board("feds200805.csv")
nom = board("feds200628.csv")
fr = ((20 * tips.TIPSY20 - 10 * tips.TIPSY10) / 10).dropna()
fn = ((20 * nom.SVENY20 - 10 * nom.SVENY10) / 10).dropna()
m = pd.DataFrame({"real": fr.resample("ME").last(), "nominal": fn.resample("ME").last()}).dropna()
m["breakeven"] = m.nominal - m.real
m = m[m.index >= "2003-06-30"]
m.round(4).to_csv(os.path.join(RESULTS, "fedboard_forwards.csv"))

last_day = fr.index[-1]
now = fr.iloc[-1]
pre = m.real[m.index < "2026-01-01"]
y26 = m.real["2026"]
print(f"Fed Board TIPS curve, 10-to-20-year real forward (2036-2046), latest {last_day:%d %b %Y}: {now:.2f}")
print(f"  month-ends {m.index[0]:%b %Y}-{m.index[-1]:%b %Y}: median {m.real.median():.2f}; 2003-07 median {m.real['2003':'2007'].median():.2f}; "
      f"highest 2003-2025 {pre.max():.2f} ({pre.idxmax():%b %Y}); 2026 high {y26.max():.2f} ({y26.idxmax():%b %Y}); "
      f"latest above every month 2003-2025: {'yes' if now > pre.max() else 'no'}")
mine = pd.read_csv(os.path.join(RESULTS, "forward_robustness.csv"), index_col=0, parse_dates=True)
mine_m = mine.fit_all.resample("ME").last()
j = pd.concat([m.real, mine_m], axis=1, keys=["board", "mine"]).dropna()
print(f"  against my curve fit, same month-ends ({len(j)}): correlation {j.board.corr(j.mine):.3f}; mean gap (mine minus Board) {(j.mine - j.board).mean():+.2f}; "
      f"Nov 2026: mine {j.mine['2026-11'].iloc[0]:.2f}, Board {j.board['2026-11'].iloc[0]:.2f}")
a, b = pd.Timestamp("2024-12-31"), m.index[-1]
d = m.loc[b] - m.loc[a]
print(f"Dec 2024 -> {b:%b %Y}, Board curves, 10-to-20-year forwards: real {m.loc[a,'real']:.2f} -> {m.loc[b,'real']:.2f} ({d.real:+.2f}); "
      f"nominal {m.loc[a,'nominal']:.2f} -> {m.loc[b,'nominal']:.2f} ({d.nominal:+.2f}); breakeven {m.loc[a,'breakeven']:.2f} -> {m.loc[b,'breakeven']:.2f} ({d.breakeven:+.2f})")
