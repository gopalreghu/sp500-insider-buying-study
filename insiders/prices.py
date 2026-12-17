"""Daily adjusted closing prices from Yahoo Finance chart JSON (one file per ticker, zipped)."""

import json
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd


def parse_chart(raw):
    """Yahoo chart JSON -> adjusted close indexed by trading date (New York)."""
    j = json.loads(raw)
    res = (j.get("chart") or {}).get("result")
    if not res:
        return None
    r = res[0]
    ts = r.get("timestamp")
    adj = (r.get("indicators", {}).get("adjclose") or [{}])[0].get("adjclose")
    if not ts or not adj:
        return None
    tz = r.get("meta", {}).get("exchangeTimezoneName", "America/New_York")
    idx = pd.to_datetime(ts, unit="s", utc=True).tz_convert(tz).normalize().tz_localize(None)
    s = pd.Series(adj, index=idx, dtype="float64").dropna()
    s = s[~s.index.duplicated(keep="last")]
    return s[s > 0]


def load_prices(zip_path):
    """Wide table: trading days x tickers of adjusted close (NaN before listing / after delisting)."""
    z = zipfile.ZipFile(zip_path)
    cols = {}
    for name in z.namelist():
        if not name.endswith(".json"):
            continue
        s = parse_chart(z.read(name))
        if s is not None and len(s) > 20:
            cols[Path(name).stem] = s
    px = pd.DataFrame(cols).sort_index()
    return px


def daily_returns(px):
    return px.pct_change(fill_method=None)


def equal_weight_index(ret, member_from=None, exclude=("SPY", "RSP")):
    """Equal-weighted daily return of the stocks with a price that day.

    member_from = {ticker: date added to the S&P 500}. Stocks only count after that date, same rule as the events.
    """
    r = ret.drop(columns=[c for c in exclude if c in ret.columns])
    if member_from:
        start = pd.Series({t: member_from.get(t) for t in r.columns})
        start = pd.to_datetime(start).fillna(pd.Timestamp("1900-01-01"))
        mask = pd.DataFrame(r.index.values[:, None] >= start.values[None, :], index=r.index,
                            columns=r.columns)
        r = r.where(mask)
    return r.mean(axis=1, skipna=True)


def compound(r):
    return float(np.prod(1 + r.fillna(0.0)) - 1)
