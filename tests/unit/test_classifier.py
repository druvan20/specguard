"""Unit tests for deterministic finding sorting and fail-on classification policy."""

from __future__ import annotations

from specguard.classifier import (
    REPORT_SCHEMA_VERSION,
    build_check_result,
    sort_findings,
    summarize_findings,
)
from specguard.models import Compatibility, Finding


def _finding(
    rule_id: str, classification: Compatibility, location: str = "/x"
) -> Finding:
    return Finding(
        rule_id=rule_id,
        classification=classification,
        location=location,
        message=f"Message for {rule_id}",
        assumption="Test assumption.",
    )


def test_sort_findings_uses_deterministic_display_order() -> None:
    raw = [
        _finding("SG-OP-005", Compatibility.INFORMATIONAL, "/a"),
        _finding("SG-OP-002", Compatibility.COMPATIBLE, "/b"),
        _finding("SG-OP-003", Compatibility.UNKNOWN, "/c"),
        _finding("SG-OP-001", Compatibility.BREAKING, "/z"),
        _finding("SG-OP-001", Compatibility.BREAKING, "/a"),
    ]
    ordered = sort_findings(raw)
    assert [(f.classification, f.rule_id, f.location) for f in ordered] == [
        (Compatibility.BREAKING, "SG-OP-001", "/a"),
        (Compatibility.BREAKING, "SG-OP-001", "/z"),
        (Compatibility.UNKNOWN, "SG-OP-003", "/c"),
        (Compatibility.COMPATIBLE, "SG-OP-002", "/b"),
        (Compatibility.INFORMATIONAL, "SG-OP-005", "/a"),
    ]


def test_fail_on_is_explicit_non_hierarchical_set() -> None:
    only_unknown = [_finding("SG-OP-003", Compatibility.UNKNOWN)]
    only_breaking = [_finding("SG-OP-001", Compatibility.BREAKING)]

    # Default fail_on={breaking} passes on unknown-only findings.
    assert summarize_findings(
        only_unknown, fail_on=frozenset({Compatibility.BREAKING})
    ).passed

    # fail_on={unknown} fails on unknown, passes on breaking-only (no hierarchy).
    assert not summarize_findings(
        only_unknown, fail_on=frozenset({Compatibility.UNKNOWN})
    ).passed
    assert summarize_findings(
        only_breaking, fail_on=frozenset({Compatibility.UNKNOWN})
    ).passed

    # Combined fail_on={breaking, unknown} fails on either.
    both = frozenset({Compatibility.BREAKING, Compatibility.UNKNOWN})
    assert not summarize_findings(only_unknown, fail_on=both).passed
    assert not summarize_findings(only_breaking, fail_on=both).passed

    # Empty fail_on (none) always passes.
    assert summarize_findings(only_breaking, fail_on=frozenset()).passed


def test_build_check_result_counts_and_metadata() -> None:
    result = build_check_result(
        [
            _finding("SG-OP-002", Compatibility.COMPATIBLE),
            _finding("SG-OP-001", Compatibility.BREAKING),
        ],
        baseline_source=".specguard/openapi.json",
        current_source="app:demo:app",
        fail_on=frozenset({Compatibility.BREAKING}),
    )
    assert result.schema_version == REPORT_SCHEMA_VERSION
    assert result.baseline_source == ".specguard/openapi.json"
    assert result.current_source == "app:demo:app"
    assert not result.summary.passed
    assert result.summary.counts == {
        "breaking": 1,
        "compatible": 1,
        "informational": 0,
        "unknown": 0,
    }
    assert result.findings[0].classification == Compatibility.BREAKING
