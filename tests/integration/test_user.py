"""Tests for user models and schemas."""

from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from app.models import User
from app.schemas import UserCreate, UserRead


def test_user_create_valid_data(user_data):
    """Verify that valid user data is accepted."""

    user = UserCreate(**user_data)

    assert user.username == user_data["username"]
    assert user.email == user_data["email"]

    assert (
        user.password.get_secret_value()
        == user_data["password"]
    )


def test_user_create_password_is_masked(user_data):
    """Verify that the password is not exposed."""

    user = UserCreate(**user_data)

    assert user_data["password"] not in repr(user)
    assert user_data["password"] not in user.model_dump_json()


@pytest.mark.parametrize(
    "email",
    [
        "invalid-email",
        "user@",
        "@example.com",
        "",
        "user.example.com"
    ]
)
def test_user_create_invalid_email(user_data, email):
    """Verify that invalid email addresses are rejected."""

    user_data["email"] = email

    with pytest.raises(ValidationError) as exc:
        UserCreate(**user_data)

    assert exc.value.errors()[0]["loc"] == ("email",)


@pytest.mark.parametrize(
    "username",
    [
        "",
        "ab",
        "   ",
        "a" * 51
    ]
)
def test_user_create_invalid_username(user_data, username):
    """Verify that invalid usernames are rejected."""

    user_data["username"] = username

    with pytest.raises(ValidationError) as exc:
        UserCreate(**user_data)

    assert exc.value.errors()[0]["loc"] == ("username",)


def test_user_create_username_whitespace(user_data):
    """Verify that surrounding whitespace is removed."""

    user_data["username"] = "  testuser  "

    user = UserCreate(**user_data)

    assert user.username == "testuser"


@pytest.mark.parametrize(
    "username",
    [
        "abc",
        "a" * 50
    ]
)
def test_user_create_username_boundaries(user_data, username):
    """Verify valid username length boundaries."""

    user_data["username"] = username

    user = UserCreate(**user_data)

    assert user.username == username


@pytest.mark.parametrize(
    "password",
    [
        "",
        "1234567",
        "a" * 73,
        "é" * 37
    ]
)
def test_user_create_invalid_password(user_data, password):
    """Verify invalid password lengths are rejected."""

    user_data["password"] = password

    with pytest.raises(ValidationError) as exc:
        UserCreate(**user_data)

    assert exc.value.errors()[0]["loc"] == ("password",)


@pytest.mark.parametrize(
    "password",
    [
        "12345678",
        "a" * 72,
        "é" * 36
    ]
)
def test_user_create_password_boundaries(user_data, password):
    """Verify valid password length boundaries."""

    user_data["password"] = password

    user = UserCreate(**user_data)

    assert user.password.get_secret_value() == password


@pytest.mark.parametrize(
    "field",
    [
        "username",
        "email",
        "password"
    ]
)
def test_user_create_missing_fields(user_data, field):
    """Verify that all required fields are mandatory."""

    user_data.pop(field)

    with pytest.raises(ValidationError) as exc:
        UserCreate(**user_data)

    assert exc.value.errors()[0]["loc"] == (field,)
    assert exc.value.errors()[0]["type"] == "missing"


def test_user_create_rejects_extra_fields(user_data):
    """Verify that unexpected fields are rejected."""

    user_data["password_hash"] = "unexpected_hash"

    with pytest.raises(ValidationError) as exc:
        UserCreate(**user_data)

    assert exc.value.errors()[0]["type"] == "extra_forbidden"


def test_user_create_invalid_username_type(user_data):
    """Verify that non-string usernames are rejected."""

    user_data["username"] = 12345

    with pytest.raises(ValidationError) as exc:
        UserCreate(**user_data)

    assert exc.value.errors()[0]["loc"] == ("username",)


def test_user_read_from_sqlalchemy_model(user_data):
    """Verify conversion from SQLAlchemy to Pydantic."""

    created_at = datetime.now(timezone.utc)

    db_user = User(
        id=1,
        username=user_data["username"],
        email=user_data["email"],
        password_hash="sample_password_hash",
        created_at=created_at
    )

    user = UserRead.model_validate(db_user)

    assert user.id == 1
    assert user.username == user_data["username"]
    assert user.email == user_data["email"]
    assert user.created_at == created_at


def test_user_read_excludes_sensitive_information(user_data):
    """Verify that passwords and hashes are not exposed."""

    db_user = User(
        id=1,
        username=user_data["username"],
        email=user_data["email"],
        password_hash="sample_password_hash",
        created_at=datetime.now(timezone.utc)
    )

    user = UserRead.model_validate(db_user)

    response = user.model_dump()

    assert "password" not in response
    assert "password_hash" not in response

    assert set(response.keys()) == {
        "id",
        "username",
        "email",
        "created_at"
    }

    assert "sample_password_hash" not in user.model_dump_json()