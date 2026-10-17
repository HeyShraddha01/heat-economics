import numpy as np
import pytest

from ingest.plfs import (
    classify_cws,
    classify_usual_status,
    final_weight,
    work_status_group,
)


def test_weight_full_sample():
    assert final_weight(500_000, 8, 8, 1) == pytest.approx(5_000.0)


def test_weight_single_subsample_halves():
    assert final_weight(500_000, 4, 8, 1) == pytest.approx(2_500.0)


def test_weight_divides_by_quarters():
    assert final_weight(400_000, 8, 8, 4) == pytest.approx(1_000.0)


def test_weight_rejects_zero_quarters():
    with pytest.raises(ValueError):
        final_weight(1, 1, 1, 0)


# (ps, ss, employed, in_labour_force)
US_CASES = [
    (11, None, True, True),
    (12, None, True, True),
    (21, None, True, True),
    (31, None, True, True),
    (41, None, True, True),
    (51, None, True, True),
    (81, None, False, True),
    (81, 21, True, True),  # unemployed principal, subsidiary work -> employed
    (91, 21, True, True),  # student with subsidiary unpaid help -> employed
    (92, 11, True, True),
    (93, 51, True, True),
    (92, None, False, False),
    (95, None, False, False),
    (99, None, False, False),
    (92, 81, False, False),  # subsidiary 81 is not work
]


@pytest.mark.parametrize("ps,ss,emp,lf", US_CASES)
def test_usual_status(ps, ss, emp, lf):
    e, l_ = classify_usual_status([ps], [ss])
    assert (bool(e[0]), bool(l_[0])) == (emp, lf)


@pytest.mark.parametrize(
    "cws,emp,lf",
    [
        (11, True, True),
        (42, True, True),
        (61, True, True),
        (72, True, True),
        (81, False, True),
        (82, False, True),
        (91, False, False),
        (98, False, False),
    ],
)
def test_cws(cws, emp, lf):
    e, l_ = classify_cws([cws])
    assert (bool(e[0]), bool(l_[0])) == (emp, lf)


def test_status_group_prefers_principal():
    groups = work_status_group([21, 92, 92], [None, 51, None])
    assert list(groups[:2]) == ["unpaid_helper", "casual"]
    assert groups[2] is None or (isinstance(groups[2], float) and np.isnan(groups[2]))
