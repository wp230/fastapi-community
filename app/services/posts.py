from app.auth.dependencies import require_owner
from app.errors import Problem
from app.models.post import Comment, Post, User
from app.repositories.posts import PostRepository

CATEGORIES = ("Python", "Backend", "Database", "Linux", "Git", "Algorithm", "기타")


class Community:
    def __init__(self, repo: PostRepository, user: User):
        self.repo = repo
        self.user = user

    def listing(self, q, category, page, scope, profile_id=None, visibility="all"):
        profile = None
        if scope == "mine":
            profile = self.user
        else:
            visibility = "public"
            if scope == "profile":
                profile = self.repo.get(User, profile_id)
                if not profile:
                    raise Problem()
        if visibility not in ("all", "public", "private") or category not in (
            "",
            *CATEGORIES,
        ):
            raise Problem(400, "검색 조건을 확인해 주세요.")
        rows, total, page, pages = self.repo.search(
            profile.id if profile else None, visibility, q.strip(), category, page
        )
        return dict(
            rows=rows,
            total=total,
            page=page,
            pages=pages,
            profile=profile,
            scope=scope,
            visibility=visibility,
            q=q,
            category=category,
        )

    def detail(self, number):
        post = self.repo.detail(number)
        if not post or (not post.public and post.author_id != self.user.id):
            raise Problem()
        return post

    def owned(self, number):
        post = self.detail(number)
        require_owner(post, self.user)
        return post

    def save(self, number, title, category, content):
        post = (
            self.owned(number) if number is not None else Post(author_id=self.user.id)
        )
        if not 1 <= len(title.strip()) <= 100:
            raise ValueError("제목을 1~100자로 입력해 주세요.")
        if not content.strip():
            raise ValueError("내용을 입력해 주세요.")
        if category not in CATEGORIES:
            raise ValueError("카테고리를 선택해 주세요.")
        post.title, post.category, post.content = (
            title.strip(),
            category,
            content.strip(),
        )
        return self.repo.save(post)

    def visibility(self, number, public):
        post = self.owned(number)
        post.public = public
        self.repo.save(post)

    def delete(self, number):
        self.repo.delete(self.owned(number))

    def comment(self, post_id, content, comment_id=None):
        self.repo.lock_for_comment()
        post = self.repo.get(Post, post_id)
        if not post or not post.public:
            raise Problem()
        if comment_id is None:
            row = Comment(author_id=self.user.id, post_id=post.id)
        else:
            row = self.repo.get(Comment, comment_id)
            if not row or row.post_id != post.id:
                raise Problem()
            require_owner(row, self.user)
        if content is None:
            self.repo.delete(row)
        else:
            if not 1 <= len(content.strip()) <= 1000:
                raise Problem(422, "댓글은 1~1,000자로 입력하세요.")
            row.content = content.strip()
            self.repo.save(row)
