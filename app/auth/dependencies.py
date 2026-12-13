from dataclasses import dataclass
from typing import Annotated
from fastapi import Depends, Request
from sqlalchemy.orm import Session
from app.auth.security import digest
from app.errors import LoginRequired, Problem
from app.models.post import User
from app.repositories.accounts import Accounts
from app.database import get_db

DB = Annotated[Session, Depends(get_db)]


@dataclass(frozen=True)
class Viewer:
    id: int
    username: str
    nickname: str


def optional_user(request: Request, db: DB):
    token = request.cookies.get("sid")
    user = Accounts(db).active(digest(token)) if token else None
    request.state.user = Viewer(user.id, user.username, user.nickname) if user else None
    return user


def current_user(user: User | None = Depends(optional_user)):
    if not user:
        raise LoginRequired
    return user


Member = Annotated[User, Depends(current_user)]


def require_owner(item, user):
    if item.author_id != user.id:
        raise Problem(403, "작성자만 변경할 수 있습니다.")
