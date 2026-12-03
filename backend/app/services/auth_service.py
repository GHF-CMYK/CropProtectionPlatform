from __future__ import annotations

import re
import time
from datetime import timedelta
from typing import Optional, Tuple

from sqlalchemy import delete
from sqlalchemy.orm import Session

from ..core.config import get_settings
from ..core.errors import AppError, BadRequest, Forbidden, Unauthorized
from ..core.ids import ulid
from ..core.security import (
    hash_password,
    hash_session_token,
    new_session_token,
    verify_password,
)
from ..core.time import utcnow
from ..db.models import AuthSession, User
from ..db.repositories.users import SessionRepository, UserRepository

_USERNAME_RE = re.compile(r"^[A-Za-z0-9_-]{3,48}$")
_LOGIN_WINDOW_SECONDS = 60
_login_attempts: dict[str, list[float]] = {}


def normalize_username(raw: str) -> str:
    username = str(raw or "").strip()
    if not _USERNAME_RE.fullmatch(username):
        raise BadRequest("用户名需为 3-48 位字母、数字、下划线或连字符。")
    return username


def validate_password(password: str) -> str:
    settings = get_settings()
    value = str(password or "")
    if len(value) < settings.password_min_length:
        raise BadRequest(f"密码至少 {settings.password_min_length} 位。")
    if len(value) > 256:
        raise BadRequest("密码过长。")
    return value


def _check_login_rate(ip: str, username: str) -> None:
    limit = get_settings().login_rate_limit_per_minute
    if limit <= 0:
        return
    key = f"{ip}:{username}"
    now = time.monotonic()
    bucket = [stamp for stamp in _login_attempts.get(key, []) if now - stamp < _LOGIN_WINDOW_SECONDS]
    if len(bucket) >= limit:
        raise AppError("登录过于频繁，请稍后再试。", status_code=429, code="too_many_requests")
    bucket.append(now)
    _login_attempts[key] = bucket


def create_session(
    db: Session,
    user: User,
    *,
    user_agent: Optional[str] = None,
    ip: Optional[str] = None,
) -> str:
    settings = get_settings()
    now = utcnow()
    token = new_session_token()
    db.add(
        AuthSession(
            id=ulid(),
            token_hash=hash_session_token(token),
            user_id=user.id,
            created_at=now,
            expires_at=now + timedelta(hours=settings.auth_session_hours),
            user_agent=(user_agent or "")[:1000] or None,
            ip=(ip or "")[:64] or None,
        )
    )
    return token


def login(
    db: Session,
    username: str,
    password: str,
    *,
    user_agent: Optional[str] = None,
    ip: str = "",
) -> Tuple[User, str]:
    _check_login_rate(ip, username)
    repo = UserRepository(db)
    user = repo.get_by_username(str(username or "").strip())
    if user is None or not verify_password(password, user.password_hash):
        raise Unauthorized("用户名或密码错误。")
    if user.is_disabled:
        raise Forbidden("账号已被禁用。")

    SessionRepository(db).purge_expired()
    user.last_login_at = utcnow()
    token = create_session(db, user, user_agent=user_agent, ip=ip)
    db.commit()
    return user, token


def register(
    db: Session,
    username: str,
    password: str,
    display_name: Optional[str] = None,
    *,
    user_agent: Optional[str] = None,
    ip: str = "",
) -> Tuple[User, str]:
    normalized = normalize_username(username)
    validate_password(password)
    repo = UserRepository(db)
    if repo.get_by_username(normalized) is not None:
        raise BadRequest("用户名已存在。")

    now = utcnow()
    user = User(
        username=normalized,
        display_name=(display_name or normalized)[:48],
        password_hash=hash_password(password),
        role="user",
        created_at=now,
        updated_at=now,
    )
    repo.add(user)
    db.flush()
    token = create_session(db, user, user_agent=user_agent, ip=ip)
    db.commit()
    return user, token


def get_user_by_token(db: Session, token: Optional[str]) -> Optional[User]:
    if not token:
        return None
    sessions = SessionRepository(db)
    row = sessions.get_by_token_hash(hash_session_token(token))
    if row is None:
        return None
    now = utcnow()
    if row.revoked_at is not None or row.expires_at <= now:
        db.delete(row)
        db.commit()
        return None
    user = UserRepository(db).get(row.user_id)
    if user is None or user.is_disabled:
        db.delete(row)
        db.commit()
        return None
    if row.last_seen_at is None or (now - row.last_seen_at).total_seconds() > 60:
        row.last_seen_at = now
        db.commit()
    return user


def logout(db: Session, token: Optional[str]) -> None:
    if not token:
        return
    sessions = SessionRepository(db)
    row = sessions.get_by_token_hash(hash_session_token(token))
    if row is not None:
        db.delete(row)
        db.commit()


def change_password(
    db: Session,
    user: User,
    current_password: str,
    new_password: str,
    current_token: Optional[str] = None,
) -> None:
    if not verify_password(current_password, user.password_hash):
        raise BadRequest("当前密码不正确。")
    validate_password(new_password)
    user.password_hash = hash_password(new_password)
    user.updated_at = utcnow()
    keep_hash = hash_session_token(current_token) if current_token else ""
    db.execute(
        delete(AuthSession).where(
            AuthSession.user_id == user.id,
            AuthSession.token_hash != keep_hash,
        )
    )
    db.commit()


def bootstrap(db: Session) -> None:
    """Seed the bootstrap admin on first run (same semantics as legacy)."""
    repo = UserRepository(db)
    if repo.count_admins() > 0:
        return

    settings = get_settings()
    password = settings.bootstrap_admin_password
    if not password and settings.allow_insecure_default_users:
        password = "root"
    if not password:
        raise RuntimeError(
            "首次启动未检测到管理员账号，请先设置 BOOTSTRAP_ADMIN_PASSWORD 环境变量后再启动后端。"
        )

    now = utcnow()
    admin = User(
        username=settings.bootstrap_admin_username,
        display_name=settings.bootstrap_admin_username,
        password_hash=hash_password(password),
        role="admin",
        created_at=now,
        updated_at=now,
    )
    repo.add(admin)

    if settings.bootstrap_user_password:
        if repo.get_by_username(settings.bootstrap_user_username) is None:
            repo.add(
                User(
                    username=settings.bootstrap_user_username,
                    display_name=settings.bootstrap_user_username,
                    password_hash=hash_password(settings.bootstrap_user_password),
                    role="user",
                    created_at=now,
                    updated_at=now,
                )
            )
    db.commit()
