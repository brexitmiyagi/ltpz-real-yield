# Three input files are too big for GitHub's web upload, so they aren't in data/.
# Run this once before anything else and it puts them in data/other/.
#   feds200628.csv  Fed Board nominal zero-coupon curve (Gurkaynak, Sack and Wright)
#   feds200805.csv  Fed Board TIPS zero-coupon curve (Gurkaynak, Sack and Wright)
#   acm_term_premium.xls  NY Fed ACM term premium
# The Board and the NY Fed revise these files, so a fresh copy can differ slightly from the one I used
# (my copies were downloaded on 8 Dec 2026: 16,682,810 / 15,212,811 / 10,181,632 bytes).
import os
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "data", "other")
FILES = {
    "feds200628.csv": "https://www.federalreserve.gov/data/yield-curve-tables/feds200628.csv",
    "feds200805.csv": "https://www.federalreserve.gov/data/yield-curve-tables/feds200805.csv",
    "acm_term_premium.xls": "https://www.newyorkfed.org/medialibrary/media/research/data_indicators/ACMTermPremium.xls",
}
os.makedirs(OUT, exist_ok=True)
for name, url in FILES.items():
    path = os.path.join(OUT, name)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req) as r, open(path, "wb") as f:
        f.write(r.read())
    print(f"{name}: {os.path.getsize(path):,} bytes")
