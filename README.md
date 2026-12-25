# SpecGuard

> **FastAPI-first API contract regression and compatibility toolkit.**

SpecGuard helps Python and FastAPI developers catch potentially breaking API changes before they reach production—locally and in CI/CD, without requiring an LLM, API key, database, or hosted service.

## Project Status

**v0.2.1 — Live on PyPI**

Core extraction, baseline snapshots (JSON/YAML and `--baseline-ref`), bounded OpenAPI normalization, context-aware compatibility rules (including unions and validation constraints), `[tool.specguard] ignore`, reporting, reusable GitHub Action, and the `specguard` CLI are implemented, tested, and published on PyPI (`specguard-openapi`).

## Installation

Static OpenAPI JSON comparison works **without** FastAPI installed:

```bash
pip install specguard-openapi
```

To extract OpenAPI specs directly from a local FastAPI app (`--app module:app`), install the optional extra:

```bash
pip install "specguard-openapi[fastapi]"
```

## Quickstart

```bash
# 1. Initialize [tool.specguard] in pyproject.toml
specguard init --app app.main:app

# 2. Save a deterministic baseline (.specguard/openapi.json)
specguard snapshot --app app.main:app

# 3. After modifying your API, check compatibility
specguard check --app app.main:app
```

For static JSON specs (no FastAPI import required):

```bash
specguard snapshot --spec openapi_v1.json
specguard check --spec openapi_v2.json --format json --fail-on breaking,unknown
```

## Exit Codes

- `0` — Passed (no findings matched `--fail-on`).
- `1` — One or more findings matched `--fail-on` (default: `breaking`).
- `2` — Operational, configuration, snapshot, or extraction error.

## Key Features

- **Optional FastAPI dependency:** Static `--spec` comparison works standalone.
- **Deterministic baselines:** Sorted UTF-8 LF JSON snapshots (default: `.specguard/openapi.json`).
- **Safe, bounded `$ref` handling:** Lazy traversal with memoization, cycle detection, and depth limit.
- **OpenAPI 3.1 primary, 3.0 best-effort:** Canonicalizes Pydantic v2 `anyOf` null unions and `nullable: true`.
- **Context-aware classifications:** `breaking`, `compatible`, `informational`, and `unknown` with explicit assumptions.
- **Accessible reports:** `NO_COLOR`-friendly terminal output and versioned JSON (`schema_version = "1.0"`).

## Documentation

| Document | Description |
| :--- | :--- |
| [CLI Reference](https://druvan20.github.io/specguard/cli/) | Commands, flags, configuration, `--fail-on` semantics, and JSON schema. |
| [Rules Catalog](https://druvan20.github.io/specguard/rules/) | All compatibility rules (`SG-OP-*`, `SG-PARAM-*`, `SG-SCHEMA-*`). |
| [FastAPI Demo](https://github.com/druvan20/specguard/blob/main/examples/fastapi-demo/README.md) | End-to-end v1 → v2 contract regression walkthrough. |
| [Project Overview](https://druvan20.github.io/specguard/PROJECT_OVERVIEW/) | Vision, problem statement, positioning, and design principles. |
| [Requirements](https://druvan20.github.io/specguard/REQUIREMENTS/) | Functional and non-functional requirements. |
| [Architecture](https://druvan20.github.io/specguard/ARCHITECTURE/) | Component design, Mermaid diagram, and finalized trade-offs. |
| [Roadmap](https://druvan20.github.io/specguard/ROADMAP/) | Phased development plan. |
| [Contributing](https://github.com/druvan20/specguard/blob/main/CONTRIBUTING.md) | Local dev setup, checks, and adding compatibility rules. |
| [Security](https://github.com/druvan20/specguard/blob/main/SECURITY.md) | Vulnerability reporting and safe usage guidelines. |
| [Changelog](https://github.com/druvan20/specguard/blob/main/CHANGELOG.md) | Release history. |

## License

[MIT](https://github.com/druvan20/specguard/blob/main/LICENSE)
