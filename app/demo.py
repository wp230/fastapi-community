"""빈 커뮤니티에서만 실행하는 선택형 데모."""

from datetime import timedelta
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.database import engine, Base
from app.models.post import Post, now_kst

EXAMPLES = [
    (
        "Backend",
        "새로고침해도 글이 두 번 올라가지 않는 이유",
        "FastAPI에서 303 리다이렉트로 폼 재전송을 막는 과정을 확인했다.\n\n등록 버튼을 누르면 브라우저가 POST 요청을 보낸다. 저장이 끝나면 서버는 새 글 주소를 Location 헤더에 담아 303으로 응답한다.\n\n브라우저는 그 주소로 GET을 보낸다. 개발자 도구에서 네트워크 기록을 유지한 채 새로고침했더니 상세 조회 요청만 한 번 더 남았다.",
    ),
    (
        "Python",
        "제너레이터로 큰 파일을 한 줄씩 읽기",
        "yield로 거래 내역을 읽고 원하는 건수에 도달하면 순회를 멈췄다.",
    ),
    (
        "Database",
        "SQLite에서 인덱스가 쓰이는 순간",
        "EXPLAIN QUERY PLAN으로 전체 테이블 순회와 인덱스 검색을 비교했다.",
    ),
    (
        "Git",
        "브랜치를 합칠 때 충돌을 해결하는 순서",
        "두 브랜치에서 같은 줄을 수정한 뒤 병합하고 변경 이력을 살펴봤다.",
    ),
    (
        "Linux",
        "프로세스가 살아 있는데 응답이 없다면",
        "스레드별 대기 지점과 마지막 로그를 함께 보며 교착 상태를 추적했다.",
    ),
    (
        "Algorithm",
        "최소 힙으로 만료 시간 관리하기",
        "만료 시간이 가장 빠른 키를 루트에 두고 필요한 만큼만 꺼냈다.",
    ),
]


def seed():
    from app.auth.security import password_hash
    from app.models.post import User, Comment

    Base.metadata.create_all(engine)
    with Session(engine) as db:
        if db.scalar(select(User.id).limit(1)):
            print("가입된 회원이 있어 예시를 추가하지 않습니다.")
            return
        a, b = [
            User(
                username=name, nickname=nick, password_hash=password_hash("Devlog!2026")
            )
            for name, nick in (("minsu", "민수"), ("yuna", "유나"))
        ]
        for i, (category, title, content) in enumerate(EXAMPLES):
            date = now_kst() - timedelta(days=i)
            post = Post(
                author=a if i % 2 == 0 else b,
                public=i != 4,
                category=category,
                title=title,
                content=content,
                created_at=date,
                updated_at=date,
            )
            db.add(post)
            if not i:
                post.comments.append(
                    Comment(
                        author=b,
                        content="개발자 도구에서 303 다음에 GET이 오는 걸 확인했어요.",
                    )
                )
        db.commit()


if __name__ == "__main__":
    seed()
