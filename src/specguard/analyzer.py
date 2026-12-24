"""Bounded OpenAPI normalization and structural contract comparison engine."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from specguard.models import NormalizationError, SpecDocument

DEFAULT_MAX_REF_DEPTH = 32
_HTTP_METHODS = ("delete", "get", "head", "options", "patch", "post", "put", "trace")
_PATH_PARAM_RE = re.compile(r"\{([^}]+)\}")


@dataclass(frozen=True)
class Change:
    """A normalized structural difference detected between two OpenAPI specs."""

    change_type: str
    location: str
    context: str
    before: Any = None
    after: Any = None
    path: str | None = None
    method: str | None = None


@dataclass(frozen=True)
class _ResolutionResult:
    schema: dict[str, Any]
    cycle: bool = False
    depth_exceeded: bool = False
    external_ref: str | None = None


def normalize_path_template(path: str) -> str:
    """Replace path parameter names with ``{}`` for structural route matching."""
    return _PATH_PARAM_RE.sub("{}", path)


def _extract_path_params(path: str) -> tuple[str, ...]:
    return tuple(_PATH_PARAM_RE.findall(path))


def _unescape_pointer_token(token: str) -> str:
    return token.replace("~1", "/").replace("~0", "~")


def _is_null_schema(schema: Any) -> bool:
    return isinstance(schema, dict) and schema.get("type") == "null"


def normalize_nullable_schema(schema: dict[str, Any]) -> dict[str, Any]:
    """Canonicalize OpenAPI 3.1/3.0 nullable forms without losing sibling metadata.

    Converts:
    - ``{"anyOf": [T, {"type": "null"}]}`` -> ``{**T, "nullable": True}``
    - ``{"type": ["string", "null"]}`` -> ``{"type": "string", "nullable": True}``
    - ``{"type": "string", "nullable": True}`` -> unchanged
    """
    normalized = dict(schema)

    schema_type = normalized.get("type")
    if isinstance(schema_type, list) and "null" in schema_type:
        non_null_types = [item for item in schema_type if item != "null"]
        if len(non_null_types) == 1:
            normalized["type"] = non_null_types[0]
            normalized["nullable"] = True
        elif non_null_types:
            normalized["type"] = non_null_types
            normalized["nullable"] = True

    any_of = normalized.get("anyOf")
    if isinstance(any_of, list) and any(_is_null_schema(item) for item in any_of):
        non_null = [item for item in any_of if not _is_null_schema(item)]
        if len(non_null) == 1 and isinstance(non_null[0], dict):
            siblings = {k: v for k, v in normalized.items() if k != "anyOf"}
            merged = dict(non_null[0])
            for key, value in siblings.items():
                if key == "nullable":
                    merged["nullable"] = bool(merged.get("nullable") or value)
                else:
                    merged.setdefault(key, value)
            merged["nullable"] = True
            return merged
        if non_null:
            normalized["anyOf"] = non_null
            normalized["nullable"] = True

    return normalized


class RefResolver:
    """Lazy, memoized internal JSON Pointer resolver with cycle and depth guards."""

    def __init__(
        self,
        root_spec: dict[str, Any],
        *,
        max_depth: int = DEFAULT_MAX_REF_DEPTH,
    ) -> None:
        if max_depth < 1:
            raise NormalizationError("max_depth must be at least 1.")
        self._root = root_spec
        self._max_depth = max_depth
        self._lookup_cache: dict[str, dict[str, Any]] = {}

    def lookup(self, ref: str) -> dict[str, Any]:
        """Resolve a single internal ``#/`` JSON Pointer without recursive expansion."""
        if ref in self._lookup_cache:
            return self._lookup_cache[ref]

        if not ref.startswith("#/"):
            raise NormalizationError(
                f"Unsupported non-internal reference {ref!r}: expected '#/' pointer."
            )

        current: Any = self._root
        for raw_token in ref[2:].split("/"):
            token = _unescape_pointer_token(raw_token)
            if isinstance(current, dict) and token in current:
                current = current[token]
            elif isinstance(current, list):
                try:
                    index = int(token)
                    current = current[index]
                except (ValueError, IndexError) as exc:
                    raise NormalizationError(
                        f"Broken internal reference {ref!r}: invalid index {token!r}."
                    ) from exc
            else:
                raise NormalizationError(
                    f"Broken internal reference {ref!r}: segment {token!r} not found."
                )

        if not isinstance(current, dict):
            raise NormalizationError(
                f"Invalid internal reference {ref!r}: target is not an object."
            )

        self._lookup_cache[ref] = current
        return current

    def resolve_step(
        self,
        schema: dict[str, Any],
        *,
        active_refs: frozenset[str] = frozenset(),
        depth: int = 0,
    ) -> _ResolutionResult:
        """Follow chained ``$ref`` pointers lazily until a concrete schema is reached.

        Never eagerly expands nested property references.
        """
        current = schema
        seen = set(active_refs)
        current_depth = depth

        while "$ref" in current:
            ref = current["$ref"]
            if not isinstance(ref, str):
                raise NormalizationError(
                    f"Invalid '$ref' value {ref!r}: expected a string."
                )
            if not ref.startswith("#/"):
                return _ResolutionResult(schema=current, external_ref=ref)
            if ref in seen:
                return _ResolutionResult(schema=current, cycle=True)
            if current_depth >= self._max_depth:
                return _ResolutionResult(schema=current, depth_exceeded=True)

            target = self.lookup(ref)
            seen.add(ref)
            current_depth += 1

            siblings = {k: v for k, v in current.items() if k != "$ref"}
            if siblings:
                merged = dict(target)
                merged.update(siblings)
                current = merged
            else:
                current = target

        return _ResolutionResult(schema=normalize_nullable_schema(current))


_CONSTRAINT_KEYS = (
    "minLength",
    "maxLength",
    "minimum",
    "maximum",
    "exclusiveMinimum",
    "exclusiveMaximum",
    "pattern",
)
_UNION_KEYS = ("oneOf", "anyOf", "allOf")


def _compare_constraints(
    before: dict[str, Any],
    after: dict[str, Any],
    *,
    location: str,
    context: str,
    path: str | None,
    method: str | None,
    changes: list[Change],
) -> None:
    for key in _CONSTRAINT_KEYS:
        b_val = before.get(key)
        a_val = after.get(key)
        if b_val != a_val:
            changes.append(
                Change(
                    change_type="constraint_changed",
                    location=f"{location}[{key}]",
                    context=context,
                    before={"keyword": key, "value": b_val},
                    after={"keyword": key, "value": a_val},
                    path=path,
                    method=method,
                )
            )


def _compare_unions(
    before: dict[str, Any],
    after: dict[str, Any],
    *,
    location: str,
    context: str,
    path: str | None,
    method: str | None,
    changes: list[Change],
) -> None:
    for key in _UNION_KEYS:
        b_list = before.get(key) if isinstance(before.get(key), list) else []
        a_list = after.get(key) if isinstance(after.get(key), list) else []
        if not b_list and not a_list:
            continue

        b_canon = [_canonical_json_value(item) for item in b_list]
        a_canon = [_canonical_json_value(item) for item in a_list]
        for branch in b_canon:
            if branch not in a_canon:
                changes.append(
                    Change(
                        change_type="union_branch_removed",
                        location=f"{location}[{key}]",
                        context=context,
                        before=branch,
                        after=None,
                        path=path,
                        method=method,
                    )
                )
        for branch in a_canon:
            if branch not in b_canon:
                changes.append(
                    Change(
                        change_type="union_branch_added",
                        location=f"{location}[{key}]",
                        context=context,
                        before=None,
                        after=branch,
                        path=path,
                        method=method,
                    )
                )


def _canonical_json_value(value: Any) -> Any:
    if isinstance(value, dict):
        return {k: _canonical_json_value(value[k]) for k in sorted(value)}
    if isinstance(value, list):
        return [_canonical_json_value(item) for item in value]
    return value


def _compare_schemas(
    before_raw: dict[str, Any],
    after_raw: dict[str, Any],
    before_resolver: RefResolver,
    after_resolver: RefResolver,
    *,
    location: str,
    context: str,
    path: str | None,
    method: str | None,
    before_active: frozenset[str],
    after_active: frozenset[str],
    depth: int,
    max_depth: int,
    changes: list[Change],
) -> None:
    if depth > max_depth:
        changes.append(
            Change(
                change_type="schema_depth_limit_exceeded",
                location=location,
                context=context,
                before=before_raw.get("$ref"),
                after=after_raw.get("$ref"),
                path=path,
                method=method,
            )
        )
        return

    before_ref = before_raw.get("$ref")
    after_ref = after_raw.get("$ref")
    before_is_cycle = isinstance(before_ref, str) and before_ref in before_active
    after_is_cycle = isinstance(after_ref, str) and after_ref in after_active
    if before_is_cycle or after_is_cycle:
        if not (before_is_cycle and after_is_cycle and before_ref == after_ref):
            changes.append(
                Change(
                    change_type="schema_cycle_encountered",
                    location=location,
                    context=context,
                    before=before_ref,
                    after=after_ref,
                    path=path,
                    method=method,
                )
            )
        return

    next_before_active = (
        before_active | {before_ref} if isinstance(before_ref, str) else before_active
    )
    next_after_active = (
        after_active | {after_ref} if isinstance(after_ref, str) else after_active
    )

    before_res = before_resolver.resolve_step(
        before_raw, active_refs=before_active, depth=depth
    )
    after_res = after_resolver.resolve_step(
        after_raw, active_refs=after_active, depth=depth
    )

    if before_res.cycle or after_res.cycle:
        if before_res.cycle and after_res.cycle:
            return
        changes.append(
            Change(
                change_type="schema_cycle_encountered",
                location=location,
                context=context,
                before=before_raw.get("$ref"),
                after=after_raw.get("$ref"),
                path=path,
                method=method,
            )
        )
        return

    if before_res.depth_exceeded or after_res.depth_exceeded:
        changes.append(
            Change(
                change_type="schema_depth_limit_exceeded",
                location=location,
                context=context,
                before=before_raw.get("$ref"),
                after=after_raw.get("$ref"),
                path=path,
                method=method,
            )
        )
        return

    if before_res.external_ref or after_res.external_ref:
        if before_res.external_ref != after_res.external_ref:
            changes.append(
                Change(
                    change_type="schema_external_ref_changed",
                    location=location,
                    context=context,
                    before=before_res.external_ref,
                    after=after_res.external_ref,
                    path=path,
                    method=method,
                )
            )
        return

    before = before_res.schema
    after = after_res.schema

    before_type = before.get("type")
    after_type = after.get("type")
    if before_type != after_type:
        changes.append(
            Change(
                change_type="schema_type_changed",
                location=location,
                context=context,
                before=before_type,
                after=after_type,
                path=path,
                method=method,
            )
        )

    before_nullable = bool(before.get("nullable", False))
    after_nullable = bool(after.get("nullable", False))
    if before_nullable != after_nullable:
        changes.append(
            Change(
                change_type="schema_nullable_changed",
                location=location,
                context=context,
                before=before_nullable,
                after=after_nullable,
                path=path,
                method=method,
            )
        )

    if "enum" in before or "enum" in after:
        before_enum = before.get("enum") if isinstance(before.get("enum"), list) else []
        after_enum = after.get("enum") if isinstance(after.get("enum"), list) else []
        before_canonical = [_canonical_json_value(v) for v in before_enum]
        after_canonical = [_canonical_json_value(v) for v in after_enum]
        for value in before_canonical:
            if value not in after_canonical:
                changes.append(
                    Change(
                        change_type="enum_value_removed",
                        location=location,
                        context=context,
                        before=value,
                        after=None,
                        path=path,
                        method=method,
                    )
                )
        for value in after_canonical:
            if value not in before_canonical:
                changes.append(
                    Change(
                        change_type="enum_value_added",
                        location=location,
                        context=context,
                        before=None,
                        after=value,
                        path=path,
                        method=method,
                    )
                )

    before_addl = before.get("additionalProperties")
    after_addl = after.get("additionalProperties")
    if before_addl != after_addl:
        changes.append(
            Change(
                change_type="additional_properties_changed",
                location=location,
                context=context,
                before=before_addl,
                after=after_addl,
                path=path,
                method=method,
            )
        )

    _compare_constraints(
        before,
        after,
        location=location,
        context=context,
        path=path,
        method=method,
        changes=changes,
    )
    _compare_unions(
        before,
        after,
        location=location,
        context=context,
        path=path,
        method=method,
        changes=changes,
    )

    before_props = (
        before.get("properties") if isinstance(before.get("properties"), dict) else {}
    )
    after_props = (
        after.get("properties") if isinstance(after.get("properties"), dict) else {}
    )
    before_required = set(before.get("required") or [])
    after_required = set(after.get("required") or [])

    for prop_name in sorted(set(before_props) - set(after_props)):
        changes.append(
            Change(
                change_type="property_removed",
                location=f"{location}.{prop_name}",
                context=context,
                before=prop_name in before_required,
                after=None,
                path=path,
                method=method,
            )
        )

    for prop_name in sorted(set(after_props) - set(before_props)):
        changes.append(
            Change(
                change_type="property_added",
                location=f"{location}.{prop_name}",
                context=context,
                before=None,
                after=prop_name in after_required,
                path=path,
                method=method,
            )
        )

    for prop_name in sorted(set(before_props) & set(after_props)):
        prop_location = f"{location}.{prop_name}"
        was_req = prop_name in before_required
        is_req = prop_name in after_required
        if was_req != is_req:
            changes.append(
                Change(
                    change_type="property_required_changed",
                    location=prop_location,
                    context=context,
                    before=was_req,
                    after=is_req,
                    path=path,
                    method=method,
                )
            )

        b_prop = before_props[prop_name]
        a_prop = after_props[prop_name]
        if isinstance(b_prop, dict) and isinstance(a_prop, dict):
            _compare_schemas(
                b_prop,
                a_prop,
                before_resolver,
                after_resolver,
                location=prop_location,
                context=context,
                path=path,
                method=method,
                before_active=next_before_active,
                after_active=next_after_active,
                depth=depth + 1,
                max_depth=max_depth,
                changes=changes,
            )

    if isinstance(before.get("items"), dict) and isinstance(after.get("items"), dict):
        _compare_schemas(
            before["items"],
            after["items"],
            before_resolver,
            after_resolver,
            location=f"{location}[]",
            context=context,
            path=path,
            method=method,
            before_active=next_before_active,
            after_active=next_after_active,
            depth=depth + 1,
            max_depth=max_depth,
            changes=changes,
        )


def _compare_parameters(
    before_op: dict[str, Any],
    after_op: dict[str, Any],
    before_resolver: RefResolver,
    after_resolver: RefResolver,
    *,
    path: str,
    method: str,
    max_depth: int,
    changes: list[Change],
    path_param_rename_map: dict[str, str] | None = None,
) -> None:
    rename_map = path_param_rename_map or {}

    def _index_params(
        operation: dict[str, Any],
        *,
        apply_path_renames: bool = False,
    ) -> dict[tuple[str, str], dict[str, Any]]:
        indexed: dict[tuple[str, str], dict[str, Any]] = {}
        for param in operation.get("parameters") or []:
            if isinstance(param, dict):
                param_in = str(param.get("in", ""))
                param_name = str(param.get("name", ""))
                if apply_path_renames and param_in == "path":
                    param_name = rename_map.get(param_name, param_name)
                if param_in and param_name:
                    indexed[(param_in, param_name)] = param
        return indexed

    before_params = _index_params(before_op, apply_path_renames=True)
    after_params = _index_params(after_op)
    op_label = f"{method.upper()} {path}"

    for key in sorted(set(before_params) - set(after_params)):
        param_in, param_name = key
        changes.append(
            Change(
                change_type="parameter_removed",
                location=f"{op_label} -> parameter[{param_in}:{param_name}]",
                context="parameter",
                before=bool(before_params[key].get("required", param_in == "path")),
                after=None,
                path=path,
                method=method,
            )
        )

    for key in sorted(set(after_params) - set(before_params)):
        param_in, param_name = key
        changes.append(
            Change(
                change_type="parameter_added",
                location=f"{op_label} -> parameter[{param_in}:{param_name}]",
                context="parameter",
                before=None,
                after=bool(after_params[key].get("required", param_in == "path")),
                path=path,
                method=method,
            )
        )

    for key in sorted(set(before_params) & set(after_params)):
        param_in, param_name = key
        b_param = before_params[key]
        a_param = after_params[key]
        loc = f"{op_label} -> parameter[{param_in}:{param_name}]"
        b_req = bool(b_param.get("required", param_in == "path"))
        a_req = bool(a_param.get("required", param_in == "path"))
        if b_req != a_req:
            changes.append(
                Change(
                    change_type="parameter_required_changed",
                    location=loc,
                    context="parameter",
                    before=b_req,
                    after=a_req,
                    path=path,
                    method=method,
                )
            )
        b_schema = b_param.get("schema")
        a_schema = a_param.get("schema")
        if isinstance(b_schema, dict) and isinstance(a_schema, dict):
            _compare_schemas(
                b_schema,
                a_schema,
                before_resolver,
                after_resolver,
                location=loc,
                context="parameter",
                path=path,
                method=method,
                before_active=frozenset(),
                after_active=frozenset(),
                depth=0,
                max_depth=max_depth,
                changes=changes,
            )


def _compare_request_body(
    before_op: dict[str, Any],
    after_op: dict[str, Any],
    before_resolver: RefResolver,
    after_resolver: RefResolver,
    *,
    path: str,
    method: str,
    max_depth: int,
    changes: list[Change],
) -> None:
    before_body = before_op.get("requestBody")
    after_body = after_op.get("requestBody")
    if not isinstance(before_body, dict) and not isinstance(after_body, dict):
        return

    b_body = before_body if isinstance(before_body, dict) else {}
    a_body = after_body if isinstance(after_body, dict) else {}
    op_label = f"{method.upper()} {path}"

    b_req = bool(b_body.get("required", False))
    a_req = bool(a_body.get("required", False))
    if b_req != a_req:
        changes.append(
            Change(
                change_type="request_body_required_changed",
                location=f"{op_label} -> requestBody",
                context="request",
                before=b_req,
                after=a_req,
                path=path,
                method=method,
            )
        )

    b_content = b_body.get("content") if isinstance(b_body.get("content"), dict) else {}
    a_content = a_body.get("content") if isinstance(a_body.get("content"), dict) else {}

    for content_type in sorted(set(b_content) - set(a_content)):
        changes.append(
            Change(
                change_type="request_content_type_removed",
                location=f"{op_label} -> requestBody[{content_type}]",
                context="request",
                before=content_type,
                after=None,
                path=path,
                method=method,
            )
        )
    for content_type in sorted(set(a_content) - set(b_content)):
        changes.append(
            Change(
                change_type="request_content_type_added",
                location=f"{op_label} -> requestBody[{content_type}]",
                context="request",
                before=None,
                after=content_type,
                path=path,
                method=method,
            )
        )
    for content_type in sorted(set(b_content) & set(a_content)):
        b_schema = b_content[content_type].get("schema")
        a_schema = a_content[content_type].get("schema")
        if isinstance(b_schema, dict) and isinstance(a_schema, dict):
            _compare_schemas(
                b_schema,
                a_schema,
                before_resolver,
                after_resolver,
                location=f"{op_label} -> requestBody[{content_type}]",
                context="request",
                path=path,
                method=method,
                before_active=frozenset(),
                after_active=frozenset(),
                depth=0,
                max_depth=max_depth,
                changes=changes,
            )


def _compare_responses(
    before_op: dict[str, Any],
    after_op: dict[str, Any],
    before_resolver: RefResolver,
    after_resolver: RefResolver,
    *,
    path: str,
    method: str,
    max_depth: int,
    changes: list[Change],
) -> None:
    b_resps = (
        before_op.get("responses")
        if isinstance(before_op.get("responses"), dict)
        else {}
    )
    a_resps = (
        after_op.get("responses") if isinstance(after_op.get("responses"), dict) else {}
    )
    op_label = f"{method.upper()} {path}"

    for status in sorted(set(b_resps) - set(a_resps)):
        changes.append(
            Change(
                change_type="response_removed",
                location=f"{op_label} -> response[{status}]",
                context="response",
                before=status,
                after=None,
                path=path,
                method=method,
            )
        )
    for status in sorted(set(a_resps) - set(b_resps)):
        changes.append(
            Change(
                change_type="response_added",
                location=f"{op_label} -> response[{status}]",
                context="response",
                before=None,
                after=status,
                path=path,
                method=method,
            )
        )
    for status in sorted(set(b_resps) & set(a_resps)):
        b_resp = b_resps[status] if isinstance(b_resps[status], dict) else {}
        a_resp = a_resps[status] if isinstance(a_resps[status], dict) else {}
        b_content = (
            b_resp.get("content") if isinstance(b_resp.get("content"), dict) else {}
        )
        a_content = (
            a_resp.get("content") if isinstance(a_resp.get("content"), dict) else {}
        )
        for content_type in sorted(set(b_content) - set(a_content)):
            changes.append(
                Change(
                    change_type="response_content_type_removed",
                    location=f"{op_label} -> response[{status}][{content_type}]",
                    context="response",
                    before=content_type,
                    after=None,
                    path=path,
                    method=method,
                )
            )
        for content_type in sorted(set(a_content) - set(b_content)):
            changes.append(
                Change(
                    change_type="response_content_type_added",
                    location=f"{op_label} -> response[{status}][{content_type}]",
                    context="response",
                    before=None,
                    after=content_type,
                    path=path,
                    method=method,
                )
            )
        for content_type in sorted(set(b_content) & set(a_content)):
            b_schema = b_content[content_type].get("schema")
            a_schema = a_content[content_type].get("schema")
            if isinstance(b_schema, dict) and isinstance(a_schema, dict):
                _compare_schemas(
                    b_schema,
                    a_schema,
                    before_resolver,
                    after_resolver,
                    location=f"{op_label} -> response[{status}][{content_type}]",
                    context="response",
                    path=path,
                    method=method,
                    before_active=frozenset(),
                    after_active=frozenset(),
                    depth=0,
                    max_depth=max_depth,
                    changes=changes,
                )


def _index_paths_by_template(spec: dict[str, Any]) -> dict[str, str]:
    paths = spec.get("paths") if isinstance(spec.get("paths"), dict) else {}
    return {normalize_path_template(path): path for path in sorted(paths)}


def compare_specs(
    baseline: SpecDocument,
    current: SpecDocument,
    *,
    max_ref_depth: int = DEFAULT_MAX_REF_DEPTH,
) -> list[Change]:
    """Compare two validated OpenAPI specifications and return structural changes."""
    before_resolver = RefResolver(baseline.spec, max_depth=max_ref_depth)
    after_resolver = RefResolver(current.spec, max_depth=max_ref_depth)

    before_paths = (
        baseline.spec.get("paths")
        if isinstance(baseline.spec.get("paths"), dict)
        else {}
    )
    after_paths = (
        current.spec.get("paths") if isinstance(current.spec.get("paths"), dict) else {}
    )

    before_index = _index_paths_by_template(baseline.spec)
    after_index = _index_paths_by_template(current.spec)
    changes: list[Change] = []

    for template in sorted(set(before_index) - set(after_index)):
        raw_path = before_index[template]
        changes.append(
            Change(
                change_type="path_removed",
                location=raw_path,
                context="path",
                before=raw_path,
                after=None,
                path=raw_path,
            )
        )

    for template in sorted(set(after_index) - set(before_index)):
        raw_path = after_index[template]
        changes.append(
            Change(
                change_type="path_added",
                location=raw_path,
                context="path",
                before=None,
                after=raw_path,
                path=raw_path,
            )
        )

    for template in sorted(set(before_index) & set(after_index)):
        b_path = before_index[template]
        a_path = after_index[template]
        path_param_rename_map: dict[str, str] = {}
        if b_path != a_path:
            b_param_names = _extract_path_params(b_path)
            a_param_names = _extract_path_params(a_path)
            if len(b_param_names) == len(a_param_names):
                path_param_rename_map = dict(
                    zip(b_param_names, a_param_names, strict=True)
                )
            changes.append(
                Change(
                    change_type="path_param_renamed",
                    location=f"{b_path} -> {a_path}",
                    context="path",
                    before=list(b_param_names),
                    after=list(a_param_names),
                    path=a_path,
                )
            )

        b_item = before_paths[b_path] if isinstance(before_paths[b_path], dict) else {}
        a_item = after_paths[a_path] if isinstance(after_paths[a_path], dict) else {}

        for method in _HTTP_METHODS:
            b_has = method in b_item and isinstance(b_item[method], dict)
            a_has = method in a_item and isinstance(a_item[method], dict)
            op_label = f"{method.upper()} {a_path}"
            if b_has and not a_has:
                changes.append(
                    Change(
                        change_type="operation_removed",
                        location=f"{method.upper()} {b_path}",
                        context="operation",
                        before=method,
                        after=None,
                        path=b_path,
                        method=method,
                    )
                )
                continue
            if a_has and not b_has:
                changes.append(
                    Change(
                        change_type="operation_added",
                        location=op_label,
                        context="operation",
                        before=None,
                        after=method,
                        path=a_path,
                        method=method,
                    )
                )
                continue
            if not (b_has and a_has):
                continue

            b_op = b_item[method]
            a_op = a_item[method]

            if bool(b_op.get("deprecated", False)) != bool(
                a_op.get("deprecated", False)
            ):
                changes.append(
                    Change(
                        change_type="operation_deprecated_changed",
                        location=op_label,
                        context="operation",
                        before=bool(b_op.get("deprecated", False)),
                        after=bool(a_op.get("deprecated", False)),
                        path=a_path,
                        method=method,
                    )
                )

            if b_op.get("summary") != a_op.get("summary") or b_op.get(
                "description"
            ) != a_op.get("description"):
                changes.append(
                    Change(
                        change_type="operation_docs_changed",
                        location=op_label,
                        context="operation",
                        before={
                            "summary": b_op.get("summary"),
                            "description": b_op.get("description"),
                        },
                        after={
                            "summary": a_op.get("summary"),
                            "description": a_op.get("description"),
                        },
                        path=a_path,
                        method=method,
                    )
                )

            _compare_parameters(
                b_op,
                a_op,
                before_resolver,
                after_resolver,
                path=a_path,
                method=method,
                max_depth=max_ref_depth,
                changes=changes,
                path_param_rename_map=path_param_rename_map,
            )
            _compare_request_body(
                b_op,
                a_op,
                before_resolver,
                after_resolver,
                path=a_path,
                method=method,
                max_depth=max_ref_depth,
                changes=changes,
            )
            _compare_responses(
                b_op,
                a_op,
                before_resolver,
                after_resolver,
                path=a_path,
                method=method,
                max_depth=max_ref_depth,
                changes=changes,
            )

    return changes
