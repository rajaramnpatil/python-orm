"""Tests for password hashing and verification."""

import bcrypt
import pytest

from app.auth import hash_password, verify_password
from app.schemas import UserCreate

from datetime import datetime, timezone
from unittest.mock import MagicMock, patch

from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.auth import (
    DuplicateEmailError,
    DuplicateUsernameError,
    authenticate_user,
    create_user,
    get_user_by_email,
    get_user_by_id,
    get_user_by_username
)

from app.models import User
from app.schemas import UserRead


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


@pytest.fixture
def business_db_session():
    """Provide a mocked database session."""

    session = MagicMock(spec=Session)

    session.execute.return_value.scalar_one_or_none.return_value = (
        None
    )

    return session


@pytest.fixture
def registration_data(user_data):
    """Provide validated user registration data."""

    return UserCreate(**user_data)


@pytest.fixture
def registered_user(registration_data):
    """Provide an existing user with a hashed password."""

    return User(
        id=1,
        username=registration_data.username,
        email=str(registration_data.email),
        password_hash=hash_password(
            registration_data.password.get_secret_value()
        ),
        created_at=datetime.now(timezone.utc)
    ) 


def test_get_user_by_id_success(
    business_db_session,
    registered_user
):
    """Verify retrieval of an existing user by ID."""

    business_db_session.get.return_value = registered_user

    result = get_user_by_id(business_db_session, 1)

    assert result is registered_user

    business_db_session.get.assert_called_once_with(
        User, 1
    )


def test_get_user_by_id_not_found(
    business_db_session
):
    """Verify retrieval of a nonexistent user."""

    business_db_session.get.return_value = None

    assert get_user_by_id(
        business_db_session, 999
    ) is None


def test_get_user_by_username_success(
    business_db_session,
    registered_user
):
    """Verify retrieval by username."""

    business_db_session.execute.return_value.scalar_one_or_none.return_value = (
        registered_user
    )

    result = get_user_by_username(
        business_db_session,
        registered_user.username
    )

    assert result is registered_user

    statement = business_db_session.execute.call_args.args[0]

    assert "users.username =" in str(statement)

    assert registered_user.username in (
        statement.compile().params.values()
    )


def test_get_user_by_username_not_found(
    business_db_session
):
    """Verify nonexistent username handling."""

    assert get_user_by_username(
        business_db_session,
        "unknown_user"
    ) is None


def test_get_user_by_email_success(
    business_db_session,
    registered_user
):
    """Verify retrieval by email address."""

    business_db_session.execute.return_value.scalar_one_or_none.return_value = (
        registered_user
    )

    result = get_user_by_email(
        business_db_session,
        registered_user.email
    )

    assert result is registered_user

    statement = business_db_session.execute.call_args.args[0]

    assert "users.email =" in str(statement)

    assert registered_user.email in (
        statement.compile().params.values()
    )


def test_get_user_by_email_not_found(
    business_db_session
):
    """Verify nonexistent email handling."""

    assert get_user_by_email(
        business_db_session,
        "unknown@example.com"
    ) is None


def test_create_user_success(
    business_db_session,
    registration_data
):
    """Verify successful user registration."""

    user = create_user(
        business_db_session,
        registration_data
    )

    assert isinstance(user, User)

    assert user.username == registration_data.username

    assert user.email == str(registration_data.email)

    business_db_session.add.assert_called_once_with(user)
    business_db_session.flush.assert_called_once()
    business_db_session.refresh.assert_called_once_with(user)
    business_db_session.commit.assert_called_once()
    business_db_session.rollback.assert_not_called()


def test_create_user_password_is_hashed(
    business_db_session,
    registration_data
):
    """Verify plaintext passwords are not stored."""

    user = create_user(
        business_db_session,
        registration_data
    )

    password = registration_data.password.get_secret_value()

    assert user.password_hash != password
    assert len(user.password_hash) == 60

    assert verify_password(
        password,
        user.password_hash
    )


def test_create_user_transaction_order(
    business_db_session,
    registration_data
):
    """Verify database operations occur in the correct order."""

    create_user(
        business_db_session,
        registration_data
    )

    transaction_calls = [
        call[0]
        for call in business_db_session.method_calls
        if call[0] in {
            "add",
            "flush",
            "refresh",
            "commit"
        }
    ]

    assert transaction_calls == [
        "add",
        "flush",
        "refresh",
        "commit"
    ]


def test_create_user_checks_both_unique_fields(
    business_db_session,
    registration_data
):
    """Verify username and email are checked."""

    create_user(
        business_db_session,
        registration_data
    )

    assert business_db_session.execute.call_count == 2

    username_query = (
        business_db_session.execute.call_args_list[0].args[0]
    )

    email_query = (
        business_db_session.execute.call_args_list[1].args[0]
    )

    assert "users.username =" in str(username_query)
    assert "users.email =" in str(email_query)


def test_create_user_duplicate_username(
    business_db_session,
    registration_data,
    registered_user
):
    """Verify duplicate usernames are rejected."""

    business_db_session.execute.return_value.scalar_one_or_none.return_value = (
        registered_user
    )

    with pytest.raises(
        DuplicateUsernameError,
        match="Username already exists"
    ):
        create_user(
            business_db_session,
            registration_data
        )

    business_db_session.add.assert_not_called()
    business_db_session.commit.assert_not_called()

    assert business_db_session.execute.call_count == 1


def test_create_user_duplicate_email(
    business_db_session,
    registration_data,
    registered_user
):
    """Verify duplicate emails are rejected."""

    business_db_session.execute.return_value.scalar_one_or_none.side_effect = [
        None,
        registered_user
    ]

    with pytest.raises(
        DuplicateEmailError,
        match="Email already exists"
    ):
        create_user(
            business_db_session,
            registration_data
        )

    business_db_session.add.assert_not_called()
    business_db_session.commit.assert_not_called()

    assert business_db_session.execute.call_count == 2 


@pytest.mark.parametrize(
    "operation",
    ["add", "flush", "refresh", "commit"]
)
def test_create_user_database_error(
    business_db_session,
    registration_data,
    operation
):
    """Verify rollback when a database operation fails."""

    getattr(
        business_db_session,
        operation
    ).side_effect = SQLAlchemyError(
        "Database operation failed"
    )

    with pytest.raises(
        SQLAlchemyError,
        match="Database operation failed"
    ):
        create_user(
            business_db_session,
            registration_data
        )

    business_db_session.rollback.assert_called_once()

    if operation != "commit":
        business_db_session.commit.assert_not_called()


def test_create_user_integrity_error(
    business_db_session,
    registration_data
):
    """Verify database constraint failures trigger rollback."""

    business_db_session.flush.side_effect = IntegrityError(
        "INSERT INTO users",
        {},
        Exception("Unique constraint violation")
    )

    with pytest.raises(IntegrityError):
        create_user(
            business_db_session,
            registration_data
        )

    business_db_session.rollback.assert_called_once()
    business_db_session.commit.assert_not_called()


def test_authenticate_user_success(
    business_db_session,
    registered_user,
    registration_data
):
    """Verify authentication with valid credentials."""

    business_db_session.execute.return_value.scalar_one_or_none.return_value = (
        registered_user
    )

    result = authenticate_user(
        business_db_session,
        registered_user.username,
        registration_data.password.get_secret_value()
    )

    assert result is registered_user


def test_authenticate_user_incorrect_password(
    business_db_session,
    registered_user
):
    """Verify incorrect passwords are rejected."""

    business_db_session.execute.return_value.scalar_one_or_none.return_value = (
        registered_user
    )

    result = authenticate_user(
        business_db_session,
        registered_user.username,
        "IncorrectPassword!"
    )

    assert result is None


def test_authenticate_user_unknown_username(
    business_db_session
):
    """Verify authentication fails for unknown users."""

    result = authenticate_user(
        business_db_session,
        "unknown_user",
        "SomePassword123!"
    )

    assert result is None


def test_authenticate_user_empty_password(
    business_db_session,
    registered_user
):
    """Verify empty passwords are rejected."""

    business_db_session.execute.return_value.scalar_one_or_none.return_value = (
        registered_user
    )

    result = authenticate_user(
        business_db_session,
        registered_user.username,
        ""
    )

    assert result is None


def test_authenticate_user_does_not_modify_database(
    business_db_session,
    registered_user,
    registration_data
):
    """Verify authentication is a read-only operation."""

    business_db_session.execute.return_value.scalar_one_or_none.return_value = (
        registered_user
    )

    authenticate_user(
        business_db_session,
        registered_user.username,
        registration_data.password.get_secret_value()
    )

    business_db_session.add.assert_not_called()
    business_db_session.commit.assert_not_called()
    business_db_session.rollback.assert_not_called()

    
def test_registered_user_safe_response(
    business_db_session,
    registration_data
):
    """Verify registered users can be safely serialized."""

    def simulate_database_refresh(user):
        user.id = 1
        user.created_at = datetime.now(timezone.utc)

    business_db_session.refresh.side_effect = (
        simulate_database_refresh
    )

    user = create_user(
        business_db_session,
        registration_data
    )

    response = UserRead.model_validate(user)

    response_data = response.model_dump()

    assert response_data["id"] == 1

    assert (
        response_data["username"]
        == registration_data.username
    )

    assert (
        response_data["email"]
        == str(registration_data.email)
    )

    assert response_data["created_at"] is not None

    assert "password" not in response_data
    assert "password_hash" not in response_data

    assert user.password_hash not in (
        response.model_dump_json()
    )                          