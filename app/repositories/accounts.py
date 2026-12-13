from sqlalchemy import delete, select
from sqlalchemy.orm import Session, joinedload
from app.models.post import LoginSession, User, now_kst


class Accounts:
    def __init__(self, db: Session):
        self.db = db

    def named(self, name):
        return self.db.scalar(select(User).where(User.username == name))

    def active(self, digest):
        session = self.db.scalar(
            select(LoginSession)
            .options(joinedload(LoginSession.user))
            .where(
                LoginSession.token_hash == digest, LoginSession.expires_at > now_kst()
            )
        )
        return session.user if session else None

    def register(self, user):
        self.db.add(user)
        self.db.commit()

    def replace_session(self, old_digest, new_session=None):
        self.db.execute(
            delete(LoginSession).where(
                (LoginSession.token_hash == old_digest)
                | (LoginSession.expires_at <= now_kst())
            )
        )
        if new_session:
            self.db.add(new_session)
        self.db.commit()
