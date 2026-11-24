"""dbt clean/mart 2025 models vs the Python reference, on the official-shaped fixture."""

import numpy as np
import pytest

from analysis.survey import ratio_estimate
from fixtures.synthetic_plfs import generate_official
from ingest.plfs_official import prepare_official_persons

pytestmark = pytest.mark.dbt


@pytest.fixture(scope="module")
def py_persons():
    persons, truth = generate_official(seed=1)
    p = prepare_official_persons(persons)
    return p, truth


def test_clean_aggregates_match_python(con, py_persons):
    p, _ = py_persons
    py = p.copy()
    py["adult"] = py["age"] >= 15
    sql = con.execute(
        "select count(*) as n, sum(weight) as w, "
        "sum(employed_us) as emp_us, sum(in_lf_us) as lf_us, "
        "sum(employed_cws) as emp_cws, sum(in_lf_cws) as lf_cws, "
        "sum(outdoor_work) as outdoor, sum(weight) filter (where age >= 15) as w_adult "
        "from clean.clean_plfs_person_2025"
    ).df()
    assert sql["n"].iloc[0] == len(py)
    assert sql["w"].iloc[0] == pytest.approx(float(py["weight"].sum()), rel=1e-9)
    assert sql["emp_us"].iloc[0] == int(py["employed_us"].sum())
    assert sql["lf_us"].iloc[0] == int(py["in_lf_us"].sum())
    assert sql["emp_cws"].iloc[0] == int(py["employed_cws"].sum())
    assert sql["lf_cws"].iloc[0] == int(py["in_lf_cws"].sum())
    assert sql["outdoor"].iloc[0] == int(py["outdoor_work"].sum())
    assert sql["w_adult"].iloc[0] == pytest.approx(
        float(py.loc[py["adult"], "weight"].sum()), rel=1e-9
    )


def test_clean_weights_positive_and_finite(con):
    r = con.execute(
        "select count(*) from clean.clean_plfs_person_2025 where weight <= 0 or weight is null"
    ).fetchone()[0]
    assert r == 0


def test_state_estimates_match_python(con, py_persons):
    p, _ = py_persons
    adults = p[p["age"] >= 15].copy()
    adults["one"] = 1
    adults["lf"] = adults["in_lf_us"].astype(int)
    adults["helper"] = (adults["status_group"] == "unpaid_helper").astype(int)
    indicators = [("lfpr", "lf", "one"), ("unpaid_helper_share", "helper", "employed_us")]
    for indicator, num, den in indicators:
        py = ratio_estimate(
            adults,
            num,
            den,
            ["st", "sex"],
            strata="var_stratum",
            psu="psu",
            weight="weight",
            n_column="nsc",
        )
        sql = con.execute(
            "select geo_id as st, sex, estimate, se, n_unweighted "
            "from mart.mart_plfs_estimates_2025 "
            "where geo_level = 'state' and sector_grp = 'total' and basis = 'ps_ss' "
            "and indicator = ? order by st, sex",
            [indicator],
        ).df()
        py = py.rename(columns={"st": "st"})[["st", "sex", "estimate", "se", "n_unweighted"]]
        py["st"] = py["st"].astype(str)
        sql = sql.astype({"st": str, "sex": "int64"})
        m = py.merge(sql, on=["st", "sex"], suffixes=("_py", "_sql"))
        assert len(m) == len(py), indicator
        np.testing.assert_allclose(m["estimate_sql"], m["estimate_py"], rtol=1e-9)
        np.testing.assert_allclose(m["se_sql"], m["se_py"], rtol=1e-6)
        assert (m["n_unweighted_sql"].to_numpy() == m["n_unweighted_py"].to_numpy()).all()


def test_state_female_lfpr_recovers_planted_truth(con, py_persons):
    _, truth = py_persons
    est = con.execute(
        "select geo_id as st, estimate, se from mart.mart_plfs_estimates_2025 "
        "where geo_level = 'state' and sector_grp = 'total' and sex = 2 "
        "and indicator = 'lfpr' and basis = 'ps_ss'"
    ).df()
    t = (
        truth.assign(wp=truth["p_female_lf"] * truth["population"])
        .groupby("st")
        .apply(lambda g: g["wp"].sum() / g["population"].sum(), include_groups=False)
        .rename("truth")
        .reset_index()
    )
    m = est.merge(t, left_on="st", right_on="st")
    z = (m["estimate"] - m["truth"]) / m["se"]
    assert (z.abs() < 3).all(), m.assign(z=z)


def test_geo_levels_present_and_district_design_valid(con):
    levels = {
        row[0]
        for row in con.execute(
            "select distinct geo_level from mart.mart_plfs_estimates_2025"
        ).fetchall()
    }
    assert levels == {"district", "nss_region", "state", "national"}
    # The fixture plants district basic strata ('D' prefix) for every district.
    bad = con.execute(
        "select count(*) from mart.mart_plfs_estimates_2025 "
        "where geo_level = 'district' and district_design_valid <> 1"
    ).fetchone()[0]
    assert bad == 0
