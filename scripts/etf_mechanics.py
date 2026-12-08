# How LTPZ's index moves bonds in and out, and what that means in February.
# Index rule (LTPZ summary prospectus, 27 Oct 2026): TIPS with at least 15 years
# to maturity and at least $1bn outstanding, rebalanced monthly.
import os
import re
import datetime as dt
import pandas as pd
from common import DATA, nport_holdings

print(open(os.path.join(DATA, "other", "ltpz_497k_2026-10-27_excerpt.txt")).read()[300:760])


def held(q):
    h, _ = nport_holdings(q)
    return h.set_index("maturity").value / 1e6


dec, mar, sep = held("2025-12-31"), held("2026-03-31"), held("2026-09-30")
print("\nLast February's roll, from the N-PORT holdings:")
print(f"  31 Dec 2025: oldest {dec.index.min()} (${dec[dec.index.min()]:.1f}m), newest {dec.index.max()}")
print(f"  31 Mar 2026: oldest {mar.index.min()}, newest {mar.index.max()} (${mar[mar.index.max()]:.1f}m)")
print(f"  out: {sorted(set(dec.index) - set(mar.index))}  in: {sorted(set(mar.index) - set(dec.index))}")

# next roll: the Feb 2042 bond falls under 15 years during February 2027
mat = dt.date(2042, 2, 15)
for d in (dt.date(2027, 1, 31), dt.date(2027, 2, 28)):
    print(f"  years left on the Feb 2042 bond at {d}: {(mat - d).days/365.25:.2f}")
w = sep / sep.sum() * 100
print(f"  Feb 2042 bond weight in LTPZ at 30 Sep 2026: {w['2042-02-15']:.2f}% (${sep['2042-02-15']:.1f}m)")
txt = open(os.path.join(DATA, "other", "treasury_tentative_auction_schedule.txt")).read()
m = re.search(r"30-Year TIPS\s+\S*\s*(\w{3}, \w{3} \d+, \d{4})\s+(\w{3}, \w{3} \d+, \d{4})\s+(\w{3}, \w{3} \d+, \d{4})\s+(\w{3}, \w{3} \d+, \d{4})", txt)
print(f"  new 30-year TIPS: announce {m.group(1)}, auction {m.group(2)}, settle {m.group(3)}, matures {m.group(4)}")
