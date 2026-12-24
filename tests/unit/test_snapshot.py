"""Unit tests for deterministic baseline snapshot management."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from specguard.models import SnapshotError, SpecDocument
from specguard.snapshot import (
    load_snapshot,
    load_snapshot_from_git_ref,
    save_snapshot,
    serialize_spec,
)


def test_serialize_spec_is_deterministic() -> None:
    spec_a = {
        "paths": {"/b": {"get": {}}, "/a": {"post": {}}},
        "openapi": "3.1.0",
        "info": {"version": "1.0.0", "title": "Demo"},
    }
    spec_b = {
        "info": {"title": "Demo", "version": "1.0.0"},
        "openapi": "3.1.0",
        "paths": {"/a": {"post": {}}, "/b": {"get": {}}},
    }

    text_a = serialize_spec(spec_a)
    text_b = serialize_spec(spec_b)
    assert text_a == text_b
    assert text_a.endswith("\n")


def test_save_and_load_snapshot_round_trip(tmp_path: Path) -> None:
    target = tmp_path / ".specguard" / "openapi.json"
    doc = SpecDocument(
        spec={"openapi": "3.1.0", "paths": {"/items": {"get": {}}}},
        openapi_version="3.1.0",
        source="unit-test",
    )

    saved = save_snapshot(doc, target)
    assert saved == target
    assert target.exists()

    loaded = load_snapshot(target)
    assert loaded.openapi_version == "3.1.0"
    assert loaded.spec == doc.spec
    assert loaded.source == str(target)


def test_save_snapshot_refuses_overwrite_without_force(tmp_path: Path) -> None:
    target = tmp_path / "openapi.json"
    doc_v1 = SpecDocument(
        spec={"openapi": "3.1.0", "paths": {"/v1": {}}},
        openapi_version="3.1.0",
        source="v1",
    )
    doc_v2 = SpecDocument(
        spec={"openapi": "3.1.0", "paths": {"/v2": {}}},
        openapi_version="3.1.0",
        source="v2",
    )

    save_snapshot(doc_v1, target)
    with pytest.raises(SnapshotError, match="Refusing to overwrite"):
        save_snapshot(doc_v2, target)

    # Original file remains intact.
    assert "/v1" in load_snapshot(target).spec["paths"]

    save_snapshot(doc_v2, target, force=True)
    assert "/v2" in load_snapshot(target).spec["paths"]


def test_load_snapshot_errors(tmp_path: Path) -> None:
    with pytest.raises(SnapshotError, match="not found"):
        load_snapshot(tmp_path / "missing.json")

    with pytest.raises(SnapshotError, match="not a file"):
        load_snapshot(tmp_path)

    bad_json = tmp_path / "bad.json"
    bad_json.write_text("{bad", encoding="utf-8")
    with pytest.raises(SnapshotError, match="Invalid JSON"):
        load_snapshot(bad_json)

    invalid_spec = tmp_path / "invalid.json"
    invalid_spec.write_text('{"openapi": "2.0", "paths": {}}', encoding="utf-8")
    with pytest.raises(SnapshotError, match="Invalid baseline snapshot"):
        load_snapshot(invalid_spec)


def test_save_snapshot_rejects_directory_and_unserializable(tmp_path: Path) -> None:
    doc = SpecDocument(
        spec={"openapi": "3.1.0", "paths": {}},
        openapi_version="3.1.0",
        source="unit-test",
    )
    with pytest.raises(SnapshotError, match="is a directory"):
        save_snapshot(doc, tmp_path)

    bad_doc = SpecDocument(
        spec={"openapi": "3.1.0", "paths": {"/x": object()}},
        openapi_version="3.1.0",
        source="unit-test",
    )
    with pytest.raises(SnapshotError, match="Failed to serialize"):
        save_snapshot(bad_doc, tmp_path / "out.json")


def test_load_snapshot_from_git_ref_rejects_invalid_refs() -> None:
    for bad_ref in ("", "   ", "--flag", "-n"):
        with pytest.raises(SnapshotError, match="Invalid Git ref"):
            load_snapshot_from_git_ref(bad_ref)


def test_load_snapshot_from_git_ref_in_temp_repo(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    baseline = tmp_path / ".specguard" / "openapi.json"
    doc = SpecDocument(
        spec={"openapi": "3.1.0", "paths": {"/health": {"get": {}}}},
        openapi_version="3.1.0",
        source="unit-test",
    )
    save_snapshot(doc, baseline)

    subprocess.run(["git", "init", "-b", "main"], check=True, capture_output=True)
    subprocess.run(
        ["git", "config", "user.name", "SpecGuard Test"],
        check=True,
        capture_output=True,
    )
    subprocess.run(
        ["git", "config", "user.email", "test@example.com"],
        check=True,
        capture_output=True,
    )
    subprocess.run(
        ["git", "add", ".specguard/openapi.json"], check=True, capture_output=True
    )
    subprocess.run(
        ["git", "commit", "-m", "add baseline"], check=True, capture_output=True
    )

    loaded = load_snapshot_from_git_ref("HEAD", ".specguard/openapi.json")
    assert loaded.source == "git:HEAD:.specguard/openapi.json"
    assert "/health" in loaded.spec["paths"]

    with pytest.raises(SnapshotError, match="Failed to load baseline snapshot"):
        load_snapshot_from_git_ref("HEAD", "does-not-exist.json")
