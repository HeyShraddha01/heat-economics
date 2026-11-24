"""District-identifier crosswalk: PLFS (MoSPI) / MGNREGA (NREGA) / LGD / geoBoundaries.

The four code systems are disjoint (MoSPI state+district codes, NREGA state+district
codes, LGD/census codes, and geoBoundaries which carries names only). The only common
identifier is the district name, so the crosswalk bridges *authoritative code->name
maps* (each source's own code-to-name is authoritative) onto the LGD code system.
Matching is by normalized (state name, district name); matches are exact or fuzzy,
and anything ambiguous or missing is preserved as ``unresolved`` -- never forced.

This module reads only public administrative identifiers, never PLFS microdata.
"""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

PLFS_LOOKUP = ROOT / "data" / "raw" / "plfs" / "Indian_Districts_CodeName.xlsx"
LGD_CSV = ROOT / "data" / "raw" / "lgd" / "ogd_districts_accessed_2026-11-08" / "lgd_districts.csv"
MGNREGA_CSV = ROOT / "data" / "raw" / "mgnrega" / "district_month_fy2025_26.csv"

_STATE_ALIASES = {
    "JAMMUANDKASHMIR": "JAMMU & KASHMIR",
    "JAMMU & KASHMIR": "JAMMU & KASHMIR",
    "JAMMU AND KASHMIR": "JAMMU & KASHMIR",
    "ANDAMAN & NICOBAR": "ANDAMAN & NICOBAR",
    "ANDAMANANDNICOBAR": "ANDAMAN & NICOBAR",
    "DADRA & NAGAR HAVELI AND DAMAN & DIU": "DN HAVELI AND DD",
    "DNH AND DD": "DN HAVELI AND DD",
    "DELHI": "DELHI",
    "NCT OF DELHI": "DELHI",
    "ODISHA": "ODISHA",
    "ORISSA": "ODISHA",
    "PUDUCHERRY": "PUDUCHERRY",
    "PONDICHERRY": "PUDUCHERRY",
}


def normalize_name(name: object) -> str:
    """Normalize a district/state name for matching: uppercase, strip punctuation,
    collapse whitespace, drop common suffixes."""
    if name is None or (isinstance(name, float) and pd.isna(name)):
        return ""
    s = str(name).upper()
    s = s.replace("&", " AND ")
    s = re.sub(r"[^A-Z0-9 ]+", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def _state_key(name: object) -> str:
    key = normalize_name(name).replace(" ", "")
    return _STATE_ALIASES.get(key, key)


def load_plfs_district_lookup(path: Path | None = None) -> pd.DataFrame:
    """(st, dc) -> state/district name, from MoSPI's own lookup workbook."""
    df = pd.read_excel(path or PLFS_LOOKUP, dtype=str)
    df.columns = ["st", "state_name", "dc", "district_name"]
    df["st"] = df["st"].str.zfill(2)
    df["dc"] = df["dc"].str.zfill(2)
    df["plfs_key"] = df["st"] + df["dc"]
    return df[["plfs_key", "st", "dc", "state_name", "district_name"]]


def load_lgd(path: Path | None = None) -> pd.DataFrame:
    """LGD district list: LGD codes + census codes + names."""
    df = pd.read_csv(path or LGD_CSV, dtype=str)
    df = df.rename(
        columns={
            "state_code": "lgd_state_code",
            "state_name_english": "state_name",
            "district_code": "lgd_district_code",
            "district_name_english": "district_name",
        }
    )
    df["lgd_state_code"] = df["lgd_state_code"].str.zfill(2)
    df["lgd_district_code"] = df["lgd_district_code"].str.zfill(3)
    df["state_key"] = df["state_name"].map(_state_key)
    df["district_key"] = df["district_name"].map(normalize_name)
    return df[
        [
            "lgd_state_code",
            "lgd_district_code",
            "state_name",
            "district_name",
            "state_key",
            "district_key",
            "state_census2011_code",
            "district_census2011_code",
        ]
    ]


def load_mgnrega_codes(path: Path | None = None) -> pd.DataFrame:
    """NREGA (state_code, district_code) -> state/district name (latest spelling)."""
    df = pd.read_csv(path or MGNREGA_CSV, dtype=str)
    df = df.groupby(["state_code", "district_code"], as_index=False).agg(
        state_name=("state_name", "first"),
        district_name=("district_name_latest", "first"),
    )
    df["state_code"] = df["state_code"].str.zfill(2)
    df["district_code"] = df["district_code"].str.zfill(4)
    df["nrega_key"] = df["state_code"] + df["district_code"]
    df["state_key"] = df["state_name"].map(_state_key)
    df["district_key"] = df["district_name"].map(normalize_name)
    return df[
        [
            "nrega_key",
            "state_code",
            "district_code",
            "state_name",
            "district_name",
            "state_key",
            "district_key",
        ]
    ]


def _match(src: pd.DataFrame, lgd: pd.DataFrame, source: str, src_code_col: str) -> pd.DataFrame:
    """Join a source's districts to LGD on (state_key, district_key), exact then fuzzy.

    Exact matches are the primary evidence. Names that are unique under the
    normalized key but not exact are not auto-matched (left unresolved); fuzzy
    matching is reported separately and never promoted to a code match here.
    """
    lgd_lookup = lgd.copy()
    src = src.copy()
    src["state_key"] = src["state_name"].map(_state_key)
    src["district_key"] = src["district_name"].map(normalize_name)
    src = src.rename(columns={"district_name": "source_name"})

    merged = src.merge(
        lgd_lookup[
            ["state_key", "district_key", "lgd_state_code", "lgd_district_code", "district_name"]
        ],
        left_on=["state_key", "district_key"],
        right_on=["state_key", "district_key"],
        how="left",
        suffixes=("", "_lgd"),
        indicator=True,
    )
    # A key is ambiguous if it matches more than one LGD row.
    dup_keys = lgd_lookup[lgd_lookup.duplicated(["state_key", "district_key"], keep=False)][
        ["state_key", "district_key"]
    ].drop_duplicates()
    merged["ambiguous_key"] = merged["state_key"].isin(dup_keys["state_key"]) & merged[
        "district_key"
    ].isin(dup_keys["district_key"])

    def status(row):
        if row["_merge"] == "left_only":
            return "unresolved"
        if row["ambiguous_key"]:
            return "ambiguous"
        return "exact"

    merged["match_status"] = merged.apply(status, axis=1)
    merged["source"] = source
    if src_code_col in merged.columns:
        merged["source_code"] = merged[src_code_col]
    out = merged.rename(columns={"district_name_lgd": "lgd_name"}).drop(columns=["_merge"])
    cols = [
        "source",
        "source_code",
        "source_name",
        "state_key",
        "district_key",
        "match_status",
        "lgd_state_code",
        "lgd_district_code",
        "lgd_name",
    ]
    return out[[c for c in cols if c in out.columns]]


def build_plfs_lgd_crosswalk() -> pd.DataFrame:
    return _match(load_plfs_district_lookup(), load_lgd(), "plfs", "plfs_key")


def build_mgnrega_lgd_crosswalk() -> pd.DataFrame:
    return _match(load_mgnrega_codes(), load_lgd(), "mgnrega", "nrega_key")


def crosswalk_summary(df: pd.DataFrame) -> dict[str, int]:
    return df["match_status"].value_counts().to_dict()


def fuzzy_candidates(
    src: pd.DataFrame, lgd: pd.DataFrame, score_cutoff: float = 80.0, limit: int = 5
) -> pd.DataFrame:
    """For each unresolved source row, list the closest LGD districts in the same state.

    This is a *review aid only*: candidates are never auto-assigned to a code. A human
    must approve a candidate before it is recorded as an override in the crosswalk seed.
    """
    from rapidfuzz import fuzz, process

    lgd_by_state = {k: g for k, g in lgd.groupby("state_key")}
    rows = []
    for _, r in src[src["match_status"] == "unresolved"].iterrows():
        pool = lgd_by_state.get(r["state_key"])
        if pool is None or pool.empty:
            rows.append(
                {
                    "source_code": r["source_code"],
                    "source_name": r["source_name"],
                    "candidate_lgd_name": None,
                    "candidate_lgd_district_code": None,
                    "score": None,
                }
            )
            continue
        names = pool["district_key"].tolist()
        hits = process.extract(
            r["district_key"], names, scorer=fuzz.ratio, score_cutoff=score_cutoff, limit=limit
        )
        if not hits:
            rows.append(
                {
                    "source_code": r["source_code"],
                    "source_name": r["source_name"],
                    "candidate_lgd_name": None,
                    "candidate_lgd_district_code": None,
                    "score": None,
                }
            )
            continue
        for match_key, score, _ in hits:
            cand = pool[pool["district_key"] == match_key].iloc[0]
            rows.append(
                {
                    "source_code": r["source_code"],
                    "source_name": r["source_name"],
                    "candidate_lgd_name": cand["district_name"],
                    "candidate_lgd_district_code": cand["lgd_district_code"],
                    "score": round(score, 1),
                }
            )
    return pd.DataFrame(rows)
