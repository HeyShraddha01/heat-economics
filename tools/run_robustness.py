"""Run the index robustness analysis and write docs/research/robustness_report.md.

Usage: .venv/bin/python -m tools.run_robustness
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from analysis.index import spearman
from analysis.robustness import leave_one_out_ranks, rank_distributions, summarize_ranks
from tools.build_state_index import build_index

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "research" / "robustness_report.md"


def _sensitive_states(idx: pd.DataFrame, summ: dict[str, np.ndarray]) -> list[str]:
    width = summ["hi"] - summ["lo"]
    order = np.argsort(-width)
    top = [idx.iloc[i]["state"] for i in order[:5]]
    return top


def main() -> None:
    idx = build_index()
    components = np.column_stack(
        [
            idx["exposure"].to_numpy(),
            idx["sensitivity"].to_numpy(),
            np.clip(1.0 - idx["adaptive_capacity"].to_numpy(), 0.0, 1.0),
        ]
    )

    ranks, weights = rank_distributions(components, n_draws=1000, seed=0)
    summ = summarize_ranks(ranks)

    loo = leave_one_out_ranks(components)
    corr = {k: float(spearman(loo["baseline"], v)) for k, v in loo.items() if k != "baseline"}

    # AC sensitivity: no-AC (E x S) vs baseline
    no_ac = np.maximum(
        np.sqrt(np.clip(components[:, 0], 0.0, 1.0) * np.clip(components[:, 1], 0.0, 1.0)), 0.01
    )
    no_ac_rank = np.argsort(np.argsort(-no_ac)) + 1
    baseline_rank = np.argsort(np.argsort(-idx["composite"].to_numpy())) + 1
    ac_spearman = float(spearman(baseline_rank, no_ac_rank))

    # top-quartile classification stability
    n = len(idx)
    q_rank = np.ceil(ranks / max(1, n // 4)).astype(int)
    top_share = np.array([np.mean(q_rank[:, j] == 1) for j in range(n)])

    lines: list[str] = []
    lines.append("# Index robustness report\n")
    lines.append(f"States: {n} (provisional 33-state index). Seed: 0. Draws: 1000.\n")
    lines.append("## Method\n")
    lines.append(
        "- Baseline composite = cube root of E × S × (1 − AC), with final score floored at 0.01.\n"
    )
    lines.append(
        "- Dirichlet(1,1,1) draws over the three components; per-state rank distribution.\n"
    )
    lines.append(
        "- Leave-one-component-out specifications; Spearman rank correlation vs baseline.\n"
    )
    lines.append("- AC sensitivity: drop adaptive capacity (E x S only).\n")
    lines.append("\n## Ranking distributions (median rank, 90% interval, quartile stability)\n")
    lines.append("| State | Median rank | 90% interval | Quartile stability |")
    lines.append("|---|---|---|---|")
    order = np.argsort(summ["median"])
    for i in order:
        s = idx.iloc[i]
        lines.append(
            f"| {s['state']} | {summ['median'][i]:.0f} | "
            f"{summ['lo'][i]:.0f}–{summ['hi'][i]:.0f} | "
            f"{summ['stability'][i] * 100:.0f}% |"
        )
    lines.append("\n## Top-quartile membership (share of draws in the top quartile)\n")
    top_order = np.argsort(-top_share)
    for i in top_order[:10]:
        s = idx.iloc[i]
        lines.append(f"- {s['state']}: {top_share[i] * 100:.0f}%")

    lines.append("\n## Leave-one-out and AC sensitivity (Spearman vs baseline)\n")
    for k, c in corr.items():
        lines.append(f"- {k}: Spearman ρ = {c:.3f}")
    lines.append(f"- no adaptive capacity (E x S): Spearman ρ = {ac_spearman:.3f}")
    lines.append("\n## States with the widest rank interval (most sensitive)\n")
    for s in _sensitive_states(idx, summ):
        lines.append(f"- {s}")
    lines.append("\n## Interpretation\n")
    lines.append(
        "Statistical stability (rank persistence under weight uncertainty) is not evidence of "
        "methodological validity. The user retained the provisional AC proxy and both labour "
        "indicators for this version; see decision_log.md D4-D7 for limitations.\n"
    )

    OUT.write_text("\n".join(lines) + "\n")
    print(f"wrote {OUT}")

    # concise console summary
    print("\n=== rank stability (top 5 by median) ===")
    for i in order[:5]:
        s = idx.iloc[i]
        print(
            f"  {s['state']:<20s} median {summ['median'][i]:.0f}  "
            f"interval {summ['lo'][i]:.0f}-{summ['hi'][i]:.0f}  "
            f"stability {summ['stability'][i] * 100:.0f}%"
        )
    print("\n=== most sensitive (widest interval) ===")
    for s in _sensitive_states(idx, summ):
        print(f"  {s}")
    print(f"\nSpearman vs baseline: {corr}")
    print(f"no-AC Spearman = {ac_spearman:.3f}")


if __name__ == "__main__":
    main()
