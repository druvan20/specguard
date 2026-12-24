"""Integration tests for extracting OpenAPI specs from a real FastAPI app."""

from __future__ import annotations

from pathlib import Path

import pytest

fastapi = pytest.importorskip("fastapi")

from specguard.extractor import extract_from_app  # noqa: E402
from specguard.snapshot import load_snapshot, save_snapshot  # noqa: E402


def test_extract_and_snapshot_real_fastapi_app(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    app_file = tmp_path / "demo_fastapi_sg.py"
    app_file.write_text(
        """
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="Demo FastAPI", version="0.1.0")


class Item(BaseModel):
    id: int
    name: str


@app.get("/items/{item_id}", response_model=Item)
def get_item(item_id: int) -> Item:
    return Item(id=item_id, name="widget")
""".strip()
        + "\n",
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)

    doc = extract_from_app("demo_fastapi_sg:app")
    assert doc.openapi_version.startswith("3.")
    assert "/items/{item_id}" in doc.spec["paths"]

    baseline = tmp_path / ".specguard" / "openapi.json"
    save_snapshot(doc, baseline)
    reloaded = load_snapshot(baseline)
    assert reloaded.spec == doc.spec


def test_extract_from_real_fastapi_factory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    factory_file = tmp_path / "demo_factory_sg.py"
    factory_file.write_text(
        """
from fastapi import FastAPI


def create_app() -> FastAPI:
    app = FastAPI(title="Factory API", version="0.1.0")

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app
""".strip()
        + "\n",
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)

    doc = extract_from_app("demo_factory_sg:create_app")
    assert doc.openapi_version.startswith("3.")
    assert "/health" in doc.spec["paths"]
