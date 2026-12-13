"""Exercise real HTTP, PRG and a disposable file database without third-party test clients."""

import os
import re
from http.cookies import SimpleCookie
import sqlite3
from multiprocessing import get_context
import tempfile
import time
import unittest
from http.client import HTTPConnection
from pathlib import Path
from urllib.parse import urlencode


def serve(db, port):
    import uvicorn

    os.environ["DEVLOG_DB"] = str(db)
    uvicorn.run("app.main:app", host="127.0.0.1", port=port, log_level="warning")


VALID = dict(
    title="첫 기록", content="본문 <script>alert(1)</script>", category="Python"
)


class Client:
    def __init__(self, port):
        self.port = port
        self.cookies = {}
        self.csrf = ""

    def get(self, path, data=None):
        conn = HTTPConnection("127.0.0.1", self.port, timeout=10)
        headers = {"Cookie": "; ".join(f"{k}={v}" for k, v in self.cookies.items())}
        try:
            if data is None:
                conn.request("GET", path, headers=headers)
            else:
                headers["Content-Type"] = "application/x-www-form-urlencoded"
                conn.request("POST", path, urlencode(data), headers)
            r = conn.getresponse()
            for key, value in r.getheaders():
                if key.lower() == "set-cookie":
                    for k, v in SimpleCookie(value).items():
                        self.cookies[k] = v.value
            body = r.read().decode()
            match = re.search('name="csrf" value="([^"]+)"', body)
            if match:
                self.csrf = match[1]
            return r.status, r.getheader("Location"), body
        finally:
            conn.close()

    def post(self, path, **data):
        return self.get(path, {"csrf": self.csrf, **data})


class HttpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.db = Path(temp.name) / "test.db"
        cls.start()
        cls.a, cls.b = Client(cls.port), Client(cls.port)
        for client, name in [(cls.a, "alice"), (cls.b, "bravo")]:
            client.get("/signup")
            credentials = dict(username=name, password="password123")
            assert client.post("/signup", nickname=name, **credentials)[0] == 303
            assert client.post("/login", **credentials)[0] == 303
            assert client.get("/posts")[0] == 200

    @classmethod
    def start(cls):
        import socket

        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            cls.port = s.getsockname()[1]
        proc = get_context("spawn").Process(target=serve, args=(cls.db, cls.port))
        proc.start()
        cls.process = proc
        cls.addClassCleanup(proc.join, 10)
        cls.addClassCleanup(proc.terminate)
        for _ in range(300):
            if proc.exitcode is not None:
                raise RuntimeError("server exited")
            try:
                if Client(cls.port).get("/")[0] == 200:
                    return
            except OSError:
                pass
            time.sleep(0.1)
        raise RuntimeError("server startup timed out")

    def sql(self, query):
        db = sqlite3.connect(self.db)
        try:
            rows = db.execute(query).fetchall()
            db.commit()
            return rows
        finally:
            db.close()

    def setUp(self):
        self.sql("DELETE FROM comments")
        self.sql("DELETE FROM posts")
        self.guest = Client(self.port)
        self.guest.get("/login")
        code, url, _ = self.a.post("/posts", **VALID)
        self.assertEqual(code, 303)
        self.path = url.split("?")[0]

    def publish(self):
        self.assertEqual(self.a.post(self.path + "/publish")[0], 303)

    def comment(self):
        self.publish()
        self.assertEqual(
            self.b.post(self.path + "/comments", content="helpful")[0], 303
        )
        return self.path + "/comments/" + str(self.sql("select id from comments")[0][0])

    def login(self):
        self.assertEqual(
            self.guest.post("/login", username="alice", password="password123")[0], 303
        )
        self.guest.get("/me")

    def test_public(self):
        self.assertIn("회원가입", self.guest.get("/")[2])

    def test_signed_home(self):
        self.assertEqual(self.a.get("/")[:2], (303, "/posts"))

    def test_signed_menu(self):
        self.assertIn("로그아웃", self.a.get("/posts")[2])

    def test_bad_password(self):
        self.assertEqual(
            self.guest.post("/login", username="alice", password="wrong")[0], 401
        )

    def test_bad_username(self):
        self.assertEqual(
            self.guest.post("/login", username="missing", password="wrong")[0], 401
        )

    def test_signup_duplicate(self):
        self.assertEqual(
            self.guest.post(
                "/signup", username="ALICE", nickname="foo", password="password123"
            )[0],
            422,
        )

    def test_signup_invalid(self):
        self.assertEqual(
            self.guest.post(
                "/signup", username="ab", nickname="foo", password="password123"
            )[0],
            422,
        )

    def test_signup_password(self):
        for password in ["a", "한" * 25, " " * 12]:
            self.assertEqual(
                self.guest.post(
                    "/signup", username="charlie", nickname="C", password=password
                )[0],
                422,
            )

    def test_nickname(self):
        self.assertEqual(
            self.guest.post(
                "/signup", username="charlie", nickname=" ", password="password123"
            )[0],
            422,
        )

    def test_hashed(self):
        import bcrypt

        hashes = self.sql("SELECT password_hash FROM users")
        self.assertNotEqual(hashes[0], hashes[1])
        self.assertTrue(bcrypt.checkpw(b"password123", hashes[0][0].encode()))

    def test_session_hash(self):
        self.assertNotIn(
            (self.a.cookies["sid"],), self.sql("select token_hash from sessions")
        )

    def test_logout_revokes(self):
        self.login()
        old = self.guest.cookies.copy()
        self.assertEqual(self.guest.post("/logout")[0], 303)
        self.guest.cookies = old
        self.assertEqual(self.guest.get("/me")[0], 303)

    def test_expired(self):
        import hashlib

        self.login()
        session = hashlib.sha256(self.guest.cookies["sid"].encode()).hexdigest()
        self.sql(
            f"UPDATE sessions SET expires_at='2000-01-01' WHERE token_hash='{session}'"
        )
        self.assertEqual(self.guest.get("/me")[0], 303)

    def test_csrf(self):
        self.assertEqual(self.a.get(self.path + "/publish", {})[0], 403)
        self.assertEqual(self.a.post(self.path + "/publish", csrf=self.b.csrf)[0], 403)

    def test_guest_csrf(self):
        self.assertEqual(self.guest.get("/login", {})[0], 403)

    def test_private_hidden(self):
        for path in ("/posts", "/users/1", "/me", "/posts?q=alert"):
            self.assertNotIn("첫 기록", self.b.get(path)[2])

    def test_private_owner(self):
        self.assertIn("비공개", self.a.get(self.path)[2])

    def test_private_other(self):
        self.assertEqual(self.b.get(self.path)[0], 404)

    def test_publish(self):
        self.publish()
        self.assertIn("회원 공개", self.b.get(self.path)[2])

    def test_hide(self):
        self.comment()
        self.a.post(self.path + "/private")
        self.assertNotIn("helpful", self.a.get(self.path)[2])
        self.assertEqual(self.b.get(self.path)[0], 404)
        self.publish()
        self.assertIn("helpful", self.b.get(self.path)[2])

    def test_other_edit_form(self):
        self.publish()
        self.assertEqual(self.b.get(self.path + "/edit")[0], 403)

    def test_update(self):
        self.assertEqual(
            self.a.post(self.path + "/edit", **dict(VALID, title="updated"))[0], 303
        )
        self.assertIn("updated", self.a.get(self.path)[2])

    def test_html(self):
        self.assertIn("&lt;script&gt;", self.a.get(self.path)[2])

    def test_invalid_form(self):
        for changes in [
            dict(title=" "),
            dict(title="a" * 101),
            dict(content=" "),
            dict(category="bad"),
        ]:
            self.assertEqual(
                self.a.post(self.path + "/edit", **dict(VALID, **changes))[0], 422
            )
        self.assertIn("첫 기록", self.a.get(self.path)[2])

    def test_no_create_on_refresh(self):
        self.a.get(self.path)
        self.a.get(self.path)
        self.assertEqual(self.sql("SELECT count(*) FROM posts"), [(1,)])

    def test_delete_cascade(self):
        self.comment()
        self.assertEqual(self.a.post(self.path + "/delete")[0], 303)
        self.assertEqual(self.sql("select * from comments"), [])
        self.assertEqual(self.a.get(self.path)[0], 404)

    def test_comment_edit(self):
        path = self.comment()
        self.assertEqual(self.b.post(path + "/edit", content="new reply")[0], 303)
        self.assertIn("new reply", self.a.get(self.path)[2])

    def test_comment_owner(self):
        path = self.comment()
        self.assertEqual(self.a.post(path + "/edit", content="overwrite")[0], 403)
        self.assertEqual(self.a.post(path + "/delete")[0], 403)

    def test_comment_delete(self):
        self.assertEqual(self.b.post(self.comment() + "/delete")[0], 303)
        self.assertNotIn("helpful", self.a.get(self.path)[2])

    def test_comment_requires_public(self):
        self.assertEqual(self.a.post(self.path + "/comments", content="hey")[0], 404)

    def test_comment_invalid(self):
        self.publish()
        self.assertEqual(self.b.post(self.path + "/comments", content="  ")[0], 422)

    def test_profile(self):
        self.publish()
        self.assertIn("첫 기록", self.b.get("/users/1")[2])

    def test_filter(self):
        self.publish()
        self.assertIn("첫 기록", self.b.get("/posts?q=alice&category=Python")[2])
        self.assertNotIn("첫 기록", self.b.get("/posts?q=alice&category=Git")[2])

    def test_literal(self):
        self.publish()
        self.assertNotIn("첫 기록", self.b.get("/posts?q=%25")[2])

    def test_page(self):
        for i in range(10):
            self.a.post("/posts", **dict(VALID, title=str(i)))
        self.assertNotIn("첫 기록", self.a.get("/me")[2])
        self.assertIn("첫 기록", self.a.get("/me?page=2")[2])

    def test_mine_filter(self):
        self.assertNotIn("첫 기록", self.a.get("/me?visibility=public")[2])
        self.assertIn("첫 기록", self.a.get("/me?visibility=private")[2])

    def test_missing(self):
        self.assertEqual(self.b.get("/posts/9999999")[0], 404)

    def test_rollback(self):
        self.sql(
            "CREATE TRIGGER fail BEFORE UPDATE ON posts BEGIN SELECT RAISE(ABORT,'test'); END"
        )
        try:
            self.assertEqual(self.a.post(self.path + "/publish")[0], 503)
            self.assertEqual(self.b.get(self.path)[0], 404)
        finally:
            self.sql("DROP TRIGGER fail")

    def test_restart(self):
        self.process.terminate()
        self.process.join(10)
        self.start()
        for client in (self.a, self.b):
            client.port = self.port
        self.assertIn("첫 기록", self.a.get(self.path)[2])


def guest_case(route, method):
    def test(self):
        status, loc, _ = getattr(self.guest, method)(route)
        self.assertEqual(status, 303)
        self.assertTrue(loc.startswith("/login"))

    return test


def owner_case(action):
    def test(self):
        self.publish()
        self.assertEqual(self.b.post(self.path + "/" + action, **VALID)[0], 403)
        self.assertIn("첫 기록", self.b.get(self.path)[2])

    return test


for path in ("/posts", "/me", "/posts/new", "/posts/1", "/posts/1/edit", "/users/1"):
    setattr(
        HttpTests, "test_guest_get" + path.replace("/", "_"), guest_case(path, "get")
    )
for path in (
    "/posts",
    "/logout",
    "/posts/1/edit",
    "/posts/1/delete",
    "/posts/1/private",
    "/posts/1/publish",
    "/posts/1/comments",
    "/posts/1/comments/1/edit",
    "/posts/1/comments/1/delete",
):
    setattr(
        HttpTests, "test_guest_post" + path.replace("/", "_"), guest_case(path, "post")
    )
for action in ("edit", "delete", "private", "publish"):
    setattr(HttpTests, "test_owner_only_" + action, owner_case(action))
