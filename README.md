<p align="center"><img src="app/static/logo.svg" width="80" alt="DevLog"></p>
<h1 align="center">DevLog Community</h1>

<p align="center">
<strong>개인 개발 노트를 회원에게 공개하고 댓글로 해결 방법을 나누는 게시판</strong><br>
새 글은 나만 볼 수 있습니다. 공유할 준비가 되면 공개 범위를 바꿔 보세요.<br>
<sub>Codyssey · 데이터베이스와 백엔드 · 인증과 연관관계</sub>
</p>
<p align="center">
  <img src="https://img.shields.io/badge/Python_3.10+-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white" alt="FastAPI">
  <img src="https://img.shields.io/badge/Jinja2-B41717?style=flat-square&logo=jinja&logoColor=white" alt="Jinja2">
  <img src="https://img.shields.io/badge/SQLAlchemy-D71F00?style=flat-square&logo=sqlalchemy&logoColor=white" alt="SQLAlchemy">
  <img src="https://img.shields.io/badge/SQLite-003B57?style=flat-square&logo=sqlite&logoColor=white" alt="SQLite">
<img src="https://img.shields.io/badge/bcrypt-243356?style=flat-square" alt="bcrypt"></p>

<p align="center">
<a href="#서비스-소개">서비스 소개</a> · <a href="#시나리오">시나리오</a> · <a href="#화면">화면</a> · <a href="#실행-방법">실행 방법</a> · <a href="#테스트-계정">테스트 계정</a> · <a href="#시스템-아키텍처">구성도</a> · <a href="#접근-정책">접근 정책</a> · <a href="#검증">검증</a>
</p>

---

## 서비스 소개

[이전 미션 DevLog](https://github.com/wp230/fastapi-board)에서 만든 개인 게시판에 회원과 댓글, 공개 범위를 추가했습니다. 이 서비스에서 **공개**는 로그인한 모든 회원에게 보인다는 뜻입니다.

| 화면 | 할 수 있는 일 |
|---|---|
| 커뮤니티 | 공개 글을 최신순으로 10건씩 읽고 제목·본문·아이디·닉네임과 카테고리로 검색 |
| 내 기록 | 내가 쓴 글을 전체·공개·비공개로 필터링하고 작성·수정·삭제 |
| 공개 프로필 | 글이나 댓글의 작성자 이름을 눌러 해당 회원이 공개한 글 확인 |
| 상세 | 글 작성자는 공개 범위를 변경하고 회원은 공개된 글에서 자기 댓글을 관리 |

## 시나리오

민수가 개발 기록을 작성하고 유나와 해결 방법을 나누는 과정을 따라갑니다. 각 장면에서 **US**는 사용자의 행동을, **SS**는 그때 서버가 처리하는 일을 보여 줍니다.

SS에서 평행사변형은 입출력, 마름모는 조건 판단, 문서 모양은 브라우저 화면입니다. 원통은 같은 SQLite 데이터베이스에서 읽거나 쓰는 테이블을 나타냅니다.

| 장면 | 사용자 | 시스템 |
|---|---|---|
| 첫 방문과 로그인 | [US-01](#us-01) | [SS-01](#ss-01) |
| 개인 기록 작성과 수정 | [US-02](#us-02) | [SS-03](#ss-03) |
| 기록 공유와 댓글 | [US-03](#us-03) | [SS-02](#ss-02) |
| 검색과 프로필 탐색 | [US-04](#us-04) | [SS-05](#ss-05) |
| 공유 중단과 재공개 | [US-05](#us-05) | [SS-04](#ss-04) |
| 공통 오류 처리 | 모든 장면 | [SS-06](#ss-06) |

### 첫 방문과 로그인

민수는 처음 방문해 가입합니다. 이미 [테스트 계정](#테스트-계정)을 만들었다면 가입을 건너뛰고 바로 로그인할 수 있습니다.

#### US-01

![민수가 처음 커뮤니티에 들어가기까지](docs/diagrams/us-01.png)

[SS-01](#ss-01) · [draw.io 원본](docs/diagrams/us-01.drawio)

#### SS-01

![로그인 요청에서 세션 만료까지](docs/diagrams/ss-01.png)

[US-01](#us-01) · [draw.io 원본](docs/diagrams/ss-01.drawio)

가입할 때는 비밀번호를 bcrypt로 해싱합니다. 로그인하면 서버는 세션 토큰의 해시를 저장하고 브라우저에 원본 토큰을 쿠키로 보냅니다. [구현 코드](app/services/auth.py)

### 개인 기록 작성과 수정

민수는 새로고침할 때 글이 두 번 등록되는 문제를 Backend 카테고리에 기록합니다. 저장한 글은 아직 민수만 볼 수 있습니다.

#### US-02

![민수가 새로고침 문제를 기록하고 수정하는 과정](docs/diagrams/us-02.png)

[SS-03](#ss-03) · [SS-02](#ss-02) · [draw.io 원본](docs/diagrams/us-02.drawio)

#### SS-03

![새 글과 수정한 글을 저장하는 과정](docs/diagrams/ss-03.png)

[US-02](#us-02) · [US-03](#us-03) · [draw.io 원본](docs/diagrams/ss-03.drawio)

새 글에는 로그인한 회원의 ID를 연결하고, 수정할 때는 작성자를 확인합니다. 저장 후에는 상세 페이지로 이동하므로 새로고침해도 글이 다시 등록되지 않습니다. [구현 코드](app/routers/posts.py)

### 기록 공유와 댓글

유나는 민수가 보낸 주소를 열어도 글을 볼 수 없습니다. 민수가 **공개하기**를 누른 뒤 같은 주소를 새로고침하고, 댓글로 303 리다이렉트를 제안합니다.

#### US-03

![유나가 민수의 기록에 해결 방법을 남기는 과정](docs/diagrams/us-03.png)

[SS-02](#ss-02) · [SS-03](#ss-03) · [SS-04](#ss-04) · [draw.io 원본](docs/diagrams/us-03.drawio)

#### SS-02

![유나가 글을 열고 댓글을 남길 때의 접근 검사](docs/diagrams/ss-02.png)

[US-03](#us-03) · [US-02](#us-02) · [US-05](#us-05) · [draw.io 원본](docs/diagrams/ss-02.drawio)

댓글을 쓰는 동안 민수가 글을 숨길 수도 있습니다. 서버는 SQLite 쓰기 잠금을 얻은 뒤 공개 여부를 다시 확인합니다. 다른 회원의 댓글을 수정하거나 삭제하려 하면 403으로 거부합니다. [구현 코드](app/services/posts.py)

### 검색과 프로필 탐색

유나는 커뮤니티에서 **새로고침**을 검색하고 Backend로 범위를 좁힙니다. 글에서 작성자 이름을 눌러 그 회원이 공유한 다른 기록을 읽습니다.

#### US-04

![유나가 비슷한 문제를 다룬 글을 찾는 과정](docs/diagrams/us-04.png)

[SS-05](#ss-05) · [draw.io 원본](docs/diagrams/us-04.drawio)

#### SS-05

![검색 결과와 프로필에 공개 글만 표시하기](docs/diagrams/ss-05.png)

[US-04](#us-04) · [draw.io 원본](docs/diagrams/ss-05.drawio)

커뮤니티와 프로필에서는 공개 조건을 먼저 적용합니다. 제목·본문·아이디·닉네임을 검색한 뒤 결과 수를 계산하고 최신순으로 10건씩 보여 줍니다. [구현 코드](app/repositories/posts.py)

### 공유 중단과 재공개

민수가 **비공개로 전환**을 누르면 유나는 기존 주소로도 글을 볼 수 없습니다. 다시 공개하면 유나의 댓글도 돌아옵니다.

#### US-05

![민수가 글을 숨긴 뒤 다시 공개하거나 삭제하는 과정](docs/diagrams/us-05.png)

[SS-04](#ss-04) · [SS-02](#ss-02) · [draw.io 원본](docs/diagrams/us-05.drawio)

#### SS-04

![공개 범위 변경과 글 삭제가 댓글에 미치는 영향](docs/diagrams/ss-04.png)

[US-05](#us-05) · [US-03](#us-03) · [draw.io 원본](docs/diagrams/ss-04.drawio)

비공개 전환은 글의 공개 여부만 바꾸고 댓글을 보존합니다. 댓글 생성·수정·삭제는 글이 공개된 동안만 가능합니다. 글을 삭제하면 연결된 댓글도 함께 삭제됩니다. [구현 코드](app/models/post.py)

### 공통 오류 처리

민수가 글을 수정하는 상황을 예로 들어, 폼이 만료되거나 저장 도중 DB 오류가 발생했을 때의 응답을 비교합니다.

#### SS-06

![요청이 실패했을 때 원본과 입력값 보호하기](docs/diagrams/ss-06.png)

[US-01](#us-01) · [US-02](#us-02) · [US-03](#us-03) · [US-04](#us-04) · [US-05](#us-05) · [draw.io 원본](docs/diagrams/ss-06.drawio)

입력값 검증에 실패하면 수정 폼에 작성한 내용을 유지합니다. DB 오류로 커밋에 실패하면 세션이 닫히면서 미완료 변경이 롤백되고 [전역 예외 처리기](app/main.py)가 503 안내 화면을 반환합니다.

## 화면

![로그인한 회원의 커뮤니티](docs/screenshots/list.png)

<table>
<tr><th>첫 방문</th><th>로그인</th></tr>
<tr><td width="50%"><img src="docs/screenshots/home.png" alt="공개 홈"></td><td><img src="docs/screenshots/login.png" alt="로그인 폼"></td></tr>
<tr><th>회원가입</th><th>내 기록</th></tr>
<tr><td><img src="docs/screenshots/signup.png" alt="회원가입 폼"></td><td><img src="docs/screenshots/mine.png" alt="내 기록과 공개 범위"></td></tr>
<tr><th>글과 댓글</th><th>회원 프로필</th></tr>
<tr><td><img src="docs/screenshots/detail.png" alt="공개 글과 댓글"></td><td><img src="docs/screenshots/profile.png" alt="회원의 공개 기록"></td></tr>
</table>

<details><summary>작성 · 수정 · 모바일 화면</summary>
<img src="docs/screenshots/new.png" alt="새 기록" width="48%">
<img src="docs/screenshots/form.png" alt="기록 수정" width="48%">
<img src="docs/screenshots/mobile.png" alt="모바일 피드" width="320">
</details>

## 실행 방법

Python 3.10 이상과 비공개 저장소 읽기 권한이 필요합니다.

~~~sh
git clone https://github.com/wp230/fastapi-community.git
cd fastapi-community
python -m venv .venv
~~~

PowerShell에서 `.\.venv\Scripts\Activate.ps1`, Bash에서 `source .venv/bin/activate`로 가상환경을 활성화합니다.

~~~sh
python -m pip install -r requirements.txt
python -m app.demo
python -m uvicorn app.main:app --host 127.0.0.1 --port 8001
~~~

[localhost:8001](http://localhost:8001)에서 시작합니다. 종료는 Ctrl+C입니다. 기본 파일은 프로젝트 루트의 `community.db`입니다. 이전 게시판 DB와 분리되어 있습니다. 별도 DB를 쓰려면 예시 생성과 서버 실행 전에 환경변수 `DEVLOG_DB`에 같은 새 파일 경로를 지정하세요.

## 테스트 계정

`python -m app.demo`는 회원이 없는 DB에 아래 두 계정과 글 6개, 댓글 1개를 만듭니다. 이미 회원이 있으면 아무것도 추가하지 않습니다. 직접 회원가입만 이용하려면 이 명령을 건너뛰세요.

| ID | PW | 닉네임 | 확인할 기능 |
|---|---|---|---|
| `minsu` | `Devlog!2026` | 민수 | 글 작성, 공개 전환, 삭제 |
| `yuna` | `Devlog!2026` | 유나 | 다른 회원의 글 조회, 댓글 작성 |

아이디는 DB에 저장하고 비밀번호는 bcrypt로 해싱합니다. 위 정보는 로컬 실습 전용이며 실제 서비스에 사용하면 안 됩니다.

### 두 계정으로 확인하기

1. 일반 창에서 민수로 로그인하고 새 기록을 저장합니다. 상세 화면의 **비공개** 표시와 주소를 확인합니다.
2. 시크릿 창에서 유나로 로그인하고 같은 주소를 엽니다. 글을 찾을 수 없다는 안내가 나옵니다.
3. 민수가 **공개하기**를 누르면 유나가 새로고침해서 글을 읽고 댓글을 쓸 수 있습니다.
4. 민수가 **비공개로 전환**을 누르면 글과 댓글이 유나에게 보이지 않습니다. 다시 공개하면 기존 댓글도 돌아옵니다.
5. 민수가 글을 삭제하면 댓글도 삭제됩니다. 오른쪽 위 회원 메뉴에서 로그아웃한 뒤 내 기록에 접근하면 로그인 화면으로 이동합니다.

## 시스템 아키텍처

<picture>
<source media="(prefers-color-scheme: dark)" srcset="docs/diagrams/stack-dark.png">
<img src="docs/diagrams/stack.png" width="100%" alt="FastAPI가 세션을 확인하고 서비스가 권한을 검사한 뒤 SQLAlchemy를 통해 SQLite에 저장합니다.">
</picture>

[stack-diagram](https://github.com/caru-ini/stack-diagram)으로 제작했습니다. 아이콘 출처는 SVGL과 Devicon입니다.

| 계층 | 코드와 책임 |
|---|---|
| 인증·인가 | [auth](app/auth)에서 세션 확인, 비밀번호 검증, 작성자 비교, 폼의 CSRF 토큰 검증 |
| 요청·응답 | [routers](app/routers)에서 Form 입력을 받아 서비스 호출 후 303 이동 또는 [Jinja2 화면](app/templates) 렌더링 |
| 비즈니스 로직 | [services](app/services)에서 회원가입, 로그인, 공개 범위 변경, 글과 댓글 소유권 검사 |
| 저장소 | [repositories](app/repositories)에서 SQLAlchemy 조회 및 변경, 검색과 페이지 처리 |
| 데이터 | [models](app/models/post.py)에서 연관관계와 삭제 정책 정의. [database.py](app/database.py)에서 요청별 세션과 SQLite 외래키 설정 |

### 연관관계

~~~mermaid
erDiagram
    User ||--o{ Post : writes
    User ||--o{ Comment : writes
    Post ||--o{ Comment : contains
    User ||--o{ LoginSession : opens
    User {
        int id PK
        string username UK
        string nickname
        string password_hash
    }
    Post {
        int id PK
        int author_id FK
        string title
        boolean public
    }
    Comment {
        int id PK
        int post_id FK
        int author_id FK
        string content
    }
    LoginSession {
        int id PK
        int user_id FK
        string token_hash UK
        datetime expires_at
    }
~~~

네 관계 모두 `relationship`과 `back_populates`로 양쪽에서 접근합니다. 상세 화면은 `post.author`, `post.comments`, `comment.author`를 사용합니다. 글 삭제 시 소속 댓글을 함께 제거합니다. 회원 삭제는 글이나 댓글이 남아 있으면 외래키로 제한하고, 회원이 삭제되면 세션을 제거합니다. 회원 탈퇴 화면은 제공하지 않습니다.

### 인증과 인가

브라우저 중심의 SSR 서비스이고 로그아웃 시 기존 쿠키를 바로 무효화해야 하므로 서버 세션을 선택했습니다. 쿠키에는 무작위 토큰, DB에는 토큰의 SHA-256 해시와 8시간 만료 시각을 저장합니다. 쿠키에는 HttpOnly와 SameSite=Lax를 설정합니다. HTTPS 환경에서는 `DEVLOG_HTTPS=1`로 Secure를 켤 수 있습니다.

~~~mermaid
sequenceDiagram
    participant B as 브라우저
    participant R as FastAPI
    participant S as 서비스
    participant D as SQLite
    B->>R: POST /login
    R->>S: 폼과 CSRF 검사 후 로그인 요청
    S->>D: 회원 조회
    S->>S: bcrypt 검증
    S->>D: 세션 해시와 만료 시각 저장
    R-->>B: 쿠키 발급 및 303
    B->>R: GET /posts
    R->>D: Depends로 세션과 회원 확인
    alt 세션 유효
        R->>S: 공개 글 요청
        S->>D: 공개 범위와 검색 조건 적용
        R-->>B: Jinja2 HTML
    else 누락 또는 만료
        R-->>B: 로그인 화면으로 303
    end
~~~

`Depends(current_user)`가 요청한 회원을 확인합니다. [Community](app/services/posts.py)는 그 회원이 해당 글이나 댓글을 변경할 권한이 있는지 검사합니다. 타인의 비공개 글은 404로 처리하며, 공개된 글에 대한 권한 없는 변경 요청에는 403으로 응답합니다.

## 접근 정책

| 메서드 | 경로 | 접근 범위 |
|---|---|---|
| GET | `/`, `/static/**` | 공개. 로그인한 회원의 홈은 커뮤니티로 이동 |
| GET · POST | `/login`, `/signup` | 비회원. 로그인 상태면 커뮤니티로 이동 |
| POST | `/logout` | 로그인한 회원 |
| GET | `/posts`, `/users/{uid}` | 로그인한 회원에게 공개 글만 표시 |
| GET | `/me` | 로그인한 본인의 기록 |
| GET | `/posts/new` | 로그인한 회원 |
| POST | `/posts` | 로그인한 회원, 비공개로 등록 |
| GET | `/posts/{pid}` | 작성자 또는 공개 글을 읽는 회원 |
| GET · POST | `/posts/{pid}/edit` | 글 작성자 |
| POST | `/posts/{pid}/publish`, `/posts/{pid}/private`, `/posts/{pid}/delete` | 글 작성자 |
| POST | `/posts/{pid}/comments` | 공개 글에 로그인한 회원 |
| POST | `/posts/{pid}/comments/{cid}/edit`, `/posts/{pid}/comments/{cid}/delete` | 공개 상태인 해당 글의 댓글 작성자 |

모든 POST에 CSRF 검사를 적용합니다. 변경 성공 후에는 303으로 이동하므로 새로고침은 GET만 반복합니다.

## 기술 스택

[requirements.txt](requirements.txt)에 직접 의존성 6개를 명시했습니다. 다음은 Windows에서 각각 설치해 검증한 버전입니다.

| Python | FastAPI | Uvicorn | SQLAlchemy | Jinja2 | python-multipart | bcrypt |
|---|---|---|---|---|---|---|
| 3.10.9 | 0.162.5 | 0.54.0 | 2.0.59 | 3.1.6 | 0.0.32 | 5.1.0 |
| 3.12.6 | 0.168.0 | 0.56.0 | 2.1.10 | 3.1.6 | 0.0.34 | 5.1.0 |

## 검증

~~~sh
python -m unittest discover -v
~~~

[HTTP 테스트 58개](tests/test_http.py)는 임시 DB와 별도 Uvicorn 서버를 사용합니다. 두 Python 환경에서 각각 58개가 통과했습니다. 실제 화면은 Chromium을 사용해 데스크톱과 모바일 너비에서 확인했습니다.

- [x] 로그인 성공·실패, 세션 만료, 로그아웃 후 기존 쿠키 거부
- [x] 비회원 보호 경로 차단, 타인 글·댓글 변경 차단, CSRF 검사
- [x] 양방향 연관관계, 회원별 글과 댓글 출력, 글 삭제 시 댓글 정리
- [x] 비공개 → 공개 → 비공개 → 재공개 및 댓글 보존
- [x] SQLite 영속성, 서버 재시작, 폼 입력 검증, 저장 실패 시 원본 보존
- [x] 보너스 3개 구현 — 전역 예외 처리, 검색·필터, 회원가입과 비밀번호 해싱

OAuth2 소셜 로그인과 외부 배포는 포함하지 않았습니다.

## 트러블슈팅

**DB 오류 뒤에 안내 화면까지 실패하던 문제**

SQLite 트리거로 저장 실패를 재현하자 롤백 후 ORM 회원 객체를 다시 읽으면서 500 오류가 발생했습니다. 인증 단계에서 화면에 필요한 회원 정보만 [Viewer](app/auth/dependencies.py)에 복사해, 세션이 닫힌 뒤에도 오류 화면이 503을 반환하도록 고쳤습니다.

**글의 공개 범위와 댓글 저장 순서**

댓글을 쓰는 사이에 글이 비공개로 바뀔 수 있습니다. 댓글 변경 시 SQLite 쓰기 트랜잭션을 먼저 열고 공개 상태와 작성자를 검사한 뒤 같은 트랜잭션에서 저장합니다.
