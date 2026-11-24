"""Opt-in aggregate-only validation of official PLFS files in the project raw-data path."""

from __future__ import annotations

import calendar
import csv
import hashlib
import os
from collections import Counter
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pandas as pd
import pytest

from ingest.plfs import classify_usual_status
from ingest.plfs_csv import REPO_ROOT, iter_plfs_person_csv

pytestmark = pytest.mark.local_data
DEFAULT_PLFS_DATA_DIR = REPO_ROOT / "data" / "raw" / "plfs"


def _normalize_month(value: str) -> str:
    """Normalize the two source month representations without changing other key fields."""
    token = value.strip().casefold()
    try:
        numeric_month = float(token)
    except ValueError:
        numeric_month = float("nan")
    if numeric_month.is_integer() and 1 <= numeric_month <= 12:
        return f"{int(numeric_month):02d}"
    month_by_abbreviation = {
        calendar.month_abbr[month].casefold(): f"{month:02d}" for month in range(1, 13)
    }
    normalized = month_by_abbreviation.get(token[:3])
    if normalized is None:
        raise ValueError("PLFS source month encoding is not recognized")
    return normalized


def test_official_plfs_2025_person_csv_aggregate_validation():
    if os.environ.get("RUN_PLFS_LOCAL_VALIDATION") != "1":
        pytest.skip("Set RUN_PLFS_LOCAL_VALIDATION=1 to opt in to local microdata validation")
    supplied_dir = os.environ.get("PLFS_2025_DATA_DIR", str(DEFAULT_PLFS_DATA_DIR))
    data_dir = Path(supplied_dir).expanduser().resolve()

    person_csv = data_dir / "Data_in_CSV" / "cperv12025.csv"
    household_csv = data_dir / "Data_in_CSV" / "chhv12025.csv"
    csv_archive = data_dir / "Data_in_CSV.zip"

    # Confirm the extracted official CSVs are byte-identical to their archive members.
    assert csv_archive.is_file()
    with ZipFile(csv_archive) as archive:
        for extracted in (person_csv, household_csv):
            member_name = next(
                name for name in archive.namelist() if name.endswith("/" + extracted.name)
            )
            digest = hashlib.sha256()
            with archive.open(member_name) as member:
                for block in iter(lambda: member.read(1024 * 1024), b""):
                    digest.update(block)
            extracted_digest = hashlib.sha256()
            with extracted.open("rb") as stream:
                for block in iter(lambda: stream.read(1024 * 1024), b""):
                    extracted_digest.update(block)
            assert digest.digest() == extracted_digest.digest()
            assert archive.getinfo(member_name).file_size == extracted.stat().st_size

    # Check household-key uniqueness and person-to-household key membership only.
    # This validates identifiers without creating or storing a joined household/person table.
    household_key_fields = ("month", "visit", "sec", "mfsu", "sss", "ssu")
    household_keys: set[tuple[str, ...]] = set()
    household_rows = 0
    with household_csv.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        assert len(reader.fieldnames or []) == 48
        for row in reader:
            household_rows += 1
            key = tuple(
                (_normalize_month(row[field]) if field == "month" else row[field].strip())
                for field in household_key_fields
            )
            household_keys.add(key)

    row_count = 0
    missingness: Counter[str] = Counter()
    quarter_counts: Counter[str] = Counter()
    bad_geo_width: Counter[str] = Counter()
    leading_zero_counts: Counter[str] = Counter()
    weight_count = 0
    female_15_plus_weighted_total = 0.0
    female_15_plus_labour_force_weighted_total = 0.0
    person_keys: set[tuple[str, ...]] = set()
    unmatched_household_keys: set[tuple[str, ...]] = set()
    person_key_fields = (*household_key_fields, "srl")

    for chunk in iter_plfs_person_csv(person_csv, chunksize=100_000):
        row_count += len(chunk)
        for name in chunk.columns:
            missingness[name] += int(
                chunk[name].isna().sum() + chunk[name].astype("string").str.strip().eq("").sum()
            )
        quarter_counts.update(chunk["qtr"].value_counts().to_dict())
        for key in chunk.loc[:, person_key_fields].itertuples(index=False, name=None):
            normalized = tuple(
                (_normalize_month(str(value)) if field == "month" else str(value).strip())
                for field, value in zip(person_key_fields, key, strict=True)
            )
            person_keys.add(normalized)
            if normalized[:-1] not in household_keys:
                unmatched_household_keys.add(normalized[:-1])
        for name in ("st", "dc"):
            codes = chunk[name].astype("string")
            bad_geo_width[name] += int(codes.str.len().ne(2).sum())
            leading_zero_counts[name] += int(codes.str.startswith("0").sum())
        weights = chunk["mult"].astype("float64").to_numpy() / 100.0
        if not np.isfinite(weights).all():
            pytest.fail("Aggregate validation found non-finite final weights")
        weight_count += len(weights)

        age = pd.to_numeric(chunk["age"], errors="coerce").to_numpy()
        principal_status = pd.to_numeric(chunk["pas"], errors="coerce")
        subsidiary_status = pd.to_numeric(chunk["sas"], errors="coerce")
        _, in_labour_force_us = classify_usual_status(principal_status, subsidiary_status)
        female_15_plus = chunk["sex"].eq("2").to_numpy() & (age >= 15)
        female_15_plus_weighted_total += weights[female_15_plus].sum()
        female_15_plus_labour_force_weighted_total += weights[
            female_15_plus & in_labour_force_us
        ].sum()

    assert row_count == 1_148_634, f"Unexpected aggregate row count: {row_count}"
    assert len(person_keys) == row_count, "Official PLFS person key is not unique"
    assert household_rows == 270_472
    assert len(household_keys) == household_rows, "PLFS household candidate key is not unique"
    unmatched_household_key_count = len(unmatched_household_keys)
    assert (
        unmatched_household_key_count == 0
    ), f"{unmatched_household_key_count} distinct person household keys have no match"
    assert set(quarter_counts) == {"Q1", "Q2", "Q3", "Q4"}
    assert sum(quarter_counts.values()) == row_count
    assert bad_geo_width["st"] == 0 and bad_geo_width["dc"] == 0
    assert leading_zero_counts["st"] > 0 and leading_zero_counts["dc"] > 0
    assert weight_count == row_count

    benchmark_path = REPO_ROOT / "dbt" / "seeds" / "benchmarks_official.csv"
    with benchmark_path.open(encoding="utf-8", newline="") as stream:
        benchmarks = {
            row["benchmark_id"]: row
            for row in csv.DictReader(stream)
            if row["benchmark_id"] == "plfs_2025_female_lfpr_us_15plus_all_india"
        }
    benchmark = benchmarks["plfs_2025_female_lfpr_us_15plus_all_india"]
    estimate = 100.0 * female_15_plus_labour_force_weighted_total / female_15_plus_weighted_total
    published = float(benchmark["benchmark_value"])
    tolerance = float(benchmark["acceptance_tolerance_pp"])
    assert abs(estimate - published) <= tolerance, (
        f"PLFS 2025 female LFPR point estimate {estimate:.6f}% differs from "
        f"published {published:.1f}% by more than {tolerance:.1f} pp"
    )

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
