"""SQLAlchemy database configuration and session management."""

from functools import lru_cache

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import get_settings


class Base(DeclarativeBase):
    """Base class for all database models."""


@lru_cache(maxsize=1)
def get_engine() -> Engine:
    """Create and return a cached SQLAlchemy engine."""

    settings = get_settings()

    return create_engine(
        settings.database_url,
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=10,
        pool_recycle=1800,
        echo=settings.debug,
        hide_parameters=True
    )


@lru_cache(maxsize=1)
def get_session_factory() -> sessionmaker:
    """Create and return a cached database session factory."""

    return sessionmaker(
        bind=get_engine(),
        autocommit=False,
        autoflush=False,
        expire_on_commit=False
    )