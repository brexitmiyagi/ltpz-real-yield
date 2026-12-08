# Breakevens fell from 30 September as Brent came off. How much of that is oil?
# Weekly changes, Jan 2023 to 30 Sep 2026, breakeven on log Brent.
import numpy as np
import pandas as pd
from common import fred

END_FIT = "2026-09-30"

brent = np.log(fred("DCOILBRENTEU"))
series = {
    "5y breakeven": fred("T5YIE"),
    "5y5y forward": fred("T5YIFR"),
    "30y breakeven": (fred("DGS30") - fred("DFII30")).dropna(),
}
print(f"Brent: {np.exp(brent[:END_FIT].iloc[-1]):.2f} on 30 Sep, "
      f"{np.exp(brent.iloc[-1]):.2f} on {brent.index[-1].date()}")
for name, s in series.items():
    d = pd.concat({"b": brent, "y": s}, axis=1, sort=True).dropna()
    w = d.resample("W-FRI").last().diff().dropna()
    fit = w["2023":END_FIT]
    X = np.c_[np.ones(len(fit)), fit.b]
    beta = np.linalg.lstsq(X, fit.y, rcond=None)[0]
    resid = fit.y - X @ beta
    r2 = 1 - (resid**2).sum() / ((fit.y - fit.y.mean()) ** 2).sum()
    start, end = d[:END_FIT].iloc[-1], d.iloc[-1]
    explained = beta[1] * (end.b - start.b) * 100
    actual = (end.y - start.y) * 100
    print(f"{name}: beta {beta[1]:.2f} pts per 100% oil move, R2 {r2:.2f}; "
          f"30 Sep to {d.index[-1].date()}: actual {actual:+.0f} bp, oil explains {explained:+.0f} bp, "
          f"left over {actual-explained:+.0f} bp")
