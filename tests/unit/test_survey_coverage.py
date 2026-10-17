"""Statistical properties of the estimator on synthetic data with planted truth."""

import numpy as np
import pandas as pd
import pytest

from analysis.survey import quality_flag, ratio_estimate
from fixtures.synthetic_plfs import Config, generate
from ingest.plfs import prepare_persons


def _female_state_lfpr(seed: int, cfg: Config):
    persons, _, truth = generate(seed, cfg)
    p = prepare_persons(persons)
    p = p[(p["sex"] == 2) & (p["age"] >= 15)].copy()
    p["stratum"] = p["st"] * 1000 + p["dist"] * 10 + p["sector"]
    p["psu"] = p["fsu"]
    p["one"] = 1
    p["lf"] = p["in_lf_us"].astype(int)
    est = ratio_estimate(p, "lf", "one", ["st"])
    t = (
        truth.assign(wp=truth["p_female_lf"] * truth["population"])
        .groupby("st")
        .apply(lambda g: g["wp"].sum() / g["population"].sum(), include_groups=False)
        .rename("truth")
        .reset_index()
    )
    return est.merge(t, on="st")


def test_quality_flags():
    flags = quality_flag([50, 500, 500, 500], [0.05, 0.05, 0.2, 0.3])
    assert list(flags) == ["suppressed", "ok", "caution", "suppressed"]


def test_single_psu_stratum_has_zero_variance_contribution():
    df = pd.DataFrame(
        {
            "stratum": [1, 1, 2],
            "psu": [1, 1, 2],
            "weight": [1.0, 1.0, 1.0],
            "y": [1, 0, 1],
            "x": [1, 1, 1],
            "g": [1, 1, 1],
        }
    )
    out = ratio_estimate(df, "y", "x", ["g"])
    assert out["se"].iloc[0] == 0.0
    assert out["estimate"].iloc[0] == pytest.approx(2 / 3)


@pytest.mark.slow
def test_confidence_interval_coverage():
    cfg = Config(n_states=2, districts_per_state=10)
    hits = []
    for seed in range(200):
        m = _female_state_lfpr(seed, cfg)
        hits.extend(((m["estimate"] - m["truth"]).abs() <= 1.96 * m["se"]).tolist())
    coverage = float(np.mean(hits))
    assert 0.92 <= coverage <= 0.98, coverage
