# SpecGuard — Requirements Specification

> **Status:** Draft (Phase 0). All requirements describe *planned* capabilities; none are implemented yet.

## 1. Scope Legend

- **MVP:** Required for the first public release (`v0.1.0`).
- **Post-MVP:** Planned for subsequent minor releases once the MVP foundation is proven.

---

## 2. Functional Requirements

### FR-01: OpenAPI Extraction
- **MVP:**
  - Extract an OpenAPI specification dictionary from a local FastAPI application using a module reference (e.g., `app.main:app`) via lazy import — **FastAPI is an optional dependency** (e.g., `specguard[fastapi]`).
  - Support reading a pre-generated OpenAPI JSON file directly (e.g., `--spec openapi.json`) **without requiring FastAPI to be installed**, so static OpenAPI comparison works standalone in any Python environment.
  - Validate that the extracted object is a mapping containing an `openapi` version field and basic structural keys (`paths` or `webhooks`).
  - Report clear, actionable errors for: FastAPI extra not installed when using `--app`, module not found, attribute not found, object is not a FastAPI app / lacks `.openapi()`, import-time exceptions, and invalid spec structure.
- **Post-MVP:**
  - Support FastAPI application factory callables (e.g., `app.main:create_app`).
  - Support YAML input files via an optional dependency or `PyYAML`.
  - Support extracting OpenAPI specs from a Git revision in CI.
  - Optional timeout / subprocess isolation mode for importing untrusted or side-effect-heavy apps.

### FR-02: Baseline Management
- **MVP:**
  - Save an extracted OpenAPI specification as a deterministic JSON baseline file (sorted keys, consistent indentation, trailing newline, UTF-8). Default path: `.specguard/openapi.json`.
  - Load an existing baseline JSON file and validate basic structure before comparison.
  - Refuse to silently overwrite an existing baseline unless explicitly confirmed (`--force` or explicit update command).
- **Post-MVP:**
  - Support YAML baseline output (`.yaml` / `.yml`) based on file extension or flag.
  - Include optional lightweight metadata (e.g., SpecGuard version, OpenAPI version, capture timestamp) in a sidecar or report rather than polluting the raw OpenAPI spec file itself.
  - Compare directly against a Git ref (e.g., `main`) without committing a baseline file.

> **Design Note:** Do **not** embed custom metadata keys into the saved baseline OpenAPI file unless using valid `x-` extension fields—and prefer keeping the baseline a clean, standard OpenAPI document so it remains interoperable with Swagger UI, Redoc, `oasdiff`, and client generators.

### FR-03: API Contract Comparison
- **MVP:**
  - Compare a current OpenAPI specification against a baseline specification.
  - Normalize both specs before diffing using **lazy, safe `$ref` traversal** (cycle detection, hard recursion depth limit, and memoization — never eagerly expanding every reference into a massive inline tree) and canonicalize OpenAPI 3.1 nullable unions where safe.
  - Identify added, removed, and modified elements across:
    - Paths (URL templates, including detecting path parameter renames as structurally equivalent HTTP routes but potentially breaking for generated clients).
    - HTTP methods (operations) on each path.
    - Parameters (`path`, `query`, `header`, `cookie`) — presence, `required` flag, type/schema.
    - Request bodies — content types, `required` flag, top-level and nested object properties.
    - Responses — status codes, content types, top-level and nested object properties.
    - Shared component schemas (`components.schemas`) referenced by operations.
- **Post-MVP:**
  - Webhooks (OpenAPI 3.1).
  - Security schemes and per-operation `security` requirements.
  - Response headers and callbacks.
  - Full JSON Schema 2020-12 keyword coverage (`oneOf`, `allOf`, `anyOf` complex compositions, `prefixItems`, `if/then/else`, `dependentRequired`).

### FR-04: Compatibility Analysis
- **MVP:**
  - Assign every detected change one of four **classifications** (these are distinct categories, **not** a linear severity hierarchy):
    - `breaking`: High confidence that existing consumers will fail (e.g., removed endpoint, removed response field, newly required request field, incompatible type change).
    - `compatible`: Backward-compatible under standard REST/JSON consumer assumptions (e.g., added endpoint, added optional request field, added response field when `additionalProperties` is not forbidden).
    - `informational`: Non-behavioral or documentation-only changes (e.g., summary, description, tags, `deprecated: true` flag).
    - `unknown`: Context-dependent changes where static analysis cannot guarantee safety without knowing consumer behavior (e.g., adding a value to a *response* enum, renaming a path parameter used by generated clients, hitting a `$ref` recursion limit, or complex `oneOf`/`anyOf` restructuring).
  - Provide a stable rule ID (e.g., `SG-OP-001`), JSON/OpenAPI location path, baseline value, current value, a concise developer-friendly explanation, and the **explicit assumption(s)** behind each classification.
  - **Context-aware examples and assumptions:**
    - Adding an optional request field → `compatible` (*assumption: existing clients omitting the field remain valid because the server treats it as optional / applies a default*).
    - Removing a response field → `breaking` (*assumption: consumers may read or validate the presence of the field*).
    - Adding a response enum value → `unknown` (*assumption: tolerant consumers handle unknown values, while clients using exhaustive switches or strict enum validation may fail*).
    - Renaming a path parameter (`/users/{id}` → `/users/{user_id}`) → `unknown` (*assumption: HTTP routing treats both templates identically, but generated SDKs and OpenAPI-bound clients often bind parameter names*).
    - `additionalProperties` changes (e.g., adding `additionalProperties: false` on a request/response schema, or adding a response field when `additionalProperties: false` is set) → `breaking` or `unknown` depending on context (*assumption: OpenAPI omits `additionalProperties` by default, meaning extra properties are allowed; tightening to `false` rejects previously accepted payloads, while adding a response field under strict `additionalProperties: false` clients breaks validation*).
  - **Explicit `--fail-on` behavior (no implied severity ordering):**
    - `--fail-on` specifies which classification(s) trigger exit code `1` (default: `breaking`).
    - Passing `--fail-on unknown` means **fail if any `unknown` finding is present** — it should not silently assume `unknown` is "above" or "below" `breaking`.
    - Multiple classifications may be specified explicitly (e.g., `--fail-on breaking --fail-on unknown`, or a comma-separated list like `--fail-on breaking,unknown`), plus `--fail-on none` to always exit `0` when no operational errors occur.
- **Post-MVP:**
  - Configurable rule overrides (`ignore`, `downgrade`, `upgrade`) via `pyproject.toml`.
  - Strictness profiles (e.g., `default` vs. `strict` where added response enum values or added response fields under strict clients are flagged).
  - Inline deprecation-window awareness (e.g., warning when removing a previously deprecated endpoint vs. an active one).

### FR-05: FastAPI & Pydantic Awareness
- **MVP (incremental core):**
  - Handle **OpenAPI 3.1.0** as the primary target (generated by FastAPI 0.100+ and Pydantic v2, specifically `anyOf: [{"type": "T"}, {"type": "null"}]`), with best-effort support for **OpenAPI 3.0** (`nullable: true`).
  - Distinguish **request context** vs. **response context** (e.g., a field becoming required in a request is breaking; a field becoming required in a response is generally compatible).
  - Detect required vs. optional property changes using the schema's `required` array.
  - Detect enum value additions and removals (context-sensitive).
  - Handle nested Pydantic models and `$ref` pointers, including safe cycle detection for self-referential models.
- **Post-MVP:**
  - Recognize Pydantic default-value changes and `default_factory` implications where visible in OpenAPI.
  - Detect `extra="forbid"` (`additionalProperties: false`) impact on response additions.
  - Support FastAPI `response_model` vs. raw return type annotations heuristics.
  - Optional AST or runtime inspection bridge for FastAPI-specific metadata not emitted in OpenAPI (only if validated as high value and safe).

### FR-06: Reporting
- **MVP:**
  - **Terminal reporter:** Clean, scannable summary grouped by classification (`breaking`, `unknown`, `compatible`, `informational`), with rule ID, path/method, location, and concise explanation. Respects `NO_COLOR` / non-TTY environments.
  - **JSON reporter:** Stable, versioned, machine-readable JSON schema suitable for CI scripts, PR bots, and future tooling.
- **Post-MVP:**
  - **Markdown reporter:** Formatted report designed for GitHub Pull Request comments and job summaries.
  - Filtering flags (e.g., `--only breaking`, `--hide-informational`).

### FR-07: CLI Interface (Refined)

#### Critique of Initial Proposal
The initial prompt proposed: `init`, `check`, `report`, `info`.
- **Issue 1 (`init` vs. updating baselines):** Users need a clear, repeatable command to *update* their baseline after an intentional breaking change (e.g., a major version bump) without re-running `init` and overwriting configuration.
- **Issue 2 (`report` overlap):** Having both `check` and `report` in the MVP creates redundant command surfaces that run the same comparison.

#### Refined Command Set

| Command | MVP? | Purpose |
| :--- | :---: | :--- |
| `specguard init` | **MVP** | Create initial `[tool.specguard]` configuration in `pyproject.toml` and optionally capture the first baseline. |
| `specguard snapshot` | **MVP** | Extract the current OpenAPI spec and save/update the baseline file. Explicit, scriptable, safe. |
| `specguard check` | **MVP** | Compare current spec against baseline, output findings (`--format terminal\|json`), and exit with CI-friendly status codes. |
| `specguard info` | Post-MVP (optional in late MVP) | Print diagnostic info: SpecGuard version, Python/FastAPI/Pydantic versions, resolved config, and baseline path/status. |
| `specguard report` | Post-MVP | Render a previously generated JSON check result into Markdown/HTML without re-running extraction or comparison. |

### FR-08: CI/CD Integration
- **MVP:**
  - Return deterministic, documented exit codes:
    - `0` — Check passed (no findings matched the configured `--fail-on` classification set).
    - `1` — Compatibility failure (one or more findings matched the configured `--fail-on` classification set; default: `breaking`).
    - `2` — Operational/configuration/extraction error (invalid CLI args, missing baseline, FastAPI not installed for `--app`, app import failure, malformed spec).
  - Support non-interactive execution (no prompts when running in CI or non-TTY).
- **Post-MVP:**
  - Reusable GitHub Action (composite action or published marketplace action).
  - Automated PR comment posting with Markdown diff summary.
  - Baseline comparison against target Git branch (`origin/main`) in CI.

---

## 3. Non-Functional Requirements

| Category | Requirement | Verification Approach |
| :--- | :--- | :--- |
| **Performance** | Handle typical FastAPI service specs (dozens to low hundreds of endpoints) interactively in local development and CI without noticeable lag. Do not optimize prematurely before profiling real specs. | Benchmark test on a synthetic multi-hundred-endpoint FastAPI fixture once Phase 3 exists; avoid O(N²) full-tree scans. |
| **Reliability & Determinism** | Identical baseline + current inputs must always produce byte-for-byte identical JSON reports (excluding explicit runtime timestamps if added later) and identical finding ordering. | Snapshot/golden-file tests running repeated comparisons with shuffled dict key order. |
| **Accuracy** | Minimize both false positives (alert fatigue causes developers to disable the tool) and false negatives (missed real breaks erode trust). Prefer `unknown` over guessing when context is missing. | Curated positive, negative, and edge-case test fixtures covering FastAPI/Pydantic v2 patterns. |
| **Maintainability** | Clean, typed Python 3.11+ code following Ruff linting/formatting rules. Small, cohesive modules with shallow abstractions. | CI runs Ruff, type checking (e.g., mypy or pyright once configured), and pytest. |
| **Extensibility** | Adding a new compatibility rule must require creating/registering a single rule function or class without modifying CLI, reporter, or snapshot code. | Documented rule interface and contract tests. |
| **Usability** | Installable via `pip install specguard` (or `uv`) with zero external binary prerequisites in MVP. Helpful error messages with next-step hints. | End-to-end CLI tests and quickstart walkthrough in documentation. |
| **Security** | Clearly warn users that importing a local FastAPI app executes Python code. Never evaluate arbitrary expressions from config or spec files (`yaml.safe_load` only when YAML is added). Handle untrusted specs safely with lazy `$ref` traversal, cycle detection, and a hard recursion depth limit (never eagerly expand `$ref` graphs). | Unit tests for cyclic, mutually recursive, and deeply nested `$ref` specs; documented `--spec` static mode for untrusted contexts. |
| **Portability** | Work consistently on Linux, macOS, and Windows (including path normalization and UTF-8 encoding). | GitHub Actions test matrix across OSes and supported Python versions. |
| **Testing** | Meaningful unit tests for normalization, diffing, rules, and classification; integration tests against real minimal FastAPI apps; CLI invocation tests. | pytest suite run automatically in CI. No vanity coverage chasing over critical-path quality. |
| **Documentation** | Clear README, installation/quickstart, CLI reference, rule catalog (with examples of breaking vs. compatible changes), and contribution guide. | Docs reviewed alongside feature PRs; MkDocs build check in CI once enabled. |
| **Accessibility** | Terminal output must remain legible without color (`NO_COLOR` support), avoid relying solely on color to convey severity (use text labels like `[BREAKING]`), and explain jargon briefly. | Plain-text output tests verifying severity labels and clear wording. |
