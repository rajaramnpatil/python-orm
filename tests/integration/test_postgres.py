"""Integration tests using a real PostgreSQL database."""

from uuid import uuid4

from sqlalchemy import select, text, inspect

from app.auth.dependencies import (
    create_user,
    get_user_by_id,
    verify_password,
)
from app.models.user import User
from app.schemas.user import UserCreate, UserRead

import pytest

from sqlalchemy.exc import IntegrityError
from fastapi.testclient import TestClient
from unittest.mock import patch

from app.auth.dependencies import (
    authenticate_user,
    hash_password,
    get_db,
)

from main import app

# Mark all tests in this module as PostgreSQL integration tests.
pytestmark = pytest.mark.postgres


def test_postgres_connection(postgres_session):
    """Verify actual PostgreSQL connectivity."""

    result = postgres_session.execute(
        text("SELECT 1")
    ).scalar_one()

    assert result == 1


def test_postgres_database_name(postgres_session):
    """Verify the correct database is connected."""

    result = postgres_session.execute(
        text("SELECT current_database()")
    ).scalar_one()

    assert result == "FastAPI_db"


def test_postgres_users_table_exists(postgres_engine):
    """Verify that the users table exists."""

    assert inspect(postgres_engine).has_table("users")


def test_postgres_user_creation(postgres_session, user_data):
    """Verify user creation in actual PostgreSQL."""

    unique_id = uuid4().hex[:12]

    registration = UserCreate(
        username=f"test_{unique_id}",
        email=f"test_{unique_id}@example.com",
        password=user_data["password"],
    )

    user = create_user(postgres_session, registration)

    assert user.id is not None
    assert user.username == registration.username
    assert user.email == str(registration.email)
    assert user.created_at is not None

    stored_user = postgres_session.execute(
        select(User).where(User.id == user.id)
    ).scalar_one()

    assert stored_user.username == registration.username

    assert stored_user.password_hash != user_data["password"]

    assert verify_password(
        user_data["password"],
        stored_user.password_hash,
    )

    retrieved_user = get_user_by_id(
        postgres_session,
        user.id,
    )

    assert retrieved_user is not None
    assert retrieved_user.id == user.id

    response = UserRead.model_validate(stored_user)
    response_data = response.model_dump()

    assert "password" not in response_data
    assert "password_hash" not in response_data


@pytest.fixture
def postgres_user_data(user_data):
    """Generate unique registration data."""

    unique_id = uuid4().hex

    return UserCreate(
        username=f"test_{unique_id}",
        email=f"test_{unique_id}@example.com",
        password=user_data["password"],
    )


@pytest.fixture
def postgres_user(postgres_session, postgres_user_data):
    """Create a user in the isolated transaction."""

    return create_user(
        postgres_session,
        postgres_user_data,
    )


def test_postgres_duplicate_username(
    postgres_session,
    postgres_user,
):
    """Verify PostgreSQL enforces unique usernames."""

    duplicate = User(
        username=postgres_user.username,
        email=f"{uuid4().hex}@example.com",
        password_hash=postgres_user.password_hash,
    )

    postgres_session.add(duplicate)

    with pytest.raises(IntegrityError) as exc:
        postgres_session.flush()

    assert exc.value.orig.pgcode == "23505"

    postgres_session.rollback()


def test_postgres_duplicate_email(
    postgres_session,
    postgres_user,
):
    """Verify PostgreSQL enforces unique emails."""

    duplicate = User(
        username=f"test_{uuid4().hex}",
        email=postgres_user.email,
        password_hash=postgres_user.password_hash,
    )

    postgres_session.add(duplicate)

    with pytest.raises(IntegrityError) as exc:
        postgres_session.flush()

    assert exc.value.orig.pgcode == "23505"

    postgres_session.rollback()


@pytest.mark.parametrize(
    "field",
    ["username", "email", "password_hash"],
)
def test_postgres_required_fields(
    postgres_session,
    field,
):
    """Verify PostgreSQL rejects missing required fields."""

    data = {
        "username": f"test_{uuid4().hex}",
        "email": f"{uuid4().hex}@example.com",
        "password_hash": hash_password("TestPassword123!"),
    }

    data[field] = None

    postgres_session.add(User(**data))

    with pytest.raises(IntegrityError) as exc:
        postgres_session.flush()

    assert exc.value.orig.pgcode == "23502"

    postgres_session.rollback()


def test_postgres_commit(
    postgres_session,
    postgres_user,
):
    """Verify records survive an application-level commit."""

    user_id = postgres_user.id

    postgres_session.commit()
    postgres_session.expunge_all()

    stored_user = postgres_session.get(User, user_id)

    assert stored_user is not None
    assert stored_user.id == user_id


def test_postgres_rollback(postgres_session):
    """Verify uncommitted records are rolled back."""

    username = f"test_{uuid4().hex}"

    user = User(
        username=username,
        email=f"{uuid4().hex}@example.com",
        password_hash=hash_password("TestPassword123!"),
    )

    postgres_session.add(user)
    postgres_session.flush()

    user_id = user.id

    postgres_session.rollback()

    assert postgres_session.get(User, user_id) is None


def test_postgres_session_recovery(
    postgres_session,
    postgres_user,
):
    """Verify session remains usable after rollback."""

    duplicate = User(
        username=postgres_user.username,
        email=f"{uuid4().hex}@example.com",
        password_hash=postgres_user.password_hash,
    )

    postgres_session.add(duplicate)

    with pytest.raises(IntegrityError):
        postgres_session.flush()

    postgres_session.rollback()

    result = postgres_session.execute(
        text("SELECT 1")
    ).scalar_one()

    assert result == 1

    assert postgres_session.get(
        User,
        postgres_user.id,
    ) is not None    


def test_postgres_authentication_success(
    postgres_session,
    postgres_user,
    postgres_user_data,
):
    """Verify correct credentials against PostgreSQL."""

    authenticated_user = authenticate_user(
        postgres_session,
        postgres_user.username,
        postgres_user_data.password.get_secret_value(),
    )

    assert authenticated_user is not None
    assert authenticated_user.id == postgres_user.id


def test_postgres_authentication_wrong_password(
    postgres_session,
    postgres_user,
):
    """Reject an incorrect password."""

    result = authenticate_user(
        postgres_session,
        postgres_user.username,
        "IncorrectPassword123!",
    )

    assert result is None


def test_postgres_authentication_unknown_user(
    postgres_session,
):
    """Reject an unknown username."""

    result = authenticate_user(
        postgres_session,
        f"unknown_{uuid4().hex}",
        "TestPassword123!",
    )

    assert result is None


@pytest.fixture
def postgres_api_client(postgres_session):
    """Provide FastAPI client using real PostgreSQL."""

    app.dependency_overrides[get_db] = (
        lambda: postgres_session
    )

    try:
        with (
            patch("main.initialize_database"),
            patch("main.get_engine"),
        ):
            with TestClient(app) as client:
                yield client

    finally:
        app.dependency_overrides.pop(get_db, None)


@pytest.fixture
def postgres_api_payload(postgres_user_data):
    """Generate a valid API registration payload."""

    return {
        "username": postgres_user_data.username,
        "email": str(postgres_user_data.email),
        "password": (
            postgres_user_data.password.get_secret_value()
        ),
    }


def test_postgres_api_registration(
    postgres_api_client,
    postgres_api_payload,
    postgres_session,
):
    response = postgres_api_client.post(
        "/users",
        json=postgres_api_payload,
    )

    assert response.status_code == 201

    data = response.json()

    assert data["username"] == postgres_api_payload["username"]
    assert data["email"] == postgres_api_payload["email"]
    assert "id" in data
    assert "created_at" in data
    assert "password" not in data
    assert "password_hash" not in data

    stored_user = postgres_session.get(User, data["id"])

    assert stored_user is not None

    assert verify_password(
        postgres_api_payload["password"],
        stored_user.password_hash,
    )


def test_postgres_api_duplicate_username(
    postgres_api_client,
    postgres_api_payload,
):
    response = postgres_api_client.post(
        "/users",
        json=postgres_api_payload,
    )

    assert response.status_code == 201

    duplicate = {
        **postgres_api_payload,
        "email": f"{uuid4().hex}@example.com",
    }

    response = postgres_api_client.post(
        "/users",
        json=duplicate,
    )

    assert response.status_code == 409


def test_postgres_api_duplicate_email(
    postgres_api_client,
    postgres_api_payload,
):
    response = postgres_api_client.post(
        "/users",
        json=postgres_api_payload,
    )

    assert response.status_code == 201

    duplicate = {
        **postgres_api_payload,
        "username": f"test_{uuid4().hex}",
    }

    response = postgres_api_client.post(
        "/users",
        json=duplicate,
    )

    assert response.status_code == 409


def test_postgres_api_invalid_email(
    postgres_api_client,
    postgres_api_payload,
    postgres_session,
):
    payload = {
        **postgres_api_payload,
        "email": "invalid-email",
    }

    response = postgres_api_client.post(
        "/users",
        json=payload,
    )

    assert response.status_code == 422

    stored_user = postgres_session.execute(
        select(User).where(
            User.username == payload["username"]
        )
    ).scalar_one_or_none()

    assert stored_user is None

                            
def test_postgres_api_verify_credentials(
    postgres_api_client,
    postgres_api_payload,
):
    registration = postgres_api_client.post(
        "/users",
        json=postgres_api_payload,
    )

    assert registration.status_code == 201

    response = postgres_api_client.post(
        "/auth/verify",
        json={
            "username": postgres_api_payload["username"],
            "password": postgres_api_payload["password"],
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == registration.json()["id"]
    assert "password" not in data
    assert "password_hash" not in data


def test_postgres_api_wrong_password(
    postgres_api_client,
    postgres_api_payload,
):
    registration = postgres_api_client.post(
        "/users",
        json=postgres_api_payload,
    )

    assert registration.status_code == 201

    response = postgres_api_client.post(
        "/auth/verify",
        json={
            "username": postgres_api_payload["username"],
            "password": "IncorrectPassword123!",
        },
    )

    assert response.status_code == 401


def test_postgres_api_readiness(postgres_api_client):
    response = postgres_api_client.get("/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ready"}

                                    
