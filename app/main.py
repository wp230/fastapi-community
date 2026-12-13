from contextlib import asynccontextmanager
import secrets
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException
from sqlalchemy.exc import SQLAlchemyError
from app.auth.security import cookie
from app.database import ROOT, Base, engine
from app.routers import auth, posts
from app.routers.views import go, screen
from app.errors import Problem, LoginRequired


@asynccontextmanager
async def lifespan(app):
    Base.metadata.create_all(engine)
    yield
    engine.dispose()


app = FastAPI(
    title="DevLog Community",
    lifespan=lifespan,
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")
app.include_router(auth.router)
app.include_router(posts.router)


@app.middleware("http")
async def browser_session(request: Request, call_next):
    if request.url.path.startswith("/static/"):
        return await call_next(request)
    nonce = request.cookies.get("nonce")
    request.state.nonce = nonce or secrets.token_urlsafe(32)
    response = await call_next(request)
    if not nonce:
        cookie(response, "nonce", request.state.nonce)
    response.headers["Cache-Control"] = "no-store"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
    )
    return response


@app.exception_handler(LoginRequired)
async def need_login(request, exc):
    return go("/login?done=required")


@app.exception_handler(Problem)
async def problem(request, exc):
    return screen(request, "error", exc.status, message=exc.message)


@app.exception_handler(HTTPException)
async def http_error(request, exc):
    return screen(
        request,
        "error",
        exc.status_code,
        message="요청한 페이지를 찾을 수 없습니다."
        if exc.status_code == 404
        else "허용되지 않은 요청입니다.",
    )


@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    return screen(request, "error", 422, message="입력 형식을 확인해 주세요.")


@app.exception_handler(SQLAlchemyError)
async def database_error(request, exc):
    return screen(
        request,
        "error",
        503,
        message="데이터를 처리하지 못했습니다. 잠시 뒤 다시 시도해 주세요.",
    )
