"""Pure presentation renderers for SpecGuard check results."""

from __future__ import annotations

import json
from typing import Any

from specguard.models import CheckResult, Compatibility

_ANSI_RESET = "\033[0m"
_ANSI_COLORS: dict[Compatibility, str] = {
    Compatibility.BREAKING: "\033[31m",
    Compatibility.UNKNOWN: "\033[33m",
    Compatibility.COMPATIBLE: "\033[32m",
    Compatibility.INFORMATIONAL: "\033[36m",
}

_SECTION_ORDER: tuple[Compatibility, ...] = (
    Compatibility.BREAKING,
    Compatibility.UNKNOWN,
    Compatibility.COMPATIBLE,
    Compatibility.INFORMATIONAL,
)


def _format_label(classification: Compatibility, *, use_color: bool) -> str:
    label = f"[{classification.value.upper()}]"
    if not use_color:
        return label
    color = _ANSI_COLORS.get(classification, "")
    return f"{color}{label}{_ANSI_RESET}" if color else label


def render_terminal(result: CheckResult, *, use_color: bool = False) -> str:
    """Render a scannable, ``NO_COLOR``-friendly terminal report."""
    lines: list[str] = [
        "SpecGuard Contract Check",
        f"Baseline: {result.baseline_source}",
        f"Current:  {result.current_source}",
    ]

    if not result.findings:
        lines.append("")
        lines.append("No API contract changes detected.")
    else:
        for classification in _SECTION_ORDER:
            group = [
                item
                for item in result.findings
                if item.classification == classification
            ]
            if not group:
                continue
            lines.append("")
            label = _format_label(classification, use_color=use_color)
            lines.append(f"{label} ({len(group)})")
            for finding in group:
                lines.append(f"  - {finding.rule_id} {finding.location}")
                lines.append(f"    {finding.message}")
                if finding.assumption:
                    lines.append(f"    Assumption: {finding.assumption}")

    counts = result.summary.counts
    fail_on_display = (
        ", ".join(sorted(item.value for item in result.summary.fail_on)) or "none"
    )
    status = "PASSED" if result.summary.passed else "FAILED"
    lines.extend(
        [
            "",
            (
                "Summary: "
                f"{counts.get('breaking', 0)} breaking, "
                f"{counts.get('unknown', 0)} unknown, "
                f"{counts.get('compatible', 0)} compatible, "
                f"{counts.get('informational', 0)} informational"
            ),
            f"Fail on: {fail_on_display}",
            f"Result:  {status}",
        ]
    )
    return "\n".join(lines) + "\n"


def result_to_dict(result: CheckResult) -> dict[str, Any]:
    """Convert a ``CheckResult`` into a stable, JSON-serializable dictionary."""
    return {
        "schema_version": result.schema_version,
        "baseline_source": result.baseline_source,
        "current_source": result.current_source,
        "summary": {
            "passed": result.summary.passed,
            "fail_on": sorted(item.value for item in result.summary.fail_on),
            "counts": dict(sorted(result.summary.counts.items())),
        },
        "findings": [
            {
                "rule_id": item.rule_id,
                "classification": item.classification.value,
                "location": item.location,
                "context": item.context,
                "message": item.message,
                "assumption": item.assumption,
                "before": item.before,
                "after": item.after,
            }
            for item in result.findings
        ],
    }


def render_json(result: CheckResult) -> str:
    """Render a deterministic, versioned JSON report."""
    payload = result_to_dict(result)
    return json.dumps(payload, sort_keys=True, indent=2, ensure_ascii=False) + "\n"


def _escape_md_cell(value: str) -> str:
    return value.replace("|", "\\|").replace("\n", " ")


def render_markdown(result: CheckResult) -> str:
    """Render a GitHub-flavored Markdown report for PR comments and job summaries."""
    status = "PASSED" if result.summary.passed else "FAILED"
    counts = result.summary.counts
    fail_on_display = (
        ", ".join(f"`{item.value}`" for item in sorted(result.summary.fail_on))
        or "`none`"
    )

    lines: list[str] = [
        f"## SpecGuard Contract Check — {status}",
        "",
        f"- **Baseline:** `{result.baseline_source}`",
        f"- **Current:** `{result.current_source}`",
        f"- **Fail on:** {fail_on_display}",
        "",
        "| Classification | Count |",
        "| :--- | ---: |",
        f"| Breaking | {counts.get('breaking', 0)} |",
        f"| Unknown | {counts.get('unknown', 0)} |",
        f"| Compatible | {counts.get('compatible', 0)} |",
        f"| Informational | {counts.get('informational', 0)} |",
    ]

    if not result.findings:
        lines.extend(["", "No API contract changes detected."])
    else:
        for classification in _SECTION_ORDER:
            group = [
                item
                for item in result.findings
                if item.classification == classification
            ]
            if not group:
                continue
            lines.extend(
                [
                    "",
                    f"### {classification.value.capitalize()} ({len(group)})",
                    "",
                    "| Rule | Location | Message | Assumption |",
                    "| :--- | :--- | :--- | :--- |",
                ]
            )
            for finding in group:
                lines.append(
                    "| "
                    f"`{finding.rule_id}` | "
                    f"`{_escape_md_cell(finding.location)}` | "
                    f"{_escape_md_cell(finding.message)} | "
                    f"{_escape_md_cell(finding.assumption)} |"
                )

    return "\n".join(lines) + "\n"
