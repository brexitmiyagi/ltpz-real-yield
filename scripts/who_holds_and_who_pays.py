# Who is holding TIPS, who is buying them at auction, and what the cheapness
# costs the Treasury in a year.
import os
import pandas as pd
from common import DATA, RESULTS, fred

# --- primary dealers' net TIPS positions, NY Fed, $ millions, weekly
pd_ = pd.read_csv(os.path.join(DATA, "other", "nyfed_dealer_tips_positions.csv"))
pd_["value_mil"] = pd.to_numeric(pd_.value_mil, errors="coerce")
pos = pd_.pivot_table(index="asofdate", columns="keyid", values="value_mil")
pos.index = pd.to_datetime(pos.index)
pos["total"] = pos[["PDPOSTIPS-L2", "PDPOSTIPS-G2", "PDPOSTIPS-G6L11", "PDPOSTIPS-G11"]].sum(axis=1, min_count=4)
pos = pos.dropna(subset=["total"])
t = pos.total
print("Primary dealer net TIPS positions (NY Fed, weekly)")
print(f"  latest {t.index[-1].date()}: ${t.iloc[-1]/1e3:.1f}bn; record ${t.max()/1e3:.1f}bn on {t.idxmax().date()}")
top = t.sort_values().tail(5)
print(f"  five biggest weeks since {t.index[0].year}: {', '.join(d.strftime('%d %b %Y') for d in sorted(top.index))}")
print(f"  30 Sep 2026 ${t[:'2026-09-30'].iloc[-1]/1e3:.1f}bn; 2025 average ${t['2025'].mean()/1e3:.1f}bn; 2019 average ${t['2019'].mean()/1e3:.1f}bn")
g11 = pos["PDPOSTIPS-G11"]
print(f"  over 11 years: latest ${g11.iloc[-1]/1e3:.2f}bn, 2026 average ${g11['2026'].mean()/1e3:.2f}bn, 2025 average ${g11['2025'].mean()/1e3:.2f}bn")
print(f"  2 years or less: latest ${pos['PDPOSTIPS-L2'].iloc[-1]/1e3:.1f}bn")
(t / 1e3).resample("W-WED").last().round(2).to_csv(os.path.join(RESULTS, "dealer_tips_positions_bn.csv"), header=["net TIPS position $bn"])

# --- who bought the 30-year TIPS at auction (Treasury investor class allotments)
ic = pd.read_csv(os.path.join(DATA, "other", "treasury_tips_auction_allotments.csv"))
ic = ic[ic.type.str.contains("30-Year")].copy()
for c in ["total", "soma", "dealers", "pension_ins", "inv_funds", "foreign", "individuals", "depository", "other"]:
    ic[c] = pd.to_numeric(ic[c], errors="coerce").fillna(0)
ic["private"] = ic.total - ic.soma
for c in ["inv_funds", "foreign", "dealers", "pension_ins"]:
    ic[c + "_pct"] = ic[c] / ic.private * 100
ic = ic.sort_values("issue")
print("\n30-year TIPS auctions, share of the non-Fed allotment")
for _, r in ic.tail(8).iterrows():
    print(f"  {r.issue[:10]}  investment funds {r.inv_funds_pct:5.1f}%  foreign {r.foreign_pct:5.1f}%  "
          f"dealers {r.dealers_pct:5.1f}%  pensions+insurers {r.pension_ins_pct:4.1f}%  Fed ${r.soma:.2f}bn")
out = ic[["issue", "inv_funds_pct", "foreign_pct", "dealers_pct", "pension_ins_pct"]].copy()
out["issue"] = out.issue.str[:7]
out.round(1).to_csv(os.path.join(RESULTS, "thirty_year_tips_allotments.csv"), index=False)

# --- what it costs the Treasury
mspd = pd.read_csv(os.path.join(DATA, "other", "mspd_table1_2026-10-31.csv"))
tips_out = float(mspd[mspd.security_class_desc.str.contains("Inflation", na=False)].total_mil_amt.iloc[0]) / 1e3
soma = pd.read_csv(os.path.join(DATA, "other", "soma_tips_2026-12-02.csv"))
fed = (soma.parValue + soma.inflationCompensation).sum() / 1e9
be10 = fred("T10YIE").iloc[-1]
spf10 = pd.read_csv(os.path.join(DATA, "other", "spf_median_cpi10.csv")).CPI10.iloc[-1]
cl = pd.read_csv(os.path.join(RESULTS, "tips_vs_cleveland_model.csv"), index_col=0)
cl_ei = cl.expected_inflation_10y.iloc[-1]
print(f"\nTIPS outstanding 31 Oct 2026 (MSPD): ${tips_out:,.1f}bn; Fed holds ${fed:,.1f}bn ({fed/tips_out*100:.0f}%)")
print(f"Expected extra cost of TIPS over nominal debt, per year, = (expected CPI - breakeven) x outstanding")
for label, e in [("SPF 10-year CPI", spf10), ("Cleveland Fed 10-year expected inflation", cl_ei)]:
    print(f"  using {label} {e:.2f}% vs 10y breakeven {be10:.2f}%: {e-be10:.2f} pts -> ${tips_out*(e-be10)/100:,.1f}bn a year")

# dealer positions scaled by the size of the TIPS market (MSPD, October of each year)
out = pd.read_csv(os.path.join(DATA, "other", "mspd_tips_outstanding.csv"), parse_dates=["record_date"]).set_index("record_date")
print("\nDealer TIPS positions as a share of TIPS outstanding (October average position / 31 Oct outstanding)")
for y in ("2013", "2019", "2024", "2025"):
    o = out.loc[f"{y}-10-31", "tips_outstanding_mil"]
    print(f"  Oct {y}: {t[f'{y}-10'].mean()/o*100:.2f}%")
print(f"  Nov 2026: {t['2026-11'].mean()/out.loc['2026-10-31','tips_outstanding_mil']*100:.2f}%")
