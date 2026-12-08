# Is the Fed's runoff quietly adding long TIPS to the private market?
# The Fed's holdings shrink only when bonds mature (it stopped reinvesting under QT), so the test is:
# how much of the long-TIPS universe (15+ years left, LTPZ's index) does the Fed hold now, versus
# when QT started (1 June 2022), and how fast has the privately held float grown?
# Fed share by CUSIP: NY Fed SOMA holdings, percentOutstanding (face value basis).
# Amount outstanding by CUSIP: June 2022 from Treasury auction totals (no TIPS buybacks before 2024);
# October 2026 from the Monthly Statement of the Public Debt, table 3.
import os
import json
import pandas as pd
from common import DATA, RESULTS

def soma_json(d):
    h = json.load(open(os.path.join(DATA, "other", f"soma_{d}.json")))["soma"]["holdings"]
    x = pd.DataFrame([r for r in h if r["securityType"] == "TIPS"])
    x["pct"] = x.percentOutstanding.astype(float)
    return x.set_index("cusip")[["maturityDate", "pct"]]

auc = pd.DataFrame(json.load(open(os.path.join(DATA, "other", "tips_auctions_all.json")))["data"])
auc["total_accepted"] = pd.to_numeric(auc.total_accepted, errors="coerce")
auc["issue_date"] = pd.to_datetime(auc.issue_date)

def outstanding_from_auctions(asof):
    a = auc[auc.issue_date <= asof]
    return a.groupby("cusip").total_accepted.sum() / 1e9

def summary(label, asof, pct, out, maturity):
    df = pd.DataFrame({"pct": pct, "out": out, "mat": pd.to_datetime(maturity)}).dropna()
    df["years"] = (df.mat - pd.Timestamp(asof)).dt.days / 365.25
    rows = {}
    for name, sel in (("15+ years (LTPZ universe)", df.years >= 15), ("all TIPS", df.years > 0)):
        d = df[sel]
        fed = (d.out * d.pct).sum()
        rows[name] = (d.out.sum(), fed, d.out.sum() - fed)
        print(f"  {label} {name}: outstanding ${d.out.sum():,.0f}bn, Fed ${fed:,.0f}bn ({fed/d.out.sum()*100:.0f}%), private ${d.out.sum()-fed:,.0f}bn")
    return rows, df

print("Long TIPS: Fed share and private float (face value)")
s22 = soma_json("2022-06-01")
o22 = outstanding_from_auctions(pd.Timestamp("2022-06-01"))
r22, d22 = summary("Jun 2022", "2022-06-01", s22.pct, o22, s22.maturityDate.reindex(o22.index).fillna(
    auc.drop_duplicates("cusip").set_index("cusip").maturity_date))

s26 = pd.read_csv(os.path.join(DATA, "other", "soma_tips_2026-12-02.csv")).set_index("cusip")
m3 = pd.read_csv(os.path.join(DATA, "other", "mspd_table3_2026-10-31.csv"))
m3 = m3[m3.security_class1_desc == "Inflation-Protected Securities"].dropna(subset=["outstanding_amt"])
m3 = m3[m3.outstanding_amt != "null"]
m3 = m3.groupby("security_class2_desc").agg(out=("outstanding_amt", lambda v: pd.to_numeric(v).max()), mat=("maturity_date", "first"))
# MSPD table 3 shows TIPS with their inflation adjustment; SOMA's share is of face, and the Fed's share of
# face equals its share of adjusted principal for the same CUSIP, so the share applies either way.
pct26 = s26.percentOutstanding.reindex(m3.index).fillna(0)
r26, d26 = summary("Dec 2026 (MSPD, inflation-adjusted)", "2026-12-02", pct26, m3.out / 1000, m3.mat)
# same date on a face basis, outstanding from auction totals like June 2022 (ignores the small TIPS buybacks since 2024)
o26 = outstanding_from_auctions(pd.Timestamp("2026-12-02")).reindex(m3.index)
rf, df26 = summary("Dec 2026 (face)", "2026-12-02", pct26, o26, m3.mat)
k = "15+ years (LTPZ universe)"
print(f"  private float of 15+ year TIPS, face: ${r22[k][2]:,.0f}bn -> ${rf[k][2]:,.0f}bn ({(rf[k][2]/r22[k][2]-1)*100:+.0f}%); "
      f"total 15+ year outstanding {(rf[k][0]/r22[k][0]-1)*100:+.0f}%")

print(f"  note: Jun 2022 is face value, Dec 2026 includes the inflation adjustment, so compare shares, not dollar levels")
# the Fed's long holdings in face terms, both dates, from SOMA directly
def fed_face_long(path_or_df, asof):
    df = path_or_df
    df = df[(pd.to_datetime(df.maturityDate) - pd.Timestamp(asof)).dt.days / 365.25 >= 15]
    return df.parValue.astype(float).sum() / 1e9
h22 = pd.DataFrame([r for r in json.load(open(os.path.join(DATA, "other", "soma_2022-06-01.json")))["soma"]["holdings"] if r["securityType"] == "TIPS"])
print(f"  Fed face holdings of 15+ year TIPS: Jun 2022 ${fed_face_long(h22, '2022-06-01'):,.0f}bn, Dec 2026 ${fed_face_long(s26.reset_index(), '2026-12-02'):,.0f}bn")
print(f"  Fed TIPS maturing by end-2027 (face, from SOMA): ${s26[pd.to_datetime(s26.maturityDate) <= '2027-12-31'].parValue.sum()/1e9:,.0f}bn; "
      f"maturing 2040 or later: ${s26[pd.to_datetime(s26.maturityDate) >= '2040-01-01'].parValue.sum()/1e9:,.0f}bn")
top = d26[d26.years >= 15].sort_values("pct", ascending=False).head(3)
print("  highest Fed shares among 15+ year TIPS now: " + ", ".join(f"{c} ({m:%Y}) {p*100:.0f}%" for c, (p, m) in zip(top.index, zip(top.pct, top.mat))))
d26.to_csv(os.path.join(RESULTS, "fed_float_2026.csv"))
for c, y in (("912810TY4", 2024), ("912810UH9", 2025), ("912810US5", 2026)):
    print(f"  Fed share of the February {y} 30-year TIPS: {s26.percentOutstanding.get(c, float('nan'))*100:.1f}%")
