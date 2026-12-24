"""Deterministic baseline snapshot persistence for OpenAPI specifications."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

from specguard.config import DEFAULT_BASELINE_PATH
from specguard.extractor import (
    check_spec_byte_size,
    is_yaml_path,
    parse_spec_text,
    validate_openapi_spec,
)
from specguard.models import ExtractionError, SnapshotError, SpecDocument


def serialize_spec(spec: dict[str, Any]) -> str:
    """Serialize an OpenAPI dictionary into deterministic UTF-8 JSON."""
    return json.dumps(spec, sort_keys=True, indent=2, ensure_ascii=False) + "\n"


def serialize_yaml(spec: dict[str, Any]) -> str:
    """Serialize an OpenAPI dictionary into deterministic UTF-8 YAML."""
    try:
        import yaml
    except ImportError as exc:
        raise SnapshotError(
            "PyYAML is not installed. Install the optional extra with: "
            'pip install "specguard-openapi[yaml]" — or save baselines as .json files.'
        ) from exc

    try:
        rendered = yaml.safe_dump(
            spec,
            sort_keys=True,
            allow_unicode=True,
            default_flow_style=False,
        )
    except (TypeError, ValueError, yaml.YAMLError) as exc:
        raise SnapshotError(
            f"Failed to serialize OpenAPI baseline to YAML: {exc}"
        ) from exc
    return rendered if rendered.endswith("\n") else f"{rendered}\n"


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
        serialized = (
            serialize_yaml(document.spec)
            if is_yaml_path(target)
            else serialize_spec(document.spec)
        )
    except SnapshotError:
        raise
    except (TypeError, ValueError) as exc:
        raise SnapshotError(f"Failed to serialize OpenAPI baseline: {exc}") from exc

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
        check_spec_byte_size(target.stat().st_size, source=str(target))
        raw_text = target.read_text(encoding="utf-8")
    except ExtractionError as exc:
        raise SnapshotError(str(exc)) from exc
    except OSError as exc:
        raise SnapshotError(
            f"Failed to read baseline snapshot {target}: {exc}"
        ) from exc

    try:
        data = parse_spec_text(raw_text, path=target, source=str(target))
        return validate_openapi_spec(data, source=str(target))
    except ExtractionError as exc:
        raise SnapshotError(f"Invalid baseline snapshot: {exc}") from exc


def load_snapshot_from_git_ref(
    ref: str,
    path: str | Path = DEFAULT_BASELINE_PATH,
) -> SpecDocument:
    """Load and validate a baseline OpenAPI snapshot directly from a Git ref."""
    cleaned_ref = ref.strip() if isinstance(ref, str) else ""
    if not cleaned_ref or cleaned_ref.startswith("-"):
        raise SnapshotError(
            f"Invalid Git ref {ref!r}: expected a non-empty branch, tag, or commit ref."
        )

    posix_path = Path(path).as_posix()
    spec_selector = f"{cleaned_ref}:{posix_path}"
    source = f"git:{spec_selector}"

    try:
        completed = subprocess.run(
            ["git", "show", spec_selector],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
    except OSError as exc:
        raise SnapshotError(
            f"Failed to invoke Git to read baseline {source}: {exc}"
        ) from exc

    if completed.returncode != 0:
        detail = completed.stderr.strip() or f"exit code {completed.returncode}"
        raise SnapshotError(
            f"Failed to load baseline snapshot from Git ref {spec_selector!r}: {detail}"
        )

    try:
        data = parse_spec_text(completed.stdout, path=Path(posix_path), source=source)
        return validate_openapi_spec(data, source=source)
    except ExtractionError as exc:
        raise SnapshotError(f"Invalid baseline snapshot: {exc}") from exc
