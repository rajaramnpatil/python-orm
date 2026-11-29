"""Database readiness checks and initialization."""

import logging

from sqlalchemy import text
from sqlalchemy.exc import OperationalError
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_fixed,
    before_sleep_log
)

from app.database import Base, get_engine
from app.models import User


logger = logging.getLogger(__name__)

MAX_RETRIES = 5
RETRY_WAIT_SECONDS = 2


@retry(
    stop=stop_after_attempt(MAX_RETRIES),
    wait=wait_fixed(RETRY_WAIT_SECONDS),
    retry=retry_if_exception_type(OperationalError),
    before_sleep=before_sleep_log(
        logger,
        logging.WARNING
    ),
    reraise=True
)
def wait_for_database() -> None:
    """Wait until PostgreSQL accepts connections."""

    engine = get_engine()

    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))

    logger.info("Database connection successful")


def initialize_database() -> None:
    """Check database readiness and create tables."""

    logger.info("Initializing database")

    try:
        wait_for_database()

        engine = get_engine()

        User.metadata.create_all(bind=engine)

        logger.info("Database initialized successfully")

    except Exception:
        logger.exception("Database initialization failed")
        raise