"""Demo FastAPI application — v2 with intentional contract changes."""

from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="SpecGuard Demo API", version="2.0.0")


class User(BaseModel):
    id: int
    name: str
    avatar_url: str | None = None  # Additive optional response field


@app.get("/users/{user_id}", response_model=User)
def get_user(user_id: int) -> User:
    return User(id=user_id, name="Alice")
