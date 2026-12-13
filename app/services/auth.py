from datetime import timedelta
import re
import secrets
from sqlalchemy.exc import IntegrityError
from app.auth.security import digest, password_hash, verify, TTL
from app.models.post import User, LoginSession, now_kst
from app.repositories.accounts import Accounts


def register(repo: Accounts, username, nickname, password):
    name = username.strip().lower()
    if not re.fullmatch("[a-z0-9_]{3,24}", name):
        raise ValueError("아이디는 영문, 숫자, 밑줄로 3~24자까지 입력하세요.")
    if not 1 <= len(nickname.strip()) <= 16:
        raise ValueError("닉네임은 1~16자로 입력하세요.")
    user = User(
        username=name, nickname=nickname.strip(), password_hash=password_hash(password)
    )
    try:
        repo.register(user)
    except IntegrityError as exc:
        repo.db.rollback()
        raise ValueError("이미 사용 중인 아이디입니다.") from exc


def login(repo: Accounts, username, password, old):
    user = repo.named(username.strip().lower())
    if not user or not verify(password, user.password_hash):
        raise ValueError("아이디와 비밀번호를 확인해 주세요.")
    token = secrets.token_urlsafe(32)
    repo.replace_session(
        digest(old),
        LoginSession(
            user_id=user.id,
            token_hash=digest(token),
            expires_at=now_kst() + timedelta(seconds=TTL),
        ),
    )
    return token
