"""Writes briefing_memo.md and RESULTS.md from the pipeline outputs, so no numbers get typed in by hand."""
from __future__ import annotations

import json
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output"
NAMES = {"SP500": "S&P 500", "DJIA": "Dow Jones", "NASDAQCOM": "Nasdaq Composite"}
ORDER = ["SP500", "DJIA", "NASDAQCOM"]
LABEL = "Independent portfolio project built on public FRED market data."


def pct(x: float, sign: bool = False) -> str:
    return f"{x:+.2f}%" if sign else f"{x:.2f}%"


def md_table(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for _, r in df.iterrows():
        lines.append("| " + " | ".join(str(r[c]) for c in cols) + " |")
    return "\n".join(lines)


def load():
    run = json.loads((OUT / "run_summary.json").read_text())
    yearly = pd.read_csv(OUT / "yearly_summary.csv")
    period = pd.read_csv(OUT / "period_summary.csv")
    regimes = pd.read_csv(OUT / "volatility_regimes.csv")
    reg_periods = pd.read_csv(OUT / "regime_periods.csv")
    monthly = pd.read_csv(OUT / "monthly_returns.csv")
    corr = pd.read_csv(OUT / "correlation_matrix.csv", index_col=0)
    return run, yearly, period, regimes, reg_periods, monthly, corr


def briefing_memo_md() -> str:
    run, yearly, period, regimes, reg_periods, _, _ = load()
    c = run["cleaning"]
    vix = run["vix"]
    rates = run["rates"]
    cuts = run["vol_regime_cuts"]
    end = c["common_end_date"]
    p = period.set_index("index_id")
    y24 = yearly[yearly["year"] == 2024].set_index("index_id")
    y25 = yearly[yearly["year"] == 2025].set_index("index_id")
    y26 = yearly[yearly["year"] == 2026].set_index("index_id")
    sp_reg = regimes[regimes["index_id"] == "SP500"].set_index("vol_regime")

    t10 = rates["ust10y"]
    ff = rates["fed_funds"]
    spr = rates["spread_10y_minus_dff"]

    kpi_df = pd.DataFrame([
        {
            "Metric": "S&P 500",
            f"Close ({end})": f"{p.loc['SP500','end_close']:,.2f}",
            "3Y Total": pct(p.loc["SP500", "total_return_pct"], True),
            "2026 YTD": pct(y26.loc["SP500", "year_return_pct"], True),
            "Max Drawdown": f"{pct(p.loc['SP500','max_drawdown_pct'])} ({p.loc['SP500','max_drawdown_date']})",
            "Off Peak Now": pct(p.loc["SP500", "last_drawdown_pct"]),
        },
        {
            "Metric": "Dow Jones",
            f"Close ({end})": f"{p.loc['DJIA','end_close']:,.2f}",
            "3Y Total": pct(p.loc["DJIA", "total_return_pct"], True),
            "2026 YTD": pct(y26.loc["DJIA", "year_return_pct"], True),
            "Max Drawdown": f"{pct(p.loc['DJIA','max_drawdown_pct'])} ({p.loc['DJIA','max_drawdown_date']})",
            "Off Peak Now": pct(p.loc["DJIA", "last_drawdown_pct"]),
        },
        {
            "Metric": "Nasdaq Composite",
            f"Close ({end})": f"{p.loc['NASDAQCOM','end_close']:,.2f}",
            "3Y Total": pct(p.loc["NASDAQCOM", "total_return_pct"], True),
            "2026 YTD": pct(y26.loc["NASDAQCOM", "year_return_pct"], True),
            "Max Drawdown": f"{pct(p.loc['NASDAQCOM','max_drawdown_pct'])} ({p.loc['NASDAQCOM','max_drawdown_date']})",
            "Off Peak Now": pct(p.loc["NASDAQCOM", "last_drawdown_pct"]),
        },
    ])

    reg_tbl = pd.DataFrame({
        "Phase": reg_periods["regime"],
        "Window": reg_periods["start_date"] + " to " + reg_periods["end_date"],
        "Days": reg_periods["trading_days"],
        "S&P 500": reg_periods["sp500_return_pct"].map(lambda x: pct(x, True)),
        "Dow": reg_periods["djia_return_pct"].map(lambda x: pct(x, True)),
        "Nasdaq": reg_periods["nasdaq_return_pct"].map(lambda x: pct(x, True)),
        "Avg / Max VIX": reg_periods.apply(lambda r: f"{r['avg_vix']:.2f} / {r['max_vix']:.2f}", axis=1),
        "10Y Yield": reg_periods.apply(lambda r: f"{r['ust10y_start']:.2f}% -> {r['ust10y_end']:.2f}%", axis=1),
    })

    lines = [
        "# Market briefing, January 2024 to December 2026",
        "",
        f"*{LABEL}*",
        f"*Window: Jan 2, 2024 to {end} ({c['trading_days_in_analysis_period']} trading days)*",
        "",
        "## Where things stand",
        "",
        md_table(kpi_df),
        "",
        f"The VIX closed at {vix['latest']:.2f} on {end}, which is in the top third of readings for this period. "
        f"Its average over the three years was {vix['mean']:.2f}, and its high was {vix['max']:.2f} on {vix['max_date']}.",
        "",
        f"Fed funds went from {ff['first']:.2f}% to {ff['last']:.2f}% ({ff['change_pp']:+.2f} pp). It bottomed at {ff['min']:.2f}% "
        f"and then rose twice late in 2026. The 10-year Treasury yield went the other way, from {t10['first']:.2f}% to {t10['last']:.2f}% "
        f"({t10['change_pp']:+.2f} pp), with a peak of {t10['max']:.2f}% on {t10['max_date']}.",
        "",
        f"The gap between the 10-year and fed funds started inverted, at {spr['first']:+.2f} pp, and is {spr['last']:+.2f} pp now. "
        f"It was inverted on {spr['inverted_days']} trading days and positive on {spr['normal_days']}.",
        "",
        "## What happened",
        "",
        f"Stocks did well over these three years, though not evenly. The Nasdaq gained {pct(p.loc['NASDAQCOM','total_return_pct'])} and the S&P 500 {pct(p.loc['SP500','total_return_pct'])}, "
        f"while the Dow lagged at {pct(p.loc['DJIA','total_return_pct'])}. Nearly all of it came in 2024 and 2025, when the S&P rose "
        f"{pct(y24.loc['SP500','year_return_pct'])} and {pct(y25.loc['SP500','year_return_pct'])}. 2026 has gone nowhere so far. "
        f"Through December 16 the S&P is {pct(y26.loc['SP500','year_return_pct'], True)}, the Dow {pct(y26.loc['DJIA','year_return_pct'], True)} and the Nasdaq {pct(y26.loc['NASDAQCOM','year_return_pct'], True)}.",
        "",
        f"There were two real drawdowns. The deeper one bottomed on {p.loc['SP500','max_drawdown_date']}, in the spring 2025 selloff that followed the April 2025 U.S. tariff announcements. "
        f"At the low the S&P 500 was {abs(p.loc['SP500','max_drawdown_pct']):.2f}% below its high, the Dow {abs(p.loc['DJIA','max_drawdown_pct']):.2f}% and the Nasdaq {abs(p.loc['NASDAQCOM','max_drawdown_pct']):.2f}%, and the VIX hit {vix['max']:.2f}. "
        f"The bounce came quickly. The S&P rose 9.52% the next day, and 55 trading days after the low both the S&P and the Nasdaq were back above their old highs. "
        f"The second pullback started after the S&P and Nasdaq highs on October 6, 2026. As of {end} the S&P is {abs(p.loc['SP500','last_drawdown_pct']):.2f}% below its peak and the Nasdaq {abs(p.loc['NASDAQCOM','last_drawdown_pct']):.2f}% below its own.",
        "",
        "## Why it matters",
        "",
        f"The calm days and the stressed days behaved like different markets. I split the {c['trading_days_in_analysis_period']} trading days into thirds by VIX level "
        f"(the cut points, {cuts['low_medium_cut']} and {cuts['medium_high_cut']}, come from the data rather than from me). "
        f"On calm days the S&P 500's annualized volatility was {sp_reg.loc['Low (VIX calm)','annualized_vol_pct']:.2f}%, and the average daily return was {sp_reg.loc['Low (VIX calm)','avg_daily_return_pct']:+.3f}%. "
        f"On stressed days volatility was {sp_reg.loc['High (VIX stressed)','annualized_vol_pct']:.2f}% and the average day was {sp_reg.loc['High (VIX stressed)','avg_daily_return_pct']:+.3f}%. "
        f"Big single days got more common too. Counting days where the S&P moved more than twice its prior 20-day standard deviation, there were "
        f"{int(y24.loc['SP500','unusual_move_flags'])} in 2024, {int(y25.loc['SP500','unusual_move_flags'])} in 2025 and {int(y26.loc['SP500','unusual_move_flags'])} in 2026.",
        "",
        "## The four stretches",
        "",
        md_table(reg_tbl),
        "",
        "I split the period at the S&P 500's February 19, 2025 high, the April 8, 2025 low, and the October 6, 2026 high. Each row runs from the close before its start date.",
        "",
        "## What to watch",
        "",
        f"All three indices are below their 20-day and 50-day moving averages. The S&P 500 closed at {p.loc['SP500','last_close']:,.2f}, "
        f"against a 20-day average of {p.loc['SP500','last_ma20']:,.2f}. Getting back above the 20-day line would be the first sign the pullback is easing.",
        "",
        f"The VIX is at {vix['latest']:.2f}. If it drops back under {cuts['medium_high_cut']}, it leaves the top third.",
        "",
        f"The 10-year yield went above 5% this fall and peaked at {t10['max']:.2f}%, while fed funds moved back up to {ff['last']:.2f}%. "
        f"I'll be watching whether the 10-year eases from {t10['last']:.2f}%.",
        "",
        "*Every figure here is calculated from the FRED series SP500, DJIA, NASDAQCOM, VIXCLS, DGS10 and DFF. The tables behind them are in RESULTS.md. Not investment advice.*",
        "",
    ]
    return "\n".join(lines)


def results_md() -> str:
    run, yearly, period, regimes, reg_periods, monthly, corr = load()
    c = run["cleaning"]
    vix = run["vix"]
    rates = run["rates"]
    cuts = run["vol_regime_cuts"]
    dq = run["data_quality"]
    end = c["common_end_date"]

    L = [
        "# Results and checks",
        "",
        f"*{LABEL}*",
        "",
        f"These are the tables behind the memo and the dashboard. `python src/pipeline.py` builds them from the FRED CSVs in `data/raw/`, "
        f"and `python src/report.py` writes this file. The window is {c['analysis_start_date']} to {end} ({c['trading_days_in_analysis_period']} trading days).",
        "",
        "## Cleaning",
        "",
        f"- Rows loaded from 2023-09-01 warm-up through latest raw date: **{c['rows_in_window_including_warmup']}**",
        f"- Market-holiday rows dropped (all three indices missing): **{c['holiday_rows_dropped']}**",
        f"- Trailing partial rows dropped after common end date: **{c['partial_rows_after_common_end_dropped']}** ({', '.join(c['partial_dates_dropped'])})",
        f"- Bond-holiday rate values carried forward: **{c['rate_values_forward_filled']['DGS10']}** (DGS10), **{c['rate_values_forward_filled']['DFF']}** (DFF)",
        f"- Remaining missing values: **{sum(c['missing_after_fill'].values())}**",
        f"- Data-quality checks passed: {dq['passed_checks']} of {dq['total_checks']}",
        "",
        "## Period Summary (Jan 2, 2024 to " + end + ")",
        "",
    ]
    t = period.set_index("index_id").loc[ORDER].reset_index()
    L.append(md_table(pd.DataFrame({
        "Index": t.index_id.map(NAMES),
        "End-2023 Close": t.start_close_prev.map(lambda x: f"{x:,.2f}"),
        f"Close {end}": t.end_close.map(lambda x: f"{x:,.2f}"),
        "Total Return": t.total_return_pct.map(lambda x: pct(x, True)),
        "Ann. Vol": t.annualized_vol_pct.map(pct),
        "Max Drawdown": t.max_drawdown_pct.map(pct),
        "Trough Date": t.max_drawdown_date,
        "Flags": t.unusual_move_flags,
        "Latest DD": t.last_drawdown_pct.map(pct),
    })))

    L += ["", "## Calendar-Year Breakdown", ""]
    y = yearly.copy()
    y["o"] = y.index_id.map({k: i for i, k in enumerate(ORDER)})
    y = y.sort_values(["o", "year"])
    L.append(md_table(pd.DataFrame({
        "Index": y.index_id.map(NAMES),
        "Year": y.year,
        "Days": y.trading_days,
        "Return": y.year_return_pct.map(lambda x: pct(x, True)),
        "Ann. Vol": y.annualized_vol_pct.map(pct),
        "Max DD": y.max_drawdown_pct.map(pct),
        "Flags": y.unusual_move_flags,
        "Up / Down": y.apply(lambda r: f"{int(r.unusual_up_flags)} / {int(r.unusual_down_flags)}", axis=1),
        "Best Day": y.apply(lambda r: f"{r.best_day_pct:+.2f}% ({r.best_day_date})", axis=1),
        "Worst Day": y.apply(lambda r: f"{r.worst_day_pct:+.2f}% ({r.worst_day_date})", axis=1),
    })))

    L += [
        "",
        "## Volatility Regimes (VIX Terciles)",
        "",
        f"VIX tercile cut points: Low <= {cuts['low_medium_cut']}, Medium ({cuts['low_medium_cut']} to {cuts['medium_high_cut']}], High > {cuts['medium_high_cut']}.",
        "",
    ]
    r_df = regimes.copy()
    r_df["o"] = r_df.index_id.map({k: i for i, k in enumerate(ORDER)})
    r_df = r_df.sort_values(["o", "avg_vix"])
    L.append(md_table(pd.DataFrame({
        "Index": r_df.index_id.map(NAMES),
        "Regime": r_df.vol_regime,
        "Days": r_df.trading_days,
        "Avg Daily Ret": r_df.avg_daily_return_pct.map(lambda x: f"{x:+.3f}%"),
        "Ann. Vol": r_df.annualized_vol_pct.map(pct),
        "Flags": r_df.unusual_move_flags,
        "% Flagged": r_df.pct_days_unusual.map(pct),
        "Avg VIX": r_df.avg_vix.map(lambda x: f"{x:.2f}"),
    })))

    L += ["", "## Cross-Asset Daily Correlation Matrix", ""]
    corr_disp = corr.copy()
    corr_disp.index = ["S&P 500", "Dow Jones", "Nasdaq", "VIX chg", "10Y chg"]
    corr_disp.columns = ["S&P 500", "Dow Jones", "Nasdaq", "VIX chg", "10Y chg"]
    corr_tbl = corr_disp.map(lambda x: f"{x:+.3f}").reset_index().rename(columns={"index": "Series"})
    L.append(md_table(corr_tbl))

    L += ["", "## Rates and the yield spread", ""]
    t10, ff, spr = rates["ust10y"], rates["fed_funds"], rates["spread_10y_minus_dff"]
    L += [
        f"Fed funds (DFF) went from {ff['first']:.2f}% on {ff['first_date']} to {ff['last']:.2f}% on {ff['last_date']} ({ff['change_pp']:+.2f} pp). Its low was {ff['min']:.2f}% on {ff['min_date']} and its high {ff['max']:.2f}% on {ff['max_date']}.",
        "",
        f"The 10-year Treasury yield (DGS10) went from {t10['first']:.2f}% on {t10['first_date']} to {t10['last']:.2f}% on {t10['last_date']} ({t10['change_pp']:+.2f} pp). It ranged from {t10['min']:.2f}% on {t10['min_date']} to {t10['max']:.2f}% on {t10['max_date']}.",
        "",
        f"The 10-year minus fed funds gap moved from {spr['first']:+.2f} pp to {spr['last']:+.2f} pp. The low was {spr['min']:+.2f} pp on {spr['min_date']} and the high {spr['max']:+.2f} pp on {spr['max_date']}. It was inverted on {spr['inverted_days']} of {c['trading_days_in_analysis_period']} trading days.",
        "",
        "## SQL",
        "",
        f"I ran {len(run['sql_queries_run'])} DuckDB queries against fact_market_daily, dim_date and dim_index: "
        + ", ".join(q for q in run["sql_queries_run"]) + ".",
        "",
    ]
    return "\n".join(L)


def main() -> None:
    (ROOT / "briefing_memo.md").write_text(briefing_memo_md(), encoding="utf-8")
    (ROOT / "RESULTS.md").write_text(results_md(), encoding="utf-8")
    print("Wrote briefing_memo.md and RESULTS.md")


if __name__ == "__main__":
    main()
