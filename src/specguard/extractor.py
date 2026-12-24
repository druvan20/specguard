"""OpenAPI specification extraction from static JSON files or optional FastAPI apps."""

from __future__ import annotations

import contextlib
import importlib
import importlib.util
import json
import re
import sys
from pathlib import Path
from typing import Any

from specguard.models import ExtractionError, SpecDocument

DEFAULT_MAX_SPEC_BYTES = 10 * 1024 * 1024  # 10 MiB
DEFAULT_MAX_JSON_DEPTH = 128


def check_json_depth(
    data: Any,
    *,
    max_depth: int = DEFAULT_MAX_JSON_DEPTH,
    source: str,
) -> None:
    """Iteratively verify JSON/YAML nesting depth to prevent stack exhaustion."""
    stack: list[tuple[Any, int]] = [(data, 1)]
    while stack:
        node, depth = stack.pop()
        if depth > max_depth:
            raise ExtractionError(
                f"OpenAPI specification from {source} exceeds maximum nesting "
                f"depth ({max_depth})."
            )
        if isinstance(node, dict):
            for value in node.values():
                if isinstance(value, (dict, list)):
                    stack.append((value, depth + 1))
        elif isinstance(node, list):
            for item in node:
                if isinstance(item, (dict, list)):
                    stack.append((item, depth + 1))


def check_spec_byte_size(
    size_bytes: int,
    *,
    max_bytes: int = DEFAULT_MAX_SPEC_BYTES,
    source: str,
) -> None:
    """Reject oversized specification inputs before full parsing."""
    if size_bytes > max_bytes:
        raise ExtractionError(
            f"OpenAPI specification {source} ({size_bytes} bytes) exceeds "
            f"maximum allowed size ({max_bytes} bytes)."
        )


def validate_openapi_spec(data: Any, *, source: str) -> SpecDocument:
    """Validate basic OpenAPI 3.x document structure and return a ``SpecDocument``."""
    if not isinstance(data, dict):
        raise ExtractionError(
            f"Invalid OpenAPI specification from {source}: expected a JSON object."
        )

    version = data.get("openapi")
    if not isinstance(version, str) or not version.strip():
        raise ExtractionError(
            f"Invalid OpenAPI specification from {source}: missing or invalid "
            "'openapi' version field."
        )

    version = version.strip()
    if not version.startswith("3."):
        raise ExtractionError(
            f"Unsupported OpenAPI version {version!r} from {source}: "
            "SpecGuard supports OpenAPI 3.x (primary target: 3.1, best-effort: 3.0)."
        )

    has_paths = "paths" in data
    has_webhooks = "webhooks" in data
    if not (has_paths or has_webhooks):
        raise ExtractionError(
            f"Invalid OpenAPI specification from {source}: expected at least "
            "'paths' or 'webhooks'."
        )

    if has_paths and not isinstance(data["paths"], dict):
        raise ExtractionError(
            f"Invalid OpenAPI specification from {source}: 'paths' must be an object."
        )

    if has_webhooks and not isinstance(data["webhooks"], dict):
        raise ExtractionError(
            f"Invalid OpenAPI specification from {source}: "
            "'webhooks' must be an object."
        )

    check_json_depth(data, source=source)

    return SpecDocument(spec=data, openapi_version=version, source=source)


def is_yaml_path(path: Path) -> bool:
    """Return True if a file path has a YAML extension."""
    return path.suffix.lower() in {".yaml", ".yml"}


def _build_yaml12_safe_loader(yaml_module: Any) -> type[Any]:
    """Build a SafeLoader subclass using YAML 1.2 boolean resolution rules.

    OpenAPI uses YAML 1.2 where unquoted ``on``/``off``/``yes``/``no`` remain
    strings rather than being coerced to booleans under PyYAML's YAML 1.1 default.
    """
    bool_tag = "tag:yaml.org,2002:bool"
    bool_pattern = re.compile(r"^(?:true|True|TRUE|false|False|FALSE)$")

    class _Yaml12SafeLoader(yaml_module.SafeLoader):
        pass

    _Yaml12SafeLoader.yaml_implicit_resolvers = {
        key: [(tag, regex) for tag, regex in resolvers if tag != bool_tag]
        for key, resolvers in yaml_module.SafeLoader.yaml_implicit_resolvers.items()
    }
    _Yaml12SafeLoader.add_implicit_resolver(bool_tag, bool_pattern, list("tTfF"))
    return _Yaml12SafeLoader


def parse_spec_text(raw_text: str, *, path: Path, source: str) -> Any:
    """Parse JSON or YAML (lazy optional ``specguard[yaml]``) spec text safely."""
    if is_yaml_path(path):
        try:
            import yaml
        except ImportError as exc:
            raise ExtractionError(
                "PyYAML is not installed. Install the optional extra with: "
                'pip install "specguard-openapi[yaml]" — '
                "or use JSON specification files."
            ) from exc
        try:
            loader = _build_yaml12_safe_loader(yaml)
            return yaml.load(raw_text, Loader=loader)  # noqa: S506
        except yaml.YAMLError as exc:
            raise ExtractionError(
                f"Invalid YAML in OpenAPI specification file {source}: {exc}"
            ) from exc

    try:
        return json.loads(raw_text)
    except json.JSONDecodeError as exc:
        raise ExtractionError(
            f"Invalid JSON in OpenAPI specification file {source}: {exc}"
        ) from exc


def load_spec_file(path: str | Path) -> SpecDocument:
    """Load and validate a pre-generated OpenAPI JSON/YAML file."""
    spec_path = Path(path)
    if not spec_path.exists():
        raise ExtractionError(f"OpenAPI specification file not found: {spec_path}")
    if not spec_path.is_file():
        raise ExtractionError(f"OpenAPI specification path is not a file: {spec_path}")

    try:
        check_spec_byte_size(spec_path.stat().st_size, source=str(spec_path))
        raw_text = spec_path.read_text(encoding="utf-8")
    except ExtractionError:
        raise
    except OSError as exc:
        raise ExtractionError(
            f"Failed to read OpenAPI specification file {spec_path}: {exc}"
        ) from exc

    data = parse_spec_text(raw_text, path=spec_path, source=str(spec_path))
    return validate_openapi_spec(data, source=str(spec_path))


def _parse_app_target(target: str) -> tuple[str, str, bool]:
    if not isinstance(target, str) or ":" not in target:
        raise ExtractionError(
            f"Invalid application target {target!r}: expected 'module:attribute' "
            "(for example, 'app.main:app' or 'app.main:create_app')."
        )

    module_name, attr_name = target.split(":", maxsplit=1)
    module_name = module_name.strip()
    attr_name = attr_name.strip()
    explicit_factory = False
    if attr_name.endswith("()"):
        explicit_factory = True
        attr_name = attr_name[:-2].strip()
    if not module_name or not attr_name:
        raise ExtractionError(
            f"Invalid application target {target!r}: both module and attribute "
            "names must be non-empty (for example, 'app.main:app')."
        )

    return module_name, attr_name, explicit_factory


def extract_from_app(target: str) -> SpecDocument:
    """Extract an OpenAPI specification from a local FastAPI app reference.

    Warning: importing ``module:app`` executes module-level Python code. Use
    ``load_spec_file`` (static ``--spec`` mode) in untrusted environments.
    """
    module_name, attr_name, explicit_factory = _parse_app_target(target)

    if importlib.util.find_spec("fastapi") is None:
        raise ExtractionError(
            "FastAPI is not installed. Install the optional extra with: "
            'pip install "specguard-openapi[fastapi]" — or compare static OpenAPI JSON '
            "files without FastAPI."
        )

    cwd = str(Path.cwd())
    added_cwd = False
    if cwd not in sys.path:
        sys.path.insert(0, cwd)
        added_cwd = True

    try:
        try:
            module = importlib.import_module(module_name)
        except ModuleNotFoundError as exc:
            raise ExtractionError(
                f"Failed to import module {module_name!r} for target {target!r}: {exc}"
            ) from exc
        except Exception as exc:
            raise ExtractionError(
                f"Error while importing module {module_name!r} for target {target!r}: "
                f"{exc}"
            ) from exc
    finally:
        if added_cwd:
            with contextlib.suppress(ValueError):
                sys.path.remove(cwd)

    if not hasattr(module, attr_name):
        raise ExtractionError(
            f"Attribute {attr_name!r} not found in module {module_name!r} "
            f"for target {target!r}."
        )

    raw_obj = getattr(module, attr_name)
    openapi_method = getattr(raw_obj, "openapi", None)
    if callable(openapi_method):
        if explicit_factory:
            raise ExtractionError(
                f"Target {target!r} already exposes '.openapi()' and is not an "
                "application factory."
            )
        app_obj = raw_obj
    elif callable(raw_obj):
        try:
            app_obj = raw_obj()
        except Exception as exc:
            raise ExtractionError(
                f"Failed to invoke application factory {target!r}: {exc}"
            ) from exc
        openapi_method = getattr(app_obj, "openapi", None)
        if not callable(openapi_method):
            raise ExtractionError(
                f"Application factory {target!r} did not return a valid FastAPI "
                "application (missing callable '.openapi()' method)."
            )
    else:
        raise ExtractionError(
            f"Object {target!r} is not a valid FastAPI application or factory "
            "(missing callable '.openapi()' method)."
        )

    try:
        schema = openapi_method()
    except Exception as exc:
        raise ExtractionError(
            f"Failed to generate OpenAPI schema from {target!r}: {exc}"
        ) from exc

    return validate_openapi_spec(schema, source=f"app:{target}")


def extract_spec(
    *,
    app: str | None = None,
    spec: str | Path | None = None,
) -> SpecDocument:
    """Extract an OpenAPI specification from either ``app`` or ``spec``."""
    if app is not None and spec is not None:
        raise ExtractionError(
            "Specify either an application target or a static spec file, not both."
        )
    if app is None and spec is None:
        raise ExtractionError(
            "No OpenAPI source specified. Provide either an application target "
            "('module:app') or a static JSON specification file."
        )
    if spec is not None:
        return load_spec_file(spec)
    assert app is not None
    return extract_from_app(app)
