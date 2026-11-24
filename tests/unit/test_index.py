"""Vulnerability-index framework: normalisation, composite, robustness, rank stability."""

import numpy as np
import pytest

from analysis.index import (
    dirichlet_draws,
    geometric_composite,
    leave_one_out_stability,
    spearman,
    weighted_geometric_mean,
    winsorized_minmax,
)


def test_winsorized_minmax_bounds():
    x = np.array([0.0, 1.0, 2.0, 3.0, 100.0])
    y = winsorized_minmax(x, q=0.2)
    assert y.min() == pytest.approx(0.0)
    assert y.max() == pytest.approx(1.0)


def test_geometric_composite_direction():
    # Higher AC lowers the composite; higher E/S raise it.
    base = geometric_composite(np.array([0.5]), np.array([0.5]), np.array([0.5]))
    assert geometric_composite(np.array([0.5]), np.array([0.5]), np.array([0.9])) < base
    assert geometric_composite(np.array([0.9]), np.array([0.5]), np.array([0.5])) > base


def test_geometric_composite_identity():
    # E=S=(1-AC)=c -> composite == c
    out = geometric_composite(np.array([0.3]), np.array([0.3]), np.array([0.7]))
    assert out[0] == pytest.approx(0.3)


def test_dirichlet_draws_seeded_and_normalised():
    d1 = dirichlet_draws(3, n_draws=100, seed=42)
    d2 = dirichlet_draws(3, n_draws=100, seed=42)
    assert d1.shape == (100, 3)
    np.testing.assert_allclose(d1, d2)
    np.testing.assert_allclose(d1.sum(axis=1), np.ones(100))


def test_weighted_geometric_mean():
    assert weighted_geometric_mean(np.array([0.25, 0.25]), np.array([0.5, 0.5])) == pytest.approx(
        0.25
    )


def test_spearman_perfect_and_reversed():
    assert spearman(np.array([1, 2, 3]), np.array([3, 6, 9])) == pytest.approx(1.0)
    assert spearman(np.array([1, 2, 3]), np.array([3, 2, 1])) == pytest.approx(-1.0)


def test_leave_one_out_stability_high_when_components_agree():
    rng = np.random.default_rng(0)
    components = rng.uniform(0.1, 0.9, size=(50, 3))
    weights = np.array([1 / 3, 1 / 3, 1 / 3])
    stability = leave_one_out_stability(components, weights)
    assert 0.5 <= stability <= 1.0
