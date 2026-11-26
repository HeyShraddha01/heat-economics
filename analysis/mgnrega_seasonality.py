"""Descriptive within-district MGNREGA peak-vs-baseline seasonality analysis (RQ4 / H2).

Evaluates whether women's share of MGNREGA person-days and total monthly person-days
differ between peak-heat months (default April-June) and cooler baseline months
(default January-March) within the same district.

Descriptive programme participation only; partial 30-state coverage; not causal.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import numpy as np
import pandas as pd

DESCRIPTIVE_CAVEAT = (
    "Descriptive within-district comparison; partial 30-state coverage; not causal."
)

REQUIRED_MGNREGA_COLS = (
    "state_code",
    "district_code",
    "month_num",
    "persondays_in_month",
    "women_persondays_in_month",
    "women_share_of_month_persondays",
)

JOIN_KEYS = ("district_key", "year", "month_num")


def _filter_valid_rows(df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """Exclude rows flagged for FYTD decrease or non-positive monthly person-days."""
    missing = [col for col in REQUIRED_MGNREGA_COLS if col not in df.columns]
    if missing:
        raise ValueError(f"MGNREGA DataFrame missing required columns: {sorted(missing)}")

    if "flag_fytd_decrease_vs_prev_month" in df.columns:
        fytd_decrease = df["flag_fytd_decrease_vs_prev_month"].fillna(False).astype(bool)
    else:
        fytd_decrease = pd.Series(False, index=df.index, dtype=bool)

    persondays = pd.to_numeric(df["persondays_in_month"], errors="coerce")
    women_persondays = pd.to_numeric(df["women_persondays_in_month"], errors="coerce")
    women_share = pd.to_numeric(df["women_share_of_month_persondays"], errors="coerce")

    excluded = (
        fytd_decrease
        | persondays.isna()
        | (persondays <= 0)
        | women_persondays.isna()
        | (women_persondays < 0)
        | women_share.isna()
    )
    n_excluded = int(excluded.sum())

    valid = df.loc[~excluded].copy()
    valid["month_num"] = pd.to_numeric(valid["month_num"], errors="coerce").astype("Int64")
    valid["persondays_in_month"] = persondays.loc[~excluded].astype(float)
    valid["women_persondays_in_month"] = women_persondays.loc[~excluded].astype(float)
    valid["women_share_of_month_persondays"] = women_share.loc[~excluded].astype(float)
    return valid, n_excluded


def district_peak_vs_baseline(
    df: pd.DataFrame,
    peak_months: Sequence[int] = (4, 5, 6),
    baseline_months: Sequence[int] = (1, 2, 3),
) -> tuple[pd.DataFrame, int]:
    """Return district-level paired peak-vs-baseline metrics and excluded-row count."""
    valid, n_excluded = _filter_valid_rows(df)
    peak_set = {int(m) for m in peak_months}
    base_set = {int(m) for m in baseline_months}

    def _agg_window(sub: pd.DataFrame, prefix: str) -> pd.DataFrame:
        if sub.empty:
            return pd.DataFrame(
                columns=[
                    "state_code",
                    "district_code",
                    f"{prefix}_months_n",
                    f"{prefix}_persondays_mean",
                    f"{prefix}_women_persondays_mean",
                    f"{prefix}_women_share",
                ]
            )
        grouped = sub.groupby(["state_code", "district_code"], as_index=False).agg(
            months_n=("month_num", "count"),
            total_persondays=("persondays_in_month", "sum"),
            total_women_persondays=("women_persondays_in_month", "sum"),
            mean_persondays=("persondays_in_month", "mean"),
            mean_women_persondays=("women_persondays_in_month", "mean"),
        )
        grouped[f"{prefix}_women_share"] = (
            grouped["total_women_persondays"] / grouped["total_persondays"]
        )
        return grouped.rename(
            columns={
                "months_n": f"{prefix}_months_n",
                "mean_persondays": f"{prefix}_persondays_mean",
                "mean_women_persondays": f"{prefix}_women_persondays_mean",
            }
        )[
            [
                "state_code",
                "district_code",
                f"{prefix}_months_n",
                f"{prefix}_persondays_mean",
                f"{prefix}_women_persondays_mean",
                f"{prefix}_women_share",
            ]
        ]

    peak_agg = _agg_window(valid[valid["month_num"].isin(peak_set)], "peak")
    base_agg = _agg_window(valid[valid["month_num"].isin(base_set)], "baseline")

    paired = peak_agg.merge(base_agg, on=["state_code", "district_code"], how="inner")
    paired = paired.sort_values(["state_code", "district_code"]).reset_index(drop=True)
    if paired.empty:
        paired["women_share_diff_pp"] = pd.Series(dtype=float)
        paired["persondays_ratio"] = pd.Series(dtype=float)
        return paired, n_excluded

    paired["women_share_diff_pp"] = (
        paired["peak_women_share"] - paired["baseline_women_share"]
    ) * 100.0
    paired["persondays_ratio"] = paired["peak_persondays_mean"] / paired["baseline_persondays_mean"]
    return paired, n_excluded


def compare_peak_vs_baseline(
    df: pd.DataFrame,
    peak_months: Sequence[int] = (4, 5, 6),
    baseline_months: Sequence[int] = (1, 2, 3),
    n_boot: int = 1000,
    seed: int = 0,
) -> dict[str, Any]:
    """Compare within-district MGNREGA women's share and person-days across two month windows.

    Excludes rows where ``flag_fytd_decrease_vs_prev_month`` is True or
    ``persondays_in_month <= 0``, pairs districts with valid observations in both windows,
    and computes seeded bootstrap 95% confidence intervals on median differences/ratios.
    """
    if n_boot <= 0:
        raise ValueError("n_boot must be positive")

    paired, n_excluded = district_peak_vs_baseline(
        df, peak_months=peak_months, baseline_months=baseline_months
    )
    n_paired = len(paired)
    if n_paired == 0:
        return {
            "n_districts_paired": 0,
            "n_rows_excluded": n_excluded,
            "median_women_share_diff_pp": None,
            "ci95_lo_pp": None,
            "ci95_hi_pp": None,
            "median_persondays_ratio": None,
            "ratio_ci95_lo": None,
            "ratio_ci95_hi": None,
            "verdict": "null_within_ci",
            "caveat": DESCRIPTIVE_CAVEAT,
        }

    diffs = paired["women_share_diff_pp"].to_numpy(dtype=float)
    ratios = paired["persondays_ratio"].to_numpy(dtype=float)

    median_diff = float(np.median(diffs))
    median_ratio = float(np.median(ratios))

    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n_paired, size=(n_boot, n_paired))
    boot_diffs = np.median(diffs[idx], axis=1)
    boot_ratios = np.median(ratios[idx], axis=1)

    ci95_lo_pp, ci95_hi_pp = (float(x) for x in np.percentile(boot_diffs, [2.5, 97.5]))
    ratio_ci95_lo, ratio_ci95_hi = (float(x) for x in np.percentile(boot_ratios, [2.5, 97.5]))

    if ci95_lo_pp > 0.0:
        verdict = "higher_in_peak"
    elif ci95_hi_pp < 0.0:
        verdict = "lower_in_peak"
    else:
        verdict = "null_within_ci"

    return {
        "n_districts_paired": n_paired,
        "n_rows_excluded": n_excluded,
        "median_women_share_diff_pp": median_diff,
        "ci95_lo_pp": ci95_lo_pp,
        "ci95_hi_pp": ci95_hi_pp,
        "median_persondays_ratio": median_ratio,
        "ratio_ci95_lo": ratio_ci95_lo,
        "ratio_ci95_hi": ratio_ci95_hi,
        "verdict": verdict,
        "caveat": DESCRIPTIVE_CAVEAT,
    }


def join_mgnrega_with_heat(
    mgnrega_df: pd.DataFrame,
    weather_monthly_df: pd.DataFrame,
) -> pd.DataFrame:
    """Join district-month MGNREGA rows to monthly heat counts without inventing districts."""
    missing_left = [col for col in JOIN_KEYS if col not in mgnrega_df.columns]
    if missing_left:
        raise ValueError(f"mgnrega_df missing join columns: {sorted(missing_left)}")
    missing_right = [col for col in JOIN_KEYS if col not in weather_monthly_df.columns]
    if missing_right:
        raise ValueError(f"weather_monthly_df missing join columns: {sorted(missing_right)}")

    joined = mgnrega_df.merge(
        weather_monthly_df,
        on=list(JOIN_KEYS),
        how="inner",
        suffixes=("", "_weather"),
    )
    return joined.sort_values(list(JOIN_KEYS)).reset_index(drop=True)
