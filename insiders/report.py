"""Charts and RESULTS.md."""

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
TEXT, MUTED, GRID = "#191919", "#666666", "#e6e6e6"


def _axes(ax, title, ylabel):
    ax.set_title(title, loc="left", fontsize=12, color=TEXT, pad=12)
    ax.set_ylabel(ylabel, color=MUTED)
    ax.tick_params(colors=MUTED, labelsize=9)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(GRID)
    ax.yaxis.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def chart_growth(growth, path, title, label="Copy the insiders"):
    fig, ax = plt.subplots(figsize=(8, 4.4), dpi=150)
    labels = {"strategy": label, "SPY": "S&P 500 (SPY)", "equal_weight_sp500": "Equal-weight S&P 500 members"}
    colors = {"strategy": ORANGE, "SPY": BLUE, "equal_weight_sp500": AQUA}
    for c in ("strategy", "SPY", "equal_weight_sp500"):
        y = 10_000 * growth[c]
        ax.plot(growth.index, y, color=colors[c], linewidth=2, label=labels[c])
        ax.text(growth.index[-1], y.iloc[-1], f"  ${y.iloc[-1]:,.0f}", color=TEXT, fontsize=8, va="center")
    _axes(ax, title, "value of $10,000")
    ax.legend(frameon=False, fontsize=8, loc="upper left")
    ax.set_xlim(growth.index[0], growth.index[-1] + pd.Timedelta(days=420))
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def chart_car(table, path):
    t = table[table["benchmark"] == "equal-weight S&P 500"]
    groups = list(dict.fromkeys(t["events"]))
    fig, ax = plt.subplots(figsize=(8, 4.2), dpi=150)
    colors = [ORANGE, BLUE, AQUA, "#f2a600", "#6a4ce2"]
    for i, g in enumerate(groups):
        s = t[t["events"] == g].sort_values("horizon_days")
        ax.errorbar(s["horizon_days"] + (i - 2) * 1.5, s["mean_abnormal_pct"],
                    yerr=1.96 * s["se_pct"], color=colors[i % 5],
                    marker="o", markersize=5, linewidth=1.6, capsize=3, label=g)
    ax.axhline(0, color="#999999", linewidth=1)
    ax.set_xticks([5, 21, 63, 126], ["1 week", "1 month", "3 months", "6 months"])
    _axes(ax, "Return after the filing, minus equal-weight S&P 500 (95% intervals)", "abnormal return (%)")
    ax.legend(frameon=False, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=3)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def _md(df, digits=2):
    cols = [str(c) for c in df.columns]
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for r in df.astype(object).itertuples(index=False):
        out.append("| " + " | ".join(f"{v:,.{digits}f}" if isinstance(v, float) else str(v) for v in r) + " |")
    return "\n".join(out)


def write(out, car, s_all, s_ceo, g_all, g_ceo, counts, top,
          robustness):
    out.mkdir(parents=True, exist_ok=True)
    car.to_csv(out / "abnormal_returns.csv", index=False)
    robustness.to_csv(out / "ceo_strategy_robustness.csv", index=False)
    (out / "summary.json").write_text(json.dumps({"counts": counts, "strategy_all": s_all,
                                                  "strategy_ceo_cfo": s_ceo},
                                                 indent=2, default=str))
    chart_growth(g_all, out / "strategy_all.png", "Buy every insider purchase, hold 6 months")
    chart_growth(g_ceo, out / "strategy_ceo_cfo.png", "Buy only CEO/CFO purchases, hold 6 months",
                 "Copy CEO/CFO purchases")
    chart_car(car, out / "abnormal_returns.png")

    def strat(s):
        return pd.DataFrame([
            {"": "growth of $10,000", "strategy": s["growth_of_10000"]["strategy"],
             "SPY": s["growth_of_10000"]["SPY"],
             "equal-weight": s["growth_of_10000"]["equal_weight_sp500"]},
            {"": "annual return %", "strategy": s["annual_return_pct"]["strategy"],
             "SPY": s["annual_return_pct"]["SPY"],
             "equal-weight": s["annual_return_pct"]["equal_weight_sp500"]},
            {"": "annual volatility %", "strategy": s["annual_volatility_pct"]["strategy"],
             "SPY": s["annual_volatility_pct"]["SPY"],
             "equal-weight": s["annual_volatility_pct"]["equal_weight_sp500"]},
        ])

    def excess(s):
        rows = []
        for b, name in (("SPY", "SPY"), ("equal_weight_sp500", "equal-weight S&P 500")):
            e = s[f"monthly_excess_vs_{b}"]
            rows.append({"vs": name, "avg monthly excess %": e["mean_pct"],
                         "annualized %": e["annualized_pct"],
                         "t-stat (Newey-West)": e["t"], "months": e["months"]})
        return pd.DataFrame(rows)

    main = car[car["horizon_days"].isin([21, 63, 126])][["events", "horizon_days", "benchmark", "n",
                                                         "mean_abnormal_pct",
                                                         "se_pct", "t", "share_beating_pct"]]
    (out / "RESULTS.md").write_text(f"""# S&P500 Insider Buying Study: results

Insider purchases (SEC Form 4, code P) in today's S&P 500 companies, filed {counts['first_filing']} to
{counts['last_filing']}, counted only while the company was in the index. One event = all purchases in a company
filed on the same day, worth at least $10,000 in total. Pure 10%-owner funds are left out.

- Purchase events: {counts['events']:,} ({counts['ceo_cfo']:,} with the CEO or CFO buying, {counts['cluster']:,}
  cluster buys, {counts['big']:,} of $1M+), in {counts['companies']} companies.
- CEO/CFO sales of $100k+, for contrast: {counts['ceo_cfo_sales']:,} events.
- Entry: close of the first trading day after the filing date.

## Returns after the filing (abnormal = stock minus benchmark, buy and hold)

Standard errors are clustered by month (events in the same month move together).

{_md(main)}

![abnormal returns](abnormal_returns.png)

## Strategy: buy every insider purchase and hold 6 months

{s_all['start']} to {s_all['end']}. Equal-weighted across all stocks currently held (about {s_all['avg_stocks_held']:.0f} on
an average day). No trading costs.

{_md(strat(s_all), 1)}

{_md(excess(s_all), 3)}

![strategy](strategy_all.png)

## Only CEO/CFO purchases, hold 6 months

On days with no CEO/CFO position open ({s_ceo['share_of_days_holding_spy_only_pct']:.0f}% of days) it holds SPY.

{_md(strat(s_ceo), 1)}

{_md(excess(s_ceo), 3)}

![ceo strategy](strategy_ceo_cfo.png)

### CEO/CFO strategy by period

{_md(robustness)}

## Biggest CEO/CFO purchases in the sample

{_md(top, 0)}

## Notes

- The event stocks are all current S&P 500 members, which makes them look good against SPY. The equal-weight
  benchmark uses the same companies, counted only after they joined the index, which removes most of that bias.
- 40 comparisons are tested here (groups x horizons x benchmarks), so one t-stat near 2 could easily be luck.
""")
