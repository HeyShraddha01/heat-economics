import numpy as np
import pytest

from analysis.heat import c_to_f, f_to_c, heat_index_f

# Values read from the NWS heat index chart (°F).
NWS_CHART = [
    (90, 70, 106),
    (96, 50, 108),
    (100, 40, 109),
    (86, 90, 105),
    (104, 30, 110),
    (80, 40, 80),
]


@pytest.mark.parametrize("t,rh,expected", NWS_CHART)
def test_matches_nws_chart(t, rh, expected):
    assert heat_index_f(t, rh) == pytest.approx(expected, abs=1.5)


def test_simple_formula_below_80f():
    # Below the threshold the Steadman simple form applies and HI stays near T.
    assert heat_index_f(70, 50) == pytest.approx(0.5 * (70 + 61 + 2 * 1.2 + 50 * 0.094))


def test_low_humidity_adjustment_lowers_index():
    t, rh = 100.0, 8.0
    roth_unadjusted = (
        -42.379
        + 2.04901523 * t
        + 10.14333127 * rh
        - 0.22475541 * t * rh
        - 0.00683783 * t * t
        - 0.05481717 * rh * rh
        + 0.00122874 * t * t * rh
        + 0.00085282 * t * rh * rh
        - 0.00000199 * t * t * rh * rh
    )
    assert heat_index_f(t, rh) < roth_unadjusted


def test_high_humidity_adjustment_raises_index():
    t, rh = 84.0, 95.0
    hi = heat_index_f(t, rh)
    assert hi > heat_index_f(t, 85.0)


def test_unit_roundtrip():
    x = np.array([-10.0, 0.0, 37.5])
    np.testing.assert_allclose(f_to_c(c_to_f(x)), x)
