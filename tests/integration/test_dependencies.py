"""Tests for FastAPI database dependencies."""

from unittest.mock import MagicMock, patch

import pytest
from sqlalchemy.orm import Session

from app.auth.dependencies import get_db


@pytest.fixture
def mock_database_session():
    """Provide a mocked database session."""

    return MagicMock(spec=Session)


@pytest.fixture
def mock_session_factory(mock_database_session):
    """Provide a mocked database session factory."""

    with patch(
        "app.auth.dependencies.get_session_factory"
    ) as mock_factory:

        factory = MagicMock()

        factory.return_value = mock_database_session
        mock_factory.return_value = factory

        yield factory


def test_get_db_yields_session(
    mock_session_factory,
    mock_database_session
):
    """Verify the dependency provides a database session."""

    generator = get_db()

    try:
        session = next(generator)

        assert session is mock_database_session

        mock_session_factory.assert_called_once()

    finally:
        generator.close()


def test_get_db_closes_session_after_success(
    mock_session_factory,
    mock_database_session
):
    """Verify session cleanup after successful execution."""

    generator = get_db()

    next(generator)

    with pytest.raises(StopIteration):
        next(generator)

    mock_database_session.close.assert_called_once()


def test_get_db_rolls_back_on_exception(
    mock_session_factory,
    mock_database_session
):
    """Verify rollback when an exception occurs."""

    generator = get_db()

    next(generator)

    with pytest.raises(
        RuntimeError,
        match="Database operation failed"
    ):
        generator.throw(
            RuntimeError("Database operation failed")
        )

    mock_database_session.rollback.assert_called_once()


def test_get_db_closes_session_after_exception(
    mock_session_factory,
    mock_database_session
):
    """Verify session cleanup after an exception."""

    generator = get_db()

    next(generator)

    with pytest.raises(ValueError):
        generator.throw(
            ValueError("Invalid operation")
        )

    mock_database_session.close.assert_called_once()


def test_get_db_does_not_commit_automatically(
    mock_session_factory,
    mock_database_session
):
    """Verify transactions are committed explicitly."""

    generator = get_db()

    next(generator)

    with pytest.raises(StopIteration):
        next(generator)

    mock_database_session.commit.assert_not_called()


def test_get_db_does_not_rollback_on_success(
    mock_session_factory,
    mock_database_session
):
    """Verify successful execution does not trigger rollback."""

    generator = get_db()

    next(generator)

    with pytest.raises(StopIteration):
        next(generator)

    mock_database_session.rollback.assert_not_called()


def test_get_db_closes_session_when_generator_closed(
    mock_session_factory,
    mock_database_session
):
    """Verify cleanup when the generator is closed."""

    generator = get_db()

    next(generator)

    generator.close()

    mock_database_session.close.assert_called_once()


def test_get_db_propagates_session_creation_error():
    """Verify session creation errors are propagated."""

    with patch(
        "app.auth.dependencies.get_session_factory"
    ) as mock_factory:

        mock_factory.side_effect = RuntimeError(
            "Unable to create session factory"
        )

        generator = get_db()

        with pytest.raises(
            RuntimeError,
            match="Unable to create session factory"
        ):
            next(generator)