# FastAPI Demo Example

This minimal example demonstrates catching a breaking API contract change between `app_v1.py` and `app_v2.py` (`email` removed from `User` response, `avatar_url` added).

Requires the optional FastAPI extra:

```bash
pip install "specguard[fastapi]"
```

Run from this directory (`examples/fastapi-demo/`):

```bash
# 1. Save v1 baseline
specguard snapshot --app app_v1:app

# 2. Check v2 against v1 baseline (exits 1 due to removed response field `email`)
specguard check --app app_v2:app

# 3. Output deterministic JSON report
specguard check --app app_v2:app --format json
```
