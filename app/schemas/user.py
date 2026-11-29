"""Pydantic schemas for user management."""

from datetime import datetime

from pydantic import EmailStr, Field, SecretStr, field_validator

from app.schemas.base import BaseSchema


class UserCreate(BaseSchema):
    """Schema for creating a new user."""

    username: str = Field(
        min_length=3,
        max_length=50
    )

    email: EmailStr = Field(
        max_length=255
    )

    password: SecretStr = Field(
        min_length=8
    )

    @field_validator("username", mode="before")
    @classmethod
    def validate_username(cls, value):
        """Remove surrounding whitespace from username."""

        if isinstance(value, str):
            return value.strip()

        return value

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: SecretStr) -> SecretStr:
        """Validate password length for bcrypt compatibility."""

        password = value.get_secret_value()

        if len(password.encode("utf-8")) > 72:
            raise ValueError(
                "Password must not exceed 72 bytes"
            )

        return value


class UserRead(BaseSchema):
    """Schema for returning user information."""

    id: int
    username: str
    email: EmailStr
    created_at: datetime

class UserLogin(BaseSchema):
    """Schema for user credential verification."""

    username: str = Field(
        min_length=3,
        max_length=50
    )

    password: SecretStr = Field(
        min_length=1
    )

    @field_validator("username", mode="before")
    @classmethod
    def validate_username(cls, value):
        """Remove leading and trailing whitespace."""

        if isinstance(value, str):
            return value.strip()

        return value

    @field_validator("password")
    @classmethod
    def validate_password(
        cls,
        value: SecretStr
    ) -> SecretStr:
        """Validate the bcrypt password byte limit."""

        password = value.get_secret_value()

        if len(password.encode("utf-8")) > 72:
            raise ValueError(
                "Password must not exceed 72 bytes"
            )

        return value    