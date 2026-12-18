"""Generate RESULTS.md and briefing_memo.md from the pipeline outputs (no hand-typed numbers)."""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output"
NAMES = {"SP500": "S&P 500", "DJIA": "Dow Jones", "NASDAQCOM": "Nasdaq Composite"}
ORDER = ["SP500", "DJIA", "NASDAQCOM"]
LABEL = ("Independent portfolio project recreating the type of market-briefing work I did as a remote data analyst "
         "at Sapien; uses public data, not Sapien client data.")


def pct(x, sign=False):
    return f"{x:+.2f}%" if sign else f"{x:.2f}%"


def md_table(df):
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
    return run, yearly, period, regimes


def results_md():
    run, yearly, period, regimes = load()
    c = run["cleaning"]; vix = run["vix"]; rates = run["rates"]; cuts = run["vol_regime_cuts"]
    end = c["common_end_date"]
    L = ["# RESULTS: Daily Market Briefing Dashboard", "", f"*{LABEL}*", "",
         f"All numbers below were computed by `python src/pipeline.py` from the raw FRED snapshot in `data/raw/`. "
         f"Analysis window: {c['analysis_start_date']} to {end} ({c['trading_days_in_analysis_period']} trading days).", "",
         "## Data cleaning", "",
         f"- Rows loaded from 2023-09-01 (warm-up for the 50-day windows) through the latest date: **{c['rows_in_window_including_warmup']}**",
         f"- Market-holiday rows dropped (all three indices missing): **{c['holiday_rows_dropped']}** "
         f"({sum(d >= '2024' for d in c['holiday_dates_dropped'])} of them fall in 2024-2026)",
         f"- Partial rows after the common end date dropped: **{c['partial_rows_after_common_end_dropped']}** "
         f"({', '.join(c['partial_dates_dropped'])}: only the Dow had a close that day)",
         f"- 10-year Treasury values carried forward on bond-market holidays: **{c['rate_values_forward_filled']['DGS10']}**; Fed funds: **{c['rate_values_forward_filled']['DFF']}**",
         f"- Missing values remaining after cleaning: **{sum(c['missing_after_fill'].values())}**",
         f"- Rows kept including warm-up: **{c['rows_after_cleaning_including_warmup']}**",
         "",
         "## Period summary (Jan 2, 2024 to " + end + ")", ""]
    t = period.set_index("index_id").loc[ORDER].reset_index()
    L.append(md_table(pd.DataFrame({
        "Index": t.index_id.map(NAMES),
        "End-2023 close": t.start_close_prev.map(lambda x: f"{x:,.2f}"),
        f"Close {end}": t.end_close.map(lambda x: f"{x:,.2f}"),
        "Total return": t.total_return_pct.map(lambda x: pct(x, True)),
        "Annualized volatility": t.annualized_vol_pct.map(pct),
        "Max drawdown": t.max_drawdown_pct.map(pct),
        "Max drawdown date": t.max_drawdown_date,
        "Unusual-move days": t.unusual_move_flags,
        "Latest trend": t.last_trend,
        "Latest drawdown": t.last_drawdown_pct.map(pct),
    })))
    L += ["", "## Calendar-year returns, volatility, drawdowns and unusual-move days", ""]
    y = yearly.copy(); y["o"] = y.index_id.map({k: i for i, k in enumerate(ORDER)})
    y = y.sort_values(["o", "year"])
    L.append(md_table(pd.DataFrame({
        "Index": y.index_id.map(NAMES), "Year": y.year, "Trading days": y.trading_days,
        "Return": y.year_return_pct.map(lambda x: pct(x, True)),
        "Annualized volatility": y.annualized_vol_pct.map(pct),
        "Deepest drawdown": y.max_drawdown_pct.map(pct),
        "Unusual-move days": y.unusual_move_flags, "Up flags": y.unusual_up_flags, "Down flags": y.unusual_down_flags,
        "Best day": y.apply(lambda r: f"{r.best_day_pct:+.2f}% ({r.best_day_date})", axis=1),
        "Worst day": y.apply(lambda r: f"{r.worst_day_pct:+.2f}% ({r.worst_day_date})", axis=1),
    })))
    L += ["", "2026 figures are year to date through " + end + ". Year returns are measured from the prior year-end close.", "",
          "## Volatility regimes (VIX terciles)", "",
          f"Cut points computed from the VIX over the analysis period: Low <= **{cuts['low_medium_cut']}**, "
          f"Medium, High > **{cuts['medium_high_cut']}**.", ""]
    r = regimes.copy(); r["o"] = r.index_id.map({k: i for i, k in enumerate(ORDER)})
    r["r"] = r.vol_regime.map({"Low (VIX calm)": 0, "Medium": 1, "High (VIX stressed)": 2})
    r = r.sort_values(["o", "r"])
    L.append(md_table(pd.DataFrame({
        "Index": r.index_id.map(NAMES), "Regime": r.vol_regime, "Trading days": r.trading_days,
        "Avg daily return": r.avg_daily_return_pct.map(lambda x: f"{x:+.3f}%"),
        "Avg absolute daily move": r.avg_abs_daily_return_pct.map(lambda x: f"{x:.3f}%"),
        "Annualized volatility": r.annualized_vol_pct.map(pct),
        "Unusual-move days": r.unusual_move_flags, "Share of days flagged": r.pct_days_unusual.map(pct),
    })))
    L += ["", "## VIX", "",
          f"- Average: **{vix['mean']:.2f}**; latest ({end}): **{vix['last']:.2f}**",
          f"- Low: **{vix['min']:.2f}** on {vix['min_date']}; high: **{vix['max']:.2f}** on {vix['max_date']}",
          "", "## Interest rates", ""]
    for key, name in (("ust10y", "10-year Treasury yield (DGS10)"), ("fed_funds", "Effective federal funds rate (DFF)")):
        x = rates[key]
        L.append(f"- {name}: **{x['first']:.2f}%** on {x['first_date']} to **{x['last']:.2f}%** on {x['last_date']} "
                 f"({x['change_pp']:+.2f} pp); low {x['min']:.2f}% on {x['min_date']}, high {x['max']:.2f}% on {x['max_date']}")
    L += ["", "## SQL results", ""]
    for q in sorted((OUT / "sql_results").glob("q*.csv")):
        L += [f"### {q.stem}", "", md_table(pd.read_csv(q, dtype=str, keep_default_na=False)), ""]
    L += ["## Power BI star schema", "",
          f"- `output/powerbi/dim_date.csv`: {run['powerbi_rows']['dim_date']} rows",
          f"- `output/powerbi/dim_index.csv`: {run['powerbi_rows']['dim_index']} rows",
          f"- `output/powerbi/fact_market_daily.csv`: {run['powerbi_rows']['fact_market_daily']} rows (one per trading day per index)", ""]
    (ROOT / "RESULTS.md").write_text("\n".join(L))


def memo_md():
    run, yearly, period, regimes = load()
    c = run["cleaning"]; vix = run["vix"]; rates = run["rates"]; cuts = run["vol_regime_cuts"]
    end = pd.Timestamp(c["common_end_date"])
    P = period.set_index("index_id")
    def yr(sid, y):
        return yearly[(yearly.index_id == sid) & (yearly.year == y)].year_return_pct.iloc[0]
    sp_reg = regimes[regimes.index_id == "SP500"].set_index("vol_regime")
    q4 = pd.read_csv(OUT / "sql_results" / "q4_vix_on_unusual_days.csv").set_index("day_type")
    total_flags = int(period.unusual_move_flags.sum())
    L = [f"# Daily Market Briefing: U.S. Equity Indices", "",
         f"**As of close {end:%A, %B %d, %Y}**  |  Prepared by Elliot Cassem", "",
         f"*{LABEL}*", "",
         "## Bottom line", "",
         f"All three indices closed below both their 20-day and 50-day moving averages, and the VIX ({vix['last']:.2f}) sits in the "
         f"high-volatility regime (above {cuts['medium_high_cut']}). Over the full period since the end of 2023 the S&P 500 is still up "
         f"{pct(P.loc['SP500','total_return_pct'], True)}, the Dow {pct(P.loc['DJIA','total_return_pct'], True)} and the Nasdaq Composite "
         f"{pct(P.loc['NASDAQCOM','total_return_pct'], True)}, but 2026 has been close to flat so far.", "",
         "## Where the market stands", ""]
    for sid in ORDER:
        p = P.loc[sid]
        L.append(f"- **{NAMES[sid]}**: closed at {p.last_close:,.2f}, {pct(p.last_drawdown_pct)} from its peak; 20-day average "
                 f"{p.last_ma20:,.2f}, 50-day average {p.last_ma50:,.2f} ({p.last_trend.split(' (')[0].lower()}). "
                 f"{end.year} year to date: {pct(yr(sid, end.year), True)}.")
    L += ["", "## Year by year", "",
          f"- 2024: S&P 500 {pct(yr('SP500', 2024), True)}, Dow {pct(yr('DJIA', 2024), True)}, Nasdaq {pct(yr('NASDAQCOM', 2024), True)}.",
          f"- 2025: S&P 500 {pct(yr('SP500', 2025), True)}, Dow {pct(yr('DJIA', 2025), True)}, Nasdaq {pct(yr('NASDAQCOM', 2025), True)}.",
          f"- {end.year} (through {end:%b %d}): S&P 500 {pct(yr('SP500', end.year), True)}, Dow {pct(yr('DJIA', end.year), True)}, Nasdaq {pct(yr('NASDAQCOM', end.year), True)}.", "",
          "## Risk: drawdowns and unusual moves", "",
          f"- The deepest selloff of the period hit all three indices on {P.loc['SP500','max_drawdown_date']}: the S&P 500 was "
          f"{pct(P.loc['SP500','max_drawdown_pct'])} below its peak, the Dow {pct(P.loc['DJIA','max_drawdown_pct'])} and the Nasdaq "
          f"{pct(P.loc['NASDAQCOM','max_drawdown_pct'])}. The VIX peaked at {vix['max']:.2f} the same day.",
          f"- An unusual-move day is one where the daily move is bigger than twice the index's typical daily swing over the prior 20 trading days. "
          f"Across the three indices there were {total_flags} such days "
          f"(S&P 500 {int(P.loc['SP500','unusual_move_flags'])}, Dow {int(P.loc['DJIA','unusual_move_flags'])}, Nasdaq {int(P.loc['NASDAQCOM','unusual_move_flags'])})."]
    fl = yearly.pivot(index="year", columns="index_id", values="unusual_move_flags")
    L.append("- S&P 500 unusual-move days by year: " + ", ".join(f"{y}: {int(fl.loc[y, 'SP500'])}" for y in fl.index) + ".")
    L.append(f"- On unusual S&P 500 days the VIX averaged {q4.loc['Unusual S&P 500 move','avg_vix']:.2f}, versus "
             f"{q4.loc['Normal day','avg_vix']:.2f} on normal days.")
    L += ["", "## Volatility regimes", "",
          f"Splitting trading days into thirds by VIX level, the S&P 500's annualized volatility was "
          f"{pct(sp_reg.loc['Low (VIX calm)','annualized_vol_pct'])} in the calm regime, {pct(sp_reg.loc['Medium','annualized_vol_pct'])} in the middle, and "
          f"{pct(sp_reg.loc['High (VIX stressed)','annualized_vol_pct'])} in the stressed regime. Its average daily return was "
          f"{sp_reg.loc['Low (VIX calm)','avg_daily_return_pct']:+.3f}% on calm days and {sp_reg.loc['High (VIX stressed)','avg_daily_return_pct']:+.3f}% on stressed days.", "",
          "## Rates backdrop", "",
          f"- Effective federal funds rate: {rates['fed_funds']['first']:.2f}% at the start of 2024 to {rates['fed_funds']['last']:.2f}% now ({rates['fed_funds']['change_pp']:+.2f} pp).",
          f"- 10-year Treasury yield: {rates['ust10y']['first']:.2f}% to {rates['ust10y']['last']:.2f}% ({rates['ust10y']['change_pp']:+.2f} pp), "
          f"with a high of {rates['ust10y']['max']:.2f}% on {rates['ust10y']['max_date']}.", "",
          "## What to watch", "",
          "- Whether the indices recover above their 20-day averages, which would be the first sign the current downtrend is fading.",
          f"- Whether the VIX falls back below {cuts['medium_high_cut']}, the line between the middle and high regimes.", "",
          "*Data: FRED series SP500, DJIA, NASDAQCOM, VIXCLS, DGS10, DFF. Every figure in this memo is computed by the project pipeline; see RESULTS.md. "
          "This briefing is for portfolio demonstration and is not investment advice.*", ""]
    (ROOT / "briefing_memo.md").write_text("\n".join(L))


if __name__ == "__main__":
    results_md(); memo_md(); print("wrote RESULTS.md and briefing_memo.md")
