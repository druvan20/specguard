"""Typer CLI entrypoint for SpecGuard."""

from __future__ import annotations

import os
import sys
import tomllib
from pathlib import Path
from typing import Annotated

import typer

from specguard import __version__
from specguard.analyzer import compare_specs
from specguard.classifier import build_check_result
from specguard.config import (
    DEFAULT_BASELINE_PATH,
    DEFAULT_FORMAT,
    load_config,
    parse_fail_on,
)
from specguard.extractor import extract_spec
from specguard.models import SpecGuardError
from specguard.reporter import render_json, render_markdown, render_terminal
from specguard.rules import evaluate_changes
from specguard.snapshot import load_snapshot, load_snapshot_from_git_ref, save_snapshot

EXIT_PASS = 0
EXIT_FAIL = 1
EXIT_ERROR = 2

app = typer.Typer(
    name="specguard",
    help="FastAPI-first API contract regression and compatibility toolkit.",
    no_args_is_help=True,
    add_completion=False,
)


def _use_color() -> bool:
    if os.environ.get("NO_COLOR"):
        return False
    return sys.stdout.isatty()


def _fail_error(message: str) -> None:
    typer.echo(f"Error: {message}", err=True)
    raise typer.Exit(code=EXIT_ERROR)


def _format_toml_section(
    *,
    app_target: str | None,
    baseline: Path,
    fail_on: str,
) -> str:
    parsed_fail_on = parse_fail_on(fail_on)
    fail_on_items = (
        ", ".join(f'"{item.value}"' for item in sorted(parsed_fail_on))
        if parsed_fail_on
        else '"none"'
    )
    baseline_posix = baseline.as_posix()
    lines = ["[tool.specguard]"]
    if app_target:
        lines.append(f'app = "{app_target}"')
    lines.append(f'baseline = "{baseline_posix}"')
    lines.append(f"fail_on = [{fail_on_items}]")
    return "\n".join(lines) + "\n"


def _version_callback(value: bool) -> None:
    if value:
        typer.echo(f"specguard {__version__}")
        raise typer.Exit(code=EXIT_PASS)


@app.callback()
def main(
    version: Annotated[
        bool,
        typer.Option(
            "--version",
            help="Show SpecGuard version and exit.",
            callback=_version_callback,
            is_eager=True,
        ),
    ] = False,
) -> None:
    """SpecGuard CLI root callback."""


@app.command()
def init(
    config: Annotated[
        Path,
        typer.Option("--config", help="Path to pyproject.toml."),
    ] = Path("pyproject.toml"),
    app_target: Annotated[
        str | None,
        typer.Option("--app", help="Optional FastAPI target (e.g., app.main:app)."),
    ] = None,
    baseline: Annotated[
        Path,
        typer.Option("--baseline", help="Baseline OpenAPI JSON path."),
    ] = DEFAULT_BASELINE_PATH,
    fail_on: Annotated[
        str,
        typer.Option(
            "--fail-on",
            help="Classifications that cause exit code 1 (or 'none').",
        ),
    ] = "breaking",
) -> None:
    """Initialize tool.specguard configuration in pyproject.toml."""
    try:
        section_text = _format_toml_section(
            app_target=app_target,
            baseline=baseline,
            fail_on=fail_on,
        )
    except SpecGuardError as exc:
        _fail_error(str(exc))

    if config.exists():
        if not config.is_file():
            _fail_error(f"Configuration path is not a file: {config}")
        try:
            raw_bytes = config.read_bytes()
            parsed = tomllib.loads(raw_bytes.decode("utf-8"))
        except (OSError, tomllib.TOMLDecodeError) as exc:
            _fail_error(f"Failed to read {config}: {exc}")

        tool_table = parsed.get("tool", {})
        if isinstance(tool_table, dict) and "specguard" in tool_table:
            _fail_error(
                f"[tool.specguard] already exists in {config}. "
                "Update the existing section directly to avoid corrupting TOML."
            )

        existing_text = raw_bytes.decode("utf-8")
        separator = "" if existing_text.endswith("\n\n") else "\n"
        if not existing_text.endswith("\n"):
            separator = "\n\n"
        updated = f"{existing_text}{separator}{section_text}"
    else:
        updated = section_text

    try:
        config.parent.mkdir(parents=True, exist_ok=True)
        with config.open("w", encoding="utf-8", newline="\n") as handle:
            handle.write(updated)
    except OSError as exc:
        _fail_error(f"Failed to write {config}: {exc}")

    typer.echo(f"Initialized [tool.specguard] in {config}.")


@app.command()
def snapshot(
    app_target: Annotated[
        str | None,
        typer.Option("--app", help="FastAPI application target (module:app)."),
    ] = None,
    spec: Annotated[
        Path | None,
        typer.Option("--spec", help="Path to a static OpenAPI JSON file."),
    ] = None,
    baseline: Annotated[
        Path | None,
        typer.Option("--baseline", help="Destination baseline OpenAPI JSON path."),
    ] = None,
    config: Annotated[
        Path | None,
        typer.Option("--config", help="Path to pyproject.toml."),
    ] = None,
    force: Annotated[
        bool,
        typer.Option("--force", help="Overwrite an existing baseline snapshot."),
    ] = False,
) -> None:
    """Extract the current OpenAPI spec and save a deterministic baseline."""
    try:
        cfg = load_config(
            config,
            overrides={
                "app": app_target,
                "spec": spec,
                "baseline": baseline,
            },
        )
        source_app = app_target if spec is None else None
        source_spec = spec if app_target is None else None
        if source_app is None and source_spec is None:
            source_app = cfg.app
            source_spec = cfg.spec

        document = extract_spec(app=source_app, spec=source_spec)
        saved_path = save_snapshot(document, cfg.baseline, force=force)
    except SpecGuardError as exc:
        _fail_error(str(exc))

    typer.echo(f"Saved baseline snapshot to {saved_path}.")


@app.command()
def check(
    app_target: Annotated[
        str | None,
        typer.Option("--app", help="FastAPI application target (module:app)."),
    ] = None,
    spec: Annotated[
        Path | None,
        typer.Option("--spec", help="Path to a static OpenAPI JSON file."),
    ] = None,
    baseline: Annotated[
        Path | None,
        typer.Option("--baseline", help="Baseline OpenAPI JSON path."),
    ] = None,
    baseline_ref: Annotated[
        str | None,
        typer.Option(
            "--baseline-ref",
            help="Read baseline OpenAPI JSON from a Git ref (e.g., origin/main).",
        ),
    ] = None,
    output_format: Annotated[
        str | None,
        typer.Option("--format", help="Output format: terminal, json, or markdown."),
    ] = None,
    fail_on: Annotated[
        str | None,
        typer.Option(
            "--fail-on",
            help="Comma-separated classifications to fail on (or 'none').",
        ),
    ] = None,
    output: Annotated[
        Path | None,
        typer.Option("--output", help="Write report output to a file path."),
    ] = None,
    config: Annotated[
        Path | None,
        typer.Option("--config", help="Path to pyproject.toml."),
    ] = None,
) -> None:
    """Compare current OpenAPI spec against the baseline snapshot."""
    try:
        cfg = load_config(
            config,
            overrides={
                "app": app_target,
                "spec": spec,
                "baseline": baseline,
                "format": output_format,
                "fail_on": fail_on,
            },
        )
        source_app = app_target if spec is None else None
        source_spec = spec if app_target is None else None
        if source_app is None and source_spec is None:
            source_app = cfg.app
            source_spec = cfg.spec

        if baseline_ref is not None:
            baseline_doc = load_snapshot_from_git_ref(baseline_ref, cfg.baseline)
        else:
            baseline_doc = load_snapshot(cfg.baseline)
        current_doc = extract_spec(app=source_app, spec=source_spec)
        changes = compare_specs(baseline_doc, current_doc)
        findings = evaluate_changes(changes)
        result = build_check_result(
            findings,
            baseline_source=baseline_doc.source,
            current_source=current_doc.source,
            fail_on=cfg.fail_on,
            ignore=cfg.ignore,
        )

        if cfg.format == "json":
            rendered = render_json(result)
        elif cfg.format == "markdown":
            rendered = render_markdown(result)
        elif cfg.format == DEFAULT_FORMAT:
            use_color = _use_color() and output is None
            rendered = render_terminal(result, use_color=use_color)
        else:
            _fail_error(f"Unsupported report format: {cfg.format}")
            return

        if output is not None:
            try:
                output.parent.mkdir(parents=True, exist_ok=True)
                with output.open("w", encoding="utf-8", newline="\n") as handle:
                    handle.write(rendered)
            except OSError as exc:
                _fail_error(f"Failed to write report to {output}: {exc}")
        else:
            typer.echo(rendered, nl=False)
    except SpecGuardError as exc:
        _fail_error(str(exc))

    raise typer.Exit(code=EXIT_PASS if result.summary.passed else EXIT_FAIL)
