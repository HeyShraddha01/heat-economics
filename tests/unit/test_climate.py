"""Module A reference computations: heat days, warm nights, trends, threshold model."""

import numpy as np
import pytest

from analysis.climate import (
    climatological_percentile,
    count_heat_days,
    count_warm_nights,
    night_sensitivity,
    ols_trend,
    threshold_model,
)


def test_count_heat_days():
    hi = np.array([38.0, 41.0, 42.5, 40.9, 41.1])
    assert count_heat_days(hi) == 3  # 41.0, 42.5, 41.1


def test_climatological_percentile():
    v = np.arange(1, 101)  # 90th percentile of 1..100 is 90.1
    assert climatological_percentile(v, 90) == pytest.approx(90.1)


def test_count_warm_nights():
    tmin = np.array([20.0, 25.0, 26.0, 24.9])
    assert count_warm_nights(tmin, 25.0) == 2


def test_ols_trend_recovers_known_slope():
    x = np.arange(10)
    y = 2.0 * x + 1.0
    slope, intercept = ols_trend(x, y)
    assert slope == pytest.approx(2.0)
    assert intercept == pytest.approx(1.0)


def test_threshold_model_recovers_hinge():
    # demand = 100 + 8 * max(T - 25, 0), T in [15, 40]
    rng = np.random.default_rng(0)
    t = rng.uniform(15, 40, 400)
    demand = 100.0 + 8.0 * np.maximum(t - 25.0, 0.0)
    best = threshold_model(t, demand)
    assert best["tau"] == pytest.approx(25.0, abs=1.0)
    assert best["slope"] == pytest.approx(8.0, abs=0.1)
    assert best["intercept"] == pytest.approx(100.0, abs=1.0)
    assert best["rss"] < 1e-6


def test_night_sensitivity_uses_tmin():
    rng = np.random.default_rng(1)
    tmin = rng.uniform(15, 35, 300)
    peak = 50.0 + 3.0 * np.maximum(tmin - 25.0, 0.0)
    best = night_sensitivity(peak, tmin)
    assert best["slope"] == pytest.approx(3.0, abs=0.2)
