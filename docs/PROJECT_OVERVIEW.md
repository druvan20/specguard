# SpecGuard — Project Overview

> **Status:** Phase 0 — Blueprint & Architecture. No application code or package installation exists yet.

## 1. Vision

**SpecGuard** is an open-source, FastAPI-first API contract regression and compatibility toolkit for Python developers.

Its goal is to make detecting unintended breaking API changes a simple, fast, local-first step in everyday FastAPI development and CI/CD workflows—without requiring an LLM, API key, database, or hosted service.

## 2. The Problem

When developers refactor FastAPI endpoints, Pydantic request/response models, query parameters, or status codes, subtle contract changes can slip into production and break consumers:

- Renaming or removing a response field.
- Turning an optional request field into a required field.
- Narrowing a field type or removing an enum value.
- Changing a URL path, HTTP method, or parameter location.
- Accidentally changing Pydantic v2 nullability (`Optional[str]`) or default values in a way that alters the generated OpenAPI schema.

Generic OpenAPI diff tools exist, but many FastAPI teams either don't adopt them because they require extra runtimes (Go/Node.js binaries or Docker images), or find the raw diff output noisy and disconnected from how FastAPI and Pydantic actually model APIs.

## 3. Proposed Solution

SpecGuard will provide a focused, Python-native workflow:

1. **Extract** the OpenAPI specification from a local FastAPI application (or accept a pre-generated spec file).
2. **Baseline** the extracted contract to disk (JSON or YAML) as a deterministic snapshot.
3. **Compare** the current contract against the saved baseline.
4. **Analyze & Classify** differences as `breaking`, `compatible`, `informational`, or `unknown` using explainable compatibility rules.
5. **Report** findings in developer-friendly terminal output, structured JSON, and (in later phases) Markdown reports for pull requests.
6. **Integrate** with CI/CD pipelines (starting with GitHub Actions) using predictable exit codes.

## 4. Positioning & What SpecGuard Is (and Is Not)

### What SpecGuard IS
- **FastAPI-first:** Designed around `app.openapi()`, Pydantic v2 models, OpenAPI 3.1/3.0 quirks, and standard Python project layouts (`pyproject.toml`).
- **Local-first & deterministic:** Zero external services, no LLM required, repeatable results for identical inputs.
- **Developer-friendly:** Clear explanations that tell you *what* changed, *where*, *why* it may break consumers, and *what* to check next.
- **Incrementally extensible:** A focused rules engine that can grow cleanly over time.

### What SpecGuard Is NOT (at least in MVP)
- **Not a replacement for mature generic engines like `oasdiff`.** SpecGuard will not attempt to reimplement 800+ generic OpenAPI RFC diff checks from scratch. It prioritizes the highest-value FastAPI/Pydantic contract regressions and leaves room for an optional `oasdiff` adapter post-MVP.
- **Not a runtime traffic validator or contract testing server.** It performs static contract comparison against OpenAPI specs, not live HTTP fuzzing or consumer-driven pact brokering.
- **Not an OpenAPI spec linter/style checker.** Style checks (naming conventions, missing descriptions) are better handled by tools like Spectral or Redocly, though informational rules may be considered later.
- **Not an AI assistant.** Optional AI-powered explanations are strictly out of scope for the core product and would only ever be an opt-in future extension.

## 5. Target Users

| User Group | Primary Need |
| :--- | :--- |
| **FastAPI developers** | Catch accidental breaking changes locally before pushing a branch. |
| **Python backend developers** | Keep API contracts reviewable in pull requests using familiar Python tooling (`pip`/`uv`, `pyproject.toml`, `pytest`). |
| **Small development teams** | Automate baseline checks in CI without standing up dedicated API governance platforms. |
| **Open-source maintainers** | Enforce semantic versioning discipline on self-hosted or library-backed APIs. |
| **External-API maintainers** | Communicate consumer-impacting changes clearly via structured changelogs and reports. |

## 6. Core Design Principles

1. **Zero magic, explicit failures:** Errors during app import, config loading, or spec parsing must fail clearly and separately from API compatibility failures.
2. **Honest classification:** When compatibility genuinely depends on client behavior (e.g., adding a new value to a *response* enum or adding an optional field when `additionalProperties: false` might apply), classify it transparently (`unknown` or context-annotated) instead of pretending certainty.
3. **Minimal dependency footprint:** Keep core runtime dependencies lean so `pip install specguard` stays fast and reliable.
4. **Pure Python MVP, pluggable future:** Avoid shipping platform-specific external binaries in the MVP; isolate comparison behind a clean internal interface.
5. **Small-project pragmatism:** Favor readable modules, straightforward data models, and high-signal tests over premature plugin frameworks or abstractions.

## 7. Open-Source Standards

SpecGuard is intended for genuine community adoption:

- **License:** MIT License.
- **Versioning:** Semantic Versioning (SemVer).
- **Quality:** Automated tests, Ruff linting/formatting, and GitHub Actions CI.
- **Community:** Clear `CONTRIBUTING.md`, issue/PR templates, security reporting guidance (`SECURITY.md`), and curated `good first issue` tasks once the MVP foundation is in place.
- **Documentation:** MkDocs documentation site hosted from `docs/` when ready for public release.

## 8. Key Documentation Index

- [REQUIREMENTS.md](./REQUIREMENTS.md) — Functional, non-functional, CLI, and exit-code requirements.
- [ARCHITECTURE.md](./ARCHITECTURE.md) — Technology evaluation, modular architecture, data flow, risks, and trade-offs.
- [PROJECT_STRUCTURE.md](./PROJECT_STRUCTURE.md) — Repository layout, MVP vs. post-MVP files.
- [ROADMAP.md](./ROADMAP.md) — Phased development plan from setup through MVP and beyond.
