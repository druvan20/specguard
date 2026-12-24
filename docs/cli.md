# SpecGuard CLI Reference

SpecGuard provides three MVP commands: `init`, `snapshot`, and `check`.

## Global Options

| Option | Description |
| :--- | :--- |
| `--version` | Show the installed SpecGuard version and exit (`0`). |
| `--help` | Show command help and exit. |

## Configuration (`pyproject.toml`)

SpecGuard reads MVP configuration exclusively from `[tool.specguard]` in `pyproject.toml`:

```toml
[tool.specguard]
app = "app.main:app"
baseline = ".specguard/openapi.json"
fail_on = ["breaking"]
format = "terminal"
```

Precedence: **CLI flags > `[tool.specguard]` in `pyproject.toml` > built-in defaults**.

## Commands

### `specguard init`
Creates a `[tool.specguard]` section in `pyproject.toml`. Refuses to modify an existing `[tool.specguard]` section to avoid corrupting TOML.

```bash
specguard init --app app.main:app
specguard init --baseline .specguard/openapi.json --fail-on breaking,unknown
```

| Option | Default | Description |
| :--- | :--- | :--- |
| `--config` | `pyproject.toml` | Path to `pyproject.toml`. |
| `--app` | *(none)* | Optional FastAPI target (`module:app`). |
| `--baseline` | `.specguard/openapi.json` | Default baseline snapshot path. |
| `--fail-on` | `breaking` | Comma-separated classifications or `none`. |

### `specguard snapshot`
Extracts the current OpenAPI specification and saves a deterministic UTF-8 LF JSON baseline. Refuses to overwrite an existing baseline unless `--force` is provided.

```bash
specguard snapshot --app app.main:app
specguard snapshot --spec openapi.json --baseline .specguard/openapi.json --force
```

| Option | Description |
| :--- | :--- |
| `--app` | FastAPI application target (`module:app`) or zero-argument factory (`module:create_app` / `module:create_app()`). Requires `specguard[fastapi]`. |
| `--spec` | Static OpenAPI JSON or YAML file (YAML requires `specguard[yaml]`; JSON works standalone). |
| `--baseline` | Destination baseline OpenAPI JSON or YAML path (YAML requires `specguard[yaml]`). |
| `--config` | Path to `pyproject.toml`. |
| `--force` | Overwrite an existing baseline snapshot. |

### `specguard check`
Compares the current OpenAPI specification against the saved baseline, renders a report, and exits with a CI-friendly status code.

```bash
specguard check --app app.main:app
specguard check --spec openapi.json --format json --output report.json
specguard check --spec openapi.json --fail-on breaking,unknown
```

| Option | Description |
| :--- | :--- |
| `--app` | FastAPI application target (`module:app`) or zero-argument factory (`module:create_app` / `module:create_app()`). Requires `specguard[fastapi]`. |
| `--spec` | Static OpenAPI JSON or YAML file (YAML requires `specguard[yaml]`; JSON works standalone). |
| `--baseline` | Baseline OpenAPI JSON path. |
| `--baseline-ref` | Optional Git ref (e.g., `origin/main`, `HEAD`) to read the baseline from via `git show <ref>:<baseline>`. |
| `--format` | Output format: `terminal` (default), `json`, or `markdown`. |
| `--fail-on` | Comma-separated classifications to fail on (`breaking`, `unknown`, `compatible`, `informational`), or `none`. |
| `--output` | Write the report to a file path instead of stdout. |
| `--config` | Path to `pyproject.toml`. |

## Failure Semantics (`--fail-on`)

The four classifications (`breaking`, `compatible`, `informational`, `unknown`) are independent categories, **not** a linear severity hierarchy:

- Default (`breaking`): fails (`1`) if one or more `breaking` findings exist.
- `--fail-on unknown`: fails (`1`) only if one or more `unknown` findings exist.
- `--fail-on breaking,unknown`: fails (`1`) if either `breaking` or `unknown` findings exist.
- `--fail-on none`: never fails due to compatibility findings (exits `0` unless an operational error occurs).

## Exit Codes

| Exit Code | Meaning |
| :---: | :--- |
| `0` | Check passed (no findings matched `--fail-on`). |
| `1` | One or more findings matched `--fail-on`. |
| `2` | Operational, configuration, snapshot, or extraction error. |

## JSON Report Format (`schema_version: "1.0"`)

```json
{
  "baseline_source": ".specguard/openapi.json",
  "current_source": "openapi.json",
  "findings": [
    {
      "after": null,
      "assumption": "Existing consumers may read or validate the presence of this response field.",
      "before": true,
      "classification": "breaking",
      "context": "response",
      "location": "GET /items/{item_id} -> response[200][application/json].price",
      "message": "Property removed in response schema at GET /items/{item_id} -> response[200][application/json].price.",
      "rule_id": "SG-SCHEMA-001"
    }
  ],
  "schema_version": "1.0",
  "summary": {
    "counts": {
      "breaking": 1,
      "compatible": 0,
      "informational": 0,
      "unknown": 0
    },
    "fail_on": [
      "breaking"
    ],
    "passed": false
  }
}
```

## GitHub Actions Integration (`action.yml`)

SpecGuard provides a reusable composite GitHub Action at `action.yml`:

```yaml
- name: Check API contract compatibility
  uses: druvan20/specguard@main
  with:
    spec: openapi.json
    baseline: .specguard/openapi.json
    baseline-ref: origin/main
    format: markdown
    fail-on: breaking
    write-summary: "true"
```

When `format` is `markdown` and `write-summary` is `"true"`, the generated report is appended to `$GITHUB_STEP_SUMMARY`.
