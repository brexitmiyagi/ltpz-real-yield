# The exact tables behind the charts in the article, written to results/charts/.
import os
import numpy as np
import pandas as pd
from common import RESULTS, fred

OUT = os.path.join(RESULTS, "charts")
os.makedirs(OUT, exist_ok=True)
AS_OF = "2026-12-03"

# 1. long real yields, weekly
r = pd.concat({"20-year TIPS": fred("DFII20"), "30-year TIPS": fred("DFII30")}, axis=1, sort=True)[:AS_OF]
r = r.resample("W-FRI").last()
r.index = r.index.date
r.index.name = "week"
r.to_csv(os.path.join(OUT, "1_real_yields_weekly.csv"))
m = r.copy()
m.index = pd.to_datetime(m.index)
m = m.resample("ME").last()
m.index = m.index.strftime("%Y-%m")
m.index.name = "month"
m.to_csv(os.path.join(OUT, "1_real_yields_monthly.csv"))

# 2. every long TIPS auction
a = pd.read_csv(os.path.join(RESULTS, "long_tips_auctions.csv"))
a["label"] = a.auction_date.str[:7]
a[["label", "high_yield"]].rename(columns={"label": "auction", "high_yield": "real yield at auction"}).to_csv(
    os.path.join(OUT, "2_long_tips_auctions.csv"), index=False)

# 3. 30y real yield minus the Fed's real neutral (longer-run median less 2%)
g = pd.read_csv(os.path.join(RESULTS, "real30_vs_fed_neutral.csv"))
g["label"] = g.sep.str[:7]
g.loc[g.index[-1], "label"] = "Now"
g[["label", "gap30"]].rename(columns={"gap30": "30y real minus Fed real neutral"}).to_csv(
    os.path.join(OUT, "3_gap_to_fed_neutral.csv"), index=False)

# 4. holdings table
h = pd.read_csv(os.path.join(RESULTS, "ltpz_holdings_2026-09-30.csv"))
h["maturity"] = pd.to_datetime(h.maturity).dt.strftime("Feb %Y")
h.columns = ["Maturity", "Coupon %", "Weight %", "Price", "Real yield %", "Duration", "Fed owns %"]
h.round({"Weight %": 2, "Price": 2, "Real yield %": 2, "Duration": 1, "Fed owns %": 1}).to_csv(os.path.join(OUT, "4_holdings_table.csv"), index=False)

# 5. forecasters vs breakeven, scored
b = pd.read_csv(os.path.join(RESULTS, "breakeven_vs_spf.csv")).dropna()
b["gap"] = (b.spf - b.breakeven).round(2)
b["miss"] = (b.realized - b.breakeven).round(2)
b[["quarter", "gap", "miss"]].rename(columns={
    "gap": "Forecasters minus breakeven (pts)",
    "miss": "CPI over next 10 years minus breakeven (pts/yr)"}).to_csv(
    os.path.join(OUT, "5_spf_gap_scored.csv"), index=False)

# 6. what oil explains since 30 Sep (numbers printed by oil_and_breakevens.py)
brent = np.log(fred("DCOILBRENTEU"))
rows = []
for name, s in [("5-year breakeven", fred("T5YIE")), ("5y5y forward", fred("T5YIFR")),
                ("30-year breakeven", (fred("DGS30") - fred("DFII30")).dropna())]:
    d = pd.concat({"b": brent, "y": s}, axis=1, sort=True).dropna()
    w = d.resample("W-FRI").last().diff().dropna()["2023":"2026-09-30"]
    beta = np.linalg.lstsq(np.c_[np.ones(len(w)), w.b], w.y, rcond=None)[0][1]
    st, en = d[:"2026-09-30"].iloc[-1], d.iloc[-1]
    exp_ = beta * (en.b - st.b) * 100
    act = (en.y - st.y) * 100
    rows.append((name, round(exp_), round(act - exp_)))
pd.DataFrame(rows, columns=["", "Explained by Brent", "Not explained by Brent"]).to_csv(
    os.path.join(OUT, "6_oil_decomposition.csv"), index=False)

# 7. the 12-month grid
grid = pd.read_csv(os.path.join(RESULTS, "ltpz_12m_grid.csv"))
grid = grid.drop(columns="real_return_pct")
grid.columns = ["Real yield change (bp)", "CPI 2.0%", "CPI 2.5%", "CPI 3.0%", "CPI 3.5%"]
grid.to_csv(os.path.join(OUT, "7_twelve_month_grid.csv"), index=False)
print("chart tables written to", os.path.relpath(OUT))
