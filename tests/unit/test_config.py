"""Unit tests for SpecGuard configuration loading."""

from __future__ import annotations

from pathlib import Path

import pytest

from specguard.config import (
    DEFAULT_BASELINE_PATH,
    DEFAULT_FAIL_ON,
    DEFAULT_FORMAT,
    load_config,
    parse_fail_on,
)
from specguard.models import Compatibility, ConfigError


def test_load_config_defaults_when_pyproject_missing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    cfg = load_config()
    assert cfg.app is None
    assert cfg.spec is None
    assert cfg.baseline == DEFAULT_BASELINE_PATH
    assert cfg.fail_on == DEFAULT_FAIL_ON
    assert cfg.format == DEFAULT_FORMAT


def test_load_config_explicit_missing_file_raises(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="not found"):
        load_config(tmp_path / "missing.toml")


def test_load_config_reads_tool_specguard(tmp_path: Path) -> None:
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text(
        """
[tool.specguard]
app = "demo.main:app"
baseline = "contracts/api.json"
fail_on = ["breaking", "unknown"]
format = "json"
""".strip()
        + "\n",
        encoding="utf-8",
    )

    cfg = load_config(pyproject)
    assert cfg.app == "demo.main:app"
    assert cfg.spec is None
    assert cfg.baseline == Path("contracts/api.json")
    assert cfg.fail_on == frozenset({Compatibility.BREAKING, Compatibility.UNKNOWN})
    assert cfg.format == "json"


def test_load_config_override_precedence(tmp_path: Path) -> None:
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text(
        """
[tool.specguard]
app = "demo.main:app"
baseline = "contracts/api.json"
fail_on = ["breaking"]
format = "terminal"
""".strip()
        + "\n",
        encoding="utf-8",
    )

    cfg = load_config(
        pyproject,
        overrides={
            "app": None,
            "baseline": "override.json",
            "fail_on": "none",
            "format": "json",
        },
    )
    assert cfg.app == "demo.main:app"
    assert cfg.baseline == Path("override.json")
    assert cfg.fail_on == frozenset()
    assert cfg.format == "json"


def test_load_config_invalid_toml_raises(tmp_path: Path) -> None:
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text("[tool.specguard\nbroken = true\n", encoding="utf-8")

    with pytest.raises(ConfigError, match="Failed to parse TOML"):
        load_config(pyproject)


def test_load_config_non_table_section_raises(tmp_path: Path) -> None:
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text('[tool]\nspecguard = "not-a-table"\n', encoding="utf-8")

    with pytest.raises(ConfigError, match="expected a table"):
        load_config(pyproject)


def test_load_config_unknown_key_raises(tmp_path: Path) -> None:
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text("[tool.specguard]\nunknown_key = 123\n", encoding="utf-8")

    with pytest.raises(ConfigError, match="Unknown key"):
        load_config(pyproject)


def test_load_config_invalid_format_raises(tmp_path: Path) -> None:
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text('[tool.specguard]\nformat = "xml"\n', encoding="utf-8")

    with pytest.raises(ConfigError, match="Unknown 'format'"):
        load_config(pyproject)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("breaking", frozenset({Compatibility.BREAKING})),
        (
            "breaking, unknown",
            frozenset({Compatibility.BREAKING, Compatibility.UNKNOWN}),
        ),
        (
            ["informational", "compatible"],
            frozenset({Compatibility.INFORMATIONAL, Compatibility.COMPATIBLE}),
        ),
        ("none", frozenset()),
        (["none"], frozenset()),
    ],
)
def test_parse_fail_on_valid(
    raw: str | list[str], expected: frozenset[Compatibility]
) -> None:
    assert parse_fail_on(raw) == expected


@pytest.mark.parametrize(
    "raw",
    [
        "",
        [],
        "severe",
        "breaking,none",
        [123],
    ],
)
def test_parse_fail_on_invalid(raw: object) -> None:
    with pytest.raises(ConfigError):
        parse_fail_on(raw)  # type: ignore[arg-type]
