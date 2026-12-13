import hashlib
import os
import secrets

import bcrypt
from fastapi import Form, Request
from app.errors import Problem

SECURE = os.getenv("DEVLOG_HTTPS") == "1"
TTL = 8 * 3600


def digest(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def password_hash(password: str) -> str:
    if len(password) < 8 or len(password.encode()) > 72 or not password.strip():
        raise ValueError("비밀번호는 8자 이상, UTF-8 기준 72바이트 이내로 입력하세요.")
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify(password, hashed):
    return len(password.encode()) <= 72 and bcrypt.checkpw(
        password.encode(), hashed.encode()
    )


def cookie(response, name, value, age=None):
    response.set_cookie(
        name, value, max_age=age, httponly=True, secure=SECURE, samesite="lax"
    )


def csrf_token(request: Request):
    # 세션이 바뀌면 이전 폼의 토큰도 만료된다.
    return digest(request.state.nonce + "." + request.cookies.get("sid", ""))


def check_csrf(request: Request, csrf: str = Form("")):
    if not secrets.compare_digest(csrf.encode(), csrf_token(request).encode()):
        raise Problem(403, "폼이 만료되었습니다. 페이지를 다시 열어 주세요.")
