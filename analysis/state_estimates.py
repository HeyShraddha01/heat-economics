"""State-level PLFS 2025 indicators with the official design-based standard error.

Streams the official person CSV (aggregate-only; no record is retained or emitted) and
computes, for women aged 15+, by state, in usual status (ps+ss):

  - lfpr                 : in-labour-force / all women
  - outdoor_share        : outdoor/informal workers / employed women
  - unpaid_helper_share  : unpaid family helpers / employed women
  - lfpr_cws             : in-labour-force (current weekly status) / all women (when CWS present)

using the official SRSWR ratio-MSE (NSC finite-population correction at FSU x SSS),
zero-filled across each state's design cells. Reference for the dbt mart; the same
classification as ``clean_plfs_person_2025.sql``.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable
from pathlib import Path

import numpy as np
import pandas as pd

from ingest.plfs import classify_cws, classify_usual_status, work_status_group
from ingest.plfs_csv import iter_plfs_person_csv
from ingest.plfs_official import _strip, _to_code, design_cell

WORK_CODES_US = {11, 12, 21, 31, 41, 51}

# (indicator, numerator source, denominator source)
INDICATORS = ("lfpr", "outdoor_share", "unpaid_helper_share")
CWS_INDICATOR = "lfpr_cws"


def _cws_column(columns: pd.Index) -> str | None:
    """Return the CWS status column name in a PLFS chunk, if present."""
    if "acws" in columns:
        return "acws"
    if "cws" in columns:
        return "cws"
    return None


def _work_code(ps: pd.Series, ss: pd.Series) -> pd.Series:
    ps = ps.astype("Int64")
    ss = ss.astype("Int64").fillna(0)
    return ps.where(ps.isin(WORK_CODES_US), ss.where(ps.between(81, 99) & ss.isin(WORK_CODES_US)))


def _outdoor(
    work_code: pd.Series, ps: pd.Series, ind_pas: pd.Series, ind_sas: pd.Series
) -> np.ndarray:
    # outdoor/informal proxy: agriculture (NIC 01) or construction (NIC 41-43) or casual.
    ps_work = ps.astype("Int64").isin(WORK_CODES_US)
    industry = ind_pas.where(ps_work, ind_sas).astype(str).str[:2]
    return (
        work_code.notna() & (work_code.isin([41, 51]) | industry.isin(["01", "41", "42", "43"]))
    ).to_numpy(dtype=bool)


def compute_district_estimates(person_csv: str | Path, chunksize: int = 100_000) -> pd.DataFrame:
    """District-level indicators for design-valid districts (bstrm starts 'D').

    Restricted to records whose basic stratum is the district (bstrm LIKE 'D%'), so a
    district is estimated only when the survey design actually stratifies by it. Adds
    suppression flags (n < 100 unweighted or RSE > 25%).
    """
    acc: dict[tuple, list[float]] = defaultdict(lambda: [0.0, 0.0])
    design: dict[str, set] = defaultdict(set)
    dist_of: dict[str, str] = {}
    nsc_of: dict[str, int] = {}
    n_lf: dict[str, int] = defaultdict(int)  # unweighted women (lfpr denominator)
    n_emp: dict[str, int] = defaultdict(int)  # unweighted employed women (share denom)

    for chunk in iter_plfs_person_csv(str(person_csv), chunksize=chunksize):
        sex = _to_code(chunk["sex"])
        age = _to_code(chunk["age"])
        bstrm = _strip(chunk["bstrm"])
        keep = (sex == 2) & (age >= 15) & bstrm.str.startswith("D")
        if not keep.any():
            continue
        sub = chunk[keep]
        w = _to_code(sub["mult"]).astype(float) / 100.0
        ps = _to_code(sub["pas"])
        ss = _to_code(sub["sas"])
        employed, in_lf = classify_usual_status(ps, ss)
        status = work_status_group(ps, ss)
        wc = _work_code(ps, ss)
        outdoor = _outdoor(wc, ps, _strip(sub["ind_pas"]), _strip(sub["ind_sas"]))

        geo = (_strip(sub["st"]) + _strip(sub["dc"])).to_numpy()
        vs = design_cell(sub).to_numpy()
        psu = _strip(sub["mfsu"]).to_numpy()
        nsc = _to_code(sub["nsc"]).astype(float).to_numpy()

        y = {
            "lfpr": in_lf.astype(float),
            "outdoor_share": outdoor.astype(float),
            "unpaid_helper_share": (status == "unpaid_helper").astype(float),
        }
        x = {
            "lfpr": np.ones(len(sub)),
            "outdoor_share": employed.astype(float),
            "unpaid_helper_share": employed.astype(float),
        }

        for ind in INDICATORS:
            for g, v, p, wi, yi, xi in zip(geo, vs, psu, w, y[ind], x[ind], strict=True):
                acc[(ind, g, v, p)][0] += wi * yi
                acc[(ind, g, v, p)][1] += wi * xi
        for v, p, g in zip(vs, psu, geo, strict=True):
            design[v].add(p)
            dist_of[v] = g
        for v, n in zip(vs, nsc, strict=True):
            nsc_of[v] = int(n)
        for g, e in zip(geo, employed, strict=True):
            n_lf[g] += 1
            if e:
                n_emp[g] += 1

    dists = sorted(set(dist_of.values()))
    rows: list[dict] = []
    for ind in INDICATORS:
        for g in dists:
            cells = [v for v in dist_of if dist_of[v] == g]
            num = sum(acc[(ind, g, v, p)][0] for v in cells for p in design[v])
            den = sum(acc[(ind, g, v, p)][1] for v in cells for p in design[v])
            n_unw = n_lf[g] if ind == "lfpr" else n_emp[g]
            if den <= 0:
                rows.append(
                    {
                        "district_code": g,
                        "indicator": ind,
                        "estimate": np.nan,
                        "se": np.nan,
                        "rse": np.nan,
                        "n_unweighted": n_unw,
                        "n_cells": len(cells),
                    }
                )
                continue
            R = num / den
            var_num = 0.0
            for v in cells:
                scores = [acc[(ind, g, v, p)][0] - R * acc[(ind, g, v, p)][1] for p in design[v]]
                n = nsc_of.get(v, len(scores))
                if n > 1:
                    mean = sum(scores) / len(scores)
                    var_num += (n / (n - 1)) * sum((s - mean) ** 2 for s in scores)
            se = float(np.sqrt(var_num)) / den
            rse = (se / R) if R > 0 else float("inf")
            rows.append(
                {
                    "district_code": g,
                    "indicator": ind,
                    "estimate": R,
                    "se": se,
                    "rse": rse,
                    "n_unweighted": n_unw,
                    "n_cells": len(cells),
                }
            )
    df = pd.DataFrame(rows)
    df["suppressed"] = (df["n_unweighted"] < 100) | (df["rse"] > 0.25)
    return df


def compute_state_estimates_from_chunks(chunks: Iterable[pd.DataFrame]) -> pd.DataFrame:
    """Return one row per (state, indicator): estimate, se, rse, n_unweighted, n_cells.

    Also computes ``lfpr_cws`` (Current Weekly Status female LFPR 15+) when the chunk
    includes an ``acws`` or ``cws`` column.
    """
    # key: (indicator, state_code, var_stratum, psu) -> [sum weight*y, sum weight*x]
    acc: dict[tuple, list[float]] = defaultdict(lambda: [0.0, 0.0])
    design: dict[str, set] = defaultdict(set)  # var_stratum -> psu ids
    st_of: dict[str, str] = {}
    nsc_of: dict[str, int] = {}
    n_unw: dict[str, int] = defaultdict(int)
    has_cws = False

    for chunk in chunks:
        cws_col = _cws_column(chunk.columns)
        if cws_col is not None:
            has_cws = True
        sex = _to_code(chunk["sex"])
        age = _to_code(chunk["age"])
        keep = (sex == 2) & (age >= 15)
        if not keep.any():
            continue
        sub = chunk[keep]
        w = _to_code(sub["mult"]).astype(float) / 100.0
        ps = _to_code(sub["pas"])
        ss = _to_code(sub["sas"])
        employed, in_lf = classify_usual_status(ps, ss)
        status = work_status_group(ps, ss)
        wc = _work_code(ps, ss)
        outdoor = _outdoor(wc, ps, _strip(sub["ind_pas"]), _strip(sub["ind_sas"]))

        st = _strip(sub["st"]).to_numpy()
        vs = design_cell(sub).to_numpy()
        psu = _strip(sub["mfsu"]).to_numpy()
        nsc = _to_code(sub["nsc"]).astype(float).to_numpy()

        y: dict[str, np.ndarray] = {
            "lfpr": in_lf.astype(float),
            "outdoor_share": outdoor.astype(float),
            "unpaid_helper_share": (status == "unpaid_helper").astype(float),
        }
        x: dict[str, np.ndarray] = {
            "lfpr": np.ones(len(sub)),
            "outdoor_share": employed.astype(float),
            "unpaid_helper_share": employed.astype(float),
        }
        chunk_indicators: tuple[str, ...] = INDICATORS
        if cws_col is not None:
            _, in_lf_cws = classify_cws(_to_code(sub[cws_col]))
            y[CWS_INDICATOR] = in_lf_cws.astype(float)
            x[CWS_INDICATOR] = np.ones(len(sub))
            chunk_indicators = (*INDICATORS, CWS_INDICATOR)

        for ind in chunk_indicators:
            for sti, v, p, wi, yi, xi in zip(st, vs, psu, w, y[ind], x[ind], strict=True):
                acc[(ind, sti, v, p)][0] += wi * yi
                acc[(ind, sti, v, p)][1] += wi * xi

        for v, p, sti in zip(vs, psu, st, strict=True):
            design[v].add(p)
            st_of[v] = sti
        for v, n in zip(vs, nsc, strict=True):
            nsc_of[v] = int(n)
        for sti in st:
            n_unw[sti] += 1

    out_indicators = (*INDICATORS, CWS_INDICATOR) if has_cws else INDICATORS
    states = sorted(set(st_of.values()))
    rows: list[dict] = []
    for ind in out_indicators:
        for sti in states:
            cells = [v for v in st_of if st_of[v] == sti]
            num = sum(acc[(ind, sti, v, p)][0] for v in cells for p in design[v])
            den = sum(acc[(ind, sti, v, p)][1] for v in cells for p in design[v])
            if den <= 0:
                rows.append(
                    {
                        "state_code": sti,
                        "indicator": ind,
                        "estimate": np.nan,
                        "se": np.nan,
                        "rse": np.nan,
                        "n_unweighted": n_unw[sti],
                        "n_cells": len(cells),
                    }
                )
                continue
            R = num / den
            var_num = 0.0
            for v in cells:
                scores = [
                    acc[(ind, sti, v, p)][0] - R * acc[(ind, sti, v, p)][1] for p in design[v]
                ]
                n = nsc_of.get(v, len(scores))
                if n > 1:
                    mean = sum(scores) / len(scores)
                    var_num += (n / (n - 1)) * sum((s - mean) ** 2 for s in scores)
            se = float(np.sqrt(var_num)) / den
            rse = (se / R) if R > 0 else float("inf")
            rows.append(
                {
                    "state_code": sti,
                    "indicator": ind,
                    "estimate": R,
                    "se": se,
                    "rse": rse,
                    "n_unweighted": n_unw[sti],
                    "n_cells": len(cells),
                }
            )
    return pd.DataFrame(rows)


def compute_state_estimates(person_csv: str | Path, chunksize: int = 100_000) -> pd.DataFrame:
    """Return one row per (state, indicator): estimate, se, rse, n_unweighted, n_cells."""
    return compute_state_estimates_from_chunks(
        iter_plfs_person_csv(str(person_csv), chunksize=chunksize)
    )
