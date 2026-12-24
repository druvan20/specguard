"""Deterministic finding ordering, counting, and fail-on classification policy."""

from __future__ import annotations

from collections.abc import Sequence

from specguard.models import CheckResult, CheckSummary, Compatibility, Finding

REPORT_SCHEMA_VERSION = "1.0"

# Display order only — classifications are independent, not a severity hierarchy.
_DISPLAY_ORDER: dict[Compatibility, int] = {
    Compatibility.BREAKING: 0,
    Compatibility.UNKNOWN: 1,
    Compatibility.COMPATIBLE: 2,
    Compatibility.INFORMATIONAL: 3,
}


def sort_findings(findings: Sequence[Finding]) -> tuple[Finding, ...]:
    """Sort findings deterministically by display group, rule ID, and location."""
    return tuple(
        sorted(
            findings,
            key=lambda item: (
                _DISPLAY_ORDER[item.classification],
                item.rule_id,
                item.location,
                item.message,
            ),
        )
    )


def summarize_findings(
    findings: Sequence[Finding],
    *,
    fail_on: frozenset[Compatibility],
) -> CheckSummary:
    """Count findings per classification and evaluate explicit ``fail_on`` membership.

    A check fails when any finding's classification belongs to ``fail_on``.
    An empty ``fail_on`` (``none``) always passes.
    """
    counts: dict[str, int] = {member.value: 0 for member in Compatibility}
    for finding in findings:
        counts[finding.classification.value] += 1

    matched_failure = any(finding.classification in fail_on for finding in findings)
    return CheckSummary(
        counts=counts,
        passed=not matched_failure,
        fail_on=fail_on,
    )


def build_check_result(
    findings: Sequence[Finding],
    *,
    baseline_source: str,
    current_source: str,
    fail_on: frozenset[Compatibility],
    ignore: frozenset[str] = frozenset(),
    schema_version: str = REPORT_SCHEMA_VERSION,
) -> CheckResult:
    """Construct a deterministic ``CheckResult`` from rule findings."""
    filtered = (
        [item for item in findings if item.rule_id.upper() not in ignore]
        if ignore
        else findings
    )
    ordered = sort_findings(filtered)
    summary = summarize_findings(ordered, fail_on=fail_on)
    return CheckResult(
        schema_version=schema_version,
        baseline_source=baseline_source,
        current_source=current_source,
        findings=ordered,
        summary=summary,
    )
