"""Context-aware compatibility rules for request, response, and parameter schemas."""

from __future__ import annotations

from typing import Any

from specguard.analyzer import Change
from specguard.models import Compatibility, Finding, RuleInfo

SCHEMA_RULES: tuple[RuleInfo, ...] = (
    RuleInfo(
        id="SG-SCHEMA-001",
        title="Property removed",
        default_classification=Compatibility.BREAKING,
        description="A property was removed from a request or response schema.",
        assumption=(
            "Consumers reading a response field may break; clients sending a removed "
            "request field may lose behavior or be rejected under strict validation."
        ),
    ),
    RuleInfo(
        id="SG-SCHEMA-002",
        title="Property requiredness changed",
        default_classification=Compatibility.BREAKING,
        description="A property became required or optional (context-aware).",
        assumption=(
            "A field becoming required in a request breaks omitting clients; in a "
            "response it is generally compatible."
        ),
    ),
    RuleInfo(
        id="SG-SCHEMA-003",
        title="Property added",
        default_classification=Compatibility.COMPATIBLE,
        description="A property was added to a request or response schema.",
        assumption=(
            "Optional request fields and additive response fields are generally "
            "compatible under tolerant JSON consumers."
        ),
    ),
    RuleInfo(
        id="SG-SCHEMA-004",
        title="Schema type changed",
        default_classification=Compatibility.BREAKING,
        description="A field or parameter schema type changed.",
        assumption=(
            "Changing a value type breaks serialization/deserialization assumptions "
            "(integer -> number widening in responses is still flagged unless "
            "verified)."
        ),
    ),
    RuleInfo(
        id="SG-SCHEMA-005",
        title="Nullability changed",
        default_classification=Compatibility.UNKNOWN,
        description="A schema became nullable or non-nullable (context-aware).",
        assumption=(
            "Removing nullability from a request rejects null inputs; adding "
            "nullability to a response breaks clients assuming a non-null value."
        ),
    ),
    RuleInfo(
        id="SG-SCHEMA-006",
        title="Enum values changed",
        default_classification=Compatibility.UNKNOWN,
        description="An enum value was added or removed (context-aware).",
        assumption=(
            "Removing an enum value breaks callers/consumers relying on it; adding a "
            "response enum value is unknown because exhaustive clients may fail."
        ),
    ),
    RuleInfo(
        id="SG-SCHEMA-007",
        title="additionalProperties changed",
        default_classification=Compatibility.UNKNOWN,
        description="The additionalProperties constraint changed on an object schema.",
        assumption=(
            "OpenAPI omits additionalProperties by default (extra keys allowed). "
            "Tightening to false on a request breaks clients sending extra keys; "
            "response changes depend on consumer strictness."
        ),
    ),
    RuleInfo(
        id="SG-SCHEMA-008",
        title="Request/response envelope changed",
        default_classification=Compatibility.UNKNOWN,
        description=(
            "Request body requirement, content type, or response status changed."
        ),
        assumption="Depends on which status codes or media types consumers accept.",
    ),
    RuleInfo(
        id="SG-SCHEMA-009",
        title="Schema analysis bounded or external ref",
        default_classification=Compatibility.UNKNOWN,
        description="Traversal hit a cycle, recursion depth limit, or external $ref.",
        assumption=(
            "Static comparison cannot prove compatibility beyond the bounded "
            "traversal or external reference."
        ),
    ),
    RuleInfo(
        id="SG-SCHEMA-010",
        title="Union / composition branches changed",
        default_classification=Compatibility.UNKNOWN,
        description="A oneOf, anyOf, or allOf branch was added or removed.",
        assumption=(
            "Removing a union variant breaks consumers using it; adding a request "
            "variant is compatible, while adding a response variant may break strict "
            "clients."
        ),
    ),
    RuleInfo(
        id="SG-SCHEMA-011",
        title="Validation constraint changed",
        default_classification=Compatibility.UNKNOWN,
        description="A numeric or string validation constraint changed.",
        assumption=(
            "Tightening request constraints rejects previously valid payloads; "
            "relaxing response constraints may break clients assuming stricter bounds."
        ),
    ),
)


def evaluate_schema_change(change: Change) -> list[Finding]:
    """Evaluate schema-, body-, and response-level structural changes."""
    ct = change.change_type
    ctx = change.context
    loc = change.location

    if ct == "property_removed":
        if ctx == "response":
            assumption = (
                "Existing consumers may read or validate the presence of this "
                "response field."
            )
        else:
            assumption = (
                "Clients sending this request field may lose expected behavior or "
                "fail validation when strict schemas reject unknown fields."
            )
        return [
            Finding(
                rule_id="SG-SCHEMA-001",
                classification=Compatibility.BREAKING,
                location=loc,
                message=f"Property removed in {ctx} schema at {loc}.",
                assumption=assumption,
                before=change.before,
                after=change.after,
                context=ctx,
            )
        ]

    if ct == "property_added":
        is_required = bool(change.after)
        if ctx == "request" and is_required:
            return [
                Finding(
                    rule_id="SG-SCHEMA-003",
                    classification=Compatibility.BREAKING,
                    location=loc,
                    message=f"Required property added to request schema at {loc}.",
                    assumption=(
                        "Existing clients omitting this new required request field "
                        "will receive validation errors."
                    ),
                    before=change.before,
                    after=change.after,
                    context=ctx,
                )
            ]
        if ctx == "request":
            return [
                Finding(
                    rule_id="SG-SCHEMA-003",
                    classification=Compatibility.COMPATIBLE,
                    location=loc,
                    message=f"Optional property added to request schema at {loc}.",
                    assumption=(
                        "Existing clients omitting the field remain valid because "
                        "the server treats it as optional or applies a default."
                    ),
                    before=change.before,
                    after=change.after,
                    context=ctx,
                )
            ]
        if ctx == "response":
            return [
                Finding(
                    rule_id="SG-SCHEMA-003",
                    classification=Compatibility.COMPATIBLE,
                    location=loc,
                    message=f"Property added to response schema at {loc}.",
                    assumption=(
                        "Tolerant consumers ignore unknown response fields; strict "
                        "validators using additionalProperties: false may break."
                    ),
                    before=change.before,
                    after=change.after,
                    context=ctx,
                )
            ]
        return [
            Finding(
                rule_id="SG-SCHEMA-003",
                classification=Compatibility.UNKNOWN,
                location=loc,
                message=f"Property added in {ctx} schema at {loc}.",
                assumption="Compatibility depends on how consumers handle this field.",
                before=change.before,
                after=change.after,
                context=ctx,
            )
        ]

    if ct == "property_required_changed":
        became_required = bool(change.after) and not bool(change.before)
        if ctx == "request" and became_required:
            return [
                Finding(
                    rule_id="SG-SCHEMA-002",
                    classification=Compatibility.BREAKING,
                    location=loc,
                    message=f"Request property became required at {loc}.",
                    assumption=(
                        "Existing clients omitting this field will fail server "
                        "validation."
                    ),
                    before=change.before,
                    after=change.after,
                    context=ctx,
                )
            ]
        if ctx == "response" and not became_required:
            return [
                Finding(
                    rule_id="SG-SCHEMA-002",
                    classification=Compatibility.BREAKING,
                    location=loc,
                    message=f"Response property is no longer required at {loc}.",
                    assumption=(
                        "Existing consumers expecting this field to always be "
                        "present may fail."
                    ),
                    before=change.before,
                    after=change.after,
                    context=ctx,
                )
            ]
        return [
            Finding(
                rule_id="SG-SCHEMA-002",
                classification=Compatibility.COMPATIBLE,
                location=loc,
                message=(
                    "Property became "
                    f"{'required' if became_required else 'optional'} "
                    f"in {ctx} at {loc}."
                ),
                assumption=(
                    "Relaxing a request requirement or guaranteeing a response field "
                    "is backward-compatible."
                ),
                before=change.before,
                after=change.after,
                context=ctx,
            )
        ]

    if ct == "schema_type_changed":
        return [
            Finding(
                rule_id="SG-SCHEMA-004",
                classification=Compatibility.BREAKING,
                location=loc,
                message=(
                    f"Type changed from {change.before!r} to {change.after!r} at {loc}."
                ),
                assumption=(
                    "Existing clients and servers expect the previous JSON type."
                ),
                before=change.before,
                after=change.after,
                context=ctx,
            )
        ]

    if ct == "schema_nullable_changed":
        became_nullable = bool(change.after)
        if ctx == "request":
            classification = (
                Compatibility.COMPATIBLE if became_nullable else Compatibility.BREAKING
            )
            assumption = (
                "Allowing null in requests keeps non-null clients working."
                if became_nullable
                else "Clients previously sending null will fail validation."
            )
        elif ctx == "response":
            classification = (
                Compatibility.BREAKING if became_nullable else Compatibility.COMPATIBLE
            )
            assumption = (
                "Consumers expecting a non-null response value may crash on null."
                if became_nullable
                else "Always returning a non-null value satisfies nullable consumers."
            )
        else:
            classification = Compatibility.UNKNOWN
            assumption = "Parameter nullability impact depends on client serialization."
        return [
            Finding(
                rule_id="SG-SCHEMA-005",
                classification=classification,
                location=loc,
                message=(
                    f"Nullability changed from {change.before} to {change.after} "
                    f"in {ctx} at {loc}."
                ),
                assumption=assumption,
                before=change.before,
                after=change.after,
                context=ctx,
            )
        ]

    if ct == "enum_value_removed":
        return [
            Finding(
                rule_id="SG-SCHEMA-006",
                classification=Compatibility.BREAKING,
                location=loc,
                message=f"Enum value {change.before!r} removed at {loc}.",
                assumption=(
                    "Consumers or callers relying on this enum value may fail "
                    "validation or branching logic."
                ),
                before=change.before,
                after=change.after,
                context=ctx,
            )
        ]

    if ct == "enum_value_added":
        if ctx == "request":
            return [
                Finding(
                    rule_id="SG-SCHEMA-006",
                    classification=Compatibility.COMPATIBLE,
                    location=loc,
                    message=(f"Enum value {change.after!r} added to request at {loc}."),
                    assumption=(
                        "Existing clients continue sending previously valid enum "
                        "values."
                    ),
                    before=change.before,
                    after=change.after,
                    context=ctx,
                )
            ]
        return [
            Finding(
                rule_id="SG-SCHEMA-006",
                classification=Compatibility.UNKNOWN,
                location=loc,
                message=f"Enum value {change.after!r} added in {ctx} at {loc}.",
                assumption=(
                    "Tolerant consumers handle unknown values, while clients using "
                    "exhaustive switches or strict enum validation may fail."
                ),
                before=change.before,
                after=change.after,
                context=ctx,
            )
        ]

    if ct == "additional_properties_changed":
        tightened_to_false = change.after is False and change.before is not False
        if tightened_to_false and ctx == "request":
            return [
                Finding(
                    rule_id="SG-SCHEMA-007",
                    classification=Compatibility.BREAKING,
                    location=loc,
                    message=f"additionalProperties set to false in request at {loc}.",
                    assumption=(
                        "OpenAPI omits additionalProperties by default (extra keys "
                        "allowed). Tightening to false rejects previously accepted "
                        "payloads."
                    ),
                    before=change.before,
                    after=change.after,
                    context=ctx,
                )
            ]
        return [
            Finding(
                rule_id="SG-SCHEMA-007",
                classification=Compatibility.UNKNOWN,
                location=loc,
                message=(
                    f"additionalProperties changed from {change.before!r} to "
                    f"{change.after!r} in {ctx} at {loc}."
                ),
                assumption=(
                    "Compatibility depends on whether consumers send extra keys or "
                    "enforce strict schema validation."
                ),
                before=change.before,
                after=change.after,
                context=ctx,
            )
        ]

    if ct == "request_body_required_changed":
        became_required = bool(change.after) and not bool(change.before)
        return [
            Finding(
                rule_id="SG-SCHEMA-008",
                classification=(
                    Compatibility.BREAKING
                    if became_required
                    else Compatibility.COMPATIBLE
                ),
                location=loc,
                message=(
                    f"Request body became "
                    f"{'required' if became_required else 'optional'} at {loc}."
                ),
                assumption=(
                    "Clients sending no request body will receive validation errors."
                    if became_required
                    else "Existing clients sending a body remain valid."
                ),
                before=change.before,
                after=change.after,
                context=ctx,
            )
        ]

    if ct in {
        "request_content_type_removed",
        "response_content_type_removed",
        "response_removed",
    }:
        return [
            Finding(
                rule_id="SG-SCHEMA-008",
                classification=Compatibility.BREAKING,
                location=loc,
                message=f"Contract surface removed ({ct}) at {loc}.",
                assumption=(
                    "Existing consumers relying on this status code or media type "
                    "may fail."
                ),
                before=change.before,
                after=change.after,
                context=ctx,
            )
        ]

    if ct in {
        "request_content_type_added",
        "response_content_type_added",
        "response_added",
    }:
        return [
            Finding(
                rule_id="SG-SCHEMA-008",
                classification=Compatibility.COMPATIBLE,
                location=loc,
                message=f"Contract surface added ({ct}) at {loc}.",
                assumption=(
                    "Additive media types or response codes typically do not break "
                    "existing clients."
                ),
                before=change.before,
                after=change.after,
                context=ctx,
            )
        ]

    if ct in {
        "schema_cycle_encountered",
        "schema_depth_limit_exceeded",
        "schema_external_ref_changed",
    }:
        return [
            Finding(
                rule_id="SG-SCHEMA-009",
                classification=Compatibility.UNKNOWN,
                location=loc,
                message=f"Bounded schema analysis stopped ({ct}) at {loc}.",
                assumption=(
                    "Static comparison cannot prove compatibility beyond a cyclic, "
                    "depth-limited, or external $ref boundary."
                ),
                before=change.before,
                after=change.after,
                context=ctx,
            )
        ]

    if ct == "union_branch_removed":
        return [
            Finding(
                rule_id="SG-SCHEMA-010",
                classification=Compatibility.BREAKING,
                location=loc,
                message=f"Union/composition branch removed at {loc}.",
                assumption=(
                    "Consumers or callers relying on the removed union variant "
                    "may fail."
                ),
                before=change.before,
                after=change.after,
                context=ctx,
            )
        ]

    if ct == "union_branch_added":
        if ctx == "request":
            return [
                Finding(
                    rule_id="SG-SCHEMA-010",
                    classification=Compatibility.COMPATIBLE,
                    location=loc,
                    message=f"Union/composition branch added to request at {loc}.",
                    assumption=(
                        "Existing clients sending previously valid variants remain "
                        "valid."
                    ),
                    before=change.before,
                    after=change.after,
                    context=ctx,
                )
            ]
        return [
            Finding(
                rule_id="SG-SCHEMA-010",
                classification=Compatibility.UNKNOWN,
                location=loc,
                message=f"Union/composition branch added in {ctx} at {loc}.",
                assumption=(
                    "Tolerant consumers may handle new variants, while strict "
                    "deserializers may fail."
                ),
                before=change.before,
                after=change.after,
                context=ctx,
            )
        ]

    if ct == "constraint_changed":
        keyword = (
            change.before.get("keyword")
            if isinstance(change.before, dict)
            else "constraint"
        )
        b_val = change.before.get("value") if isinstance(change.before, dict) else None
        a_val = change.after.get("value") if isinstance(change.after, dict) else None
        classification, assumption = _classify_constraint_change(
            keyword=str(keyword),
            before_val=b_val,
            after_val=a_val,
            context=ctx,
        )
        return [
            Finding(
                rule_id="SG-SCHEMA-011",
                classification=classification,
                location=loc,
                message=(
                    f"Constraint '{keyword}' changed from {b_val!r} to {a_val!r} "
                    f"in {ctx} at {loc}."
                ),
                assumption=assumption,
                before=b_val,
                after=a_val,
                context=ctx,
            )
        ]

    return []


def _classify_constraint_change(
    *,
    keyword: str,
    before_val: Any,
    after_val: Any,
    context: str,
) -> tuple[Compatibility, str]:
    lower_bounds = {"minLength", "minimum", "exclusiveMinimum"}
    upper_bounds = {"maxLength", "maximum", "exclusiveMaximum"}

    tightened = False
    relaxed = False
    if keyword in lower_bounds:
        if before_val is None and after_val is not None:
            tightened = True
        elif before_val is not None and after_val is None:
            relaxed = True
        elif isinstance(before_val, (int, float)) and isinstance(
            after_val, (int, float)
        ):
            tightened = after_val > before_val
            relaxed = after_val < before_val
    elif keyword in upper_bounds:
        if before_val is None and after_val is not None:
            tightened = True
        elif before_val is not None and after_val is None:
            relaxed = True
        elif isinstance(before_val, (int, float)) and isinstance(
            after_val, (int, float)
        ):
            tightened = after_val < before_val
            relaxed = after_val > before_val
    elif keyword == "pattern":
        if before_val is None and after_val is not None:
            tightened = True
        elif before_val is not None and after_val is None:
            relaxed = True

    if context == "request":
        if tightened:
            return (
                Compatibility.BREAKING,
                "Tightening request validation constraints rejects previously "
                "accepted payloads.",
            )
        if relaxed:
            return (
                Compatibility.COMPATIBLE,
                "Relaxing request validation constraints keeps existing clients valid.",
            )
        return (
            Compatibility.UNKNOWN,
            "Changing a request regex pattern may reject previously valid inputs.",
        )

    if context == "response":
        if tightened:
            return (
                Compatibility.COMPATIBLE,
                "Tighter response constraints still satisfy clients expecting looser "
                "bounds.",
            )
        return (
            Compatibility.UNKNOWN,
            "Relaxing or changing response constraints may break clients validating "
            "the previous bounds.",
        )

    return (
        Compatibility.UNKNOWN,
        "Constraint impact depends on client and server validation.",
    )
