# Where heat meets women's work

A state/district heat-exposure index for women workers in India: heat and grid stress
(Module A), women's work and unpaid care (Module B), combined into one index. Built locally on
DuckDB + dbt, then ported to Snowflake. Spec: `heat_economics.md`.

## Quick start
```
make setup        # Python 3.11 venv via uv, installs dbt + dev deps
make build        # synthetic fixtures -> data/heat.duckdb -> dbt build (models + data tests)
make test         # pytest (unit + dbt integration); `make test-slow` adds CI-coverage simulation
make transpile-check   # compiled SQL must transpile DuckDB -> Snowflake; bans non-portable SQL
```

## Layout
- `ingest/`: parsers and loaders (`plfs.py` weights + status classification, `load_duckdb.py`)
- `analysis/`: reference implementations (`heat.py` NWS heat index, `survey.py` linearised SEs)
- `fixtures/`: synthetic PLFS generator with planted truth; synthetic layout YAML
- `dbt/`: `clean_*` and `mart_*` models; macros mirror the Python reference code
- `docs/`: claims register, ADRs, `thesis_outline.md` (write-up outline), `ui_design_directives.md` (UI design rules), `build_prompt.md` (agent build prompt)

## Data rules
- PLFS unit-level data must never be committed or redistributed. `data/` is gitignored and a
  pre-commit hook refuses microdata file names.
- Every figure in the brief must trace to `docs/claims_register.csv` with status `verified`.
- All findings are descriptive (correlation, not causation).

## Live site

Deployed on Netlify (auto-deploys from `main`): **<!-- TODO: add live URL -->**

## Cite this work (DOI)

A citable DOI is minted through [Zenodo](https://zenodo.org) by connecting this repository.

1. Sign in to <https://zenodo.org> with GitHub.
2. Go to **Account → GitHub**, find `HeyShraddha01/heat-economics`, and toggle it **On**.
3. Create a GitHub **Release** for tag `v1.0-public`. Zenodo archives it and issues a permanent DOI.
4. Paste the Zenodo-provided badge below, replacing `10.5281/zenodo.XXXXXXX` with the minted DOI.

<!-- Replace with your minted DOI:
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.XXXXXXX.svg)](https://doi.org/10.5281/zenodo.XXXXXXX)
-->
