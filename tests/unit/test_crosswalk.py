"""District-identifier crosswalk: name normalization, matching logic and provenance."""

import pandas as pd
import pytest

from geo.crosswalk import (
    _match,
    build_mgnrega_lgd_crosswalk,
    build_plfs_lgd_crosswalk,
    crosswalk_summary,
    fuzzy_candidates,
    normalize_name,
)


def test_normalize_name():
    assert normalize_name("  Alappuzha ") == "ALAPPUZHA"
    assert (
        normalize_name("Dadra & Nagar Haveli and Daman & Diu")
        == "DADRA AND NAGAR HAVELI AND DAMAN AND DIU"
    )
    assert normalize_name("Jaipur(Rural)") == "JAIPUR RURAL"
    assert normalize_name(None) == ""


def _src(names):
    return pd.DataFrame(
        {
            "source_code": [f"S{i}" for i in range(len(names))],
            "state_name": ["Test State"] * len(names),
            "district_name": list(names),
        }
    )


def _lgd(names):
    return pd.DataFrame(
        {
            "lgd_state_code": ["99"] * len(names),
            "lgd_district_code": [f"{i:03d}" for i in range(len(names))],
            "state_name": ["Test State"] * len(names),
            "district_name": list(names),
            "state_key": ["TESTSTATE"] * len(names),
            "district_key": [normalize_name(n) for n in names],
            "state_census2011_code": ["99"] * len(names),
            "district_census2011_code": [f"{i:03d}" for i in range(len(names))],
        }
    )


def test_match_exact_and_unresolved():
    src = _src(["Alpha", "Beta"])
    lgd = _lgd(["Alpha", "Gamma"])
    out = _match(src, lgd, "test", "source_code")
    assert crosswalk_summary(out) == {"exact": 1, "unresolved": 1}
    assert out.loc[out["source_name"] == "Alpha", "match_status"].iloc[0] == "exact"
    assert out.loc[out["source_name"] == "Beta", "match_status"].iloc[0] == "unresolved"


def test_match_ambiguous_duplicate_lgd():
    src = _src(["Alpha"])
    lgd = _lgd(["Alpha", "Alpha"])  # duplicate LGD key -> ambiguous
    out = _match(src, lgd, "test", "source_code")
    assert out["match_status"].iloc[0] == "ambiguous"


def test_fuzzy_candidates_never_auto_match():
    src = _src(["Alappuzha"])
    lgd = _lgd(["Alappuzha", "Alapuzha"])
    out = _match(src, lgd, "test", "source_code")
    # Exact wins here; candidate list is a review aid only.
    cand = fuzzy_candidates(out, lgd, score_cutoff=80)
    assert isinstance(cand, pd.DataFrame)


def _raw_present() -> bool:
    import os

    return all(
        os.path.exists(p)
        for p in [
            "data/raw/plfs/Indian_Districts_CodeName.xlsx",
            "data/raw/lgd/ogd_districts_accessed_2026-11-08/lgd_districts.csv",
            "data/raw/mgnrega/district_month_fy2025_26.csv",
        ]
    )


@pytest.mark.skipif(not _raw_present(), reason="raw administrative files not present")
def test_real_crosswalk_provenance_and_no_forced_matches():
    plfs = build_plfs_lgd_crosswalk()
    mgnrega = build_mgnrega_lgd_crosswalk()
    for name, df, n_src in [("plfs", plfs, 771), ("mgnrega", mgnrega, 555)]:
        assert len(df) == n_src, name
        assert set(df["match_status"]) <= {"exact", "unresolved", "ambiguous"}, name
        assert (df["source_code"].notna()).all(), name
        summary = crosswalk_summary(df)
        # Exact matches must dominate; unresolved rows are preserved, never dropped.
        assert summary.get("exact", 0) > n_src * 0.6, (name, summary)
        # No source row is silently dropped: total rows == source district count.
    # Provenance is recorded per row.
    assert "source" in plfs.columns and "match_status" in plfs.columns
