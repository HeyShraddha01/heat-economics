"""Population-weighted weather aggregation + indicators (synthetic)."""

import pandas as pd
import pytest

from analysis.weather import (
    population_weighted_daily,
    state_year_indicators,
    warm_night_baseline,
)


def _cell_day():
    # two cells, two dates; cell A is hotter, cell B cooler; equal days
    return pd.DataFrame(
        {
            "cell_id": ["A", "A", "B", "B", "A", "A", "B", "B"],
            "obs_date": pd.to_datetime(["2020-01-01"] * 4 + ["2020-01-02"] * 4),
            "tmax_c": [40.0, 40.0, 30.0, 30.0, 42.0, 42.0, 31.0, 31.0],
            "tmin_c": [26.0, 26.0, 20.0, 20.0, 27.0, 27.0, 21.0, 21.0],
            "rh_pct": [50.0] * 8,
            "heat_index_c": [45.0, 45.0, 32.0, 32.0, 47.0, 47.0, 33.0, 33.0],
        }
    )


def _weight():
    return pd.DataFrame(
        {
            "cell_id": ["A", "B"],
            "state": ["S1", "S1"],
            "population": [2.0, 1.0],
        }
    )


def test_population_weighted_daily():
    out = population_weighted_daily(_cell_day(), _weight())
    # cell A weight 2/3, cell B 1/3 -> day1 tmax = (40*2 + 30*1)/3 = 36.667
    d1 = out[out["obs_date"] == pd.Timestamp("2020-01-01")]
    assert d1["tmax_c"].iloc[0] == pytest.approx((40 * 2 + 30) / 3)


def test_state_year_indicators():
    daily = population_weighted_daily(_cell_day(), _weight())
    ind = state_year_indicators(daily, warm_night_threshold=25.0)
    assert ind.iloc[0]["state"] == "S1"
    assert ind.iloc[0]["year"] == 2020
    assert ind.iloc[0]["heat_days"] == 1  # day1 weighted HI 40.67 < 41, day2 42.33 >= 41


def test_warm_night_baseline():
    daily = population_weighted_daily(_cell_day(), _weight())
    base = warm_night_baseline(daily, (2020, 2020))
    # Tmin values are 26,27 for A and 20,21 for B weighted; 90th pct > 0
    assert base.iloc[0]["warm_night_threshold"] > 0
