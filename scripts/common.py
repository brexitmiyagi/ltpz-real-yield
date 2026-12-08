import os
import re
import datetime as dt
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data")
RESULTS = os.path.join(HERE, "..", "results")
os.makedirs(RESULTS, exist_ok=True)


def fred(series):
    """One FRED series as a float Series indexed by date. Blank days dropped."""
    path = os.path.join(DATA, "fred", series + ".csv")
    s = pd.read_csv(path, index_col=0, parse_dates=True).iloc[:, 0]
    return pd.to_numeric(s, errors="coerce").dropna()


def last_on_or_before(s, date):
    return s[: pd.Timestamp(date)].iloc[-1]


def nport_holdings(report_date):
    """LTPZ holdings from its N-PORT filing for one quarter end."""
    path = os.path.join(DATA, "sec", f"ltpz_nport_{report_date}.xml")
    x = open(path).read()

    def g(block, tag):
        m = re.search(f"<{tag}>(.*?)</{tag}>", block, re.S)
        return m.group(1) if m else ""

    rows = []
    for b in re.findall(r"<invstOrSec>(.*?)</invstOrSec>", x, re.S):
        if "INFL" not in g(b, "title").upper():
            continue
        rows.append(
            dict(
                cusip=g(b, "cusip"),
                maturity=g(b, "maturityDt"),
                balance=float(g(b, "balance")),
                value=float(g(b, "valUSD")),
            )
        )
    return pd.DataFrame(rows), x


def nport_flows(xml):
    """Monthly sales and redemptions of fund shares (N-PORT Item B.6)."""
    out = []
    for i in (1, 2, 3):
        m = re.search(rf"<mon{i}Flow ([^/]*)/>", xml)
        attrs = dict(re.findall(r'(\w+)="([-\d.]+)"', m.group(1)))
        out.append((i, float(attrs["sales"]), float(attrs["redemption"])))
    rets = [float(v) for v in re.findall(r'rtn\d="([-\d.]+)"', xml)]
    net = float(re.search(r"<netAssets>(.*?)</netAssets>", xml).group(1))
    return out, rets, net


# ---- TIPS bond math (street convention, semiannual, Feb 15 / Aug 15 coupons) ----

def _schedule(settle, maturity):
    dates = []
    d = maturity
    while d > settle:
        dates.append(d)
        d = dt.date(d.year if d.month == 8 else d.year - 1, 2 if d.month == 8 else 8, 15)
    return d, sorted(dates)


def clean_price(y, coupon, maturity, settle):
    """Clean price per 100 of inflation-adjusted principal at real yield y."""
    prev, dates = _schedule(settle, maturity)
    nxt = dates[0]
    w = (nxt - settle).days / (nxt - prev).days
    pv = 0.0
    for i, d in enumerate(dates):
        cf = coupon / 2 * 100 + (100 if d == maturity else 0)
        pv += cf / (1 + y / 2) ** (i + w)
    accrued = coupon / 2 * 100 * (settle - prev).days / (nxt - prev).days
    return pv - accrued


def real_yield(price, coupon, maturity, settle):
    lo, hi = -0.05, 0.20
    for _ in range(200):
        mid = (lo + hi) / 2
        if clean_price(mid, coupon, maturity, settle) > price:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def mod_duration(y, coupon, maturity, settle, bump=0.0001):
    p0 = clean_price(y, coupon, maturity, settle)
    p1 = clean_price(y + bump, coupon, maturity, settle)
    return -(p1 - p0) / p0 / bump
