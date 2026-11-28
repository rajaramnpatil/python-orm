"""Tests for the base Pydantic schema."""

from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from app.schemas.base import BaseSchema


class SampleSchema(BaseSchema):
    """Sample schema for testing BaseSchema configuration."""

    name: str


def test_base_schema_configuration():
    """Verify common schema configuration."""

    assert BaseSchema.model_config["from_attributes"] is True
    assert BaseSchema.model_config["extra"] == "forbid"


def test_base_schema_valid_data():
    """Verify that valid data is accepted."""

    schema = SampleSchema(name="Test User")

    assert schema.name == "Test User"


def test_base_schema_from_attributes():
    """Verify conversion from an object's attributes."""

    obj = SimpleNamespace(name="Test User")

    schema = SampleSchema.model_validate(obj)

    assert schema.name == "Test User"


def test_base_schema_rejects_extra_fields():
    """Verify that unexpected fields are rejected."""

    with pytest.raises(ValidationError) as exc:
        SampleSchema(
            name="Test User",
            unexpected_field="Invalid"
        )

    assert exc.value.errors()[0]["type"] == "extra_forbidden"