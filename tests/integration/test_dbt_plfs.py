"""dbt models vs Python reference implementations, and recovery of planted truth."""

import numpy as np
import pandas as pd
import pytest

from analysis.survey import ratio_estimate
from fixtures.synthetic_plfs import LAYOUT_PATH
from ingest.plfs import parse_fwf, prepare_persons, read_layout

pytestmark = pytest.mark.dbt


@pytest.fixture(scope="module")
def py_persons(built_db):
    df = parse_fwf(built_db["fixture_dir"] / "SYN_CPERV1.txt", read_layout(LAYOUT_PATH)["person"])
    df = prepare_persons(df)
    df["stratum"] = df["st"] * 1000 + df["dist"] * 10 + df["sector"]
    df["psu"] = df["fsu"]
    return df


@pytest.fixture(scope="module")
def truth(built_db):
    return pd.read_csv(built_db["fixture_dir"] / "truth_strata.csv")


def test_weighted_population_matches_planted(con, truth):
    total = con.execute("select sum(weight) from clean.clean_plfs_person").fetchone()[0]
    assert total == pytest.approx(truth["population"].sum(), rel=1e-5)


def test_sql_flags_match_python(con, py_persons):
    sql = con.execute(
        "select psu, hhno, persno, mult, weight, employed_us, in_lf_us, employed_cws, in_lf_cws,"
        " status_group from clean.clean_plfs_person order by psu, hhno, persno"
    ).df()
    py = py_persons.sort_values(["fsu", "hhno", "persno"]).reset_index(drop=True)
    np.testing.assert_allclose(sql["weight"], sql["mult"] / 100.0)
    np.testing.assert_allclose(sql["weight"], py["weight"])
    for col in ["employed_us", "in_lf_us", "employed_cws", "in_lf_cws"]:
        assert (sql[col].to_numpy() == py[col].astype(int).to_numpy()).all(), col
    assert (sql["status_group"].fillna("-") == pd.Series(py["status_group"]).fillna("-")).all()


@pytest.mark.parametrize(
    "indicator,num,den",
    [
        ("lfpr", "in_lf_us", "one"),
        ("unpaid_helper_share", "helper", "employed_us"),
    ],
)
def test_sql_estimates_match_python(con, py_persons, indicator, num, den):
    adults = py_persons[py_persons["age"] >= 15].copy()
    adults["one"] = 1
    adults["employed_us"] = adults["employed_us"].astype(int)
    adults["in_lf_us"] = adults["in_lf_us"].astype(int)
    adults["helper"] = (adults["status_group"] == "unpaid_helper").astype(int)
    py = ratio_estimate(adults, num, den, ["st", "sex"])
    sql = con.execute(
        "select cast(geo_id as int) as st, sex, estimate, se, n_unweighted"
        " from mart.mart_plfs_estimates where geo_level = 'state' and sector_grp = 'total'"
        " and basis = 'ps_ss' and indicator = ?",
        [indicator],
    ).df()
    m = py.merge(sql, on=["st", "sex"], suffixes=("_py", "_sql"))
    assert len(m) == len(py) == 10
    np.testing.assert_allclose(m["estimate_sql"], m["estimate_py"], rtol=1e-9)
    np.testing.assert_allclose(m["se_sql"], m["se_py"], rtol=1e-6)
    assert (m["n_unweighted_sql"] == m["n_unweighted_py"]).all()


def test_female_lfpr_recovers_planted_truth(con, truth):
    est = con.execute(
        "select cast(geo_id as int) as st, estimate, se from mart.mart_plfs_estimates"
        " where geo_level = 'state' and sector_grp = 'total' and sex = 2"
        " and indicator = 'lfpr' and basis = 'ps_ss'"
    ).df()
    t = (
        truth.assign(wp=truth["p_female_lf"] * truth["population"])
        .groupby("st")
        .apply(lambda g: g["wp"].sum() / g["population"].sum(), include_groups=False)
        .rename("truth")
        .reset_index()
    )
    m = est.merge(t, on="st")
    z = (m["estimate"] - m["truth"]) / m["se"]
    assert (z.abs() < 3).all(), m.assign(z=z)


def test_cws_participation_below_usual_status(con):
    """Fixture plants subsidiary work that CWS partly misses; the mart must show the gap."""
    r = (
        con.execute(
            "select basis, estimate from mart.mart_plfs_estimates where geo_level = 'national'"
            " and sector_grp = 'total' and sex = 2 and indicator = 'lfpr'"
        )
        .df()
        .set_index("basis")["estimate"]
    )
    assert r["cws"] < r["ps_ss"]


def test_heat_index_macro_matches_python(con):
    from analysis.heat import heat_index_c

    df = con.execute(
        "select tmax_c, rh_pct, heat_index_c from clean.clean_weather_cell_daily"
        " where tmax_c is not null"
    ).df()
    assert len(df) >= 990
    np.testing.assert_allclose(
        df["heat_index_c"], heat_index_c(df["tmax_c"], df["rh_pct"]), rtol=1e-9, atol=1e-9
    )
    nulls = con.execute(
        "select count(*) from clean.clean_weather_cell_daily where tmax_c is null"
    ).fetchone()[0]
    assert nulls == 5


def test_mgnrega_monthly_women_series_preserves_negative_differences_and_flags(con):
    rows = con.execute(
        "select state_code, district_code, month_num, fytd_persondays, "
        "persondays_in_month, women_persondays_in_month, women_share_of_month_persondays, "
        "flag_fytd_decrease_vs_prev_month, flag_single_snapshot, flag_pct_payments_invalid, "
        "flag_district_name_normalized, coverage_note "
        "from mart.mart_mgnrega_women_share_month order by month_num"
    ).fetchall()

    assert len(rows) == 3
    assert all(row[0] == "99" and row[1] == "9901" for row in rows)
    assert [row[2] for row in rows] == [1, 2, 3]
    assert [row[3] for row in rows] == [100.0, 90.0, 120.0]
    assert [row[4] for row in rows] == [100.0, -10.0, 30.0]
    assert [row[5] for row in rows] == [60.0, -5.0, 20.0]
    np.testing.assert_allclose([row[6] for row in rows], [0.6, 0.5, 2 / 3])
    assert rows[1][7:10] == (True, True, True)
    assert rows[2][10] is True
    assert all("not nationwide" in row[11] for row in rows)
