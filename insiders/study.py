"""Events, buy-and-hold abnormal returns and the copy-the-CEO strategy.

Event: a company in the S&P 500 at the time with insider purchases (Form 4, code P) of $10k+
in total filed on one day. Entry is the close of the next trading day after the filing date.

Benchmarks: SPY, and an equal-weighted index of current S&P 500 members. The event stocks are
also current members, so the second one cancels out most of that bias.
"""

import numpy as np
import pandas as pd

from .sec import role

HORIZONS = (5, 21, 63, 126)          # trading days: a week, a month, three months, six months
MIN_EVENT_VALUE = 10_000


def universe(constituents):
    """CIK -> ticker (Yahoo style) and the date the company joined the index."""
    c = constituents.copy()
    c["ticker"] = c["Symbol"].str.replace(".", "-", regex=False)
    c["cik"] = c["CIK"].astype(int)
    c["date_added"] = pd.to_datetime(c["Date added"], errors="coerce")
    return c.drop_duplicates("cik")[["cik", "ticker", "Security", "GICS Sector", "date_added"]]


def build_events(trades, uni, code="P", min_value=MIN_EVENT_VALUE,
                 include_10pct_only=False):
    t = trades[trades["code"] == code].copy()
    t["role"] = role(t)
    if not include_10pct_only:
        t = t[~t["role"].isin(["10% owner only", "other"])]
    t = t.merge(uni, on="cik", how="inner")
    t = t[t["date_added"].isna() | (t["filing_date"] >= t["date_added"])]      # only while in the index
    rank = {"CEO/CFO": 0, "other officer": 1, "director": 2, "10% owner only": 3, "other": 4}
    t["role_rank"] = t["role"].map(rank)
    ev = t.groupby(["cik", "ticker", "filing_date"]).agg(
        value=("value", "sum"), insiders=("owner_cik", "nunique"), trades=("value", "size"),
        top_role_rank=("role_rank", "min"), issuer=("Security", "first"), sector=("GICS Sector",
                                                                                  "first")).reset_index()
    inv = {v: k for k, v in rank.items()}
    ev["top_role"] = ev["top_role_rank"].map(inv)
    ev = ev[ev["value"] >= min_value].sort_values(["cik", "filing_date"]).reset_index(drop=True)
    # cluster: two or more different insiders bought within the 30 days up to this filing
    t2 = t[["cik", "filing_date", "owner_cik"]].drop_duplicates()
    counts = []
    for _, e in ev.iterrows():
        w = t2[(t2["cik"] == e["cik"]) & t2["filing_date"].between(e["filing_date"] - pd.Timedelta(days=30), e["filing_date"])]
        counts.append(w["owner_cik"].nunique())
    ev["insiders_30d"] = counts
    ev["cluster"] = ev["insiders_30d"] >= 2
    return ev


def entry_index(dates, filing_dates):
    """Position of the first trading day strictly after each filing date."""
    return np.searchsorted(dates.values, filing_dates.values.astype("datetime64[ns]"), side="right")


def event_returns(ev, px, ew_level, horizons=HORIZONS):
    """Buy-and-hold returns from the entry close, for the stock, SPY and the equal-weight index."""
    dates = px.index
    pos = entry_index(dates, ev["filing_date"])
    spy = px["SPY"]
    out = ev.copy()
    out["entry_date"] = [dates[p] if p < len(dates) else pd.NaT for p in pos]
    for h in horizons:
        r, rs, re_ = [], [], []
        for (tick, p) in zip(ev["ticker"], pos):
            if tick not in px.columns or p + h >= len(dates):
                r.append(np.nan)
                rs.append(np.nan)
                re_.append(np.nan)
                continue
            p0, p1 = px[tick].iat[p], px[tick].iat[p + h]
            r.append(p1 / p0 - 1 if pd.notna(p0) and pd.notna(p1) else np.nan)
            rs.append(spy.iat[p + h] / spy.iat[p] - 1)
            re_.append(ew_level.iat[p + h] / ew_level.iat[p] - 1)
        out[f"ret_{h}"] = r
        out[f"abn_spy_{h}"] = np.array(r) - np.array(rs)
        out[f"abn_ew_{h}"] = np.array(r) - np.array(re_)
    return out


def clustered_mean(x, groups):
    """Mean with a standard error clustered by group (events in the same month move together)."""
    m = x.notna()
    x, g = x[m].to_numpy(float), groups[m].to_numpy()
    n = len(x)
    if n < 2:
        return float("nan"), float("nan"), n
    mu = x.mean()
    e = x - mu
    sums = pd.Series(e).groupby(g).sum().to_numpy()
    G = len(sums)
    var = (G / (G - 1)) * (sums ** 2).sum() / n ** 2 if G > 1 else float("nan")
    return float(mu), float(np.sqrt(var)), n


def summarize(er, label, horizons=HORIZONS):
    month = er["entry_date"].dt.to_period("M").astype(str)
    rows = []
    for h in horizons:
        for bench in ("spy", "ew"):
            m, se, n = clustered_mean(er[f"abn_{bench}_{h}"], month)
            hit = float((er[f"abn_{bench}_{h}"].dropna() > 0).mean()) if n else float("nan")
            rows.append({"events": label, "horizon_days": h,
                         "benchmark": "SPY" if bench == "spy" else "equal-weight S&P 500",
                         "n": n, "mean_abnormal_pct": 100 * m, "se_pct": 100 * se,
                         "t": m / se if se and se == se else float("nan"), "share_beating_pct": 100 * hit})
    return rows


def strategy(ev, px, ret, ew_ret, hold=126,
             start=None):
    """Hold each stock for `hold` trading days starting the day after the filing.
    Equal weight across everything currently held, and SPY on days with nothing held.
    """
    dates = px.index
    pos = entry_index(dates, ev["filing_date"])
    member = pd.DataFrame(False, index=dates, columns=px.columns)
    for tick, p in zip(ev["ticker"], pos):
        if tick in member.columns and p < len(dates):
            # bought at the close of day p, so its returns count from day p+1 to p+hold
            member.iloc[p + 1: p + 1 + hold, member.columns.get_loc(tick)] = True
    held = ret.where(member)
    n_held = held.notna().sum(axis=1)
    port = held.mean(axis=1).where(n_held > 0, ret["SPY"])
    df = pd.DataFrame({"strategy": port, "SPY": ret["SPY"], "equal_weight_sp500": ew_ret,
                       "stocks_held": n_held})
    first = dates[min(pos)] if len(pos) else dates[0]
    df = df[df.index > (pd.Timestamp(start) if start else first)].dropna(subset=["SPY"])
    return df


def strategy_stats(df):
    growth = (1 + df[["strategy", "SPY", "equal_weight_sp500"]].fillna(0)).cumprod()
    years = (df.index[-1] - df.index[0]).days / 365.25
    cagr = growth.iloc[-1] ** (1 / years) - 1
    monthly = (1 + df[["strategy", "SPY",
                       "equal_weight_sp500"]].fillna(0)).groupby(df.index.to_period("M")).prod() - 1
    out = {"start": str(df.index[0].date()), "end": str(df.index[-1].date()), "years": round(years, 2),
           "growth_of_10000": {k: round(10_000 * float(v), 0) for k, v in growth.iloc[-1].items()},
           "annual_return_pct": {k: round(100 * float(v), 2) for k, v in cagr.items()},
           "annual_volatility_pct": {k: round(100 * float(df[k].std() * np.sqrt(252)), 2)
                                     for k in ("strategy", "SPY", "equal_weight_sp500")},
           "avg_stocks_held": round(float(df["stocks_held"].mean()), 1),
           "share_of_days_holding_spy_only_pct": round(100 * float((df["stocks_held"] == 0).mean()), 1)}
    for bench in ("SPY", "equal_weight_sp500"):
        d = monthly["strategy"] - monthly[bench]
        m, se = newey_west_mean(d.to_numpy(), lags=3)
        out[f"monthly_excess_vs_{bench}"] = {"mean_pct": round(100 * m, 3), "se_pct": round(100 * se, 3),
                                             "t": round(m / se, 2), "months": int(len(d)),
                                             "annualized_pct": round(100 * ((1 + m) ** 12 - 1), 2)}
    return out, growth


def newey_west_mean(x, lags=3):
    x = np.asarray(x, float)
    x = x[~np.isnan(x)]
    n = len(x)
    mu = x.mean()
    e = x - mu
    s = (e @ e) / n
    for L in range(1, lags + 1):
        w = 1 - L / (lags + 1)
        s += 2 * w * (e[L:] @ e[:-L]) / n
    return float(mu), float(np.sqrt(s / n))
