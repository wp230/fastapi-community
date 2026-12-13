from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload, selectinload
from app.models.post import Post, User, Comment


class PostRepository:
    def __init__(self, db: Session):
        self.db = db

    def lock_for_comment(self):
        # 공개 범위 확인과 댓글 저장 사이에 글이 비공개로 바뀌지 않게 한다.
        self.db.connection().exec_driver_sql("BEGIN IMMEDIATE")

    def get(self, model, number):
        if not 0 < number < 2**63:
            return None
        return self.db.get(model, number)

    def search(self, author_id, visibility, q, category, page):
        stmt = select(Post).join(Post.author)
        if author_id:
            stmt = stmt.where(Post.author_id == author_id)
        if visibility != "all":
            stmt = stmt.where(Post.public == (visibility == "public"))
        if category:
            stmt = stmt.where(Post.category == category)
        if q:
            stmt = stmt.where(
                or_(
                    *(
                        field.contains(q, autoescape=True)
                        for field in (
                            Post.title,
                            Post.content,
                            User.nickname,
                            User.username,
                        )
                    )
                )
            )
        total = self.db.scalar(select(func.count()).select_from(stmt.subquery()))
        pages = max(1, (total + 9) // 10)
        current = max(1, min(page, pages))
        counts = (
            select(func.count(Comment.id))
            .where(Comment.post_id == Post.id)
            .correlate(Post)
            .scalar_subquery()
        )
        rows = self.db.execute(
            stmt.add_columns(counts)
            .options(joinedload(Post.author))
            .order_by(Post.created_at.desc(), Post.id.desc())
            .offset((current - 1) * 10)
            .limit(10)
        )
        return list(rows), total, current, pages

    def detail(self, number):
        if 0 < number < 2**63:
            return self.db.scalar(
                select(Post)
                .where(Post.id == number)
                .options(
                    joinedload(Post.author),
                    selectinload(Post.comments).joinedload(Comment.author),
                )
            )

    def save(self, row):
        self.db.add(row)
        self.db.commit()
        return row

    def delete(self, row):
        self.db.delete(row)
        self.db.commit()
