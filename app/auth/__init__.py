"""Authentication and database dependencies."""

from app.auth.dependencies import (
    DuplicateEmailError,
    DuplicateUsernameError,
    authenticate_user,
    create_user,
    get_db,
    get_user_by_email,
    get_user_by_id,
    get_user_by_username,
    hash_password,
    verify_password
)

__all__ = [
    "DuplicateEmailError",
    "DuplicateUsernameError",
    "authenticate_user",
    "create_user",
    "get_db",
    "get_user_by_email",
    "get_user_by_id",
    "get_user_by_username",
    "hash_password",
    "verify_password"
]