# Run one curve-fit variant over the whole history and save its parameters.
#   python fit_variants.py base      every TIPS with 1.5+ years left (the piece's curve)
#   python fit_variants.py nogap     same, but drops bonds maturing 2036-2040 at the 2026 dates and,
#                                    at every date, bonds with 9.5 to 14.5 years left (the stretch the
#                                    2036-46 forward depends on), so the curve there is pure model
import os
import sys
from curve_lib import curve_history, RESULTS

v = sys.argv[1]
if v == "base":
    h = curve_history()
elif v == "nogap":
    h = curve_history(exclude=lambda yrs, yr: ((yrs >= 9.5) & (yrs <= 14.5)) | ((yr >= 2036) & (yr <= 2040)))
h.to_csv(os.path.join(RESULTS, f"curve_params_{v}.csv"))
print(v, len(h), "dates")
