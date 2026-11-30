"""Tests for application and database configuration."""


import logging

from unittest.mock import MagicMock

from sqlalchemy.exc import OperationalError
from tenacity import wait_none

from app.database_init import (
    initialize_database,
    wait_for_database,
    MAX_RETRIES,
    RETRY_WAIT_SECONDS
)
from app.models import User

from unittest.mock import patch

from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.database import (
    Base,
    get_engine,
    get_session_factory
)

import pytest
from pydantic import ValidationError
from sqlalchemy.engine import URL

from app.config import Settings, get_settings


@pytest.fixture(autouse=True)
def clean_settings_environment(monkeypatch):
    """Isolate configuration tests from local settings."""

    variables = [
        "APP_NAME",
        "APP_ENV",
        "DEBUG",
        "LOG_LEVEL",
        "DB_HOST",
        "DB_PORT",
        "DB_NAME",
        "DB_USER",
        "DB_PASSWORD"
    ]

    for variable in variables:
        monkeypatch.delenv(variable, raising=False)
        monkeypatch.delenv(variable.lower(), raising=False)

    get_settings.cache_clear()

    yield

    get_settings.cache_clear()


@pytest.fixture
def settings():
    """Provide isolated application settings."""

    return Settings(
        _env_file=None,
        db_password="TestPassword123!"
    )


def test_default_application_settings(settings):
    """Verify default application configuration."""

    assert settings.app_name == "FastAPI Calculator"
    assert settings.app_env == "development"
    assert settings.debug is False
    assert settings.log_level == "INFO"


def test_default_database_settings(settings):
    """Verify default database configuration."""

    assert settings.db_host == "localhost"
    assert settings.db_port == 5432
    assert settings.db_name == "FastAPI_db"
    assert settings.db_user == "postgres"


def test_database_password_is_masked(settings):
    """Verify that the password is not exposed."""

    password = settings.db_password.get_secret_value()

    assert password not in repr(settings)
    assert password not in settings.model_dump_json()
    assert str(settings.db_password) == "**********"


def test_database_url(settings):
    """Verify the SQLAlchemy connection URL."""

    url = settings.database_url

    assert isinstance(url, URL)
    assert url.drivername == "postgresql+psycopg2"
    assert url.username == "postgres"
    assert url.password == "TestPassword123!"
    assert url.host == "localhost"
    assert url.port == 5432
    assert url.database == "FastAPI_db"


def test_database_url_masks_password(settings):
    """Verify that the URL masks the password."""

    assert "TestPassword123!" not in str(
        settings.database_url
    )

    assert "***" in str(settings.database_url)


def test_database_url_special_characters():
    """Verify support for special characters in passwords."""

    password = "Password@123#:/!"

    config = Settings(
        _env_file=None,
        db_password=password
    )

    assert config.database_url.password == password


def test_environment_variable_overrides(monkeypatch):
    """Verify that environment variables override defaults."""

    monkeypatch.setenv("APP_NAME", "Test Calculator")
    monkeypatch.setenv("APP_ENV", "testing")
    monkeypatch.setenv("DEBUG", "true")
    monkeypatch.setenv("LOG_LEVEL", "DEBUG")
    monkeypatch.setenv("DB_HOST", "test-db")
    monkeypatch.setenv("DB_PORT", "5433")
    monkeypatch.setenv("DB_NAME", "test_calculator")
    monkeypatch.setenv("DB_USER", "test_user")
    monkeypatch.setenv("DB_PASSWORD", "TestPassword!")

    config = Settings(_env_file=None)

    assert config.app_name == "Test Calculator"
    assert config.app_env == "testing"
    assert config.debug is True
    assert config.log_level == "DEBUG"
    assert config.db_host == "test-db"
    assert config.db_port == 5433
    assert config.db_name == "test_calculator"
    assert config.db_user == "test_user"

    assert (
        config.db_password.get_secret_value()
        == "TestPassword!"
    )


def test_settings_from_env_file(tmp_path):
    """Verify configuration loading from an env file."""

    env_file = tmp_path / ".env"

    env_file.write_text(
        "DB_HOST=env-database\n"
        "DB_PORT=5434\n"
        "DB_PASSWORD=EnvPassword123!\n",
        encoding="utf-8"
    )

    config = Settings(_env_file=env_file)

    assert config.db_host == "env-database"
    assert config.db_port == 5434

    assert (
        config.db_password.get_secret_value()
        == "EnvPassword123!"
    )


def test_environment_overrides_env_file(
    monkeypatch,
    tmp_path
):
    """Verify environment variable priority."""

    env_file = tmp_path / ".env"

    env_file.write_text(
        "DB_HOST=file-database\n"
        "DB_PASSWORD=TestPassword!\n",
        encoding="utf-8"
    )

    monkeypatch.setenv("DB_HOST", "environment-database")

    config = Settings(_env_file=env_file)

    assert config.db_host == "environment-database"


def test_constructor_overrides_environment(monkeypatch):
    """Verify constructor argument priority."""

    monkeypatch.setenv("DB_HOST", "environment-database")

    config = Settings(
        _env_file=None,
        db_host="constructor-database",
        db_password="TestPassword!"
    )

    assert config.db_host == "constructor-database"


@pytest.mark.parametrize(
    "port",
    [0, -1, 65536, "invalid"]
)
def test_invalid_database_port(port):
    """Verify invalid database ports are rejected."""

    with pytest.raises(ValidationError) as exc:
        Settings(
            _env_file=None,
            db_port=port,
            db_password="TestPassword!"
        )

    assert exc.value.errors()[0]["loc"] == ("db_port",)


@pytest.mark.parametrize("port", [1, 65535])
def test_valid_database_port_boundaries(port):
    """Verify valid database port boundaries."""

    config = Settings(
        _env_file=None,
        db_port=port,
        db_password="TestPassword!"
    )

    assert config.db_port == port


@pytest.mark.parametrize(
    "field",
    ["db_host", "db_name", "db_user"]
)
def test_empty_database_settings(field):
    """Verify required database values are not empty."""

    with pytest.raises(ValidationError) as exc:
        Settings(
            _env_file=None,
            db_password="TestPassword!",
            **{field: ""}
        )

    assert exc.value.errors()[0]["loc"] == (field,)


def test_missing_database_password():
    """Verify that a database password is required."""

    with pytest.raises(ValidationError) as exc:
        Settings(_env_file=None)

    assert exc.value.errors()[0]["loc"] == ("db_password",)


def test_empty_database_password():
    """Verify that empty database passwords are rejected."""

    with pytest.raises(ValidationError) as exc:
        Settings(
            _env_file=None,
            db_password=""
        )

    assert exc.value.errors()[0]["loc"] == ("db_password",)


@pytest.mark.parametrize(
    "environment",
    ["development", "testing", "production"]
)
def test_valid_application_environments(environment):
    """Verify supported application environments."""

    config = Settings(
        _env_file=None,
        app_env=environment,
        db_password="TestPassword!"
    )

    assert config.app_env == environment


def test_invalid_application_environment():
    """Verify unsupported environments are rejected."""

    with pytest.raises(ValidationError) as exc:
        Settings(
            _env_file=None,
            app_env="invalid",
            db_password="TestPassword!"
        )

    assert exc.value.errors()[0]["loc"] == ("app_env",)


@pytest.mark.parametrize(
    "level",
    ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
)
def test_valid_log_levels(level):
    """Verify supported logging levels."""

    config = Settings(
        _env_file=None,
        log_level=level,
        db_password="TestPassword!"
    )

    assert config.log_level == level


def test_invalid_log_level():
    """Verify unsupported logging levels are rejected."""

    with pytest.raises(ValidationError) as exc:
        Settings(
            _env_file=None,
            log_level="INVALID",
            db_password="TestPassword!"
        )

    assert exc.value.errors()[0]["loc"] == ("log_level",)


def test_settings_caching(monkeypatch, tmp_path):
    """Verify that settings instances are cached."""

    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("DB_PASSWORD", "TestPassword!")

    first = get_settings()
    second = get_settings()

    assert first is second


def test_settings_cache_clear(monkeypatch, tmp_path):
    """Verify that clearing the cache reloads settings."""

    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("DB_PASSWORD", "TestPassword!")
    monkeypatch.setenv("DB_HOST", "first-database")

    first = get_settings()

    monkeypatch.setenv("DB_HOST", "second-database")

    get_settings.cache_clear()

    second = get_settings()

    assert first is not second
    assert first.db_host == "first-database"
    assert second.db_host == "second-database"


@pytest.fixture
def database_engine(monkeypatch, tmp_path):
    """Provide an isolated SQLAlchemy engine for testing."""

    monkeypatch.chdir(tmp_path)
    
    monkeypatch.setenv(
        "DB_PASSWORD",
        "TestPassword123!"
    )

    get_settings.cache_clear()
    get_engine.cache_clear()
    get_session_factory.cache_clear()

    engine = get_engine()

    yield engine

    get_session_factory.cache_clear()
    get_engine.cache_clear()
    get_settings.cache_clear()

    engine.dispose()


def test_database_base_class():
    """Verify the declarative base metadata."""

    assert Base.metadata is not None


def test_database_engine_creation(database_engine):
    """Verify SQLAlchemy engine creation."""

    assert isinstance(database_engine, Engine)


def test_database_engine_driver(database_engine):
    """Verify PostgreSQL driver configuration."""

    assert (
        database_engine.url.drivername
        == "postgresql+psycopg2"
    )


def test_database_engine_caching(database_engine):
    """Verify that the engine is reused."""

    assert get_engine() is database_engine


def test_database_engine_pool_size(database_engine):
    """Verify the configured connection pool size."""

    assert database_engine.pool.size() == 5


def test_database_engine_default_echo(database_engine):
    """Verify SQL logging is disabled by default."""

    assert database_engine.echo is False


def test_database_engine_debug_configuration(
    monkeypatch,
    tmp_path
):
    """Verify SQL logging can be enabled."""

    monkeypatch.chdir(tmp_path)

    monkeypatch.setenv(
        "DB_PASSWORD",
        "TestPassword123!"
    )

    monkeypatch.setenv("DEBUG", "true")

    get_settings.cache_clear()
    get_engine.cache_clear()

    engine = get_engine()

    try:
        assert engine.echo is True

    finally:
        engine.dispose()
        get_engine.cache_clear()
        get_settings.cache_clear()


def test_database_engine_configuration(
    database_engine
):
    """Verify database connection configuration."""

    assert database_engine.url.host == "localhost"
    assert database_engine.url.port == 5432

    assert (
        database_engine.url.database
        == "FastAPI_db"
    )

    assert database_engine.url.username == "postgres"


def test_session_factory_creation(database_engine):
    """Verify creation of the session factory."""

    factory = get_session_factory()

    assert isinstance(factory, sessionmaker)


def test_session_factory_caching(database_engine):
    """Verify the session factory is reused."""

    first = get_session_factory()
    second = get_session_factory()

    assert first is second


def test_session_factory_engine_binding(
    database_engine
):
    """Verify sessions use the configured engine."""

    factory = get_session_factory()

    assert factory.kw["bind"] is database_engine


def test_session_factory_configuration(
    database_engine
):
    """Verify session configuration options."""

    factory = get_session_factory()

    assert factory.kw["autocommit"] is False
    assert factory.kw["autoflush"] is False

    assert (
        factory.kw["expire_on_commit"] is False
    )


def test_database_session_creation(database_engine):
    """Verify that a database session can be created."""

    factory = get_session_factory()

    with factory() as session:
        assert isinstance(session, Session)
        assert session.bind is database_engine


def test_database_sessions_are_independent(
    database_engine
):
    """Verify each request receives a separate session."""

    factory = get_session_factory()

    with factory() as first, factory() as second:
        assert first is not second


def test_database_engine_does_not_connect_immediately(
    database_engine
):
    """Verify that connections are created only when needed."""

    assert database_engine.pool.checkedout() == 0

    factory = get_session_factory()

    with factory():
        assert database_engine.pool.checkedout() == 0


def test_database_engine_creation_parameters(
    monkeypatch,
    tmp_path
):
    """Verify all parameters passed to create_engine."""

    monkeypatch.chdir(tmp_path)

    monkeypatch.setenv(
        "DB_PASSWORD",
        "TestPassword123!"
    )

    get_settings.cache_clear()
    get_engine.cache_clear()

    try:
        with patch(
            "app.database.create_engine"
        ) as mock_create_engine:

            get_engine()

            mock_create_engine.assert_called_once_with(
                get_settings().database_url,
                pool_pre_ping=True,
                pool_size=5,
                max_overflow=10,
                pool_recycle=1800,
                echo=False,
                hide_parameters=True
            )

    finally:
        get_engine.cache_clear()
        get_settings.cache_clear()


@pytest.fixture
def mock_initialization_engine():
    """Provide a mocked database engine and connection."""

    with patch(
        "app.database_init.get_engine"
    ) as mock_get_engine:

        engine = MagicMock(spec=Engine)
        connection = MagicMock()

        engine.connect.return_value.__enter__.return_value = (
            connection
        )

        mock_get_engine.return_value = engine

        yield engine, connection


@pytest.fixture
def database_connection_error():
    """Provide a simulated database connection error."""

    return OperationalError(
        "SELECT 1",
        {},
        Exception("Database unavailable")
    )


@pytest.fixture
def immediate_database_retry(monkeypatch):
    """Disable retry waiting time during tests."""

    monkeypatch.setattr(
        wait_for_database.retry,
        "wait",
        wait_none()
    )


def test_database_retry_configuration():
    """Verify database retry configuration."""

    assert MAX_RETRIES == 5
    assert RETRY_WAIT_SECONDS == 2


def test_wait_for_database_success(
    mock_initialization_engine
):
    """Verify successful database readiness check."""

    engine, connection = mock_initialization_engine

    wait_for_database()

    engine.connect.assert_called_once()
    connection.execute.assert_called_once()

    query = connection.execute.call_args.args[0]

    assert str(query) == "SELECT 1"


def test_wait_for_database_connection_cleanup(
    mock_initialization_engine
):
    """Verify database connection cleanup."""

    engine, _ = mock_initialization_engine

    wait_for_database()

    engine.connect.return_value.__exit__.assert_called_once()


def test_wait_for_database_success_logging(
    mock_initialization_engine,
    caplog
):
    """Verify successful database connection logging."""

    with caplog.at_level(logging.INFO):
        wait_for_database()

    assert "Database connection successful" in caplog.text


def test_wait_for_database_retry_success(
    mock_initialization_engine,
    database_connection_error,
    immediate_database_retry
):
    """Verify retry succeeds after a temporary failure."""

    engine, connection = mock_initialization_engine

    connection_context = engine.connect.return_value

    engine.connect.side_effect = [
        database_connection_error,
        connection_context
    ]

    wait_for_database()

    assert engine.connect.call_count == 2
    connection.execute.assert_called_once()


def test_wait_for_database_multiple_retries(
    mock_initialization_engine,
    database_connection_error,
    immediate_database_retry
):
    """Verify recovery after multiple connection failures."""

    engine, connection = mock_initialization_engine

    connection_context = engine.connect.return_value

    engine.connect.side_effect = [
        database_connection_error,
        database_connection_error,
        database_connection_error,
        database_connection_error,
        connection_context
    ]

    wait_for_database()

    assert engine.connect.call_count == MAX_RETRIES
    connection.execute.assert_called_once()


def test_wait_for_database_retry_exhausted(
    mock_initialization_engine,
    database_connection_error,
    immediate_database_retry
):
    """Verify failure after exhausting all retries."""

    engine, _ = mock_initialization_engine

    engine.connect.side_effect = database_connection_error

    with pytest.raises(OperationalError):
        wait_for_database()

    assert engine.connect.call_count == MAX_RETRIES


def test_wait_for_database_unexpected_error(
    mock_initialization_engine
):
    """Verify unrelated exceptions are not retried."""

    engine, _ = mock_initialization_engine

    engine.connect.side_effect = RuntimeError(
        "Unexpected error"
    )

    with pytest.raises(
        RuntimeError,
        match="Unexpected error"
    ):
        wait_for_database()

    engine.connect.assert_called_once()


def test_wait_for_database_retry_logging(
    mock_initialization_engine,
    database_connection_error,
    immediate_database_retry,
    caplog
):
    """Verify warning logging before retrying."""

    engine, _ = mock_initialization_engine

    connection_context = engine.connect.return_value

    engine.connect.side_effect = [
        database_connection_error,
        connection_context
    ]

    with caplog.at_level(logging.WARNING):
        wait_for_database()

    assert any(
        record.levelno == logging.WARNING
        and "Retrying" in record.getMessage()
        for record in caplog.records
    )


def test_initialize_database_success(
    mock_initialization_engine
):
    """Verify successful database initialization."""

    engine, _ = mock_initialization_engine

    with patch(
        "app.database_init.wait_for_database"
    ) as mock_wait:

        with patch.object(
            User.metadata,
            "create_all"
        ) as mock_create_all:

            initialize_database()

            mock_wait.assert_called_once()

            mock_create_all.assert_called_once_with(
                bind=engine
            )


def test_initialize_database_registered_models():
    """Verify the User model is registered in metadata."""

    assert "users" in User.metadata.tables

    assert User.metadata.tables["users"] is User.__table__


def test_initialize_database_success_logging(
    mock_initialization_engine,
    caplog
):
    """Verify successful initialization logging."""

    with patch(
        "app.database_init.wait_for_database"
    ):

        with patch.object(
            User.metadata,
            "create_all"
        ):

            with caplog.at_level(logging.INFO):
                initialize_database()

    assert "Initializing database" in caplog.text

    assert (
        "Database initialized successfully"
        in caplog.text
    )


def test_initialize_database_connection_failure(
    database_connection_error,
    caplog
):
    """Verify initialization fails if database is unavailable."""

    with patch(
        "app.database_init.wait_for_database"
    ) as mock_wait:

        mock_wait.side_effect = database_connection_error

        with patch.object(
            User.metadata,
            "create_all"
        ) as mock_create_all:

            with pytest.raises(OperationalError):
                initialize_database()

            mock_create_all.assert_not_called()

    assert "Database initialization failed" in caplog.text


def test_initialize_database_table_creation_failure(
    mock_initialization_engine,
    caplog
):
    """Verify errors during table creation are propagated."""

    with patch(
        "app.database_init.wait_for_database"
    ):

        with patch.object(
            User.metadata,
            "create_all"
        ) as mock_create_all:

            mock_create_all.side_effect = RuntimeError(
                "Table creation failed"
            )

            with pytest.raises(
                RuntimeError,
                match="Table creation failed"
            ):
                initialize_database()

    assert "Database initialization failed" in caplog.text


def test_database_engine_hides_parameters(database_engine):
    """Verify sensitive SQL parameters are hidden."""

    assert database_engine.hide_parameters is True                