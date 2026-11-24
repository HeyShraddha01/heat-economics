"""Generate docs/data_dictionary.md from the checked-in data contracts and dbt models.

Usage: python -m tools.generate_data_dictionary
"""

from __future__ import annotations

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
CONTRACTS = ROOT / "docs" / "contracts"
OUT = ROOT / "docs" / "data_dictionary.md"


def _fmt_type(spec) -> str:
    if isinstance(spec, dict):
        parts = [str(spec.get("type", "?"))]
        if spec.get("units"):
            parts.append(f"({spec['units']})")
        if spec.get("nullable") is False:
            parts.append("not null")
        if "allowed" in spec:
            parts.append(f"allowed={spec['allowed']}")
        return " ".join(parts)
    return str(spec)


def _fmt_col(name: str, spec) -> str:
    if isinstance(spec, dict):
        desc = spec.get("description") or spec.get("meaning") or ""
    else:
        desc = ""
    return f"| `{name}` | {_fmt_type(spec)} | {desc} |"


def main() -> None:
    sections: list[str] = [
        "# Data dictionary",
        "",
        "Generated from `docs/contracts/*.yaml` and `dbt/models/schema.yml`.",
        "Layer: RAW (as received) -> CLEAN (typed/coded) -> MART (estimates).",
        "",
    ]

    for path in sorted(CONTRACTS.glob("*.yaml")):
        doc = yaml.safe_load(path.read_text())
        table = doc.get("table", {})
        name = table.get("name", path.stem)
        layer = table.get("layer", "?")
        desc = table.get("description", "")
        sections += [
            f"## {name}",
            f"_Layer: {layer}_",
            "",
            desc,
            "",
            "| column | type | description |",
            "|---|---|---|",
        ]
        cols = doc.get("columns", {})
        if isinstance(cols, dict):
            for cname, cspec in cols.items():
                sections.append(_fmt_col(cname, cspec))
        else:  # list form (raw_power_daily_cell.yaml)
            for c in cols:
                sections.append(_fmt_col(c["name"], c))
        sections.append("")

    # dbt models (CLEAN/MART) from schema.yml descriptions.
    schema = yaml.safe_load((ROOT / "dbt" / "models" / "schema.yml").read_text())
    sections += ["## dbt models (CLEAN / MART)", "", "| model | description |", "|---|---|"]
    for m in schema.get("models", []):
        sections.append(f"| `{m['name']}` | {m.get('description', '').strip()} |")
    sections.append("")

    OUT.write_text("\n".join(sections))
    print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
