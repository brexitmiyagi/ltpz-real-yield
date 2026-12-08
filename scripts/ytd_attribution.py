# Why LTPZ lost more than TLT this year.
# I take each fund's bonds at the start of the year from N-PORT, move each bond's
# yield by the change in the Treasury curve at its maturity, and reprice it on 3 Dec 2026.
# For LTPZ the real-yield move is split into the part nominal yields also had and the
# part that came from breakevens falling. Inflation accrual comes from the reference CPI.
# Fund total returns (distributions reinvested) are from Seeking Alpha price and dividend data.
import os
import re
import datetime as dt
import numpy as np
import pandas as pd
from common import DATA, RESULTS, fred, last_on_or_before


def _back(d):
    m = d.month - 6
    return dt.date(d.year - 1, m + 12, d.day) if m <= 0 else dt.date(d.year, m, d.day)


def _sched(maturity, settle):
    dates, d = [], maturity
    while d > settle:
        dates.append(d)
        d = _back(d)
    return d, sorted(dates)


def clean_price(y, coupon, maturity, settle):
    # semiannual, any coupon months (TLT has Feb/May/Aug/Nov bonds)
    prev, dates = _sched(maturity, settle)
    w = (dates[0] - settle).days / (dates[0] - prev).days
    pv = sum((coupon / 2 * 100 + (100 if d == maturity else 0)) / (1 + y / 2) ** (i + w) for i, d in enumerate(dates))
    return pv - coupon / 2 * 100 * (settle - prev).days / (dates[0] - prev).days


def real_yield(price, coupon, maturity, settle):
    lo, hi = -0.05, 0.25
    for _ in range(200):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if clean_price(mid, coupon, maturity, settle) > price else (lo, mid)
    return (lo + hi) / 2


def mod_duration(y, coupon, maturity, settle, bump=0.0001):
    p0 = clean_price(y, coupon, maturity, settle)
    return -(clean_price(y + bump, coupon, maturity, settle) - p0) / p0 / bump

END = dt.date(2026, 12, 3)
# reference CPI: 31 Dec 2025 from Treasury's daily table, 3 Dec 2026 interpolated
# between the published 1 Dec 2026 and 1 Jan 2027 values (Treasury's own daily method)
REF0 = 325.57806
REF1 = 336.940 + (337.511 - 336.940) * 2 / 31
ACT = dict(LTPZ=-7.59, TLT=-4.38)  # total return 31 Dec 2025 to 3 Dec 2026, Seeking Alpha data

def accrued(coupon, maturity, settle):
    prev, dates = _sched(maturity, settle)
    return coupon / 2 * 100 * (settle - prev).days / (dates[0] - prev).days

def coupons_paid(coupon, maturity, start, end):
    n, d = [], maturity
    while d > start:
        if d <= end:
            n.append(d)
        d = _back(d)
    return n

def holdings(path):
    x = open(path).read()
    g = lambda b, t: (re.search(f"<{t}>(.*?)</{t}>", b, re.S) or [None, ""])[1]
    rows = []
    for b in re.findall(r"<invstOrSec>(.*?)</invstOrSec>", x, re.S):
        if not g(b, "maturityDt"):
            continue
        rows.append(dict(maturity=dt.date.fromisoformat(g(b, "maturityDt")), coupon=float(g(b, "annualizedRt")) / 100,
                         balance=float(g(b, "balance")), value=float(g(b, "valUSD"))))
    return pd.DataFrame(rows)

def curve_change(prefix, start, end, years):
    tenors = [10, 20, 30]
    d = [last_on_or_before(fred(f"{prefix}{t}"), end) - last_on_or_before(fred(f"{prefix}{t}"), start) for t in tenors]
    return float(np.interp(years, tenors, d)) / 100

def bond_return(c, mat, y0, dy, start, ir_growth):
    """Total return per 100, all in adjusted-principal terms; coupons scaled by inflation."""
    p0 = clean_price(y0, c, mat, start) + accrued(c, mat, start)
    p1 = clean_price(y0 + dy, c, mat, END) + accrued(c, mat, END)
    cps = len(coupons_paid(c, mat, start, END)) * c / 2 * 100
    return (p1 * ir_growth + cps * (1 + (ir_growth - 1) / 2)) / p0 - 1

# ---------------- LTPZ ----------------
start = dt.date(2025, 12, 31)
L = holdings(os.path.join(DATA, "sec", "ltpz_nport_2025-12-31.xml"))
L = L[L.coupon >= 0].copy()
irg = REF1 / REF0
parts = dict(carry=0, inflation=0, nominal_move=0, breakeven_move=0)
wsum = L.value.sum()
durs = []
for _, r in L.iterrows():
    w = r.value / wsum
    p = r.value / r.balance * 100
    y0 = real_yield(p, r.coupon, r.maturity, start)
    yrs = (r.maturity - END).days / 365.25
    dnom = curve_change("DGS", start, END, yrs)
    dreal = curve_change("DFII", start, END, yrs)
    durs.append(w * mod_duration(y0, r.coupon, r.maturity, start))
    r_carry = bond_return(r.coupon, r.maturity, y0, 0, start, 1.0)
    r_infl = bond_return(r.coupon, r.maturity, y0, 0, start, irg)
    r_nom = bond_return(r.coupon, r.maturity, y0, dnom, start, irg)
    r_all = bond_return(r.coupon, r.maturity, y0, dreal, start, irg)
    parts["carry"] += w * r_carry
    parts["inflation"] += w * (r_infl - r_carry)
    parts["nominal_move"] += w * (r_nom - r_infl)
    parts["breakeven_move"] += w * (r_all - r_nom)
fee = 0.0020 * (END - start).days / 365
L_dur = sum(durs)
model_L = sum(parts.values()) - fee

print("LTPZ, 31 Dec 2025 to 3 Dec 2026, % (holdings from N-PORT at 31 Dec 2025)")
print(f"  modified duration at start: {L_dur:.1f}")
print(f"  reference CPI {REF0:.3f} -> {REF1:.3f}: {(irg-1)*100:.2f}%")
for k, v in parts.items():
    print(f"  {k:16s} {v*100:6.2f}")
print(f"  fee              {-fee*100:6.2f}")
print(f"  model total      {model_L*100:6.2f}   actual {ACT['LTPZ']:.2f}   other {ACT['LTPZ']-model_L*100:5.2f}")

# ---------------- TLT ----------------
tstart = dt.date(2025, 11, 28)  # last trading day of the N-PORT month; then roll to 31 Dec
T = holdings(os.path.join(DATA, "sec", "tlt_nport_2025-11-30.xml"))
tw = T.value.sum()
tparts = dict(carry=0, nominal_move=0)
tdur = 0
for _, r in T.iterrows():
    w = r.value / tw
    p = r.value / r.balance * 100
    y_nov = real_yield(p, r.coupon, r.maturity, dt.date(2025, 11, 30))  # same price-yield math works for nominals
    yrs0 = (r.maturity - start).days / 365.25
    y0 = y_nov + curve_change("DGS", tstart, start, yrs0)
    yrs = (r.maturity - END).days / 365.25
    dnom = curve_change("DGS", start, END, yrs)
    tdur += w * mod_duration(y0, r.coupon, r.maturity, start)
    rc = bond_return(r.coupon, r.maturity, y0, 0, start, 1.0)
    rn = bond_return(r.coupon, r.maturity, y0, dnom, start, 1.0)
    tparts["carry"] += w * rc
    tparts["nominal_move"] += w * (rn - rc)
tfee = 0.0015 * (END - start).days / 365
model_T = sum(tparts.values()) - tfee
print("\nTLT, same window (holdings from N-PORT at 30 Nov 2025, yields rolled to 31 Dec)")
print(f"  modified duration at start: {tdur:.1f}")
for k, v in tparts.items():
    print(f"  {k:16s} {v*100:6.2f}")
print(f"  fee              {-tfee*100:6.2f}")
print(f"  model total      {model_T*100:6.2f}   actual {ACT['TLT']:.2f}   other {ACT['TLT']-model_T*100:5.2f}")

gap = ACT["LTPZ"] - ACT["TLT"]
print(f"\nLTPZ minus TLT, actual: {gap:.2f} pts")
print(f"  from LTPZ's longer duration and the bigger nominal move at its maturities: "
      f"{(parts['nominal_move'] - tparts['nominal_move'])*100:.2f}")
print(f"  from breakevens falling: {parts['breakeven_move']*100:.2f}")
print(f"  from income: LTPZ carry+inflation {(parts['carry']+parts['inflation'])*100:.2f} vs TLT carry {tparts['carry']*100:.2f} "
      f"= {(parts['carry']+parts['inflation']-tparts['carry'])*100:.2f}")
explained = (parts["nominal_move"] - tparts["nominal_move"] + parts["breakeven_move"]
             + parts["carry"] + parts["inflation"] - tparts["carry"]) * 100
print(f"  fees, rebalancing and model error: {gap - explained:.2f}")
# duration-matched: TLT scaled to LTPZ's duration
k = L_dur / tdur
print(f"\nTLT scaled to LTPZ's duration (x{k:.2f}): rate move {tparts['nominal_move']*k*100:.2f}")
# year-to-date yield changes used
for pre in ("DGS", "DFII"):
    for t in (10, 20, 30):
        s = fred(f"{pre}{t}")
        print(f"  {pre}{t}: {last_on_or_before(s, start):.2f} -> {last_on_or_before(s, END):.2f}")

pd.DataFrame([
    dict(piece="Rates up (shared with TLT)", LTPZ=parts["nominal_move"] * 100, TLT=tparts["nominal_move"] * 100),
    dict(piece="Breakevens down", LTPZ=parts["breakeven_move"] * 100, TLT=0.0),
    dict(piece="Coupon and real carry", LTPZ=parts["carry"] * 100, TLT=tparts["carry"] * 100),
    dict(piece="Inflation accrual", LTPZ=parts["inflation"] * 100, TLT=0.0),
    dict(piece="Fee and other", LTPZ=ACT["LTPZ"] - (model_L + fee) * 100, TLT=ACT["TLT"] - (model_T + tfee) * 100),
]).round(2).to_csv(os.path.join(RESULTS, "ytd_attribution.csv"), index=False)
