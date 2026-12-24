# SpecGuard

**FastAPI-first API contract regression and compatibility toolkit.**

SpecGuard helps Python and FastAPI developers catch potentially breaking API changes before they reach production—locally and in CI/CD, without requiring an LLM, API key, database, or hosted service.

## Quickstart

```bash
# Static OpenAPI JSON comparison (no FastAPI required)
pip install specguard

# With optional FastAPI app extraction
pip install "specguard[fastapi]"

# With optional YAML spec/baseline support
pip install "specguard[yaml]"
```

```bash
specguard init --app app.main:app
specguard snapshot --app app.main:app
specguard check --app app.main:app
```

For CI pipelines comparing against a target branch:

```bash
specguard check --spec openapi.json --baseline-ref origin/main --format markdown
```

## Documentation Guide

- **[CLI Reference](cli.md)** — Commands, options, `[tool.specguard]` config, `--fail-on` semantics, exit codes, and GitHub Action usage.
- **[Rules Catalog](rules.md)** — All 17 compatibility rules (`SG-OP-*`, `SG-PARAM-*`, `SG-SCHEMA-*`) with context-aware classifications and assumptions.
- **[Project Overview](PROJECT_OVERVIEW.md)** — Vision, problem statement, positioning, and principles.
- **[Architecture](ARCHITECTURE.md)** — Component design, Mermaid pipeline diagram, and trade-offs.
- **[Roadmap](ROADMAP.md)** — Development phases and milestones.
