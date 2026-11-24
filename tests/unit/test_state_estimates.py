"""State-level PLFS indicator classification helpers (pure functions)."""

import pandas as pd

from analysis.state_estimates import _outdoor, _work_code


def test_work_code_principal_then_subsidiary():
    ps = pd.Series([11, 81, 81, 99, 41], dtype="Int64")
    ss = pd.Series([0, 21, 0, 51, 0], dtype="Int64")
    wc = _work_code(ps, ss).to_numpy()
    # principal work code used directly
    assert wc[0] == 11
    # principal 81 (unemployed) + subsidiary work -> subsidiary code
    assert wc[1] == 21
    # principal 81 + subsidiary not work -> no work
    assert pd.isna(wc[2])
    # principal 99 (non-work) + subsidiary 51 -> subsidiary code
    assert wc[3] == 51
    assert wc[4] == 41


def test_outdoor_agriculture_construction_casual():
    # work_code present, industry division via ind_pas when principal is work
    ps = pd.Series([11, 11, 31, 41, 31], dtype="Int64")
    ss = pd.Series([0, 0, 0, 0, 0], dtype="Int64")
    ind_pas = pd.Series(["01111", "41001", "62010", "96010", "52010"])
    ind_sas = pd.Series([""] * 5)
    wc = _work_code(ps, ss)
    out = _outdoor(wc, ps, ind_pas, ind_sas)
    # NIC 01 agriculture -> outdoor
    assert out[0]
    # NIC 41 construction -> outdoor
    assert out[1]
    # NIC 62 services -> not outdoor
    assert not out[2]
    # casual labour (work code 41) -> outdoor regardless of industry
    assert out[3]
    # NIC 52 retail, regular -> not outdoor
    assert not out[4]


def test_outdoor_uses_subsidiary_industry_when_principal_nonwork():
    ps = pd.Series([92], dtype="Int64")  # domestic duties only
    ss = pd.Series([51], dtype="Int64")  # subsidiary casual
    ind_pas = pd.Series([""])
    ind_sas = pd.Series(["01000"])  # subsidiary agriculture
    wc = _work_code(ps, ss)
    out = _outdoor(wc, ps, ind_pas, ind_sas)
    assert out[0]
