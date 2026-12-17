# S&P500 Insider Buying Study: results

Insider purchases (SEC Form 4, code P) in today's S&P 500 companies, filed 2016-01-04 to
2026-09-30, counted only while the company was in the index. One event = all purchases in a company
filed on the same day, worth at least $10,000 in total. Pure 10%-owner funds are left out.

- Purchase events: 3,447 (715 with the CEO or CFO buying, 1,025
  cluster buys, 700 of $1M+), in 411 companies.
- CEO/CFO sales of $100k+, for contrast: 14,312 events.
- Entry: close of the first trading day after the filing date.

## Returns after the filing (abnormal = stock minus benchmark, buy and hold)

Standard errors are clustered by month (events in the same month move together).

| events | horizon_days | benchmark | n | mean_abnormal_pct | se_pct | t | share_beating_pct |
|---|---|---|---|---|---|---|---|
| all insider purchases | 21 | SPY | 3447 | 0.04 | 0.31 | 0.13 | 49.23 |
| all insider purchases | 21 | equal-weight S&P 500 | 3447 | -0.05 | 0.21 | -0.25 | 48.22 |
| all insider purchases | 63 | SPY | 3433 | 0.32 | 0.46 | 0.70 | 50.54 |
| all insider purchases | 63 | equal-weight S&P 500 | 3433 | 0.08 | 0.29 | 0.28 | 49.32 |
| all insider purchases | 126 | SPY | 3361 | 0.41 | 0.69 | 0.59 | 49.39 |
| all insider purchases | 126 | equal-weight S&P 500 | 3361 | 0.24 | 0.48 | 0.49 | 47.99 |
| CEO/CFO purchases | 21 | SPY | 715 | 0.11 | 0.36 | 0.30 | 51.19 |
| CEO/CFO purchases | 21 | equal-weight S&P 500 | 715 | 0.16 | 0.33 | 0.47 | 50.91 |
| CEO/CFO purchases | 63 | SPY | 710 | 1.10 | 0.73 | 1.50 | 51.41 |
| CEO/CFO purchases | 63 | equal-weight S&P 500 | 710 | 1.28 | 0.64 | 2.01 | 50.99 |
| CEO/CFO purchases | 126 | SPY | 694 | 1.53 | 1.06 | 1.44 | 50.43 |
| CEO/CFO purchases | 126 | equal-weight S&P 500 | 694 | 1.88 | 1.00 | 1.88 | 49.86 |
| cluster buys (2+ insiders, 30 days) | 21 | SPY | 1025 | 0.43 | 0.38 | 1.14 | 49.37 |
| cluster buys (2+ insiders, 30 days) | 21 | equal-weight S&P 500 | 1025 | 0.28 | 0.28 | 1.00 | 48.59 |
| cluster buys (2+ insiders, 30 days) | 63 | SPY | 1022 | 0.17 | 1.01 | 0.17 | 50.59 |
| cluster buys (2+ insiders, 30 days) | 63 | equal-weight S&P 500 | 1022 | -0.17 | 0.80 | -0.21 | 48.04 |
| cluster buys (2+ insiders, 30 days) | 126 | SPY | 1001 | -0.83 | 1.22 | -0.68 | 48.15 |
| cluster buys (2+ insiders, 30 days) | 126 | equal-weight S&P 500 | 1001 | -0.99 | 0.99 | -1.00 | 46.25 |
| purchases of $1M+ | 21 | SPY | 700 | 0.24 | 0.45 | 0.53 | 50.71 |
| purchases of $1M+ | 21 | equal-weight S&P 500 | 700 | 0.05 | 0.39 | 0.12 | 49.71 |
| purchases of $1M+ | 63 | SPY | 693 | 0.36 | 0.80 | 0.45 | 50.65 |
| purchases of $1M+ | 63 | equal-weight S&P 500 | 693 | -0.01 | 0.70 | -0.01 | 49.06 |
| purchases of $1M+ | 126 | SPY | 674 | 1.13 | 1.17 | 0.96 | 51.19 |
| purchases of $1M+ | 126 | equal-weight S&P 500 | 674 | 0.69 | 1.07 | 0.64 | 49.70 |
| CEO/CFO sales ($100k+) | 21 | SPY | 14312 | 0.07 | 0.12 | 0.54 | 49.46 |
| CEO/CFO sales ($100k+) | 21 | equal-weight S&P 500 | 14312 | 0.11 | 0.15 | 0.75 | 49.69 |
| CEO/CFO sales ($100k+) | 63 | SPY | 14239 | 0.03 | 0.24 | 0.13 | 48.25 |
| CEO/CFO sales ($100k+) | 63 | equal-weight S&P 500 | 14239 | 0.08 | 0.30 | 0.26 | 48.40 |
| CEO/CFO sales ($100k+) | 126 | SPY | 13892 | -0.49 | 0.38 | -1.30 | 46.11 |
| CEO/CFO sales ($100k+) | 126 | equal-weight S&P 500 | 13892 | -0.50 | 0.48 | -1.05 | 45.64 |

![abnormal returns](abnormal_returns.png)

## Strategy: buy every insider purchase and hold 6 months

2016-01-08 to 2026-12-07. Equal-weighted across all stocks currently held (about 91 on
an average day). No trading costs.

|  | strategy | SPY | equal-weight |
|---|---|---|---|
| growth of $10,000 | 54,283.0 | 44,190.0 | 49,165.0 |
| annual return % | 16.8 | 14.6 | 15.7 |
| annual volatility % | 19.9 | 17.8 | 18.0 |

| vs | avg monthly excess % | annualized % | t-stat (Newey-West) | months |
|---|---|---|---|---|
| SPY | 0.195 | 2.360 | 1.040 | 132 |
| equal-weight S&P 500 | 0.102 | 1.230 | 1.270 | 132 |

![strategy](strategy_all.png)

## Only CEO/CFO purchases, hold 6 months

On days with no CEO/CFO position open (0% of days) it holds SPY.

|  | strategy | SPY | equal-weight |
|---|---|---|---|
| growth of $10,000 | 66,749.0 | 43,130.0 | 47,969.0 |
| annual return % | 19.0 | 14.3 | 15.4 |
| annual volatility % | 21.1 | 17.8 | 18.0 |

| vs | avg monthly excess % | annualized % | t-stat (Newey-West) | months |
|---|---|---|---|---|
| SPY | 0.382 | 4.690 | 1.460 | 132 |
| equal-weight S&P 500 | 0.290 | 3.530 | 1.500 | 132 |

![ceo strategy](strategy_ceo_cfo.png)

### CEO/CFO strategy by period

| CEO/CFO strategy | annual return % | equal-weight % | excess, annualized % | t-stat |
|---|---|---|---|---|
| 2016-2020 | 24.96 | 17.33 | 6.96 | 1.86 |
| 2021-2026 | 14.23 | 13.91 | 0.76 | 0.27 |
| whole period without Tesla | 19.04 | 15.45 | 3.57 | 1.51 |

## Biggest CEO/CFO purchases in the sample

| issuer | ticker | date | value_musd | insiders |
|---|---|---|---|---|
| Tesla, Inc. | TSLA | 2025-09-15 | 1,000 | 1 |
| Wynn Resorts | WYNN | 2016-01-22 | 32 | 1 |
| Abbott Laboratories | ABT | 2016-07-27 | 32 | 1 |
| UnitedHealth Group | UNH | 2025-05-16 | 32 | 5 |
| KKR & Co. | KKR | 2026-02-18 | 30 | 3 |
| Biogen | BIIB | 2019-05-02 | 28 | 2 |
| JPMorgan Chase | JPM | 2016-02-11 | 27 | 1 |
| Netflix | NFLX | 2022-01-28 | 20 | 1 |

## Notes

- The event stocks are all current S&P 500 members, which makes them look good against SPY. The equal-weight
  benchmark uses the same companies, counted only after they joined the index, which removes most of that bias.
- 40 comparisons are tested here (groups x horizons x benchmarks), so one t-stat near 2 could easily be luck.
