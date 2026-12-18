"""Daily Market Briefing pipeline.

Portfolio reconstruction of the type of daily index analysis and client briefings
Elliot Cassem did at Sapien, built on public FRED data; not Sapien's proprietary data.

Run:  python src/pipeline.py            (uses data/raw/*.csv, downloads if missing)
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

SERIES = {
    "SP500": "S&P 500",
    "DJIA": "Dow Jones Industrial Average",
    "NASDAQCOM": "Nasdaq Composite",
    "VIXCLS": "CBOE Volatility Index (VIX)",
    "DGS10": "10-Year Treasury Constant Maturity Rate",
    "DFF": "Effective Federal Funds Rate",
}
INDICES = ["SP500", "DJIA", "NASDAQCOM"]
MARKET = INDICES + ["VIXCLS"]          # series that define the equity trading calendar
RATES = ["DGS10", "DFF"]                # aligned onto the trading calendar afterwards
START = "2024-01-01"
WARMUP_START = "2023-09-01"  # lets 50-day windows be full on the first 2024 trading day
FRED_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={}"
VOL_WINDOW = 20
FLAG_MULT = 2.0
TRADING_DAYS = 252


def fetch_raw(raw_dir: Path = RAW) -> None:
    raw_dir.mkdir(parents=True, exist_ok=True)
    for sid in SERIES:
        path = raw_dir / f"{sid}.csv"
        if not path.exists():
            urllib.request.urlretrieve(FRED_URL.format(sid), path)


def load_raw(raw_dir: Path = RAW) -> pd.DataFrame:
    """Return a wide frame indexed by date with one column per series (NaN where FRED has '.')."""
    cols = {}
    for sid in SERIES:
        df = pd.read_csv(raw_dir / f"{sid}.csv")
        df.columns = ["date", sid]
        df["date"] = pd.to_datetime(df["date"])
        cols[sid] = pd.to_numeric(df.set_index("date")[sid], errors="coerce")
    # Outer join on the equity/VIX calendar only, so DFF weekend rows do not add dates.
    wide = pd.DataFrame({k: cols[k] for k in MARKET}).sort_index()
    for k in RATES:
        wide[k] = cols[k].reindex(wide.index)
    return wide


def clean(wide: pd.DataFrame, start: str = START, warmup_start: str = WARMUP_START):
    """Drop non-trading rows and align the series on a common date range.

    Rules:
    * keep rows from `warmup_start` onward;
    * a row is a market holiday / closure when all three indices are missing -> dropped;
    * the common end date is the last date on which all four series have a value
      (DJIA is published a day ahead of the others), so later partial rows are dropped.
    """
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
    # Bond-market holidays (e.g. Columbus Day, Veterans Day) leave DGS10 blank on equity
    # trading days. Carry the last published rate forward and record how many were filled.
    log["rate_values_forward_filled"] = {c: int(w[c].isna().sum()) for c in RATES}
    w[RATES] = w[RATES].ffill()
    log["missing_after_fill"] = {c: int(w[c].isna().sum()) for c in w.columns}

    log["rows_after_cleaning_including_warmup"] = int(len(w))
    log["trading_days_in_analysis_period"] = int((w.index >= start).sum())
    log["analysis_start_date"] = w.index[w.index >= start].min().strftime("%Y-%m-%d")
    return w, log


def compute_metrics(clean_wide: pd.DataFrame, start: str = START) -> pd.DataFrame:
    """Long-format metrics, one row per (date, index), for the analysis period."""
    frames = []
    for sid in INDICES:
        close = clean_wide[sid]
        ret = close.pct_change()
        ma20 = close.rolling(20).mean()
        ma50 = close.rolling(50).mean()
        vol20 = ret.rolling(VOL_WINDOW).std()
        # threshold uses the volatility of the 20 trading days BEFORE today (no look-ahead)
        threshold = FLAG_MULT * vol20.shift(1)
        peak = close.cummax()  # running peak since the warm-up start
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
    """Classify each trading day into a volatility regime using VIX terciles.

    Cut points are the 33rd and 67th percentiles of the VIX close over the analysis
    period, so they are computed from the data rather than chosen by hand.
    """
    vix = long.drop_duplicates("date").set_index("date")["vix_close"]
    lo, hi = float(vix.quantile(1 / 3)), float(vix.quantile(2 / 3))
    labels = ["Low (VIX calm)", "Medium", "High (VIX stressed)"]
    regime = pd.cut(vix, [-np.inf, lo, hi, np.inf], labels=labels).astype(str)
    long = long.copy()
    long["vol_regime"] = long["date"].map(regime)
    cuts = {"low_medium_cut": round(lo, 2), "medium_high_cut": round(hi, 2), "labels": labels}
    return long, cuts


def regime_summary(long: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for (sid, reg), g in long.groupby(["index_id", "vol_regime"]):
        rows.append({
            "index_id": sid, "vol_regime": reg, "trading_days": int(len(g)),
            "avg_daily_return_pct": round(g.daily_return.mean() * 100, 3),
            "avg_abs_daily_return_pct": round(g.daily_return.abs().mean() * 100, 3),
            "annualized_vol_pct": round(g.daily_return.std() * np.sqrt(TRADING_DAYS) * 100, 2),
            "unusual_move_flags": int(g.unusual_move.sum()),
            "pct_days_unusual": round(100 * g.unusual_move.mean(), 2),
            "avg_vix": round(g.vix_close.mean(), 2),
        })
    out = pd.DataFrame(rows)
    order = {"Low (VIX calm)": 0, "Medium": 1, "High (VIX stressed)": 2}
    return out.sort_values(["index_id", "vol_regime"], key=lambda c: c.map(order) if c.name == "vol_regime" else c).reset_index(drop=True)


def rates_summary(cleaned: pd.DataFrame, start: str = START) -> dict:
    w = cleaned.loc[cleaned.index >= start]
    out = {}
    for col, name in (("DGS10", "ust10y"), ("DFF", "fed_funds")):
        s = w[col]
        changes = s[s.diff().fillna(0) != 0]
        out[name] = {
            "first_date": s.index[0].strftime("%Y-%m-%d"), "first": float(s.iloc[0]),
            "last_date": s.index[-1].strftime("%Y-%m-%d"), "last": float(s.iloc[-1]),
            "change_pp": round(float(s.iloc[-1] - s.iloc[0]), 2),
            "min": float(s.min()), "min_date": s.idxmin().strftime("%Y-%m-%d"),
            "max": float(s.max()), "max_date": s.idxmax().strftime("%Y-%m-%d"),
            "distinct_level_changes": int(len(changes)) - (1 if len(changes) and changes.index[0] == s.index[0] else 0),
        }
    yearly = {}
    for yr, g in w.groupby(w.index.year):
        yearly[int(yr)] = {"ust10y_end": float(g.DGS10.iloc[-1]), "fed_funds_end": float(g.DFF.iloc[-1]),
                           "ust10y_avg": round(float(g.DGS10.mean()), 2), "fed_funds_avg": round(float(g.DFF.mean()), 2)}
    out["by_year_end"] = yearly
    return out


def build_dimensions(long: pd.DataFrame):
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
    rows = []
    for (sid, yr), g in long.groupby(["index_id", "year"]):
        g = g.sort_values("date")
        # year return uses the last close of the previous year when available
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
    import duckdb
    con = duckdb.connect()
    fact = long.copy()
    con.register("fact_market_daily", fact)
    con.register("dim_date", dim_date)
    con.register("dim_index", dim_index)
    results = {}
    for qfile in sorted((ROOT / "sql").glob("q*.sql")):
        results[qfile.stem] = con.execute(qfile.read_text()).df()
    con.close()
    return results


COLORS = {"SP500": "#1f4e79", "DJIA": "#c55a11", "NASDAQCOM": "#2e7d32"}
NAMES = {"SP500": "S&P 500", "DJIA": "Dow Jones", "NASDAQCOM": "Nasdaq Composite"}
REGIME_COLORS = {"Low (VIX calm)": "#d9ead3", "Medium": "#fff2cc", "High (VIX stressed)": "#f4cccc"}
SOURCE_NOTE = "Source: FRED (Federal Reserve Bank of St. Louis): SP500, DJIA, NASDAQCOM, VIXCLS, DGS10, DFF. Independent portfolio project, public data."


def _style():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "axes.spines.top": False, "axes.spines.right": False,
        "axes.titlesize": 13, "axes.titleweight": "bold", "axes.labelsize": 10,
        "axes.grid": True, "grid.alpha": 0.25, "legend.frameon": False, "figure.facecolor": "white",
    })
    return plt


def _footer(fig, text=SOURCE_NOTE):
    fig.text(0.01, 0.005, text, fontsize=7.5, color="#666666", ha="left")


def _regime_bands(ax, g):
    """Shade contiguous runs of the same volatility regime."""
    from matplotlib.patches import Patch
    dates = list(g.date); regs = list(g.vol_regime)
    start = 0
    for i in range(1, len(dates) + 1):
        if i == len(dates) or regs[i] != regs[start]:
            ax.axvspan(dates[start], dates[i - 1], color=REGIME_COLORS[regs[start]], alpha=0.55, lw=0)
            start = i
    return [Patch(facecolor=c, alpha=0.55, label=k) for k, c in REGIME_COLORS.items()]


def make_charts(long, yearly, regimes, cleaned) -> list[str]:
    plt = _style()
    import matplotlib.dates as mdates
    CHARTS.mkdir(exist_ok=True)
    saved = []
    end = long.date.max().strftime("%b %d, %Y")

    def save(fig, name):
        _footer(fig); fig.tight_layout(rect=(0, 0.025, 1, 1))
        fig.savefig(CHARTS / name, dpi=140); plt.close(fig); saved.append(name)

    # 1 growth of 100
    fig, ax = plt.subplots(figsize=(10, 5.2))
    for sid in INDICES:
        g = long[long.index_id == sid].sort_values("date")
        base = g.close.iloc[0] / (1 + g.daily_return.iloc[0])
        series = g.close / base * 100
        ax.plot(g.date, series, label=f"{NAMES[sid]}  ({series.iloc[-1] - 100:+.1f}%)", color=COLORS[sid], lw=1.6)
    ax.axhline(100, color="#999999", lw=0.8, ls="--")
    ax.set_title(f"Cumulative performance, Jan 2024 - {end} (last 2023 close = 100)")
    ax.set_ylabel("Index (start = 100)"); ax.legend(loc="upper left")
    ax.xaxis.set_major_locator(mdates.MonthLocator(interval=3)); ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    save(fig, "01_growth_of_100.png")

    # 2 S&P 500 with moving averages, flags and regimes
    g = long[long.index_id == "SP500"].sort_values("date")
    fig, ax = plt.subplots(figsize=(10, 5.4))
    bands = _regime_bands(ax, g)
    ax.plot(g.date, g.close, label="S&P 500 close", color=COLORS["SP500"], lw=1.2)
    ax.plot(g.date, g.ma20, label="20-day moving average", color="#7f7f7f", lw=1)
    ax.plot(g.date, g.ma50, label="50-day moving average", color="#bf9000", lw=1)
    fl = g[g.unusual_move == 1]
    ax.scatter(fl.date, fl.close, color="#c00000", s=20, zorder=3, label=f"Unusual move ({len(fl)} days)")
    h, l = ax.get_legend_handles_labels()
    ax.legend(h + bands, l + [b.get_label() for b in bands], loc="upper left", ncol=2, fontsize=8.5)
    ax.set_title("S&P 500 with 20/50-day averages, unusual-move flags and VIX volatility regimes")
    ax.xaxis.set_major_locator(mdates.MonthLocator(interval=3)); ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    save(fig, "02_sp500_moving_averages_flags.png")

    # 3 drawdowns
    fig, ax = plt.subplots(figsize=(10, 5.2))
    for sid in INDICES:
        g = long[long.index_id == sid].sort_values("date")
        ax.plot(g.date, g.drawdown * 100, label=f"{NAMES[sid]}  (max {g.drawdown.min() * 100:.1f}%)", color=COLORS[sid], lw=1.2)
        ax.fill_between(g.date, g.drawdown * 100, 0, color=COLORS[sid], alpha=0.06)
    ax.set_title("Drawdown from running peak (%)"); ax.set_ylabel("% below peak")
    ax.legend(loc="lower left")
    ax.xaxis.set_major_locator(mdates.MonthLocator(interval=3)); ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    save(fig, "03_drawdowns.png")

    # 4 volatility vs VIX
    g = long[long.index_id == "SP500"].sort_values("date")
    fig, ax = plt.subplots(figsize=(10, 5.2))
    ax.plot(g.date, g.vol20_annualized * 100, label="S&P 500 20-day realized volatility (annualized, %)", color=COLORS["SP500"], lw=1.4)
    ax.plot(g.date, g.vix_close, label="VIX close", color="#7030a0", alpha=.85, lw=1.2)
    ax.set_title("Realized volatility vs implied volatility (VIX)"); ax.legend(loc="upper left")
    ax.xaxis.set_major_locator(mdates.MonthLocator(interval=3)); ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    save(fig, "04_volatility_vs_vix.png")

    # 5 flags per year
    piv = yearly.pivot(index="year", columns="index_id", values="unusual_move_flags")[INDICES]
    fig, ax = plt.subplots(figsize=(8, 5))
    piv.rename(columns=NAMES).plot(kind="bar", ax=ax, color=[COLORS[i] for i in INDICES], width=0.75)
    ax.set_ylim(0, piv.values.max() * 1.3)
    ax.legend(loc="upper left", ncol=3)
    for c in ax.containers:
        ax.bar_label(c, padding=2)
    ax.set_title("Unusual-move days per year  (|daily return| > 2 x prior 20-day std)")
    ax.set_xlabel("Year (2026 through " + long.date.max().strftime("%b %d") + ")"); ax.set_ylabel("Days flagged")
    plt.xticks(rotation=0); ax.grid(axis="x", visible=False)
    save(fig, "05_unusual_flags_per_year.png")

    # 6 rates
    w = cleaned.loc[cleaned.index >= START]
    fig, ax = plt.subplots(figsize=(10, 5.2))
    ax.step(w.index, w.DFF, where="post", label="Effective federal funds rate", color="#1f4e79", lw=1.6)
    ax.plot(w.index, w.DGS10, label="10-year Treasury yield", color="#c55a11", lw=1.4)
    ax.set_title(f"Interest rates, Jan 2024 - {end}"); ax.set_ylabel("Percent")
    ax.legend(loc="upper right")
    ax.xaxis.set_major_locator(mdates.MonthLocator(interval=3)); ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    save(fig, "06_rates_fed_funds_10y.png")
    return saved


def make_dashboard(long, yearly, period, regimes, cuts, rates, cleaned, log) -> str:
    """One-page KPI dashboard image built only from computed outputs."""
    plt = _style()
    import matplotlib.dates as mdates
    from matplotlib.gridspec import GridSpec

    start = long.date.min(); end = long.date.max()
    fig = plt.figure(figsize=(16, 10.5))
    gs = GridSpec(4, 12, figure=fig, height_ratios=[0.62, 1.25, 2.3, 2.3], hspace=0.5, wspace=0.9,
                  left=0.04, right=0.985, top=0.89, bottom=0.06)

    # header
    fig.text(0.03, 0.965, "Daily Market Briefing Dashboard", fontsize=22, fontweight="bold", color="#1f4e79")
    fig.text(0.03, 0.935, f"S&P 500, Dow Jones, Nasdaq Composite, VIX and rates  |  {start:%b %d, %Y} - {end:%b %d, %Y}  |  "
             f"{log['trading_days_in_analysis_period']} trading days", fontsize=11, color="#444444")
    fig.text(0.03, 0.912, "Independent portfolio project recreating the type of market-briefing work Elliot Cassem did as a remote data analyst at Sapien; "
             "uses public data, not Sapien client data.", fontsize=9, color="#666666", style="italic")

    # KPI tiles: 3 indices + VIX + 10Y + Fed funds
    tiles = []
    for sid in INDICES:
        p = period[period.index_id == sid].iloc[0]
        g = long[long.index_id == sid]
        ytd = yearly[(yearly.index_id == sid) & (yearly.year == end.year)].year_return_pct.iloc[0]
        tiles.append((NAMES[sid], f"{p.last_close:,.2f}",
                      [(f"Since end-2023", f"{p.total_return_pct:+.2f}%"),
                       (f"{end.year} YTD", f"{ytd:+.2f}%"),
                       ("Max drawdown", f"{p.max_drawdown_pct:.2f}%"),
                       ("Unusual-move days", f"{int(p.unusual_move_flags)}"),
                       ("Trend (20/50 MA)", "Down" if "Down" in p.last_trend else "Up")]))
    vix = cleaned.loc[cleaned.index >= START, "VIXCLS"]
    tiles.append(("VIX", f"{vix.iloc[-1]:.2f}", [("Period average", f"{vix.mean():.2f}"), ("Low", f"{vix.min():.2f}"),
                                               ("High", f"{vix.max():.2f}"), ("High date", vix.idxmax().strftime("%b %d, %Y")),
                                               ("Latest regime", long[long.date == end].vol_regime.iloc[0].split(" (")[0])]))
    for key, label in (("ust10y", "10-Year Treasury"), ("fed_funds", "Fed Funds (effective)")):
        rr = rates[key]
        tiles.append((label, f"{rr['last']:.2f}%", [("Start (Jan 2024)", f"{rr['first']:.2f}%"), ("Change", f"{rr['change_pp']:+.2f} pp"),
                                                 ("Low", f"{rr['min']:.2f}%"), ("High", f"{rr['max']:.2f}%"),
                                                 ("High date", pd.Timestamp(rr["max_date"]).strftime("%b %d, %Y"))]))
    for i, (title, big, rows) in enumerate(tiles):
        ax = fig.add_subplot(gs[1, 2 * i:2 * i + 2]); ax.axis("off")
        ax.add_patch(plt.Rectangle((0, 0), 1, 1, transform=ax.transAxes, facecolor="#f3f6fa", edgecolor="#c9d6e5", lw=1))
        ax.text(0.06, 0.86, title, fontsize=11, fontweight="bold", color="#1f4e79", transform=ax.transAxes)
        ax.text(0.06, 0.66, big, fontsize=19, fontweight="bold", color="#222222", transform=ax.transAxes)
        for j, (k, v) in enumerate(rows):
            y = 0.50 - j * 0.105
            ax.text(0.06, y, k, fontsize=8.5, color="#555555", transform=ax.transAxes)
            col = "#222222"
            if v.endswith("%") and (v.startswith("+") or v.startswith("-")) and k != "Max drawdown":
                col = "#2e7d32" if v.startswith("+") else "#c00000"
            ax.text(0.94, y, v, fontsize=8.5, color=col, ha="right", fontweight="bold", transform=ax.transAxes)

    # cumulative performance
    ax = fig.add_subplot(gs[2, 0:6])
    for sid in INDICES:
        g = long[long.index_id == sid].sort_values("date")
        base = g.close.iloc[0] / (1 + g.daily_return.iloc[0])
        ax.plot(g.date, g.close / base * 100, label=NAMES[sid], color=COLORS[sid], lw=1.5)
    ax.axhline(100, color="#999999", lw=0.8, ls="--")
    ax.set_title("Cumulative performance (end-2023 = 100)", loc="left"); ax.legend(loc="upper left", fontsize=9)
    ax.xaxis.set_major_locator(mdates.MonthLocator(interval=6)); ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))

    # drawdowns
    ax = fig.add_subplot(gs[2, 6:12])
    for sid in INDICES:
        g = long[long.index_id == sid].sort_values("date")
        ax.plot(g.date, g.drawdown * 100, label=NAMES[sid], color=COLORS[sid], lw=1.2)
    ax.set_title("Drawdown from running peak (%)", loc="left"); ax.legend(loc="lower left", fontsize=9)
    ax.xaxis.set_major_locator(mdates.MonthLocator(interval=6)); ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))

    # yearly returns table
    ax = fig.add_subplot(gs[3, 0:5]); ax.axis("off")
    ax.set_title("Calendar-year returns and unusual-move days", loc="left")
    years = sorted(yearly.year.unique())
    cols = ["Index"] + [f"{y} ret." for y in years] + [f"{y} flags" for y in years]
    cells = []
    for sid in INDICES:
        row = [NAMES[sid]]
        for y in years:
            row.append(f"{yearly[(yearly.index_id == sid) & (yearly.year == y)].year_return_pct.iloc[0]:+.2f}%")
        for y in years:
            row.append(str(int(yearly[(yearly.index_id == sid) & (yearly.year == y)].unusual_move_flags.iloc[0])))
        cells.append(row)
    t = ax.table(cellText=cells, colLabels=cols, loc="upper center", cellLoc="center")
    t.auto_set_font_size(False); t.set_fontsize(8.5); t.scale(1, 1.6)
    t.auto_set_column_width(list(range(len(cols))))
    for (r_, c_), cell in t.get_celld().items():
        cell.set_edgecolor("#c9d6e5")
        if r_ == 0:
            cell.set_facecolor("#1f4e79"); cell.get_text().set_color("white"); cell.get_text().set_fontweight("bold")
    ax.text(0, 0.12, f"{end.year} is year to date through {end:%b %d}. Flags = days with |daily return|\n> 2 x the prior 20-day standard deviation.",
            fontsize=8, color="#555555", transform=ax.transAxes)

    # volatility regimes
    ax = fig.add_subplot(gs[3, 5:8])
    sp = regimes[regimes.index_id == "SP500"]
    bars = ax.bar(sp.vol_regime.str.split(" ").str[0], sp.annualized_vol_pct,
                  color=[REGIME_COLORS[r] for r in sp.vol_regime], edgecolor="#888888")
    ax.bar_label(bars, fmt="%.1f%%", padding=2, fontsize=9)
    for b, (_, r_) in zip(bars, sp.iterrows()):
        ax.text(b.get_x() + b.get_width() / 2, 1.0, f"{int(r_.trading_days)} days\n{int(r_.unusual_move_flags)} flags", ha="center", fontsize=8, color="#333333")
    ax.set_ylim(0, sp.annualized_vol_pct.max() * 1.3)
    ax.set_title("S&P 500 realized volatility by VIX regime", loc="left")
    ax.set_ylabel("Annualized volatility (%)"); ax.grid(axis="x", visible=False)
    ax.set_xlabel(f"Regimes = VIX terciles: Low <= {cuts['low_medium_cut']}, Medium, High > {cuts['medium_high_cut']}", fontsize=8)

    # rates
    ax = fig.add_subplot(gs[3, 9:12])
    w = cleaned.loc[cleaned.index >= START]
    ax.step(w.index, w.DFF, where="post", label="Fed funds (effective)", color="#1f4e79", lw=1.5)
    ax.plot(w.index, w.DGS10, label="10-year Treasury", color="#c55a11", lw=1.3)
    ax.set_title("Interest rates (%)", loc="left"); ax.legend(loc="upper right", fontsize=9)
    ax.xaxis.set_major_locator(mdates.YearLocator()); ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))

    fig.text(0.03, 0.012, SOURCE_NOTE + "  Full methodology, SQL and tests in the repository.", fontsize=8, color="#666666")
    out = CHARTS / "00_dashboard.png"
    fig.savefig(out, dpi=130, bbox_inches="tight"); plt.close(fig)
    return out.name


def main():
    fetch_raw()
    for d in (PROCESSED, PBI, OUT):
        d.mkdir(parents=True, exist_ok=True)
    wide = load_raw()
    cleaned, log = clean(wide)
    cleaned.to_csv(PROCESSED / "clean_wide.csv", index_label="date")
    long = compute_metrics(cleaned)
    long, cuts = add_vol_regimes(long)
    long.to_csv(PROCESSED / "metrics_long.csv", index=False)

    dim_date, dim_index = build_dimensions(long)
    fact_cols = ["date_key", "index_id", "close", "daily_return", "ma20", "ma50", "vol20",
                 "vol20_annualized", "flag_threshold", "running_peak", "drawdown", "unusual_move", "trend", "vix_close",
                 "ust10y", "fed_funds", "vol_regime"]
    dim_date.to_csv(PBI / "dim_date.csv", index=False)
    dim_index.to_csv(PBI / "dim_index.csv", index=False)
    long[fact_cols].round(6).to_csv(PBI / "fact_market_daily.csv", index=False)

    yearly = yearly_summary(long)
    period = period_summary(long)
    regimes = regime_summary(long)
    regimes.to_csv(OUT / "volatility_regimes.csv", index=False)
    rates = rates_summary(cleaned)
    yearly.to_csv(OUT / "yearly_summary.csv", index=False)
    period.to_csv(OUT / "period_summary.csv", index=False)

    sql = run_sql(long, dim_date, dim_index)
    (OUT / "sql_results").mkdir(exist_ok=True)
    for k, v in sql.items():
        v.to_csv(OUT / "sql_results" / f"{k}.csv", index=False)

    charts = make_charts(long, yearly, regimes, cleaned)
    charts.append(make_dashboard(long, yearly, period, regimes, cuts, rates, cleaned, log))
    vix = cleaned.loc[cleaned.index >= START, "VIXCLS"]
    summary = {
        "cleaning": log,
        "vix": {"min": float(vix.min()), "min_date": vix.idxmin().strftime("%Y-%m-%d"),
                 "max": float(vix.max()), "max_date": vix.idxmax().strftime("%Y-%m-%d"),
                 "last": float(vix.iloc[-1]), "mean": round(float(vix.mean()), 2)},
        "charts": charts,
        "vol_regime_cuts": cuts,
        "rates": rates,
        "powerbi_rows": {"dim_date": len(dim_date), "dim_index": len(dim_index), "fact_market_daily": len(long)},
    }
    (OUT / "run_summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))
    print(yearly.to_string(index=False))
    print(period.to_string(index=False))


if __name__ == "__main__":
    main()
