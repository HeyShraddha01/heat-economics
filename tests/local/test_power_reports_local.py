"""Opt-in validation of the locally acquired power and TUS source collections."""

from __future__ import annotations

import json
import os
from pathlib import Path

import duckdb
import pandas as pd
import pytest

from ingest.power_reports import extract_cea_reports, extract_grid_pdfs, extract_grid_xls
from ingest.tus_published import extract_tus_published

pytestmark = pytest.mark.local_data


def test_acquired_power_reports_and_published_tus_tables():
    if os.environ.get("RUN_POWER_LOCAL_VALIDATION") != "1":
        pytest.skip("Set RUN_POWER_LOCAL_VALIDATION=1 to validate local source documents")

    cea, cea_inventory = extract_cea_reports()
    grid_xls, grid_inventory = extract_grid_xls()
    grid_pdf = extract_grid_pdfs()
    tus, tus_manifest = extract_tus_published()

    assert len(cea_inventory) == 162
    assert cea_inventory.status.value_counts().to_dict() == {
        "extracted": 161,
        "wrong_report_type": 1,
    }
    assert len(cea) == 13_142
    assert set(
        cea.loc[
            cea.source_region_label.str.startswith("North-Eastern", na=False), "source_region_code"
        ]
    ) == {"NER"}

    assert len(grid_inventory) == 345
    assert len(grid_xls) == 25_875
    assert len(grid_pdf) == 225
    assert set(grid_pdf.obs_date) - set(grid_xls.obs_date) == {pd.Timestamp("2025-11-10").date()}
    grid_manifest = json.loads(
        Path("data/raw/grid_india/extraction_validation_manifest.json").read_text()
    )
    catalog_coverage = grid_manifest["catalog_coverage_2025"]
    assert catalog_coverage["catalog_unique_report_date_count"] == 365
    assert catalog_coverage["local_unique_report_date_count"] == 346
    assert len(catalog_coverage["catalog_dates_without_any_local_report"]) == 19
    assert "2025-09-09" not in catalog_coverage["catalog_dates_without_any_local_report"]

    assert len(tus) == 666
    assert tus_manifest["validation"]["both_measure_definitions_retained_separately"]
    all_india = tus.loc[
        tus.state_source_label.str.casefold().eq("all india")
        & tus.activity_source_label.str.contains("Unpaid domestic services", case=False)
    ].set_index("source_table")
    assert (
        all_india.loc["Statement 6.1", "rural_urban_female"],
        all_india.loc["Statement 7.1", "rural_urban_female"],
    ) == (289, 236)

    with duckdb.connect("data/power_analytics.duckdb", read_only=True) as con:
        assert (
            con.execute("select count(*) from raw.cea_power_supply_monthly").fetchone()[0] == 13_142
        )
        assert con.execute("select count(*) from raw.grid_india_psp_daily").fetchone()[0] == 26_100

    parity = pd.read_csv("data/raw/grid_india/pdf_xls_parity.csv")
    assert len(parity) == 606
    assert parity.within_pdf_display_rounding.all()
    comparison = pd.read_csv("data/raw/grid_india/cea_monthly_reconciliation.csv")
    eligible = comparison.loc[comparison.eligible_for_monthly_test]
    assert len(eligible) == 20
    assert int(eligible.acceptance_within_2pct.sum()) == 17
