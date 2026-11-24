"""Composite-index robustness functions (pure, seeded)."""

import numpy as np

from analysis.robustness import (
    composite_ranks,
    leave_one_out_ranks,
    rank_distributions,
    summarize_ranks,
)


def test_composite_ranks_highest_first():
    # three units with clear ordering under equal weights
    comp = np.array([[0.9, 0.9, 0.9], [0.5, 0.5, 0.5], [0.1, 0.1, 0.1]])
    ranks = composite_ranks(comp, np.full(3, 1 / 3))
    assert ranks[0] == 1 and ranks[1] == 2 and ranks[2] == 3


def test_rank_distributions_shape_and_seed():
    rng_comp = np.random.default_rng(1).uniform(0.2, 0.9, size=(10, 3))
    ranks_a, _ = rank_distributions(rng_comp, n_draws=50, seed=0)
    ranks_b, _ = rank_distributions(rng_comp, n_draws=50, seed=0)
    assert ranks_a.shape == (50, 10)
    assert np.array_equal(ranks_a, ranks_b)  # seeded -> reproducible


def test_summarize_ranks_bounds():
    ranks = np.tile(np.arange(1, 11), (20, 1))  # 20 draws, fixed ranking
    summ = summarize_ranks(ranks)
    assert np.all(summ["median"] == np.arange(1, 11))
    assert np.all(summ["lo"] == np.arange(1, 11))
    assert np.all(summ["stability"] == 1.0)


def test_leave_one_out_ranks_keys():
    comp = np.random.default_rng(2).uniform(0.2, 0.9, size=(8, 3))
    loo = leave_one_out_ranks(comp)
    assert set(loo) == {"baseline", "drop_0", "drop_1", "drop_2"}
    assert all(v.shape == (8,) for v in loo.values())
