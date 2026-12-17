# S&P500 Insider Buying Study

Event study of whether insider purchases predict returns for S&P 500 stocks. It uses every Form 4 open-market
purchase in current S&P 500 companies from 2016 to Sep 2026. That's 3,447 events in 411 of the 500 companies (the
other 89 had no qualifying insider purchases), plus 14,312 CEO/CFO sales for comparison.

## Event study

Abnormal returns vs an equal-weight index of the same S&P 500 companies:

| events | horizon | abnormal return | t |
|---|---|---|---|
| all purchases | 3 months | +0.08% | 0.3 |
| CEO/CFO purchases | 3 months | +1.28% | 2.0 |
| CEO/CFO purchases | 6 months | +1.88% | 1.9 |
| cluster buys (2+ insiders in 30 days) | 6 months | -0.99% | -1.0 |
| CEO/CFO sales $100k+ | 6 months | -0.50% | -1.1 |

All purchases together show nothing. CEO/CFO purchases are positive at 3 and 6 months with t around 2.

## Strategy

Buy every purchase after it's filed and hold for 6 months, equal weighted, no trading costs.

| | $10,000 grows to | SPY | equal-weight S&P 500 | excess/yr vs equal-weight | t |
|---|---|---|---|---|---|
| all purchases | $54,283 | $44,190 | $49,165 | +1.2% | 1.3 |
| CEO/CFO only | $66,749 | $43,130 | $47,969 | +3.5% | 1.5 |

SPY and equal-weight end lower in the CEO/CFO row because that run starts a day earlier, on 7 Jan 2016, when SPY
fell 2.4%.

CEO/CFO excess by period was +7.0%/yr in 2016-2020 (t = 1.9) and +0.8%/yr in 2021-2026 (t = 0.3).

I wouldn't read much into the CEO/CFO result. Most of the outperformance comes from 2016, 2019 and 2020 (+18, +14 and
+20 points over equal weight), it lagged in 2017, 2018, 2024 and 2026, and with 40 comparisons (5 groups x 4 horizons x 2
benchmarks) about two t-stats above 2 are expected by chance alone. There are three.

![CEO strategy](reports/strategy_ceo_cfo.png)
![abnormal returns](reports/abnormal_returns.png)

Full tables: [reports/RESULTS.md](reports/RESULTS.md)

## Method

- `insiders/sec.py` reads the SEC Insider Transactions Data Sets, 43 quarterly files. Original Form 4s only, no
  amendments. Transaction codes P and S with shares and price > 0. Roles from the filing: CEO/CFO by title, other
  officer, director, 10% owner. Pure 10%-owner funds are excluded from the main tests.
- Universe is the current S&P 500 matched on CIK, with filings counted only after the company joined the index.
- An event is all purchases in one company filed on the same day, $10k+ in total. A cluster is 2+ insiders buying
  within 30 days.
- Entry at the close of the first trading day after the filing date (filings can come in after the close).
- Buy-and-hold abnormal returns at 1 week, 1 month, 3 months and 6 months, SEs clustered by month.
- The sample only has companies that are in the index today, which makes them look good against SPY. The
  equal-weight benchmark uses the same companies and the same join-date rule, and a test checks that.
- Strategy returns are tested as monthly excess returns with Newey-West SEs.

## Running

```powershell
cd sp500-insider-buying-study
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m pytest -q          # 5 tests, synthetic SEC files and prices

# prices aren't in the repo (Yahoo's terms), so download them first
python scripts/download_data.py prices   # ~15 min
python run.py                # ~1 min, writes reports/
```

The insider trade extract (`data/processed/insider_trades_sp500.csv.gz`, 257k trades) is in the repo. To rebuild it:
`$env:SEC_USER_AGENT="Your Name you@email"`, `python scripts/download_data.py sec`, `python run.py --sec-raw data/raw/sec`

## Caveats

- current index members only, so companies that dropped out (often after bad news) are missing. That's why the
  main benchmark uses the same companies
- large caps only, and the insider effect is usually found to be stronger in small caps
- no trading costs or taxes, dividends through adjusted prices
- the SEC only flags 10b5-1 plan trades from 2023, so they aren't separated out

Data: SEC Insider Transactions Data Sets (public domain), S&P 500 list from
[datasets/s-and-p-500-companies](https://github.com/datasets/s-and-p-500-companies) (ODC-PDDL), daily prices from
Yahoo Finance (downloaded locally, not redistributed).
