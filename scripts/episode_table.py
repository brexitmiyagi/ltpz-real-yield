# One row per independent wide-gap episode, at the month the Cleveland gap peaked, plus today.
# Liquidity at the time (curve noise; dealer turnover from 2013), then what happened over the
# next 12 months: the model, the 10-year breakeven, and CPI against the starting breakeven.
import os
import pandas as pd
from common import DATA, RESULTS, fred

m = pd.read_csv(os.path.join(RESULTS, "tips_vs_cleveland_model.csv"), index_col=0, parse_dates=True)
m["comp"] = m.expected_inflation_10y + m.inflation_risk_premium
noise = pd.read_csv(os.path.join(RESULTS, "tips_noise.csv"), index_col=0, parse_dates=True).noise_bp
noise.index = noise.index.to_period("M")
turn = pd.read_csv(os.path.join(RESULTS, "tips_turnover.csv"), index_col=0).relative
turn.index = pd.PeriodIndex(turn.index, freq="M")
longs = pd.read_csv(os.path.join(RESULTS, "tips_long_end_share.csv"), index_col=0, parse_dates=True).long_end_share_pct
longs.index = longs.index.to_period("M")
cpi = fred("CPIAUCNS")

# 12-month return of a 10-year TIPS bought at par against a 10-year nominal bought at par.
# Yields: FRED DFII10 / DGS10, month averages, at the start and 12 months later (the bond then has
# 9 years left; I price it off the 10-year yield, a small roll error). The TIPS also earns the
# inflation accrual: reference CPI is CPI-U NSA lagged three months.
r10, n10 = fred("DFII10").resample("MS").mean(), fred("DGS10").resample("MS").mean()

def par_bond_return(c, y1, years_left=9):
    k = int(years_left * 2)
    price = sum(c / 2 / (1 + y1 / 200) ** i for i in range(1, k + 1)) + 100 / (1 + y1 / 200) ** k
    return (price + c - 100) / 100 * 100  # price change plus a year of coupons, %

def excess_return(d, later):
    tips_real = par_bond_return(r10[d], r10[later])
    accr = (cpi[later - pd.DateOffset(months=3)] / cpi[d - pd.DateOffset(months=3)] - 1) * 100
    tips = (1 + tips_real / 100) * (1 + accr / 100) * 100 - 100
    nom = par_bond_return(n10[d], n10[later])
    return dict(tips_ret=tips, nominal_ret=nom, tips_minus_nominal=tips - nom)

spf = pd.read_excel(os.path.join(DATA, "other", "spf_median_cpi10.xlsx"))
spf.index = pd.to_datetime([f"{int(y)}-{3*int(q)-1:02d}-01" for y, q in zip(spf.YEAR, spf.QUARTER)])
spf = pd.to_numeric(spf.CPI10, errors="coerce").dropna()

EPISODES = [("2003", "2003-01-01"), ("2008-09", "2008-11-01"), ("2015-16", "2016-01-01"), ("2018", "2018-12-01"), ("now", "2026-11-01")]
rows = []
for name, d in EPISODES:
    d = pd.Timestamp(d)
    p = d.to_period("M")
    later = d + pd.DateOffset(years=1)
    r = dict(episode=name, month=f"{d:%b %Y}", gap=m.breakeven_gap[d], breakeven=m.be10[d],
             noise_bp=noise.get(p), rel_turnover=turn.get(p), long_end_share=longs.get(p))
    q = spf[spf.index <= d + pd.DateOffset(months=1)].index[-1]  # survey taken in that quarter
    r["spf_minus_be"] = spf[q] - m.be10[d]
    if later in m.index:
        r.update(model_chg=m.comp[later] - m.comp[d], be_chg=m.be10[later] - m.be10[d],
                 cpi_next12=(cpi[later] / cpi[d] - 1) * 100)
        r["cpi_minus_be"] = r["cpi_next12"] - r["breakeven"]
        r.update(excess_return(d, later))
    rows.append(r)
t = pd.DataFrame(rows)
t.round(2).to_csv(os.path.join(RESULTS, "episode_table.csv"), index=False)
fmt = lambda v, f: "n/a" if pd.isna(v) else format(v, f)
print("Wide-gap episodes (10-year), at the peak month; next 12 months: 10y TIPS minus 10y nominal, total return %")
for r in t.itertuples():
    if not pd.isna(getattr(r, "tips_minus_nominal", float("nan"))):
        print(f"  {r.episode:<9} {r.month}: forecasters minus breakeven {r.spf_minus_be:+.2f}; TIPS {r.tips_ret:+.1f}%, nominal {r.nominal_ret:+.1f}%, TIPS minus nominal {r.tips_minus_nominal:+.1f} pts")
print(f"  now       {t.month.iloc[-1]}: forecasters minus breakeven {t.spf_minus_be.iloc[-1]:+.2f}")
print("Wide-gap episodes (10-year), at the peak month; next 12 months after")
print("  episode   month     gap   noise  turnover  long-end   model chg  breakeven chg  CPI next 12m  CPI minus breakeven")
for r in t.itertuples():
    print(f"  {r.episode:<9} {r.month:<9} {r.gap:.2f}  {fmt(r.noise_bp, '5.1f')}  {fmt(r.rel_turnover, '6.2f')}    {fmt(r.long_end_share, '5.2f')}%"
          f"     {fmt(getattr(r, 'model_chg', None), '+.2f')}        {fmt(getattr(r, 'be_chg', None), '+.2f')}          {fmt(getattr(r, 'cpi_next12', None), '.2f')}         {fmt(getattr(r, 'cpi_minus_be', None), '+.2f')}")

# The rows above are peaks in the Cleveland model gap. Check them against peaks in the
# forecaster spread (SPF 10-year CPI minus T10YIE, quarterly): the widest quarter in each run of
# quarters at 0.4 or more, runs separated by more than a year.
be_m = fred("T10YIE").resample("MS").mean()
sp = (spf - be_m.reindex(spf.index)).dropna()
wide = sp[sp >= 0.4]
runs, cur = [], [wide.index[0]]
for a, b in zip(wide.index[:-1], wide.index[1:]):
    if (b - a).days > 400:
        runs.append(cur); cur = []
    cur.append(b)
runs.append(cur)
print("\nForecaster-spread episodes (0.4 or more), peak quarter of each:")
for r in runs:
    pk = sp[r].idxmax()
    print(f"  {r[0]:%b %Y} to {r[-1]:%b %Y}: peak {sp[pk]:+.2f} in {pk:%b %Y}")
print(f"  2018 (model-gap peak Dec 2018): forecaster spread {sp['2018-11-01']:+.2f} in Nov 2018, {sp['2019-02-01']:+.2f} in Feb 2019")

print("\nThe table on forecaster-spread peaks: next 12 months, 10y TIPS minus 10y nominal (par bonds, FRED yields)")
rows2 = []
for r in runs:
    pk = sp[r].idxmax()
    later = pk + pd.DateOffset(years=1)
    if later > r10.index[-1]:
        continue
    e = excess_return(pk, later)
    rows2.append(dict(peak=pk, spread=sp[pk], **e))
    print(f"  {pk:%b %Y}: forecasters minus breakeven {sp[pk]:+.2f}; TIPS {e['tips_ret']:+.1f}%, nominal {e['nominal_ret']:+.1f}%, TIPS minus nominal {e['tips_minus_nominal']:+.1f} pts")
for d in ("2018-11-01",):
    d = pd.Timestamp(d); e = excess_return(d, d + pd.DateOffset(years=1))
    print(f"  for reference {d:%b %Y} (not an episode on this measure): spread {sp[d]:+.2f}; TIPS minus nominal {e['tips_minus_nominal']:+.1f} pts")
pd.DataFrame(rows2).round(2).to_csv(os.path.join(RESULTS, "episode_table_forecasters.csv"), index=False)
print(f"  now Nov 2026: forecasters minus breakeven {sp.iloc[-1]:+.2f}")
