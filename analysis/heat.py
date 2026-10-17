"""Heat metrics. Reference implementations; the dbt macros in dbt/macros must match these."""

from __future__ import annotations

import numpy as np


def c_to_f(t_c):
    return np.asarray(t_c, dtype=float) * 9.0 / 5.0 + 32.0


def f_to_c(t_f):
    return (np.asarray(t_f, dtype=float) - 32.0) * 5.0 / 9.0


def heat_index_f(t_f, rh):
    """NWS heat index (Rothfusz regression with adjustments), inputs in °F and % RH.

    Follows https://www.wpc.ncep.noaa.gov/html/heatindex_equation.shtml:
    use the simple Steadman form; if its average with T is >= 80 °F, use Rothfusz
    with the low-humidity and high-humidity adjustments.
    """
    t = np.asarray(t_f, dtype=float)
    r = np.asarray(rh, dtype=float)
    simple = 0.5 * (t + 61.0 + (t - 68.0) * 1.2 + r * 0.094)
    roth = (
        -42.379
        + 2.04901523 * t
        + 10.14333127 * r
        - 0.22475541 * t * r
        - 0.00683783 * t * t
        - 0.05481717 * r * r
        + 0.00122874 * t * t * r
        + 0.00085282 * t * r * r
        - 0.00000199 * t * t * r * r
    )
    low_rh = (r < 13) & (t >= 80) & (t <= 112)
    adj_low = ((13 - r) / 4) * np.sqrt(np.clip((17 - np.abs(t - 95.0)) / 17, 0, None))
    high_rh = (r > 85) & (t >= 80) & (t <= 87)
    adj_high = ((r - 85) / 10) * ((87 - t) / 5)
    roth = np.where(low_rh, roth - adj_low, roth)
    roth = np.where(high_rh, roth + adj_high, roth)
    return np.where((simple + t) / 2 >= 80, roth, simple)


def heat_index_c(t_c, rh):
    """Heat index in °C from air temperature in °C and % RH."""
    return f_to_c(heat_index_f(c_to_f(t_c), rh))


def wbgt_shade_approx(t_c, t_wet_c):
    """Rough shaded WBGT: 0.7 * natural wet bulb + 0.3 * air temperature. Illustrative only."""
    return 0.7 * np.asarray(t_wet_c, dtype=float) + 0.3 * np.asarray(t_c, dtype=float)
