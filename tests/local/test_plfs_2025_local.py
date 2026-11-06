"""Opt-in aggregate-only validation of the user's external official PLFS file."""

from __future__ import annotations

import os
from collections import Counter
from pathlib import Path

import numpy as np
import pytest

from ingest.plfs_csv import REPO_ROOT, iter_plfs_person_csv

pytestmark = pytest.mark.local_data


def test_official_plfs_2025_person_csv_aggregate_validation():
    if os.environ.get("RUN_PLFS_LOCAL_VALIDATION") != "1":
        pytest.skip("Set RUN_PLFS_LOCAL_VALIDATION=1 to opt in to local microdata validation")
    supplied_dir = os.environ.get("PLFS_2025_DATA_DIR")
    if not supplied_dir:
        pytest.fail("PLFS_2025_DATA_DIR must explicitly name the external local-data directory")

    data_dir = Path(supplied_dir).expanduser().resolve()
    try:
        data_dir.relative_to(REPO_ROOT)
    except ValueError:
        pass
    else:
        pytest.fail("PLFS_2025_DATA_DIR must be outside the repository")

    person_csv = data_dir / "Data_in_CSV" / "cperv12025.csv"
    row_count = 0
    missingness: Counter[str] = Counter()
    quarter_counts: Counter[str] = Counter()
    bad_geo_width: Counter[str] = Counter()
    leading_zero_counts: Counter[str] = Counter()
    weight_count = 0

    for chunk in iter_plfs_person_csv(person_csv, chunksize=100_000):
        row_count += len(chunk)
        for name in chunk.columns:
            missingness[name] += int(
                chunk[name].isna().sum() + chunk[name].astype("string").str.strip().eq("").sum()
            )
        quarter_counts.update(chunk["qtr"].value_counts().to_dict())
        for name in ("st", "dc"):
            codes = chunk[name].astype("string")
            bad_geo_width[name] += int(codes.str.len().ne(2).sum())
            leading_zero_counts[name] += int(codes.str.startswith("0").sum())
        weights = chunk["mult"].astype("float64").to_numpy() / 100.0
        if not np.isfinite(weights).all():
            pytest.fail("Aggregate validation found non-finite final weights")
        weight_count += len(weights)

    assert row_count == 1_148_634, f"Unexpected aggregate row count: {row_count}"
    assert set(quarter_counts) == {"Q1", "Q2", "Q3", "Q4"}
    assert sum(quarter_counts.values()) == row_count
    assert bad_geo_width["st"] == 0 and bad_geo_width["dc"] == 0
    assert leading_zero_counts["st"] > 0 and leading_zero_counts["dc"] > 0
    assert weight_count == row_count

    required_non_nullable = (
        "qtr",
        "month",
        "visit",
        "sec",
        "st",
        "dc",
        "nss_reg",
        "bstrm",
        "strm",
        "grp",
        "sstrm",
        "sro",
        "mfsu",
        "sss",
        "ssu",
        "srl",
        "nsc",
        "zst",
        "caph",
        "smallh",
        "sex",
        "age",
        "pas",
        "acws",
        "mult",
    )
    assert all(missingness[name] == 0 for name in required_non_nullable)
