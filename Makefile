PY      := .venv/bin/python
DBT     := .venv/bin/dbt
DBTARGS := --project-dir dbt --profiles-dir dbt
export HEAT_DUCKDB ?= data/heat.duckdb
MGNREGA_DB ?= data/mgnrega_analytics.duckdb
MGNREGA_CSV ?= data/raw/mgnrega/district_month_fy2025_26.csv
POWER_DB ?= data/power_analytics.duckdb
POWER_SOURCE_DIR ?= data/raw/nasa_power

.PHONY: setup fixture build mgnrega-build power-acquire-q1-2026 power-build power-reports-build cea-state-build district-map-assets test test-slow lint transpile-check web-dev web-build web-lint

setup:
	uv venv --python 3.11
	uv pip install -e ".[dbt,dev,ingest]"

fixture:
	$(PY) -m tools.load_fixtures --db $(HEAT_DUCKDB)

build: fixture
	$(DBT) build $(DBTARGS)

mgnrega-build:
	$(PY) -m tools.load_fixtures --db $(MGNREGA_DB) --mgnrega-csv $(MGNREGA_CSV)
	HEAT_DUCKDB=$(MGNREGA_DB) $(DBT) build $(DBTARGS)

power-build:
	$(PY) -m tools.load_nasa_power --db $(POWER_DB) --source-dir $(POWER_SOURCE_DIR)
	HEAT_DUCKDB=$(POWER_DB) $(DBT) build $(DBTARGS) --select clean_weather_cell_daily

power-acquire-q1-2026:
	$(PY) -m tools.acquire_nasa_power_q1_2026 --source-dir $(POWER_SOURCE_DIR)

power-reports-build:
	$(PY) -m tools.load_power_reports --db $(POWER_DB)

cea-state-build:
	$(PY) -m tools.load_cea_state --db $(POWER_DB)

district-map-assets:
	$(PY) -m tools.build_district_map_assets

test:
	$(PY) -m pytest -q -m "not slow"

test-slow:
	$(PY) -m pytest -q

lint:
	.venv/bin/ruff check .

transpile-check:
	$(DBT) compile $(DBTARGS)
	$(PY) -m tools.transpile_check

web-dev:
	cd web && npm run dev -- --hostname 127.0.0.1

web-build:
	cd web && npm run build

web-lint:
	cd web && npm run lint
