"""S&P500 insider buying study.

    python run.py                    # uses the committed insider-trade extract + data/raw/prices.zip
    python run.py --sec-raw folder   # rebuild the extract from the SEC quarterly zip files first
"""

import argparse
from pathlib import Path

import pandas as pd

from insiders.prices import daily_returns, equal_weight_index, load_prices
from insiders.report import write
from insiders.sec import load_all
from insiders.study import build_events, event_returns, strategy, strategy_stats, summarize, universe

ROOT = Path(__file__).resolve().parent
TRADES = ROOT / "data" / "processed" / "insider_trades_sp500.csv.gz"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sec-raw", default=None, help="folder with the SEC *_form345.zip files")
    ap.add_argument("--prices", default=str(ROOT / "data" / "raw" / "prices.zip"))
    ap.add_argument("--constituents", default=str(ROOT / "data" / "raw" / "sp500_constituents.csv"))
    ap.add_argument("--out", default=str(ROOT / "reports"))
    a = ap.parse_args()

    cons = pd.read_csv(a.constituents)
    uni = universe(cons)
    if a.sec_raw:
        tr = load_all(Path(a.sec_raw), set(uni["cik"]))
        TRADES.parent.mkdir(parents=True, exist_ok=True)
        tr.to_csv(TRADES, index=False)
        print(f"wrote {TRADES} ({len(tr):,} trades)")
    tr = pd.read_csv(TRADES, parse_dates=["filing_date", "trans_date"])

    if not Path(a.prices).exists():
        raise SystemExit(f"Price file not found: {a.prices}\n"
                         "Prices aren't in the repo (Yahoo's terms don't allow sharing them). Get them with:\n"
                         "    python scripts/download_data.py prices      (about 15 minutes)\n"
                         "or copy a prices.zip you already have into data/raw/.")
    px = load_prices(Path(a.prices))
    ret = daily_returns(px)
    ew = equal_weight_index(ret, dict(zip(uni["ticker"], uni["date_added"])))
    ew_level = (1 + ew.fillna(0)).cumprod()

    ev = build_events(tr, uni)
    er = event_returns(ev, px, ew_level)
    sales = build_events(tr, uni, code="S", min_value=100_000)
    ers = event_returns(sales[sales["top_role"] == "CEO/CFO"], px, ew_level)
    rows = (summarize(er, "all insider purchases") + summarize(er[er["top_role"] == "CEO/CFO"],
                                                               "CEO/CFO purchases")
            + summarize(er[er["cluster"]], "cluster buys (2+ insiders, 30 days)")
            + summarize(er[er["value"] >= 1e6],
                        "purchases of $1M+") + summarize(ers, "CEO/CFO sales ($100k+)"))
    car = pd.DataFrame(rows)

    s_all, g_all = strategy_stats(strategy(ev, px, ret, ew))
    s_ceo, g_ceo = strategy_stats(strategy(ev[ev["top_role"] == "CEO/CFO"], px, ret, ew,
                                           start=str(ev["filing_date"].min().date())))
    counts = {"events": len(ev), "ceo_cfo": int((ev["top_role"] == "CEO/CFO").sum()),
              "cluster": int(ev["cluster"].sum()),
              "big": int((ev["value"] >= 1e6).sum()), "companies": int(ev["cik"].nunique()),
              "ceo_cfo_sales": int((sales["top_role"] == "CEO/CFO").sum()),
              "first_filing": str(tr["filing_date"].min().date()),
              "last_filing": str(tr["filing_date"].max().date()),
              "price_days": len(px), "tickers_with_prices": int(px.shape[1])}
    top = (ev[ev["top_role"] == "CEO/CFO"].nlargest(8, "value")
           .assign(date=lambda d: d["filing_date"].dt.date.astype(str), value_musd=lambda d: d["value"] / 1e6)
           [["issuer", "ticker", "date", "value_musd", "insiders"]])
    ceo = ev[ev["top_role"] == "CEO/CFO"]
    st_ceo = strategy(ceo, px, ret, ew, start=str(ev["filing_date"].min().date()))
    rob = []
    for label, frame in [("2016-2020", st_ceo[:"2020-12-31"]), ("2021-2026", st_ceo["2021-01-01":]),
                         ("whole period without Tesla", strategy(ceo[ceo["ticker"] != "TSLA"], px, ret, ew,
                                                                 start=str(ev["filing_date"].min().date())))]:
        s, _ = strategy_stats(frame)
        e = s["monthly_excess_vs_equal_weight_sp500"]
        rob.append({"CEO/CFO strategy": label, "annual return %": s["annual_return_pct"]["strategy"],
                    "equal-weight %": s["annual_return_pct"]["equal_weight_sp500"],
                    "excess, annualized %": e["annualized_pct"], "t-stat": e["t"]})
    write(Path(a.out), car, s_all, s_ceo, g_all, g_ceo, counts, top, pd.DataFrame(rob))
    print(car[(car["horizon_days"] == 63)].round(2).to_string())
    print({k: s_all[k] for k in ("growth_of_10000", "monthly_excess_vs_SPY",
                                 "monthly_excess_vs_equal_weight_sp500")})
    print(f"report: {Path(a.out) / 'RESULTS.md'}")


if __name__ == "__main__":
    main()
