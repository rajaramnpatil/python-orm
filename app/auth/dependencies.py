"""Authentication and password security utilities."""

from collections.abc import Generator

from sqlalchemy.orm import Session

from app.database import get_session_factory

import bcrypt

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from app.models import User
from app.schemas import UserCreate

BCRYPT_ROUNDS = 12
MAX_PASSWORD_BYTES = 72


class DuplicateUsernameError(ValueError):
    """Raised when a username already exists."""


class DuplicateEmailError(ValueError):
    """Raised when an email address already exists."""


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


def get_user_by_id(
    db: Session,
    user_id: int
) -> User | None:
    """Retrieve a user by primary key."""

    return db.get(User, user_id)


def get_user_by_username(
    db: Session,
    username: str
) -> User | None:
    """Retrieve a user by username."""

    statement = select(User).where(
        User.username == username
    )

    return db.execute(statement).scalar_one_or_none()


def get_user_by_email(
    db: Session,
    email: str
) -> User | None:
    """Retrieve a user by email address."""

    statement = select(User).where(
        User.email == email
    )

    return db.execute(statement).scalar_one_or_none()


def create_user(
    db: Session,
    user_data: UserCreate
) -> User:
    """Register a new user with a securely hashed password."""

    if get_user_by_username(db, user_data.username):
        raise DuplicateUsernameError(
            "Username already exists"
        )

    if get_user_by_email(db, str(user_data.email)):
        raise DuplicateEmailError(
            "Email already exists"
        )

    user = User(
        username=user_data.username,
        email=str(user_data.email),
        password_hash=hash_password(
            user_data.password.get_secret_value()
        )
    )

    try:
        db.add(user)
        db.flush()
        db.refresh(user)
        db.commit()

    except SQLAlchemyError:
        db.rollback()
        raise

    return user


def authenticate_user(
    db: Session,
    username: str,
    password: str
) -> User | None:
    """Authenticate a user using username and password."""

    user = get_user_by_username(db, username)

    if user is None:
        return None

    if not verify_password(
        password,
        user.password_hash
    ):
        return None

    return user            