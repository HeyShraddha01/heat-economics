"""Check that compiled dbt models transpile DuckDB -> Snowflake and avoid non-portable SQL.

Run after `dbt compile`. Exits non-zero on any parse error or banned construct.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import sqlglot
from sqlglot.errors import ParseError

ROOT = Path(__file__).resolve().parents[1]
MODELS = ROOT / "dbt" / "models"
COMPILED = ROOT / "dbt" / "target" / "compiled" / "heat" / "models"
# Snowflake-only or dialect-divergent constructs we keep out of model source.
BANNED = [
    r"\biff\s*\(",
    r"\bnvl\s*\(",
    r"\bpivot\b",
    r"\bunpivot\b",
    r"\bst_\w+\s*\(",
    r"\bqualify\b.*\bqualify\b",
    r"\bdateadd\s*\(",
    r"\bdatediff\s*\(",
    r"\blistagg\s*\(",
    r"\bflatten\s*\(",
    r"::",
]


def main() -> int:
    errors: list[str] = []
    for src in sorted(MODELS.rglob("*.sql")):
        text = re.sub(r"--[^\n]*", "", src.read_text()).lower()
        for pat in BANNED:
            if re.search(pat, text):
                errors.append(f"{src.relative_to(ROOT)}: banned construct /{pat}/")
    compiled = sorted(COMPILED.rglob("*.sql"))
    if not compiled:
        errors.append("no compiled models found; run `dbt compile` first")
    for path in compiled:
        sql = path.read_text()
        try:
            out = sqlglot.transpile(sql, read="duckdb", write="snowflake")
            sqlglot.parse_one(out[0], read="snowflake")
        except ParseError as e:
            errors.append(f"{path.relative_to(ROOT)}: {e}")
    for e in errors:
        print("FAIL", e)
    print(f"checked {len(compiled)} compiled models, {len(errors)} problem(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
