"""Unit tests for SpecGuard compatibility rules."""

from __future__ import annotations

import pytest

from specguard.analyzer import Change
from specguard.models import Compatibility
from specguard.rules import RULE_CATALOG, evaluate_changes


def test_rule_catalog_ids_are_unique_and_documented() -> None:
    ids = [rule.id for rule in RULE_CATALOG]
    assert len(ids) == len(set(ids))
    for rule in RULE_CATALOG:
        assert rule.id.startswith("SG-")
        assert rule.title.strip()
        assert rule.description.strip()
        assert rule.assumption.strip()


@pytest.mark.parametrize(
    ("change", "expected_rule", "expected_class"),
    [
        (
            Change("path_removed", "/users", "path", before="/users"),
            "SG-OP-001",
            Compatibility.BREAKING,
        ),
        (
            Change("operation_removed", "DELETE /users", "operation", before="delete"),
            "SG-OP-001",
            Compatibility.BREAKING,
        ),
        (
            Change("path_added", "/orders", "path", after="/orders"),
            "SG-OP-002",
            Compatibility.COMPATIBLE,
        ),
        (
            Change(
                "path_param_renamed",
                "/users/{id} -> /users/{user_id}",
                "path",
                before=["id"],
                after=["user_id"],
            ),
            "SG-OP-003",
            Compatibility.UNKNOWN,
        ),
        (
            Change(
                "operation_deprecated_changed",
                "GET /users",
                "operation",
                before=False,
                after=True,
            ),
            "SG-OP-004",
            Compatibility.INFORMATIONAL,
        ),
        (
            Change(
                "operation_docs_changed",
                "GET /users",
                "operation",
                before={"summary": "Old", "description": None},
                after={"summary": "New", "description": None},
            ),
            "SG-OP-005",
            Compatibility.INFORMATIONAL,
        ),
        (
            Change(
                "parameter_added",
                "GET /users -> parameter[query:tenant]",
                "parameter",
                after=True,
            ),
            "SG-PARAM-001",
            Compatibility.BREAKING,
        ),
        (
            Change(
                "parameter_added",
                "GET /users -> parameter[query:filter]",
                "parameter",
                after=False,
            ),
            "SG-PARAM-003",
            Compatibility.COMPATIBLE,
        ),
        (
            Change(
                "parameter_removed",
                "GET /users -> parameter[query:limit]",
                "parameter",
                before=False,
            ),
            "SG-PARAM-002",
            Compatibility.BREAKING,
        ),
        (
            Change(
                "property_removed",
                "GET /users -> response[200][application/json].email",
                "response",
                before=True,
            ),
            "SG-SCHEMA-001",
            Compatibility.BREAKING,
        ),
        (
            Change(
                "property_added",
                "POST /users -> requestBody[application/json].nickname",
                "request",
                after=False,
            ),
            "SG-SCHEMA-003",
            Compatibility.COMPATIBLE,
        ),
        (
            Change(
                "property_added",
                "POST /users -> requestBody[application/json].tenant_id",
                "request",
                after=True,
            ),
            "SG-SCHEMA-003",
            Compatibility.BREAKING,
        ),
        (
            Change(
                "property_added",
                "GET /users -> response[200][application/json].avatar_url",
                "response",
                after=False,
            ),
            "SG-SCHEMA-003",
            Compatibility.COMPATIBLE,
        ),
        (
            Change(
                "property_required_changed",
                "POST /users -> requestBody[application/json].name",
                "request",
                before=False,
                after=True,
            ),
            "SG-SCHEMA-002",
            Compatibility.BREAKING,
        ),
        (
            Change(
                "property_required_changed",
                "GET /users -> response[200][application/json].name",
                "response",
                before=False,
                after=True,
            ),
            "SG-SCHEMA-002",
            Compatibility.COMPATIBLE,
        ),
        (
            Change(
                "property_required_changed",
                "GET /users -> response[200][application/json].name",
                "response",
                before=True,
                after=False,
            ),
            "SG-SCHEMA-002",
            Compatibility.BREAKING,
        ),
        (
            Change(
                "schema_type_changed",
                "GET /users -> response[200][application/json].id",
                "response",
                before="integer",
                after="string",
            ),
            "SG-SCHEMA-004",
            Compatibility.BREAKING,
        ),
        (
            Change(
                "schema_nullable_changed",
                "POST /users -> requestBody[application/json].bio",
                "request",
                before=False,
                after=True,
            ),
            "SG-SCHEMA-005",
            Compatibility.COMPATIBLE,
        ),
        (
            Change(
                "schema_nullable_changed",
                "GET /users -> response[200][application/json].bio",
                "response",
                before=False,
                after=True,
            ),
            "SG-SCHEMA-005",
            Compatibility.BREAKING,
        ),
        (
            Change(
                "enum_value_removed",
                "GET /orders -> response[200][application/json].status",
                "response",
                before="pending",
            ),
            "SG-SCHEMA-006",
            Compatibility.BREAKING,
        ),
        (
            Change(
                "enum_value_added",
                "GET /orders -> response[200][application/json].status",
                "response",
                after="archived",
            ),
            "SG-SCHEMA-006",
            Compatibility.UNKNOWN,
        ),
        (
            Change(
                "enum_value_added",
                "POST /orders -> requestBody[application/json].status",
                "request",
                after="archived",
            ),
            "SG-SCHEMA-006",
            Compatibility.COMPATIBLE,
        ),
        (
            Change(
                "additional_properties_changed",
                "POST /orders -> requestBody[application/json]",
                "request",
                before=None,
                after=False,
            ),
            "SG-SCHEMA-007",
            Compatibility.BREAKING,
        ),
        (
            Change(
                "additional_properties_changed",
                "GET /orders -> response[200][application/json]",
                "response",
                before=None,
                after=False,
            ),
            "SG-SCHEMA-007",
            Compatibility.UNKNOWN,
        ),
        (
            Change(
                "schema_depth_limit_exceeded",
                "GET /tree -> response[200][application/json]",
                "response",
            ),
            "SG-SCHEMA-009",
            Compatibility.UNKNOWN,
        ),
    ],
)
def test_evaluate_changes_classifications_and_assumptions(
    change: Change,
    expected_rule: str,
    expected_class: Compatibility,
) -> None:
    findings = evaluate_changes([change])
    assert len(findings) == 1
    finding = findings[0]
    assert finding.rule_id == expected_rule
    assert finding.classification == expected_class
    assert finding.assumption.strip()
    assert finding.message.strip()
