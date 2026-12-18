import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import pipeline as pl  # noqa: E402


@pytest.fixture(scope="module")
def data():
    pl.fetch_raw()
    wide = pl.load_raw()
    cleaned, log = pl.clean(wide)
    long = pl.compute_metrics(cleaned)
    long, _ = pl.add_vol_regimes(long)
    return wide, cleaned, log, long


def test_raw_files_present():
    for sid in pl.SERIES:
        assert (pl.RAW / f"{sid}.csv").exists()


def test_cleaning_drops_holidays_and_logs_count(data):
    _, cleaned, log, _ = data
    assert log["holiday_rows_dropped"] == len(log["holiday_dates_dropped"]) > 0
    assert not cleaned[pl.INDICES].isna().any().any()
    # no holiday date survives
    assert not set(pd.to_datetime(log["holiday_dates_dropped"])) & set(cleaned.index)


def test_common_end_date_all_series_present(data):
    _, cleaned, log, _ = data
    assert cleaned.index.max() == pd.Timestamp(log["common_end_date"])
    assert cleaned.iloc[-1].notna().all()
    assert (cleaned.index.day_of_week < 5).all()


def test_daily_return_matches_close_ratio(data):
    _, cleaned, _, long = data
    g = long[long.index_id == "SP500"].sort_values("date")
    expected = cleaned["SP500"].pct_change().reindex(g.date).values
    np.testing.assert_allclose(g.daily_return.values, expected, rtol=1e-10)


def test_moving_averages_are_full_windows_and_correct(data):
    _, cleaned, _, long = data
    assert long[["ma20", "ma50"]].notna().all().all()
    g = long[long.index_id == "DJIA"].sort_values("date")
    last = g.date.iloc[-1]
    manual = cleaned["DJIA"].loc[:last].iloc[-50:].mean()
    assert g.ma50.iloc[-1] == pytest.approx(manual)


def test_drawdown_non_positive_and_zero_at_peaks(data):
    *_, long = data
    assert (long.drawdown <= 1e-12).all()
    assert np.allclose(long.drawdown, long.close / long.running_peak - 1)


def test_unusual_flag_definition(data):
    *_, long = data
    recomputed = (long.daily_return.abs() > pl.FLAG_MULT * long.flag_threshold / pl.FLAG_MULT).astype(int)
    assert (recomputed == long.unusual_move).all()
    assert long.unusual_move.isin([0, 1]).all()


def test_flag_threshold_has_no_lookahead(data):
    _, cleaned, _, long = data
    g = long[long.index_id == "NASDAQCOM"].sort_values("date").reset_index(drop=True)
    ret = cleaned["NASDAQCOM"].pct_change()
    d = g.date.iloc[100]
    prior = ret.loc[:d].iloc[-21:-1]  # 20 returns before day d
    assert g.flag_threshold.iloc[100] == pytest.approx(2 * prior.std())


def test_star_schema_keys_unique_and_joinable(data):
    *_, long = data
    dim_date, dim_index = pl.build_dimensions(long)
    assert dim_date.date_key.is_unique and dim_index.index_id.is_unique
    assert not long.duplicated(["date_key", "index_id"]).any()
    assert set(long.date_key) <= set(dim_date.date_key)
    assert set(long.index_id) <= set(dim_index.index_id)
    assert len(long) == len(dim_date) * len(dim_index)


def test_sql_queries_run_and_reconcile(data):
    *_, long = data
    dim_date, dim_index = pl.build_dimensions(long)
    res = pl.run_sql(long, dim_date, dim_index)
    assert len(res) >= 4
    q2 = res["q2_unusual_moves_by_year"]
    assert int(q2.unusual_moves.sum()) == int(long.unusual_move.sum())
    yearly = pl.yearly_summary(long)
    q1 = res["q1_yearly_returns"].merge(dim_index, on="index_name")
    m = q1.merge(yearly, on=["index_id", "year"])
    np.testing.assert_allclose(m.year_return_pct_x, m.year_return_pct_y, atol=0.01)


def test_rates_aligned_and_filled(data):
    _, cleaned, log, _ = data
    assert cleaned[["DGS10", "DFF"]].notna().all().all()
    assert (cleaned.index.day_of_week < 5).all()  # DFF weekend rows did not add dates
    assert log["rate_values_forward_filled"]["DFF"] == 0


def test_vol_regimes_partition_trading_days(data):
    *_, long = data
    long2, cuts = pl.add_vol_regimes(long)
    assert cuts["low_medium_cut"] < cuts["medium_high_cut"]
    reg = pl.regime_summary(long2)
    for sid in pl.INDICES:
        assert reg[reg.index_id == sid].trading_days.sum() == (long.index_id == sid).sum()
    assert set(long2.vol_regime) == set(cuts["labels"])


def test_year_returns_chain_to_total(data):
    *_, long = data
    yearly = pl.yearly_summary(long)
    period = pl.period_summary(long)
    for sid in pl.INDICES:
        chained = (1 + yearly[yearly.index_id == sid].year_return_pct / 100).prod() - 1
        total = period[period.index_id == sid].total_return_pct.iloc[0] / 100
        assert chained == pytest.approx(total, abs=2e-4)


def test_analysis_window_starts_2024(data):
    *_, long = data
    assert long.date.min() >= pd.Timestamp("2024-01-01")
    assert long.date.min().year == 2024
