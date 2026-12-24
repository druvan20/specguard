"""Deterministic baseline snapshot persistence for OpenAPI specifications."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from specguard.config import DEFAULT_BASELINE_PATH
from specguard.extractor import validate_openapi_spec
from specguard.models import ExtractionError, SnapshotError, SpecDocument


def serialize_spec(spec: dict[str, Any]) -> str:
    """Serialize an OpenAPI dictionary into deterministic UTF-8 JSON."""
    return json.dumps(spec, sort_keys=True, indent=2, ensure_ascii=False) + "\n"


def save_snapshot(
    document: SpecDocument,
    path: str | Path = DEFAULT_BASELINE_PATH,
    *,
    force: bool = False,
) -> Path:
    """Write a validated OpenAPI baseline snapshot deterministically.

    Refuses to silently overwrite an existing baseline unless ``force=True``.
    """
    target = Path(path)
    if target.exists():
        if target.is_dir():
            raise SnapshotError(f"Baseline path is a directory: {target}")
        if not force:
            raise SnapshotError(
                f"Baseline already exists at {target}. Refusing to overwrite; "
                "pass force=True (or --force) to update it."
            )

    try:
        serialized = serialize_spec(document.spec)
    except (TypeError, ValueError) as exc:
        raise SnapshotError(
            f"Failed to serialize OpenAPI baseline to JSON: {exc}"
        ) from exc

    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("w", encoding="utf-8", newline="\n") as handle:
            handle.write(serialized)
    except OSError as exc:
        raise SnapshotError(
            f"Failed to write baseline snapshot {target}: {exc}"
        ) from exc

    return target


def load_snapshot(path: str | Path = DEFAULT_BASELINE_PATH) -> SpecDocument:
    """Load and validate an existing OpenAPI baseline snapshot."""
    target = Path(path)
    if not target.exists():
        raise SnapshotError(f"Baseline snapshot not found: {target}")
    if not target.is_file():
        raise SnapshotError(f"Baseline snapshot path is not a file: {target}")

    try:
        raw_text = target.read_text(encoding="utf-8")
    except OSError as exc:
        raise SnapshotError(
            f"Failed to read baseline snapshot {target}: {exc}"
        ) from exc

    try:
        data = json.loads(raw_text)
    except json.JSONDecodeError as exc:
        raise SnapshotError(
            f"Invalid JSON in baseline snapshot {target}: {exc}"
        ) from exc

    try:
        return validate_openapi_spec(data, source=str(target))
    except ExtractionError as exc:
        raise SnapshotError(f"Invalid baseline snapshot: {exc}") from exc
