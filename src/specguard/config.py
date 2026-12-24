"""Configuration loading from `[tool.specguard]` in `pyproject.toml`."""

from __future__ import annotations

import tomllib
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from specguard.models import Compatibility, ConfigError

DEFAULT_BASELINE_PATH = Path(".specguard/openapi.json")
DEFAULT_FAIL_ON: frozenset[Compatibility] = frozenset({Compatibility.BREAKING})
DEFAULT_FORMAT = "terminal"
VALID_FORMATS: frozenset[str] = frozenset({"terminal", "json", "markdown"})
_ALLOWED_CONFIG_KEYS: frozenset[str] = frozenset(
    {"app", "spec", "baseline", "fail_on", "format", "ignore"}
)


@dataclass(frozen=True)
class SpecGuardConfig:
    """Resolved MVP configuration for SpecGuard."""

    app: str | None = None
    spec: Path | None = None
    baseline: Path = DEFAULT_BASELINE_PATH
    fail_on: frozenset[Compatibility] = DEFAULT_FAIL_ON
    format: str = DEFAULT_FORMAT
    ignore: frozenset[str] = frozenset()


def parse_fail_on(
    raw: str | Sequence[str] | frozenset[Compatibility] | set[Compatibility],
) -> frozenset[Compatibility]:
    """Parse explicit failure-threshold classifications.

    Classifications are treated as independent labels rather than a hierarchy.
    Passing ``"none"`` (or ``["none"]``) disables compatibility-based failures.
    """
    if isinstance(raw, (frozenset, set)):
        if all(isinstance(item, Compatibility) for item in raw):
            return frozenset(raw)
        raise ConfigError(
            "Invalid 'fail_on' value: expected Compatibility values or strings."
        )

    if isinstance(raw, str):
        tokens = [token.strip().lower() for token in raw.split(",") if token.strip()]
    elif isinstance(raw, Sequence):
        tokens = []
        for item in raw:
            if not isinstance(item, str):
                raise ConfigError(
                    f"Invalid 'fail_on' entry {item!r}: expected a string."
                )
            token = item.strip().lower()
            if token:
                tokens.append(token)
    else:
        raise ConfigError(
            f"Invalid 'fail_on' value {raw!r}: expected a string or list of strings."
        )

    if not tokens:
        raise ConfigError(
            "Invalid 'fail_on' value: specify one or more classifications or 'none'."
        )

    if "none" in tokens:
        if len(tokens) > 1:
            raise ConfigError(
                "Invalid 'fail_on' value: 'none' cannot be combined with other "
                "classifications."
            )
        return frozenset()

    valid_values = {member.value: member for member in Compatibility}
    parsed: set[Compatibility] = set()
    for token in tokens:
        if token not in valid_values:
            allowed = ", ".join([*sorted(valid_values), "none"])
            raise ConfigError(
                f"Unknown 'fail_on' classification {token!r}. "
                f"Allowed values: {allowed}."
            )
        parsed.add(valid_values[token])

    return frozenset(parsed)


def _parse_optional_str(value: Any, *, key: str) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str) or not value.strip():
        raise ConfigError(f"Invalid '{key}' value: expected a non-empty string.")
    return value.strip()


def _parse_path(value: Any, *, key: str) -> Path:
    if isinstance(value, Path):
        return value
    if isinstance(value, str) and value.strip():
        return Path(value.strip())
    raise ConfigError(f"Invalid '{key}' value: expected a non-empty path string.")


def _parse_ignore(
    raw: str | Sequence[str] | frozenset[str] | set[str],
) -> frozenset[str]:
    if isinstance(raw, (frozenset, set)):
        if all(isinstance(item, str) and item.strip() for item in raw):
            return frozenset(item.strip().upper() for item in raw)
        raise ConfigError("Invalid 'ignore' value: expected non-empty rule ID strings.")
    if isinstance(raw, str):
        tokens = [token.strip().upper() for token in raw.split(",") if token.strip()]
    elif isinstance(raw, Sequence):
        tokens = []
        for item in raw:
            if not isinstance(item, str) or not item.strip():
                raise ConfigError(
                    f"Invalid 'ignore' entry {item!r}: expected a non-empty string."
                )
            tokens.append(item.strip().upper())
    else:
        raise ConfigError(
            f"Invalid 'ignore' value {raw!r}: expected a string or list of strings."
        )
    return frozenset(tokens)


def _parse_format(value: Any) -> str:
    if not isinstance(value, str):
        raise ConfigError(f"Invalid 'format' value {value!r}: expected a string.")
    normalized = value.strip().lower()
    if normalized not in VALID_FORMATS:
        allowed = ", ".join(sorted(VALID_FORMATS))
        raise ConfigError(
            f"Unknown 'format' value {normalized!r}. Allowed values: {allowed}."
        )
    return normalized


def _read_pyproject_section(pyproject_path: Path | None) -> dict[str, Any]:
    explicit = pyproject_path is not None
    target = pyproject_path if pyproject_path is not None else Path("pyproject.toml")

    if not target.exists():
        if explicit:
            raise ConfigError(f"Configuration file not found: {target}")
        return {}

    if not target.is_file():
        raise ConfigError(f"Configuration path is not a file: {target}")

    try:
        with target.open("rb") as handle:
            parsed = tomllib.load(handle)
    except tomllib.TOMLDecodeError as exc:
        raise ConfigError(f"Failed to parse TOML in {target}: {exc}") from exc
    except OSError as exc:
        raise ConfigError(f"Failed to read configuration file {target}: {exc}") from exc

    tool_section = parsed.get("tool", {})
    if not isinstance(tool_section, dict):
        raise ConfigError(f"Invalid [tool] table in {target}: expected a table.")

    section = tool_section.get("specguard", {})
    if not isinstance(section, dict):
        raise ConfigError(
            f"Invalid [tool.specguard] table in {target}: expected a table."
        )

    return section


def load_config(
    pyproject_path: Path | None = None,
    *,
    overrides: Mapping[str, Any] | None = None,
) -> SpecGuardConfig:
    """Load config with precedence: overrides > pyproject.toml > defaults."""
    file_values = _read_pyproject_section(pyproject_path)
    unknown_file_keys = sorted(set(file_values) - _ALLOWED_CONFIG_KEYS)
    if unknown_file_keys:
        joined = ", ".join(unknown_file_keys)
        raise ConfigError(f"Unknown key(s) in [tool.specguard]: {joined}")

    merged: dict[str, Any] = dict(file_values)
    if overrides:
        unknown_override_keys = sorted(set(overrides) - _ALLOWED_CONFIG_KEYS)
        if unknown_override_keys:
            joined = ", ".join(unknown_override_keys)
            raise ConfigError(f"Unknown configuration override key(s): {joined}")
        for key, value in overrides.items():
            if value is not None:
                merged[key] = value

    app = _parse_optional_str(merged["app"], key="app") if "app" in merged else None
    spec = _parse_path(merged["spec"], key="spec") if "spec" in merged else None
    baseline = (
        _parse_path(merged["baseline"], key="baseline")
        if "baseline" in merged
        else DEFAULT_BASELINE_PATH
    )
    fail_on = (
        parse_fail_on(merged["fail_on"]) if "fail_on" in merged else DEFAULT_FAIL_ON
    )
    output_format = (
        _parse_format(merged["format"]) if "format" in merged else DEFAULT_FORMAT
    )
    ignore = _parse_ignore(merged["ignore"]) if "ignore" in merged else frozenset()

    return SpecGuardConfig(
        app=app,
        spec=spec,
        baseline=baseline,
        fail_on=fail_on,
        format=output_format,
        ignore=ignore,
    )
