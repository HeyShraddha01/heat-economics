"""Classification and design-key preparation for the official PLFS 2025 person CSV.

The official CSV is read chunked by ``ingest.plfs_csv`` (all source fields preserved
as strings) into ``raw.plfs_person_2025_csv``. This module maps those source fields to
the analysis columns the dbt clean/mart models consume, and is the Python reference
for ``dbt/models/clean/clean_plfs_person_2025.sql`` and for the official design-based
variance in ``analysis.survey.ratio_estimate``.

Authoritative sources for the field semantics (MoSPI):
- ``README2025.docx``: ``MULT / 100`` final weight; ``Zst`` = basic-stratum size,
  ``NSC`` = FSUs surveyed, ``Caph`` = households listed in an SSS, ``Smallh`` =
  households surveyed in an SSS; design-based variance/RSE use these four.
- Annual Report 2025, Appendix D (Annexure-VI): the revamped design selects FSUs by
  SRSWR per month and households by SRSWOR within the second-stage stratum (SSS).
  ``Zst``, ``Caph`` and ``Smallh`` are folded into ``MULT``
  (``MULT = (Zst/NSC) * D * (Caph/Smallh)``, two decimal places); only ``NSC`` is
  additionally required for the with-replacement FPC ``n/(n-1)``.

Field mapping used here:
  pas   -> usual principal activity status (``ps``)
  sas   -> usual subsidiary activity status (``ss``; blank = none)
  acws  -> current weekly status (``cws``)
  ind_pas -> NIC industry of the principal activity; ind_sas -> subsidiary industry
  sec   -> sector (1 rural, 2 urban); st -> state; dc -> district; nss_reg -> NSS region
  mfsu  -> first-stage unit (FSU); sss -> second-stage stratum (SSS)
  strm / grp / sstrm -> stratum / group / sub-stratum
  bstrm -> basic stratum (``D...`` district, ``N...`` NSS region)
  nsc   -> number of FSUs surveyed in the design cell (variance FPC)
  mult  -> multiplier; final weight = MULT / 100
"""

from __future__ import annotations

import pandas as pd

from ingest.plfs import (
    WORK_CODES_US,
    classify_cws,
    classify_usual_status,
    work_status_group,
)

# Source columns the reference requires (subset of the 153-field contract).
SOURCE_COLS = [
    "sec",
    "st",
    "dc",
    "nss_reg",
    "bstrm",
    "strm",
    "grp",
    "sstrm",
    "mfsu",
    "sss",
    "sex",
    "age",
    "pas",
    "sas",
    "acws",
    "ind_pas",
    "ind_sas",
    "nsc",
    "mult",
]


def _to_code(series: pd.Series) -> pd.Series:
    """String code column -> nullable Int64; blank/whitespace -> NA."""
    s = pd.Series(series, dtype="string").str.strip()
    s = s.mask(s.isna() | s.eq(""), pd.NA)
    return pd.to_numeric(s, errors="coerce").astype("Int64")


def _to_num(series: pd.Series) -> pd.Series:
    """String numeric column -> float64; blank/whitespace -> NA."""
    s = pd.Series(series, dtype="string").str.strip()
    s = s.mask(s.isna() | s.eq(""), pd.NA)
    return pd.to_numeric(s, errors="coerce")


def _strip(series: pd.Series) -> pd.Series:
    return pd.Series(series, dtype="string").str.strip()


def design_cell(df: pd.DataFrame) -> pd.Series:
    """The design cell over which the SRSWR variance is computed (stratum x sub-stratum x SSS)."""
    return (
        _strip(df["sec"])
        + "|"
        + _strip(df["st"])
        + "|"
        + _strip(df["strm"])
        + "|"
        + _strip(df["grp"])
        + "|"
        + _strip(df["sstrm"])
        + "|"
        + _strip(df["sss"])
    )


def prepare_official_persons(df: pd.DataFrame) -> pd.DataFrame:
    """Add analysis columns to an official-CSV person frame (source columns stay strings)."""
    missing = [c for c in SOURCE_COLS if c not in df.columns]
    if missing:
        raise ValueError(f"official person frame missing columns: {sorted(missing)}")

    out = df.copy()
    ps = _to_code(out["pas"])
    ss = _to_code(out["sas"])
    cws = _to_code(out["acws"])

    out["weight"] = _to_num(out["mult"]) / 100.0
    out["employed_us"], out["in_lf_us"] = classify_usual_status(ps, ss)
    out["employed_cws"], out["in_lf_cws"] = classify_cws(cws)
    out["status_group"] = work_status_group(ps, ss)

    # Outdoor/informal proxy: agriculture (NIC 01) or construction (NIC 41-43), or
    # casual labour (status 41/51). The industry is taken from the activity that makes
    # the person employed (principal first, else subsidiary).
    work_code = ps.where(
        ps.isin(WORK_CODES_US),
        ss.where(ps.between(81, 99) & ss.isin(WORK_CODES_US)),
    )
    nic_used = _strip(out["ind_pas"]).where(ps.isin(WORK_CODES_US), _strip(out["ind_sas"]))
    nic_div = nic_used.str.slice(0, 2)
    outdoor = work_code.isin((41, 51)) | nic_div.isin(("01", "41", "42", "43"))
    out["outdoor_work"] = outdoor.fillna(False).astype(int)

    # Design keys for variance + geography.
    out["var_stratum"] = design_cell(out)
    out["psu"] = _strip(out["mfsu"])
    out["nsc"] = _to_code(out["nsc"])
    out["sec"] = _to_code(out["sec"])
    out["sex"] = _to_code(out["sex"])
    out["age"] = _to_code(out["age"])
    out["st"] = _strip(out["st"])
    out["dc"] = _strip(out["dc"])
    out["nss_reg"] = _strip(out["nss_reg"])
    out["bstrm"] = _strip(out["bstrm"])
    return out
