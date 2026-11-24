"""Opt-in integrity and consolidation checks for NASA POWER 2026 Q1 responses."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

import duckdb
import pytest

pytestmark = pytest.mark.local_data


def test_nasa_power_q1_responses_and_append_are_complete():
    if os.environ.get("RUN_POWER_LOCAL_VALIDATION") != "1":
        pytest.skip("Set RUN_POWER_LOCAL_VALIDATION=1 to validate acquired POWER files")

    root = Path("data/raw/nasa_power")
    increment = json.loads((root / "acquisition_2026_q1_manifest.json").read_text())
    assert increment["expected_requests"] == increment["verified_requests"] == 55
    assert increment["expected_dates_per_feature"] == 90
    assert len(increment["files"]) == 55

    for entry in increment["files"]:
        path = root / entry["path"]
        assert path.is_file()
        assert path.stat().st_size == entry["bytes"]
        assert hashlib.file_digest(path.open("rb"), "sha256").hexdigest() == entry["sha256"]
        assert entry["source_observations"] == entry["source_features"] * 90

    response_manifest = json.loads((root / "response_validation_manifest.json").read_text())
    assert response_manifest["acquisition"]["expected_responses"] == 935
    assert response_manifest["acquisition"]["verified_responses"] == 935
    assert response_manifest["checks"]["q1_2026_responses"] == 55
    assert response_manifest["checks"]["q1_2026_observation_dates"] == 90
    assert response_manifest["checks"]["preserved_minus_999_values"] == 10

    with duckdb.connect("data/power_analytics.duckdb", read_only=True) as con:
        all_period = con.execute(
            """select count(*), min(obs_date), max(obs_date), count(distinct cell_id),
                      count(distinct obs_date),
                      count(*) - count(distinct (cell_id, obs_date))
               from raw.power_daily_cell"""
        ).fetchone()
        assert all_period == (21_665_034, all_period[1], all_period[2], 3651, 5934, 0)
        assert str(all_period[1]) == "2010-01-01"
        assert str(all_period[2]) == "2026-03-31"
        assert (
            con.execute(
                """select count(*) from raw.power_daily_cell
               where obs_date between date '2026-01-01' and date '2026-03-31'"""
            ).fetchone()[0]
            == 328_590
        )
        assert (
            con.execute(
                """select count(*) from raw.power_daily_cell where rh2m = -999"""
            ).fetchone()[0]
            == 10
        )
