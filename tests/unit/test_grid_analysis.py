"""Unit tests for daily grid demand-temperature hinge analysis (Module A)."""

from __future__ import annotations

import json

import numpy as np
import pandas as pd
import pytest

from tools import build_grid_analysis
from tools.build_grid_analysis import build_grid_analysis_payload, fit_demand_thresholds


def test_fit_demand_thresholds_recovers_hinge_and_r_squared():
    rng = np.random.default_rng(123)
    rows: list[pd.DataFrame] = []

    for geo, true_tau, true_slope, true_intercept in (
        ("Gujarat", 26.5, 180.0, 12_000.0),
        ("Rajasthan", 28.0, 140.0, 9_500.0),
    ):
        temps = rng.uniform(16.0, 42.0, 220)
        noise = rng.normal(0.0, 60.0, 220)
        demand = true_intercept + true_slope * np.maximum(temps - true_tau, 0.0) + noise
        rows.append(pd.DataFrame({"geo": geo, "tmax_c": temps, "demand_mw": demand}))

    # Add an under-sampled geography (< 30 days) that must be skipped.
    rows.append(
        pd.DataFrame(
            {
                "geo": "Goa",
                "tmax_c": rng.uniform(22.0, 35.0, 15),
                "demand_mw": rng.uniform(400.0, 600.0, 15),
            }
        )
    )
    daily_df = pd.concat(rows, ignore_index=True)

    models = fit_demand_thresholds(daily_df)
    by_geo = {m["geo"]: m for m in models}

    assert set(by_geo) == {"Gujarat", "Rajasthan"}
    assert by_geo["Gujarat"]["tau_c"] == pytest.approx(26.5, abs=0.5)
    assert by_geo["Gujarat"]["r_squared"] > 0.9
    assert by_geo["Gujarat"]["slope_mw_per_c"] == pytest.approx(180.0, rel=0.05)
    assert by_geo["Gujarat"]["n_days"] == 220
    assert len(by_geo["Gujarat"]["points"]) == 60

    assert by_geo["Rajasthan"]["tau_c"] == pytest.approx(28.0, abs=0.5)
    assert by_geo["Rajasthan"]["r_squared"] > 0.9
    assert by_geo["Rajasthan"]["slope_mw_per_c"] == pytest.approx(140.0, rel=0.05)

    # Downsampled scatter points must be deterministic across invocations.
    models_repeat = fit_demand_thresholds(daily_df)
    assert models == models_repeat


def test_build_grid_analysis_payload_schema():
    sample_models = [
        {
            "geo": "Gujarat",
            "temp_col": "tmax_c",
            "demand_col": "demand_mw",
            "tau_c": 26.5,
            "slope_mw_per_c": 180.0,
            "intercept_mw": 12000.0,
            "r_squared": 0.96,
            "n_days": 220,
            "points": [{"temp_c": 30.0, "demand_mw": 12630.0}],
        }
    ]
    ready = build_grid_analysis_payload(sample_models)
    assert set(ready) == {"status", "note", "cea_reconciliation", "models"}
    assert ready["status"] == "ready"
    assert len(ready["models"]) == 1
    assert "not causal" in ready["note"].lower()

    empty = build_grid_analysis_payload([])
    assert empty["status"] == "unavailable_local_data"
    assert empty["models"] == []


def test_build_grid_analysis_cli_missing_db_exits_gracefully(tmp_path, capsys):
    missing_db = tmp_path / "missing_power.duckdb"
    out_json = tmp_path / "grid_analysis.json"
    rc = build_grid_analysis.main(["--power-db", str(missing_db), "--output-json", str(out_json)])
    captured = capsys.readouterr()
    assert rc == 0
    assert "not found" in captured.err.lower()
    payload = json.loads(out_json.read_text(encoding="utf-8"))
    assert payload["status"] == "unavailable_local_data"
    assert payload["models"] == []
