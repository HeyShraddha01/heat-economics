"""Design-based ratio estimation with Taylor-linearised standard errors.

Reference implementation for dbt/models/mart/mart_plfs_estimates.sql. Domains (e.g. sex)
that cut across PSUs are handled by zero-filling: every PSU in the design contributes a
linearised score, zero when it has no members in the domain.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

SUPPRESS_MIN_N = 100
SUPPRESS_MAX_RSE = 0.25
CAUTION_RSE = 0.15


def quality_flag(n_unweighted, rse):
    n = np.asarray(n_unweighted)
    r = np.asarray(rse, dtype=float)
    return np.where(
        (n < SUPPRESS_MIN_N) | ~np.isfinite(r) | (r > SUPPRESS_MAX_RSE),
        "suppressed",
        np.where(r > CAUTION_RSE, "caution", "ok"),
    )


def ratio_estimate(
    df: pd.DataFrame,
    num: str,
    den: str,
    by: list[str],
    strata: str = "stratum",
    psu: str = "psu",
    weight: str = "weight",
    n_column: str | None = None,
) -> pd.DataFrame:
    """Estimate sum(w*num)/sum(w*den) for each domain in `by`.

    `num` and `den` are numeric columns (typically 0/1 indicators, with num <= den).

    The variance uses the with-replacement ratio-MSE form
    ``sum_h n_h/(n_h-1) * sum_i (z_hi - zbar_h)^2 / X^2`` over first-stage units
    (PSUs), which matches the official PLFS SRSWR design. `n_h` is the number of
    surveyed PSUs in each design cell: by default it is counted from `psu`, but for
    the official design it is taken from `n_column` (the NSC field, constant within a
    design cell) so void/casualty FSUs are handled as MoSPI documents.
    """
    w = df[weight].to_numpy(float)
    y = df[num].to_numpy(float)
    x = df[den].to_numpy(float)
    psu_key = df[[strata, psu]].drop_duplicates()
    if n_column is None:
        n_h = psu_key.groupby(strata)[psu].transform("size").to_numpy()
    else:
        n_h = psu_key[strata].map(df.groupby(strata)[n_column].max()).to_numpy(float)
    psu_index = pd.MultiIndex.from_frame(psu_key)

    rows = []
    for key, idx in df.groupby(by, sort=True).indices.items():
        key = key if isinstance(key, tuple) else (key,)
        wy, wx = w[idx] * y[idx], w[idx] * x[idx]
        Y, X = wy.sum(), wx.sum()
        if X == 0:
            continue
        R = Y / X
        scores = (
            pd.DataFrame(
                {strata: df[strata].to_numpy()[idx], psu: df[psu].to_numpy()[idx], "z": wy - R * wx}
            )
            .groupby([strata, psu])["z"]
            .sum()
            .reindex(psu_index, fill_value=0.0)
        )
        z = scores.to_numpy()
        zbar = pd.Series(z).groupby(psu_key[strata].to_numpy()).transform("mean").to_numpy()
        with np.errstate(divide="ignore", invalid="ignore"):
            fpc = np.where(n_h > 1, n_h / (n_h - 1), 0.0)
        var = np.sum(fpc * (z - zbar) ** 2) / X**2
        se = float(np.sqrt(var))
        rows.append(
            dict(zip(by, key, strict=True))
            | {
                "estimate": R,
                "se": se,
                "rse": se / R if R > 0 else np.inf,
                "n_unweighted": int((x[idx] > 0).sum()),
                "num_total": Y,
                "den_total": X,
            }
        )
    out = pd.DataFrame(rows)
    out["flag"] = quality_flag(out["n_unweighted"], out["rse"])
    return out
