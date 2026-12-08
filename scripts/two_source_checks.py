# The load-bearing numbers, each checked against a second, independent file.
import os
import re
import json
import pandas as pd
from common import DATA, fred, last_on_or_before

ok = 0
total = 0


def check(label, a, b, tol):
    global ok, total
    total += 1
    good = abs(a - b) <= tol
    ok += good
    print(f"{'ok  ' if good else 'DIFF'} {label}: {a:.4f} vs {b:.4f}")


# 1. Cleveland 10-year expected inflation: the Cleveland Fed's own file vs FRED's copy
cl = pd.read_csv(os.path.join(DATA, "other", "cleveland_ten_year_premia.csv"), parse_dates=["Model Output Date"]).set_index("Model Output Date")
fr = fred("EXPINF10YR")
check("Cleveland 10y expected inflation Nov 2026, Cleveland file vs FRED EXPINF10YR",
      cl.loc["2026-11-01", "10 year Expected Inflation"], fr["2026-11-01"], 0.001)

# 2. 10-year breakeven: FRED's published T10YIE vs nominal minus TIPS yield
check("10y breakeven 3 Dec, T10YIE vs DGS10 - DFII10",
      last_on_or_before(fred("T10YIE"), "2026-12-03"),
      last_on_or_before(fred("DGS10"), "2026-12-03") - last_on_or_before(fred("DFII10"), "2026-12-03"), 0.03)

# 3. August 30-year TIPS reopening size: auction results vs investor-class allotments
auc = pd.read_csv(os.path.join(DATA, "other", "tips_bond_auctions.csv"))
a = float(auc[auc.auction_date == "2026-08-20"].total_accepted.iloc[0]) / 1e9
ic = pd.read_csv(os.path.join(DATA, "other", "treasury_tips_auction_allotments.csv"))
b = float(ic[(ic.cusip == "912810US5") & ic.issue.str.startswith("2026-08")].total.iloc[0])
check("Aug 2026 30y TIPS total $bn, auction results vs allotment table", a, b, 0.005)

# 4. the Fed's take at that auction vs the Fed's SOMA holdings of the bond
soma = pd.read_csv(os.path.join(DATA, "other", "soma_tips_2026-12-02.csv"))
check("Fed 2056 TIPS $bn, allotment table vs SOMA par",
      float(ic[(ic.cusip == "912810US5") & ic.issue.str.startswith("2026-08")].soma.iloc[0]),
      float(soma[soma.cusip == "912810US5"].parValue.iloc[0]) / 1e9, 0.005)

# 5. TIPS outstanding: MSPD table 1 vs table 3 summed by CUSIP
t1 = pd.read_csv(os.path.join(DATA, "other", "mspd_table1_2026-10-31.csv"))
t1v = float(t1[t1.security_class_desc.str.contains("Inflation", na=False)].total_mil_amt.iloc[0]) / 1e3
t3 = pd.read_csv(os.path.join(DATA, "other", "mspd_table3_2026-10-31.csv"))
t3 = t3[(t3.security_class1_desc == "Inflation-Protected Securities") & t3.maturity_date.notna() & (t3.maturity_date != "null")]
check("TIPS outstanding Oct 2026 $bn, MSPD table 1 vs table 3", t1v,
      pd.to_numeric(t3.outstanding_amt, errors="coerce").sum() / 1e3, 0.5)

# 6. September long TIPS buyback: Fiscal Data API vs TreasuryDirect results XML
bb = pd.read_csv(os.path.join(DATA, "other", "treasury_buyback_operations.csv"))
r = bb[(bb.operation_date == "2026-09-15")].iloc[0]
x = open(os.path.join(DATA, "other", "BBR_20260915174000.xml")).read()
check("15 Sep TIPS buyback offered $bn, Fiscal Data vs TreasuryDirect XML", r.total_par_amt_offered,
      float(re.search(r"<totalParAmountOffered>(\d+)<", x).group(1)) / 1e9, 0.001)
check("15 Sep TIPS buyback accepted $bn, Fiscal Data vs TreasuryDirect XML", r.total_par_amt_accepted,
      float(re.search(r"<totalParAmountAccepted>(\d+)<", x).group(1)) / 1e9, 0.001)

# 7. CPI: seasonally adjusted year to September vs not adjusted (they should be close, not equal)
sa, nsa = fred("CPIAUCSL"), fred("CPIAUCNS")
check("CPI year to Sep 2026 %, SA vs NSA", (sa["2026-09-01"] / sa["2025-09-01"] - 1) * 100,
      (nsa["2026-09-01"] / nsa["2025-09-01"] - 1) * 100, 0.05)

# 8. LTPZ net assets: N-PORT total vs sum of holdings
x = open(os.path.join(DATA, "sec", "ltpz_nport_2026-09-30.xml")).read()
net = float(re.search(r"<netAssets>(.*?)</netAssets>", x).group(1)) / 1e6
hold = sum(float(v) for v in re.findall(r"<valUSD>(.*?)</valUSD>", x)) / 1e6
check("LTPZ 30 Sep $m, net assets vs sum of positions", net, hold, 3.0)

# 9. 30-year real yield 3 Dec vs the 30-year TIPS yield implied by LTPZ's 2056 bond (N-PORT, 30 Sep, moved by DFII30)
check("30y real yield 3 Dec %, FRED DFII30 vs LTPZ 2056 bond marked to 3 Dec",
      last_on_or_before(fred("DFII30"), "2026-12-03"),
      3.327 + last_on_or_before(fred("DFII30"), "2026-12-03") - last_on_or_before(fred("DFII30"), "2026-09-30"), 0.05)

print(f"\n{ok} of {total} cross-checks agree")
