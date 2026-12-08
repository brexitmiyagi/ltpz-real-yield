# How cheap are TIPS against a model that never looks at TIPS?
# The Cleveland Fed's inflation model is built from Treasury yields, inflation
# swaps, CPI and surveys. It splits the 10-year nominal yield into a real rate,
# expected inflation and an inflation risk premium. Two gaps:
#   breakeven gap   = (expected inflation + inflation risk premium) - 10y TIPS breakeven
#   real-yield gap  = 10y TIPS real yield - model 10y real rate
# Both positive means TIPS are cheap against nominals and swaps.
import os
import pandas as pd
from common import DATA, RESULTS, fred

prem = pd.read_csv(os.path.join(DATA, "other", "cleveland_ten_year_premia.csv"), parse_dates=["Model Output Date"])
real = pd.read_csv(os.path.join(DATA, "other", "cleveland_real_rates.csv"), parse_dates=["Model Output Date"])
ei = pd.read_csv(os.path.join(DATA, "other", "cleveland_expected_inflation.csv"), parse_dates=["Model Output Date"])
prem = prem.set_index("Model Output Date")
real = real.set_index("Model Output Date")
ei = ei.set_index("Model Output Date")

d = pd.DataFrame({
    "expected_inflation_10y": prem["10 year Expected Inflation"],
    "inflation_risk_premium": prem["Inflation Risk Premium"],
    "real_risk_premium": prem["Real Risk Premium"],
    "model_real_10y": real["Real Rate 10-year "] * 100,
    "expected_inflation_30y": ei[" 30 year Expected Inflation"] * 100,
})
# monthly averages of the market series, matched to the model month
for name, s in [("tips10", "DFII10"), ("be10", "T10YIE"), ("n30", "DGS30"), ("r30", "DFII30")]:
    d[name] = fred(s).resample("MS").mean()
d["be30"] = d.n30 - d.r30
d["breakeven_gap"] = d.expected_inflation_10y + d.inflation_risk_premium - d.be10
d["real_yield_gap"] = d.tips10 - d.model_real_10y
d = d.dropna(subset=["breakeven_gap"])
d.round(3).to_csv(os.path.join(RESULTS, "tips_vs_cleveland_model.csv"))

now = d.iloc[-1]
m = d.index[-1].strftime("%b %Y")
print(f"Cleveland Fed model, {m} (market series are that month's averages)")
print(f"  10y expected inflation {now.expected_inflation_10y:.2f}%, inflation risk premium {now.inflation_risk_premium:.2f}, "
      f"real risk premium {now.real_risk_premium:.2f}, model 10y real rate {now.model_real_10y:.2f}%")
print(f"  inflation compensation in nominals (expected + risk premium): {now.expected_inflation_10y + now.inflation_risk_premium:.2f}%")
print(f"  10y TIPS breakeven {now.be10:.2f}%  -> breakeven gap {now.breakeven_gap:.2f} pts")
print(f"  10y TIPS real yield {now.tips10:.2f}%  -> real-yield gap {now.real_yield_gap:.2f} pts")
print(f"  30y expected inflation {now.expected_inflation_30y:.2f}% vs 30y breakeven {now.be30:.2f}% "
      f"({now.expected_inflation_30y - now.be30:.2f} below, before any risk premium)")

for col, label in [("breakeven_gap", "breakeven gap"), ("real_yield_gap", "real-yield gap")]:
    s = d[col]
    v = s.iloc[-1]
    before = s.iloc[:-1]
    last_higher = before[before >= v].index.max()
    print(f"  {label}: percentile since {s.index[0].year} {((s < v).mean())*100:.0f}; "
          f"last month at or above: {last_higher.strftime('%b %Y') if pd.notna(last_higher) else 'never'}; "
          f"series max {s.max():.2f} ({s.idxmax().strftime('%b %Y')})")

print("\nThe last time it was this wide: breakeven gap, every quarter-end Sep 2008 to Jun 2010")
print(d.loc["2008-09":"2010-06", ["breakeven_gap", "be10"]].iloc[::3].round(2).to_string())
