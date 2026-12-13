from datetime import datetime, timedelta, timezone

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def now_kst() -> datetime:
    return datetime.now(timezone(timedelta(hours=9))).replace(tzinfo=None)


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(unique=True)
    nickname: Mapped[str]
    password_hash: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(default=now_kst)
    # 회원 삭제로 다른 사람과 나눈 기록이 사라지지 않도록 글과 댓글이 있으면 삭제를 제한한다.
    posts: Mapped[list["Post"]] = relationship(
        back_populates="author", passive_deletes="all"
    )
    comments: Mapped[list["Comment"]] = relationship(
        back_populates="author", passive_deletes="all"
    )
    # 회원 없이는 유효하지 않은 세션은 함께 제거한다.
    sessions: Mapped[list["LoginSession"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class LoginSession(Base):
    __tablename__ = "sessions"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    token_hash: Mapped[str] = mapped_column(unique=True)
    expires_at: Mapped[datetime]
    user: Mapped[User] = relationship(back_populates="sessions")


class Post(Base):
    __tablename__ = "posts"
    __table_args__ = {"sqlite_autoincrement": True}
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(100))
    content: Mapped[str]
    category: Mapped[str] = mapped_column(String(30))
    public: Mapped[bool] = mapped_column(default=False)
    author_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), index=True
    )
    author: Mapped[User] = relationship(back_populates="posts")
    created_at: Mapped[datetime] = mapped_column(default=now_kst)
    updated_at: Mapped[datetime] = mapped_column(default=now_kst, onupdate=now_kst)
    # 댓글은 해당 글 안에서만 의미가 있어 글을 지울 때 같이 제거한다.
    comments: Mapped[list["Comment"]] = relationship(
        back_populates="post",
        cascade="all, delete-orphan",
        order_by="Comment.id",
        passive_deletes=True,
    )


class Comment(Base):
    __tablename__ = "comments"
    __table_args__ = {"sqlite_autoincrement": True}
    id: Mapped[int] = mapped_column(primary_key=True)
    author_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    post_id: Mapped[int] = mapped_column(
        ForeignKey("posts.id", ondelete="CASCADE"), index=True
    )
    author: Mapped[User] = relationship(back_populates="comments")
    post: Mapped[Post] = relationship(back_populates="comments")
    content: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(default=now_kst)
    updated_at: Mapped[datetime] = mapped_column(default=now_kst, onupdate=now_kst)
