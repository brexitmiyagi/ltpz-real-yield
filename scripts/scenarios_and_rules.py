# Three paths for the next 12 months, the switch's P&L in each, and the expected value of
# the target/stop rule. The paths and their probabilities are my judgement, not a model.
# Switch P&L per $100 of TLT replaced, 12 months:
#   0.82 x (CPI - breakeven + 18.1 x change in long breakeven - 0.20 fee)
#   + 0.018 per bp of the 30-year yield move (the residual rate exposure measured in long_end_and_curve.py)
# Also: market return vs NAV return for both funds (a check on the fund data and on premium/discount swings).
import os
import pandas as pd
from common import DATA, RESULTS

BE, D, FEE, W = 2.21, 18.1, 0.20, 0.82
RATE_EXPOSURE = 0.018  # % per bp of 30y yield, from the monthly regression

paths = [
    # name, probability, CPI over the year, change in long breakeven (bp), change in 30y nominal yield (bp)
    ("Fed keeps credibility: CPI eases, the gap closes mostly from the model side", 0.50, 2.7, 10, -25),
    ("Inflation sticks: CPI stays near today's pace, breakevens reprice", 0.25, 3.5, 40, 50),
    ("Growth breaks: recession, oil falls, breakevens drop first", 0.25, 2.0, -35, -75),
]
print("Three paths, 12 months (switch P&L per $100 of TLT replaced, points)")
ev = 0
rows = []
for name, p, cpi, dbe, dn in paths:
    pnl = W * (cpi - BE + D * dbe / 100 - FEE) + RATE_EXPOSURE * dn
    ev += p * pnl
    rows.append(dict(path=name, probability=p, cpi=cpi, breakeven_change_bp=dbe, n30_change_bp=dn, switch_pnl=round(pnl, 1)))
    print(f"  {p*100:3.0f}%  CPI {cpi:.1f}, breakeven {dbe:+d} bp, 30y {dn:+d} bp -> {pnl:+5.1f}   {name}")
print(f"  probability-weighted: {ev:+.1f}")
pd.DataFrame(rows).to_csv(os.path.join(RESULTS, "scenarios.csv"), index=False)

# target/stop rule in P&L terms
dollar_dur = W * D
print(f"\nP&L per bp of long breakeven, per $100 of TLT replaced: {dollar_dur/100:.3f} points")
tgt, stp = 25, 40
print(f"  target +{tgt} bp = {dollar_dur*tgt/100:+.1f} points; stop -{stp} bp = {-dollar_dur*stp/100:+.1f} points")
fs = pd.read_csv(os.path.join(RESULTS, "target_stop_first.csv"))
for sample in ("all months", "gap >= 0.6"):
    r = fs[(fs.target_bp == tgt) & (fs.stop_bp == stp) & (fs["sample"] == sample)].iloc[0]
    pt, ps, pn = r.target / r.n, r.stop / r.n, r.neither / r.n
    val = pt * dollar_dur * tgt / 100 - ps * dollar_dur * stp / 100
    print(f"  {sample:10s} (n={r.n}): target {pt*100:.0f}%, stop {ps*100:.0f}%, neither {pn*100:.0f}% -> "
          f"value from the hits alone {val:+.1f} points (the 'neither' cases add their 12-month result)")
for risk in (1.0, 2.0):
    print(f"  to risk {risk:.0f}% of a portfolio at the stop, switch {risk / (dollar_dur*stp/100) * 100:.0f}% of the portfolio")

# market vs NAV, from N-PORT
nav = pd.read_csv(os.path.join(DATA, "other", "nport_monthly_nav_returns.csv"))
tr = pd.read_csv(os.path.join(DATA, "other", "ltpz_tlt_total_return_monthly.csv"), index_col=0, parse_dates=True)
tr.index = tr.index.to_period("M")
tr = tr[~tr.index.duplicated(keep="last")]
mk = tr.pct_change() * 100
print("\nMarket total return (Seeking Alpha) against NAV return (N-PORT), monthly")
for f, c in (("LTPZ", "ltpz_tr"), ("TLT", "tlt_tr")):
    n = nav[nav.fund == f].set_index("month").nav_return_pct
    n.index = pd.PeriodIndex(n.index, freq="M")
    x = pd.concat([n, mk[c]], axis=1).dropna()
    dd = x.iloc[:, 1] - x.iloc[:, 0]
    print(f"  {f}: {len(x)} months from {x.index[0]}, correlation {x.corr().iloc[0,1]:.3f}; market minus NAV: "
          f"sd {dd.std():.2f} pts, widest {dd.abs().max():.2f} ({dd.abs().idxmax()})")

# carry and roll for the switch, per $100 of TLT replaced (inputs printed by switch_trade.py)
acc_3m, be_3m, roll_l, roll_t = -0.06, 0.55, 0.24, -0.07
print(f"\nSwitch carry, 4 Dec to 4 Mar at 2.5% CPI: {W*(acc_3m-be_3m):+.1f} points; roll-down over a year {W*roll_l - roll_t:+.1f} points")
print(f"Stop level {BE-0.40:.2f}%, target {BE+0.25:.2f}%")

# a grid with no probabilities: CPI anchored at the Cleveland model's 1-year expected inflation (3.04% in November)
print("\nSwitch P&L grid, 12 months, per $100 of TLT replaced, no probabilities (CPI 3.04 = Cleveland 1-year expected inflation)")
grid_rows = []
for cpi in (2.0, 3.04, 3.5):
    row = {"cpi": cpi}
    for dbe in (-35, 0, 25, 40):
        row[f"be_{dbe:+d}bp"] = round(W * (cpi - BE + D * dbe / 100 - FEE), 1)
    grid_rows.append(row)
g = pd.DataFrame(grid_rows)
print(g.to_string(index=False))
g.to_csv(os.path.join(RESULTS, "switch_grid_no_weights.csv"), index=False)
