# SpecGuard — Development Roadmap

> **Status:** Currently at **Phase 0 (Requirements & Architecture)**. Phases 1–6 constitute the **MVP (`v0.1.0`)**. Phases 7–9 are **Post-MVP**.

---

## MVP Milestones (Phases 0–6)

### Phase 0: Requirements & Architecture *(Current)*
- **Objective:** Establish project vision, scope, architecture, trade-offs, and structure before writing code.
- **Deliverables:** `README.md`, `docs/PROJECT_OVERVIEW.md`, `docs/REQUIREMENTS.md`, `docs/ARCHITECTURE.md`, `docs/PROJECT_STRUCTURE.md`, `docs/ROADMAP.md`.
- **Testing requirements:** N/A (documentation review).
- **Definition of done:** All 6 docs exist, open questions are identified, and the owner approves moving to Phase 1.

---

### Phase 1: Initial Project Setup & Dev Environment *(MVP)*
- **Objective:** Create a clean, installable Python package skeleton with automated quality checks.
- **Features:**
  - `pyproject.toml` (PEP 621) with Python 3.11+ requirement, minimal core dependencies (`typer`), optional `specguard[fastapi]` extra (FastAPI + Pydantic), Ruff config, pytest config, and CLI entrypoint placeholder.
  - MIT `LICENSE`, `.gitignore`, minimal `src/specguard/__init__.py`.
  - GitHub Actions `ci.yml` running Ruff (`check` + `format --check`) and `pytest`.
- **Deliverables:** Working editable install (`pip install -e ".[dev]"` or `uv`), passing CI workflow.
- **Testing requirements:** Smoke test confirming package import and version attribute.
- **Definition of done:** Clean clone installs cleanly and CI passes on push/PR.

---

### Phase 2: OpenAPI Extraction & Baseline Management *(MVP)*
- **Objective:** Extract OpenAPI specs from FastAPI apps or static JSON files, and save/load deterministic baselines.
- **Features:**
  - `models.py`: Core stdlib `dataclass` models and `SpecGuardError` hierarchy.
  - `config.py`: Load `[tool.specguard]` from `pyproject.toml` only, via stdlib `tomllib`.
  - `extractor.py`: Extract from `module:app` (lazy optional FastAPI/Pydantic import) and from `--spec <path.json>` (works with zero FastAPI/Pydantic installed).
  - `snapshot.py`: Deterministic JSON baseline read/write (default: `.specguard/openapi.json`) with overwrite protection.
- **Deliverables:** Working extraction, config, and snapshot modules with clear error messages.
- **Testing requirements:**
  - Unit tests for config precedence and invalid TOML.
  - Unit tests for missing module/attribute, non-FastAPI object, invalid spec structure, and overwrite guard.
  - Determinism test confirming shuffled input keys produce byte-identical baseline JSON.
  - Integration test extracting from a minimal FastAPI app fixture.
- **Definition of done:** A FastAPI app's OpenAPI spec can be extracted and saved/reloaded deterministically with 100% reproducible output.

---

### Phase 3: Core Comparison Engine *(MVP)*
- **Objective:** Normalize OpenAPI specifications and reliably align baseline vs. current elements.
- **Features:**
  - Lazy internal `$ref` traversal with cycle detection, memoization, and a hard recursion depth limit (no unlimited eager expansion).
  - Canonicalization of OpenAPI 3.1 nullable unions (`anyOf: [T, {"type": "null"}]`) and OpenAPI 3.0 `nullable: true`.
  - Structural alignment of paths (including path-parameter rename awareness), HTTP methods, parameters, request bodies, responses, and referenced schemas.
- **Deliverables:** `analyzer.py` producing structured diff contexts ready for rule evaluation.
- **Testing requirements:**
  - Unit tests for cyclic `$ref` schemas, broken `$ref` errors, OpenAPI 3.1 vs. 3.0 nullable normalization, and path-template matching.
  - Identical spec comparison produces zero changes.
- **Definition of done:** Normalization and structural alignment handle real FastAPI/Pydantic v2 OpenAPI specs without recursion errors or spurious formatting diffs.

---

### Phase 4: Compatibility Rules & Classification *(MVP)*
- **Objective:** Detect high-value breaking, compatible, informational, and unknown changes with clear explanations.
- **Features:**
  - `rules/` package with stable rule IDs (`SG-OP-*`, `SG-PARAM-*`, `SG-SCHEMA-*`):
    - Operations: removed (`breaking`), added (`compatible`), deprecated flag / docs (`informational`).
    - Parameters: removed (`breaking`), required added (`breaking`), optional added (`compatible`), type/required changes.
    - Request bodies & responses: removed response field (`breaking`), newly required request field (`breaking`), newly required response field (`compatible`), added optional request field (`compatible`), added response field (`compatible` with note).
    - Types, nullability, and context-sensitive enum additions/removals (`unknown` where ambiguous).
  - `classifier.py`: Deterministic display ordering, counts summary, and explicit `--fail-on` classification-set matching (`breaking`, `unknown`, `breaking,unknown`, `none`).
- **Deliverables:** Modular `rules/` engine and `classifier.py`, with every finding including its classification assumption.
- **Testing requirements:**
  - Dedicated unit tests for every rule covering breaking, compatible, informational, unknown, and unchanged cases.
  - Regression test verifying false-positive traps (e.g., identical nullable represented differently, optional field added to request).
- **Definition of done:** Every MVP rule has a stable ID, clear explanation message, and passing positive/negative unit tests.

---

### Phase 5: CLI & Reporting *(MVP)*
- **Objective:** Expose the core pipeline through a clean, predictable CLI and readable reports.
- **Features:**
  - `reporter.py`: Terminal reporter (`NO_COLOR`-friendly, severity labels) and versioned JSON reporter.
  - `cli.py` (Typer): `specguard init`, `specguard snapshot`, and `specguard check` with exit codes `0`, `1`, `2`.
  - Optional `--output <file>` support.
- **Deliverables:** Usable end-to-end `specguard` CLI.
- **Testing requirements:**
  - CLI tests via Typer's `CliRunner` covering `init`, `snapshot`, `check` (pass, fail, error).
  - Golden-file tests for JSON output schema and plain-text terminal output.
  - End-to-end test against a demo FastAPI app modified from v1 to v2.
- **Definition of done:** A developer can run `init` → `snapshot` → modify FastAPI app → `check` and receive accurate output and exit codes.

---

### Phase 6: Testing, Documentation & MVP Release (`v0.1.0`) *(MVP)*
- **Objective:** Polish SpecGuard for its first public open-source release.
- **Features:**
  - `examples/fastapi-demo/` demonstrating real v1 → v2 changes.
  - User docs: updated `README.md`, `docs/cli.md`, `docs/rules.md`.
  - Community files: `CONTRIBUTING.md`, `CHANGELOG.md`, `SECURITY.md`, GitHub issue/PR templates.
  - `release.yml` workflow for tagged PyPI releases (with Trusted Publishing / OIDC).
- **Deliverables:** Tagged `v0.1.0` release on GitHub and PyPI (subject to package name availability).
- **Testing requirements:** Full CI pass across Linux, macOS, and Windows on supported Python versions (3.11, 3.12, 3.13+). Fresh-venv install test of the built wheel.
- **Definition of done:** A stranger can install `specguard` from PyPI, follow the README quickstart on a FastAPI app, and file an issue or PR using repository docs.

---

## Post-MVP Milestones (Phases 7–9)

### Phase 7: GitHub Actions Integration *(Post-MVP)*
- **Objective:** Make CI/CD adoption effortless for GitHub repositories.
- **Features:**
  - Markdown reporter (`--format markdown`) and optional `specguard report` command.
  - Reusable composite GitHub Action.
  - PR comment / Job Summary integration showing changed endpoints and compatibility findings.
  - Compare directly against target Git ref (`origin/main`) in addition to committed baseline files.
- **Definition of done:** A FastAPI repository can adopt SpecGuard in CI with a single documented workflow snippet.

---

### Phase 8: Advanced FastAPI & Pydantic Support *(Post-MVP)*
- **Objective:** Deepen accuracy on real-world, complex FastAPI codebases.
- **Features:**
  - YAML baseline/input support (optional extra or dependency).
  - App factory extraction (`module:create_app`) and optional subprocess extraction timeout.
  - Configurable rule overrides and strictness profiles (`default` vs. `strict`) in `pyproject.toml`.
  - Advanced schema rules: `oneOf`/`anyOf`/`allOf` composition changes, `additionalProperties: false` (`extra="forbid"`), numeric/string constraint tightening (`minLength`, `maximum`, `pattern`).
  - Optional `specguard info` diagnostic command.
  - Evaluate optional `oasdiff` backend adapter in `src/specguard/adapters/` if users demand full 800+ RFC rule coverage.
- **Definition of done:** Each advanced feature ships incrementally with fixtures drawn from real FastAPI edge cases.

---

### Phase 9: Community Growth & Future Enhancements *(Post-MVP)*
- **Objective:** Sustain an open-source project driven by real user feedback.
- **Features:**
  - MkDocs documentation site (`mkdocs.yml` + `docs.yml`).
  - Curated `good first issue` tasks (e.g., individual compatibility rules, fixture contributions).
  - Plugin/hook points only if demonstrated by concrete community use cases.
  - Optional, strictly opt-in AI-powered migration explanation integration (never part of core offline CLI).
- **Definition of done:** Ongoing, feedback-driven maintenance without sacrificing simplicity or determinism.
