"""Arithmetic operations and calculator business logic."""

import math
from collections.abc import Callable


class CalculatorError(ValueError):
    """Base exception for calculator errors."""


class InvalidOperandError(CalculatorError):
    """Raised when an operand is invalid."""


class UnsupportedOperationError(CalculatorError):
    """Raised when an operation is not supported."""


class DivisionByZeroError(CalculatorError):
    """Raised when attempting to divide by zero."""


class InvalidResultError(CalculatorError):
    """Raised when a calculation produces a non-finite result."""


def validate_operand(value: int | float) -> float:
    """Validate and convert a numeric operand."""

    if isinstance(value, bool):
        raise InvalidOperandError(
            "Boolean values are not valid operands"
        )

    if not isinstance(value, (int, float)):
        raise InvalidOperandError(
            "Operand must be a number"
        )

    try:
        number = float(value)

    except OverflowError as exc:
        raise InvalidOperandError(
            "Operand is outside the supported numeric range"
        ) from exc

    if not math.isfinite(number):
        raise InvalidOperandError(
            "Operand must be a finite number"
        )

    return number


def add(a: float, b: float) -> float:
    """Return the sum of two numbers."""

    return a + b


def subtract(a: float, b: float) -> float:
    """Return the difference between two numbers."""

    return a - b


def multiply(a: float, b: float) -> float:
    """Return the product of two numbers."""

    return a * b


def divide(a: float, b: float) -> float:
    """Return the quotient of two numbers."""

    if b == 0:
        raise DivisionByZeroError(
            "Cannot divide by zero"
        )

    return a / b


OPERATIONS: dict[str, Callable[[float, float], float]] = {
    "add": add,
    "subtract": subtract,
    "multiply": multiply,
    "divide": divide
}


def calculate(
    operation: str,
    a: int | float,
    b: int | float
) -> float:
    """Validate inputs and execute a calculator operation."""

    if not isinstance(operation, str):
        raise UnsupportedOperationError(
            "Operation must be a string"
        )

    operation_name = operation.strip().lower()

    if operation_name not in OPERATIONS:
        raise UnsupportedOperationError(
            f"Unsupported operation: {operation_name}"
        )

    first_operand = validate_operand(a)
    second_operand = validate_operand(b)

    result = OPERATIONS[operation_name](
        first_operand,
        second_operand
    )

    if not math.isfinite(result):
        raise InvalidResultError(
            "Calculation produced a non-finite result"
        )

    return result