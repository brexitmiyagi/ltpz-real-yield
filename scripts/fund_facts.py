# The comparison LTPZ readers make: broad and short TIPS funds. Issuer-published figures, as shown on
# each fund page on the date noted (read 7-8 Dec 2026). LTPZ's real yield and duration are my own
# calculation from its holdings (ltpz_yield.py); its fee is from its summary prospectus.
# LTPZ distributions: Seeking Alpha dividend history (data/other/ltpz_distributions_2025_2026.csv).
import os
import pandas as pd
from common import DATA

FUNDS = [
    ("TIP", "iShares TIPS Bond", "0.18%", "6.21", "2.83%", "30 Nov 2026", "ishares.com/us/products/239467"),
    ("SCHP", "Schwab U.S. TIPS", "0.03%", "6.3", "not published", "31 Oct 2026 (duration)", "schwabassetmanagement.com/products/schp"),
    ("STIP", "iShares 0-5 Year TIPS Bond", "0.03%", "2.30", "3.26%", "4 Dec 2026", "ishares.com/us/products/239450"),
]
for t, n, er, d, ry, asof, src in FUNDS:
    print(f"{t} ({n}): expense ratio {er}, effective duration {d} years, real yield {ry}, as of {asof} [{src}]")

d = pd.read_csv(os.path.join(DATA, "other", "ltpz_distributions_2025_2026.csv"), parse_dates=["ex_date"])
end = pd.Timestamp("2026-12-08")
ttm = d[d.ex_date > end - pd.DateOffset(years=1)]
px = pd.read_csv(os.path.join(DATA, "other", "ltpz_daily_nasdaq.csv"), parse_dates=["date"]).sort_values("date").iloc[-1]
months = pd.period_range("2026-01", "2026-11", freq="M")
paid = set(d.ex_date.dt.to_period("M"))
none = [m.strftime("%b") for m in months if m not in paid]
print(f"LTPZ distributions, 12 months to {end:%d %b %Y}: ${ttm.amount.sum():.2f} a share ({len(ttm)} payments), "
      f"{ttm.amount.sum() / px.close * 100:.1f}% of the {px.date:%d %b} close ${px.close:.2f}; "
      f"largest {ttm.amount.max():.2f} ({ttm.loc[ttm.amount.idxmax(), 'ex_date']:%b %Y}); no distribution in 2026: {', '.join(none)}")
