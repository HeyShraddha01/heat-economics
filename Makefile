PY      := .venv/bin/python
DBT     := .venv/bin/dbt
DBTARGS := --project-dir dbt --profiles-dir dbt
export HEAT_DUCKDB ?= data/heat.duckdb

.PHONY: setup fixture build test test-slow lint transpile-check

setup:
	uv venv --python 3.11
	uv pip install -e ".[dbt,dev]"

fixture:
	$(PY) -m tools.load_fixtures --db $(HEAT_DUCKDB)

build: fixture
	$(DBT) build $(DBTARGS)

test:
	$(PY) -m pytest -q -m "not slow"

test-slow:
	$(PY) -m pytest -q

lint:
	.venv/bin/ruff check .

transpile-check:
	$(DBT) compile $(DBTARGS)
	$(PY) -m tools.transpile_check
