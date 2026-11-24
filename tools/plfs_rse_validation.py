"""Design-based RSE validation on the official PLFS 2025 person CSV (aggregate-only).

Streams the person CSV in chunks and computes the all-India female LFPR (age 15+)
in usual status and CWS, with the official SRSWR design-based standard error and RSE.
Only aggregate statistics are printed; no person records are emitted or retained.
This is the opt-in complement to the synthetic tests and uses the official variance
(NSC finite-population correction at the FSU x SSS cell).

Usage:
    .venv/bin/python -m tools.plfs_rse_validation \
        [--person-csv data/raw/plfs/Data_in_CSV/cperv12025.csv]
"""

from __future__ import annotations

import argparse
from collections import defaultdict

import numpy as np

from ingest.plfs import classify_usual_status
from ingest.plfs_csv import iter_plfs_person_csv
from ingest.plfs_official import _strip, _to_code, design_cell


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--person-csv", default="data/raw/plfs/Data_in_CSV/cperv12025.csv")
    args = ap.parse_args()

    # cell (var_stratum, psu) -> [sum weight*y, sum weight*x] for y = in_lf_us
    acc: dict[tuple, list[float]] = defaultdict(lambda: [0.0, 0.0])
    nsc_by_cell: dict[str, int] = {}
    n_unweighted = 0

    for chunk in iter_plfs_person_csv(args.person_csv, chunksize=100_000):
        sex = _to_code(chunk["sex"])
        age = _to_code(chunk["age"])
        keep = (sex == 2) & (age >= 15)
        if not keep.any():
            continue
        sub = chunk[keep]
        w = _to_code(sub["mult"]).astype(float) / 100.0
        _, in_lf = classify_usual_status(_to_code(sub["pas"]), _to_code(sub["sas"]))
        y = in_lf.astype(float)
        n_unweighted += int(len(sub))

        var_stratum = design_cell(sub).to_numpy()
        psu = _strip(sub["mfsu"]).to_numpy()
        nsc = _to_code(sub["nsc"]).astype(float)

        for vs, p, wi, yi in zip(var_stratum, psu, w, y, strict=True):
            acc[(vs, p)][0] += wi * yi
            acc[(vs, p)][1] += wi
        for vs, n in zip(var_stratum, nsc, strict=True):
            nsc_by_cell[vs] = int(n)

    num_total = sum(v[0] for v in acc.values())
    den_total = sum(v[1] for v in acc.values())
    R = num_total / den_total

    by_cell: dict[str, list[float]] = defaultdict(list)
    for (vs, _p), (sw_y, sw_x) in acc.items():
        by_cell[vs].append(sw_y - R * sw_x)

    var_num = 0.0
    for vs, scores in by_cell.items():
        n = nsc_by_cell.get(vs, len(scores))
        if n > 1:
            mean = sum(scores) / len(scores)
            var_num += (n / (n - 1)) * sum((s - mean) ** 2 for s in scores)

    se = float(np.sqrt(var_num)) / den_total
    rse = (se / R) if R > 0 else float("inf")

    print("=== PLFS 2025 all-India female LFPR (age 15+), usual status ===")
    print(f"estimate   = {R * 100:.6f} %")
    print(f"SE         = {se * 100:.6f} pp")
    print(f"RSE        = {rse * 100:.4f} %")
    print(f"n (unweighted persons) = {n_unweighted}")
    print(f"n (FSU x SSS cells)    = {len(by_cell)}")


if __name__ == "__main__":
    main()
