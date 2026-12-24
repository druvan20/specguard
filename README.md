# SpecGuard

> **FastAPI-first API contract regression and compatibility toolkit.**

SpecGuard helps Python and FastAPI developers catch potentially breaking API changes before they reach production—locally and in CI/CD, without requiring an LLM, API key, database, or hosted service.

## Project Status

**Phase 0 — Blueprint & Architecture (Pre-Implementation)**

This repository currently contains project planning and architecture documentation only. No application code, CLI commands, or installable packages have been implemented yet.

## Planned Capabilities

- **Extract** OpenAPI specifications from local FastAPI applications (optional extra) or load pre-generated JSON spec files standalone.
- **Snapshot** baseline API contracts as deterministic JSON files (default: `.specguard/openapi.json`; YAML post-MVP).
- **Compare** current specs against baselines across paths, HTTP methods, parameters, request bodies, responses, and schemas.
- **Classify** changes as `breaking`, `compatible`, `informational`, or `unknown` with developer-friendly explanations.
- **Report** results via terminal output, structured JSON, and (post-MVP) Markdown for pull requests.
- **Integrate** with CI/CD pipelines using predictable exit codes and GitHub Actions.

## Documentation

| Document | Description |
| :--- | :--- |
| [Project Overview](docs/PROJECT_OVERVIEW.md) | Vision, problem statement, positioning, target users, and design principles. |
| [Requirements](docs/REQUIREMENTS.md) | Functional and non-functional requirements, refined CLI design, and CI exit codes. |
| [Architecture](docs/ARCHITECTURE.md) | Component design, Mermaid diagrams, build-vs-integrate analysis, risks, and trade-offs. |
| [Project Structure](docs/PROJECT_STRUCTURE.md) | Proposed repository layout distinguishing MVP from post-MVP files. |
| [Roadmap](docs/ROADMAP.md) | Phased development plan with deliverables, testing requirements, and exit criteria. |

## License

Planned license: **MIT** (license file to be added in Phase 1).
