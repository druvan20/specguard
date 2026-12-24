"""Unit tests for SpecGuard terminal and JSON reporters."""

from __future__ import annotations

import json

from specguard.classifier import build_check_result
from specguard.models import Compatibility, Finding
from specguard.reporter import render_json, render_markdown, render_terminal


def test_render_terminal_no_changes() -> None:
    result = build_check_result(
        [],
        baseline_source="baseline.json",
        current_source="current.json",
        fail_on=frozenset({Compatibility.BREAKING}),
    )
    rendered = render_terminal(result, use_color=False)
    assert "No API contract changes detected." in rendered
    assert "Result:  PASSED" in rendered
    assert "\033[" not in rendered


def test_render_terminal_groups_findings_with_labels_and_assumptions() -> None:
    result = build_check_result(
        [
            Finding(
                rule_id="SG-OP-001",
                classification=Compatibility.BREAKING,
                location="DELETE /users",
                message="Operation removed: DELETE /users.",
                assumption="Consumers calling it receive 404/405.",
            ),
            Finding(
                rule_id="SG-OP-003",
                classification=Compatibility.UNKNOWN,
                location="/users/{id} -> /users/{user_id}",
                message="Path parameter renamed.",
                assumption="Generated clients may bind parameter names.",
            ),
        ],
        baseline_source="baseline.json",
        current_source="current.json",
        fail_on=frozenset({Compatibility.BREAKING}),
    )

    plain = render_terminal(result, use_color=False)
    assert "[BREAKING] (1)" in plain
    assert "[UNKNOWN] (1)" in plain
    assert "SG-OP-001" in plain
    assert "Assumption: Consumers calling it receive 404/405." in plain
    assert "Result:  FAILED" in plain
    assert "\033[" not in plain

    colored = render_terminal(result, use_color=True)
    assert "\033[31m[BREAKING]\033[0m" in colored


def test_render_json_is_stable_and_versioned() -> None:
    result = build_check_result(
        [
            Finding(
                rule_id="SG-SCHEMA-001",
                classification=Compatibility.BREAKING,
                location="GET /users -> response[200][application/json].email",
                message="Property removed.",
                assumption="Consumers may read this field.",
                before=True,
                after=None,
                context="response",
            )
        ],
        baseline_source=".specguard/openapi.json",
        current_source="openapi.json",
        fail_on=frozenset({Compatibility.BREAKING}),
    )

    output = render_json(result)
    assert output == render_json(result)
    assert output.endswith("\n")

    parsed = json.loads(output)
    assert parsed["schema_version"] == "1.0"
    assert parsed["summary"] == {
        "counts": {
            "breaking": 1,
            "compatible": 0,
            "informational": 0,
            "unknown": 0,
        },
        "fail_on": ["breaking"],
        "passed": False,
    }
    assert len(parsed["findings"]) == 1
    assert parsed["findings"][0]["rule_id"] == "SG-SCHEMA-001"


def test_render_markdown_no_changes() -> None:
    result = build_check_result(
        [],
        baseline_source=".specguard/openapi.json",
        current_source="openapi.json",
        fail_on=frozenset({Compatibility.BREAKING}),
    )
    output = render_markdown(result)
    assert "## SpecGuard Contract Check — PASSED" in output
    assert "No API contract changes detected." in output
    assert "| Breaking | 0 |" in output


def test_render_markdown_with_findings_and_escaping() -> None:
    result = build_check_result(
        [
            Finding(
                rule_id="SG-SCHEMA-001",
                classification=Compatibility.BREAKING,
                location="GET /users -> response[200]|email",
                message="Property removed.",
                assumption="Consumers may read | validate this field.",
            )
        ],
        baseline_source="baseline.json",
        current_source="current.json",
        fail_on=frozenset({Compatibility.BREAKING}),
    )
    output = render_markdown(result)
    assert "## SpecGuard Contract Check — FAILED" in output
    assert "### Breaking (1)" in output
    assert r"response[200]\|email" in output
    assert r"read \| validate" in output
