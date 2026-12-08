# Is the 5-year TIPS yield flattered or penalised by CPI seasonality?
# A TIPS accrues unadjusted (NSA) CPI. Whole calendar years of seasonal swings cancel out, so only the
# part-year left over matters. For the October 2031 TIPS bought on 8 Dec 2026: reference CPI now sits
# between Sep and Oct 2026 CPI; at maturity (15 Oct 2031) it sits halfway between Jul and Aug 2031.
# The leftover is the seasonal factors for the months not covered by whole years. Seasonal factor =
# average NSA minus SA monthly change, 2015-2025, true one-month changes only (no Oct 2025 print).
import pandas as pd
from common import fred, last_on_or_before

nsa, sa = fred("CPIAUCNS"), fred("CPIAUCSL")
full = pd.date_range("2014-12-01", "2026-10-01", freq="MS")
n2, s2 = nsa.reindex(full), sa.reindex(full)
mom = pd.DataFrame({"n": n2.pct_change(fill_method=None) * 100, "s": s2.pct_change(fill_method=None) * 100}).dropna()
mom = mom[(mom.index.year >= 2015) & (mom.index.year <= 2025)]
seas = (mom.n - mom.s).groupby(mom.index.month).mean()
print("Seasonal factor by month (NSA minus SA, points): " + ", ".join(f"{m}:{seas[m]:+.2f}" for m in range(1, 13)))
print(f"  sum over a year {seas.sum():+.2f}")
# path of the reference CPI's seasonal component: month m CPI contributes seas[m]
# start: ref = Sep CPI + 7/31 of the Oct change -> seasonal level = S(Sep) + 7/31*seas[10]
# end:   ref = Jul 2031 CPI + 14/31 of the Aug change -> seasonal level = S(Jul) + 14/31*seas[8]
# change from Sep 2026 to Jul 2031 = 4 whole years (cancel) + Oct..Jul minus a full cycle = -(seas[8]+seas[9])
start_extra = 7 / 31 * seas[10]
end_extra = 14 / 31 * seas[8]
resid = -(seas[8] + seas[9]) + end_extra - start_extra
years = (pd.Timestamp("2031-10-15") - pd.Timestamp("2026-12-08")).days / 365.25
r5 = last_on_or_before(fred("DFII5"), "2026-12-03")
print(f"October 2031 TIPS from 8 Dec 2026 ({years:.2f} years): seasonal leftover {resid:+.2f} points of CPI over its life, "
      f"{resid / years * 100:+.1f} bp a year")
print(f"  so the quoted real yield ({r5:.2f} on the 5-year) {'understates' if resid > 0 else 'overstates'} the seasonally adjusted real return by about {abs(resid / years * 100):.0f} bp")
