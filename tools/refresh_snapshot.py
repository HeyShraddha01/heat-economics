"""Deterministic v3 dashboard snapshot builder and enrichment helper.

Enriches state-level heat-vulnerability records with:

  - Spec A (Baseline): provisional composite max((E * S * (1 - AC))^(1/3), 0.01)
    and 1-based rank.
  - Dirichlet robustness (1,000 draws, seed=0): median rank, 90% rank interval
    (p5-p95), and quartile stability per state.
  - Spec B (Climate-only E, combined labour S): sensitivity specification that
    separates climate hazard (2015-2025 heat days + warm nights) from combined
    labour sensitivity (outdoor share + unpaid-helper share).
  - No-AC sensitivity (E x S): sensitivity specification omitting the provisional
    CEA energy-shortfall adaptive-capacity proxy.
  - Evidence claims register from ``docs/claims_register.csv``.
  - Optional ``grid_analysis`` and ``mgnrega_seasonality`` summaries when local
    DuckDB marts are available, or honest ``requires_local_raw_data`` stubs.

Usage:
    python -m tools.refresh_snapshot
    python -m tools.refresh_snapshot --from-raw
"""

from __future__ import annotations

import argparse
import copy
import csv
import datetime as dt
import json
import math
import sys
from pathlib import Path
from typing import Any

import numpy as np
from scipy.stats import rankdata

from analysis.index import geometric_composite, spearman, winsorized_minmax
from analysis.robustness import rank_distributions, summarize_ranks

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SNAPSHOT = ROOT / "web" / "public" / "data" / "snapshot.json"
DEFAULT_CLAIMS_CSV = ROOT / "docs" / "claims_register.csv"
DEFAULT_POWER_DB = ROOT / "data" / "power_analytics.duckdb"
PLFS_CSV = ROOT / "data" / "raw" / "plfs" / "Data_in_CSV" / "cperv12025.csv"
PLFS_STATE_LOOKUP = ROOT / "data" / "raw" / "plfs" / "Indian_States_and_UTs_CodeName.xlsx"

DIRICHLET_DRAWS = 1000
DIRICHLET_SEED = 0

CLAIM_FIELDS = (
    "claim_id",
    "text",
    "value",
    "source_url",
    "primary_opened",
    "verified_on",
    "status",
    "used_in",
)

DEFAULT_GRID_ANALYSIS: dict[str, Any] = {
    "status": "requires_local_raw_data",
    "note": (
        "Daily Grid-India and monthly CEA demand-temperature hinge models run via "
        "tools.build_grid_analysis when local raw power data is present."
    ),
    "cea_reconciliation": {
        "eligible_region_months": 20,
        "within_2pct": 17,
        "period": "Jan-Apr 2025",
        "missing_grid_india_dates_2025": 19,
        "state_vs_region_spearman": 0.142,
    },
    "models": [],
}

DEFAULT_MGNREGA_SEASONALITY: dict[str, Any] = {
    "status": "requires_local_raw_data",
    "note": (
        "MGNREGA FY 2025-26 peak-heat seasonality runs via "
        "tools.build_mgnrega_seasonality when local MGNREGA and NASA POWER "
        "databases are present."
    ),
    "coverage": {"states": 30, "districts": 555, "fin_year": "2025-26"},
    "summary": None,
}

SNAPSHOT_NOTE = (
    "Provisional real-data state-level index and component measures: Exposure = "
    "climate x outdoor share; Sensitivity = unpaid-helper share; vulnerability "
    "uses 1 - adaptive capacity (CEA energy-shortfall proxy, not cooling access). "
    "Heat days are an upper-bound proxy pairing daily Tmax with daily-mean humidity; "
    "warm nights use a 25 degC sensitivity threshold. Composite scores, ranks, and "
    "90% Dirichlet rank intervals (1,000 draws, seed=0) are provisional and presented "
    "alongside Spec B (climate-only exposure, combined labour sensitivity) and No-AC "
    "(E x S) sensitivity specifications. Results summarize descriptive state-level "
    "co-occurrence, not causal relationships."
)


def load_claims(claims_csv: Path) -> list[dict[str, str]]:
    """Load all rows from a claims register CSV preserving canonical fields."""
    if not claims_csv.exists():
        return []
    claims: list[dict[str, str]] = []
    with claims_csv.open("r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            claims.append({field: (row.get(field) or "") for field in CLAIM_FIELDS})
    return claims


def _mean_heat_metrics(heat_trend: list[dict[str, Any]]) -> tuple[float, float]:
    """Compute mean (heat_days, warm_nights) over 2015-2025 from a state's trend series."""
    rows = [r for r in heat_trend if 2015 <= int(r["year"]) <= 2025]
    if not rows:
        rows = list(heat_trend)
    if not rows:
        return 0.0, 0.0
    mean_heat = float(np.mean([float(r["heat_days"]) for r in rows]))
    mean_warm = float(np.mean([float(r["warm_nights"]) for r in rows]))
    return mean_heat, mean_warm


def _to_json_value(value: Any) -> Any:
    """Convert DuckDB / NumPy scalar values into JSON-serializable Python values."""
    if value is None:
        return None
    if isinstance(value, bool | np.bool_):
        return bool(value)
    if isinstance(value, int | np.integer):
        return int(value)
    if isinstance(value, float | np.floating):
        fval = float(value)
        return None if not math.isfinite(fval) else fval
    if isinstance(value, dt.datetime | dt.date):
        return value.isoformat()
    return value


def _read_duckdb_table(
    db_path: Path | None, schema: str, table: str
) -> list[dict[str, Any]] | None:
    """Read ``schema.table`` from a DuckDB database if both DB and table exist."""
    if db_path is None or not db_path.exists():
        return None
    import duckdb

    con = duckdb.connect(str(db_path), read_only=True)
    try:
        exists = con.execute(
            """
            select count(*)
            from information_schema.tables
            where table_schema = ? and table_name = ?
            """,
            [schema, table],
        ).fetchone()
        if not exists or exists[0] == 0:
            return None
        cur = con.execute(f"select * from {schema}.{table}")
        cols = [desc[0] for desc in cur.description]
        raw_rows = cur.fetchall()
    finally:
        con.close()

    return [
        {col: _to_json_value(val) for col, val in zip(cols, row, strict=True)} for row in raw_rows
    ]


def load_grid_analysis(power_db: Path | None) -> dict[str, Any] | None:
    """Load ``mart.grid_demand_threshold`` into a ``grid_analysis`` snapshot block."""
    models = _read_duckdb_table(power_db, "mart", "grid_demand_threshold")
    if models is None:
        return None
    # DuckDB stores scatter points as JSON text to keep the mart table flat.
    # The browser contract uses an array so the chart can safely inspect/render it.
    for model in models:
        points_json = model.pop("points_json", None)
        if isinstance(points_json, str):
            try:
                points = json.loads(points_json)
            except json.JSONDecodeError as exc:
                raise ValueError(
                    f"invalid points_json for grid model {model.get('geo', '<unknown>')}"
                ) from exc
        else:
            points = points_json
        if not isinstance(points, list):
            raise ValueError(
                f"grid model {model.get('geo', '<unknown>')} points must decode to an array"
            )
        model["points"] = points
        if "basis" not in model:
            model["basis"] = (
                "night_evening_peak" if model.get("temp_col") == "tmin_c" else "day_max"
            )
        if "geo_level" not in model:
            model["geo_level"] = "region" if len(str(model.get("geo", ""))) <= 3 else "state"
    return {
        "status": "computed",
        "note": (
            "Daily Grid-India and monthly CEA demand-temperature hinge models "
            "loaded from mart.grid_demand_threshold."
        ),
        "cea_reconciliation": copy.deepcopy(DEFAULT_GRID_ANALYSIS["cea_reconciliation"]),
        "models": models,
    }


def load_mgnrega_seasonality(mgnrega_db: Path | None) -> dict[str, Any] | None:
    """Load ``mart.mgnrega_heat_seasonality`` into an ``mgnrega_seasonality`` block."""
    rows = _read_duckdb_table(mgnrega_db, "mart", "mgnrega_heat_seasonality")
    if rows is None:
        return None
    coverage = copy.deepcopy(DEFAULT_MGNREGA_SEASONALITY["coverage"])
    state_keys = {
        r[k] for r in rows for k in ("state", "state_name") if k in r and r[k] is not None
    }
    district_keys = {
        r[k] for r in rows for k in ("district", "district_name") if k in r and r[k] is not None
    }
    if state_keys:
        coverage["states"] = len(state_keys)
    if district_keys:
        coverage["districts"] = len(district_keys)
    return {
        "status": "computed",
        "note": (
            "MGNREGA FY 2025-26 peak-heat seasonality loaded from mart.mgnrega_heat_seasonality."
        ),
        "coverage": coverage,
        "summary": {
            "row_count": len(rows),
            "rows": rows,
        },
    }


def enrich_state_records(
    states: list[dict[str, Any]],
    claims_csv: Path | None = None,
    grid_analysis: dict[str, Any] | None = None,
    mgnrega_seasonality: dict[str, Any] | None = None,
    generated_on: str | None = None,
) -> dict[str, Any]:
    """Deterministically enrich state records into the v3 dashboard snapshot schema."""
    csv_path = claims_csv if claims_csv is not None else DEFAULT_CLAIMS_CSV
    claims = load_claims(csv_path)
    grid_block = (
        copy.deepcopy(grid_analysis)
        if grid_analysis is not None
        else copy.deepcopy(DEFAULT_GRID_ANALYSIS)
    )
    mgnrega_block = (
        copy.deepcopy(mgnrega_seasonality)
        if mgnrega_seasonality is not None
        else copy.deepcopy(DEFAULT_MGNREGA_SEASONALITY)
    )
    gen_date = generated_on or dt.date.today().isoformat()

    specs_meta: dict[str, Any] = {
        "spec_a": {
            "label": "Spec A (Baseline)",
            "formula": "max((E * S * (1 - AC))^(1/3), 0.01)",
            "description": (
                "Baseline provisional specification: Exposure = climate x outdoor share; "
                "Sensitivity = normalized unpaid-helper share; Adaptive capacity = 1 - "
                "normalized CEA energy shortfall."
            ),
        },
        "spec_b": {
            "label": "Spec B (Climate-only E, Combined Labour S)",
            "formula": "max((E_climate * S_labour * (1 - AC))^(1/3), 0.01)",
            "description": (
                "Sensitivity specification separating climate hazard from labour: "
                "Exposure = 0.5 * heat_days_norm + 0.5 * warm_nights_norm (2015-2025); "
                "Sensitivity = normalized mean of outdoor share and unpaid-helper share; "
                "same adaptive capacity proxy."
            ),
        },
        "no_ac": {
            "label": "No-AC Sensitivity (E x S)",
            "formula": "max((E * S)^(1/2), 0.01)",
            "description": (
                "Sensitivity specification omitting the provisional CEA energy-shortfall "
                "adaptive capacity proxy to evaluate sensitivity to grid-adequacy weighting."
            ),
        },
        "spearman_a_vs_b": None,
        "spearman_a_vs_no_ac": None,
        "dirichlet_draws": DIRICHLET_DRAWS,
        "dirichlet_seed": DIRICHLET_SEED,
    }

    if not states:
        return {
            "meta": {
                "version": 3,
                "generated_on": gen_date,
                "illustrative": False,
                "provisional": True,
                "specs": specs_meta,
                "note": SNAPSHOT_NOTE,
            },
            "states": [],
            "claims": claims,
            "grid_analysis": grid_block,
            "mgnrega_seasonality": mgnrega_block,
        }

    records = [copy.deepcopy(s) for s in states]
    exposure_raw = np.array([float(s["exposure"]) for s in records], dtype=float)
    sensitivity_raw = np.array([float(s["sensitivity"]) for s in records], dtype=float)
    ac_raw = np.array([float(s["adaptive_capacity"]) for s in records], dtype=float)

    # --- Spec A (Baseline): compute composite and sort descending deterministically ---
    comp_a_raw = geometric_composite(exposure_raw, sensitivity_raw, ac_raw)
    order = sorted(
        range(len(records)),
        key=lambda i: (-float(comp_a_raw[i]), str(records[i].get("name", ""))),
    )

    records = [records[i] for i in order]
    exposure = exposure_raw[order]
    sensitivity = sensitivity_raw[order]
    adaptive_capacity = ac_raw[order]
    comp_a = comp_a_raw[order]
    outdoor_share = np.array([float(s["outdoor_share"]) for s in records], dtype=float)
    unpaid_helper_share = np.array([float(s["unpaid_helper_share"]) for s in records], dtype=float)

    # --- Dirichlet Robustness (1,000 draws, seed=0) ---
    components = np.column_stack(
        [exposure, sensitivity, np.clip(1.0 - adaptive_capacity, 0.0, 1.0)]
    )
    ranks_dist, _ = rank_distributions(components, n_draws=DIRICHLET_DRAWS, seed=DIRICHLET_SEED)
    summ = summarize_ranks(ranks_dist)

    # --- Spec B (Climate-only E, combined labour S) ---
    heat_means = [_mean_heat_metrics(r.get("heat_trend", [])) for r in records]
    mean_heat_days = np.array([m[0] for m in heat_means], dtype=float)
    mean_warm_nights = np.array([m[1] for m in heat_means], dtype=float)
    heat_n = winsorized_minmax(mean_heat_days, q=0.02)
    warm_n = winsorized_minmax(mean_warm_nights, q=0.02)
    spec_b_exposure = 0.5 * heat_n + 0.5 * warm_n

    out_n = winsorized_minmax(outdoor_share, q=0.02)
    unp_n = winsorized_minmax(unpaid_helper_share, q=0.02)
    spec_b_sensitivity = winsorized_minmax(0.5 * out_n + 0.5 * unp_n, q=0.02)

    spec_b_composite = geometric_composite(spec_b_exposure, spec_b_sensitivity, adaptive_capacity)
    spec_b_rank = rankdata(-spec_b_composite, method="min").astype(int)

    # --- No-AC Sensitivity (E x S only) ---
    no_ac_composite = np.maximum(
        np.sqrt(np.clip(exposure, 0.0, 1.0) * np.clip(sensitivity, 0.0, 1.0)),
        0.01,
    )
    no_ac_rank = rankdata(-no_ac_composite, method="min").astype(int)

    rho_a_b = spearman(comp_a, spec_b_composite)
    rho_a_no_ac = spearman(comp_a, no_ac_composite)
    specs_meta["spearman_a_vs_b"] = round(float(rho_a_b), 3) if math.isfinite(rho_a_b) else None
    specs_meta["spearman_a_vs_no_ac"] = (
        round(float(rho_a_no_ac), 3) if math.isfinite(rho_a_no_ac) else None
    )

    enriched_states: list[dict[str, Any]] = []
    for i, rec in enumerate(records):
        rec["composite"] = round(float(comp_a[i]), 6)
        rec["rank"] = i + 1
        rec["rank_median"] = int(round(float(summ["median"][i])))
        rec["rank_lo_90"] = int(round(float(summ["lo"][i])))
        rec["rank_hi_90"] = int(round(float(summ["hi"][i])))
        rec["quartile_stability"] = round(float(summ["stability"][i]), 4)
        rec["spec_b_exposure"] = round(float(spec_b_exposure[i]), 6)
        rec["spec_b_sensitivity"] = round(float(spec_b_sensitivity[i]), 6)
        rec["spec_b_composite"] = round(float(spec_b_composite[i]), 6)
        rec["spec_b_rank"] = int(spec_b_rank[i])
        rec["no_ac_composite"] = round(float(no_ac_composite[i]), 6)
        rec["no_ac_rank"] = int(no_ac_rank[i])
        enriched_states.append(rec)

    return {
        "meta": {
            "version": 3,
            "generated_on": gen_date,
            "illustrative": False,
            "provisional": True,
            "specs": specs_meta,
            "note": SNAPSHOT_NOTE,
        },
        "states": enriched_states,
        "claims": claims,
        "grid_analysis": grid_block,
        "mgnrega_seasonality": mgnrega_block,
    }


def _missing_raw_inputs(power_db: Path) -> list[Path]:
    required = [PLFS_CSV, PLFS_STATE_LOOKUP, power_db]
    return [p for p in required if not p.exists()]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Enrich or rebuild the v3 state heat-vulnerability dashboard snapshot."
    )
    parser.add_argument(
        "--snapshot",
        type=Path,
        default=DEFAULT_SNAPSHOT,
        help="Path to the dashboard snapshot JSON (default: web/public/data/snapshot.json).",
    )
    parser.add_argument(
        "--claims",
        type=Path,
        default=DEFAULT_CLAIMS_CSV,
        help="Path to claims register CSV (default: docs/claims_register.csv).",
    )
    parser.add_argument(
        "--power-db",
        type=Path,
        default=None,
        help="Optional DuckDB path containing mart.grid_demand_threshold.",
    )
    parser.add_argument(
        "--mgnrega-db",
        type=Path,
        default=None,
        help="Optional DuckDB path containing mart.mgnrega_heat_seasonality.",
    )
    parser.add_argument(
        "--from-raw",
        action="store_true",
        help="Rebuild from local raw PLFS and power_analytics.duckdb when available.",
    )
    parser.add_argument(
        "--strict-raw",
        action="store_true",
        help="Fail instead of falling back when --from-raw is set and raw inputs are missing.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.from_raw:
        power_db = args.power_db or DEFAULT_POWER_DB
        missing = _missing_raw_inputs(power_db)
        if not missing:
            from tools import build_state_index

            build_state_index.main()
            return 0
        missing_str = ", ".join(str(p) for p in missing)
        if args.strict_raw:
            print(f"error: missing local raw inputs: {missing_str}", file=sys.stderr)
            return 1
        print(
            f"note: local raw inputs unavailable ({missing_str}); "
            f"falling back to enriching committed aggregate snapshot {args.snapshot}"
        )

    if not args.snapshot.exists():
        print(f"error: snapshot file not found: {args.snapshot}", file=sys.stderr)
        return 1

    with args.snapshot.open("r", encoding="utf-8") as fh:
        existing = json.load(fh)

    states = existing.get("states", [])
    grid_analysis = load_grid_analysis(args.power_db)
    mgnrega_seasonality = load_mgnrega_seasonality(args.mgnrega_db)

    enriched = enrich_state_records(
        states=states,
        claims_csv=args.claims,
        grid_analysis=grid_analysis,
        mgnrega_seasonality=mgnrega_seasonality,
    )

    args.snapshot.parent.mkdir(parents=True, exist_ok=True)
    args.snapshot.write_text(json.dumps(enriched, indent=2) + "\n", encoding="utf-8")
    print(
        f"wrote enriched v3 snapshot to {args.snapshot} "
        f"({len(enriched['states'])} states, {len(enriched['claims'])} claims)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
