# Supply: is the deficit pushing long real yields up, and is Treasury flooding the TIPS market?
# Deficit: Monthly Treasury Statement table 1, fiscal-year-to-date at September (line 280 in this
# extract is the current fiscal year's year-to-date deficit). GDP: FRED GDP, nominal, SAAR.
# Debt mix: MSPD table 1 (debt_management.py prints the same mix).
import os
import json
from common import DATA, fred

def fy_deficit(path):
    rows = json.load(open(os.path.join(DATA, "other", path)))["data"]
    ytd = [r for r in rows if r["classification_desc"] == "Year-to-Date" and r.get("line_code_nbr") == "280"]
    return float(ytd[0]["current_month_dfct_sur_amt"]) / 1e9

d26, d25 = fy_deficit("mts_table1_2026-09.json"), fy_deficit("mts_table1_2025-09.json")
gdp = fred("GDP")
g26, g25 = gdp["2025-10-01":"2026-07-01"].mean(), gdp["2024-10-01":"2025-07-01"].mean()
print(f"Federal deficit: FY2026 ${d26:,.0f}bn ({d26/g26*100:.1f}% of GDP), FY2025 ${d25:,.0f}bn ({d25/g25*100:.1f}%)")

# February 30-year TIPS auctions: new issue or reopening? (Treasury auction data, FiscalData API)
auc = json.load(open(os.path.join(DATA, "other", "tips_auctions_2015on.json")))["data"]
feb30 = [a for a in auc if a["auction_date"][5:7] == "02" and a["maturity_date"][:4] == str(int(a["auction_date"][:4]) + 30)]
print("February 30-year TIPS auctions: " + ", ".join(f"{a['auction_date']} {'reopening' if a['reopening'] == 'Yes' else 'new issue'}" for a in feb30))
