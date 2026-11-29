"""Authentication and password security utilities."""

from collections.abc import Generator

from sqlalchemy.orm import Session

from app.database import get_session_factory

import bcrypt


BCRYPT_ROUNDS = 12
MAX_PASSWORD_BYTES = 72


def hash_password(password: str) -> str:
    """Generate a secure bcrypt hash for a password."""

    if not isinstance(password, str):
        raise TypeError("Password must be a string")

    if not password:
        raise ValueError("Password must not be empty")

    password_bytes = password.encode("utf-8")

    if len(password_bytes) > MAX_PASSWORD_BYTES:
        raise ValueError("Password must not exceed 72 bytes")

    salt = bcrypt.gensalt(rounds=BCRYPT_ROUNDS)

    password_hash = bcrypt.hashpw(password_bytes, salt)

    return password_hash.decode("utf-8")


def verify_password(
    password: str,
    password_hash: str
) -> bool:
    """Verify a password against its stored bcrypt hash."""

    if not isinstance(password, str):
        return False

    if not isinstance(password_hash, str):
        return False

    if not password or not password_hash:
        return False

    try:
        password_bytes = password.encode("utf-8")

        if len(password_bytes) > MAX_PASSWORD_BYTES:
            return False

        return bcrypt.checkpw(
            password_bytes,
            password_hash.encode("utf-8")
        )

    except ValueError:
        return False


def get_db() -> Generator[Session, None, None]:
    """Provide a database session and ensure proper cleanup."""

    session = get_session_factory()()

    try:
        yield session

    except Exception:
        session.rollback()
        raise

    finally:
        session.close()