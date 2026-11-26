"""Verification gate for the claims register, snapshot claims, and non-causal web copy.

Validates:
  1. ``docs/claims_register.csv`` has required columns and zero unverified claims where
     ``used_in`` is ``brief`` or ``index`` (``retired`` rows are explicitly allowed).
  2. ``web/public/data/snapshot.json`` contains a non-empty ``claims`` list whose
     ``claim_id`` values match ``docs/claims_register.csv``.
  3. ``web/app/**/*.tsx``, ``web/components/**/*.tsx``, and ``web/lib/sources.ts`` contain
     no banned causal verbs outside lines with explicit non-causal disclaimers.

Returns exit code 0 when all checks pass, 1 with clear diagnostics otherwise.

Usage: .venv/bin/python -m tools.check_claims_and_copy
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

REQUIRED_CLAIM_COLUMNS = (
    "claim_id",
    "text",
    "value",
    "source_url",
    "primary_opened",
    "verified_on",
    "status",
    "used_in",
)
VALID_STATUSES = {"verified", "unverified", "retired"}
GATED_USES = {"brief", "index"}

BANNED_CAUSAL_RE = re.compile(
    r"\b(causes|caused|causing|drives|driving|leads to|led to)\b",
    re.IGNORECASE,
)

DISCLAIMER_PHRASES = (
    "not causal",
    "does not establish",
    "does not cause",
    "does not measure",
    "not a causal",
    "rather than causal",
    'never "causes"',
    "no causal",
)


def _load_claims_rows(csv_path: Path) -> tuple[list[dict[str, str]], list[str]]:
    errors: list[str] = []
    if not csv_path.is_file():
        return [], [f"claims register not found: {csv_path}"]

    with csv_path.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        fieldnames = reader.fieldnames or []
        missing_cols = [col for col in REQUIRED_CLAIM_COLUMNS if col not in fieldnames]
        if missing_cols:
            return [], [f"claims register missing required columns: {missing_cols}"]
        rows = list(reader)
    return rows, errors


def check_claims_register(csv_path: Path) -> list[str]:
    """Validate claims register schema and fail on unverified brief/index claims."""
    rows, errors = _load_claims_rows(csv_path)
    if errors:
        return errors
    if not rows:
        return [f"claims register is empty: {csv_path}"]

    seen_ids: set[str] = set()
    for idx, row in enumerate(rows, start=2):
        cid = (row.get("claim_id") or "").strip()
        status = (row.get("status") or "").strip().lower()
        used_in = (row.get("used_in") or "").strip().lower()

        if not cid:
            errors.append(f"{csv_path.name}:{idx}: blank claim_id")
            continue
        if cid in seen_ids:
            errors.append(f"{csv_path.name}:{idx}: duplicate claim_id {cid!r}")
        seen_ids.add(cid)

        if status not in VALID_STATUSES:
            errors.append(
                f"{csv_path.name}:{idx}: invalid status {status!r} for {cid} "
                f"(expected one of {sorted(VALID_STATUSES)})"
            )
        if used_in in GATED_USES and status == "unverified":
            errors.append(
                f"{csv_path.name}:{idx}: claim {cid} used_in={used_in!r} has status='unverified'"
            )
    return errors


def check_snapshot_claims(snapshot_path: Path, csv_path: Path) -> list[str]:
    """Validate that snapshot.json embeds a non-empty claims list matching the register."""
    rows, errors = _load_claims_rows(csv_path)
    if errors:
        return errors
    if not snapshot_path.is_file():
        return [f"snapshot file not found: {snapshot_path}"]

    try:
        snapshot = json.loads(snapshot_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return [f"invalid JSON in {snapshot_path}: {exc}"]

    claims = snapshot.get("claims")
    if not isinstance(claims, list) or len(claims) == 0:
        return [f"{snapshot_path}: 'claims' must be a non-empty list"]

    snap_ids: list[str] = []
    for idx, item in enumerate(claims):
        if not isinstance(item, dict) or not str(item.get("claim_id", "")).strip():
            errors.append(f"{snapshot_path}: claims[{idx}] missing non-empty 'claim_id'")
        else:
            snap_ids.append(str(item["claim_id"]).strip())
    if errors:
        return errors

    all_register_ids = {(r.get("claim_id") or "").strip() for r in rows}
    active_register_ids = {
        (r.get("claim_id") or "").strip()
        for r in rows
        if (r.get("status") or "").strip().lower() != "retired"
    }
    snap_id_set = set(snap_ids)

    unknown = sorted(snap_id_set - all_register_ids)
    if unknown:
        errors.append(f"{snapshot_path}: unknown claim_id(s) not in {csv_path.name}: {unknown}")

    missing_active = sorted(active_register_ids - snap_id_set)
    if missing_active:
        errors.append(
            f"{snapshot_path}: missing register claim_id(s) from {csv_path.name}: {missing_active}"
        )
    return errors


def _line_has_disclaimer(line: str) -> bool:
    lowered = line.lower()
    return any(phrase in lowered for phrase in DISCLAIMER_PHRASES)


def scan_file_for_causal_verbs(path: Path, *, root: Path | None = None) -> list[str]:
    """Scan one text file for banned causal verbs outside explicit disclaimers."""
    if not path.is_file():
        return []
    label = path.relative_to(root).as_posix() if root is not None else path.as_posix()
    violations: list[str] = []
    for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        match = BANNED_CAUSAL_RE.search(line)
        if match and not _line_has_disclaimer(line):
            violations.append(
                f"{label}:{lineno}: banned causal verb {match.group(0)!r} without disclaimer"
            )
    return violations


def scan_causal_verbs(root: Path = ROOT) -> list[str]:
    """Scan web app, web components, and web/lib/sources.ts for banned causal verbs."""
    targets: list[Path] = []
    for subdir in (root / "web" / "app", root / "web" / "components"):
        if subdir.is_dir():
            targets.extend(sorted(subdir.rglob("*.tsx")))
    sources_ts = root / "web" / "lib" / "sources.ts"
    if sources_ts.is_file():
        targets.append(sources_ts)

    violations: list[str] = []
    for path in targets:
        violations.extend(scan_file_for_causal_verbs(path, root=root))
    return violations


def run_all_checks(
    root: Path = ROOT,
    *,
    claims_csv: Path | None = None,
    snapshot_json: Path | None = None,
) -> list[str]:
    """Run claims register, snapshot claims, and causal-copy checks and return errors."""
    csv_path = claims_csv or (root / "docs" / "claims_register.csv")
    snap_path = snapshot_json or (root / "web" / "public" / "data" / "snapshot.json")

    errors: list[str] = []
    errors.extend(check_claims_register(csv_path))
    errors.extend(check_snapshot_claims(snap_path, csv_path))
    errors.extend(scan_causal_verbs(root))
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Verify claims register, snapshot claims, and non-causal web copy."
    )
    parser.add_argument("--root", type=Path, default=ROOT, help="Repository root directory.")
    parser.add_argument(
        "--claims-csv",
        type=Path,
        default=None,
        help="Path to claims_register.csv (default: <root>/docs/claims_register.csv).",
    )
    parser.add_argument(
        "--snapshot",
        type=Path,
        default=None,
        help="Path to snapshot.json (default: <root>/web/public/data/snapshot.json).",
    )
    args = parser.parse_args(argv)

    errors = run_all_checks(
        root=args.root,
        claims_csv=args.claims_csv,
        snapshot_json=args.snapshot,
    )
    if errors:
        print("claims and copy gate FAILED:", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print("claims and copy gate PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
