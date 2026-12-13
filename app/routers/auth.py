from fastapi import APIRouter, Depends, Form, Request
from app.auth.dependencies import optional_user, DB, Member
from app.auth.security import check_csrf, cookie, TTL, digest
from app.repositories.accounts import Accounts
from app.services.auth import register, login
from app.routers.views import screen, go

router = APIRouter()


@router.get("/")
def home(request: Request, user=Depends(optional_user)):
    return go("/posts") if user else screen(request, "home")


@router.get("/signup")
@router.get("/login")
def form(request: Request, user=Depends(optional_user)):
    return (
        go("/posts")
        if user
        else screen(request, "auth", signup=request.url.path == "/signup")
    )


@router.post("/signup", dependencies=[Depends(check_csrf)])
def signup(
    request: Request,
    db: DB,
    username: str = Form(""),
    nickname: str = Form(""),
    password: str = Form(""),
    user=Depends(optional_user),
):
    if user:
        return go("/posts")
    try:
        register(Accounts(db), username, nickname, password)
    except ValueError as error:
        return screen(
            request,
            "auth",
            422,
            signup=True,
            error=str(error),
            username=username,
            nickname=nickname,
        )
    return go("/login?done=signup")


@router.post("/login", dependencies=[Depends(check_csrf)])
def signin(
    request: Request,
    db: DB,
    username: str = Form(""),
    password: str = Form(""),
    user=Depends(optional_user),
):
    if user:
        return go("/posts")
    try:
        token = login(Accounts(db), username, password, request.cookies.get("sid", ""))
    except ValueError as error:
        return screen(request, "auth", 401, error=str(error), username=username)
    response = go("/posts?done=login")
    cookie(response, "sid", token, TTL)
    return response


@router.post("/logout")
def logout(request: Request, db: DB, user: Member, checked=Depends(check_csrf)):
    Accounts(db).replace_session(digest(request.cookies["sid"]))
    response = go("/login?done=logout")
    response.delete_cookie("sid")
    return response
