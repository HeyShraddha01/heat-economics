"""Synthetic PLFS-shaped microdata with planted ground truth.

Generates person and household fixed-width files that follow
fixtures/layouts/plfs_synthetic_layout.yaml, so the real parser and the dbt models are
exercised end to end. Each district x sector is one stratum (the 2025 design uses the
district as the basic stratum); villages/blocks (FSUs) are the PSUs.

Planted truth: female labour-force participation (usual status, 15+) per stratum. A PSU-level
random effect with mean zero adds clustering, so standard errors are non-trivial.

Usage: python -m fixtures.synthetic_plfs --out data/fixtures --seed 1
"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from ingest.plfs import read_layout

LAYOUT_PATH = Path(__file__).parent / "layouts" / "plfs_synthetic_layout.yaml"

# Employed women: status mix by sector (codes 11 own-account, 21 unpaid helper,
# 51 casual, 31 regular).
STATUS_CODES = np.array([11, 21, 51, 31])
STATUS_MIX = {1: [0.35, 0.30, 0.25, 0.10], 2: [0.25, 0.10, 0.15, 0.50]}
MALE_STATUS_MIX = [0.35, 0.10, 0.25, 0.30]
# NIC division shares for employed women: (agriculture "01", construction "41")
NIC_MIX = {1: (0.70, 0.05), 2: (0.10, 0.05)}
OTHER_NIC = ["10", "13", "47", "85", "86", "96"]
MALE_LFPR = 0.78
UNEMPLOYED_SHARE = 0.03
SUBSIDIARY_SHARE = 0.20  # of employed women, employed only through subsidiary activity
NOT_IN_LF_CODES = np.array([91, 92, 93, 94, 97])

PERSON_COLS = [
    "qtr",
    "visit",
    "sector",
    "st",
    "dist",
    "sss",
    "fsu",
    "hhno",
    "persno",
    "sex",
    "age",
    "ps",
    "ss",
    "cws",
    "nic",
    "nss",
    "nsc",
]
HH_COLS = ["sector", "st", "dist", "fsu", "hhno", "hhsize", "nss", "nsc"]


@dataclass
class Config:
    n_states: int = 5
    districts_per_state: int = 20
    psus_rural: int = 8
    psus_urban: int = 6
    hh_per_psu: int = 8
    psu_effect: float = 0.08
    split_subsample_share: float = 0.3  # strata where NSS != NSC (exercises the /200 branch)


def planted_lfpr(cfg: Config, rng: np.random.Generator) -> pd.DataFrame:
    """Planted female LFPR (usual status, 15+) and population for every stratum."""
    rows = []
    for st in range(1, cfg.n_states + 1):
        state_base = 0.25 + 0.06 * (st - 1)  # 0.25 .. 0.49
        for d in range(1, cfg.districts_per_state + 1):
            rural = float(np.clip(state_base + rng.uniform(-0.08, 0.08), 0.12, 0.62))
            rows.append((st, d, 1, rural, int(rng.integers(800_000, 2_000_000))))
            rows.append((st, d, 2, max(rural - 0.15, 0.10), int(rng.integers(200_000, 900_000))))
    return pd.DataFrame(rows, columns=["st", "dist", "sector", "p_female_lf", "population"])


def _draw_activity(sex: int, age: int, sector: int, p_female: float, rng: np.random.Generator):
    """Return (ps, ss, cws, nic) for one person."""
    if age < 15:
        ps = 91 if age >= 5 else 99
        return ps, None, ps, None
    p_lf = p_female if sex == 2 else MALE_LFPR
    if rng.random() >= p_lf:
        ps = int(rng.choice(NOT_IN_LF_CODES))
        return ps, None, ps, None
    if rng.random() < UNEMPLOYED_SHARE:
        return 81, None, 81, None
    mix = STATUS_MIX[sector] if sex == 2 else MALE_STATUS_MIX
    code = int(rng.choice(STATUS_CODES, p=mix))
    agri, cons = NIC_MIX[sector]
    u = rng.random()
    nic = "01" if u < agri else "41" if u < agri + cons else str(rng.choice(OTHER_NIC))
    if sex == 2 and rng.random() < SUBSIDIARY_SHARE:
        cws = code if rng.random() < 0.5 else 92  # subsidiary work is often missed by CWS
        return int(rng.choice([92, 93])), code, cws, nic
    cws = code if rng.random() < 0.9 else (71 if code in (11, 21) else 72)
    return code, None, cws, nic


def _sample_stratum(row, cfg: Config, rng: np.random.Generator, fsu_start: int):
    n_psu = cfg.psus_rural if row.sector == 1 else cfg.psus_urban
    nsc = n_psu
    nss = n_psu // 2 if rng.random() < cfg.split_subsample_share else n_psu
    persons, households = [], []
    for k in range(n_psu):
        fsu = fsu_start + k
        p_psu = float(
            np.clip(row.p_female_lf + rng.uniform(-cfg.psu_effect, cfg.psu_effect), 0.01, 0.99)
        )
        for hh in range(1, cfg.hh_per_psu + 1):
            size = int(rng.poisson(3.5)) + 1
            households.append((row.sector, row.st, row.dist, fsu, hh, size, nss, nsc))
            for pn in range(1, size + 1):
                sex = int(rng.integers(1, 3))
                age = int(rng.integers(0, 15)) if rng.random() < 0.3 else int(rng.integers(15, 81))
                ps, ss, cws, nic = _draw_activity(sex, age, row.sector, p_psu, rng)
                persons.append(
                    (
                        1,
                        1,
                        row.sector,
                        row.st,
                        row.dist,
                        1,
                        fsu,
                        hh,
                        pn,
                        sex,
                        age,
                        ps,
                        ss,
                        cws,
                        nic,
                        nss,
                        nsc,
                    )
                )
    return persons, households, n_psu


def generate(seed: int = 1, cfg: Config | None = None):
    """Return (persons, households, truth) DataFrames."""
    cfg = cfg or Config()
    rng = np.random.default_rng(seed)
    truth = planted_lfpr(cfg, rng)
    persons, households, fsu = [], [], 1
    for row in truth.itertuples(index=False):
        recs, hh_recs, n_psu = _sample_stratum(row, cfg, rng, fsu)
        fsu += n_psu
        p = pd.DataFrame(recs, columns=PERSON_COLS)
        # Every sampled person in the stratum represents population / n. Real MULT is an
        # integer, so round (relative error ~1e-6).
        divisor = np.where(p["nss"] == p["nsc"], 100, 200)
        p["no_qtr"] = 1
        p["mult"] = np.round(row.population / len(p) * divisor).astype(int)
        persons.append(p)
        h = pd.DataFrame(hh_recs, columns=HH_COLS)
        h["no_qtr"] = 1
        h["mult"] = int(p["mult"].iloc[0])
        households.append(h)
    persons = pd.concat(persons, ignore_index=True)
    households = pd.concat(households, ignore_index=True)
    households.insert(0, "visit", 1)
    households.insert(0, "qtr", 1)
    households.insert(5, "sss", 1)
    return persons, households, truth


def write_fwf(df: pd.DataFrame, fields: list[dict], path: Path) -> None:
    def fmt(v, width):
        if v is None or (isinstance(v, float) and np.isnan(v)):
            return " " * width
        if isinstance(v, float) and v.is_integer():
            v = int(v)
        s = str(v)
        if len(s) > width:
            raise ValueError(f"value {s!r} wider than {width}")
        return s.rjust(width)

    cols = [(f["name"], f["width"]) for f in fields]
    with open(path, "w") as out:
        for rec in df[[c for c, _ in cols]].itertuples(index=False):
            out.write("".join(fmt(v, w) for v, (_, w) in zip(rec, cols, strict=True)) + "\n")


def write_fixture(out_dir: str | Path, seed: int = 1, cfg: Config | None = None) -> dict:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    persons, households, truth = generate(seed, cfg)
    layout = read_layout(LAYOUT_PATH)
    persons = persons.astype(object).where(persons.notna(), None)
    write_fwf(persons, layout["person"]["fields"], out / "SYN_CPERV1.txt")
    write_fwf(households, layout["household"]["fields"], out / "SYN_CHHV1.txt")
    truth.to_csv(out / "truth_strata.csv", index=False)
    meta = {
        "seed": seed,
        "persons": len(persons),
        "households": len(households),
        "population": int(truth["population"].sum()),
    }
    (out / "meta.json").write_text(json.dumps(meta, indent=2))
    return meta


def main() -> None:
    ap = argparse.ArgumentParser(description="Write a synthetic PLFS fixture")
    ap.add_argument("--out", default="data/fixtures")
    ap.add_argument("--seed", type=int, default=1)
    args = ap.parse_args()
    print(json.dumps(write_fixture(args.out, args.seed)))


if __name__ == "__main__":
    main()
