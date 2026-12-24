# SpecGuard — Master Project Document

**Document Version:** 1.0  
**Project:** SpecGuard  
**Project Type:** Open-source Python Developer Tool  
**Current Release Target:** v0.1.0  
**License:** MIT  
**Primary Technology:** Python + FastAPI  
**Repository Branch:** main  
**Document Purpose:** Permanent project context, requirements, architecture, roadmap and development handoff.

---

# PART 1 — PROJECT IDENTITY

## 1.1 Project Overview

SpecGuard is a FastAPI-first API contract regression and compatibility toolkit.

It helps Python and FastAPI developers identify potentially breaking API changes before they reach production.

SpecGuard compares an existing OpenAPI specification (baseline) against a newly generated specification (current version), identifies contract changes, classifies their compatibility impact and produces actionable reports.

It is designed to work locally and in CI/CD pipelines without requiring:

- An LLM or AI API.
- An external hosted service.
- A database.
- A paid subscription.
- External binary runtimes.
- A complicated infrastructure setup.

**Core proposition:**

Catch unintended API contract regressions before deployment using a lightweight, deterministic, Python-native tool.

## 1.2 Project Vision

Build a reliable, developer-friendly, open-source tool that becomes useful in real FastAPI development workflows.

The project should prioritize:

1. Accuracy over the number of detected rules.
2. Simplicity over unnecessary abstraction.
3. Clear explanations over raw structural diffs.
4. Deterministic results over AI-generated guesses.
5. Community adoption over artificial feature counts.
6. Maintainability and extensibility over rapid code generation.

## 1.3 Project Positioning

SpecGuard is:

- FastAPI-first.
- Python-native.
- Local-first.
- Deterministic.
- Open-source.
- CI/CD-friendly.
- Designed around OpenAPI 3.1 and Pydantic v2.

SpecGuard is not:

- A runtime API monitoring platform.
- A replacement for API testing frameworks.
- An API documentation generator.
- A general-purpose OpenAPI linter.
- An AI-powered code review platform.
- An attempt to reproduce every feature of mature tools such as oasdiff.

---

# PART 2 — BRD: BUSINESS REQUIREMENTS DOCUMENT

## 2.1 Business Problem

API developers frequently modify endpoints, request models, response models and parameters during routine development.

Some modifications unintentionally break existing API consumers.

Examples:

- Removing a response field.
- Renaming an endpoint.
- Changing a parameter type.
- Making an optional request field mandatory.
- Removing an HTTP method.
- Changing response schema compatibility.
- Removing an enum value.

These changes may not be obvious during ordinary code reviews.

Existing OpenAPI comparison tools provide useful capabilities, but developers may face additional runtime requirements, complex setup or output that requires interpretation.

SpecGuard aims to make this process straightforward for Python and FastAPI developers.

## 2.2 Business Objectives

| ID | Objective | Expected outcome |
|---|---|---|
| BO-01 | Reduce accidental API regressions | Detect potentially breaking changes |
| BO-02 | Improve developer productivity | Simple local comparison workflow |
| BO-03 | Support CI/CD automation | Predictable exit codes |
| BO-04 | Improve API change visibility | Readable compatibility reports |
| BO-05 | Encourage open-source collaboration | Accessible architecture and contribution process |
| BO-06 | Minimize adoption friction | Simple Python installation |

## 2.3 Target Audience

**Primary users**

- FastAPI developers.
- Python backend developers.
- Backend engineering teams.
- Developers maintaining public APIs.

**Secondary users**

- Open-source maintainers.
- API platform engineers.
- Small engineering teams.
- Developers maintaining Python microservices.

## 2.4 Business Value

SpecGuard should provide value through:

- Earlier identification of API compatibility problems.
- Reduced manual OpenAPI inspection.
- Improved confidence during refactoring.
- Consistent API contract checks in pull requests.
- Easier communication of API changes.

## 2.5 Stakeholders

| Stakeholder | Responsibility |
|---|---|
| Project owner | Product direction and maintenance |
| Contributors | Features, bug fixes and tests |
| FastAPI developers | Primary users |
| Python community | Feedback and adoption |
| CI/CD maintainers | Integration and automation |

## 2.6 Success Metrics

The project should measure genuine usefulness rather than vanity metrics.

Initial success indicators:

- Successful installation on supported platforms.
- Reliable comparison of representative FastAPI applications.
- Accurate detection of implemented compatibility rules.
- Low false-positive rates on curated fixtures.
- Successful CI integration.
- Reproducible reports.
- External users testing the project.
- Useful community issues and contributions.

GitHub stars and downloads can be monitored, but they are not substitutes for actual adoption.

## 2.7 Business Constraints

- Open-source MIT licensing.
- No paid infrastructure required.
- Minimal runtime dependencies.
- No mandatory external services.
- Cross-platform compatibility.
- Sustainable maintenance scope.
- No artificial claims of complete OpenAPI compatibility.

---

# PART 3 — PRD: PRODUCT REQUIREMENTS DOCUMENT

## 3.1 Product Goal

Provide a simple workflow:

1. Initialize SpecGuard.
2. Extract the current API contract.
3. Save a baseline.
4. Modify the FastAPI application.
5. Compare the new contract with the baseline.
6. Review compatibility findings.
7. Fail CI when configured compatibility conditions are met.

## 3.2 Core User Journey

```text
Developer
    |
    v
Install SpecGuard
    |
    v
Initialize Configuration
    |
    v
Capture OpenAPI Baseline
    |
    v
Modify FastAPI Application
    |
    v
Run SpecGuard Check
    |
    v
Extract Current OpenAPI
    |
    v
Normalize and Compare
    |
    v
Apply Compatibility Rules
    |
    v
Classify Findings
    |
    v
Generate Report
    |
    v
Return CI Exit Code
```

## 3.3 Functional Requirements

### FR-01: OpenAPI Extraction

MVP:

- Extract OpenAPI from local FastAPI applications using `module:app`.
- Read pre-generated OpenAPI JSON files.
- Validate basic OpenAPI structure.
- Handle module import and extraction errors clearly.
- Provide static specification mode for environments where application imports are undesirable.

Post-MVP:

- Application factory support.
- YAML input.
- Git revision extraction.
- Optional subprocess isolation and timeout.

### FR-02: Baseline Management

MVP:

- Save deterministic JSON baselines.
- Load and validate existing baselines.
- Default baseline location: `.specguard/openapi.json`.
- Prevent accidental overwriting.
- Require explicit force/update behavior.

Post-MVP:

- YAML baselines.
- Git reference comparisons.
- Additional baseline metadata.

### FR-03: Contract Comparison

Compare:

- API paths.
- HTTP methods.
- Parameters.
- Request bodies.
- Responses.
- Content types.
- Object properties.
- Nested schemas.
- Shared component schemas.

Normalize:

- Internal `$ref` references.
- OpenAPI 3.1 nullable unions.
- OpenAPI 3.0 nullable representations.

Protect against:

- Circular references.
- Excessive recursion.
- Invalid references.
- Unbounded schema expansion.

### FR-04: Compatibility Classification

Every finding must belong to one category:

| Classification | Meaning |
|---|---|
| breaking | Likely to break existing consumers |
| compatible | Backward-compatible under documented assumptions |
| informational | Documentation or non-behavioral change |
| unknown | Context-dependent compatibility |

Every finding must contain:

- Stable rule ID.
- Classification.
- Affected API path.
- HTTP method where applicable.
- OpenAPI location.
- Previous value.
- Current value.
- Explanation.

Failure threshold:

- Default: `breaking`.
- Optional: `unknown`.
- Support explicit classification selection.
- `none` means no compatibility finding causes failure.

These are independent classifications, not an invented severity hierarchy.

### FR-05: FastAPI and Pydantic Awareness

MVP:

- Support OpenAPI 3.1 as the primary target.
- Provide best-effort OpenAPI 3.0 support.
- Handle Pydantic v2 schema output.
- Distinguish request and response contexts.
- Recognize required and optional properties.
- Handle nested models and `$ref` references.
- Handle enum additions and removals carefully.

### FR-06: Reporting

MVP:

**Terminal report**

- Group findings by classification.
- Display rule IDs.
- Show affected paths and locations.
- Provide concise explanations.
- Work without terminal color.

**JSON report**

- Stable machine-readable structure.
- Explicit schema version.
- Deterministic ordering.
- Suitable for CI automation.

Post-MVP:

- Markdown reports.
- GitHub PR comments.
- Advanced filtering.

### FR-07: CLI

MVP commands:

```bash
specguard init
specguard snapshot
specguard check
```

Expected usage:

```bash
specguard init

specguard snapshot --app app.main:app

specguard check --app app.main:app

specguard check --spec openapi.json --format json

specguard check --fail-on breaking,unknown
```

Post-MVP:

```bash
specguard info
specguard report
```

### FR-08: CI/CD

Exit codes:

| Exit code | Meaning |
|---|---|
| 0 | Check passed |
| 1 | Configured compatibility threshold exceeded |
| 2 | Operational, extraction or configuration error |

MVP must work non-interactively.

Post-MVP:

- Reusable GitHub Action.
- PR comments.
- Git branch comparison.

## 3.4 Non-Functional Requirements

| Area | Requirement |
|---|---|
| Performance | Efficient comparison of typical FastAPI services |
| Reliability | Repeatable comparison results |
| Determinism | Stable finding and JSON ordering |
| Accuracy | Minimize false positives and false negatives |
| Maintainability | Small, typed, cohesive Python modules |
| Extensibility | Modular compatibility rules |
| Security | Safe bounded reference traversal |
| Portability | Windows, Linux and macOS |
| Usability | Clear installation and actionable errors |
| Testing | Meaningful unit and integration coverage |
| Accessibility | Readable terminal output without color |

## 3.5 MVP Scope

The first public version must provide:

- Python package installation.
- FastAPI OpenAPI extraction.
- Static JSON specification input.
- Baseline snapshot management.
- OpenAPI normalization.
- Core structural comparison.
- Initial compatibility rules.
- Four classification categories.
- Terminal reporting.
- JSON reporting.
- CLI commands.
- Exit codes.
- Automated tests.
- CI workflow.
- Documentation.

## 3.6 Out of Scope for MVP

- AI-powered explanations.
- Web dashboard.
- Database.
- Hosted SaaS.
- Runtime traffic inspection.
- Full OpenAPI/JSON Schema keyword coverage.
- Complex plugin framework.
- Automatic API migration.
- GitHub PR bot.
- YAML support.

---

# PART 4 — TRD: TECHNICAL REQUIREMENTS DOCUMENT

## 4.1 Technology Stack

| Layer | Technology |
|---|---|
| Language | Python 3.11+ |
| Package manager | pip |
| Build backend | setuptools |
| CLI framework | Typer |
| Optional framework integration | FastAPI |
| Data validation ecosystem | Pydantic v2 |
| Internal models | Standard-library dataclasses |
| Configuration parsing | tomllib |
| Testing | pytest |
| Linting | Ruff |
| Formatting | Ruff |
| CI/CD | GitHub Actions |
| Version control | Git and GitHub |
| Distribution | PyPI |

Core runtime dependency:

- Typer.

Optional FastAPI dependency group:

- FastAPI.
- Pydantic.

Development dependencies:

- pytest.
- Ruff.

Avoid adding dependencies without a concrete requirement.

## 4.2 Architecture Style

Use a modular, layered architecture.

Responsibilities:

1. CLI layer: receives user commands.
2. Configuration layer: loads project settings.
3. Extraction layer: obtains OpenAPI specifications.
4. Snapshot layer: saves and loads baselines.
5. Normalization layer: canonicalizes schema structures.
6. Analysis layer: aligns and compares API contracts.
7. Rules layer: evaluates compatibility changes.
8. Classification layer: aggregates and evaluates findings.
9. Reporting layer: generates terminal and JSON output.

## 4.3 Proposed Data Flow

```text
CLI
 |
 +---- Configuration
 |
 +---- Extractor
 |       |
 |       +---- FastAPI App
 |       |
 |       +---- Static JSON
 |
 +---- Snapshot Manager
 |
 +---- Normalizer
 |
 +---- Analyzer
 |
 +---- Compatibility Rules
 |
 +---- Classifier
 |
 +---- Reporter
         |
         +---- Terminal
         |
         +---- JSON
 |
 +---- Exit Code
```

## 4.4 Repository Structure

```text
specguard/
│
├── .github/
│   └── workflows/
│       ├── ci.yml
│       └── release.yml
│
├── docs/
│   ├── MASTER_PROJECT_DOCUMENT.md
│   ├── PROJECT_OVERVIEW.md
│   ├── REQUIREMENTS.md
│   ├── ARCHITECTURE.md
│   ├── PROJECT_STRUCTURE.md
│   └── ROADMAP.md
│
├── examples/
│   └── fastapi-demo/
│
├── src/
│   └── specguard/
│       ├── __init__.py
│       ├── models.py
│       ├── config.py
│       ├── extractor.py
│       ├── snapshot.py
│       ├── analyzer.py
│       ├── rules/
│       │   ├── __init__.py
│       │   ├── operations.py
│       │   ├── parameters.py
│       │   └── schemas.py
│       ├── classifier.py
│       ├── reporter.py
│       └── cli.py
│
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── fixtures/
│   └── test_package.py
│
├── .gitattributes
├── .gitignore
├── CHANGELOG.md
├── CONTRIBUTING.md
├── LICENSE
├── README.md
├── SECURITY.md
└── pyproject.toml
```

Important: This is the target structure, not an instruction to create every file immediately. Modules must be introduced only when their implementation phase begins.

## 4.5 Core Internal Data Models

Use standard-library dataclasses initially.

Expected conceptual models:

**SpecDocument**
- Parsed OpenAPI specification.
- OpenAPI version.
- Source information.

**Change**
- Change type.
- Affected location.
- Baseline value.
- Current value.
- Context.

**Finding**
- Rule ID.
- Classification.
- Location.
- Explanation.
- Baseline value.
- Current value.

**CheckResult**
- Findings.
- Summary counts.
- Pass/fail state.
- Report schema version.

**SpecGuardError**
- Base exception for expected operational failures.

Do not prematurely implement these models. Define them when Phase 2 begins.

## 4.6 Configuration

MVP configuration source:

`[tool.specguard]` in `pyproject.toml`.

Example planned configuration:

```toml
[tool.specguard]
baseline = ".specguard/openapi.json"
fail_on = ["breaking"]
```

Do not implement standalone configuration files in MVP.

## 4.7 Security Considerations

- Importing `module:app` executes application Python code.
- Clearly document this behavior.
- Offer static `--spec` mode.
- Never execute expressions from OpenAPI documents.
- Avoid unsafe YAML loading if YAML support is added.
- Use bounded `$ref` traversal.
- Protect against circular references.
- Avoid eager unlimited schema expansion.
- Produce understandable errors for malformed inputs.

## 4.8 Testing Strategy

**Unit tests**

- Configuration parsing.
- OpenAPI validation.
- Snapshot serialization.
- Reference resolution.
- Normalization.
- Individual compatibility rules.
- Classification.
- Report generation.

**Integration tests**

- FastAPI app extraction.
- Baseline creation.
- API modification.
- Compatibility detection.
- CLI exit codes.

**Regression tests**

- Identical schemas.
- Nullable representations.
- Optional versus required fields.
- Nested Pydantic models.
- Cyclic references.
- Enum changes.
- Parameter changes.
- Deterministic output.

**Platform testing**

- Windows.
- Linux.
- macOS.

**Python testing**

- Python 3.11.
- Python 3.12.
- Python 3.13.

---

# PART 5 — IMPLEMENTATION ROADMAP

The project is divided into ten phases.

Only one implementation task should be assigned to Antigravity at a time.

## Phase 0 — Product Definition and Architecture

**Status: COMPLETED**

Objectives:

- Define the project.
- Identify users and problems.
- Finalize functional requirements.
- Finalize non-functional requirements.
- Evaluate technology choices.
- Define architecture.
- Establish repository structure.

Deliverables:

- README.md
- PROJECT_OVERVIEW.md
- REQUIREMENTS.md
- ARCHITECTURE.md
- PROJECT_STRUCTURE.md
- ROADMAP.md

Acceptance criteria:

- Scope approved.
- Architecture documented.
- Technical decisions finalized.
- No premature application code.

## Phase 1 — Project Foundation

**Status: COMPLETED**

### Task 1: Initial Python project foundation

**Status: COMPLETED**

Created:

- pyproject.toml (PEP 621 / PEP 639 `license = "MIT"`, `license-files = ["LICENSE"]`, `setuptools>=77`, `typer>=0.12`, optional `fastapi` and `dev` extras)
- .gitignore
- .gitattributes
- LICENSE
- src/specguard/__init__.py
- tests/test_package.py

Verified:

- Python 3.12.9.
- Package version 0.1.0.
- TOML parsing.
- Smoke test: 1 passed.
- Git whitespace check.

### Task 2: Development environment

**Status: COMPLETED**

Completed:

- Created `.venv` using Python 3.12.9.
- Upgraded pip to 26.3.1.
- Installed `pip install -e ".[dev]"` (`typer 0.29.5`, `pytest 9.2.0`, `ruff 0.17.8`).
- Resolved setuptools PEP 639 license deprecation warnings (`setuptools>=77`, `license = "MIT"`, `license-files = ["LICENSE"]`, removed redundant MIT classifier).
- Verified editable package import from `src/specguard/__init__.py` and `License-Expression: MIT`.
- Ran `pytest -v`: 1 passed.
- Ran `ruff check .`: All checks passed.
- Ran `ruff format --check .`: 9 files already formatted.
- Confirmed `.venv/`, `.pytest_cache/`, and `.ruff_cache/` are Git-ignored.

### Task 3: Automated CI

**Status: COMPLETED**

Completed:

- Created `.github/workflows/ci.yml`.
- Triggers on `push` and `pull_request` to `main`.
- Least-privilege `permissions: contents: read`.
- Python matrix: `3.11`, `3.12`, `3.13` on `ubuntu-latest` (`fail-fast: false`).
- Steps: checkout (`actions/checkout@v4`), setup-python with pip caching (`actions/setup-python@v5`), upgrade pip, `pip install -e ".[dev]"`, `ruff check .`, `ruff format --check .`, `pytest -v`.
- Validated YAML syntax with `yaml.safe_load`.

### Task 4: Phase 1 review and commit

**Status: COMPLETED**

Completed:

- Final pre-commit review passed with no issues.
- Two clean commits created on `main` (`chore: complete Phase 1 project foundation and CI` and `docs: add master project handoff document`).

Phase 1 Definition of Done:

- Editable package installation works.
- Virtual environment is isolated.
- Tests pass.
- Ruff checks pass.
- CI workflow passes.
- Git checkpoint created.

## Phase 2 — OpenAPI Extraction and Baseline Management

**Status: COMPLETED**

Objectives:

- Establish core data models.
- Implement configuration loading.
- Extract FastAPI specifications.
- Load static JSON specifications.
- Save and load deterministic baselines.

Created modules:

- `src/specguard/models.py` (stdlib `dataclass` models, `Compatibility` `StrEnum`, and `SpecGuardError` hierarchy)
- `src/specguard/config.py` (`[tool.specguard]` in `pyproject.toml` via stdlib `tomllib`, explicit `parse_fail_on`, override precedence)
- `src/specguard/extractor.py` (static JSON extraction without FastAPI + lazy optional `specguard[fastapi]` extraction for `module:app`)
- `src/specguard/snapshot.py` (deterministic sorted UTF-8 LF JSON baseline read/write at `.specguard/openapi.json` with overwrite protection)

Tests created:

- `tests/fixtures/minimal_openapi_31.json`
- `tests/unit/test_config.py`
- `tests/unit/test_extractor.py`
- `tests/unit/test_snapshot.py`
- `tests/integration/test_fastapi_extraction.py` (skips cleanly via `pytest.importorskip("fastapi")` when optional extra is absent)

Verified:

- `pytest`: `42 passed in 1.14s` (including real FastAPI integration test with `fastapi 0.168.4`)
- `ruff check .`: `All checks passed!`
- `ruff format --check .`: `17 files already formatted`

Definition of Done:

A developer can extract a valid OpenAPI document and save or reload a deterministic baseline.

## Phase 3 — OpenAPI Normalization and Comparison Engine

**Status: COMPLETED**

Objectives:

- Resolve internal references safely.
- Normalize OpenAPI 3.1 and 3.0 representations where appropriate.
- Compare API paths.
- Align operations.
- Compare parameters.
- Compare request and response schemas.
- Handle nested properties.

Created modules & tests:

- `src/specguard/analyzer.py` (`Change` dataclass, `RefResolver` with lazy lookup/memoization/cycle detection/depth limit `DEFAULT_MAX_REF_DEPTH = 32`, `normalize_nullable_schema`, `normalize_path_template`, `compare_specs`)
- `tests/unit/test_analyzer.py` (identical specs, 3.0/3.1 nullable equivalence, path parameter renames, path/op add/remove, request/response schema diffs, self-referential cyclic models, broken `$ref`, and depth-limit guard)

Verified:

- `pytest`: `49 passed in 1.41s`
- `ruff check .`: `All checks passed!`
- `ruff format --check .`: `19 files already formatted`

Definition of Done:

The engine produces reliable structural changes between two valid specifications.

## Phase 4 — Compatibility Rules and Classification

**Status: COMPLETED**

Objectives:

- Implement modular rules.
- Assign stable rule IDs.
- Identify breaking changes.
- Identify compatible changes.
- Identify informational changes.
- Identify unknown changes.
- Generate deterministic findings.
- Implement configurable failure thresholds.

Created modules & tests:

- `src/specguard/rules/__init__.py` (`RULE_CATALOG`, `RuleEvaluator`, `evaluate_changes`)
- `src/specguard/rules/operations.py` (`SG-OP-001` through `SG-OP-005`)
- `src/specguard/rules/parameters.py` (`SG-PARAM-001` through `SG-PARAM-003`)
- `src/specguard/rules/schemas.py` (`SG-SCHEMA-001` through `SG-SCHEMA-009`)
- `src/specguard/classifier.py` (`REPORT_SCHEMA_VERSION = "1.0"`, `sort_findings`, `summarize_findings`, `build_check_result`)
- `tests/unit/test_rules.py`
- `tests/unit/test_classifier.py`

Verified:

- `pytest -q`: `78 passed in 1.38s`
- `ruff check .`: `All checks passed!`
- `ruff format --check .`: `26 files already formatted`

Definition of Done:

Every MVP rule has documented assumptions, stable identifiers and positive/negative regression tests.

## Phase 5 — CLI and Reporting

**Status: COMPLETED**

Objectives:

- Implement CLI commands.
- Implement terminal reporting.
- Implement JSON reporting.
- Implement exit codes.
- Support the complete user workflow.

Created/modified modules & tests:

- `src/specguard/reporter.py` (`render_terminal` with `NO_COLOR`/text labels, `result_to_dict`, deterministic `render_json`)
- `src/specguard/cli.py` (Typer `init`, `snapshot`, `check` commands, `--version`, `--output`, exit codes `0`/`1`/`2`)
- `pyproject.toml` (registered `[project.scripts]` `specguard = "specguard.cli:app"`)
- `tests/unit/test_reporter.py`
- `tests/integration/test_cli.py`

Verified:

- `specguard --version` (`specguard 0.1.0`) and `specguard --help` smoke-tested
- `pytest -q`: `85 passed in 1.52s`
- `ruff check .`: `All checks passed!`
- `ruff format --check .`: `30 files already formatted`

Definition of Done:

A developer can execute the complete SpecGuard workflow locally.

## Phase 6 — MVP Testing, Documentation and Release

**Status: COMPLETED**

Objectives:

- Build realistic FastAPI examples.
- Add comprehensive documentation.
- Add community contribution guidelines.
- Add security policy.
- Add changelog.
- Configure release workflow.
- Validate installation on supported platforms.
- Prepare v0.1.0.

Deliverables created/updated:

- `CONTRIBUTING.md`
- `SECURITY.md`
- `CHANGELOG.md`
- `docs/cli.md`
- `docs/rules.md`
- `examples/fastapi-demo/` (`app_v1.py`, `app_v2.py`, `README.md`)
- `README.md` (updated for `v0.1.0` MVP)
- `.github/workflows/release.yml` (PyPI Trusted Publishing / OIDC on `v*` tags)

Verified:

- `release.yml` YAML syntax validated via `yaml.safe_load` (`Jobs: ['build', 'publish-pypi']`)
- End-to-end FastAPI demo check: `snapshot` (`app_v1:app`) → `check` (`app_v2:app`) reported `1 breaking (SG-SCHEMA-001)`, `1 compatible (SG-SCHEMA-003)`, `Result: FAILED`, `DEMO_EXIT_CODE=1`
- `pytest -q`: `85 passed in 1.52s`
- `ruff check .`: `All checks passed!`
- `ruff format --check .`: `38 files already formatted`

Definition of Done:

An independent developer can install SpecGuard, follow the quickstart and successfully detect an API contract regression.

## Phase 7 — GitHub Actions Integration

**Status: COMPLETED (commit pending)**

Objectives:

- Reusable GitHub Action.
- Markdown reports.
- PR summaries.
- Git branch comparison.
- Easier adoption.

Completed:

- Added `render_markdown` to `src/specguard/reporter.py` (summary table, grouped findings, pipe escaping, explicit assumptions).
- Added `"markdown"` to `VALID_FORMATS` in `src/specguard/config.py` and wired `--format markdown` in `src/specguard/cli.py`.
- Added reusable composite GitHub Action `action.yml` (inputs, `exit-code`/`report-path` outputs, `$GITHUB_STEP_SUMMARY` integration).
- Updated `docs/cli.md` with `--format markdown` and GitHub Action usage.
- Added unit & CLI tests (`test_render_markdown_*`, `test_cli_check_markdown_output`).
- Added `--baseline-ref` direct Git branch/ref comparison (`load_snapshot_from_git_ref` in `snapshot.py`, CLI flag, `baseline-ref` input in `action.yml`, and tests) on branch `feat/baseline-ref`.

Verified:

- `action.yml` YAML validated via `yaml.safe_load`
- `pytest -q`: `88 passed in 1.72s`
- `ruff check .`: `All checks passed!`
- `ruff format --check .`: `38 files already formatted`

## Phase 8 — Advanced FastAPI and Pydantic Support

**Status: IN PROGRESS (branch `feat/yaml-support`)**

Objectives:

- Advanced JSON Schema handling.
- YAML support.
- App factories.
- Advanced composition rules.
- Configurable strictness.
- Additional Pydantic-specific edge cases.
- Evaluate optional oasdiff integration.

Completed so far:

- Optional `specguard[yaml]` extra (`pyyaml>=6.0`) in `pyproject.toml`.
- Safe lazy YAML loading/serialization (`_build_yaml12_safe_loader` / `yaml.safe_dump`) in `extractor.py` and `snapshot.py` (merged in PR #2, `b726d6b`).
- Zero-argument FastAPI application factory extraction (`module:create_app` / `module:create_app()`) on branch `feat/app-factory`.
- Unit and integration tests in `tests/unit/test_yaml_support.py`, `tests/unit/test_extractor.py`, and `tests/integration/test_fastapi_extraction.py`.

## Phase 9 — Community and Ecosystem Growth

**Status: IN PROGRESS (branch `feat/mkdocs-site`)**

Objectives:

- Documentation website.
- Community issues.
- Good first issues.
- External contributions.
- Real-world test cases.
- Feature development driven by user feedback.

Completed so far:

- Added `mkdocs.yml` (Material theme), `docs/index.md`, optional `specguard[docs]` extra in `pyproject.toml`, and `.github/workflows/docs.yml` (GitHub Pages deployment on `main`).

---

# PART 6 — DEVELOPMENT GOVERNANCE

## 6.1 Antigravity Development Rules

Antigravity is the coding agent used to implement SpecGuard.

The project owner manually provides prompts and reviews the agent's responses.

Therefore, every development task must follow this workflow:

1. ChatGPT identifies the next implementation task.
2. ChatGPT provides one self-contained Antigravity prompt.
3. Project owner copies and pastes the prompt.
4. Antigravity executes the requested task.
5. Project owner copies the complete Antigravity response back into ChatGPT.
6. ChatGPT reviews implementation results.
7. ChatGPT identifies issues or approves the milestone.
8. Only then is the next task assigned.

**Never assume Antigravity completed a task without receiving its report.**

## 6.2 Incremental Development Rules

- Never generate the entire application in one prompt.
- Never create future-phase modules prematurely.
- Never add dependencies without justification.
- Never modify unrelated files.
- Never commit unreviewed work.
- Never silently change finalized architecture decisions.
- Every important feature requires tests.
- Every phase must have measurable acceptance criteria.
- Every implementation task must include verification.
- Preserve backwards compatibility where applicable.

## 6.3 Prompt Requirements

Every Antigravity prompt should specify:

1. Project context.
2. Current phase.
3. Exact task.
4. Files allowed to be created or modified.
5. Expected behavior.
6. Technical constraints.
7. Testing requirements.
8. Git restrictions.
9. Verification commands.
10. Expected completion report.
11. Explicit stop condition.

## 6.4 Git Governance

Main branch:

`main`

Initial commit:

`032bc6a`

Commit message:

`docs: finalize SpecGuard project blueprint`

Rules:

- Work incrementally.
- Review changes before committing.
- Use descriptive commit messages.
- Avoid committing virtual environments or generated artifacts.
- Keep the working tree clean at milestone boundaries.
- Connect GitHub remote only when the project owner explicitly decides to do so.

---

# PART 7 — DEVELOPMENT PROGRESS LEDGER

This section is the primary source of truth for project progress.

Update it after every completed milestone.

## 7.1 Current Repository State

```text
specguard/
├── .github/
│   └── workflows/
│       ├── ci.yml
│       └── release.yml
├── docs/
│   ├── ARCHITECTURE.md
│   ├── MASTER_PROJECT_DOCUMENT.md
│   ├── PROJECT_OVERVIEW.md
│   ├── PROJECT_STRUCTURE.md
│   ├── REQUIREMENTS.md
│   ├── ROADMAP.md
│   ├── cli.md
│   └── rules.md
├── examples/
│   └── fastapi-demo/
│       ├── README.md
│       ├── app_v1.py
│       └── app_v2.py
├── src/
│   └── specguard/
│       ├── __init__.py
│       ├── analyzer.py
│       ├── classifier.py
│       ├── cli.py
│       ├── config.py
│       ├── extractor.py
│       ├── models.py
│       ├── reporter.py
│       ├── rules/
│       │   ├── __init__.py
│       │   ├── operations.py
│       │   ├── parameters.py
│       │   └── schemas.py
│       └── snapshot.py
├── tests/
│   ├── fixtures/
│   │   └── minimal_openapi_31.json
│   ├── integration/
│   │   ├── test_cli.py
│   │   └── test_fastapi_extraction.py
│   ├── unit/
│   │   ├── test_analyzer.py
│   │   ├── test_classifier.py
│   │   ├── test_config.py
│   │   ├── test_extractor.py
│   │   ├── test_reporter.py
│   │   ├── test_rules.py
│   │   └── test_snapshot.py
│   └── test_package.py
├── .gitattributes
├── .gitignore
├── CHANGELOG.md
├── CONTRIBUTING.md
├── LICENSE
├── README.md
├── SECURITY.md
└── pyproject.toml
```

## 7.2 Completed Milestones

| Milestone | Status |
|---|---|
| Project idea finalized | Complete |
| BRD/PRD/TRD initial requirements | Documented here |
| Phase 0 blueprint | Complete |
| Architecture decisions | Complete |
| Repository structure defined | Complete |
| Git initialized | Complete |
| Initial documentation commit | Complete |
| Python project foundation | Complete |
| Development environment (`.venv`, editable install) | Complete |
| PEP 639 license metadata cleanup | Complete |
| GitHub Actions CI workflow (`ci.yml`) | Complete |
| Package smoke test & Ruff checks | Passed |
| Phase 1 commit | Complete |
| Phase 2 implementation (models, config, extractor, snapshot) | Complete |
| Phase 2 unit & integration tests | Passed (42 passed) |
| Phase 2 commit | Complete |
| Phase 3 implementation (`analyzer.py`) | Complete |
| Phase 3 unit tests (`test_analyzer.py`) | Passed (49 passed total) |
| Phase 3 commit | Complete |
| Phase 4 implementation (`rules/`, `classifier.py`) | Complete |
| Phase 4 unit tests (`test_rules.py`, `test_classifier.py`) | Passed (78 passed total) |
| Phase 4 commit | Complete |
| Phase 5 implementation (`reporter.py`, `cli.py`, script entrypoint) | Complete |
| Phase 5 unit & CLI integration tests | Passed (85 passed total) |
| Phase 5 commit | Complete |
| Phase 6 docs, demo & release workflow | Complete |
| End-to-end FastAPI demo verification | Passed (exit code `1` on v1→v2 break) |
| Phase 6 commit | Complete |
| Phase 7 Markdown reporter & composite Action | Complete |
| Phase 7 tests (`88 passed total`) | Passed |
| Phase 7 commit | Pending |

## 7.3 Git Information

```text
Branch: main
Initial commit: 032bc6a (docs: finalize SpecGuard project blueprint)
Phase 1 commit: 2871b8a (chore: complete Phase 1 project foundation and CI)
Handoff doc commit: f82e731 (docs: add master project handoff document)
Phase 2 commit: ee1c52d (feat: implement Phase 2 extraction and baseline snapshot management)
Phase 3 commit: f220ae0 (feat: implement Phase 3 normalization and comparison engine)
Phase 4 commit: d3d117a (feat: implement Phase 4 compatibility rules and classifier)
Phase 5 commit: 1b6cd9d (feat: implement Phase 5 CLI and reporting)
Phase 6 commit: a822e90 (docs: complete Phase 6 MVP docs, demo, and release workflow)
Git version: 2.55.0.windows.3
Git username: druvan20
Git email: druvan20@users.noreply.github.com
```

All Phase 1 foundation/CI files and this handoff document are tracked cleanly on `main`. No GitHub remote is connected yet.

## 7.4 Latest Verification

```text
Python: 3.12.9 (.venv)
pip: 26.3.1
specguard: 0.1.0 (editable from src/specguard/__init__.py, License-Expression: MIT)
typer: 0.29.5
pytest: 9.2.0
ruff: 0.17.8

Note: typer 0.29.5 installs pydantic 2.14.4 transitively, though SpecGuard core uses stdlib dataclasses only.

setuptools editable build: Zero BuildBackendWarning messages
TOML validation: PASSED
YAML validation (ci.yml): PASSED (yaml.safe_load)
pytest -v: 88 passed in 1.72s (including real FastAPI integration test with fastapi 0.168.4)
specguard --version: specguard 0.1.0
FastAPI demo end-to-end: 1 breaking (SG-SCHEMA-001), 1 compatible (SG-SCHEMA-003), exit code 1
release.yml YAML validation: PASSED
action.yml YAML validation: PASSED
PyPI check (pypi.org/pypi/specguard/json): HTTP 404 (not currently published; note similar package `specguard-ci` exists using import name `specguard`)
ruff check .: All checks passed!
ruff format --check .: 38 files already formatted
git diff --check: PASSED
Ignored paths verified: .venv/, .pytest_cache/, .ruff_cache/
```

## 7.5 Current Task — Resume Here

**Active phase:** Phase 7 completed (awaiting review and commit).

**Last completed task:** Phase 7 — Implemented Markdown reporter, `--format markdown`, and reusable composite GitHub Action `action.yml`.

**Next task:**

1. Review and commit Phase 7 changes (once authorized).
2. Confirm GitHub repository name and visibility (public/private) for `druvan20`, create/connect remote, push `main`, and verify live CI across Python `3.11`, `3.12`, and `3.13`.
3. Confirm final PyPI package name (`specguard` vs. a distinct name like `specguard-openapi` to avoid confusion with `specguard-ci`) before tagging `v0.1.0`.

## 7.6 Pending Decisions

No major architectural decisions are currently awaiting approval.

Remaining technical uncertainties:

- Exact safe `$ref` traversal depth limit, to be determined using real fixtures.
- PyPI package-name availability before release.
- Whether an optional oasdiff adapter is justified by real user demand.

## 7.7 Context Recovery Instructions

When continuing this project in a new ChatGPT conversation:

1. Read this entire master document.
2. Read the latest development progress ledger.
3. Inspect the actual repository state if the user provides new Antigravity output.
4. Compare completed work against the roadmap.
5. Identify the exact next incomplete task.
6. Do not repeat completed tasks.
7. Do not assume an unreported task has been completed.
8. Provide one Antigravity prompt at a time.
9. Wait for the user to return the execution report before proceeding.

If the actual repository differs from this document, verify the repository and update the document rather than blindly following stale information.

---

# PART 8 — LONG-TERM PROJECT GOAL

The immediate objective is to complete a technically sound and useful v0.1.0 MVP.

The longer-term objective is to build a sustainable open-source project with:

- Real users.
- Clear documentation.
- Reliable tests.
- Maintainable architecture.
- External contributors.
- Demonstrable community value.
- Transparent releases.
- Consistent maintenance.

The project must earn adoption through usefulness, reliability and developer experience rather than simply accumulating features.

**Final guiding principle:**

Build SpecGuard like a real open-source software project: define, implement, test, review, document, release and improve incrementally.
