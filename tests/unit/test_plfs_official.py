"""Official PLFS 2025 classification + design-based variance (Python reference).

These tests exercise the official Schedule 10.4 person-CSV path on synthetic
official-shaped data only; no microdata is read.
"""

import numpy as np
import pandas as pd
import pytest

from analysis.survey import ratio_estimate
from fixtures.synthetic_plfs import generate_official
from ingest.plfs_official import design_cell, prepare_official_persons


def _frame(**overrides) -> pd.DataFrame:
    base = {
        "sec": "1",
        "st": "01",
        "dc": "01",
        "nss_reg": "081",
        "bstrm": "D0101",
        "strm": "001",
        "grp": "1",
        "sstrm": "01",
        "mfsu": "00001",
        "sss": "1",
        "ssu": "01",
        "srl": "01",
        "sex": "2",
        "age": "40",
        "pas": "11",
        "sas": "",
        "acws": "11",
        "ind_pas": "01111",
        "ind_sas": "",
        "nsc": "4",
        "zst": "80",
        "caph": "20",
        "smallh": "4",
        "totalsd": "1",
        "mult": "10000",
    }
    base.update(overrides)
    return pd.DataFrame([base]).astype("string")


def test_weight_is_mult_over_100():
    p = prepare_official_persons(_frame(mult="10000"))
    assert p["weight"].iloc[0] == pytest.approx(100.0)


def test_usual_status_principal_work():
    p = prepare_official_persons(_frame(pas="11", acws="11", ind_pas="01111"))
    assert p["employed_us"].iloc[0] == 1
    assert p["in_lf_us"].iloc[0] == 1
    assert p["status_group"].iloc[0] == "own_account"
    assert p["outdoor_work"].iloc[0] == 1  # NIC 01 -> agriculture


def test_usual_status_subsidiary_work():
    p = prepare_official_persons(_frame(pas="92", sas="21", acws="92", ind_pas="", ind_sas="01000"))
    assert p["employed_us"].iloc[0] == 1
    assert p["status_group"].iloc[0] == "unpaid_helper"
    assert p["outdoor_work"].iloc[0] == 1


def test_usual_status_unemployed():
    p = prepare_official_persons(_frame(pas="81", sas="", acws="81"))
    assert p["employed_us"].iloc[0] == 0
    assert p["in_lf_us"].iloc[0] == 1
    assert p["in_lf_cws"].iloc[0] == 1


def test_not_in_labour_force():
    p = prepare_official_persons(_frame(pas="91", sas="", acws="91"))
    assert p["employed_us"].iloc[0] == 0
    assert p["in_lf_us"].iloc[0] == 0
    assert p["in_lf_cws"].iloc[0] == 0


def test_blank_sas_treated_as_none():
    p = prepare_official_persons(_frame(pas="91", sas="", acws="91"))
    assert p["employed_us"].iloc[0] == 0


def test_design_cell_shape():
    p = prepare_official_persons(_frame())
    assert p["var_stratum"].iloc[0] == "1|01|001|1|01|1"
    assert p["psu"].iloc[0] == "00001"
    assert p["nsc"].iloc[0] == 4


def test_design_cell_uses_original_string_codes():
    raw = _frame(sec="1", st="01", strm="001", grp="1", sstrm="01", sss="1")
    assert design_cell(raw).iloc[0] == "1|01|001|1|01|1"


def _state_female_lfpr(seed: int, n_fsu: int = 6):
    persons, truth = generate_official(seed=seed, n_fsu_per_cell=n_fsu)
    p = prepare_official_persons(persons)
    p = p[(p["sex"] == 2) & (p["age"] >= 15)].copy()
    p["one"] = 1
    p["lf"] = p["in_lf_us"].astype(int)
    est = ratio_estimate(
        p,
        "lf",
        "one",
        ["st"],
        strata="var_stratum",
        psu="psu",
        weight="weight",
        n_column="nsc",
    )
    t = (
        truth.assign(wp=truth["p_female_lf"] * truth["population"])
        .groupby("st")
        .apply(lambda g: g["wp"].sum() / g["population"].sum(), include_groups=False)
        .rename("truth")
        .reset_index()
    )
    return est.merge(t, on="st")


def test_nsc_used_for_fpc():
    # With nsc equal to the count of FSUs per cell the FPC is n/(n-1); verify the
    # estimator still recovers planted truth within 3 SE for a fixed seed.
    m = _state_female_lfpr(seed=1)
    z = (m["estimate"] - m["truth"]) / m["se"]
    assert (z.abs() < 3).all()


@pytest.mark.slow
def test_confidence_interval_coverage_official():
    # With few FSUs per cell the empirical coverage sits slightly below the nominal
    # 95% (small-cluster effect under a normal quantile); assert a lenient band.
    hits = []
    for seed in range(150):
        m = _state_female_lfpr(seed)
        hits.extend(((m["estimate"] - m["truth"]).abs() <= 1.96 * m["se"]).tolist())
    coverage = float(np.mean(hits))
    assert 0.90 <= coverage <= 0.98, coverage
