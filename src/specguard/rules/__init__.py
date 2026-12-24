"""Compatibility rules registry and evaluator."""

from __future__ import annotations

from collections.abc import Callable, Sequence

from specguard.analyzer import Change
from specguard.models import Finding, RuleInfo
from specguard.rules.operations import OPERATION_RULES, evaluate_operation_change
from specguard.rules.parameters import PARAMETER_RULES, evaluate_parameter_change
from specguard.rules.schemas import SCHEMA_RULES, evaluate_schema_change

RuleEvaluator = Callable[[Change], list[Finding]]

RULE_CATALOG: tuple[RuleInfo, ...] = (
    *OPERATION_RULES,
    *PARAMETER_RULES,
    *SCHEMA_RULES,
)

_EVALUATORS: tuple[RuleEvaluator, ...] = (
    evaluate_operation_change,
    evaluate_parameter_change,
    evaluate_schema_change,
)


def evaluate_changes(changes: Sequence[Change]) -> list[Finding]:
    """Run all registered compatibility rules across structural changes."""
    findings: list[Finding] = []
    for change in changes:
        for evaluator in _EVALUATORS:
            findings.extend(evaluator(change))
    return findings


__all__ = ["RULE_CATALOG", "RuleEvaluator", "evaluate_changes"]
