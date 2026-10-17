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

## Status
Week 0 core done and tested on synthetic data: weights, usual-status/CWS classification,
survey-weighted estimates with SEs and suppression flags, heat-index macro. See
`docs/adr/0001-phase0-spikes.md` for the open feasibility checks.
