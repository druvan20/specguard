---
hide:
  - navigation
  - toc
---

<div class="sg-hero" markdown>

<span class="sg-eyebrow">Open Source &bull; MIT Licensed</span>

# Catch breaking API changes before they reach production.

<p class="sg-subtitle">
  A lightweight, FastAPI-first API contract compatibility checker. Extract OpenAPI snapshots, detect breaking changes with explicit assumptions, and gate pull requests locally or in CI/CD &mdash; no LLM, API key, or hosted service required.
</p>

<div class="sg-badges">
  <span class="sg-badge">Python 3.11+</span>
  <span class="sg-badge">FastAPI</span>
  <span class="sg-badge">OpenAPI 3.1</span>
  <span class="sg-badge">YAML 1.2 &amp; JSON</span>
  <span class="sg-badge">GitHub Actions</span>
</div>

```bash
pip install specguard-openapi
```

<div class="sg-actions">
  <a class="sg-btn sg-btn-primary" href="cli/">Get Started &rarr;</a>
  <a class="sg-btn sg-btn-secondary" href="https://github.com/druvan20/specguard" target="_blank" rel="noopener">GitHub Repository &#8599;</a>
</div>

</div>

<div class="sg-grid">
  <div class="sg-card">
    <p class="sg-card-title">Breaking change detection</p>
    <p>17 context-aware rules across paths, parameters, request bodies, responses, enums, nullability, and <code>additionalProperties</code>.</p>
  </div>
  <div class="sg-card">
    <p class="sg-card-title">CLI &amp; local first</p>
    <p>Works offline with deterministic JSON/YAML snapshots and <code>NO_COLOR</code>-friendly terminal reports.</p>
  </div>
  <div class="sg-card">
    <p class="sg-card-title">CI/CD ready</p>
    <p>Predictable exit codes (<code>0</code> / <code>1</code> / <code>2</code>), direct Git-ref comparison (<code>--baseline-ref</code>), and a reusable GitHub Action.</p>
  </div>
  <div class="sg-card">
    <p class="sg-card-title">Optional extras</p>
    <p>Static OpenAPI comparison runs standalone. Install <code>specguard-openapi[fastapi]</code> or <code>specguard-openapi[yaml]</code> only when needed.</p>
  </div>
</div>

## See it in action

Compare two versions of a FastAPI app (`app_v1:app` &rarr; `app_v2:app`) where `email` is removed from the response and `avatar_url` is added:

=== "v1 (Baseline)"

    ```python
    from fastapi import FastAPI
    from pydantic import BaseModel

    app = FastAPI()


    class User(BaseModel):
        id: int
        name: str
        email: str


    @app.get("/users/{user_id}", response_model=User)
    def get_user(user_id: int) -> User:
        return User(id=user_id, name="Alice", email="alice@example.com")
    ```

=== "v2 (Current)"

    ```python
    from fastapi import FastAPI
    from pydantic import BaseModel

    app = FastAPI()


    class User(BaseModel):
        id: int
        name: str
        avatar_url: str | None = None


    @app.get("/users/{user_id}", response_model=User)
    def get_user(user_id: int) -> User:
        return User(id=user_id, name="Alice")
    ```

=== "Run SpecGuard"

    ```bash
    specguard snapshot --app app_v1:app
    specguard check --app app_v2:app
    ```

```text
SpecGuard Contract Check
Baseline: .specguard/openapi.json
Current:  app:app_v2:app

[BREAKING] (1)
  - SG-SCHEMA-001 GET /users/{user_id} -> response[200][application/json].email
    Property removed in response schema at GET /users/{user_id} -> response[200][application/json].email.
    Assumption: Existing consumers may read or validate the presence of this response field.

[COMPATIBLE] (1)
  - SG-SCHEMA-003 GET /users/{user_id} -> response[200][application/json].avatar_url
    Property added to response schema at GET /users/{user_id} -> response[200][application/json].avatar_url.
    Assumption: Tolerant consumers ignore unknown response fields; strict validators using additionalProperties: false may break.

Summary: 1 breaking, 0 unknown, 1 compatible, 0 informational
Fail on: breaking
Result:  FAILED
```

## How SpecGuard works

Every check follows a deterministic, unidirectional pipeline with bounded `$ref` resolution:

```mermaid
flowchart LR
    A["Extract<br/>(FastAPI / JSON / YAML)"] --> B["Normalize<br/>($ref &amp; 3.1/3.0 nullable)"]
    B --> C["Compare<br/>(Paths, Ops, Schemas)"]
    C --> D["Classify<br/>(Rules &amp; Assumptions)"]
    D --> E["Report<br/>(Terminal / JSON / MD)"]
```

## Pull Request Workflow

Use the reusable GitHub Action with `--baseline-ref` to post compatibility summaries automatically:

```mermaid
flowchart LR
    PR["Pull Request"] --> ACT["SpecGuard Action"]
    BASE["origin/main baseline"] --> ACT
    ACT --> SUM["PR Job Summary<br/>(Markdown)"]
    ACT --> EXIT["Exit Code<br/>0 pass / 1 fail / 2 error"]
```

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

!!! tip "Explore further"
    Read the **[CLI Reference](cli.md)** for all commands and options, browse the **[Compatibility Rules Catalog](rules.md)** for every rule assumption, or inspect the **[Architecture](ARCHITECTURE.md)** to see how components fit together.
