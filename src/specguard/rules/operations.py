"""Compatibility rules for API paths and HTTP operations."""

from __future__ import annotations

from specguard.analyzer import Change
from specguard.models import Compatibility, Finding, RuleInfo

OPERATION_RULES: tuple[RuleInfo, ...] = (
    RuleInfo(
        id="SG-OP-001",
        title="Path or operation removed",
        default_classification=Compatibility.BREAKING,
        description="An existing URL path or HTTP method was removed.",
        assumption="Existing consumers calling this endpoint will receive 404 or 405.",
    ),
    RuleInfo(
        id="SG-OP-002",
        title="Path or operation added",
        default_classification=Compatibility.COMPATIBLE,
        description="A new URL path or HTTP method was added.",
        assumption="Additive endpoints do not affect existing consumers.",
    ),
    RuleInfo(
        id="SG-OP-003",
        title="Path parameter renamed",
        default_classification=Compatibility.UNKNOWN,
        description=(
            "A path template parameter name changed without altering structure."
        ),
        assumption=(
            "HTTP routing treats both templates equivalently, but generated SDKs "
            "and OpenAPI-bound clients often bind parameter names."
        ),
    ),
    RuleInfo(
        id="SG-OP-004",
        title="Operation deprecation status changed",
        default_classification=Compatibility.INFORMATIONAL,
        description="An operation's deprecated flag was added or removed.",
        assumption="Deprecation metadata does not change runtime request handling.",
    ),
    RuleInfo(
        id="SG-OP-005",
        title="Operation documentation changed",
        default_classification=Compatibility.INFORMATIONAL,
        description="An operation's summary or description changed.",
        assumption="Documentation text changes do not alter wire compatibility.",
    ),
)


def evaluate_operation_change(change: Change) -> list[Finding]:
    """Evaluate a path- or operation-level structural change."""
    ct = change.change_type

    if ct in {"path_removed", "operation_removed"}:
        label = "Path" if ct == "path_removed" else "Operation"
        return [
            Finding(
                rule_id="SG-OP-001",
                classification=Compatibility.BREAKING,
                location=change.location,
                message=f"{label} removed: {change.location}.",
                assumption=(
                    "Existing consumers calling this endpoint will receive 404 or 405."
                ),
                before=change.before,
                after=change.after,
                context=change.context,
            )
        ]

    if ct in {"path_added", "operation_added"}:
        label = "Path" if ct == "path_added" else "Operation"
        return [
            Finding(
                rule_id="SG-OP-002",
                classification=Compatibility.COMPATIBLE,
                location=change.location,
                message=f"{label} added: {change.location}.",
                assumption="Additive endpoints do not affect existing consumers.",
                before=change.before,
                after=change.after,
                context=change.context,
            )
        ]

    if ct == "path_param_renamed":
        return [
            Finding(
                rule_id="SG-OP-003",
                classification=Compatibility.UNKNOWN,
                location=change.location,
                message=(
                    f"Path parameter renamed from {change.before} to {change.after}."
                ),
                assumption=(
                    "HTTP routing treats both templates equivalently, but generated "
                    "SDKs and OpenAPI-bound clients often bind parameter names."
                ),
                before=change.before,
                after=change.after,
                context=change.context,
            )
        ]

    if ct == "operation_deprecated_changed":
        action = "marked deprecated" if change.after else "un-deprecated"
        return [
            Finding(
                rule_id="SG-OP-004",
                classification=Compatibility.INFORMATIONAL,
                location=change.location,
                message=f"Operation {action}: {change.location}.",
                assumption=(
                    "Deprecation metadata does not change runtime request handling."
                ),
                before=change.before,
                after=change.after,
                context=change.context,
            )
        ]

    if ct == "operation_docs_changed":
        return [
            Finding(
                rule_id="SG-OP-005",
                classification=Compatibility.INFORMATIONAL,
                location=change.location,
                message=f"Operation documentation changed at {change.location}.",
                assumption=(
                    "Documentation text changes do not alter wire compatibility."
                ),
                before=change.before,
                after=change.after,
                context=change.context,
            )
        ]

    return []
