# Contributing to SpecGuard

Thank you for your interest in contributing to **SpecGuard**! SpecGuard is a small, FastAPI-first open-source tool that prioritizes accuracy, simplicity, deterministic behavior, and clear developer-friendly explanations.

## Local Development Setup

Requires Python **3.11+**.

```bash
python -m venv .venv
# Linux/macOS
source .venv/bin/activate
# Windows (PowerShell)
.\.venv\Scripts\Activate.ps1

python -m pip install --upgrade pip
pip install -e ".[dev,fastapi]"
```

To test static OpenAPI JSON comparison without FastAPI installed, omit the `fastapi` extra:

```bash
pip install -e ".[dev]"
```

## Running Checks

Before opening a pull request, make sure all local checks pass:

```bash
ruff check .
ruff format --check .
pytest -v
```

## Adding a Compatibility Rule

SpecGuard rules are modular and pure:

1. Add your rule metadata (`RuleInfo`) with a stable `SG-<AREA>-<NNN>` ID, description, and explicit `assumption` to the appropriate module under `src/specguard/rules/` (`operations.py`, `parameters.py`, or `schemas.py`).
2. Implement the evaluation branch returning `list[Finding]`, distinguishing `request` vs. `response` context where relevant.
3. Add positive, negative, and unchanged regression tests in `tests/unit/test_rules.py`.
4. Document the rule in `docs/rules.md`.

No changes are required in `cli.py`, `snapshot.py`, or `reporter.py`.

## Pull Request Guidelines

- Keep PRs focused on one clear change.
- Follow existing architecture and dependency discipline (avoid adding runtime dependencies without concrete justification).
- Write tests alongside behavior changes.
- Preserve deterministic output ordering and explicit `assumption` strings.
- Never silently change finalized decisions documented in `docs/ARCHITECTURE.md` without discussing them first.

## Reporting Bugs & Ideas

Open a GitHub issue with:
- SpecGuard version (`specguard --version`) and Python version.
- Minimal OpenAPI JSON snippet or FastAPI model reproducing the issue.
- Expected vs. actual classification or output.
