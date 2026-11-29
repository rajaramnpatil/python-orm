"""FastAPI application for secure user management."""

import logging
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import (
    Depends,
    FastAPI,
    HTTPException,
    Request,
    status
)

from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from starlette.concurrency import run_in_threadpool

from app.auth import (
    DuplicateEmailError,
    DuplicateUsernameError,
    authenticate_user,
    create_user,
    get_db
)

from app.config import get_settings
from app.database import get_engine
from app.database_init import initialize_database
from app.schemas import UserCreate, UserLogin, UserRead


logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(application: FastAPI):
    """Manage application startup and shutdown."""

    settings = get_settings()

    logging.basicConfig(
        level=settings.log_level,
        format=(
            "%(asctime)s - %(name)s - "
            "%(levelname)s - %(message)s"
        )
    )

    logger.info("Starting FastAPI application")

    engine = get_engine()

    try:
        await run_in_threadpool(initialize_database)

        logger.info("Application startup completed")

        yield

    finally:
        await run_in_threadpool(engine.dispose)

        logger.info("Application shutdown completed")


app = FastAPI(
    title="Secure User Management API",
    description=(
        "FastAPI application with SQLAlchemy, "
        "Pydantic, bcrypt and PostgreSQL"
    ),
    version="1.0.0",
    lifespan=lifespan
)


DatabaseSession = Annotated[
    Session,
    Depends(get_db)
]


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError
):
    """Return validation errors without exposing input values."""

    errors = [
        {
            "loc": error["loc"],
            "msg": "Invalid or missing field value",
            "type": error["type"]
        }
        for error in exc.errors()
    ]

    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content={"detail": errors}
    )


@app.get("/")
def root():
    """Return application information."""

    return {
        "message": "Welcome to Secure User Management API",
        "version": app.version
    }


@app.get("/health")
def health_check():
    """Verify that the application is running."""

    return {"status": "healthy"}


@app.get("/ready")
def readiness_check(db: DatabaseSession):
    """Verify PostgreSQL connectivity."""

    try:
        db.execute(text("SELECT 1"))

    except SQLAlchemyError:
        logger.error("Database readiness check failed")

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database unavailable"
        ) from None

    return {"status": "ready"}            


@app.post(
    "/users",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED
)
def register_user(
    user_data: UserCreate,
    db: DatabaseSession
):
    """Register a new user securely."""

    try:
        user = create_user(db, user_data)

    except (
        DuplicateUsernameError,
        DuplicateEmailError
    ) as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc)
        ) from None

    except IntegrityError as exc:

        if getattr(exc.orig, "pgcode", None) == "23505":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Username or email already exists"
            ) from None

        logger.error("User registration integrity error")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to register user"
        ) from None

    except SQLAlchemyError:
        logger.error("User registration database error")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to register user"
        ) from None

    logger.info("User registration successful")

    return user


@app.post(
    "/auth/verify",
    response_model=UserRead
)
def verify_credentials(
    credentials: UserLogin,
    db: DatabaseSession
):
    """Verify user credentials securely."""

    try:
        user = authenticate_user(
            db,
            credentials.username,
            credentials.password.get_secret_value()
        )

    except SQLAlchemyError:
        logger.error("Credential verification database error")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to verify credentials"
        ) from None

    if user is None:
        logger.warning("Credential verification failed")

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password"
        )

    logger.info("Credential verification successful")

    return user        