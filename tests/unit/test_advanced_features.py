"""Unit tests for union diffs, constraints, ignore config, and size/depth guards."""

from __future__ import annotations

from pathlib import Path

import pytest

from specguard.analyzer import compare_specs
from specguard.classifier import build_check_result
from specguard.config import load_config
from specguard.extractor import (
    check_json_depth,
    check_spec_byte_size,
    validate_openapi_spec,
)
from specguard.models import Compatibility, ExtractionError, SpecDocument
from specguard.rules import evaluate_changes


def _doc(spec: dict) -> SpecDocument:
    return SpecDocument(spec=spec, openapi_version="3.1.0", source="test")


def test_union_oneof_anyof_allof_changes() -> None:
    before = _doc(
        {
            "openapi": "3.1.0",
            "paths": {
                "/pay": {
                    "post": {
                        "requestBody": {
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "anyOf": [
                                            {"type": "string"},
                                            {"type": "integer"},
                                        ]
                                    }
                                }
                            }
                        },
                        "responses": {
                            "200": {
                                "content": {
                                    "application/json": {
                                        "schema": {
                                            "oneOf": [
                                                {"type": "string"},
                                                {"type": "integer"},
                                            ]
                                        }
                                    }
                                }
                            }
                        },
                    }
                }
            },
        }
    )
    after = _doc(
        {
            "openapi": "3.1.0",
            "paths": {
                "/pay": {
                    "post": {
                        "requestBody": {
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "anyOf": [
                                            {"type": "string"},
                                            {"type": "integer"},
                                            {"type": "boolean"},
                                        ]
                                    }
                                }
                            }
                        },
                        "responses": {
                            "200": {
                                "content": {
                                    "application/json": {
                                        "schema": {
                                            "oneOf": [
                                                {"type": "string"},
                                            ]
                                        }
                                    }
                                }
                            }
                        },
                    }
                }
            },
        }
    )
    findings = evaluate_changes(compare_specs(before, after))
    by_ctx = {(f.rule_id, f.context): f.classification for f in findings}
    assert by_ctx[("SG-SCHEMA-010", "request")] == Compatibility.COMPATIBLE
    assert by_ctx[("SG-SCHEMA-010", "response")] == Compatibility.BREAKING


def test_validation_constraint_tightening_and_relaxing() -> None:
    before = _doc(
        {
            "openapi": "3.1.0",
            "paths": {
                "/users": {
                    "post": {
                        "requestBody": {
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "name": {"type": "string", "minLength": 2},
                                            "age": {"type": "integer", "maximum": 120},
                                        },
                                    }
                                }
                            }
                        }
                    }
                }
            },
        }
    )
    after = _doc(
        {
            "openapi": "3.1.0",
            "paths": {
                "/users": {
                    "post": {
                        "requestBody": {
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "name": {"type": "string", "minLength": 5},
                                            "age": {"type": "integer", "maximum": 150},
                                        },
                                    }
                                }
                            }
                        }
                    }
                }
            },
        }
    )
    findings = evaluate_changes(compare_specs(before, after))
    assert len(findings) == 2
    by_loc = {f.location: f.classification for f in findings}
    assert any(
        "name[minLength]" in loc and cls == Compatibility.BREAKING
        for loc, cls in by_loc.items()
    )
    assert any(
        "age[maximum]" in loc and cls == Compatibility.COMPATIBLE
        for loc, cls in by_loc.items()
    )


def test_ignore_config_filters_findings(tmp_path: Path) -> None:
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text(
        '[tool.specguard]\nignore = ["SG-OP-003", "sg-schema-003"]\n',
        encoding="utf-8",
    )
    cfg = load_config(pyproject)
    assert cfg.ignore == frozenset({"SG-OP-003", "SG-SCHEMA-003"})

    before = _doc({"openapi": "3.1.0", "paths": {"/users/{id}": {"get": {}}}})
    after = _doc({"openapi": "3.1.0", "paths": {"/users/{user_id}": {"get": {}}}})
    findings = evaluate_changes(compare_specs(before, after))
    result = build_check_result(
        findings,
        baseline_source="a",
        current_source="b",
        fail_on=frozenset({Compatibility.UNKNOWN}),
        ignore=cfg.ignore,
    )
    assert result.findings == ()
    assert result.summary.passed is True


def test_input_size_and_json_depth_guards() -> None:
    with pytest.raises(ExtractionError, match="exceeds maximum allowed size"):
        check_spec_byte_size(2048, max_bytes=1024, source="big.json")

    nested: dict = {"type": "object"}
    for _ in range(10):
        nested = {"properties": {"child": nested}}
    with pytest.raises(ExtractionError, match="exceeds maximum nesting depth"):
        check_json_depth(nested, max_depth=5, source="deep.json")

    # Normal spec passes depth guard cleanly.
    doc = validate_openapi_spec({"openapi": "3.1.0", "paths": {}}, source="ok.json")
    assert doc.openapi_version == "3.1.0"
