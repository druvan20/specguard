"""Integration tests for the SpecGuard Typer CLI."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest
from typer.testing import CliRunner

from specguard import __version__
from specguard.cli import app

runner = CliRunner()


def _write_json(path: Path, data: dict) -> Path:
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return path


def test_cli_version() -> None:
    result = runner.invoke(app, ["--version"])
    assert result.exit_code == 0
    assert __version__ in result.output


def test_cli_init_creates_config_and_refuses_duplicate(tmp_path: Path) -> None:
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text('[project]\nname = "demo"\n', encoding="utf-8")

    first = runner.invoke(
        app,
        ["init", "--config", str(pyproject), "--app", "demo.main:app"],
    )
    assert first.exit_code == 0
    content = pyproject.read_text(encoding="utf-8")
    assert "[tool.specguard]" in content
    assert 'app = "demo.main:app"' in content

    second = runner.invoke(app, ["init", "--config", str(pyproject)])
    assert second.exit_code == 2
    assert "already exists" in second.output


def test_cli_snapshot_and_check_workflow_static_json(tmp_path: Path) -> None:
    v1_path = _write_json(
        tmp_path / "v1.json",
        {
            "openapi": "3.1.0",
            "paths": {
                "/users/{id}": {
                    "get": {
                        "responses": {
                            "200": {
                                "content": {
                                    "application/json": {
                                        "schema": {
                                            "type": "object",
                                            "properties": {
                                                "id": {"type": "integer"},
                                                "email": {"type": "string"},
                                            },
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            },
        },
    )
    v2_breaking_path = _write_json(
        tmp_path / "v2_breaking.json",
        {
            "openapi": "3.1.0",
            "paths": {
                "/users/{id}": {
                    "get": {
                        "responses": {
                            "200": {
                                "content": {
                                    "application/json": {
                                        "schema": {
                                            "type": "object",
                                            "properties": {
                                                "id": {"type": "integer"},
                                            },
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            },
        },
    )
    v2_unknown_path = _write_json(
        tmp_path / "v2_unknown.json",
        {
            "openapi": "3.1.0",
            "paths": {
                "/users/{user_id}": {
                    "get": {
                        "responses": {
                            "200": {
                                "content": {
                                    "application/json": {
                                        "schema": {
                                            "type": "object",
                                            "properties": {
                                                "id": {"type": "integer"},
                                                "email": {"type": "string"},
                                            },
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            },
        },
    )
    baseline = tmp_path / ".specguard" / "openapi.json"
    cfg = tmp_path / "pyproject.toml"
    cfg.write_text("", encoding="utf-8")

    # 1. Capture baseline
    snap = runner.invoke(
        app,
        [
            "snapshot",
            "--spec",
            str(v1_path),
            "--baseline",
            str(baseline),
            "--config",
            str(cfg),
        ],
    )
    assert snap.exit_code == 0
    assert baseline.exists()

    # 2. Check identical -> exit 0
    ok = runner.invoke(
        app,
        [
            "check",
            "--spec",
            str(v1_path),
            "--baseline",
            str(baseline),
            "--config",
            str(cfg),
        ],
    )
    assert ok.exit_code == 0
    assert "PASSED" in ok.output

    # 3. Check breaking -> exit 1 (terminal & JSON output file)
    report_file = tmp_path / "report.json"
    broken = runner.invoke(
        app,
        [
            "check",
            "--spec",
            str(v2_breaking_path),
            "--baseline",
            str(baseline),
            "--format",
            "json",
            "--output",
            str(report_file),
            "--config",
            str(cfg),
        ],
    )
    assert broken.exit_code == 1
    payload = json.loads(report_file.read_text(encoding="utf-8"))
    assert payload["summary"]["passed"] is False
    assert payload["summary"]["counts"]["breaking"] == 1

    # 4. Check --fail-on none on breaking -> exit 0
    ignored = runner.invoke(
        app,
        [
            "check",
            "--spec",
            str(v2_breaking_path),
            "--baseline",
            str(baseline),
            "--fail-on",
            "none",
            "--config",
            str(cfg),
        ],
    )
    assert ignored.exit_code == 0

    # 5. Check unknown (path param renamed): default passes, --fail-on unknown fails
    unknown_pass = runner.invoke(
        app,
        [
            "check",
            "--spec",
            str(v2_unknown_path),
            "--baseline",
            str(baseline),
            "--config",
            str(cfg),
        ],
    )
    assert unknown_pass.exit_code == 0

    unknown_fail = runner.invoke(
        app,
        [
            "check",
            "--spec",
            str(v2_unknown_path),
            "--baseline",
            str(baseline),
            "--fail-on",
            "unknown",
            "--config",
            str(cfg),
        ],
    )
    assert unknown_fail.exit_code == 1
    assert "SG-OP-003" in unknown_fail.output


def test_cli_missing_baseline_exits_2(tmp_path: Path) -> None:
    spec_file = _write_json(tmp_path / "spec.json", {"openapi": "3.1.0", "paths": {}})
    result = runner.invoke(
        app,
        [
            "check",
            "--spec",
            str(spec_file),
            "--baseline",
            str(tmp_path / "missing.json"),
        ],
    )
    assert result.exit_code == 2
    assert "Error:" in result.output


def test_cli_check_markdown_output(tmp_path: Path) -> None:
    baseline_path = _write_json(
        tmp_path / "baseline.json",
        {
            "openapi": "3.1.0",
            "paths": {"/old": {"get": {}}},
        },
    )
    current_path = _write_json(
        tmp_path / "current.json",
        {
            "openapi": "3.1.0",
            "paths": {"/new": {"get": {}}},
        },
    )
    report_path = tmp_path / "report.md"
    result = runner.invoke(
        app,
        [
            "check",
            "--spec",
            str(current_path),
            "--baseline",
            str(baseline_path),
            "--format",
            "markdown",
            "--output",
            str(report_path),
        ],
    )
    assert result.exit_code == 1
    content = report_path.read_text(encoding="utf-8")
    assert "## SpecGuard Contract Check — FAILED" in content
    assert "SG-OP-001" in content
    assert "SG-OP-002" in content


def test_cli_check_with_baseline_ref(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    baseline_path = tmp_path / ".specguard" / "openapi.json"
    baseline_path.parent.mkdir(parents=True)
    _write_json(
        baseline_path,
        {"openapi": "3.1.0", "paths": {"/v1": {"get": {}}}},
    )
    subprocess.run(["git", "init", "-b", "main"], check=True, capture_output=True)
    subprocess.run(
        ["git", "config", "user.name", "SpecGuard Test"],
        check=True,
        capture_output=True,
    )
    subprocess.run(
        ["git", "config", "user.email", "test@example.com"],
        check=True,
        capture_output=True,
    )
    subprocess.run(
        ["git", "add", ".specguard/openapi.json"], check=True, capture_output=True
    )
    subprocess.run(["git", "commit", "-m", "baseline"], check=True, capture_output=True)

    current_path = _write_json(
        tmp_path / "current.json",
        {"openapi": "3.1.0", "paths": {"/v2": {"get": {}}}},
    )
    result = runner.invoke(
        app,
        [
            "check",
            "--spec",
            str(current_path),
            "--baseline",
            ".specguard/openapi.json",
            "--baseline-ref",
            "HEAD",
        ],
    )
    assert result.exit_code == 1
    assert "git:HEAD:.specguard/openapi.json" in result.output
    assert "SG-OP-001" in result.output
