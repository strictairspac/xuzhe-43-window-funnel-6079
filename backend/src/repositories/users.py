from secrets import token_hex

from sqlalchemy import select

from src.constants import SYSTEM_ACTOR
from src.database import engine
from src.models import users
from src.security.passwords import hash_password


def get_user(email: str):
    with engine.connect() as connection:
        return connection.execute(select(users).where(users.c.email == email)).mappings().first()


def ensure_system_user():
    """清理任务的审计落款账户；口令随机生成后即丢弃，无法登录。"""
    with engine.begin() as connection:
        exists = connection.execute(select(users.c.email).where(users.c.email == SYSTEM_ACTOR)).first()
        if exists is None:
            connection.execute(users.insert().values(
                email=SYSTEM_ACTOR, role="system", password_hash=hash_password(token_hex(16)),
            ))
