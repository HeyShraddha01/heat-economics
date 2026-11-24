"""Tests for the official PLFS CSV schema contract and reader."""

from __future__ import annotations

import csv
from copy import deepcopy

import pandas as pd
import pytest

from ingest.load_duckdb import PLFS_2025_CSV_TABLE, connect, load_plfs_person_csv
from ingest.plfs_csv import (
    CONTRACT_PATH,
    LAYOUT_PATH,
    PLFSCsvValidationError,
    iter_plfs_person_csv,
    load_plfs_csv_contract,
    load_plfs_csv_layout,
    prepare_person_csv_chunk,
    validate_person_csv_chunk,
)


def _sample_person_frame() -> pd.DataFrame:
    layout = load_plfs_csv_layout()
    headers = [field["csv_header"] for field in layout["fields"]]
    values = {name: "0" for name in headers}
    values.update(
        {
            "file_id": "CFVP5",
            "qtr": "Q1",
            "month": "01",
            "visit": "V1",
            "sec": "1",
            "st": "01",
            "dc": "05",
            "nss_reg": "001",
            "bstrm": "D001",
            "strm": "001",
            "grp": "1",
            "sstrm": "01",
            "sro": "0001",
            "mfsu": "00001",
            "sss": "1",
            "ssu": "01",
            "srl": "01",
            "nsc": "008",
            "zst": "0000000001",
            "caph": "0008",
            "smallh": "08",
            "sex": "2",
            "age": "030",
            "pas": "11",
            "sas": "",
            "acws": "11",
            "ind_pas": "01111",
            "ind_sas": "",
            "loc_pas": "01",
            "loc_sas": "",
            "mult": "500000",
        }
    )
    return pd.DataFrame([values], columns=headers, dtype="string")


def test_layout_lists_all_csv_headers_separately_from_fwf_positions():
    layout = load_plfs_csv_layout(LAYOUT_PATH)
    headers = [field["csv_header"] for field in layout["fields"]]

    assert len(headers) == 153
    assert len(headers) == len(set(headers))
    assert [field["csv_column_ordinal"] for field in layout["fields"]] == list(range(1, 154))
    assert all("fixed_width_byte_start" in field for field in layout["fields"])
    assert all("fixed_width_byte_end" in field for field in layout["fields"])
    assert layout["position_note"].find("not CSV positions") >= 0


def test_contract_requires_all_official_fields_and_preserves_codes():
    contract = load_plfs_csv_contract(CONTRACT_PATH)
    frame = _sample_person_frame()

    prepared = prepare_person_csv_chunk(frame, contract=contract)

    assert prepared.loc[0, "st"] == "01"
    assert prepared.loc[0, "dc"] == "05"
    assert prepared.loc[0, "nss_reg"] == "001"
    assert prepared.loc[0, "nsc"] == "008"
    assert prepared.loc[0, "weight"] == pytest.approx(5_000.0)
    assert "pas" in prepared.columns and "ps" not in prepared.columns


def test_contract_rejects_a_missing_required_column():
    frame = _sample_person_frame().drop(columns="st")

    with pytest.raises(PLFSCsvValidationError, match="missing required columns"):
        validate_person_csv_chunk(frame)


def test_contract_enforces_nullability_rules():
    frame = _sample_person_frame()
    frame.loc[0, "sas"] = ""
    validate_person_csv_chunk(frame)  # SAS is legitimately nullable.

    contract = deepcopy(load_plfs_csv_contract())
    contract["columns"]["nullable_activity"].remove("sas")
    contract["columns"]["non_nullable"].append("sas")
    with pytest.raises(PLFSCsvValidationError, match="Non-nullable field sas"):
        validate_person_csv_chunk(frame, contract=contract)


def test_contract_required_column_rule_is_executable():
    frame = _sample_person_frame()
    with pytest.raises(PLFSCsvValidationError, match="missing required columns"):
        validate_person_csv_chunk(frame.drop(columns="st"))


def test_contract_rejects_nullability_declaration_drift():
    contract = deepcopy(load_plfs_csv_contract())
    contract["columns"]["semantic_fields"]["sas"]["nullable"] = False
    with pytest.raises(PLFSCsvValidationError, match="must be listed as non-nullable"):
        validate_person_csv_chunk(_sample_person_frame(), contract=contract)


def test_contract_allowed_values_and_type_constraints_are_executable():
    frame = _sample_person_frame()
    frame.loc[0, "qtr"] = "Q5"
    with pytest.raises(PLFSCsvValidationError, match="outside its contract"):
        validate_person_csv_chunk(frame)


def test_contract_enforces_storage_type_and_numeric_mult():
    frame = _sample_person_frame()
    frame.loc[0, "mult"] = "not-a-number"
    with pytest.raises(PLFSCsvValidationError, match="MULT"):
        validate_person_csv_chunk(frame)

    contract = deepcopy(load_plfs_csv_contract())
    contract["columns"]["semantic_fields"]["mult"]["storage_type"] = "integer"
    with pytest.raises(PLFSCsvValidationError, match="Unsupported storage type"):
        validate_person_csv_chunk(_sample_person_frame(), contract=contract)


def test_chunk_reader_keeps_values_as_strings_and_adds_weight(tmp_path):
    frame = _sample_person_frame()
    csv_path = tmp_path / "person.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=frame.columns)
        writer.writeheader()
        writer.writerow(frame.iloc[0].to_dict())
        writer.writerow(frame.iloc[0].to_dict())

    chunks = list(iter_plfs_person_csv(csv_path, chunksize=1))
    assert [len(chunk) for chunk in chunks] == [1, 1]
    prepared = prepare_person_csv_chunk(chunks[0])
    assert prepared["st"].dtype == pd.StringDtype()
    assert prepared.loc[0, "st"] == "01"
    assert prepared.loc[0, "weight"] == pytest.approx(5_000.0)


def test_reader_rejects_csv_header_order_drift_without_echoing_records(tmp_path):
    frame = _sample_person_frame()
    reordered = frame.loc[:, list(reversed(frame.columns))]
    csv_path = tmp_path / "person.csv"
    reordered.to_csv(csv_path, index=False)

    with pytest.raises(PLFSCsvValidationError, match="order_matches=False") as error:
        list(iter_plfs_person_csv(csv_path, chunksize=1))
    assert "500000" not in str(error.value)


def test_duckdb_loader_keeps_official_source_separate_and_identifiers_as_text(tmp_path):
    frame = _sample_person_frame()
    csv_path = tmp_path / "person.csv"
    database_path = tmp_path / "official.duckdb"
    frame.to_csv(csv_path, index=False)
    con = connect(database_path)
    try:
        con.execute("create table raw.plfs_person as select 'synthetic-sentinel' as marker")
        assert load_plfs_person_csv(con, csv_path, chunksize=1) == 1
        table = con.execute(
            f"select st, dc, nss_reg, nsc, mult, weight from raw.{PLFS_2025_CSV_TABLE}"
        ).fetchone()
        assert table[:5] == ("01", "05", "001", "008", "500000")
        assert table[5] == pytest.approx(5_000.0)
        assert (
            con.execute("select marker from raw.plfs_person").fetchone()[0] == "synthetic-sentinel"
        )
    finally:
        con.close()


def test_duckdb_loader_refuses_second_load_and_preserves_existing_table(tmp_path):
    frame = _sample_person_frame()
    csv_path = tmp_path / "person.csv"
    database_path = tmp_path / "official.duckdb"
    frame.to_csv(csv_path, index=False)
    con = connect(database_path)
    try:
        assert load_plfs_person_csv(con, csv_path, chunksize=1) == 1
        before = con.execute(
            f"select st, dc, mult, weight from raw.{PLFS_2025_CSV_TABLE}"
        ).fetchall()

        replacement = frame.copy()
        replacement.loc[0, "mult"] = "700000"
        replacement.to_csv(csv_path, index=False)
        with pytest.raises(FileExistsError, match="Refusing to replace"):
            load_plfs_person_csv(con, csv_path, chunksize=1)

        after = con.execute(
            f"select st, dc, mult, weight from raw.{PLFS_2025_CSV_TABLE}"
        ).fetchall()
        assert after == before == [("01", "05", "500000", 5_000.0)]
    finally:
        con.close()


def test_failed_initial_duckdb_load_rolls_back_partial_table(tmp_path):
    first = _sample_person_frame()
    invalid = first.copy()
    invalid.loc[0, "qtr"] = "Q5"
    csv_path = tmp_path / "person.csv"
    pd.concat([first, invalid], ignore_index=True).to_csv(csv_path, index=False)
    con = connect(tmp_path / "official.duckdb")
    try:
        with pytest.raises(PLFSCsvValidationError, match="outside its contract"):
            load_plfs_person_csv(con, csv_path, chunksize=1)

        exists = con.execute(
            "select count(*) from information_schema.tables "
            "where table_schema = 'raw' and table_name = ?",
            [PLFS_2025_CSV_TABLE],
        ).fetchone()[0]
        assert exists == 0
    finally:
        con.close()
