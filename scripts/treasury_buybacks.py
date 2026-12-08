# The one buyer with an unlimited balance sheet is the Treasury itself.
# Where does its buyback programme point, long nominals or long TIPS?
import os
import re
import datetime as dt
import pandas as pd
from common import DATA, RESULTS, fred, last_on_or_before, real_yield

b = pd.read_csv(os.path.join(DATA, "other", "treasury_buyback_operations.csv"))
b = b.sort_values("operation_date")

# 1. every long-TIPS liquidity-support buyback: how much was offered, how much the Treasury took
lt = b[(b.security_type == "TIPS") & b.maturity_bucket.str.contains("30Y")].copy()
lt["fill_pct"] = lt.total_par_amt_accepted / lt.max_par_amt_redeemed * 100
print("Long TIPS buybacks (TIPS bucket ending at 30 years), $bn")
for _, r in lt.iterrows():
    print(f"  {r.operation_date}  {r.maturity_bucket:12s} max {r.max_par_amt_redeemed:.2f}  offered {r.total_par_amt_offered:.3f}  "
          f"accepted {r.total_par_amt_accepted:.3f}  ({r.fill_pct:.0f}% of max)")
ten30 = lt[lt.maturity_bucket == "10Y to 30Y"]
before = ten30.iloc[:-1]
print(f"  10-to-30-year bucket: {len(ten30)} operations since {ten30.operation_date.iloc[0]}; filled to the max "
      f"{(ten30.fill_pct >= 99.9).sum()} time(s), last {ten30.operation_date.iloc[-1]}; "
      f"the {len(before)} before it took ${before.total_par_amt_accepted.min():.3f}bn to ${before.total_par_amt_accepted.max():.3f}bn")

# 2. long nominal buybacks were tripled in size in September
ln = b[(b.security_type == "Nominal Coupons") & (b.maturity_bucket == "20Y to 30Y")]
ch = ln[ln.max_par_amt_redeemed != ln.max_par_amt_redeemed.shift()]
print("\n20-to-30-year nominal buyback size changes:")
for _, r in ch.iterrows():
    print(f"  from {r.operation_date}: max ${r.max_par_amt_redeemed:.1f}bn per operation")

# 3. capacity scheduled for the November 2026 refunding quarter (tentative schedule, 4 Nov 2026)
txt = open(os.path.join(DATA, "other", "tentative_buyback_schedule_nov2026.txt")).read()
rows = []
lines = txt.splitlines()
for i, line in enumerate(lines):
    m = re.search(r"(\d+/\d+/2026|\d+/\d+/2027)\s+(\d+/\d+/20\d\d)(\*?)\s+.*?(Liquidity Support|Cash Management)\s+(TIPS [\dY to]+|)\s*\$0\s+\$([\d.]+) (billion|million)", line)
    if not m:
        continue
    amt = float(m.group(6)) / (1000 if m.group(7) == "million" else 1)
    kind = m.group(5).strip()
    if not kind:  # nominal: the bucket sits on the next line
        nxt = lines[i + 1] if i + 1 < len(lines) else ""
        bucket = re.search(r"(\d+(?:Mo|Y) to \d+Y)", nxt)
        kind = "Nominal " + (bucket.group(1) if bucket else "?")
    rows.append(dict(op=m.group(2), prior_quarter=bool(m.group(3)), type=m.group(4), bucket=kind, max_bn=amt))
s = pd.DataFrame(rows)
q = s[~s.prior_quarter & (s.type == "Liquidity Support")]
long_nom = q[q.bucket.isin(["Nominal 10Y to 20Y", "Nominal 20Y to 30Y"])].max_bn.sum()
long_tips = q[q.bucket == "TIPS 10Y to 30Y"].max_bn.sum()
print(f"\nNovember 2026 refunding quarter, liquidity-support capacity: long nominals (10-30y) ${long_nom:.1f}bn "
      f"in {q.bucket.isin(['Nominal 10Y to 20Y','Nominal 20Y to 30Y']).sum()} operations, long TIPS (10-30y) ${long_tips:.1f}bn")
print(f"  long TIPS share of long buyback capacity: {long_tips/(long_nom+long_tips)*100:.1f}%")
s.to_csv(os.path.join(RESULTS, "buyback_schedule_nov2026_quarter.csv"), index=False)

# 4. share of long debt (MSPD table 3, 31 Oct 2026, maturing after 1 Nov 2036)
m3 = pd.read_csv(os.path.join(DATA, "other", "mspd_table3_2026-10-31.csv"))
m3["out"] = pd.to_numeric(m3.outstanding_amt, errors="coerce")
m3["mat"] = pd.to_datetime(m3.maturity_date, errors="coerce")
cut = pd.Timestamp("2036-11-01")
lt_tips = m3[(m3.security_class1_desc == "Inflation-Protected Securities") & (m3.mat >= cut)].out.sum() / 1e3
lt_nom = m3[m3.security_class1_desc.isin(["Notes", "Bonds"]) & (m3.mat >= cut)].out.sum() / 1e3
tot_tips = m3[(m3.security_class1_desc == "Inflation-Protected Securities") & m3.mat.notna()].out.sum() / 1e3
print(f"Debt maturing after Oct 2036: nominal ${lt_nom:,.1f}bn, TIPS ${lt_tips:,.1f}bn "
      f"-> TIPS {lt_tips/(lt_tips+lt_nom)*100:.1f}% of long debt")
print(f"  (check: all TIPS by CUSIP ${tot_tips:,.1f}bn)")
print(f"  TIPS maturing after Oct 2041 (LTPZ's range): "
      f"${m3[(m3.security_class1_desc=='Inflation-Protected Securities') & (m3.mat>=pd.Timestamp('2041-11-01'))].out.sum()/1e3:,.1f}bn")

# 5. the September operation, bond by bond, with the real yield the Treasury paid
res = pd.read_csv(os.path.join(DATA, "other", "buyback_results_2026-09-15_tips.csv"))
res = res[res.par_accepted > 0]
settle = dt.date(2026, 9, 16)
print("\n15 Sep 2026 long TIPS buyback, accepted bonds")
for _, r in res.iterrows():
    y = real_yield(r.avg_price, r.coupon / 100, dt.date.fromisoformat(r.maturity), settle)
    print(f"  {r.maturity[:4]} {r.coupon:.3f}%  ${r.par_accepted/1e6:.0f}m at {r.avg_price:.3f}  -> real yield {y*100:.2f}%")
print(f"  20y and 30y TIPS that day (FRED): {last_on_or_before(fred('DFII20'),'2026-09-15'):.2f}%, "
      f"{last_on_or_before(fred('DFII30'),'2026-09-15'):.2f}%")
