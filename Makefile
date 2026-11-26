PY      := .venv/bin/python
DBT     := .venv/bin/dbt
DBTARGS := --project-dir dbt --profiles-dir dbt
export HEAT_DUCKDB ?= data/heat.duckdb
MGNREGA_DB ?= data/mgnrega_analytics.duckdb
MGNREGA_CSV ?= data/raw/mgnrega/district_month_fy2025_26.csv
POWER_DB ?= data/power_analytics.duckdb
POWER_SOURCE_DIR ?= data/raw/nasa_power

.PHONY: setup fixture build mgnrega-build mgnrega-seasonality power-acquire-q1-2026 power-build power-reports-build cea-state-build grid-build district-map-assets snapshot snapshot-refresh manifest check-claims test test-slow lint transpile-check web-dev web-build web-lint web-test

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

grid-build:
	$(PY) -m tools.build_grid_analysis --power-db $(POWER_DB)

mgnrega-seasonality:
	$(PY) -m tools.build_mgnrega_seasonality --mgnrega-db $(MGNREGA_DB)

snapshot:
	$(PY) -m tools.refresh_snapshot --from-raw --power-db $(POWER_DB) --mgnrega-db $(MGNREGA_DB)

snapshot-refresh:
	$(PY) -m tools.refresh_snapshot --power-db $(POWER_DB) --mgnrega-db $(MGNREGA_DB)

manifest:
	$(PY) -m tools.build_manifest

check-claims:
	$(PY) -m tools.check_claims_and_copy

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

web-test:
	cd web && npm run test
