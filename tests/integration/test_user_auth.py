"""Tests for password hashing and verification."""

import bcrypt
import pytest

from app.auth import hash_password, verify_password
from app.schemas import UserCreate


@pytest.fixture
def hashed_password(user_data):
    """Generate a valid password hash for testing."""

    return hash_password(user_data["password"])


def test_hash_password(user_data):
    """Verify that a valid password is hashed."""

    password = user_data["password"]

    result = hash_password(password)

    assert isinstance(result, str)
    assert result != password
    assert len(result) == 60


def test_hash_password_format(hashed_password):
    """Verify that the generated hash uses bcrypt."""

    assert hashed_password.startswith("$2b$12$")


def test_hash_password_unique_salts(user_data):
    """Verify that the same password produces different hashes."""

    password = user_data["password"]

    first_hash = hash_password(password)
    second_hash = hash_password(password)

    assert first_hash != second_hash
    assert verify_password(password, first_hash)
    assert verify_password(password, second_hash)


def test_verify_correct_password(
    user_data,
    hashed_password
):
    """Verify that the correct password is accepted."""

    assert verify_password(
        user_data["password"],
        hashed_password
    ) is True


def test_verify_incorrect_password(hashed_password):
    """Verify that an incorrect password is rejected."""

    assert verify_password(
        "IncorrectPassword!",
        hashed_password
    ) is False


def test_hash_empty_password():
    """Verify that empty passwords are rejected."""

    with pytest.raises(
        ValueError,
        match="Password must not be empty"
    ):
        hash_password("")


@pytest.mark.parametrize(
    "password",
    [None, 12345, b"password"]
)
def test_hash_invalid_password_type(password):
    """Verify that non-string passwords are rejected."""

    with pytest.raises(
        TypeError,
        match="Password must be a string"
    ):
        hash_password(password)


@pytest.mark.parametrize(
    "password",
    [
        "a" * 73,
        "é" * 37
    ]
)
def test_hash_password_exceeds_limit(password):
    """Verify that oversized passwords are rejected."""

    with pytest.raises(
        ValueError,
        match="Password must not exceed 72 bytes"
    ):
        hash_password(password)


@pytest.mark.parametrize(
    "password",
    [
        "12345678",
        "a" * 72,
        "é" * 36,
        "SecurePassword🔒"
    ]
)
def test_hash_valid_password_boundaries(password):
    """Verify supported password lengths and Unicode."""

    result = hash_password(password)

    assert verify_password(password, result) is True


@pytest.mark.parametrize(
    "password",
    [None, 12345, b"password", ""]
)
def test_verify_invalid_password(
    password,
    hashed_password
):
    """Verify that invalid passwords are rejected."""

    assert verify_password(
        password,
        hashed_password
    ) is False


@pytest.mark.parametrize(
    "password_hash",
    [None, 12345, b"invalid_hash", ""]
)
def test_verify_invalid_hash_type(
    user_data,
    password_hash
):
    """Verify that invalid hash inputs are rejected."""

    assert verify_password(
        user_data["password"],
        password_hash
    ) is False


@pytest.mark.parametrize(
    "password_hash",
    [
        "invalid_hash",
        "plain_text_password",
        "$2b$12$invalid"
    ]
)
def test_verify_malformed_hash(
    user_data,
    password_hash
):
    """Verify that malformed hashes are handled safely."""

    assert verify_password(
        user_data["password"],
        password_hash
    ) is False


@pytest.mark.parametrize(
    "password",
    [
        "a" * 73,
        "é" * 37
    ]
)
def test_verify_password_exceeds_limit(
    password,
    hashed_password
):
    """Verify that oversized passwords are rejected."""

    assert verify_password(
        password,
        hashed_password
    ) is False


def test_hash_password_bcrypt_compatibility(user_data):
    """Verify compatibility with the bcrypt library."""

    password = user_data["password"]

    result = hash_password(password)

    assert bcrypt.checkpw(
        password.encode("utf-8"),
        result.encode("utf-8")
    )


def test_hash_password_from_user_schema(user_data):
    """Verify integration with the UserCreate schema."""

    user = UserCreate(**user_data)

    password = user.password.get_secret_value()

    result = hash_password(password)

    assert result != password
    assert verify_password(password, result)