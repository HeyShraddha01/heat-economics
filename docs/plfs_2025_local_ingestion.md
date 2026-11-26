# PLFS 2025 local-only ingestion note

Official PLFS unit records must remain outside this repository and must not be shared in the mentor ZIP. Obtain the files only through the authorized MoSPI/microdata.gov.in process and follow their current terms.

Set `PLFS_2025_DATA_DIR` to the directory containing `Data_in_CSV/cperv12025.csv`, then use a separate DuckDB path outside the repository:

```sh
export PLFS_2025_DATA_DIR="/path/to/authorized/Data_PLFS"
.venv/bin/python -m tools.load_plfs_2025_csv \
  --person-csv "$PLFS_2025_DATA_DIR/Data_in_CSV/cperv12025.csv" \
  --db "$PLFS_2025_DATA_DIR/plfs_2025.duckdb" \
  --chunksize 100000
```

The loader retains source columns as strings and derives the final person weight as `MULT / 100`. It refuses to overwrite an existing destination table. Validate locally, without publishing row-level data:

```sh
RUN_PLFS_LOCAL_VALIDATION=1 \
PLFS_2025_DATA_DIR="$PLFS_2025_DATA_DIR" \
.venv/bin/python -m pytest -q -m local_data tests/local/test_plfs_2025_local.py
```

The project's local aggregate benchmark check is documented separately. The mentor ZIP contains synthetic fixtures, not official PLFS files or a local database.
