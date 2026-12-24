# SpecGuard — Architecture

> **Status:** Phase 0 — Proposed Architecture. No application code exists yet.

## 1. Key Architectural Decision: Build vs. Integrate

The project explicitly evaluates whether to integrate an existing OpenAPI comparison engine (such as `oasdiff`) or build a pure-Python comparison core.

### Options Evaluated

| Option | Pros | Cons |
| :--- | :--- | :--- |
| **A. Wrap `oasdiff` (Go binary)** | Industry standard; 800+ rules; native OpenAPI 3.0/3.1/3.2 support; Apache-2.0; battle-tested. | Requires bundling or downloading platform-specific Go binaries (Windows/macOS/Linux); breaks pure `pip install` expectations; antivirus false positives on Windows; harder for Python contributors to add FastAPI/Pydantic-aware rules; coupling to external CLI output format. |
| **B. Use an existing Python diff library** (`openapispecdiff`, `deepdiff`) | Pure Python; quick initial prototype. | `openapispecdiff` is small/less actively maintained than `oasdiff`. Generic dict diffing (`deepdiff`) knows nothing about OpenAPI semantics (`$ref`, `anyOf` null unions, request vs. response directionality), leading to high maintenance and false positives. |
| **C. Focused pure-Python core + pluggable engine boundary (Recommended)** | Zero external binaries for MVP; natural fit for FastAPI/Pydantic v2 quirks; easy for Python open-source contributors; explicit control over `unknown` classifications and explanations; can later wrap `oasdiff` as an *optional* backend adapter. | Will not cover all 800+ obscure OpenAPI edge-case rules in MVP; requires disciplined scoping to avoid reimplementing everything. |

### Decision
Adopt **Option C**:
- Build a **focused, deterministic, pure-Python comparison & rules engine** for MVP covering the highest-value FastAPI/Pydantic contract changes.
- Keep the analyzer interface clean (`SpecPair -> list[Finding]`) so a **post-MVP optional `oasdiff` adapter** (for teams that already have `oasdiff` installed or want exhaustive RFC-level coverage) can plug into the same CLI, config, and reporter pipeline without breaking users.

---

## 2. Technology Stack

| Concern | Choice | Rationale |
| :--- | :--- | :--- |
| **Language** | Python 3.11+ | Modern typing (`StrEnum`, `Self`, union syntax `X \| Y`), `tomllib` in stdlib (no extra TOML parser dependency!). |
| **CLI Framework** | Typer | First-class ergonomics for Python developers, familiar to FastAPI users, built-in help generation. |
| **Data Models** | Standard-library `dataclasses` | Zero extra runtime dependency, fast startup, readable typed internal contracts; JSON serialization via stdlib `dataclasses.asdict` + `json`. |
| **Target Framework** | FastAPI & Pydantic (optional extra) | Core integration target, kept **optional** (`specguard[fastapi]`) and lazily imported so static `--spec` comparison works without FastAPI or Pydantic installed. |
| **OpenAPI** | OpenAPI 3.1 (primary) & 3.0 (best-effort) | FastAPI 0.100+ / Pydantic v2 emit OpenAPI 3.1 by default. |
| **Testing** | pytest | Standard Python testing framework. |
| **Linting & Formatting** | Ruff | Fast, single-tool replacement for flake8/black/isort. |
| **CI/CD** | GitHub Actions | Standard for open-source Python packages. |
| **Documentation** | MkDocs (Material) | Clean static docs from Markdown files in `docs/`. |
| **Packaging** | `pyproject.toml` (PEP 621) + PyPI | Modern Python packaging standard. |
| **License** | MIT | Permissive, widely trusted for developer tooling. |

> **Dependency Discipline:** In MVP, keep core runtime dependencies strictly minimal (`typer` only for CLI). Use stdlib `dataclasses` for internal models and stdlib `tomllib` for configuration. Keep `fastapi` and `pydantic` strictly optional (`specguard[fastapi]`) — installed only when needed for local application extraction, so static OpenAPI JSON comparison works standalone. Add `pyyaml` as an optional extra (`specguard[yaml]`) only when YAML baseline support is actually implemented.

---

## 3. High-Level Architecture

SpecGuard follows a unidirectional, staged pipeline. Each component has a single responsibility and communicates via explicit, immutable data models defined in `models.py`.

```mermaid
flowchart LR
    subgraph Inputs
        APP["FastAPI App (module:app)"]
        SPEC["Static OpenAPI File (.json)"]
        BASE["Baseline Snapshot (.json)"]
        CFG["Config (pyproject.toml)"]
    end

    subgraph Core["SpecGuard Core Pipeline"]
        CONFIG["Configuration"]
        EXTRACT["Extractor"]
        SNAP["Snapshot Manager"]
        NORM["Normalizer (part of Analyzer)"]
        RULES["Rules Engine"]
        CLASS["Classifier"]
        REPORT["Reporter"]
    end

    CLI["CLI (Typer)"]

    subgraph Outputs
        TERM["Terminal Output"]
        JSON["JSON Report"]
        MD["Markdown Report (post-MVP)"]
        EXIT["Exit Code (0 / 1 / 2)"]
    end

    CLI --> CONFIG
    CFG --> CONFIG
    CONFIG --> EXTRACT
    CONFIG --> SNAP
    CONFIG --> CLASS
    CONFIG --> REPORT

    APP --> EXTRACT
    SPEC --> EXTRACT
    BASE --> SNAP

    EXTRACT -->|"current dict"| SNAP
    EXTRACT -->|"current dict"| NORM
    SNAP -->|"baseline dict"| NORM
    NORM -->|"normalized pair"| RULES
    RULES -->|"raw change candidates"| CLASS
    CLASS -->|"classified findings + summary"| REPORT

    REPORT --> TERM
    REPORT --> JSON
    REPORT --> MD
    REPORT --> EXIT
```

### Data Flow (for `specguard check`)

1. **CLI** parses arguments (`--app`, `--spec`, `--baseline`, `--format`, `--fail-on`, `--config`) and loads settings via **Configuration**.
2. **Extractor** obtains the current OpenAPI dictionary (either by importing `module:app` and calling `app.openapi()`, or by loading a static JSON file).
3. **Snapshot Manager** loads and structurally validates the saved baseline OpenAPI dictionary.
4. **Analyzer** normalizes both specifications (canonicalizing `$ref` resolution with cycle guards and OpenAPI 3.1/3.0 nullable forms), computes structural alignment (paths, operations, parameters, request bodies, responses, schemas), and invokes the **Rules Engine**.
5. **Rules Engine** executes independent, deterministic rules against each aligned API element and emits `Change` / candidate finding records.
6. **Classifier** assigns each finding its final compatibility category (`breaking`, `compatible`, `informational`, `unknown`), applies any configured rule overrides (post-MVP), sorts findings deterministically, and computes the overall `CheckResult` (including pass/fail status against `--fail-on`).
7. **Reporter** renders the `CheckResult` into the requested format (terminal or JSON; Markdown post-MVP).
8. **CLI** writes output and returns the appropriate exit code (`0`, `1`, or `2`).

---

## 4. Component Responsibilities

### 1. `config.py` — Configuration
- Reads defaults, `[tool.specguard]` from `pyproject.toml` **only** (using stdlib `tomllib`), and CLI flag overrides. Standalone `.specguard.toml` is deferred out of MVP scope.
- Precedence: **CLI flags > `[tool.specguard]` in `pyproject.toml` > built-in defaults**.
- Keeps configuration minimal in MVP: `app`, `spec`, `baseline` (default: `.specguard/openapi.json`), `fail_on` (default: `breaking`), `format` (default: `terminal`).

### 2. `models.py` — Shared Data Models
Defines the typed contract between all stages using standard-library **`dataclasses`**:
- `Compatibility` (`StrEnum`): `BREAKING`, `COMPATIBLE`, `INFORMATIONAL`, `UNKNOWN` — treated as **distinct classifications, not a linear severity hierarchy**.
- `RuleInfo`: `id`, `title`, `default_classification`, `description`, `assumption`.
- `Finding`: `rule_id`, `classification`, `location` (e.g., `GET /users/{id} -> response[200].body.email`), `message`, `assumption`, `before`, `after`, `context` (`request`, `response`, `parameter`, `path`, etc.).
- `CheckSummary`: counts by classification, `passed: bool`, `fail_on: frozenset[Compatibility]`.
- `CheckResult`: `schema_version`, `baseline_source`, `current_source`, `findings: list[Finding]`, `summary: CheckSummary`.
- Typed exception hierarchy rooted at `SpecGuardError` (e.g., `ConfigError`, `ExtractionError`, `SnapshotError`, `NormalizationError`).

### 3. `extractor.py` — OpenAPI Extractor
- Accepts either an import target (`module:attr`) or a file path.
- Loads `--spec` JSON files with zero FastAPI or Pydantic dependency.
- Imports FastAPI lazily only when `--app` is used; if FastAPI/Pydantic are not installed, raises an `ExtractionError` with the install hint (`pip install "specguard[fastapi]"`).
- Temporarily ensures current working directory is importable (with clear error reporting if missing).
- Validates basic OpenAPI structure (`dict`, contains `openapi` string).
- Does **not** know about diffing, baselines, or CLI formatting.

### 4. `snapshot.py` — Snapshot Manager
- Reads and writes baseline OpenAPI JSON files deterministically (`sort_keys=True`, `indent=2`, UTF-8, trailing newline). Default path: `.specguard/openapi.json`.
- Guards against accidental overwrites when saving.
- Validates that loaded baseline JSON is a valid OpenAPI object.

### 5. `analyzer.py` — Analyzer & Normalizer
- Orchestrates comparison between `baseline` and `current` specs.
- Includes safe, bounded traversal and normalization helpers:
  - **Lazy `$ref` resolution (no unlimited expansion):** Never eagerly expand every `$ref` into a single giant inline schema object. Resolve internal JSON Pointers (`#/components/schemas/...`) on demand during traversal with:
    1. An active resolution stack for **cycle detection** (self-referential and mutually recursive Pydantic models).
    2. A hard **recursion depth limit** (emitting an `unknown` finding rather than crashing or silently dropping differences).
    3. Memoization so shared schemas are traversed cleanly without exponential blowup.
  - Canonicalizing OpenAPI 3.1 nullable unions (`anyOf: [T, {"type": "null"}]`) and OpenAPI 3.0 `nullable: true` into a single internal representation so diffing focuses on semantic changes rather than representation noise.
- Delegates rule evaluation to the **Rules Engine** and returns raw findings.

### 6. `rules/` — Rules Engine
- Houses small, single-purpose, independently testable, **context-aware** rule functions organized by API surface (e.g., `operations.py`, `parameters.py`, `schemas.py`).
- Every rule knows its direction/context (`request`, `response`, `parameter`, `path`) and records the **assumption** behind its classification.
- Each rule has a stable ID (`SG-<AREA>-<NNN>`), e.g.:
  - `SG-OP-001`: Operation removed (`breaking` — consumers calling it will receive 404/405).
  - `SG-OP-002`: Operation added (`compatible` — additive endpoint).
  - `SG-OP-003`: Path parameter renamed, e.g., `/users/{id}` → `/users/{user_id}` (`unknown` — HTTP routing matches both, but generated clients may bind parameter names).
  - `SG-PARAM-001`: Required parameter added (`breaking`).
  - `SG-PARAM-002`: Parameter removed (`breaking`).
  - `SG-SCHEMA-001`: Response property removed (`breaking` — consumers may read/validate it).
  - `SG-SCHEMA-002`: Request property became required (`breaking`).
  - `SG-SCHEMA-003`: Optional request property added (`compatible` — server treats omission as valid / uses default).
  - `SG-SCHEMA-004`: Field type changed incompatibly (`breaking`).
  - `SG-SCHEMA-005`: Nullable widened or narrowed (context-aware).
  - `SG-SCHEMA-006`: Enum value removed (`breaking`) / added in response (`unknown` — exhaustive clients may fail; tolerant clients ignore or handle).
  - `SG-SCHEMA-007`: `additionalProperties` tightened to `false` (`breaking` on request — rejects previously accepted extra fields; `unknown` on response depending on consumer strictness) / response field added under `additionalProperties: false` (`breaking` or `unknown` with explicit assumption).
- **How to add a new rule:**
  1. Write a pure function taking the relevant normalized comparison context and returning `list[Finding]` (including an explicit `assumption`).
  2. Register it in the rule registry with its stable ID and metadata.
  3. Add unit tests covering breaking, compatible, unknown, unchanged, and edge cases.
  4. Document the rule ID, assumption, and example.
  - No changes are required in `cli.py`, `snapshot.py`, or `reporter.py`.

### 7. `classifier.py` — Classifier
- Applies classification policy and computes pass/fail decisions.
- Separates *what changed* (detected by rules) from *how it is classified and whether CI fails* (policy).
- Treats `breaking`, `compatible`, `informational`, and `unknown` as **non-hierarchical classifications** — `--fail-on` evaluates membership in an explicit set of failing classifications (default: `{breaking}`; e.g., `--fail-on breaking,unknown` fails on either; `--fail-on unknown` fails only on `unknown`; `--fail-on none` always passes).
- Enables post-MVP features like `strict` vs. `default` profiles and per-rule config overrides without modifying rule logic.
- Guarantees deterministic sorting of findings (explicit display order: `breaking`, `unknown`, `compatible`, `informational`, then rule ID and location — display order only, not a severity ranking).

### 8. `reporter.py` — Reporter
- Pure presentation layer transforming `CheckResult` into output strings:
  - `render_terminal(result, use_color=...)`
  - `render_json(result)`
  - (Post-MVP) `render_markdown(result)`
- Never accesses the filesystem or network directly; CLI handles writing to stdout or `--output`.

### 9. `cli.py` — CLI
- Thin Typer wrapper wiring arguments, configuration, core pipeline calls, output, and exit codes.
- Maps all `SpecGuardError` subclasses to clean user-facing messages and exit code `2`.
- Contains zero business/diffing logic.

---

## 5. Error Handling Strategy

All expected failures raise explicit subclasses of `SpecGuardError`:

| Error Type | Example Cause | Exit Code |
| :--- | :--- | :---: |
| `ConfigError` | Malformed `pyproject.toml` section, unknown `fail_on` value | `2` |
| `ExtractionError` | Import error in `module:app`, app startup failure, non-FastAPI object | `2` |
| `SnapshotError` | Missing baseline file, invalid JSON, refusing to overwrite existing baseline | `2` |
| `NormalizationError` | Broken internal `$ref`, unsupported OpenAPI version | `2` |
| *(No error; `--fail-on` matched)* | One or more findings match `--fail-on` classification set (default: `breaking`) | `1` |
| *(No error; passed)* | No findings match `--fail-on` classification set | `0` |

Unexpected bugs should not be silently swallowed; they propagate with a clear message instructing the user to inspect the traceback or report an issue.

---

## 6. Technical Risks, Trade-offs & Mitigations

| Risk | Impact | Mitigation |
| :--- | :--- | :--- |
| **Dynamic import side effects / security** | Importing `module:app` executes arbitrary Python code (DB connections, missing env vars, unsafe on untrusted PRs). | Support `--spec openapi.json` as a first-class alternative; document clearly; consider subprocess isolation post-MVP. |
| **OpenAPI 3.1 vs. 3.0 mismatch** | False positives when FastAPI upgrades (e.g., Pydantic v1 → v2 changes `nullable: true` to `anyOf` null union). | Normalize nullability representations before rule evaluation; test against OpenAPI 3.1 and 3.0 fixtures. |
| **Recursive / cyclic Pydantic models or `$ref` bombs** | Infinite recursion or massive memory blowup if `$ref` graphs are eagerly expanded. | Use lazy `$ref` traversal with active-stack cycle detection, memoization, and a hard recursion depth limit (emitting an `unknown` finding when exceeded). |
| **False positives causing alert fatigue** | Users mute or abandon SpecGuard. | Classify genuinely ambiguous cases as `unknown` (not `breaking` by default); include explicit assumptions; test negative fixtures rigorously. |
| **Path parameter renaming** | `/users/{id}` → `/users/{user_id}` may be treated naively as endpoint removed + endpoint added. | Match path templates structurally (`/users/{}`), then emit an `unknown` finding noting that HTTP routing is unaffected while generated clients may break. |
| **Scope creep in rule engine** | Trying to match `oasdiff`'s 800+ rules stalls MVP indefinitely. | Lock MVP to high-impact core rules; plan optional `oasdiff` adapter post-MVP if full RFC coverage is demanded. |
| **Baseline merge conflicts** | Committing a single `baseline.json` can cause frequent Git conflicts in busy teams. | Deterministic sorted JSON minimizes diff noise; post-MVP Git-ref comparison eliminates committed baselines for CI-first teams. |

---

## 7. Finalized Decisions & Remaining Uncertainties

### Finalized Before Phase 1
- **Python support:** 3.11+ (enables stdlib `tomllib`, `StrEnum`, and modern typing).
- **Optional FastAPI/Pydantic:** Installed only via `specguard[fastapi]` for local `--app` extraction; static `--spec` JSON comparison works standalone.
- **Internal data models:** Standard-library `dataclasses` initially (zero extra dependency).
- **OpenAPI target:** OpenAPI 3.1 primary, OpenAPI 3.0 best-effort.
- **MVP configuration:** `[tool.specguard]` in `pyproject.toml` only (standalone `.specguard.toml` deferred).
- **Default baseline path:** `.specguard/openapi.json`.
- **Failure-threshold semantics:** Explicit classification matching via `--fail-on` (no implied severity hierarchy).
- **Safe `$ref` handling:** Lazy, bounded traversal with cycle detection and memoization.

### Remaining Technical Uncertainties
1. **PyPI package name:** Confirm `specguard` is available on PyPI before Phase 6 release (if not, decide a fallback early).
2. **Exact recursion depth limit:** Pick a sensible default for bounded `$ref` traversal after testing against real deeply nested FastAPI schemas in Phase 3.
3. **Rule coverage vs. `oasdiff`:** Validate after MVP whether real users need an optional `oasdiff` adapter for obscure OpenAPI 3.1/3.2 keywords.
