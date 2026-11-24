"""Module A climate/electricity reference computations.

Thresholds and definitions follow docs/thesis_outline.md (Section 5.3-5.4):
- Heat day: heat index >= 41 degC.
- Warm night: Tmin above the 1991-2020 climatological 90th percentile, with a
  25 degC sensitivity alternative.
- Trend: OLS slope of annual means, 2010 onward.
- Demand-temperature: a hinge/threshold model ``demand = a + b * max(T - tau, 0)``
  with tau grid-searched over 18..34 degC.

These are pure, dependency-free reference implementations that the dbt marts must
match once the geographic (population-weight) layer is in place.
"""

from __future__ import annotations

import numpy as np

HEAT_DAY_HI_THRESHOLD = 41.0
WARM_NIGHT_SENSITIVITY_C = 25.0
TAU_GRID = np.arange(18.0, 35.0, 1.0)


def count_heat_days(heat_index: np.ndarray, threshold: float = HEAT_DAY_HI_THRESHOLD) -> int:
    """Number of days with heat index >= threshold (default 41 degC)."""
    return int((np.asarray(heat_index, dtype=float) >= threshold).sum())


def climatological_percentile(values: np.ndarray, q: float = 90.0) -> float:
    """The q-th percentile of a baseline series (e.g. 1991-2020 daily Tmin)."""
    return float(np.percentile(np.asarray(values, dtype=float), q))


def count_warm_nights(tmin: np.ndarray, threshold: float) -> int:
    """Number of nights with Tmin above `threshold` (climatological or 25 degC)."""
    return int((np.asarray(tmin, dtype=float) >= threshold).sum())


def ols_trend(x: np.ndarray, y: np.ndarray) -> tuple[float, float]:
    """OLS slope and intercept of y on x (slope = per-unit trend)."""
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    slope, intercept = np.polyfit(x, y, 1)
    return float(slope), float(intercept)


def threshold_model(
    t: np.ndarray,
    demand: np.ndarray,
    taus: np.ndarray | None = None,
) -> dict:
    """Fit ``demand = a + b * max(T - tau, 0)`` by grid-searching tau for min RSS.

    Returns the best tau, slope b (MW per degC above tau), intercept a, and RSS.
    """
    t = np.asarray(t, dtype=float)
    demand = np.asarray(demand, dtype=float)
    taus = np.asarray(taus if taus is not None else TAU_GRID, dtype=float)

    best: dict = {"tau": np.nan, "slope": np.nan, "intercept": np.nan, "rss": np.inf}
    for tau in taus:
        hinge = np.maximum(t - tau, 0.0)
        design = np.column_stack([np.ones_like(t), hinge])
        coef, *_ = np.linalg.lstsq(design, demand, rcond=None)
        resid = demand - design @ coef
        rss = float(resid @ resid)
        if rss < best["rss"]:
            best = {
                "tau": float(tau),
                "slope": float(coef[1]),
                "intercept": float(coef[0]),
                "rss": rss,
            }
    return best


def night_sensitivity(
    evening_peak: np.ndarray, tmin: np.ndarray, taus: np.ndarray | None = None
) -> dict:
    """Hinge model of evening-peak demand on Tmin (night-time sensitivity)."""
    return threshold_model(tmin, evening_peak, taus)
