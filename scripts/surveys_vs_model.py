# Is the Cleveland model just overreacting to 3.7% CPI? Put two surveys next to it.
# SPF: Philadelphia Fed Survey of Professional Forecasters, median 10-year average CPI (CPI10),
#      quarterly; the Q4 2026 survey was released 16 Nov 2026.
# Michigan: median expected price change over the next 5-10 years (PX5_MD), monthly.
# Both are compared with the model's 10-year expected inflation and FRED's T10YIE in the same
# month (for SPF, the middle month of the survey quarter).
import os
import pandas as pd
from common import DATA, RESULTS, fred

ei = pd.read_csv(os.path.join(DATA, "other", "cleveland_expected_inflation.csv"), index_col=0, parse_dates=True)
ei.columns = [c.strip() for c in ei.columns]
model = ei["10 year Expected Inflation"] * 100
be = fred("T10YIE").resample("MS").mean()

spf = pd.read_excel(os.path.join(DATA, "other", "spf_median_cpi10.xlsx"))
spf.index = pd.to_datetime([f"{int(y)}-{3*int(q)-1:02d}-01" for y, q in zip(spf.YEAR, spf.QUARTER)])
spf = pd.to_numeric(spf.CPI10, errors="coerce").dropna()

mi = pd.read_csv(os.path.join(DATA, "other", "michigan_inflation_expectations.csv"))
mi.index = pd.to_datetime(mi.Month + " " + mi.YYYY.astype(str), format="%B %Y")
mi = pd.to_numeric(mi.PX5_MD, errors="coerce").dropna()

def show(name, s, lag_now):
    x = pd.DataFrame({"survey": s, "model": model, "breakeven": be}).dropna()
    x = x[x.index >= "2003-01-01"]
    x["survey_minus_be"] = x.survey - x.breakeven
    x["model_minus_survey"] = x.model - x.survey
    now = x.iloc[-1]
    pct = lambda col: (x[col] <= now[col]).mean() * 100
    print(f"\n{name}, {x.index[0]:%b %Y} to {x.index[-1]:%b %Y} ({len(x)} readings)")
    print(f"  now ({x.index[-1]:%b %Y}): survey {now.survey:.2f}, model {now.model:.2f}, breakeven {now.breakeven:.2f}")
    print(f"  survey minus breakeven {now.survey_minus_be:+.2f}; median since 2003 {x.survey_minus_be.median():+.2f}; percentile {pct('survey_minus_be'):.0f}")
    print(f"  model minus survey {now.model_minus_survey:+.2f}; median since 2003 {x.model_minus_survey.median():+.2f}; percentile {pct('model_minus_survey'):.0f}")
    prev = x.iloc[-1 - lag_now]
    print(f"  a year earlier ({x.index[-1-lag_now]:%b %Y}): survey {prev.survey:.2f}, model {prev.model:.2f}, breakeven {prev.breakeven:.2f}")
    x.round(3).to_csv(os.path.join(RESULTS, f"surveys_{name.split()[0].lower()}.csv"))

show("SPF 10-year CPI", spf, 4)
show("Michigan 5-10 year", mi, 12)
