"""Load parsed raw data into the DuckDB `raw` schema (dbt sources)."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import duckdb
import pandas as pd

from ingest.plfs import parse_fwf, read_layout
from ingest.plfs_csv import (
    CONTRACT_PATH as PLFS_CSV_CONTRACT_PATH,
)
from ingest.plfs_csv import (
    LAYOUT_PATH as PLFS_CSV_LAYOUT_PATH,
)
from ingest.plfs_csv import (
    iter_plfs_person_csv,
    load_plfs_csv_contract,
    load_plfs_csv_layout,
    prepare_person_csv_chunk,
)

PLFS_RAW_COLS = [
    "qtr",
    "visit",
    "sector",
    "st",
    "dist",
    "sss",
    "fsu",
    "hhno",
    "persno",
    "sex",
    "age",
    "ps",
    "ss",
    "cws",
    "nic",
    "nss",
    "nsc",
    "no_qtr",
    "mult",
]
POWER_RAW_COLS = [
    "cell_id",
    "obs_date",
    "lat",
    "lon",
    "t2m_max",
    "t2m_min",
    "rh2m",
    "t2mwet",
    "t2mdew",
    "source_tile_ids",
]
POWER_PARAMETERS = {
    "T2M_MAX": "t2m_max",
    "T2M_MIN": "t2m_min",
    "RH2M": "rh2m",
    "T2MWET": "t2mwet",
    "T2MDEW": "t2mdew",
}
POWER_TABLE = "power_daily_cell"
PLFS_2025_CSV_TABLE = "plfs_person_2025_csv"
MGNREGA_DISTRICT_MONTH_TABLE = "mgnrega_district_month"


def connect(path: str | Path) -> duckdb.DuckDBPyConnection:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(path))
    con.execute("create schema if not exists raw").fetchall()
    return con


def replace_table(con: duckdb.DuckDBPyConnection, name: str, df: pd.DataFrame) -> int:
    con.register("_df", df)
    con.execute(f"create or replace table raw.{name} as select * from _df")
    con.unregister("_df")
    return len(df)


def load_plfs_person(con, person_file: str | Path, layout_file: str | Path) -> int:
    df = parse_fwf(person_file, read_layout(layout_file)["person"])
    return replace_table(con, "plfs_person", df[PLFS_RAW_COLS])


def _assert_database_outside_repo(con: duckdb.DuckDBPyConnection) -> None:
    databases = con.execute("pragma database_list").fetchall()
    for _, _, database_path in databases:
        if not database_path:
            continue
        resolved = Path(database_path).resolve()
        try:
            resolved.relative_to(Path(__file__).resolve().parents[1])
        except ValueError:
            continue
        raise ValueError(
            "Official PLFS data must be loaded into a DuckDB file outside the repository"
        )


def load_plfs_person_csv(
    con: duckdb.DuckDBPyConnection,
    person_file: str | Path,
    *,
    chunksize: int = 100_000,
    layout_file: str | Path = PLFS_CSV_LAYOUT_PATH,
    contract_file: str | Path = PLFS_CSV_CONTRACT_PATH,
) -> int:
    """Load official person CSV source columns into a separate external raw table.

    The CSV fields remain strings, with a derived numeric ``weight`` column.
    The table name does not overlap with the synthetic fixed-width source.
    """
    _assert_database_outside_repo(con)
    contract = load_plfs_csv_contract(contract_file)
    layout = load_plfs_csv_layout(layout_file)
    chunks = iter_plfs_person_csv(
        person_file,
        chunksize=chunksize,
        layout_path=layout_file,
        contract_path=contract_file,
    )
    total = 0
    con.execute("begin transaction")
    try:
        con.execute("create schema if not exists raw").fetchall()
        existing = con.execute(
            "select count(*) from information_schema.tables "
            "where table_schema = 'raw' and table_name = ?",
            [PLFS_2025_CSV_TABLE],
        ).fetchall()[0][0]
        if existing:
            raise FileExistsError(f"Refusing to replace existing raw.{PLFS_2025_CSV_TABLE} table")
        try:
            first = next(chunks)
        except StopIteration:
            raise ValueError("PLFS person CSV contains no data rows") from None
        first = prepare_person_csv_chunk(first, contract=contract, layout=layout)
        con.register("_plfs_person_csv_chunk", first)
        con.execute(
            f"create table raw.{PLFS_2025_CSV_TABLE} as select * from _plfs_person_csv_chunk"
        )
        total += len(first)
        con.unregister("_plfs_person_csv_chunk")
        for chunk in chunks:
            chunk = prepare_person_csv_chunk(chunk, contract=contract, layout=layout)
            con.register("_plfs_person_csv_chunk", chunk)
            con.execute(
                f"insert into raw.{PLFS_2025_CSV_TABLE} select * from _plfs_person_csv_chunk"
            )
            total += len(chunk)
            con.unregister("_plfs_person_csv_chunk")
        con.execute("commit")
    except Exception:
        try:
            con.unregister("_plfs_person_csv_chunk")
        except duckdb.Error:
            pass
        con.execute("rollback")
        raise
    return total


def load_power(con, df: pd.DataFrame) -> int:
    missing = set(POWER_RAW_COLS) - set(df.columns)
    if missing:
        raise ValueError(f"power frame missing columns: {sorted(missing)}")
    return replace_table(con, POWER_TABLE, df[POWER_RAW_COLS])


def load_nasa_power_json(con: duckdb.DuckDBPyConnection, source_dir: str | Path) -> int:
    """Consolidate the acquired NASA POWER tile JSON files into the RAW contract.

    Parameter tables are staged one calendar year at a time. Identical overlapping grid
    observations are collapsed without averaging; source tile IDs are retained. If the
    canonical table already contains complete earlier years, only missing later years are
    appended. A complete existing period is validated and returned unchanged. Raw JSON and
    the ``-999`` sentinel are preserved.
    """
    root = Path(source_dir).expanduser().resolve()
    summary_path = root / "acquisition_summary.json"
    if not summary_path.is_file():
        raise FileNotFoundError("NASA POWER acquisition_summary.json is missing")
    import json

    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    parameters = summary.get("parameters")
    tiles = summary.get("tiles")
    date_range = summary.get("date_range")
    valid_ranges = {
        ("2010-01-01", "2025-12-31"),
        ("2010-01-01", "2026-03-31"),
    }
    if (
        parameters != list(POWER_PARAMETERS)
        or not isinstance(tiles, list)
        or not isinstance(date_range, list)
        or tuple(date_range) not in valid_ranges
        or summary.get("time_standard") != "LST"
        or summary.get("community") != "AG"
    ):
        raise ValueError("NASA POWER acquisition metadata does not match the project contract")

    start_date = date.fromisoformat(date_range[0])
    end_date = date.fromisoformat(date_range[1])
    first_year, last_year = start_date.year, end_date.year
    expected_dates_by_year = {
        year: (
            max(start_date, date(year, 1, 1)),
            min(end_date, date(year, 12, 31)),
        )
        for year in range(first_year, last_year + 1)
    }

    expected_paths = {
        f"{parameter}/tile_{tile['tile_id']:02d}_lat_{tile['latitude_min']}_{tile['latitude_max']}"
        f"_lon_{tile['longitude_min']}_{tile['longitude_max']}/{year}.json"
        for parameter in parameters
        for tile in tiles
        for year in range(first_year, last_year + 1)
    }
    actual_paths = {path.relative_to(root).as_posix() for path in root.glob("*/tile_*/*.json")}
    if actual_paths != expected_paths:
        missing = len(expected_paths - actual_paths)
        unexpected = len(actual_paths - expected_paths)
        raise ValueError(
            "NASA POWER response inventory differs from metadata "
            f"(missing={missing}, unexpected={unexpected})"
        )

    if int(summary.get("expected_requests", -1)) != len(expected_paths):
        raise ValueError(
            "NASA POWER expected request count does not match date/parameter/tile config"
        )

    existing = con.execute(
        "select count(*) from information_schema.tables "
        "where table_schema = 'raw' and table_name = ?",
        [POWER_TABLE],
    ).fetchone()[0]
    existing_rows = 0
    expected_cell_count: int | None = None
    next_year_to_process = first_year
    if existing:
        existing_rows, min_date, max_date, expected_cell_count, existing_dates, duplicates = (
            con.execute(
                f"""select count(*), min(obs_date), max(obs_date), count(distinct cell_id),
                       count(distinct obs_date), count(*) - count(distinct (cell_id, obs_date))
                from raw.{POWER_TABLE}"""
            ).fetchone()
        )
        if (
            not existing_rows
            or min_date != start_date
            or max_date > end_date
            or duplicates
            or not expected_cell_count
        ):
            raise ValueError("Existing NASA POWER table has an invalid date range or key structure")
        existing_day_count = (max_date - start_date).days + 1
        if (
            existing_rows != expected_cell_count * existing_day_count
            or existing_dates != existing_day_count
        ):
            raise ValueError("Existing NASA POWER table has an incomplete cell-day date range")
        if max_date == end_date:
            return existing_rows
        if max_date != date(max_date.year, 12, 31):
            raise ValueError(
                "Existing NASA POWER table ends in a partial year; refusing duplicate append"
            )
        next_year_to_process = max_date.year + 1

    def sql_literal(value: str) -> str:
        return "'" + value.replace("'", "''") + "'"

    con.execute("create schema if not exists raw").fetchall()
    con.execute("begin transaction")
    try:
        for year in range(next_year_to_process, last_year + 1):
            period_start, period_end = expected_dates_by_year[year]
            expected_day_count = (period_end - period_start).days + 1
            staged: dict[str, str] = {}
            for parameter, column in POWER_PARAMETERS.items():
                glob = sql_literal(str(root / parameter / "tile_*" / f"{year}.json"))
                stage_name = f"_power_{column}_{year}"
                con.execute(
                    f"""
                    create temp table {stage_name} as
                    with features as (
                        select filename, unnest(features) as feature
                        from read_json_auto({glob}, filename = true)
                    ), observations as (
                        select
                            cast(feature.geometry.coordinates[2] as double) as lat,
                            cast(feature.geometry.coordinates[1] as double) as lon,
                            regexp_extract(filename, '(tile_[^/]+)', 1) as source_tile_id,
                            entries.key as date_key,
                            cast(entries.value as double) as value
                        from features
                        cross join json_each(
                            cast(feature.properties.parameter.{parameter} as json)
                        ) as entries
                    )
                    select
                        lat,
                        lon,
                        cast(strptime(date_key, '%Y%m%d') as date) as obs_date,
                        min(value) as value,
                        string_agg(
                            distinct source_tile_id,
                            '|' order by source_tile_id
                        ) as source_tile_ids,
                        count(distinct value) as distinct_values
                    from observations
                    group by lat, lon, obs_date
                    """
                )
                staged[parameter] = stage_name
                row_count, cell_count, conflicts = con.execute(
                    f"""select count(*), count(distinct (lat, lon)),
                               count(*) filter (where distinct_values <> 1)
                        from {stage_name}"""
                ).fetchone()
                if conflicts:
                    raise ValueError(
                        f"Conflicting overlapping NASA POWER values for {parameter} in {year}"
                    )
                if expected_cell_count is None:
                    expected_cell_count = cell_count
                min_obs_date, max_obs_date, observed_date_count = con.execute(
                    "select min(obs_date), max(obs_date), count(distinct obs_date) "
                    f"from {stage_name}"
                ).fetchone()
                if (
                    cell_count != expected_cell_count
                    or row_count != cell_count * expected_day_count
                    or min_obs_date != period_start
                    or max_obs_date != period_end
                    or observed_date_count != expected_day_count
                ):
                    raise ValueError(
                        f"Incomplete {parameter} grid-year {year}: "
                        f"cells={cell_count}, rows={row_count}"
                    )

            base = staged["T2M_MAX"]
            for parameter, stage_name in staged.items():
                if parameter == "T2M_MAX":
                    continue
                mismatches = con.execute(
                    f"""select count(*) from {base} a full outer join {stage_name} b
                        using (lat, lon, obs_date)
                        where a.lat is null or b.lat is null
                           or a.source_tile_ids is distinct from b.source_tile_ids"""
                ).fetchone()[0]
                if mismatches:
                    raise ValueError(
                        f"NASA POWER {parameter} grid or tile provenance differs in {year}"
                    )

            select_sql = f"""
                select
                    printf('%.3f_%.3f', a.lat, a.lon) as cell_id,
                    a.obs_date,
                    a.lat,
                    a.lon,
                    a.value as t2m_max,
                    b.value as t2m_min,
                    c.value as rh2m,
                    d.value as t2mwet,
                    e.value as t2mdew,
                    a.source_tile_ids
                from {staged["T2M_MAX"]} a
                join {staged["T2M_MIN"]} b using (lat, lon, obs_date)
                join {staged["RH2M"]} c using (lat, lon, obs_date)
                join {staged["T2MWET"]} d using (lat, lon, obs_date)
                join {staged["T2MDEW"]} e using (lat, lon, obs_date)
            """
            if not existing and year == first_year:
                con.execute(f"create table raw.{POWER_TABLE} as {select_sql}")
            else:
                con.execute(f"insert into raw.{POWER_TABLE} {select_sql}")
            for stage_name in staged.values():
                con.execute(f"drop table {stage_name}")

        total_rows = con.execute(f"select count(*) from raw.{POWER_TABLE}").fetchone()[0]
        expected_period_days = (end_date - start_date).days + 1
        expected_rows = expected_cell_count * expected_period_days
        if total_rows != expected_rows:
            raise ValueError(f"Expected {expected_rows} consolidated rows; found {total_rows}")
        duplicate_keys = con.execute(
            f"select count(*) from (select cell_id, obs_date from raw.{POWER_TABLE} "
            "group by all having count(*) > 1)"
        ).fetchone()[0]
        if duplicate_keys:
            raise ValueError(f"NASA POWER consolidated table has {duplicate_keys} duplicate keys")
        con.execute("commit")
        return total_rows
    except Exception:
        con.execute("rollback")
        raise


def load_mgnrega_district_month_csv(con: duckdb.DuckDBPyConnection, source_file: str | Path) -> int:
    """Load the supplied consolidated MGNREGA CSV without changing source values.

    All source fields remain text in the RAW table; the dbt clean model performs explicit
    typing. State and district codes therefore retain their NREGA zero-padding.
    """
    path = Path(source_file).expanduser().resolve()
    if not path.is_file():
        raise FileNotFoundError(f"MGNREGA consolidated CSV not found: {path}")
    existing = con.execute(
        "select count(*) from information_schema.tables "
        "where table_schema = 'raw' and table_name = ?",
        [MGNREGA_DISTRICT_MONTH_TABLE],
    ).fetchone()[0]
    if existing:
        raise FileExistsError(
            f"Refusing to replace existing raw.{MGNREGA_DISTRICT_MONTH_TABLE} table"
        )

    con.execute(
        f"create table raw.{MGNREGA_DISTRICT_MONTH_TABLE} as "
        "select * from read_csv(?, header = true, all_varchar = true)",
        [str(path)],
    )
    row_count = con.execute(f"select count(*) from raw.{MGNREGA_DISTRICT_MONTH_TABLE}").fetchone()[
        0
    ]
    if row_count != 6_660:
        con.execute(f"drop table raw.{MGNREGA_DISTRICT_MONTH_TABLE}")
        raise ValueError(f"Expected 6,660 MGNREGA district-month rows; found {row_count}")

    required_columns = {
        "state_code",
        "state_name",
        "district_code",
        "district_name_latest",
        "fin_year",
        "month",
        "month_num",
        "month_start",
        "n_snapshots",
        "persondays_in_month_derived",
        "Persondays_of_Central_Liability_so_far",
        "Women_Persondays",
        "Total_Households_Worked",
        "flag_single_snapshot",
        "flag_fytd_decrease_vs_prev_month",
        "flag_pct_payments_invalid",
        "flag_district_name_normalized",
    }
    actual_columns = {
        column[0]
        for column in con.execute(
            f"select * from raw.{MGNREGA_DISTRICT_MONTH_TABLE} limit 0"
        ).description
    }
    missing = required_columns - actual_columns
    if missing:
        con.execute(f"drop table raw.{MGNREGA_DISTRICT_MONTH_TABLE}")
        raise ValueError(f"MGNREGA CSV is missing required columns: {sorted(missing)}")

    duplicate_keys = con.execute(
        f"select count(*) from (select state_code, district_code, fin_year, month_num "
        f"from raw.{MGNREGA_DISTRICT_MONTH_TABLE} group by all having count(*) > 1)"
    ).fetchone()[0]
    if duplicate_keys:
        con.execute(f"drop table raw.{MGNREGA_DISTRICT_MONTH_TABLE}")
        raise ValueError(f"MGNREGA CSV contains {duplicate_keys} duplicate district-month keys")
    return row_count
