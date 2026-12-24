"""Compatibility rules for operation parameters."""

from __future__ import annotations

from specguard.analyzer import Change
from specguard.models import Compatibility, Finding, RuleInfo

PARAMETER_RULES: tuple[RuleInfo, ...] = (
    RuleInfo(
        id="SG-PARAM-001",
        title="Required parameter added or made required",
        default_classification=Compatibility.BREAKING,
        description="A new required parameter was added or became required.",
        assumption="Existing clients that omit the parameter will receive 422/400.",
    ),
    RuleInfo(
        id="SG-PARAM-002",
        title="Parameter removed",
        default_classification=Compatibility.BREAKING,
        description="An existing request parameter was removed.",
        assumption=(
            "Existing clients sending this parameter may rely on its filtering or "
            "routing behavior."
        ),
    ),
    RuleInfo(
        id="SG-PARAM-003",
        title="Optional parameter added or made optional",
        default_classification=Compatibility.COMPATIBLE,
        description="An optional parameter was added or relaxed from required.",
        assumption="Existing clients remain valid when omitting optional parameters.",
    ),
)


def evaluate_parameter_change(change: Change) -> list[Finding]:
    """Evaluate a parameter-level structural change."""
    ct = change.change_type

    if ct == "parameter_removed":
        return [
            Finding(
                rule_id="SG-PARAM-002",
                classification=Compatibility.BREAKING,
                location=change.location,
                message=f"Parameter removed at {change.location}.",
                assumption=(
                    "Existing clients sending this parameter may rely on its "
                    "filtering or routing behavior."
                ),
                before=change.before,
                after=change.after,
                context=change.context,
            )
        ]

    if ct == "parameter_added":
        is_required = bool(change.after)
        if is_required:
            return [
                Finding(
                    rule_id="SG-PARAM-001",
                    classification=Compatibility.BREAKING,
                    location=change.location,
                    message=f"Required parameter added at {change.location}.",
                    assumption=(
                        "Existing clients that omit the parameter will receive 422/400."
                    ),
                    before=change.before,
                    after=change.after,
                    context=change.context,
                )
            ]
        return [
            Finding(
                rule_id="SG-PARAM-003",
                classification=Compatibility.COMPATIBLE,
                location=change.location,
                message=f"Optional parameter added at {change.location}.",
                assumption=(
                    "Existing clients remain valid when omitting optional parameters."
                ),
                before=change.before,
                after=change.after,
                context=change.context,
            )
        ]

    if ct == "parameter_required_changed":
        became_required = bool(change.after) and not bool(change.before)
        if became_required:
            return [
                Finding(
                    rule_id="SG-PARAM-001",
                    classification=Compatibility.BREAKING,
                    location=change.location,
                    message=f"Parameter became required at {change.location}.",
                    assumption=(
                        "Existing clients that omit the parameter will receive 422/400."
                    ),
                    before=change.before,
                    after=change.after,
                    context=change.context,
                )
            ]
        return [
            Finding(
                rule_id="SG-PARAM-003",
                classification=Compatibility.COMPATIBLE,
                location=change.location,
                message=f"Parameter became optional at {change.location}.",
                assumption=(
                    "Existing clients remain valid when omitting optional parameters."
                ),
                before=change.before,
                after=change.after,
                context=change.context,
            )
        ]

    return []
