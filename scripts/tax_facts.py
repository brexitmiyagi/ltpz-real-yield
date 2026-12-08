# Prints the two IRS Publication 550 (2025) passages the piece relies on, from the saved excerpt
# (data/other/irs_pub550_excerpts.txt, taken from https://www.irs.gov/pub/irs-pdf/p550.pdf).
import os
from common import DATA
t = open(os.path.join(DATA, "other", "irs_pub550_excerpts.txt")).read()
for k in ("Postpone reporting the interest until the", "you must report as OID any increase in the inflation-adjusted principal amount"):
    print(("found: " if k in t else "MISSING: ") + k)
