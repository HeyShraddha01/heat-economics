"""Unit tests for v3 snapshot enrichment and deterministic index recomputation."""

from __future__ import annotations

import csv
import json
import math
from pathlib import Path

import numpy as np
import pytest

from analysis.index import geometric_composite, spearman
from tools.refresh_snapshot import (
    DEFAULT_CLAIMS_CSV,
    DEFAULT_SNAPSHOT,
    enrich_state_records,
    load_grid_analysis,
    load_mgnrega_seasonality,
)


def _make_synthetic_states(n: int = 10) -> list[dict]:
    rng = np.random.default_rng(123)
    states: list[dict] = []
    for i in range(n):
        heat_trend = [
            {
                "year": year,
                "heat_days": int(40 + i * 12 + rng.integers(-3, 4)),
                "warm_nights": int(20 + i * 9 + rng.integers(-2, 3)),
            }
            for year in range(2015, 2026)
        ]
        states.append(
            {
                "code": f"{i + 1:02d}",
                "name": f"State_{i + 1:02d}",
                "exposure": round(0.15 + 0.075 * i, 6),
                "sensitivity": round(0.12 + 0.08 * i, 6),
                "adaptive_capacity": round(0.92 - 0.085 * i, 6),
                "reliability": "reliable",
                "lfpr": round(0.25 + 0.03 * i, 6),
                "lfpr_cws": round(0.22 + 0.028 * i, 6),
                "outdoor_share": round(0.20 + 0.065 * i, 6),
                "unpaid_helper_share": round(0.08 + 0.042 * i, 6),
                "max_annual_tmax_c": round(28.0 + 0.6 * i, 2),
                "heat_trend": heat_trend,
            }
        )
    # Shuffle input order so sorting by composite descending is genuinely tested.
    return list(reversed(states))


def _write_sample_claims(path: Path) -> Path:
    rows = [
        {
            "claim_id": "C001",
            "text": "Sample verified claim",
            "value": "40.0%",
            "source_url": "https://example.org/report.pdf",
            "primary_opened": "yes",
            "verified_on": "2026-11-09",
            "status": "verified",
            "used_in": "validation",
        },
        {
            "claim_id": "C002",
            "text": "Sample unverified claim",
            "value": "25.0%",
            "source_url": "",
            "primary_opened": "no",
            "verified_on": "",
            "status": "unverified",
            "used_in": "brief",
        },
    ]
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    return path


def test_enrich_state_records_synthetic(tmp_path: Path) -> None:
    states = _make_synthetic_states(10)
    claims_csv = _write_sample_claims(tmp_path / "claims.csv")

    snapshot = enrich_state_records(
        states,
        claims_csv=claims_csv,
        generated_on="2026-11-25",
    )

    meta = snapshot["meta"]
    assert meta["version"] == 3
    assert meta["generated_on"] == "2026-11-25"
    assert meta["illustrative"] is False
    assert meta["provisional"] is True
    assert set(meta["specs"]) >= {
        "spec_a",
        "spec_b",
        "no_ac",
        "spearman_a_vs_b",
        "spearman_a_vs_no_ac",
        "dirichlet_draws",
        "dirichlet_seed",
    }
    assert meta["specs"]["dirichlet_draws"] == 1000
    assert meta["specs"]["dirichlet_seed"] == 0
    assert math.isfinite(meta["specs"]["spearman_a_vs_b"])
    assert math.isfinite(meta["specs"]["spearman_a_vs_no_ac"])

    out_states = snapshot["states"]
    assert len(out_states) == 10

    composites = [s["composite"] for s in out_states]
    assert composites == sorted(composites, reverse=True)
    assert [s["rank"] for s in out_states] == list(range(1, 11))

    expected_comp = geometric_composite(
        np.array([s["exposure"] for s in out_states]),
        np.array([s["sensitivity"] for s in out_states]),
        np.array([s["adaptive_capacity"] for s in out_states]),
    )
    np.testing.assert_allclose(composites, expected_comp, atol=1e-6)

    for s in out_states:
        assert s["rank_lo_90"] <= s["rank_median"] <= s["rank_hi_90"]
        assert 0.0 <= s["quartile_stability"] <= 1.0
        assert "lfpr_cws" in s

    assert sorted(s["spec_b_rank"] for s in out_states) == list(range(1, 11))
    assert sorted(s["no_ac_rank"] for s in out_states) == list(range(1, 11))

    assert len(snapshot["claims"]) == 2
    assert snapshot["claims"][0]["claim_id"] == "C001"
    assert snapshot["claims"][0]["status"] == "verified"
    assert snapshot["claims"][1]["claim_id"] == "C002"

    assert snapshot["grid_analysis"]["status"] == "requires_local_raw_data"
    assert snapshot["mgnrega_seasonality"]["status"] == "requires_local_raw_data"


def test_optional_duckdb_loaders(tmp_path: Path) -> None:
    duckdb = pytest.importorskip("duckdb")
    db_path = tmp_path / "analytics.duckdb"
    assert load_grid_analysis(db_path) is None
    assert load_mgnrega_seasonality(db_path) is None

    con = duckdb.connect(str(db_path))
    try:
        con.execute("create schema mart")
        con.execute(
            """
            create table mart.grid_demand_threshold as
            select 'WR' as geo, 'tmax_c' as temp_col, 'demand_mw' as demand_col,
                   28.5 as tau_c, 12.0 as slope_mw_per_c, 100.0 as intercept_mw,
                   0.84 as r_squared, 4 as n_days,
                   '[{"temp_c": 30.0, "demand_mw": 140.0}]' as points_json
            """
        )
        con.execute(
            """
            create table mart.mgnrega_heat_seasonality as
            select 'Rajasthan' as state, 'Jaipur' as district, 1.15 as peak_heat_ratio
            """
        )
    finally:
        con.close()

    grid = load_grid_analysis(db_path)
    assert grid is not None
    assert grid["status"] == "computed"
    assert len(grid["models"]) == 1
    assert grid["models"][0]["geo"] == "WR"
    assert grid["models"][0]["points"] == [{"temp_c": 30.0, "demand_mw": 140.0}]

    mgnrega = load_mgnrega_seasonality(db_path)
    assert mgnrega is not None
    assert mgnrega["status"] == "computed"
    assert mgnrega["summary"]["row_count"] == 1
    assert mgnrega["coverage"]["states"] == 1
    assert mgnrega["coverage"]["districts"] == 1


def test_deterministic_recomputation_on_committed_snapshot() -> None:
    if not DEFAULT_SNAPSHOT.exists():
        pytest.skip("committed web/public/data/snapshot.json not present")

    with DEFAULT_SNAPSHOT.open("r", encoding="utf-8") as fh:
        raw_snapshot = json.load(fh)

    states = raw_snapshot["states"]
    out_a = enrich_state_records(states, claims_csv=DEFAULT_CLAIMS_CSV, generated_on="2026-11-25")
    out_b = enrich_state_records(states, claims_csv=DEFAULT_CLAIMS_CSV, generated_on="2026-11-25")
    assert out_a == out_b

    enriched_states = out_a["states"]
    assert len(enriched_states) == len(states)

    top3 = enriched_states[:3]
    assert [s["name"] for s in top3] == ["Jharkhand", "Rajasthan", "Bihar"]
    assert [s["rank"] for s in top3] == [1, 2, 3]
    assert [s["rank_median"] for s in top3] == [1, 2, 3]
    # robustness_report.md rounds quartile stability to whole percent (Bihar = 99.7% -> 100%).
    assert all(round(s["quartile_stability"] * 100) == 100 for s in top3)

    for s in enriched_states:
        assert s["rank_lo_90"] <= s["rank_median"] <= s["rank_hi_90"]
        assert 0.0 <= s["quartile_stability"] <= 1.0

    rho_no_ac = out_a["meta"]["specs"]["spearman_a_vs_no_ac"]
    rho_spec_b = out_a["meta"]["specs"]["spearman_a_vs_b"]
    assert rho_no_ac is not None and math.isfinite(rho_no_ac)
    assert rho_spec_b is not None and math.isfinite(rho_spec_b)
    expected_no_ac = round(
        float(
            spearman(
                np.array([s["composite"] for s in enriched_states]),
                np.array([s["no_ac_composite"] for s in enriched_states]),
            )
        ),
        3,
    )
    assert rho_no_ac == pytest.approx(expected_no_ac, abs=1e-3)
    assert 0.7 <= rho_no_ac <= 0.95

    if DEFAULT_CLAIMS_CSV.exists():
        assert len(out_a["claims"]) >= 17
