"""Unit tests for OpenAPI specification extraction and validation."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

from specguard.extractor import (
    extract_from_app,
    extract_spec,
    load_spec_file,
    validate_openapi_spec,
)
from specguard.models import ExtractionError

FIXTURES_DIR = Path(__file__).resolve().parent.parent / "fixtures"


def test_load_spec_file_valid_31() -> None:
    fixture = FIXTURES_DIR / "minimal_openapi_31.json"
    doc = load_spec_file(fixture)
    assert doc.openapi_version == "3.1.0"
    assert doc.source == str(fixture)
    assert "/users" in doc.spec["paths"]


def test_validate_openapi_spec_accepts_30_and_webhooks_only() -> None:
    doc_30 = validate_openapi_spec({"openapi": "3.0.3", "paths": {}}, source="test-30")
    assert doc_30.openapi_version == "3.0.3"

    doc_hooks = validate_openapi_spec(
        {"openapi": "3.1.0", "webhooks": {"userCreated": {}}}, source="test-hooks"
    )
    assert doc_hooks.openapi_version == "3.1.0"


@pytest.mark.parametrize(
    ("payload", "match"),
    [
        ([], "expected a JSON object"),
        ({"paths": {}}, "missing or invalid 'openapi'"),
        ({"openapi": "2.0", "paths": {}}, "Unsupported OpenAPI version"),
        ({"openapi": "3.1.0"}, "at least 'paths' or 'webhooks'"),
        ({"openapi": "3.1.0", "paths": []}, "'paths' must be an object"),
        ({"openapi": "3.1.0", "webhooks": "bad"}, "'webhooks' must be an object"),
    ],
)
def test_validate_openapi_spec_rejects_invalid(payload: object, match: str) -> None:
    with pytest.raises(ExtractionError, match=match):
        validate_openapi_spec(payload, source="unit-test")


def test_load_spec_file_errors(tmp_path: Path) -> None:
    with pytest.raises(ExtractionError, match="not found"):
        load_spec_file(tmp_path / "missing.json")

    with pytest.raises(ExtractionError, match="not a file"):
        load_spec_file(tmp_path)

    bad_json = tmp_path / "bad.json"
    bad_json.write_text("{not-json", encoding="utf-8")
    with pytest.raises(ExtractionError, match="Invalid JSON"):
        load_spec_file(bad_json)


@pytest.mark.parametrize("target", ["no_colon", ":app", "module:", "  :  "])
def test_extract_from_app_invalid_target(target: str) -> None:
    with pytest.raises(ExtractionError, match="Invalid application target"):
        extract_from_app(target)


def test_extract_from_app_missing_fastapi_gives_hint(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(importlib.util, "find_spec", lambda name: None)
    with pytest.raises(ExtractionError, match=r"specguard-openapi\[fastapi\]"):
        extract_from_app("fake_module:app")


def test_extract_from_app_import_and_attribute_errors(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        importlib.util,
        "find_spec",
        lambda name: object() if name == "fastapi" else None,
    )
    monkeypatch.chdir(tmp_path)

    with pytest.raises(ExtractionError, match="Failed to import module"):
        extract_from_app("does_not_exist_specguard:app")

    broken_mod = tmp_path / "broken_mod_sg.py"
    broken_mod.write_text("raise RuntimeError('boom on import')\n", encoding="utf-8")
    with pytest.raises(ExtractionError, match="Error while importing module"):
        extract_from_app("broken_mod_sg:app")

    empty_mod = tmp_path / "empty_mod_sg.py"
    empty_mod.write_text("not_an_app = 123\n", encoding="utf-8")
    with pytest.raises(ExtractionError, match="Attribute 'app' not found"):
        extract_from_app("empty_mod_sg:app")

    with pytest.raises(ExtractionError, match="missing callable"):
        extract_from_app("empty_mod_sg:not_an_app")

    failing_mod = tmp_path / "failing_app_sg.py"
    failing_mod.write_text(
        "class FakeApp:\n"
        "    def openapi(self):\n"
        "        raise ValueError('schema failure')\n"
        "app = FakeApp()\n",
        encoding="utf-8",
    )
    with pytest.raises(ExtractionError, match="Failed to generate OpenAPI schema"):
        extract_from_app("failing_app_sg:app")


def test_extract_from_app_succeeds_with_openapi_callable(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        importlib.util,
        "find_spec",
        lambda name: object() if name == "fastapi" else None,
    )
    monkeypatch.chdir(tmp_path)

    fake_app = tmp_path / "valid_fake_app_sg.py"
    fake_app.write_text(
        "class FakeApp:\n"
        "    def openapi(self):\n"
        "        return {'openapi': '3.1.0', 'paths': {'/ping': {}}}\n"
        "app = FakeApp()\n",
        encoding="utf-8",
    )
    doc = extract_from_app("valid_fake_app_sg:app")
    assert doc.openapi_version == "3.1.0"
    assert doc.source == "app:valid_fake_app_sg:app"
    assert "/ping" in doc.spec["paths"]


def test_extract_spec_requires_exactly_one_source() -> None:
    with pytest.raises(ExtractionError, match="No OpenAPI source"):
        extract_spec()

    with pytest.raises(ExtractionError, match="not both"):
        extract_spec(app="a:b", spec="openapi.json")

    doc = extract_spec(spec=FIXTURES_DIR / "minimal_openapi_31.json")
    assert doc.openapi_version == "3.1.0"
    assert isinstance(doc.spec, dict)


def test_extract_from_app_supports_factories_and_preserves_callable_apps(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        importlib.util,
        "find_spec",
        lambda name: object() if name == "fastapi" else None,
    )
    monkeypatch.chdir(tmp_path)

    factory_mod = tmp_path / "factory_sg.py"
    factory_mod.write_text(
        """
class CallableApp:
    def __call__(self):
        raise AssertionError("ASGI app must not be invoked as a factory")

    def openapi(self):
        return {"openapi": "3.1.0", "paths": {"/callable": {}}}


app = CallableApp()


def create_app():
    return CallableApp()


def broken_factory():
    raise RuntimeError("factory boom")


def bad_return_factory():
    return object()
""".strip()
        + "\n",
        encoding="utf-8",
    )

    # ASGI-callable app instance is NOT called as a factory.
    app_doc = extract_from_app("factory_sg:app")
    assert "/callable" in app_doc.spec["paths"]

    # Explicit factory syntax on an already-constructed app fails clearly.
    with pytest.raises(ExtractionError, match="already exposes"):
        extract_from_app("factory_sg:app()")

    # Both module:create_app and module:create_app() work.
    for ref in ("factory_sg:create_app", "factory_sg:create_app()"):
        doc = extract_from_app(ref)
        assert "/callable" in doc.spec["paths"]

    with pytest.raises(ExtractionError, match="Failed to invoke application factory"):
        extract_from_app("factory_sg:broken_factory")

    with pytest.raises(ExtractionError, match="did not return a valid FastAPI"):
        extract_from_app("factory_sg:bad_return_factory")
