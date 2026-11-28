"""Base Pydantic schema for the application."""

from pydantic import BaseModel, ConfigDict


class BaseSchema(BaseModel):
    """Common configuration for application schemas."""

    model_config = ConfigDict(
        from_attributes=True,
        extra="forbid"
    )