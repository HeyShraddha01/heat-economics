"""PLFS unit-level parsing, weights and labour-status classification.

The raw files are fixed-width; byte positions come from a layout YAML transcribed from
MoSPI's data-layout workbook (fixtures/layouts/ holds the synthetic layout used in tests).
These Python functions are the reference for dbt/models/clean/clean_plfs_person.sql.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import yaml

# Usual principal / subsidiary activity status codes counted as work.
WORK_CODES_US = {11, 12, 21, 31, 41, 51}
UNEMPLOYED_US = {81}
# Current weekly status: 61/62/71/72 = had work but did not work; 81/82 = unemployed.
WORK_CODES_CWS = {11, 12, 21, 31, 41, 42, 51, 61, 62, 71, 72}
UNEMPLOYED_CWS = {81, 82}
STATUS_GROUP = {
    11: "own_account",
    12: "employer",
    21: "unpaid_helper",
    31: "regular",
    41: "casual",
    51: "casual",
}


def read_layout(path: str | Path) -> dict:
    with open(path) as f:
        return yaml.safe_load(f)


def parse_fwf(path: str | Path, layout: dict) -> pd.DataFrame:
    """Parse a fixed-width file. Layout fields use 1-based inclusive start and a width."""
    fields = layout["fields"]
    colspecs = [(f["start"] - 1, f["start"] - 1 + f["width"]) for f in fields]
    names = [f["name"] for f in fields]
    df = pd.read_fwf(path, colspecs=colspecs, names=names, header=None, dtype=str)
    for f in fields:
        col = df[f["name"]].str.strip().replace("", np.nan)
        if f.get("type", "int") == "int":
            df[f["name"]] = pd.to_numeric(col).astype("Int64")
        elif f["type"] == "float":
            df[f["name"]] = pd.to_numeric(col)
        else:
            df[f["name"]] = col
    return df


def final_weight(mult, nss, nsc, no_qtr=1):
    """Person/household weight following the PLFS README convention.

    weight = MULT / (NO_QTR * 100) when NSS == NSC, else MULT / (NO_QTR * 200).
    The 2025 divisor is unverified; check the weighted population total (~1.45 bn).
    """
    mult = np.asarray(mult, dtype=float)
    no_qtr = np.asarray(no_qtr, dtype=float)
    if np.any(no_qtr <= 0):
        raise ValueError("no_qtr must be positive")
    divisor = np.where(np.asarray(nss) == np.asarray(nsc), 100.0, 200.0)
    return mult / (no_qtr * divisor)


def classify_usual_status(ps, ss):
    """Return (employed, in_labour_force) under usual status (principal + subsidiary).

    Employed: principal status is a work code, or principal status is non-work (81-99)
    and subsidiary status is a work code. Labour force: employed or principal status 81.
    """
    ps = pd.Series(ps).astype("Int64")
    ss = pd.Series(ss).astype("Int64").fillna(0)
    ps_work = ps.isin(WORK_CODES_US)
    ss_work = ps.between(81, 99) & ss.isin(WORK_CODES_US)
    employed = (ps_work | ss_work).fillna(False).astype(bool)
    in_lf = (employed | ps.isin(UNEMPLOYED_US).fillna(False)).astype(bool)
    return employed.to_numpy(), in_lf.to_numpy()


def classify_cws(cws):
    """Return (employed, in_labour_force) under current weekly status."""
    c = pd.Series(cws).astype("Int64")
    employed = c.isin(WORK_CODES_CWS).fillna(False).astype(bool)
    in_lf = (employed | c.isin(UNEMPLOYED_CWS).fillna(False)).astype(bool)
    return employed.to_numpy(), in_lf.to_numpy()


def work_status_group(ps, ss):
    """Status group of the activity that makes someone employed (principal first)."""
    ps = pd.Series(ps).astype("Int64")
    ss = pd.Series(ss).astype("Int64").fillna(0)
    code = ps.where(ps.isin(WORK_CODES_US), ss.where(ps.between(81, 99) & ss.isin(WORK_CODES_US)))
    return code.map(STATUS_GROUP).to_numpy()


def prepare_persons(df: pd.DataFrame) -> pd.DataFrame:
    """Add weight and classification columns to a parsed person file."""
    out = df.copy()
    out["weight"] = final_weight(out["mult"], out["nss"], out["nsc"], out["no_qtr"])
    out["employed_us"], out["in_lf_us"] = classify_usual_status(out["ps"], out["ss"])
    out["employed_cws"], out["in_lf_cws"] = classify_cws(out["cws"])
    out["status_group"] = work_status_group(out["ps"], out["ss"])
    return out
