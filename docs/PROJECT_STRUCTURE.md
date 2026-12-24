# SpecGuard — Repository Structure

> **Status:** Phase 0 — Planned Layout. Only `README.md` and `docs/*.md` blueprint files exist today. Do **not** create empty placeholder `.py` files before their phase begins.

## 1. Evaluation of Proposed Structure

The proposed `src/` layout (`src/specguard/`) is the right choice for a modern Python package:
- Prevents tests from accidentally importing the uninstalled source tree instead of the installed package.
- Cleanly separates packaging metadata, docs, examples, tests, and runtime code.
- Works seamlessly with `pyproject.toml`, `pytest`, Ruff, and PyPI builds.

One refinement: **avoid creating every future module on day one.** Start with only the files required by the current phase, and introduce `rules/` submodules, `examples/`, MkDocs config, and community templates incrementally as noted below.

---

## 2. Full Target Layout (Annotated: MVP vs. Post-MVP)

```text
specguard/
├── .github/
│   ├── ISSUE_TEMPLATE/        # [Late MVP / Phase 6] Bug, feature, and rule-request templates
│   ├── PULL_REQUEST_TEMPLATE.md # [Late MVP / Phase 6] PR checklist template
│   └── workflows/
│       ├── ci.yml             # [MVP / Phase 1] Lint, format check, and pytest matrix
│       ├── release.yml        # [MVP / Phase 6] Automated PyPI publish on version tag
│       └── docs.yml           # [Post-MVP / Phase 6+] Build & deploy MkDocs site
├── docs/
│   ├── PROJECT_OVERVIEW.md    # [Exists - Phase 0] Vision, positioning, principles
│   ├── REQUIREMENTS.md        # [Exists - Phase 0] Functional/non-functional specs & CLI design
│   ├── ARCHITECTURE.md        # [Exists - Phase 0] Architecture, Mermaid diagram, trade-offs
│   ├── PROJECT_STRUCTURE.md   # [Exists - Phase 0] This file
│   ├── ROADMAP.md             # [Exists - Phase 0] Phased implementation plan
│   ├── rules.md               # [MVP / Phase 6] Rule catalog with examples (added with rules)
│   └── cli.md                 # [MVP / Phase 6] CLI usage and exit codes
├── examples/
│   └── fastapi-demo/          # [MVP / Phase 6] Minimal demo app showing v1 -> v2 breaking change
├── src/
│   └── specguard/
│       ├── __init__.py        # [MVP / Phase 1] Package version and minimal public API
│       ├── models.py          # [MVP / Phase 2] stdlib dataclass models & SpecGuardError hierarchy
│       ├── config.py          # [MVP / Phase 2] [tool.specguard] (pyproject.toml) / CLI config loader
│       ├── extractor.py       # [MVP / Phase 2] Static JSON & optional FastAPI app extraction
│       ├── snapshot.py        # [MVP / Phase 2] Deterministic baseline read/write (.specguard/openapi.json)
│       ├── analyzer.py        # [MVP / Phase 3] Spec normalizer ($ref, 3.1/3.0) & diff driver
│       ├── rules/             # [MVP / Phase 4] Modular compatibility rules package
│       │   ├── __init__.py    #   Rule registry & runner
│       │   ├── operations.py  #   Path & HTTP method rules
│       │   ├── parameters.py  #   Query/path/header/cookie parameter rules
│       │   └── schemas.py     #   Request/response model, type, nullability & enum rules
│       ├── classifier.py      # [MVP / Phase 4] Policy classification, sorting, pass/fail
│       ├── reporter.py        # [MVP / Phase 5] Terminal & JSON report renderers (+ Markdown later)
│       ├── cli.py             # [MVP / Phase 5] Typer CLI entrypoint
│       └── adapters/          # [Post-MVP] Optional external engine adapters (e.g., oasdiff)
├── tests/
│   ├── unit/                  # [MVP / Phase 2+] Fast, isolated tests per module & rule
│   ├── integration/           # [MVP / Phase 5+] End-to-end FastAPI app -> CLI -> exit code tests
│   └── fixtures/              # [MVP / Phase 2+] Minimal OpenAPI 3.1/3.0 JSON fixtures
├── README.md                  # [Exists - Phase 0] Concise intro, status, links
├── LICENSE                    # [MVP / Phase 1] MIT License
├── pyproject.toml             # [MVP / Phase 1] Packaging, dependencies, Ruff & pytest config
├── .gitignore                 # [MVP / Phase 1] Standard Python ignores
├── CHANGELOG.md               # [MVP / Phase 6] Release history (Keep a Changelog format)
├── CONTRIBUTING.md            # [MVP / Phase 6] Local dev setup, PR expectations, adding a rule
├── SECURITY.md                # [MVP / Phase 6] Vulnerability reporting policy
└── mkdocs.yml                 # [Post-MVP / Phase 6+] MkDocs site configuration
```

---

## 3. Folder & Key File Responsibilities

| Path | Responsibility |
| :--- | :--- |
| `.github/workflows/` | Automated CI (lint, test across OS/Python versions) and tagged PyPI releases. |
| `docs/` | Project blueprint, CLI reference, compatibility rule catalog, and future MkDocs source. |
| `examples/fastapi-demo/` | Self-contained sample FastAPI app demonstrating how to snapshot and detect a regression. |
| `src/specguard/` | Installable Python package containing all runtime code (`src` layout). |
| `src/specguard/rules/` | Focused compatibility rules split by OpenAPI surface so contributors can add rules cleanly. |
| `src/specguard/adapters/` | **Post-MVP only.** Reserved if/when an optional `oasdiff` or YAML adapter is introduced. |
| `tests/unit/` | Unit tests for config, extraction errors, snapshot determinism, normalization, individual rules, classification, and reporters. |
| `tests/integration/` | Real minimal FastAPI app fixtures invoked through the CLI verifying output and exit codes `0`, `1`, and `2`. |
| `tests/fixtures/` | Small, readable OpenAPI 3.1 and 3.0 JSON spec pairs representing specific breaking/compatible/unknown cases. |
| `pyproject.toml` | Single source of truth for package metadata, console script (`specguard = "specguard.cli:app"`), dependencies, Ruff, pytest, and future `[tool.specguard]` example settings. |

---

## 4. What NOT to Create Yet

To keep the repository clean during early phases:
- Do **not** create empty `src/specguard/*.py` files before their phase starts.
- Do **not** create `src/specguard/adapters/` until there is an actual adapter to build.
- Do **not** add `mkdocs.yml`, `CODE_OF_CONDUCT.md`, or Dockerfiles until there is a working MVP ready for users.
