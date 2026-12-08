# What TIPS actually got paid on through the October 2025 gap.
# BLS never collected October 2025 prices. The Treasury needed an October CPI
# for its 1 January 2026 reference CPI anyway, so it used the fallback in its
# TIPS rules: last available CPI grown at the last 12-month rate for one month.
# BLS then carried October prices and rents forward, which held the CPI level
# down until the April/October rent panel was collected again in April 2026.
import os
import pandas as pd
from common import DATA, RESULTS, fred

nsa = fred("CPIAUCNS")
sa = fred("CPIAUCSL")
ref = pd.read_csv(os.path.join(DATA, "other", "tips_ref_cpi_912810RA8.csv"), parse_dates=["index_date"]).set_index("index_date")

sep25, sep24 = nsa["2025-09-01"], nsa["2024-09-01"]
fallback = sep25 * (sep25 / sep24) ** (1 / 12)
print("October 2025 CPI-U (NSA) published by BLS:", "missing" if "2025-10-01" not in nsa.index else nsa["2025-10-01"])
print(f"Fallback: Sep 2025 {sep25:.3f} x (Sep 2025 / Sep 2024 {sep24:.3f})^(1/12) = {fallback:.3f}")
print(f"Treasury reference CPI for 1 Jan 2026: {ref.loc['2026-01-01','ref_cpi']:.3f}")
print(f"Reference CPI 1 Feb 2026 (November CPI): {ref.loc['2026-02-01','ref_cpi']:.3f}")
drop = ref.loc["2026-02-01", "ref_cpi"] / ref.loc["2026-01-01", "ref_cpi"] - 1
print(f"  change in TIPS principal over January 2026: {drop*100:.2f}% "
      f"(index ratio {ref.loc['2026-01-01','index_ratio']:.5f} -> {ref.loc['2026-02-01','index_ratio']:.5f}, 2043 bond)")
print(f"  back above the 1 Jan level on: {ref[(ref.index > '2026-01-01') & (ref.ref_cpi >= ref.loc['2026-01-01','ref_cpi'])].index.min().date()}")
print(f"  CPI-U (SA) year to Dec 2025: {(sa['2025-12-01']/sa['2024-12-01']-1)*100:.2f}%")

# how far the carry-forward held the CPI level down, Oct 2025 to Mar 2026
mlr = pd.read_csv(os.path.join(DATA, "other", "mlr_2026_counterfactual_oct2025.csv"))
w = pd.read_csv(os.path.join(DATA, "other", "bls_relative_importance_dec2025.csv")).set_index("item").cpi_u_weight / 100
wr, wo = w["Rent of primary residence"], w["Owners' equivalent rent of residences"]
rows = []
for a in mlr.approach.unique():
    r = mlr[(mlr.component == "rent") & (mlr.approach == a)].oct2025_1m_diff_pct.iloc[0]
    o = mlr[(mlr.component == "oer") & (mlr.approach == a)].oct2025_1m_diff_pct.iloc[0]
    rows.append((a, wr * r + wo * o))
u = pd.DataFrame(rows, columns=["approach", "cpi_level_understatement_pct"])
print("\nCPI-U level held down Oct 2025 - Mar 2026 by the rent/OER carry-forward (BLS MLR counterfactuals x Dec 2025 weights)")
for _, r in u.iterrows():
    print(f"  {r.approach:24s} {r.cpi_level_understatement_pct:.3f}%")
print(f"  range {u.cpi_level_understatement_pct.min():.2f}% to {u.cpi_level_understatement_pct.max():.2f}%; "
      f"interpolation (lowest error in BLS's own test) {u.set_index('approach').loc['interpolate','cpi_level_understatement_pct']:.2f}%")
print("  TIPS reference CPI dates affected: 1 Feb to 30 Jun 2026 (Nov 2025 - Mar 2026 CPI); corrected from 1 Jul 2026 (Apr 2026 CPI)")
print(f"  CPI-U (NSA) March to April 2026: {(nsa['2026-04-01']/nsa['2026-03-01']-1)*100:.2f}%")

# LTPZ's distributions, which pass the accretion through
dist = pd.read_csv(os.path.join(DATA, "other", "ltpz_distributions_2025_2026.csv"), parse_dates=["ex_date"])
print("\nLTPZ distributions by ex-date (Seeking Alpha dividend history)")
for _, r in dist.iterrows():
    print(f"  {r.ex_date.date()}  ${r.amount:.2f}")
months = set(dist.ex_date.dt.to_period("M"))
gap = [str(p) for p in pd.period_range("2025-11", "2026-12", freq="M") if p not in months]
print(f"  months with no distribution: {', '.join(gap)}")
q = dist[(dist.ex_date >= "2026-05-01") & (dist.ex_date <= "2026-07-31")].amount.sum()
print(f"  May-Jul 2026 total ${q:.2f}")
u.round(3).to_csv(os.path.join(RESULTS, "cpi_level_understatement.csv"), index=False)
ref.loc["2025-10-01":, ["ref_cpi", "index_ratio"]].resample("MS").first().to_csv(os.path.join(RESULTS, "tips_ref_cpi_monthly.csv"))
