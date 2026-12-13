from typing import Annotated
from fastapi import APIRouter, Depends, Request, Form
from app.auth.dependencies import DB, Member
from app.auth.security import check_csrf
from app.repositories.posts import PostRepository
from app.services.posts import Community
from app.routers.views import screen, go

router = APIRouter()


def service(db: DB, user: Member):
    return Community(PostRepository(db), user)


Board = Annotated[Community, Depends(service)]
Checked = Annotated[None, Depends(check_csrf)]


@router.get("/posts")
def feed(
    request: Request, board: Board, q: str = "", category: str = "", page: int = 1
):
    return screen(request, "list", **board.listing(q, category, page, "feed"))


@router.get("/me")
def mine(
    request: Request,
    board: Board,
    q: str = "",
    category: str = "",
    page: int = 1,
    visibility: str = "all",
):
    return screen(
        request,
        "list",
        **board.listing(q, category, page, "mine", visibility=visibility),
    )


@router.get("/users/{uid:int}")
def profile(
    request: Request,
    board: Board,
    uid: int,
    q: str = "",
    category: str = "",
    page: int = 1,
):
    return screen(request, "list", **board.listing(q, category, page, "profile", uid))


@router.get("/posts/new")
def new(request: Request, board: Board):
    return screen(request, "form", post={})


@router.get("/posts/{pid:int}")
def detail(request: Request, board: Board, pid: int):
    return screen(request, "detail", post=board.detail(pid))


@router.get("/posts/{pid:int}/edit")
def edit(request: Request, board: Board, pid: int):
    return screen(request, "form", post=board.owned(pid))


def submit(request, board, pid, title, category, content):
    try:
        post = board.save(pid, title, category, content)
    except ValueError as error:
        return screen(
            request,
            "form",
            422,
            post=dict(id=pid, title=title, category=category, content=content),
            error=str(error),
        )
    return go(f"/posts/{post.id}?done=" + ("edited" if pid else "created"))


@router.post("/posts")
def create(
    request: Request,
    board: Board,
    checked: Checked,
    title: str = Form(""),
    category: str = Form(""),
    content: str = Form(""),
):
    return submit(request, board, None, title, category, content)


@router.post("/posts/{pid:int}/edit")
def update(
    request: Request,
    board: Board,
    checked: Checked,
    pid: int,
    title: str = Form(""),
    category: str = Form(""),
    content: str = Form(""),
):
    return submit(request, board, pid, title, category, content)


@router.post("/posts/{pid:int}/publish")
def publish(board: Board, checked: Checked, pid: int):
    board.visibility(pid, True)
    return go(f"/posts/{pid}?done=public")


@router.post("/posts/{pid:int}/private")
def hide(board: Board, checked: Checked, pid: int):
    board.visibility(pid, False)
    return go(f"/posts/{pid}?done=private")


@router.post("/posts/{pid:int}/delete")
def delete(board: Board, checked: Checked, pid: int):
    board.delete(pid)
    return go("/me?done=deleted")


@router.post("/posts/{pid:int}/comments")
def comment(board: Board, checked: Checked, pid: int, content: str = Form("")):
    board.comment(pid, content)
    return go(f"/posts/{pid}#comments")


@router.post("/posts/{pid:int}/comments/{cid:int}/edit")
def edit_comment(
    board: Board, checked: Checked, pid: int, cid: int, content: str = Form("")
):
    board.comment(pid, content, cid)
    return go(f"/posts/{pid}#comments")


@router.post("/posts/{pid:int}/comments/{cid:int}/delete")
def delete_comment(board: Board, checked: Checked, pid: int, cid: int):
    board.comment(pid, None, cid)
    return go(f"/posts/{pid}#comments")
