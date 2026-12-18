"""Daily Market Briefing pipeline.

Independent portfolio project built on public FRED market data, Jan 2024 - Dec 2026.

Run:  python src/pipeline.py
      (reads data/raw/*.csv and downloads any missing FRED series automatically)
"""
from __future__ import annotations

import json
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
PBI = ROOT / "output" / "powerbi"
OUT = ROOT / "output"
CHARTS = ROOT / "charts"
DOCS = ROOT / "docs"

SERIES = {
    "SP500": "S&P 500",
    "DJIA": "Dow Jones Industrial Average",
    "NASDAQCOM": "Nasdaq Composite",
    "VIXCLS": "CBOE Volatility Index (VIX)",
    "DGS10": "10-Year Treasury Constant Maturity Rate",
    "DFF": "Effective Federal Funds Rate",
}
INDICES = ["SP500", "DJIA", "NASDAQCOM"]
MARKET = INDICES + ["VIXCLS"]          # equity trading calendar
RATES = ["DGS10", "DFF"]                # aligned to equity trading days
START = "2024-01-01"
WARMUP_START = "2023-09-01"             # gives full 50-day windows on Jan 2, 2024
FRED_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={}"
VOL_WINDOW = 20
FLAG_MULT = 2.0
TRADING_DAYS = 252


def fetch_raw(raw_dir: Path = RAW) -> None:
    """Download any missing raw FRED CSV files."""
    raw_dir.mkdir(parents=True, exist_ok=True)
    for sid in SERIES:
        path = raw_dir / f"{sid}.csv"
        if not path.exists():
            urllib.request.urlretrieve(FRED_URL.format(sid), path)


def load_raw(raw_dir: Path = RAW) -> pd.DataFrame:
    """Load the six FRED CSVs into one date-indexed wide DataFrame."""
    cols = {}
    for sid in SERIES:
        df = pd.read_csv(raw_dir / f"{sid}.csv")
        df.columns = ["date", sid]
        df["date"] = pd.to_datetime(df["date"])
        cols[sid] = pd.to_numeric(df.set_index("date")[sid], errors="coerce")
    # Build the calendar from equities and VIX first so daily Fed Funds weekend rows do not leak in.
    wide = pd.DataFrame({k: cols[k] for k in MARKET}).sort_index()
    for k in RATES:
        wide[k] = cols[k].reindex(wide.index)
    return wide


def clean(wide: pd.DataFrame, start: str = START, warmup_start: str = WARMUP_START):
    """Drop market holidays, trim trailing partial rows, and carry forward bond-holiday rates."""
    w = wide.loc[wide.index >= warmup_start].copy()
    log = {"rows_in_window_including_warmup": int(len(w))}

    holiday = w[INDICES].isna().all(axis=1)
    log["holiday_rows_dropped"] = int(holiday.sum())
    log["holiday_dates_dropped"] = [d.strftime("%Y-%m-%d") for d in w.index[holiday]]
    w = w[~holiday]

    complete = w.dropna()
    common_end = complete.index.max()
    partial = w.index > common_end
    log["partial_rows_after_common_end_dropped"] = int(partial.sum())
    log["partial_dates_dropped"] = [d.strftime("%Y-%m-%d") for d in w.index[partial]]
    w = w[~partial]
    log["common_end_date"] = common_end.strftime("%Y-%m-%d")

    log["missing_market_values_after_cleaning"] = {c: int(w[c].isna().sum()) for c in MARKET}
    # Bond-market holidays (Columbus Day, Veterans Day) leave DGS10 empty on open equity days.
    log["rate_values_forward_filled"] = {c: int(w[c].isna().sum()) for c in RATES}
    w[RATES] = w[RATES].ffill()
    log["missing_after_fill"] = {c: int(w[c].isna().sum()) for c in w.columns}

    log["rows_after_cleaning_including_warmup"] = int(len(w))
    log["trading_days_in_analysis_period"] = int((w.index >= start).sum())
    log["analysis_start_date"] = w.index[w.index >= start].min().strftime("%Y-%m-%d")
    return w, log


def compute_metrics(clean_wide: pd.DataFrame, start: str = START) -> pd.DataFrame:
    """Compute daily returns, moving averages, drawdowns, volatility flags, and rate spreads."""
    frames = []
    spread = clean_wide["DGS10"] - clean_wide["DFF"]
    curve_state = np.where(spread < 0, "Inverted (10Y < Fed Funds)", "Normal (10Y >= Fed Funds)")

    for sid in INDICES:
        close = clean_wide[sid]
        ret = close.pct_change()
        ma20 = close.rolling(20).mean()
        ma50 = close.rolling(50).mean()
        vol20 = ret.rolling(VOL_WINDOW).std()
        # Shift by 1 day so today's return is judged strictly against prior volatility (no look-ahead).
        threshold = FLAG_MULT * vol20.shift(1)
        peak = close.cummax()
        dd = close / peak - 1
        f = pd.DataFrame({
            "date": close.index,
            "index_id": sid,
            "close": close.values,
            "daily_return": ret.values,
            "ma20": ma20.values,
            "ma50": ma50.values,
            "vol20": vol20.values,
            "vol20_annualized": (vol20 * np.sqrt(TRADING_DAYS)).values,
            "flag_threshold": threshold.values,
            "running_peak": peak.values,
            "drawdown": dd.values,
            "vix_close": clean_wide["VIXCLS"].values,
            "ust10y": clean_wide["DGS10"].values,
            "fed_funds": clean_wide["DFF"].values,
            "rate_spread": spread.values,
            "curve_state": curve_state,
        })
        f["unusual_move"] = (f["daily_return"].abs() > f["flag_threshold"]).astype(int)
        f["trend"] = np.where(f["ma20"] > f["ma50"], "Uptrend (MA20 > MA50)", "Downtrend (MA20 < MA50)")
        frames.append(f)

    long = pd.concat(frames, ignore_index=True)
    long = long[long["date"] >= start].reset_index(drop=True)
    long["date_key"] = long["date"].dt.strftime("%Y%m%d").astype(int)
    long["year"] = long["date"].dt.year
    return long


def add_vol_regimes(long: pd.DataFrame):
    """Split trading days into VIX terciles using the 33rd and 67th percentiles."""
    vix = long.drop_duplicates("date").set_index("date")["vix_close"]
    lo, hi = float(vix.quantile(1 / 3)), float(vix.quantile(2 / 3))
    labels = ["Low (VIX calm)", "Medium", "High (VIX stressed)"]
    regime = pd.cut(vix, [-np.inf, lo, hi, np.inf], labels=labels).astype(str)
    long = long.copy()
    long["vol_regime"] = long["date"].map(regime)
    cuts = {"low_medium_cut": round(lo, 2), "medium_high_cut": round(hi, 2), "labels": labels}
    return long, cuts


def regime_summary(long: pd.DataFrame) -> pd.DataFrame:
    """Summarize return, volatility, and flag frequency inside each VIX regime."""
    rows = []
    for (sid, reg), g in long.groupby(["index_id", "vol_regime"]):
        rows.append({
            "index_id": sid,
            "vol_regime": reg,
            "trading_days": int(len(g)),
            "avg_daily_return_pct": round(g.daily_return.mean() * 100, 3),
            "avg_abs_daily_return_pct": round(g.daily_return.abs().mean() * 100, 3),
            "annualized_vol_pct": round(g.daily_return.std() * np.sqrt(TRADING_DAYS) * 100, 2),
            "unusual_move_flags": int(g.unusual_move.sum()),
            "pct_days_unusual": round(100 * g.unusual_move.mean(), 2),
            "avg_vix": round(g.vix_close.mean(), 2),
        })
    out = pd.DataFrame(rows)
    order = {"Low (VIX calm)": 0, "Medium": 1, "High (VIX stressed)": 2}
    return out.sort_values(
        ["index_id", "vol_regime"],
        key=lambda c: c.map(order) if c.name == "vol_regime" else c,
    ).reset_index(drop=True)


def rates_summary(cleaned: pd.DataFrame, start: str = START) -> dict:
    """Summarize start/end levels, extremes, and yield-curve spread for rates."""
    w = cleaned.loc[cleaned.index >= start].copy()
    out = {}
    for col, name in (("DGS10", "ust10y"), ("DFF", "fed_funds")):
        s = w[col]
        changes = s[s.diff().fillna(0) != 0]
        out[name] = {
            "first_date": s.index[0].strftime("%Y-%m-%d"),
            "first": float(s.iloc[0]),
            "last_date": s.index[-1].strftime("%Y-%m-%d"),
            "last": float(s.iloc[-1]),
            "change_pp": round(float(s.iloc[-1] - s.iloc[0]), 2),
            "min": float(s.min()),
            "min_date": s.idxmin().strftime("%Y-%m-%d"),
            "max": float(s.max()),
            "max_date": s.idxmax().strftime("%Y-%m-%d"),
            "distinct_level_changes": int(len(changes)) - (1 if len(changes) and changes.index[0] == s.index[0] else 0),
        }
    spread = w["DGS10"] - w["DFF"]
    out["spread_10y_minus_dff"] = {
        "first": round(float(spread.iloc[0]), 2),
        "last": round(float(spread.iloc[-1]), 2),
        "min": round(float(spread.min()), 2),
        "min_date": spread.idxmin().strftime("%Y-%m-%d"),
        "max": round(float(spread.max()), 2),
        "max_date": spread.idxmax().strftime("%Y-%m-%d"),
        "inverted_days": int((spread < 0).sum()),
        "normal_days": int((spread >= 0).sum()),
    }
    yearly = {}
    for yr, g in w.groupby(w.index.year):
        yearly[int(yr)] = {
            "ust10y_end": float(g.DGS10.iloc[-1]),
            "fed_funds_end": float(g.DFF.iloc[-1]),
            "ust10y_avg": round(float(g.DGS10.mean()), 2),
            "fed_funds_avg": round(float(g.DFF.mean()), 2),
        }
    out["by_year_end"] = yearly
    return out


def monthly_returns(long: pd.DataFrame) -> pd.DataFrame:
    """Compute calendar-month returns and unusual-move counts for all three indices."""
    rows = []
    tmp = long.copy()
    tmp["year_month"] = tmp["date"].dt.strftime("%Y-%m")
    tmp["month"] = tmp["date"].dt.month
    for (sid, ym), g in tmp.groupby(["index_id", "year_month"]):
        g = g.sort_values("date")
        base = g["close"].iloc[0] / (1.0 + g["daily_return"].iloc[0])
        rows.append({
            "index_id": sid,
            "year": int(g["year"].iloc[0]),
            "month": int(g["month"].iloc[0]),
            "year_month": ym,
            "trading_days": int(len(g)),
            "month_return_pct": round((g["close"].iloc[-1] / base - 1.0) * 100.0, 2),
            "unusual_move_flags": int(g["unusual_move"].sum()),
        })
    return pd.DataFrame(rows).sort_values(["index_id", "year_month"]).reset_index(drop=True)


def correlation_tables(cleaned: pd.DataFrame, start: str = START):
    """Compute full-window cross-asset correlations and 60-day rolling correlations."""
    w = cleaned.loc[cleaned.index >= start]
    changes = pd.DataFrame({
        "SP500": w["SP500"].pct_change(),
        "DJIA": w["DJIA"].pct_change(),
        "NASDAQCOM": w["NASDAQCOM"].pct_change(),
        "VIX_chg": w["VIXCLS"].diff(),
        "UST10Y_chg": w["DGS10"].diff(),
    }).dropna()
    corr = changes.corr().round(4)

    full_chg = pd.DataFrame({
        "SP500": cleaned["SP500"].pct_change(),
        "VIX_chg": cleaned["VIXCLS"].diff(),
        "UST10Y_chg": cleaned["DGS10"].diff(),
    })
    roll = pd.DataFrame({
        "date": full_chg.index,
        "sp500_vix_corr60": full_chg["SP500"].rolling(60).corr(full_chg["VIX_chg"]).values,
        "sp500_ust10y_corr60": full_chg["SP500"].rolling(60).corr(full_chg["UST10Y_chg"]).values,
    })
    roll = roll[roll["date"] >= start].reset_index(drop=True)
    return corr, roll


def regime_periods(cleaned: pd.DataFrame, long: pd.DataFrame) -> pd.DataFrame:
    """Summarize the four major market phases across 2024-2026."""
    end_str = long["date"].max().strftime("%Y-%m-%d")
    windows = [
        ("Rate-Cut Rally & Curve Normalization", "2024-01-02", "2025-02-19"),
        ("Spring 2025 Selloff (Peak to Trough)", "2025-02-20", "2025-04-08"),
        ("Recovery & Expansion to Cycle Highs", "2025-04-09", "2026-10-06"),
        ("Q4 2026 Pullback & Higher-Rates Reset", "2026-10-07", end_str),
    ]
    rows = []
    for label, s_dt, e_dt in windows:
        sub = long[(long["date"] >= s_dt) & (long["date"] <= e_dt)]
        sp = sub[sub["index_id"] == "SP500"].sort_values("date")
        row = {
            "regime": label,
            "start_date": sp["date"].min().strftime("%Y-%m-%d"),
            "end_date": sp["date"].max().strftime("%Y-%m-%d"),
            "trading_days": int(len(sp)),
            "avg_vix": round(float(sp["vix_close"].mean()), 2),
            "max_vix": round(float(sp["vix_close"].max()), 2),
            "sp500_unusual_flags": int(sp["unusual_move"].sum()),
            "ust10y_start": round(float(sp["ust10y"].iloc[0]), 2),
            "ust10y_end": round(float(sp["ust10y"].iloc[-1]), 2),
            "dff_start": round(float(sp["fed_funds"].iloc[0]), 2),
            "dff_end": round(float(sp["fed_funds"].iloc[-1]), 2),
        }
        for sid, key in (("SP500", "sp500_return_pct"), ("DJIA", "djia_return_pct"), ("NASDAQCOM", "nasdaq_return_pct")):
            g = sub[sub["index_id"] == sid].sort_values("date")
            base = g["close"].iloc[0] / (1.0 + g["daily_return"].iloc[0])
            row[key] = round(float((g["close"].iloc[-1] / base - 1.0) * 100.0), 2)
        rows.append(row)
    return pd.DataFrame(rows)


def data_quality_checks(cleaned: pd.DataFrame, long: pd.DataFrame, yearly: pd.DataFrame, period: pd.DataFrame) -> dict:
    """Run automated data-quality assertions and return an auditable check report."""
    checks = []
    checks.append(("no_missing_values_after_fill", bool(cleaned.notna().all().all())))
    checks.append(("monotonic_unique_dates", bool(cleaned.index.is_monotonic_increasing and cleaned.index.is_unique)))
    checks.append(("positive_prices_and_vix", bool((cleaned[MARKET] > 0).all().all())))
    checks.append(("weekday_trading_calendar_only", bool((cleaned.index.day_of_week < 5).all())))
    checks.append(("exact_index_date_cardinality", bool(len(long) == long["date"].nunique() * len(INDICES))))
    checks.append(("drawdowns_non_positive", bool((long["drawdown"] <= 1e-12).all())))
    checks.append(("rates_within_plausible_bounds", bool(((cleaned[RATES] >= 0) & (cleaned[RATES] <= 20)).all().all())))

    chain_ok = True
    for sid in INDICES:
        chained = float((1 + yearly[yearly["index_id"] == sid]["year_return_pct"] / 100.0).prod() - 1.0)
        total = float(period[period["index_id"] == sid]["total_return_pct"].iloc[0] / 100.0)
        if abs(chained - total) > 2e-4:
            chain_ok = False
    checks.append(("annual_returns_chain_to_total", chain_ok))

    passed = sum(1 for _, ok in checks if ok)
    return {
        "total_checks": len(checks),
        "passed_checks": passed,
        "all_passed": passed == len(checks),
        "details": {name: ok for name, ok in checks},
    }


def build_dimensions(long: pd.DataFrame):
    """Build Power BI star-schema dimension tables."""
    dates = pd.DatetimeIndex(sorted(long["date"].unique()))
    dim_date = pd.DataFrame({
        "date_key": dates.strftime("%Y%m%d").astype(int),
        "date": dates.strftime("%Y-%m-%d"),
        "year": dates.year,
        "quarter": "Q" + dates.quarter.astype(str),
        "month": dates.month,
        "month_name": dates.strftime("%b"),
        "year_month": dates.strftime("%Y-%m"),
        "day_of_week": dates.day_name(),
        "is_month_end_trading_day": pd.Series(dates).dt.to_period("M").ne(pd.Series(dates).shift(-1).dt.to_period("M")).values,
    })
    dim_index = pd.DataFrame({
        "index_id": INDICES,
        "index_name": [SERIES[i] for i in INDICES],
        "fred_series": INDICES,
        "fred_url": [f"https://fred.stlouisfed.org/series/{i}" for i in INDICES],
    })
    return dim_date, dim_index


def yearly_summary(long: pd.DataFrame) -> pd.DataFrame:
    """Calendar-year return, volatility, drawdown, and unusual-move summary."""
    rows = []
    for (sid, yr), g in long.groupby(["index_id", "year"]):
        g = g.sort_values("date")
        prev = long[(long.index_id == sid) & (long.date < g.date.min())].sort_values("date")
        base = prev.close.iloc[-1] if len(prev) else g.close.iloc[0] / (1 + g.daily_return.iloc[0])
        rows.append({
            "index_id": sid,
            "year": int(yr),
            "trading_days": int(len(g)),
            "first_date": g.date.min().strftime("%Y-%m-%d"),
            "last_date": g.date.max().strftime("%Y-%m-%d"),
            "year_return_pct": round((g.close.iloc[-1] / base - 1) * 100, 2),
            "annualized_vol_pct": round(g.daily_return.std() * np.sqrt(TRADING_DAYS) * 100, 2),
            "max_drawdown_pct": round(g.drawdown.min() * 100, 2),
            "unusual_move_flags": int(g.unusual_move.sum()),
            "unusual_up_flags": int(((g.unusual_move == 1) & (g.daily_return > 0)).sum()),
            "unusual_down_flags": int(((g.unusual_move == 1) & (g.daily_return < 0)).sum()),
            "best_day_pct": round(g.daily_return.max() * 100, 2),
            "best_day_date": g.loc[g.daily_return.idxmax(), "date"].strftime("%Y-%m-%d"),
            "worst_day_pct": round(g.daily_return.min() * 100, 2),
            "worst_day_date": g.loc[g.daily_return.idxmin(), "date"].strftime("%Y-%m-%d"),
        })
    return pd.DataFrame(rows)


def period_summary(long: pd.DataFrame) -> pd.DataFrame:
    """Full-window performance and risk summary for each index."""
    rows = []
    for sid, g in long.groupby("index_id"):
        g = g.sort_values("date")
        base = g.close.iloc[0] / (1 + g.daily_return.iloc[0])
        trough_i = g.drawdown.idxmin()
        rows.append({
            "index_id": sid,
            "index_name": SERIES[sid],
            "trading_days": int(len(g)),
            "start_close_prev": round(base, 2),
            "end_close": round(g.close.iloc[-1], 2),
            "total_return_pct": round((g.close.iloc[-1] / base - 1) * 100, 2),
            "annualized_vol_pct": round(g.daily_return.std() * np.sqrt(TRADING_DAYS) * 100, 2),
            "max_drawdown_pct": round(g.drawdown.min() * 100, 2),
            "max_drawdown_date": g.loc[trough_i, "date"].strftime("%Y-%m-%d"),
            "unusual_move_flags": int(g.unusual_move.sum()),
            "last_close": round(g.close.iloc[-1], 2),
            "last_ma20": round(g.ma20.iloc[-1], 2),
            "last_ma50": round(g.ma50.iloc[-1], 2),
            "last_trend": g.trend.iloc[-1],
            "last_drawdown_pct": round(g.drawdown.iloc[-1] * 100, 2),
        })
    return pd.DataFrame(rows)


def run_sql(long: pd.DataFrame, dim_date: pd.DataFrame, dim_index: pd.DataFrame):
    """Run all DuckDB SQL queries in sql/ against the star schema."""
    import duckdb
    con = duckdb.connect()
    con.register("fact_market_daily", long.copy())
    con.register("dim_date", dim_date)
    con.register("dim_index", dim_index)
    results = {}
    for qfile in sorted((ROOT / "sql").glob("q*.sql")):
        results[qfile.stem] = con.execute(qfile.read_text()).df()
    con.close()
    return results


def main() -> None:
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import charts
    import build_web

    fetch_raw()
    wide = load_raw()
    cleaned, log = clean(wide)
    long = compute_metrics(cleaned)
    long, cuts = add_vol_regimes(long)
    dim_date, dim_index = build_dimensions(long)
    yearly = yearly_summary(long)
    period = period_summary(long)
    regimes = regime_summary(long)
    rates = rates_summary(cleaned)
    monthly = monthly_returns(long)
    corr, rolling_corr = correlation_tables(cleaned)
    reg_periods = regime_periods(cleaned, long)
    dq = data_quality_checks(cleaned, long, yearly, period)

    PROCESSED.mkdir(parents=True, exist_ok=True)
    PBI.mkdir(parents=True, exist_ok=True)
    (OUT / "sql_results").mkdir(parents=True, exist_ok=True)

    cleaned.to_csv(PROCESSED / "clean_wide.csv", index_label="date")
    long.to_csv(PROCESSED / "metrics_long.csv", index=False)
    dim_date.to_csv(PBI / "dim_date.csv", index=False)
    dim_index.to_csv(PBI / "dim_index.csv", index=False)
    fact_cols = [
        "date_key", "index_id", "close", "daily_return", "ma20", "ma50", "vol20",
        "vol20_annualized", "flag_threshold", "running_peak", "drawdown",
        "vix_close", "ust10y", "fed_funds", "rate_spread", "curve_state",
        "vol_regime", "unusual_move", "trend",
    ]
    long[fact_cols].to_csv(PBI / "fact_market_daily.csv", index=False)

    yearly.to_csv(OUT / "yearly_summary.csv", index=False)
    period.to_csv(OUT / "period_summary.csv", index=False)
    regimes.to_csv(OUT / "volatility_regimes.csv", index=False)
    monthly.to_csv(OUT / "monthly_returns.csv", index=False)
    corr.to_csv(OUT / "correlation_matrix.csv")
    rolling_corr.to_csv(OUT / "rolling_correlations.csv", index=False)
    reg_periods.to_csv(OUT / "regime_periods.csv", index=False)
    (OUT / "data_quality.json").write_text(json.dumps(dq, indent=2))

    sql_res = run_sql(long, dim_date, dim_index)
    for name, df in sql_res.items():
        df.to_csv(OUT / "sql_results" / f"{name}.csv", index=False)

    sp = long[long["index_id"] == "SP500"]
    vix = sp["vix_close"]
    summary = {
        "cleaning": log,
        "vol_regime_cuts": cuts,
        "rates": rates,
        "data_quality": dq,
        "vix": {
            "mean": round(float(vix.mean()), 2),
            "min": round(float(vix.min()), 2),
            "min_date": sp.loc[vix.idxmin(), "date"].strftime("%Y-%m-%d"),
            "max": round(float(vix.max()), 2),
            "max_date": sp.loc[vix.idxmax(), "date"].strftime("%Y-%m-%d"),
            "latest": round(float(vix.iloc[-1]), 2),
            "latest_regime": sp["vol_regime"].iloc[-1],
        },
        "sql_queries_run": list(sql_res.keys()),
    }
    (OUT / "run_summary.json").write_text(json.dumps(summary, indent=2))

    saved_charts = charts.make_standalone_charts(long, yearly, monthly, corr, rolling_corr, cleaned, cuts, CHARTS, START)
    hero = charts.make_hero_dashboard(long, yearly, period, regimes, cuts, rates, cleaned, log, CHARTS, START)
    html_path = build_web.build_dashboard_html(long, cleaned, monthly, reg_periods, corr, cuts, dq, DOCS / "index.html", START)

    print(f"Done. {log['trading_days_in_analysis_period']} trading days ({log['analysis_start_date']} -> {log['common_end_date']}).")
    print(f"Data quality: {dq['passed_checks']}/{dq['total_checks']} passed.")
    print(f"Charts: {[hero] + saved_charts}")
    print(f"Interactive dashboard: {html_path.relative_to(ROOT)}")
    print(f"SQL queries run: {len(sql_res)}")


if __name__ == "__main__":
    main()
