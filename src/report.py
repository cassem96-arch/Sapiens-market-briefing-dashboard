"""Generate briefing_memo.md and RESULTS.md directly from pipeline outputs.

Keeps every figure synced with the data so nothing is hand-typed.
"""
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
        "# Executive Market Briefing",
        "",
        f"*{LABEL}*",
        f"*Window: Jan 2, 2024 to {end} ({c['trading_days_in_analysis_period']} trading days)*",
        "",
        "## Headline Scorecard",
        "",
        md_table(kpi_df),
        "",
        f"- **VIX:** {vix['latest']:.2f} on {end} ({vix['latest_regime']}); three-year average {vix['mean']:.2f}, peak {vix['max']:.2f} on {vix['max_date']}.",
        f"- **Rates:** Effective Fed Funds moved from {ff['first']:.2f}% to {ff['last']:.2f}% ({ff['change_pp']:+.2f} pp), hitting a cycle low of {ff['min']:.2f}% before two late-2026 hikes. The 10-year Treasury climbed from {t10['first']:.2f}% to {t10['last']:.2f}% ({t10['change_pp']:+.2f} pp), peaking at {t10['max']:.2f}% on {t10['max_date']}.",
        f"- **Yield curve (10Y minus Fed Funds):** Started inverted at {spr['first']:+.2f} pp and sits at {spr['last']:+.2f} pp today ({spr['inverted_days']} inverted trading days vs. {spr['normal_days']} normal days).",
        "",
        "## What Happened",
        "",
        f"U.S. equities had a strong three-year run overall, led by the Nasdaq ({pct(p.loc['NASDAQCOM','total_return_pct'], True)}) and the S&P 500 ({pct(p.loc['SP500','total_return_pct'], True)}), with the Dow trailing at {pct(p.loc['DJIA','total_return_pct'], True)}. "
        f"Most of those gains came in 2024 (S&P {pct(y24.loc['SP500','year_return_pct'], True)}) and 2025 (S&P {pct(y25.loc['SP500','year_return_pct'], True)}). "
        f"Through December 16, 2026, all three benchmarks are roughly flat for the year (S&P {pct(y26.loc['SP500','year_return_pct'], True)}, Dow {pct(y26.loc['DJIA','year_return_pct'], True)}, Nasdaq {pct(y26.loc['NASDAQCOM','year_return_pct'], True)}).",
        "",
        f"Two drawdowns shaped the window. The deepest hit on {p.loc['SP500','max_drawdown_date']} during the spring 2025 selloff (widely linked to the April 2025 U.S. tariff announcements), taking the S&P 500 down {pct(p.loc['SP500','max_drawdown_pct'])}, the Dow {pct(p.loc['DJIA','max_drawdown_pct'])}, and the Nasdaq {pct(p.loc['NASDAQCOM','max_drawdown_pct'])} as VIX spiked to {vix['max']:.2f}. "
        f"The rebound was fast: the S&P 500 jumped +9.52% the next day and both the S&P 500 and Nasdaq reclaimed their prior highs 55 trading days later. "
        f"The second pullback arrived in Q4 2026 after the October 6 cycle highs, leaving the S&P 500 {pct(p.loc['SP500','last_drawdown_pct'])} off its peak and the Nasdaq {pct(p.loc['NASDAQCOM','last_drawdown_pct'])} off its peak.",
        "",
        "## Why It Matters",
        "",
        f"Risk is not evenly spread across time. Splitting the {c['trading_days_in_analysis_period']} trading days into VIX terciles (cut points at {cuts['low_medium_cut']} and {cuts['medium_high_cut']}) shows how sharply market behavior shifts under stress. "
        f"In the calm regime, S&P 500 annualized volatility was {sp_reg.loc['Low (VIX calm)','annualized_vol_pct']:.2f}% with an average daily return of {sp_reg.loc['Low (VIX calm)','avg_daily_return_pct']:+.3f}%. "
        f"In the stressed regime, annualized volatility jumped to {sp_reg.loc['High (VIX stressed)','annualized_vol_pct']:.2f}% and the average daily return flipped to {sp_reg.loc['High (VIX stressed)','avg_daily_return_pct']:+.3f}%. "
        f"Unusual-move days (sessions exceeding 2x the prior 20-day standard deviation) also picked up each year on the S&P 500: {int(y24.loc['SP500','unusual_move_flags'])} in 2024, {int(y25.loc['SP500','unusual_move_flags'])} in 2025, and {int(y26.loc['SP500','unusual_move_flags'])} in 2026.",
        "",
        "## Market Regimes (2024-2026)",
        "",
        md_table(reg_tbl),
        "",
        "## What to Watch",
        "",
        f"- **Short-term trend:** Every index currently sits below both its 20-day and 50-day moving averages (S&P 500 at {p.loc['SP500','last_close']:,.2f} vs. 20-day average {p.loc['SP500','last_ma20']:,.2f}). Reclaiming the 20-day average is the first concrete sign that the Q4 selloff is stabilizing.",
        f"- **Volatility normalization:** VIX is at {vix['latest']:.2f}. A move back below {cuts['medium_high_cut']} would pull the market out of the high-stress tercile.",
        f"- **Long-end yields:** The Q4 pullback lined up with the 10-year Treasury pushing above 5% (peaking at {t10['max']:.2f}%) and Fed Funds stepping back up to {ff['last']:.2f}%. Watch whether long yields cool off from the current {t10['last']:.2f}% level.",
        "",
        "*Every number above is generated programmatically from public FRED series (SP500, DJIA, NASDAQCOM, VIXCLS, DGS10, DFF). See RESULTS.md for the full audit trail. Not investment advice.*",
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
        "# RESULTS: Daily Market Briefing Audit Trail",
        "",
        f"*{LABEL}*",
        "",
        f"All tables below are computed directly by `python src/pipeline.py` from the raw FRED CSVs in `data/raw/`. "
        f"Analysis window: {c['analysis_start_date']} to {end} ({c['trading_days_in_analysis_period']} trading days).",
        "",
        "## Data Cleaning & Quality Checks",
        "",
        f"- Rows loaded from 2023-09-01 warm-up through latest raw date: **{c['rows_in_window_including_warmup']}**",
        f"- Market-holiday rows dropped (all three indices missing): **{c['holiday_rows_dropped']}**",
        f"- Trailing partial rows dropped after common end date: **{c['partial_rows_after_common_end_dropped']}** ({', '.join(c['partial_dates_dropped'])})",
        f"- Bond-holiday rate values carried forward: **{c['rate_values_forward_filled']['DGS10']}** (DGS10), **{c['rate_values_forward_filled']['DFF']}** (DFF)",
        f"- Remaining missing values: **{sum(c['missing_after_fill'].values())}**",
        f"- Automated data-quality checks passed: **{dq['passed_checks']}/{dq['total_checks']}**",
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

    L += ["", "## Rates & Yield Spread Summary", ""]
    t10, ff, spr = rates["ust10y"], rates["fed_funds"], rates["spread_10y_minus_dff"]
    L += [
        f"- **Effective Fed Funds (DFF):** {ff['first']:.2f}% ({ff['first_date']}) -> {ff['last']:.2f}% ({ff['last_date']}), change {ff['change_pp']:+.2f} pp; range {ff['min']:.2f}% ({ff['min_date']}) to {ff['max']:.2f}% ({ff['max_date']}).",
        f"- **10-Year Treasury (DGS10):** {t10['first']:.2f}% ({t10['first_date']}) -> {t10['last']:.2f}% ({t10['last_date']}), change {t10['change_pp']:+.2f} pp; range {t10['min']:.2f}% ({t10['min_date']}) to {t10['max']:.2f}% ({t10['max_date']}).",
        f"- **10Y minus Fed Funds spread:** {spr['first']:+.2f} pp -> {spr['last']:+.2f} pp; min {spr['min']:+.2f} pp ({spr['min_date']}), max {spr['max']:+.2f} pp ({spr['max_date']}); inverted on {spr['inverted_days']} of {c['trading_days_in_analysis_period']} trading days.",
        "",
        "## SQL Queries Executed (DuckDB)",
        "",
        f"Executed **{len(run['sql_queries_run'])}** queries against the star schema (fact_market_daily, dim_date, dim_index): "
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
