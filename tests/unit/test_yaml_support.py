"""Unit tests for optional YAML OpenAPI spec and snapshot support."""

from __future__ import annotations

import builtins
import sys
from pathlib import Path

import pytest

from specguard.extractor import is_yaml_path, load_spec_file, parse_spec_text
from specguard.models import ExtractionError, SnapshotError, SpecDocument
from specguard.snapshot import load_snapshot, save_snapshot, serialize_yaml


def test_is_yaml_path() -> None:
    assert is_yaml_path(Path("openapi.yaml"))
    assert is_yaml_path(Path("openapi.YML"))
    assert not is_yaml_path(Path("openapi.json"))


def test_yaml_missing_dependency_gives_install_hint(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    real_import = builtins.__import__

    def _block_yaml(name: str, *args: object, **kwargs: object) -> object:
        if name == "yaml":
            raise ImportError("No module named 'yaml'")
        return real_import(name, *args, **kwargs)  # type: ignore[arg-type]

    monkeypatch.delitem(sys.modules, "yaml", raising=False)
    monkeypatch.setattr(builtins, "__import__", _block_yaml)

    with pytest.raises(ExtractionError, match=r"specguard-openapi\[yaml\]"):
        parse_spec_text(
            "openapi: '3.1.0'\npaths: {}\n", path=Path("a.yaml"), source="a"
        )

    with pytest.raises(SnapshotError, match=r"specguard-openapi\[yaml\]"):
        serialize_yaml({"openapi": "3.1.0", "paths": {}})


def test_yaml_round_trip_and_invalid_yaml(tmp_path: Path) -> None:
    pytest.importorskip("yaml")

    target = tmp_path / "openapi.yaml"
    doc = SpecDocument(
        spec={"openapi": "3.1.0", "paths": {"/items": {"get": {}}}},
        openapi_version="3.1.0",
        source="unit-test",
    )
    save_snapshot(doc, target)
    assert target.exists()

    loaded_snap = load_snapshot(target)
    assert loaded_snap.spec == doc.spec

    loaded_spec = load_spec_file(target)
    assert loaded_spec.openapi_version == "3.1.0"
    assert "/items" in loaded_spec.spec["paths"]

    bad_yaml = tmp_path / "bad.yml"
    bad_yaml.write_text("openapi: [unclosed\n", encoding="utf-8")
    with pytest.raises(ExtractionError, match="Invalid YAML"):
        load_spec_file(bad_yaml)


def test_yaml_preserves_yaml12_scalar_strings(tmp_path: Path) -> None:
    pytest.importorskip("yaml")

    yaml_spec = tmp_path / "openapi.yaml"
    yaml_spec.write_text(
        """
openapi: "3.1.0"
paths:
  /flags:
    get:
      deprecated: true
      responses:
        "200":
          content:
            application/json:
              schema:
                type: object
                enum: [on, off, yes, no, true, false]
""".strip()
        + "\n",
        encoding="utf-8",
    )
    loaded = load_spec_file(yaml_spec)
    op = loaded.spec["paths"]["/flags"]["get"]
    assert op["deprecated"] is True
    enum_values = op["responses"]["200"]["content"]["application/json"]["schema"][
        "enum"
    ]
    assert enum_values == ["on", "off", "yes", "no", True, False]
