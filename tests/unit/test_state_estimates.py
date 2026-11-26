"""State-level PLFS indicator classification helpers and estimator tests."""

import pandas as pd
import pytest

from analysis import state_estimates as se_mod
from analysis.state_estimates import (
    _outdoor,
    _work_code,
    compute_state_estimates,
    compute_state_estimates_from_chunks,
)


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


def _make_plfs_chunk(*, cws_col: str | None = "cws") -> pd.DataFrame:
    """Build a minimal 2-PSU female 15+ PLFS chunk with principal & subsidiary workers."""
    # 6 women aged 15+ in state "08", equal weights (mult=1000 -> weight=10.0), across 2 PSUs:
    # - rows 0, 1: principal employed (11), CWS employed (11)
    # - row 2: subsidiary-only worker (pas=92, sas=21), out of LF in CWS (92)
    # - row 3: subsidiary-only worker (pas=92, sas=51), out of LF in CWS (92)
    # - row 4: unemployed (pas=81, sas="", cws=82) -> in LF under both US and CWS
    # - row 5: out of LF (pas=92, sas="", cws=92)
    # Plus 1 male row (sex=1) and 1 child row (age=10) that must be excluded.
    data: dict[str, list[str]] = {
        "sec": ["1"] * 8,
        "st": ["08"] * 8,
        "dc": ["01"] * 8,
        "strm": ["01"] * 8,
        "grp": ["01"] * 8,
        "sstrm": ["01"] * 8,
        "sss": ["1"] * 8,
        "mfsu": ["P1", "P2", "P1", "P2", "P1", "P2", "P1", "P2"],
        "nsc": ["2"] * 8,
        "sex": ["2", "2", "2", "2", "2", "2", "1", "2"],
        "age": ["25", "30", "28", "35", "22", "40", "30", "10"],
        "pas": ["11", "11", "92", "92", "81", "92", "11", "11"],
        "sas": ["", "", "21", "51", "", "", "", ""],
        "ind_pas": ["01111", "62010", "", "", "", "", "01111", "01111"],
        "ind_sas": ["", "", "01111", "41001", "", "", "", ""],
        "mult": ["1000"] * 8,
    }
    if cws_col is not None:
        data[cws_col] = ["11", "11", "92", "92", "82", "92", "11", "11"]
    return pd.DataFrame(data)


def test_state_estimates_cws_classification_and_subsidiary_gap():
    chunk = _make_plfs_chunk(cws_col="cws")
    est = compute_state_estimates_from_chunks([chunk])
    by_ind = est.set_index("indicator")

    assert set(by_ind.index) == {"lfpr", "outdoor_share", "unpaid_helper_share", "lfpr_cws"}
    # Usual status: 5 of 6 women in LF (2 principal + 2 subsidiary + 1 unemployed)
    assert by_ind.loc["lfpr", "estimate"] == pytest.approx(5.0 / 6.0)
    # Current weekly status: 3 of 6 women in LF (2 employed + 1 CWS-unemployed 82)
    assert by_ind.loc["lfpr_cws", "estimate"] == pytest.approx(3.0 / 6.0)
    assert by_ind.loc["lfpr_cws", "estimate"] <= by_ind.loc["lfpr", "estimate"]
    assert by_ind.loc["lfpr_cws", "estimate"] < by_ind.loc["lfpr", "estimate"]
    assert by_ind.loc["lfpr_cws", "n_unweighted"] == 6
    assert by_ind.loc["lfpr_cws", "se"] >= 0.0


def test_state_estimates_supports_acws_and_omits_when_absent(monkeypatch):
    acws_chunk = _make_plfs_chunk(cws_col="acws")
    monkeypatch.setattr(
        se_mod,
        "iter_plfs_person_csv",
        lambda _path, chunksize=100_000: [acws_chunk],
    )
    est_acws = compute_state_estimates("ignored.csv")
    by_ind = est_acws.set_index("indicator")
    assert "lfpr_cws" in by_ind.index
    assert by_ind.loc["lfpr_cws", "estimate"] == pytest.approx(0.5)
    assert by_ind.loc["lfpr_cws", "estimate"] <= by_ind.loc["lfpr", "estimate"]

    no_cws_chunk = _make_plfs_chunk(cws_col=None)
    est_no_cws = compute_state_estimates_from_chunks([no_cws_chunk])
    assert set(est_no_cws["indicator"]) == {"lfpr", "outdoor_share", "unpaid_helper_share"}
