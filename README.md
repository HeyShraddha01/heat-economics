# Where heat meets women's work

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25023298.svg)](https://doi.org/10.5281/zenodo.25023298)

**Where Heat Meets Women's Work** is an applied research project that maps the intersection of
extreme heat, women's employment, and adaptive capacity across India's states and districts. It
combines climate data, survey-based labour indicators, and grid/electricity data into a
provisional composite vulnerability index, an interactive web atlas, and a reproducible
DuckDB + dbt pipeline.

> All findings are **descriptive co-occurrence** (correlation), not causal claims. The composite
> index is **provisional** and is presented alongside its limitations in the dashboard.

## Highlights

- **11 years** of NASA POWER daily climate (21.6M cell-days) aggregated to state and district.
- Survey-weighted **PLFS 2025** labour estimates that reproduce the official **40.0%** female LFPR.
- A provisional state-level heat-vulnerability index over **33 states**, with **90% rank intervals**
  from 1,000 Dirichlet weighting draws.
- A **326-district** map layer and a three-route static dashboard (Overview / State / Heat & grid).

## Live site

Deployed on Netlify (auto-deploys from `main`): [heateconomics.netlify.app](https://heateconomics.netlify.app/)

## Repository layout

- `ingest/` — parsers and loaders (`plfs.py` weights + status classification, `load_duckdb.py`, power-report extractors)
- `analysis/` — Python reference implementations (`heat.py` NWS heat index, `survey.py` linearised SEs, `index.py`, `robustness.py`)
- `fixtures/` — synthetic PLFS generator with planted truth; synthetic layout YAML
- `dbt/` — `clean_*` and `mart_*` models; macros mirror the Python reference code
- `geo/` — district/state crosswalk and area-weighted population mapping
- `tools/` — CLI builders/loaders/checks (`build_state_index.py`, `refresh_snapshot.py`, etc.)
- `web/` — Next.js static dashboard (see `web/`)
- `docs/` — methodology, data sources, reproducibility, research records

## Quick start

```bash
make setup            # Python 3.11 venv via uv, installs dbt + dev deps
make build            # synthetic fixtures -> data/heat.duckdb -> dbt build (models + data tests)
make test             # pytest (unit + dbt integration); `make test-slow` adds the full suite
make transpile-check  # compiled SQL must transpile DuckDB -> Snowflake; bans non-portable SQL
```

## Documentation

- [Methodology](docs/METHODOLOGY.md) — index construction, survey estimation, robustness
- [Data sources](docs/DATA_SOURCES.md) — every source, period, licence, and limitation
- [Reproducibility](docs/REPRODUCIBILITY.md) — environment, data acquisition, pipeline execution
- [Implementation matrix](docs/research/implementation_matrix.md) — implemented vs. open work
- [Decision log](docs/research/decision_log.md) — D1–D13 methodology decisions
- [Claims register](docs/claims_register.csv) — every external figure with verification status

## Data rules

- PLFS unit-level data must never be committed or redistributed. `data/` is gitignored and a
  pre-commit hook refuses microdata file names.
- Every figure in the brief must trace to `docs/claims_register.csv` with status `verified`.
- All findings are descriptive (correlation, not causation).

## License

Source code and documentation are **MIT**. Third-party geographic boundary assets under
`web/public/data/` retain their original licences (ODbL 1.0 — see
[`web/public/data/BOUNDARIES_NOTICE.md`](web/public/data/BOUNDARIES_NOTICE.md)). External
statistical datasets remain subject to their publishers' terms; no restricted microdata is
distributed here. See [LICENSE](LICENSE).

## Citing this work

> Dangwal, S. (2026). *Where Heat Meets Women's Work* (Version v1.2.0) [Software].
> Zenodo. https://doi.org/10.5281/zenodo.25023298

Machine-readable citation metadata is provided in [CITATION.cff](CITATION.cff).
