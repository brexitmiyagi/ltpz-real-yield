# What the next twelve months pay. Inflation accretion already locked in by
# published CPI, then a grid of real-yield moves and CPI outcomes, repricing
# each of LTPZ's bonds one year forward.
import os
import datetime as dt
import pandas as pd
from common import RESULTS, fred, last_on_or_before, clean_price, real_yield

AS_OF = dt.date(2026, 12, 3)
HORIZON = dt.date(2027, 12, 3)
FEE = 0.20  # % a year, PIMCO's expense ratio for LTPZ

cpi = fred("CPIAUCNS")
# TIPS reference CPI on the 1st of a month is CPI-U (NSA) from three months earlier
ref_oct1, ref_dec1, ref_jan1 = cpi["2026-07-01"], cpi["2026-09-01"], cpi["2026-10-01"]
print("Reference CPI (CPI-U NSA, three-month lag)")
print(f"  1 Oct 2026 {ref_oct1:.3f}  1 Dec 2026 {ref_dec1:.3f}  1 Jan 2027 {ref_jan1:.3f}")
q = ref_jan1 / ref_oct1 - 1
print(f"  principal growth 1 Oct to 1 Jan, already fixed: {q*100:.2f}% ({((1+q)**4-1)*100:.1f}% annualised)")
yr = ref_dec1 / cpi["2025-09-01"] - 1
print(f"  principal growth over the year to 1 Dec 2026: {yr*100:.2f}%")
print(f"  CPI-U (SA) year to Sep 2026: {(fred('CPIAUCSL')['2026-09-01']/fred('CPIAUCSL')['2025-09-01']-1)*100:.2f}%")

# current yields: 30 Sep bond yields moved by the change in 20y/30y real yields since then
h = pd.read_csv(os.path.join(RESULTS, "ltpz_holdings_2026-09-30.csv"))
r20, r30 = fred("DFII20"), fred("DFII30")
shift = ((last_on_or_before(r20, AS_OF) - last_on_or_before(r20, "2026-09-30")) +
         (last_on_or_before(r30, AS_OF) - last_on_or_before(r30, "2026-09-30"))) / 2
h["y_now"] = h.real_yield_pct + shift
w = h.weight_pct / h.weight_pct.sum()
print(f"\nReal-yield shift since 30 Sep (avg of 20y and 30y): {shift*100:+.0f} bp")
print(f"LTPZ real yield now, estimated: {(w*h.y_now).sum():.2f}%")

def real_return(dy):
    tot = 0.0
    for _, b in h.iterrows():
        mat = dt.date.fromisoformat(b.maturity)
        c = b.coupon_pct / 100
        y0 = b.y_now / 100
        p0 = clean_price(y0, c, mat, AS_OF)
        p1 = clean_price(y0 + dy / 10000, c, mat, HORIZON)
        tot += (b.weight_pct / h.weight_pct.sum()) * ((p1 + c * 100) / p0 - 1)
    return tot * 100

bill1, bill3m = last_on_or_before(fred("DGS1"), AS_OF), last_on_or_before(fred("DTB3"), AS_OF)
rows = []
for dy in (-100, -50, -25, 0, 25, 50, 100):
    rr = real_return(dy)
    row = {"real_yield_change_bp": dy, "real_return_pct": round(rr, 2)}
    for c in (2.0, 2.5, 3.0, 3.5):
        row[f"cpi_{c}"] = round(((1 + rr / 100) * (1 + c / 100) - 1) * 100 - FEE, 1)
    rows.append(row)
grid = pd.DataFrame(rows)
grid.to_csv(os.path.join(RESULTS, "ltpz_12m_grid.csv"), index=False)
print("\nLTPZ 12-month total return, % (after the 0.20% fee), by real-yield move and CPI over the year")
print(grid.to_string(index=False))

base = grid.set_index("real_yield_change_bp").loc[0, "cpi_2.5"]
print(f"\nBase case (no yield change, CPI 2.5%): {base:.1f}%  vs 1-year bill {bill1:.2f}%  3-month bill {bill3m:.2f}%")
# how far real yields can rise before LTPZ falls behind the 1-year bill, CPI 2.5%
lo, hi = 0, 200
for _ in range(60):
    mid = (lo + hi) / 2
    v = ((1 + real_return(mid) / 100) * 1.025 - 1) * 100 - FEE
    lo, hi = (mid, hi) if v > bill1 else (lo, mid)
print(f"  real yields can rise about {lo:.0f} bp before LTPZ trails the 1-year bill")

# against a nominal Treasury of the same duration: what matters is CPI against
# the breakeven, and any change in the breakeven times duration
be = 0.5 * ((last_on_or_before(fred("DGS20"), AS_OF) - last_on_or_before(r20, AS_OF)) +
            (last_on_or_before(fred("DGS30"), AS_OF) - last_on_or_before(r30, AS_OF)))
dur = (w * h.mod_duration).sum()
print(f"\nBreakeven at LTPZ's maturities (avg of 20y and 30y): {be:.2f}%; duration {dur:.1f}")
rel = []
for c in (2.0, 2.5, 3.0, 3.5):
    row = {"cpi": c}
    for dbe in (-25, 0, 25, 46, 93):
        row[f"be_{dbe:+d}bp"] = round(c - be + dur * dbe / 100 - FEE, 1)
    rel.append(row)
rel = pd.DataFrame(rel)
rel.to_csv(os.path.join(RESULTS, "ltpz_vs_nominal_grid.csv"), index=False)
print("LTPZ minus a same-duration nominal Treasury over 12 months, pts (+46bp = half the Cleveland gap closes, +93bp = all of it)")
print(rel.to_string(index=False))
