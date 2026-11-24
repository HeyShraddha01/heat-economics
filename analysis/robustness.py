"""Robustness of the composite index to alternative weightings.

Reuses the reference framework in ``analysis/index.py``. The composite is the
weighted geometric mean of the three normalised components (Exposure, Sensitivity,
1 - Adaptive capacity). Robustness is assessed by:

  - 1,000 seeded Dirichlet weight draws -> per-state rank distribution;
  - leave-one-component-out specifications -> rank shifts and Spearman correlation;
  - top/bottom-quartile classification stability.

All functions are pure and seeded; outputs are reproducibility artifacts, not
statements that the provisional specification is scientifically final.
"""

from __future__ import annotations

import numpy as np
from scipy.stats import rankdata

from analysis.index import dirichlet_draws, weighted_geometric_mean

N_DRAWS = 1000


def composite_ranks(components: np.ndarray, weights: np.ndarray) -> np.ndarray:
    """Rank (1 = highest) each unit under one weight vector (geometric mean)."""
    n = components.shape[0]
    comp = np.array([weighted_geometric_mean(components[j], weights) for j in range(n)])
    return rankdata(-comp, method="average")


def rank_distributions(components: np.ndarray, n_draws: int = N_DRAWS, seed: int = 0):
    """Return (ranks (n_draws, n), weights (n_draws, 3))."""
    weights = dirichlet_draws(3, n_draws=n_draws, seed=seed)
    ranks = np.stack([composite_ranks(components, w) for w in weights])
    return ranks, weights


def summarize_ranks(ranks: np.ndarray) -> dict[str, np.ndarray]:
    """median rank, 90% interval, quartile-stability per unit."""
    n = ranks.shape[1]
    median = np.median(ranks, axis=0)
    lo = np.percentile(ranks, 5, axis=0)
    hi = np.percentile(ranks, 95, axis=0)
    # quartile stability: share of draws in the same quartile as the median rank
    q_median = np.ceil(median / max(1, n // 4)).astype(int)
    q_rank = np.ceil(ranks / max(1, n // 4)).astype(int)
    stability = np.array([np.mean(q_rank[:, j] == q_median[j]) for j in range(n)])
    return {"median": median, "lo": lo, "hi": hi, "stability": stability}


def leave_one_out_ranks(components: np.ndarray) -> dict[str, np.ndarray]:
    """Baseline (equal weights) vs each leave-one-component-out specification."""
    baseline = composite_ranks(components, np.full(3, 1 / 3))
    out: dict[str, np.ndarray] = {"baseline": baseline}
    for drop in range(3):
        idx = [d for d in range(3) if d != drop]
        sub = components[:, idx]
        w = np.full(2, 0.5)
        loo = np.array([weighted_geometric_mean(sub[j], w) for j in range(sub.shape[0])])
        out[f"drop_{drop}"] = rankdata(-loo, method="average")
    return out
