# The practical details a buyer needs: what LTPZ costs to hold and how much of it trades.
# Fee: LTPZ summary prospectus (SEC 497K filed 27 Oct 2026). Volume: Nasdaq daily history.
import os
import re
import pandas as pd
from common import DATA, RESULTS

txt = open(os.path.join(DATA, "sec", "ltpz_497k_2026-10-27.txt")).read()
fee = re.search(r"Total Annual Fund Operating Expenses\s*([0-9.]+%)", txt)
print(f"Total annual fund operating expenses (summary prospectus): {fee.group(1) if fee else 'not found in excerpt'}")

d = pd.read_csv(os.path.join(DATA, "other", "ltpz_daily_nasdaq.csv"), parse_dates=["date"]).sort_values("date").set_index("date")
d["dollars_m"] = d.close * d.volume / 1e6
print(f"Daily trading, {d.index[0]:%d %b} to {d.index[-1]:%d %b %Y} ({len(d)} sessions): "
      f"average {d.volume.mean():,.0f} shares, ${d.dollars_m.mean():.1f}m a day; median ${d.dollars_m.median():.1f}m; "
      f"last 20 sessions average ${d.dollars_m.tail(20).mean():.1f}m")
print(f"  close {d.close.iloc[-1]:.2f} on {d.index[-1]:%d %b %Y}")
d.round(3).to_csv(os.path.join(RESULTS, "ltpz_trading.csv"))
