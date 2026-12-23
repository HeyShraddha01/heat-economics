"""Unit tests for the claims/copy verification gate and data manifest generator."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from tools.build_manifest import TRACKED_ARTIFACT_PATHS, build_manifest, sha256_file
from tools.check_claims_and_copy import (
    ROOT,
    check_claims_register,
    check_snapshot_claims,
    scan_causal_verbs,
    scan_file_for_causal_verbs,
)


def _write_csv(path: Path, header: str, rows: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join([header, *rows]) + "\n", encoding="utf-8")


def test_repo_claims_register_passes_gate():
    errors = check_claims_register(ROOT / "docs" / "claims_register.csv")
    assert errors == []


def test_claims_register_gate_blocks_unverified_brief_and_index_but_allows_retired(tmp_path):
    header = "claim_id,text,value,source_url,primary_opened,verified_on,status,used_in"

    bad_csv = tmp_path / "bad_claims.csv"
    _write_csv(
        bad_csv,
        header,
        [
            "C001,Verified brief claim,40%,https://example.org,yes,2026-11-25,verified,brief",
            "C002,Unverified brief claim,10%,,no,,unverified,brief",
            "C003,Unverified index claim,20%,,no,,unverified,index",
        ],
    )
    errors = check_claims_register(bad_csv)
    assert len(errors) == 2
    assert any("C002" in err for err in errors)
    assert any("C003" in err for err in errors)

    good_csv = tmp_path / "good_claims.csv"
    _write_csv(
        good_csv,
        header,
        [
            "C001,Verified brief claim,40%,https://example.org,yes,2026-11-25,verified,brief",
            "C002,Retired brief claim,10%,,no,2026-11-25,retired,brief",
            "C003,Validation context claim,7%,,no,,unverified,validation",
        ],
    )
    assert check_claims_register(good_csv) == []


def test_snapshot_claims_check_detects_empty_unknown_and_missing(tmp_path):
    header = "claim_id,text,value,source_url,primary_opened,verified_on,status,used_in"
    csv_path = tmp_path / "claims_register.csv"
    _write_csv(
        csv_path,
        header,
        [
            "C001,Claim one,40%,https://example.org,yes,2026-11-25,verified,brief",
            "C002,Claim two,58%,https://example.org,yes,2026-11-25,verified,index",
            "C003,Retired claim,0%,,no,2026-11-25,retired,brief",
        ],
    )

    snap_path = tmp_path / "snapshot.json"

    # Empty claims fails
    snap_path.write_text(json.dumps({"claims": []}), encoding="utf-8")
    assert check_snapshot_claims(snap_path, csv_path)

    # Unknown claim_id fails
    snap_path.write_text(
        json.dumps({"claims": [{"claim_id": "C001"}, {"claim_id": "C002"}, {"claim_id": "C999"}]}),
        encoding="utf-8",
    )
    unknown_errs = check_snapshot_claims(snap_path, csv_path)
    assert any("C999" in err for err in unknown_errs)

    # Missing active claim_id fails
    snap_path.write_text(json.dumps({"claims": [{"claim_id": "C001"}]}), encoding="utf-8")
    missing_errs = check_snapshot_claims(snap_path, csv_path)
    assert any("C002" in err for err in missing_errs)

    # Matching all active claims passes
    snap_path.write_text(
        json.dumps({"claims": [{"claim_id": "C001"}, {"claim_id": "C002"}]}),
        encoding="utf-8",
    )
    assert check_snapshot_claims(snap_path, csv_path) == []

    # Matching all register claims (including retired) also passes
    snap_path.write_text(
        json.dumps({"claims": [{"claim_id": "C001"}, {"claim_id": "C002"}, {"claim_id": "C003"}]}),
        encoding="utf-8",
    )
    assert check_snapshot_claims(snap_path, csv_path) == []


def test_causal_verb_scanner_catches_violations_and_allows_disclaimers(tmp_path):
    tsx_path = tmp_path / "web" / "app" / "page.tsx"
    tsx_path.parent.mkdir(parents=True, exist_ok=True)
    tsx_path.write_text(
        "\n".join(
            [
                "<p>Extreme heat causes lower participation.</p>",
                "<p>High demand drives higher grid outages.</p>",
                "<p>Warm nights leads to lower sleep quality.</p>",
                "<p>Descriptive co-occurrence; not causal and does not cause employment loss.</p>",
                "<p>This proxy does not establish what drives household cooling access.</p>",
                '<p>Copy lint: never "causes" in editorial labels.</p>',
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    violations = scan_causal_verbs(tmp_path)
    assert len(violations) == 3
    assert any(":1:" in v and "causes" in v for v in violations)
    assert any(":2:" in v and "drives" in v for v in violations)
    assert any(":3:" in v and "leads to" in v for v in violations)

    clean_file = tmp_path / "clean.tsx"
    clean_file.write_text(
        "<p>Associations only (not a causal link; no causal claim is made).</p>\n",
        encoding="utf-8",
    )
    assert scan_file_for_causal_verbs(clean_file) == []


def test_build_manifest_produces_valid_sha256_digests(tmp_path):
    # Populate a subset of tracked artifacts and one raw input file.
    sample_tracked = tmp_path / "docs" / "claims_register.csv"
    sample_tracked.parent.mkdir(parents=True, exist_ok=True)
    sample_bytes = b"claim_id,status\nC001,verified\n"
    sample_tracked.write_bytes(sample_bytes)

    cea_raw = tmp_path / "data" / "raw" / "cea" / "energy_requirement_availability_2019_2023.csv"
    cea_raw.parent.mkdir(parents=True, exist_ok=True)
    cea_bytes = b"state,shortfall\nRJ,1.2\n"
    cea_raw.write_bytes(cea_bytes)

    # The manifest must exclude restricted PLFS data even when it exists locally.
    restricted_plfs = tmp_path / "data" / "raw" / "plfs" / "Data_in_CSV" / "cperv12025.csv"
    restricted_plfs.parent.mkdir(parents=True, exist_ok=True)
    restricted_plfs.write_bytes(b"restricted test sentinel")

    manifest = build_manifest(root=tmp_path)
    assert manifest["schema_version"] == 1
    assert len(manifest["tracked_artifacts"]) == len(TRACKED_ARTIFACT_PATHS)

    tracked_by_path = {item["path"]: item for item in manifest["tracked_artifacts"]}
    claims_entry = tracked_by_path["docs/claims_register.csv"]
    expected_sha = hashlib.sha256(sample_bytes).hexdigest()
    assert claims_entry["status"] == "present"
    assert claims_entry["bytes"] == len(sample_bytes)
    assert claims_entry["sha256"] == expected_sha
    assert sha256_file(sample_tracked) == expected_sha
    assert tracked_by_path["web/public/data/snapshot.json"]["status"] == "missing"

    raw_by_id = {item["id"]: item for item in manifest["raw_inputs"]}
    assert raw_by_id["cea_state_energy_csv"]["status"] == "present_locally"
    assert raw_by_id["cea_state_energy_csv"]["bytes"] == len(cea_bytes)
    assert raw_by_id["cea_state_energy_csv"]["sha256"] == hashlib.sha256(cea_bytes).hexdigest()
    assert raw_by_id["cea_state_energy_csv"]["reference_sha256_prefix"] == "9b99f405"
    assert raw_by_id["plfs_2025"]["status"] == "excluded_from_archive"
    assert raw_by_id["plfs_2025"]["bytes"] is None
    assert raw_by_id["plfs_2025"]["sha256"] is None
