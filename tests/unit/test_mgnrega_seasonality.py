"""Unit tests for MGNREGA peak-vs-baseline seasonality analysis (RQ4 / H2)."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from analysis.mgnrega_seasonality import (
    DESCRIPTIVE_CAVEAT,
    compare_peak_vs_baseline,
    join_mgnrega_with_heat,
)
from tools import build_mgnrega_seasonality


def _make_mgnrega_df(
    n_districts: int = 30,
    *,
    base_share: float = 0.50,
    shift_pp: float = 6.0,
    persondays_ratio: float = 1.5,
    noise_pp: float = 0.5,
    seed: int = 7,
) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rows: list[dict] = []
    for d in range(n_districts):
        st = f"{(d % 5) + 1:02d}"
        dc = f"{st}{d:02d}"
        d_shift = (shift_pp + (rng.normal(0.0, noise_pp) if noise_pp > 0 else 0.0)) / 100.0
        for m in (1, 2, 3):
            pd_val = 10_000.0
            share = base_share
            rows.append(
                {
                    "state_code": st,
                    "district_code": dc,
                    "month_num": m,
                    "persondays_in_month": pd_val,
                    "women_persondays_in_month": pd_val * share,
                    "women_share_of_month_persondays": share,
                    "flag_fytd_decrease_vs_prev_month": False,
                }
            )
        for m in (4, 5, 6):
            pd_val = 10_000.0 * persondays_ratio
            share = float(np.clip(base_share + d_shift, 0.05, 0.95))
            rows.append(
                {
                    "state_code": st,
                    "district_code": dc,
                    "month_num": m,
                    "persondays_in_month": pd_val,
                    "women_persondays_in_month": pd_val * share,
                    "women_share_of_month_persondays": share,
                    "flag_fytd_decrease_vs_prev_month": False,
                }
            )
    return pd.DataFrame(rows)


def test_compare_peak_vs_baseline_recovers_shift_and_ratio():
    df = _make_mgnrega_df(n_districts=40, shift_pp=6.0, persondays_ratio=1.5, noise_pp=0.3)
    res = compare_peak_vs_baseline(df, n_boot=500, seed=0)

    assert res["n_districts_paired"] == 40
    assert res["n_rows_excluded"] == 0
    assert res["median_women_share_diff_pp"] == pytest.approx(6.0, abs=0.3)
    assert res["ci95_lo_pp"] > 0.0
    assert res["ci95_lo_pp"] <= res["median_women_share_diff_pp"] <= res["ci95_hi_pp"]
    assert res["median_persondays_ratio"] == pytest.approx(1.5, abs=1e-6)
    assert res["ratio_ci95_lo"] <= res["median_persondays_ratio"] <= res["ratio_ci95_hi"]
    assert res["verdict"] == "higher_in_peak"
    assert res["caveat"] == DESCRIPTIVE_CAVEAT


def test_compare_peak_vs_baseline_bootstrap_reproducible():
    df = _make_mgnrega_df(n_districts=25, shift_pp=4.0, noise_pp=2.0, seed=11)
    first = compare_peak_vs_baseline(df, n_boot=400, seed=42)
    second = compare_peak_vs_baseline(df, n_boot=400, seed=42)
    assert first == second


def test_compare_peak_vs_baseline_excludes_fytd_decreases_and_nonpositive():
    df = _make_mgnrega_df(n_districts=20, shift_pp=5.0, noise_pp=0.0)
    bad_rows = pd.DataFrame(
        [
            {
                "state_code": "01",
                "district_code": "0100",
                "month_num": 4,
                "persondays_in_month": -5000.0,
                "women_persondays_in_month": -2000.0,
                "women_share_of_month_persondays": 0.40,
                "flag_fytd_decrease_vs_prev_month": True,
            },
            {
                "state_code": "01",
                "district_code": "0100",
                "month_num": 5,
                "persondays_in_month": 50_000.0,
                "women_persondays_in_month": 5_000.0,
                "women_share_of_month_persondays": 0.10,
                "flag_fytd_decrease_vs_prev_month": True,
            },
            {
                "state_code": "02",
                "district_code": "0201",
                "month_num": 6,
                "persondays_in_month": 0.0,
                "women_persondays_in_month": 0.0,
                "women_share_of_month_persondays": np.nan,
                "flag_fytd_decrease_vs_prev_month": False,
            },
        ]
    )
    combined = pd.concat([df, bad_rows], ignore_index=True)
    res = compare_peak_vs_baseline(combined, n_boot=300, seed=0)

    assert res["n_rows_excluded"] == 3
    assert res["n_districts_paired"] == 20
    assert res["median_women_share_diff_pp"] == pytest.approx(5.0, abs=1e-6)


def test_compare_peak_vs_baseline_flat_data_is_null_within_ci():
    df = _make_mgnrega_df(n_districts=20, shift_pp=0.0, persondays_ratio=1.0, noise_pp=0.0)
    res = compare_peak_vs_baseline(df, n_boot=300, seed=0)

    assert res["median_women_share_diff_pp"] == pytest.approx(0.0)
    assert res["ci95_lo_pp"] == pytest.approx(0.0)
    assert res["ci95_hi_pp"] == pytest.approx(0.0)
    assert res["verdict"] == "null_within_ci"


def test_compare_peak_vs_baseline_lower_in_peak_verdict():
    df = _make_mgnrega_df(n_districts=25, shift_pp=-4.5, noise_pp=0.3)
    res = compare_peak_vs_baseline(df, n_boot=300, seed=0)

    assert res["ci95_hi_pp"] < 0.0
    assert res["verdict"] == "lower_in_peak"


def test_join_mgnrega_with_heat_does_not_invent_missing_districts():
    mgnrega = pd.DataFrame(
        {
            "district_key": ["0801", "0801", "0802"],
            "year": [2025, 2025, 2025],
            "month_num": [4, 5, 4],
            "women_share_of_month_persondays": [0.55, 0.58, 0.60],
        }
    )
    weather = pd.DataFrame(
        {
            "district_key": ["0801", "0801", "0899"],
            "year": [2025, 2025, 2025],
            "month_num": [4, 5, 4],
            "heat_days": [12, 22, 18],
        }
    )
    joined = join_mgnrega_with_heat(mgnrega, weather)
    assert list(joined["district_key"]) == ["0801", "0801"]
    assert list(joined["heat_days"]) == [12, 22]


def test_build_mgnrega_seasonality_cli_missing_db_exits_gracefully(tmp_path, capsys):
    missing_db = tmp_path / "does_not_exist.duckdb"
    rc = build_mgnrega_seasonality.main(["--mgnrega-db", str(missing_db)])
    captured = capsys.readouterr()
    assert rc == 0
    assert "not found" in captured.err.lower()
