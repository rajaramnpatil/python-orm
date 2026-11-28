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