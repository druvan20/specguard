"""Unit tests for bounded OpenAPI normalization and structural comparison."""

from __future__ import annotations

import pytest

from specguard.analyzer import (
    RefResolver,
    compare_specs,
    normalize_nullable_schema,
    normalize_path_template,
)
from specguard.models import NormalizationError, SpecDocument


def _doc(spec: dict, version: str = "3.1.0", source: str = "test") -> SpecDocument:
    return SpecDocument(spec=spec, openapi_version=version, source=source)


def test_identical_specs_produce_zero_changes() -> None:
    spec = {
        "openapi": "3.1.0",
        "paths": {
            "/users/{id}": {
                "get": {
                    "parameters": [
                        {
                            "name": "id",
                            "in": "path",
                            "required": True,
                            "schema": {"type": "integer"},
                        }
                    ],
                    "responses": {
                        "200": {
                            "content": {
                                "application/json": {
                                    "schema": {"$ref": "#/components/schemas/User"}
                                }
                            }
                        }
                    },
                }
            }
        },
        "components": {
            "schemas": {
                "User": {
                    "type": "object",
                    "required": ["id"],
                    "properties": {
                        "id": {"type": "integer"},
                        "nickname": {"anyOf": [{"type": "string"}, {"type": "null"}]},
                    },
                }
            }
        },
    }
    assert compare_specs(_doc(spec), _doc(spec)) == []


def test_nullable_30_and_31_canonicalize_equivalently() -> None:
    s30 = {"type": "string", "nullable": True, "description": "Optional name"}
    s31_union = {
        "anyOf": [{"type": "null"}, {"type": "string"}],
        "description": "Optional name",
    }
    s31_array = {"type": ["string", "null"], "description": "Optional name"}

    assert normalize_nullable_schema(s30) == normalize_nullable_schema(s31_union)
    assert normalize_nullable_schema(s30) == normalize_nullable_schema(s31_array)


def test_normalize_path_template_and_param_rename_detection() -> None:
    assert normalize_path_template("/users/{id}/posts/{post_id}") == (
        "/users/{}/posts/{}"
    )

    before = _doc({"openapi": "3.1.0", "paths": {"/users/{id}": {"get": {}}}})
    after = _doc({"openapi": "3.1.0", "paths": {"/users/{user_id}": {"get": {}}}})
    changes = compare_specs(before, after)

    assert len(changes) == 1
    assert changes[0].change_type == "path_param_renamed"
    assert changes[0].before == ["id"]
    assert changes[0].after == ["user_id"]


def test_path_param_rename_pairs_operation_parameter_without_false_add_remove() -> None:
    before = _doc(
        {
            "openapi": "3.1.0",
            "paths": {
                "/orders/{order_id}": {
                    "get": {
                        "parameters": [
                            {
                                "name": "order_id",
                                "in": "path",
                                "required": True,
                                "schema": {"type": "integer"},
                            }
                        ]
                    }
                }
            },
        }
    )
    after = _doc(
        {
            "openapi": "3.1.0",
            "paths": {
                "/orders/{id}": {
                    "get": {
                        "parameters": [
                            {
                                "name": "id",
                                "in": "path",
                                "required": True,
                                "schema": {"type": "integer"},
                            }
                        ]
                    }
                }
            },
        }
    )
    changes = compare_specs(before, after)
    assert [c.change_type for c in changes] == ["path_param_renamed"]

    # Type change on the renamed path param is still caught cleanly!
    after_type_change = _doc(
        {
            "openapi": "3.1.0",
            "paths": {
                "/orders/{id}": {
                    "get": {
                        "parameters": [
                            {
                                "name": "id",
                                "in": "path",
                                "required": True,
                                "schema": {"type": "string"},
                            }
                        ]
                    }
                }
            },
        }
    )
    changes_typed = compare_specs(before, after_type_change)
    assert [c.change_type for c in changes_typed] == [
        "path_param_renamed",
        "schema_type_changed",
    ]


def test_path_and_operation_add_remove() -> None:
    before = _doc(
        {
            "openapi": "3.1.0",
            "paths": {
                "/old": {"get": {}},
                "/shared": {"get": {}, "delete": {}},
            },
        }
    )
    after = _doc(
        {
            "openapi": "3.1.0",
            "paths": {
                "/new": {"post": {}},
                "/shared": {"get": {}, "put": {}},
            },
        }
    )
    change_types = {c.change_type for c in compare_specs(before, after)}
    assert change_types == {
        "path_removed",
        "path_added",
        "operation_removed",
        "operation_added",
    }


def test_request_and_response_schema_changes() -> None:
    before = _doc(
        {
            "openapi": "3.1.0",
            "paths": {
                "/items": {
                    "post": {
                        "requestBody": {
                            "required": True,
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "required": ["name"],
                                        "properties": {
                                            "name": {"type": "string"},
                                            "tag": {"type": "string"},
                                        },
                                    }
                                }
                            },
                        },
                        "responses": {
                            "200": {
                                "content": {
                                    "application/json": {
                                        "schema": {
                                            "type": "object",
                                            "properties": {
                                                "id": {"type": "integer"},
                                                "status": {
                                                    "type": "string",
                                                    "enum": ["open", "closed"],
                                                },
                                            },
                                        }
                                    }
                                }
                            }
                        },
                    }
                }
            },
        }
    )
    after = _doc(
        {
            "openapi": "3.1.0",
            "paths": {
                "/items": {
                    "post": {
                        "requestBody": {
                            "required": True,
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "required": ["name", "tag"],
                                        "additionalProperties": False,
                                        "properties": {
                                            "name": {"type": "string"},
                                            "tag": {"type": "string"},
                                            "note": {"type": "string"},
                                        },
                                    }
                                }
                            },
                        },
                        "responses": {
                            "200": {
                                "content": {
                                    "application/json": {
                                        "schema": {
                                            "type": "object",
                                            "properties": {
                                                "status": {
                                                    "type": "string",
                                                    "enum": ["open", "archived"],
                                                }
                                            },
                                        }
                                    }
                                }
                            }
                        },
                    }
                }
            },
        }
    )
    changes = compare_specs(before, after)
    summary = {(c.change_type, c.context) for c in changes}
    assert ("property_required_changed", "request") in summary
    assert ("property_added", "request") in summary
    assert ("additional_properties_changed", "request") in summary
    assert ("property_removed", "response") in summary
    assert ("enum_value_removed", "response") in summary
    assert ("enum_value_added", "response") in summary


def test_self_referential_cyclic_models_are_safe() -> None:
    spec = {
        "openapi": "3.1.0",
        "paths": {
            "/nodes": {
                "get": {
                    "responses": {
                        "200": {
                            "content": {
                                "application/json": {
                                    "schema": {"$ref": "#/components/schemas/Node"}
                                }
                            }
                        }
                    }
                }
            }
        },
        "components": {
            "schemas": {
                "Node": {
                    "type": "object",
                    "properties": {
                        "value": {"type": "string"},
                        "next": {"$ref": "#/components/schemas/Node"},
                    },
                }
            }
        },
    }
    assert compare_specs(_doc(spec), _doc(spec)) == []


def test_ref_resolver_depth_limit_and_broken_ref() -> None:
    broken = {"openapi": "3.1.0", "paths": {}}
    resolver = RefResolver(broken)
    with pytest.raises(NormalizationError, match="Broken internal reference"):
        resolver.lookup("#/components/schemas/Missing")

    deep = {
        "openapi": "3.1.0",
        "paths": {
            "/deep": {
                "get": {
                    "responses": {
                        "200": {
                            "content": {
                                "application/json": {
                                    "schema": {"$ref": "#/components/schemas/A"}
                                }
                            }
                        }
                    }
                }
            }
        },
        "components": {
            "schemas": {
                "A": {"$ref": "#/components/schemas/B"},
                "B": {"$ref": "#/components/schemas/C"},
                "C": {"type": "string"},
            }
        },
    }
    after = {
        **deep,
        "components": {
            "schemas": {
                **deep["components"]["schemas"],
                "C": {"type": "integer"},
            }
        },
    }
    changes = compare_specs(_doc(deep), _doc(after), max_ref_depth=2)
    assert any(c.change_type == "schema_depth_limit_exceeded" for c in changes)
