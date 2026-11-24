"""Vulnerability-index framework.

Follows the provisional working specification in
`docs/research/final_calculation_freeze.md`: the composite is
max((Exposure x Sensitivity x (1 - Adaptive capacity))^(1/3), 0.01), with
components winsorised and min-max normalised to [0, 1]. Robustness uses 1,000
seeded Dirichlet weight draws and leave-one-out rank stability. The state
builder supplies adaptive capacity as 1 minus normalized CEA energy shortfall;
this is a user-approved provisional grid-adequacy proxy whose local source
provenance and construct validity remain unresolved (decision log D4/D10).
"""

from __future__ import annotations

import numpy as np

N_DIRICHLET_DRAWS = 1000


def winsorized_minmax(x: np.ndarray, q: float = 0.02) -> np.ndarray:
    """Winsorise at q / 1-q quantiles (default p2/p98 per thesis 5.5), then min-max to [0, 1]."""
    x = np.asarray(x, dtype=float)
    lo, hi = np.quantile(x, [q, 1.0 - q])
    if hi - lo == 0:
        return np.zeros_like(x)
    return (np.clip(x, lo, hi) - lo) / (hi - lo)


def geometric_composite(E: np.ndarray, S: np.ndarray, AC: np.ndarray) -> np.ndarray:
    """(E * S * (1 - AC)) ** (1/3) on normalised components.

    Higher E and S raise the index; higher AC (adaptive capacity) lowers it.
    """
    E = np.asarray(E, dtype=float)
    S = np.asarray(S, dtype=float)
    AC = np.asarray(AC, dtype=float)
    one_minus_ac = np.clip(1.0 - AC, 0.0, 1.0)
    score = (np.clip(E, 0.0, 1.0) * np.clip(S, 0.0, 1.0) * one_minus_ac) ** (1.0 / 3.0)
    return np.maximum(score, 0.01)


def dirichlet_draws(n_dims: int, n_draws: int = N_DIRICHLET_DRAWS, seed: int = 0) -> np.ndarray:
    """`n_draws` weight vectors from Dirichlet(1, ..., 1), seeded for reproducibility."""
    rng = np.random.default_rng(seed)
    return rng.dirichlet(np.ones(n_dims), size=n_draws)


def weighted_geometric_mean(components: np.ndarray, weights: np.ndarray) -> float:
    """Weighted geometric mean, floored at 0.01 after aggregation."""
    c = np.asarray(components, dtype=float)
    w = np.asarray(weights, dtype=float)
    if np.any((c <= 0) & (w > 0)):
        return 0.01
    return float(max(0.01, np.exp(np.sum(w * np.log(np.maximum(c, 1e-300))))))


def _dense_rank(a: np.ndarray) -> np.ndarray:
    order = np.argsort(np.asarray(a, dtype=float), kind="stable")
    ranks = np.empty(len(a), dtype=float)
    ranks[order] = np.arange(len(a))
    return ranks


def spearman(a: np.ndarray, b: np.ndarray) -> float:
    """Spearman rank correlation between two equal-length arrays."""
    ra = _dense_rank(np.asarray(a, dtype=float))
    rb = _dense_rank(np.asarray(b, dtype=float))
    if np.std(ra) == 0 or np.std(rb) == 0:
        return float("nan")
    return float(np.corrcoef(ra, rb)[0, 1])


def leave_one_out_stability(components: np.ndarray, weights: np.ndarray) -> float:
    """Mean Spearman correlation of the full composite vs leave-one-out composites.

    `components` is (n_units, n_dims) normalised to (0, 1]; `weights` is the
    baseline (equal) weight vector. Returns the average rank correlation across
    the n_dims leave-one-out specifications.
    """
    components = np.asarray(components, dtype=float)
    weights = np.asarray(weights, dtype=float)
    n_units, n_dims = components.shape
    base = np.array([weighted_geometric_mean(components[i], weights) for i in range(n_units)])
    corrs = []
    for drop in range(n_dims):
        idx = [d for d in range(n_dims) if d != drop]
        loo = np.array(
            [
                weighted_geometric_mean(components[i][idx], weights[idx] / weights[idx].sum())
                for i in range(n_units)
            ]
        )
        corrs.append(spearman(base, loo))
    return float(np.nanmean(corrs))
