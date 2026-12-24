# Security Policy

## Reporting a Vulnerability

If you discover a security issue in SpecGuard, please report it privately to the maintainers rather than opening a public GitHub issue.

Include:
- A clear description of the issue and its potential impact.
- Minimal reproduction steps or sample input.
- Affected SpecGuard and Python versions.

Maintainers will acknowledge reports and coordinate a fix before public disclosure.

## Security Model & Safe Usage

### Local Application Imports (`--app`)
Using `specguard snapshot --app module:app` or `specguard check --app module:app` imports the specified Python module and executes its top-level code (and calls `app.openapi()`).

- **Do not** run `--app` against untrusted pull requests or code in privileged CI jobs.
- Prefer **static specification mode** (`--spec openapi.json`) in untrusted or isolated CI environments; static mode requires no FastAPI import and executes zero application code.

### Untrusted OpenAPI Specifications
- SpecGuard parses OpenAPI documents as JSON only and never executes expressions embedded in schemas.
- Internal `$ref` traversal is **lazy and bounded** (`DEFAULT_MAX_REF_DEPTH = 32`) with active-stack cycle detection and memoization to protect against recursive models and unbounded schema expansion.
- Non-internal/external `$ref` pointers are never fetched over the network or read from the filesystem.
