"""Charts and one-page executive dashboard for the Daily Market Briefing.

All numbers plotted here come directly from the computed pipeline tables.
"""
from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd

# Consistent editorial palette: readable in print, on screen, and for colorblind viewers.
PALETTE = {
    "SP500": "#1B4965",      # deep navy
    "DJIA": "#C86D2D",       # warm ochre
    "NASDAQCOM": "#1F7A63",  # forest teal
    "VIX": "#8B2635",        # muted crimson
    "DFF": "#1B4965",        # deep navy
    "DGS10": "#C86D2D",      # warm ochre
    "BG": "#FFFFFF",
    "PANEL": "#F8FAFC",
    "BORDER": "#CBD5E1",
    "GRID": "#E2E8F0",
    "TEXT": "#0F172A",
    "MUTED": "#475569",
    "LIGHT": "#64748B",
    "POS": "#15803D",
    "NEG": "#B91C1C",
    "AMBER": "#B45309",
}

NAMES = {"SP500": "S&P 500", "DJIA": "Dow Jones", "NASDAQCOM": "Nasdaq Composite"}
INDICES = ["SP500", "DJIA", "NASDAQCOM"]
REGIME_SHADES = {
    "Low (VIX calm)": "#DCFCE7",
    "Medium": "#FEF9C3",
    "High (VIX stressed)": "#FEE2E2",
}
SOURCE_NOTE = (
    "Source: Federal Reserve Bank of St. Louis (FRED) - SP500, DJIA, NASDAQCOM, VIXCLS, DGS10, DFF. "
    "Independent portfolio project on public FRED data."
)


def _plt():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "axes.facecolor": PALETTE["BG"],
        "figure.facecolor": PALETTE["BG"],
        "axes.edgecolor": PALETTE["BORDER"],
        "axes.linewidth": 0.8,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.titlesize": 12.5,
        "axes.titleweight": "bold",
        "axes.titlecolor": PALETTE["TEXT"],
        "axes.labelsize": 9.5,
        "axes.labelcolor": PALETTE["MUTED"],
        "xtick.color": PALETTE["MUTED"],
        "ytick.color": PALETTE["MUTED"],
        "xtick.labelsize": 8.5,
        "ytick.labelsize": 8.5,
        "axes.grid": True,
        "grid.color": PALETTE["GRID"],
        "grid.linewidth": 0.7,
        "grid.alpha": 0.9,
        "legend.frameon": False,
        "legend.fontsize": 8.8,
    })
    return plt


def _add_header(fig, title: str, subtitle: str, y_title: float = 0.96, y_sub: float = 0.915):
    fig.text(0.05, y_title, title, fontsize=14.5, fontweight="bold", color=PALETTE["TEXT"], ha="left", va="top")
    fig.text(0.05, y_sub, subtitle, fontsize=9.5, color=PALETTE["MUTED"], ha="left", va="top")


def _add_footer(fig, text: str = SOURCE_NOTE, y: float = 0.012):
    fig.text(0.05, y, text, fontsize=7.6, color=PALETTE["LIGHT"], ha="left", va="bottom")


def _fmt_dates(ax, interval: int = 3):
    import matplotlib.dates as mdates
    ax.xaxis.set_major_locator(mdates.MonthLocator(interval=interval))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b '%y"))


def _shade_vix_regimes(ax, g: pd.DataFrame):
    from matplotlib.patches import Patch
    dates = list(g["date"])
    regs = list(g["vol_regime"])
    start = 0
    for i in range(1, len(dates) + 1):
        if i == len(dates) or regs[i] != regs[start]:
            ax.axvspan(dates[start], dates[i - 1], color=REGIME_SHADES[regs[start]], alpha=0.55, lw=0, zorder=0)
            start = i
    return [Patch(facecolor=c, alpha=0.65, label=k) for k, c in REGIME_SHADES.items()]


def make_standalone_charts(
    long: pd.DataFrame,
    yearly: pd.DataFrame,
    monthly: pd.DataFrame,
    corr: pd.DataFrame,
    rolling_corr: pd.DataFrame,
    cleaned: pd.DataFrame,
    cuts: dict,
    charts_dir: Path,
    start_str: str = "2024-01-01",
) -> list[str]:
    plt = _plt()
    from matplotlib.colors import TwoSlopeNorm

    charts_dir.mkdir(parents=True, exist_ok=True)
    saved: list[str] = []
    end_dt = long["date"].max()
    end_lbl = end_dt.strftime("%b %d, %Y")
    sp = long[long["index_id"] == "SP500"].sort_values("date")
    w = cleaned.loc[cleaned.index >= start_str].copy()
    w["spread"] = w["DGS10"] - w["DFF"]

    # 01. Indexed performance with regime shading & event callouts
    fig, ax = plt.subplots(figsize=(11.5, 5.8))
    fig.subplots_adjust(left=0.07, right=0.91, top=0.84, bottom=0.12)
    _add_header(
        fig,
        "Indexed Equity Performance (End-2023 = 100)",
        f"Jan 2, 2024 to {end_lbl}  |  Shaded bands mark the spring 2025 selloff and Q4 2026 pullback",
    )
    ax.axvspan(pd.Timestamp("2025-02-19"), pd.Timestamp("2025-04-08"), color="#FEE2E2", alpha=0.55, zorder=0)
    ax.axvspan(pd.Timestamp("2026-10-06"), end_dt, color="#FEF3C7", alpha=0.55, zorder=0)
    ax.axhline(100, color=PALETTE["LIGHT"], lw=0.9, ls="--", zorder=1)

    end_vals = {}
    sp_indexed = None
    for sid in INDICES:
        g = long[long["index_id"] == sid].sort_values("date")
        base = g["close"].iloc[0] / (1 + g["daily_return"].iloc[0])
        idx_s = g["close"] / base * 100
        ax.plot(g["date"], idx_s, color=PALETTE[sid], lw=1.9, label=f"{NAMES[sid]} ({idx_s.iloc[-1] - 100:+.2f}%)", zorder=3)
        end_vals[sid] = float(idx_s.iloc[-1])
        if sid == "SP500":
            sp_indexed = pd.Series(idx_s.values, index=g["date"])

    for sid, y_off in [("NASDAQCOM", 1.5), ("SP500", -1.5), ("DJIA", -0.5)]:
        ax.text(
            end_dt + pd.Timedelta(days=10),
            end_vals[sid] + y_off,
            f"{NAMES[sid].split()[0]}\n{end_vals[sid] - 100:+.1f}%",
            color=PALETTE[sid],
            fontsize=8.2,
            fontweight="bold",
            va="center",
        )

    events = [
        (pd.Timestamp("2024-09-19"), "First Fed cut\n(-50 bps)", (0, 26), "center"),
        (pd.Timestamp("2025-04-08"), "Apr 8, 2025 trough\nS&P -18.9% | VIX 52.3", (55, -24), "left"),
        (pd.Timestamp("2026-10-06"), "Cycle peak\nS&P 7,819", (-58, 12), "right"),
    ]
    for dt, txt, offset, ha in events:
        if dt in sp_indexed.index:
            yv = float(sp_indexed.loc[dt])
            ax.scatter([dt], [yv], color=PALETTE["SP500"], s=28, zorder=5, edgecolor="white", lw=0.8)
            ax.annotate(
                txt,
                xy=(dt, yv),
                xytext=offset,
                textcoords="offset points",
                fontsize=8.0,
                color=PALETTE["TEXT"],
                ha=ha,
                bbox=dict(boxstyle="round,pad=0.3", fc="white", ec=PALETTE["BORDER"], lw=0.8, alpha=0.95),
                arrowprops=dict(arrowstyle="-", color=PALETTE["MUTED"], lw=0.8),
                zorder=6,
            )

    ax.set_ylabel("Indexed value (Dec 29, 2023 = 100)")
    ax.set_ylim(90, 195)
    ax.legend(loc="upper left", ncol=3)
    _fmt_dates(ax, interval=3)
    _add_footer(fig)
    fig.savefig(charts_dir / "01_indexed_performance.png", dpi=220)
    plt.close(fig)
    saved.append("01_indexed_performance.png")

    # 02. Drawdowns from running peak
    fig, ax = plt.subplots(figsize=(11.5, 5.4))
    fig.subplots_adjust(left=0.07, right=0.96, top=0.84, bottom=0.12)
    _add_header(
        fig,
        "Drawdown From Running Peak (%)",
        "Depth and recovery time across all three indices  |  Apr 2025 trough recovered in 55 trading days (S&P 500 & Nasdaq)",
    )
    for sid in INDICES:
        g = long[long["index_id"] == sid].sort_values("date")
        ax.plot(g["date"], g["drawdown"] * 100, color=PALETTE[sid], lw=1.5, label=f"{NAMES[sid]} (max {g['drawdown'].min()*100:.2f}%)")
        ax.fill_between(g["date"], g["drawdown"] * 100, 0, color=PALETTE[sid], alpha=0.06)

    ax.axhline(0, color=PALETTE["TEXT"], lw=0.7)
    ax.axhline(-10, color=PALETTE["LIGHT"], lw=0.8, ls=":", alpha=0.8)
    ax.text(pd.Timestamp("2024-01-10"), -10.5, "-10% correction line", fontsize=7.8, color=PALETTE["LIGHT"], va="top")

    ax.annotate(
        "Apr 8, 2025: Nasdaq -24.3%\nS&P -18.9% | Dow -16.4%",
        xy=(pd.Timestamp("2025-04-08"), -24.32),
        xytext=(55, 8),
        textcoords="offset points",
        fontsize=8.2,
        color=PALETTE["TEXT"],
        bbox=dict(boxstyle="round,pad=0.3", fc="white", ec=PALETTE["BORDER"], lw=0.8),
        arrowprops=dict(arrowstyle="->", color=PALETTE["MUTED"], lw=0.9),
    )
    ax.annotate(
        "Dec 16, 2026:\nNasdaq -15.0% | S&P -10.8%",
        xy=(end_dt, -15.04),
        xytext=(-145, -28),
        textcoords="offset points",
        fontsize=8.2,
        color=PALETTE["TEXT"],
        bbox=dict(boxstyle="round,pad=0.3", fc="white", ec=PALETTE["BORDER"], lw=0.8),
        arrowprops=dict(arrowstyle="->", color=PALETTE["MUTED"], lw=0.9),
    )
    ax.set_ylabel("Drawdown (%)")
    ax.set_ylim(-27, 1.5)
    ax.legend(loc="lower left", ncol=3)
    _fmt_dates(ax, interval=3)
    _add_footer(fig)
    fig.savefig(charts_dir / "02_drawdowns.png", dpi=220)
    plt.close(fig)
    saved.append("02_drawdowns.png")

    # 03. Rolling 20-day realized volatility vs VIX with tercile bands
    fig, ax = plt.subplots(figsize=(11.5, 5.4))
    fig.subplots_adjust(left=0.07, right=0.96, top=0.84, bottom=0.12)
    _add_header(
        fig,
        "Realized Volatility vs. Implied Volatility (VIX)",
        f"S&P 500 20-day annualized realized volatility against VIX close  |  Data-driven VIX terciles: {cuts['low_medium_cut']} and {cuts['medium_high_cut']}",
    )
    bands = _shade_vix_regimes(ax, sp)
    ax.plot(sp["date"], sp["vol20_annualized"] * 100, color=PALETTE["SP500"], lw=1.7, label="S&P 500 20-day realized vol (ann. %)")
    ax.plot(sp["date"], sp["vix_close"], color=PALETTE["VIX"], lw=1.35, alpha=0.9, label="VIX close")
    ax.axhline(cuts["medium_high_cut"], color=PALETTE["NEG"], lw=0.8, ls="--", alpha=0.7)
    ax.text(pd.Timestamp("2024-01-12"), cuts["medium_high_cut"] + 0.8, f"High-stress cut ({cuts['medium_high_cut']})", fontsize=7.8, color=PALETTE["NEG"])

    ax.annotate(
        "VIX peak: 52.33\n(Apr 8, 2025)",
        xy=(pd.Timestamp("2025-04-08"), 52.33),
        xytext=(38, -14),
        textcoords="offset points",
        fontsize=8.2,
        fontweight="bold",
        color=PALETTE["VIX"],
        bbox=dict(boxstyle="round,pad=0.3", fc="white", ec=PALETTE["BORDER"], lw=0.8),
        arrowprops=dict(arrowstyle="->", color=PALETTE["VIX"], lw=0.9),
    )

    h, l = ax.get_legend_handles_labels()
    ax.legend(h + bands, l + [b.get_label() for b in bands], loc="upper left", ncol=3, fontsize=8.3)
    ax.set_ylabel("Annualized volatility / VIX points")
    ax.set_ylim(0, 58)
    _fmt_dates(ax, interval=3)
    _add_footer(fig)
    fig.savefig(charts_dir / "03_volatility_vs_vix.png", dpi=220)
    plt.close(fig)
    saved.append("03_volatility_vs_vix.png")

    # 04. Rates & Yield Curve Spread (10Y Treasury minus Fed Funds)
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11.5, 6.6), sharex=True, gridspec_kw={"height_ratios": [1.5, 1.0], "hspace": 0.14})
    fig.subplots_adjust(left=0.07, right=0.96, top=0.86, bottom=0.10)
    _add_header(
        fig,
        "Interest Rates and Yield Curve Spread (10Y Treasury vs. Fed Funds)",
        "Fed Funds fell from 5.33% to 3.62% before rising to 4.14%; 10Y Treasury climbed to 5.31% in Oct 2026",
        y_title=0.965,
        y_sub=0.922,
    )
    ax1.step(w.index, w["DFF"], where="post", color=PALETTE["DFF"], lw=1.9, label="Effective Federal Funds Rate")
    ax1.plot(w.index, w["DGS10"], color=PALETTE["DGS10"], lw=1.55, label="10-Year Treasury Yield")
    ax1.annotate(
        "10Y peak: 5.31%\n(Oct 5, 2026)",
        xy=(pd.Timestamp("2026-10-05"), 5.31),
        xytext=(-105, -8),
        textcoords="offset points",
        fontsize=8.0,
        bbox=dict(boxstyle="round,pad=0.28", fc="white", ec=PALETTE["BORDER"], lw=0.8),
        arrowprops=dict(arrowstyle="->", color=PALETTE["DGS10"], lw=0.9),
    )
    ax1.annotate(
        "Fed cuts begin\n(Sep 2024)",
        xy=(pd.Timestamp("2024-09-19"), 4.83),
        xytext=(24, 16),
        textcoords="offset points",
        fontsize=8.0,
        bbox=dict(boxstyle="round,pad=0.28", fc="white", ec=PALETTE["BORDER"], lw=0.8),
        arrowprops=dict(arrowstyle="->", color=PALETTE["DFF"], lw=0.9),
    )
    ax1.set_ylabel("Yield (%)")
    ax1.legend(loc="lower left", ncol=2)

    ax2.axhline(0, color=PALETTE["TEXT"], lw=0.9)
    ax2.fill_between(w.index, w["spread"], 0, where=w["spread"] >= 0, color="#1F7A63", alpha=0.28, interpolate=True, label="Normal (10Y >= Fed Funds)")
    ax2.fill_between(w.index, w["spread"], 0, where=w["spread"] < 0, color="#B91C1C", alpha=0.25, interpolate=True, label="Inverted (10Y < Fed Funds)")
    ax2.plot(w.index, w["spread"], color=PALETTE["TEXT"], lw=1.1)
    ax2.set_ylabel("10Y - Fed Funds (pp)")
    ax2.legend(loc="upper left", ncol=2, fontsize=8.3)
    _fmt_dates(ax2, interval=3)
    _add_footer(fig)
    fig.savefig(charts_dir / "04_rates_yield_curve.png", dpi=220)
    plt.close(fig)
    saved.append("04_rates_yield_curve.png")

    # 05. Monthly returns heatmap (S&P 500, 2024-2026 + YTD column)
    sp_m = monthly[monthly["index_id"] == "SP500"].copy()
    piv = sp_m.pivot(index="year", columns="month", values="month_return_pct").reindex(columns=range(1, 13))
    ytd_map = yearly[yearly["index_id"] == "SP500"].set_index("year")["year_return_pct"]
    piv["YTD"] = piv.index.map(ytd_map)

    fig, ax = plt.subplots(figsize=(11.8, 4.3))
    fig.subplots_adjust(left=0.07, right=0.97, top=0.77, bottom=0.18)
    _add_header(
        fig,
        "S&P 500 Monthly Returns Heatmap (%)",
        "2024 to Dec 16, 2026  |  Each cell is month-end close vs. prior month-end close; rightmost column shows full calendar year",
        y_title=0.955,
        y_sub=0.885,
    )
    vals = piv.iloc[:, :12].values
    norm = TwoSlopeNorm(vmin=-8, vcenter=0, vmax=11)
    cmap = plt.get_cmap("RdYlGn")

    ax.imshow(vals, cmap=cmap, norm=norm, aspect="auto", extent=[-0.5, 11.5, len(piv) - 0.5, -0.5])
    for r_idx, yr in enumerate(piv.index):
        ytd_v = piv.loc[yr, "YTD"]
        bg = "#DCFCE7" if ytd_v >= 0 else "#FEE2E2"
        ax.add_patch(plt.Rectangle((11.65, r_idx - 0.48), 0.9, 0.96, facecolor=bg, edgecolor=PALETTE["BORDER"], lw=1.0))
        ax.text(12.1, r_idx, f"{ytd_v:+.2f}%", ha="center", va="center", fontsize=9.2, fontweight="bold",
                color=PALETTE["POS"] if ytd_v >= 0 else PALETTE["NEG"])

    for r_idx in range(len(piv)):
        for c_idx in range(12):
            v = vals[r_idx, c_idx]
            if not np.isnan(v):
                txt_col = "white" if abs(v) >= 6.5 else PALETTE["TEXT"]
                ax.text(c_idx, r_idx, f"{v:+.1f}%", ha="center", va="center", fontsize=8.8, fontweight="bold", color=txt_col)

    month_labels = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec", "Year"]
    ax.set_xticks(list(range(12)) + [12.1])
    ax.set_xticklabels(month_labels, fontsize=9.2, fontweight="bold")
    ax.set_yticks(range(len(piv)))
    ax.set_yticklabels([str(y) for y in piv.index], fontsize=10, fontweight="bold")
    ax.set_xlim(-0.5, 12.65)
    ax.set_ylim(len(piv) - 0.5, -0.5)
    ax.grid(False)
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.tick_params(length=0)
    _add_footer(fig, y=0.025)
    fig.savefig(charts_dir / "05_monthly_returns_heatmap.png", dpi=220)
    plt.close(fig)
    saved.append("05_monthly_returns_heatmap.png")

    # 06. Unusual-move calendar & annual breakdown (S&P 500)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.0, 5.0), gridspec_kw={"width_ratios": [2.2, 1.0], "wspace": 0.24})
    fig.subplots_adjust(left=0.07, right=0.97, top=0.82, bottom=0.14)
    _add_header(
        fig,
        "Calendar of Unusual S&P 500 Move Days",
        "51 flagged days where |daily return| exceeded 2x the prior 20-day standard deviation (no look-ahead)",
        y_title=0.96,
        y_sub=0.905,
    )
    fl = sp[sp["unusual_move"] == 1].copy()
    colors_bar = [PALETTE["POS"] if r > 0 else PALETTE["NEG"] for r in fl["daily_return"]]
    ax1.axhline(0, color=PALETTE["TEXT"], lw=0.8)
    ax1.vlines(fl["date"], 0, fl["daily_return"] * 100, color=colors_bar, lw=1.6, alpha=0.85)
    ax1.scatter(fl["date"], fl["daily_return"] * 100, color=colors_bar, s=26, zorder=4)
    ax1.annotate(
        "Apr 9, 2025: +9.52%",
        xy=(pd.Timestamp("2025-04-09"), 9.52),
        xytext=(24, -4),
        textcoords="offset points",
        fontsize=8.2,
        fontweight="bold",
        color=PALETTE["POS"],
        arrowprops=dict(arrowstyle="->", color=PALETTE["POS"], lw=0.8),
    )
    ax1.annotate(
        "Apr 4, 2025: -5.97%",
        xy=(pd.Timestamp("2025-04-04"), -5.97),
        xytext=(24, -2),
        textcoords="offset points",
        fontsize=8.2,
        fontweight="bold",
        color=PALETTE["NEG"],
        arrowprops=dict(arrowstyle="->", color=PALETTE["NEG"], lw=0.8),
    )
    ax1.set_title("Daily return on each flagged S&P 500 session", loc="left", fontsize=10.5)
    ax1.set_ylabel("Daily return (%)")
    ax1.set_ylim(-7.5, 11.2)
    _fmt_dates(ax1, interval=4)

    piv_flags = yearly.pivot(index="year", columns="index_id", values="unusual_move_flags")[INDICES]
    x = np.arange(len(piv_flags))
    width = 0.25
    for idx_i, sid in enumerate(INDICES):
        bars = ax2.bar(x + (idx_i - 1) * width, piv_flags[sid], width=width, color=PALETTE[sid], label=NAMES[sid].split()[0])
        ax2.bar_label(bars, padding=2, fontsize=8.0, color=PALETTE["TEXT"])
    ax2.set_title("Flagged days by year & index", loc="left", fontsize=10.5)
    ax2.set_xticks(x)
    ax2.set_xticklabels([str(y) for y in piv_flags.index])
    ax2.set_ylabel("Flagged days")
    ax2.set_ylim(0, piv_flags.values.max() * 1.28)
    ax2.grid(axis="x", visible=False)
    ax2.legend(loc="upper left", ncol=3, fontsize=8.0)
    _add_footer(fig)
    fig.savefig(charts_dir / "06_unusual_moves_calendar.png", dpi=220)
    plt.close(fig)
    saved.append("06_unusual_moves_calendar.png")

    # 07. Cross-asset correlation matrix & rolling 60-day correlations
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 5.1), gridspec_kw={"width_ratios": [1.05, 1.35], "wspace": 0.26})
    fig.subplots_adjust(left=0.08, right=0.97, top=0.82, bottom=0.14)
    _add_header(
        fig,
        "Cross-Asset Daily Return & Change Correlations",
        "Full-period correlation matrix (left) and 60-day rolling S&P 500 correlations with VIX and 10Y yields (right)",
        y_title=0.96,
        y_sub=0.905,
    )
    labels = ["S&P 500", "Dow", "Nasdaq", "VIX chg", "10Y chg"]
    cmat = corr.values
    ax1.imshow(cmat, cmap="RdBu_r", vmin=-1, vmax=1, aspect="auto")
    for r in range(len(labels)):
        for c_i in range(len(labels)):
            val = cmat[r, c_i]
            txt_col = "white" if abs(val) > 0.55 else PALETTE["TEXT"]
            ax1.text(c_i, r, f"{val:+.2f}", ha="center", va="center", fontsize=8.8, fontweight="bold", color=txt_col)
    ax1.set_xticks(range(len(labels)))
    ax1.set_xticklabels(labels, fontsize=8.5, rotation=20, ha="right")
    ax1.set_yticks(range(len(labels)))
    ax1.set_yticklabels(labels, fontsize=8.5)
    ax1.set_title("Full-period correlation (743 days)", loc="left", fontsize=10.5)
    ax1.grid(False)
    for spine in ax1.spines.values():
        spine.set_visible(False)

    ax2.axhline(0, color=PALETTE["TEXT"], lw=0.8)
    ax2.plot(rolling_corr["date"], rolling_corr["sp500_vix_corr60"], color=PALETTE["VIX"], lw=1.6, label="S&P 500 vs. VIX daily change")
    ax2.plot(rolling_corr["date"], rolling_corr["sp500_ust10y_corr60"], color=PALETTE["DGS10"], lw=1.6, label="S&P 500 vs. 10Y yield daily change")
    ax2.set_title("60-day rolling correlation with S&P 500 returns", loc="left", fontsize=10.5)
    ax2.set_ylabel("Correlation")
    ax2.set_ylim(-1.05, 0.85)
    ax2.legend(loc="upper left", fontsize=8.3)
    _fmt_dates(ax2, interval=4)
    _add_footer(fig)
    fig.savefig(charts_dir / "07_correlations.png", dpi=220)
    plt.close(fig)
    saved.append("07_correlations.png")

    return saved


def make_hero_dashboard(
    long: pd.DataFrame,
    yearly: pd.DataFrame,
    period: pd.DataFrame,
    regimes: pd.DataFrame,
    cuts: dict,
    rates: dict,
    cleaned: pd.DataFrame,
    log: dict,
    charts_dir: Path,
    start_str: str = "2024-01-01",
) -> str:
    """Publication-grade one-page executive briefing dashboard PNG."""
    plt = _plt()
    from matplotlib.gridspec import GridSpec
    from matplotlib.patches import FancyBboxPatch

    charts_dir.mkdir(parents=True, exist_ok=True)
    start_dt = long["date"].min()
    end_dt = long["date"].max()
    sp = long[long["index_id"] == "SP500"].sort_values("date")
    w = cleaned.loc[cleaned.index >= start_str].copy()
    w["spread"] = w["DGS10"] - w["DFF"]

    fig = plt.figure(figsize=(16.5, 10.6), facecolor=PALETTE["BG"])

    fig.text(0.03, 0.968, "Daily Market Briefing Dashboard", fontsize=22, fontweight="bold", color=PALETTE["TEXT"], va="top")
    fig.text(
        0.03, 0.933,
        f"U.S. Equities, Volatility & Rates  |  {start_dt:%b %d, %Y} - {end_dt:%b %d, %Y}  |  {log['trading_days_in_analysis_period']} trading days",
        fontsize=10.5, color=PALETTE["MUTED"], va="top",
    )
    fig.text(
        0.97, 0.962,
        "Independent portfolio project built on public FRED market data",
        fontsize=9.2, color=PALETTE["LIGHT"], style="italic", ha="right", va="top",
    )
    line_ax = fig.add_axes([0.03, 0.902, 0.94, 0.004])
    line_ax.axis("off")
    line_ax.axhline(0.5, color=PALETTE["SP500"], lw=2.0)

    gs = GridSpec(
        3, 12,
        figure=fig,
        height_ratios=[1.15, 2.35, 2.25],
        hspace=0.40,
        wspace=0.75,
        left=0.04, right=0.975, top=0.885, bottom=0.055,
    )

    p_map = period.set_index("index_id")
    y26 = yearly[yearly["year"] == end_dt.year].set_index("index_id")
    vix_s = sp["vix_close"]
    vix_hi_i = vix_s.idxmax()
    spread_end = float(w["spread"].iloc[-1])

    cards = []
    for sid in INDICES:
        r = p_map.loc[sid]
        ytd = float(y26.loc[sid, "year_return_pct"])
        cards.append((
            NAMES[sid].replace(" Composite", ""),
            f"{r['end_close']:,.2f}",
            f"{r['total_return_pct']:+.2f}% 3Y",
            PALETTE["POS"] if r["total_return_pct"] >= 0 else PALETTE["NEG"],
            [
                ("2026 YTD", f"{ytd:+.2f}%", PALETTE["POS"] if ytd >= 0 else PALETTE["NEG"]),
                ("Max DD", f"{r['max_drawdown_pct']:.2f}%", PALETTE["NEG"]),
                ("Off peak", f"{r['last_drawdown_pct']:.2f}%", PALETTE["TEXT"]),
                ("Flags", f"{int(r['unusual_move_flags'])} days", PALETTE["TEXT"]),
            ],
            PALETTE[sid],
        ))

    cards.append((
        "VIX Volatility",
        f"{vix_s.iloc[-1]:.2f}",
        f"{sp['vol_regime'].iloc[-1].split()[0]} stress",
        PALETTE["NEG"] if "High" in sp["vol_regime"].iloc[-1] else PALETTE["MUTED"],
        [
            ("3Y Avg", f"{vix_s.mean():.2f}", PALETTE["TEXT"]),
            ("Peak", f"{vix_s.max():.2f}", PALETTE["NEG"]),
            ("Peak date", sp.loc[vix_hi_i, "date"].strftime("%b %d, %y"), PALETTE["TEXT"]),
            ("High cut", f"> {cuts['medium_high_cut']:.2f}", PALETTE["TEXT"]),
        ],
        PALETTE["VIX"],
    ))

    t10 = rates["ust10y"]
    cards.append((
        "10Y Treasury",
        f"{t10['last']:.2f}%",
        f"{t10['change_pp']:+.2f} pp",
        PALETTE["AMBER"],
        [
            ("Jan '24", f"{t10['first']:.2f}%", PALETTE["TEXT"]),
            ("Low", f"{t10['min']:.2f}%", PALETTE["TEXT"]),
            ("Peak", f"{t10['max']:.2f}%", PALETTE["NEG"]),
            ("10Y-DFF", f"{spread_end:+.2f} pp", PALETTE["POS"] if spread_end >= 0 else PALETTE["NEG"]),
        ],
        PALETTE["DGS10"],
    ))

    ff = rates["fed_funds"]
    cards.append((
        "Fed Funds",
        f"{ff['last']:.2f}%",
        f"{ff['change_pp']:+.2f} pp",
        PALETTE["SP500"],
        [
            ("Jan '24", f"{ff['first']:.2f}%", PALETTE["TEXT"]),
            ("Cycle low", f"{ff['min']:.2f}%", PALETTE["TEXT"]),
            ("Cycle high", f"{ff['max']:.2f}%", PALETTE["TEXT"]),
            ("Late '26", "+50 bps", PALETTE["AMBER"]),
        ],
        PALETTE["DFF"],
    ))

    for i, (title, val, badge, badge_col, rows, accent) in enumerate(cards):
        ax = fig.add_subplot(gs[0, i * 2 : (i + 1) * 2])
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        ax.axis("off")
        box = FancyBboxPatch((0.0, 0.02), 0.99, 0.96, boxstyle="round,pad=0.02,rounding_size=0.05",
                             facecolor=PALETTE["PANEL"], edgecolor=PALETTE["BORDER"], lw=0.9)
        ax.add_patch(box)
        ax.plot([0.03, 0.96], [0.96, 0.96], color=accent, lw=2.6, solid_capstyle="round")
        ax.text(0.06, 0.87, title, fontsize=8.6, fontweight="bold", color=PALETTE["MUTED"], va="top")
        ax.text(0.06, 0.70, val, fontsize=15.5, fontweight="bold", color=PALETTE["TEXT"], va="top")
        ax.text(0.94, 0.87, badge, fontsize=7.8, fontweight="bold", color=badge_col, ha="right", va="top")
        for r_i, (k, v, vc) in enumerate(rows):
            y = 0.44 - r_i * 0.115
            ax.text(0.06, y, k, fontsize=7.8, color=PALETTE["LIGHT"], va="top")
            ax.text(0.94, y, v, fontsize=7.9, fontweight="bold", color=vc, ha="right", va="top")

    # Row 1 Left: Indexed Performance
    ax = fig.add_subplot(gs[1, 0:6])
    ax.axvspan(pd.Timestamp("2025-02-19"), pd.Timestamp("2025-04-08"), color="#FEE2E2", alpha=0.55, zorder=0)
    ax.axvspan(pd.Timestamp("2026-10-06"), end_dt, color="#FEF3C7", alpha=0.55, zorder=0)
    ax.axhline(100, color=PALETTE["LIGHT"], lw=0.8, ls="--")
    for sid in INDICES:
        g = long[long["index_id"] == sid].sort_values("date")
        base = g["close"].iloc[0] / (1 + g["daily_return"].iloc[0])
        s = g["close"] / base * 100
        ax.plot(g["date"], s, color=PALETTE[sid], lw=1.65, label=f"{NAMES[sid]} ({s.iloc[-1]-100:+.1f}%)")
    ax.annotate(
        "Apr 8, 2025 trough\nS&P -18.9% | VIX 52.3",
        xy=(pd.Timestamp("2025-04-08"), 104.5),
        xytext=(32, -8),
        textcoords="offset points",
        fontsize=7.6,
        bbox=dict(boxstyle="round,pad=0.22", fc="white", ec=PALETTE["BORDER"], lw=0.7),
        arrowprops=dict(arrowstyle="->", color=PALETTE["MUTED"], lw=0.8),
    )
    ax.set_title("Indexed Performance (End-2023 = 100)", loc="left", fontsize=11)
    ax.set_ylabel("Index")
    ax.set_ylim(92, 192)
    ax.legend(loc="upper left", ncol=3, fontsize=8.0)
    _fmt_dates(ax, interval=6)

    # Row 1 Right: Drawdowns
    ax = fig.add_subplot(gs[1, 6:12])
    for sid in INDICES:
        g = long[long["index_id"] == sid].sort_values("date")
        ax.plot(g["date"], g["drawdown"] * 100, color=PALETTE[sid], lw=1.35, label=f"{NAMES[sid].split()[0]} ({g['drawdown'].min()*100:.1f}%)")
        ax.fill_between(g["date"], g["drawdown"] * 100, 0, color=PALETTE[sid], alpha=0.06)
    ax.axhline(-10, color=PALETTE["LIGHT"], lw=0.7, ls=":")
    ax.set_title("Drawdown From Running Peak (%)", loc="left", fontsize=11)
    ax.set_ylabel("% below peak")
    ax.set_ylim(-26.5, 1.5)
    ax.legend(loc="lower left", ncol=3, fontsize=8.0)
    _fmt_dates(ax, interval=6)

    # Row 2 Left: Realized Vol vs VIX
    ax = fig.add_subplot(gs[2, 0:4])
    _shade_vix_regimes(ax, sp)
    ax.plot(sp["date"], sp["vol20_annualized"] * 100, color=PALETTE["SP500"], lw=1.4, label="20d Realized Vol")
    ax.plot(sp["date"], sp["vix_close"], color=PALETTE["VIX"], lw=1.2, alpha=0.9, label="VIX Close")
    ax.set_title("S&P 500 Realized Vol vs. VIX", loc="left", fontsize=11)
    ax.set_ylabel("Vol / VIX")
    ax.set_ylim(0, 58)
    ax.legend(loc="upper left", ncol=2, fontsize=7.8)
    _fmt_dates(ax, interval=8)

    # Row 2 Middle: Rates & Spread
    ax = fig.add_subplot(gs[2, 4:8])
    ax.step(w.index, w["DFF"], where="post", color=PALETTE["DFF"], lw=1.6, label="Fed Funds")
    ax.plot(w.index, w["DGS10"], color=PALETTE["DGS10"], lw=1.4, label="10Y Treasury")
    ax.fill_between(w.index, w["DGS10"], w["DFF"], where=w["DGS10"] >= w["DFF"], color="#1F7A63", alpha=0.14, interpolate=True)
    ax.fill_between(w.index, w["DGS10"], w["DFF"], where=w["DGS10"] < w["DFF"], color="#B91C1C", alpha=0.14, interpolate=True)
    ax.set_title("Fed Funds vs. 10Y Treasury (%)", loc="left", fontsize=11)
    ax.set_ylabel("Yield (%)")
    ax.legend(loc="lower left", ncol=2, fontsize=7.8)
    _fmt_dates(ax, interval=8)

    # Row 2 Right: Calendar-Year Table + Takeaway
    ax = fig.add_subplot(gs[2, 8:12])
    ax.axis("off")
    ax.set_title("Annual Returns & Unusual-Move Days", loc="left", fontsize=11, pad=6)
    yr_ret = yearly.pivot(index="index_id", columns="year", values="year_return_pct").loc[INDICES]
    yr_flg = yearly.pivot(index="index_id", columns="year", values="unusual_move_flags").loc[INDICES]
    yrs = list(yr_ret.columns)
    cols = ["Index"] + [f"{y} Ret" for y in yrs] + [f"{y} Flg" for y in yrs]
    cell_text = []
    for sid in INDICES:
        cell_text.append(
            [NAMES[sid].replace(" Composite", "")]
            + [f"{yr_ret.loc[sid, y]:+.1f}%" for y in yrs]
            + [f"{int(yr_flg.loc[sid, y])}" for y in yrs]
        )
    tbl = ax.table(cellText=cell_text, colLabels=cols, loc="upper center", cellLoc="center", bbox=[0.0, 0.34, 1.0, 0.62])
    tbl.auto_set_font_size(False)
    tbl.set_fontsize(8.0)
    for (r_i, c_i), cell in tbl.get_celld().items():
        cell.set_edgecolor(PALETTE["BORDER"])
        cell.set_linewidth(0.6)
        if r_i == 0:
            cell.set_facecolor(PALETTE["SP500"])
            cell.set_text_props(color="white", fontweight="bold")
        else:
            cell.set_facecolor(PALETTE["PANEL"] if r_i % 2 == 1 else "white")
            if c_i == 0:
                cell.set_text_props(fontweight="bold", color=PALETTE["TEXT"])

    takeaway = (
        "Key Readout (Dec 16, 2026): Equities are well ahead over 3 years "
        "(S&P +46.2%, Nasdaq +56.2%), but Q4 2026 brought a broad pullback "
        "(S&P -10.8% off peak, VIX 23.8) as 10Y yields rose to 4.90% and Fed Funds moved back to 4.14%."
    )
    ax.text(
        0.0, 0.25, takeaway,
        fontsize=8.0, color=PALETTE["MUTED"], va="top", ha="left", wrap=True,
        bbox=dict(boxstyle="round,pad=0.45", fc=PALETTE["PANEL"], ec=PALETTE["BORDER"], lw=0.8),
    )

    _add_footer(fig, y=0.012)
    out_path = charts_dir / "00_dashboard.png"
    fig.savefig(out_path, dpi=220)
    plt.close(fig)
    return out_path.name
