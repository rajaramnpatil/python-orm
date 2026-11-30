"""Shared pytest fixtures for the application."""

import pytest
from faker import Faker


@pytest.fixture
def fake():
    """Provide a Faker instance for generating test data."""
    generator = Faker()
    generator.seed_instance(42)
    return generator


@pytest.fixture
def user_data(fake):
    """Generate valid user data for testing."""
    return {
        "username": fake.user_name(),
        "email": fake.email(domain="example.com"),
        "password": fake.password(length=16)
    }


from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from app.config import get_settings


@pytest.fixture(scope="session")
def postgres_engine():
    """Connect to the existing PostgreSQL development database."""

    settings = get_settings()

    if settings.app_env not in ("development", "testing"):
        pytest.fail("Database tests cannot run in production")

    if settings.db_host not in ("localhost", "127.0.0.1"):
        pytest.fail("Database tests require a local PostgreSQL instance")

    if settings.db_name != "FastAPI_db":
        pytest.fail("Unexpected database name")

    engine = create_engine(
        settings.database_url,
        pool_pre_ping=True,
        hide_parameters=True,
    )

    try:
        with engine.connect() as connection:
            database_name = connection.execute(
                text("SELECT current_database()")
            ).scalar_one()

            assert database_name == "FastAPI_db"

        yield engine

    finally:
        engine.dispose()


@pytest.fixture
def postgres_session(postgres_engine):
    """Provide an isolated database session for each test."""

    with postgres_engine.connect() as connection:
        transaction = connection.begin()

        session = Session(
            bind=connection,
            join_transaction_mode="create_savepoint",
            expire_on_commit=False,
        )

        try:
            yield session

        finally:
            session.close()

            if transaction.is_active:
                transaction.rollback()    