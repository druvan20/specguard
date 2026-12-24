"""Demo FastAPI application — v1 baseline contract."""

from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="SpecGuard Demo API", version="1.0.0")


class User(BaseModel):
    id: int
    name: str
    email: str


@app.get("/users/{user_id}", response_model=User)
def get_user(user_id: int) -> User:
    return User(id=user_id, name="Alice", email="alice@example.com")
