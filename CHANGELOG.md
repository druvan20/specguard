# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.2.1] - 2026-12-24

### Fixed
- **PyPI README links & metadata:** Replaced relative documentation/license links in `README.md` with absolute URLs so every link works on PyPI, and added `[project.urls]` metadata in `pyproject.toml`.

## [0.2.0] - 2026-12-24

### Added
- **Union & composition diffs (`SG-SCHEMA-010`):** Deep comparison of `oneOf`, `anyOf`, and `allOf` branch sets (`union_branch_removed` → `breaking`; `union_branch_added` → `compatible` in request, `unknown` in response).
- **Validation constraints (`SG-SCHEMA-011`):** Context-aware detection of `minLength`, `maxLength`, `minimum`, `maximum`, `exclusiveMinimum`, `exclusiveMaximum`, and `pattern` tightening/relaxing.
- **Rule ignore config:** `[tool.specguard] ignore = [...]` support to suppress specific rule IDs.
- **Input size & JSON depth guards:** `DEFAULT_MAX_SPEC_BYTES` (10 MiB) and iterative `check_json_depth` (`DEFAULT_MAX_JSON_DEPTH = 128`) protecting against oversized specs and stack exhaustion.

## [0.1.1] - 2026-12-24

### Fixed
- **Path parameter rename pairing (`analyzer.py`):** Paired renamed `path` parameters via `path_param_rename_map` so renaming `/orders/{order_id}` → `/orders/{id}` emits only `SG-OP-003` (`unknown`) without spurious `SG-PARAM-002` / `SG-PARAM-001` breaking findings. Type and requiredness changes on renamed path parameters remain detected.

## [0.1.0] - 2026-12-24

### Added
- **Core models & errors (`models.py`):** Standard-library `dataclass` models (`SpecDocument`, `RuleInfo`, `Finding`, `CheckSummary`, `CheckResult`), non-hierarchical `Compatibility` `StrEnum` (`breaking`, `compatible`, `informational`, `unknown`), and `SpecGuardError` hierarchy.
- **Configuration (`config.py`):** Reads `[tool.specguard]` from `pyproject.toml` via stdlib `tomllib` with `CLI overrides > pyproject.toml > defaults` precedence and explicit `fail_on` classification-set parsing (`breaking`, `unknown`, `breaking,unknown`, `none`).
- **Extraction (`extractor.py`):** Validates OpenAPI 3.x documents (`3.1` primary, `3.0` best-effort), loads static JSON files with zero FastAPI dependency, and lazily imports optional `specguard[fastapi]` for `module:app`.
- **Snapshot management (`snapshot.py`):** Deterministic UTF-8 LF JSON baseline read/write (default: `.specguard/openapi.json`) with overwrite protection unless `--force` is passed.
- **Normalization & comparison (`analyzer.py`):** Lazy memoized `$ref` resolution with cycle detection and depth limit (`DEFAULT_MAX_REF_DEPTH = 32`), OpenAPI 3.1/3.0 nullable canonicalization, structural path-template matching, and deterministic diffing across paths, operations, parameters, request bodies, responses, and nested schemas.
- **Compatibility rules & classifier (`rules/`, `classifier.py`):** 17 documented context-aware rules (`SG-OP-001..005`, `SG-PARAM-001..003`, `SG-SCHEMA-001..009`), explicit `assumption` strings, deterministic display sorting, and non-hierarchical `fail_on` evaluation.
- **CLI & reporting (`cli.py`, `reporter.py`):** Typer CLI (`init`, `snapshot`, `check`, `--version`), `NO_COLOR`-friendly terminal output with text labels, deterministic JSON report (`schema_version = "1.0"`), and exit codes `0`, `1`, and `2`.
- **CI/CD & docs:** GitHub Actions CI matrix (Python `3.11`, `3.12`, `3.13`), PyPI release workflow (`release.yml`), `CONTRIBUTING.md`, `SECURITY.md`, `docs/cli.md`, `docs/rules.md`, and `examples/fastapi-demo/`.
