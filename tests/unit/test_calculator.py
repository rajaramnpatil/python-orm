"""Unit tests for calculator operations."""

import pytest

from app.operations import (
    CalculatorError,
    DivisionByZeroError,
    InvalidOperandError,
    InvalidResultError,
    UnsupportedOperationError,
    OPERATIONS,
    add,
    subtract,
    multiply,
    divide,
    calculate,
    validate_operand
)


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (10, 5, 15),
        (-10, -5, -15),
        (-10, 5, -5),
        (0, 0, 0),
        (2.5, 3.5, 6.0),
        (0.1, 0.2, 0.3)
    ]
)
def test_add(a, b, expected):
    """Verify addition with different numeric inputs."""

    assert add(a, b) == pytest.approx(expected)


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (10, 5, 5),
        (5, 10, -5),
        (-10, -5, -5),
        (0, 5, -5),
        (5, 5, 0),
        (5.5, 2.2, 3.3)
    ]
)
def test_subtract(a, b, expected):
    """Verify subtraction with different numeric inputs."""

    assert subtract(a, b) == pytest.approx(expected)


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (10, 5, 50),
        (-10, 5, -50),
        (-10, -5, 50),
        (10, 0, 0),
        (0, 0, 0),
        (2.5, 4, 10.0)
    ]
)
def test_multiply(a, b, expected):
    """Verify multiplication with different numeric inputs."""

    assert multiply(a, b) == pytest.approx(expected)


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (10, 5, 2),
        (5, 2, 2.5),
        (-10, 5, -2),
        (-10, -5, 2),
        (0, 5, 0),
        (1, 3, 0.3333333333333333)
    ]
)
def test_divide(a, b, expected):
    """Verify division with different numeric inputs."""

    assert divide(a, b) == pytest.approx(expected)


@pytest.mark.parametrize("denominator", [0, 0.0, -0.0])
def test_divide_by_zero(denominator):
    """Verify division by zero is rejected."""

    with pytest.raises(
        DivisionByZeroError,
        match="Cannot divide by zero"
    ):
        divide(10, denominator)


@pytest.mark.parametrize(
    "value",
    [
        10,
        -10,
        0,
        10.5,
        -10.5,
        0.0,
        1e100
    ]
)
def test_validate_operand_valid(value):
    """Verify valid numeric operands."""

    result = validate_operand(value)

    assert isinstance(result, float)
    assert result == float(value)


@pytest.mark.parametrize("value", [True, False])
def test_validate_operand_boolean(value):
    """Verify Boolean operands are rejected."""

    with pytest.raises(
        InvalidOperandError,
        match="Boolean values are not valid operands"
    ):
        validate_operand(value)


@pytest.mark.parametrize(
    "value",
    [
        "10",
        "",
        None,
        [],
        {},
        complex(1, 2)
    ]
)
def test_validate_operand_invalid_type(value):
    """Verify unsupported operand types are rejected."""

    with pytest.raises(
        InvalidOperandError,
        match="Operand must be a number"
    ):
        validate_operand(value)


@pytest.mark.parametrize(
    "value",
    [
        float("nan"),
        float("inf"),
        float("-inf")
    ]
)
def test_validate_operand_non_finite(value):
    """Verify non-finite operands are rejected."""

    with pytest.raises(
        InvalidOperandError,
        match="Operand must be a finite number"
    ):
        validate_operand(value)


@pytest.mark.parametrize(
    "value",
    [10 ** 400, -(10 ** 400)]
)
def test_validate_operand_overflow(value):
    """Verify excessively large integers are rejected."""

    with pytest.raises(
        InvalidOperandError,
        match="Operand is outside the supported numeric range"
    ):
        validate_operand(value)


def test_operation_registry():
    """Verify all supported operations are registered."""

    assert OPERATIONS == {
        "add": add,
        "subtract": subtract,
        "multiply": multiply,
        "divide": divide
    }


@pytest.mark.parametrize(
    "operation, a, b, expected",
    [
        ("add", 10, 5, 15),
        ("subtract", 10, 5, 5),
        ("multiply", 10, 5, 50),
        ("divide", 10, 5, 2)
    ]
)
def test_calculate(operation, a, b, expected):
    """Verify operation selection and execution."""

    result = calculate(operation, a, b)

    assert isinstance(result, float)
    assert result == pytest.approx(expected)


@pytest.mark.parametrize(
    "operation",
    ["ADD", "Add", " add ", "  ADD  "]
)
def test_calculate_operation_normalization(operation):
    """Verify case and whitespace normalization."""

    assert calculate(operation, 10, 5) == 15.0


@pytest.mark.parametrize(
    "operation",
    ["power", "root", "modulo", "", "unknown"]
)
def test_calculate_unsupported_operation(operation):
    """Verify unsupported operations are rejected."""

    with pytest.raises(
        UnsupportedOperationError,
        match="Unsupported operation"
    ):
        calculate(operation, 10, 5)


@pytest.mark.parametrize(
    "operation",
    [None, 123, True, []]
)
def test_calculate_invalid_operation_type(operation):
    """Verify invalid operation types are rejected."""

    with pytest.raises(
        UnsupportedOperationError,
        match="Operation must be a string"
    ):
        calculate(operation, 10, 5)


@pytest.mark.parametrize(
    "a, b",
    [
        ("10", 5),
        (10, "5"),
        (True, 5),
        (10, None),
        (float("inf"), 5),
        (10, float("nan"))
    ]
)
def test_calculate_invalid_operands(a, b):
    """Verify both operands are validated."""

    with pytest.raises(InvalidOperandError):
        calculate("add", a, b)


def test_calculate_division_by_zero():
    """Verify division errors propagate correctly."""

    with pytest.raises(DivisionByZeroError):
        calculate("divide", 10, 0)


@pytest.mark.parametrize(
    "operation, a, b",
    [
        ("add", 1e308, 1e308),
        ("subtract", -1e308, 1e308),
        ("multiply", 1e308, 1e308),
        ("divide", 1e308, 1e-308)
    ]
)
def test_calculate_non_finite_result(operation, a, b):
    """Verify calculation overflow is rejected."""

    with pytest.raises(
        InvalidResultError,
        match="Calculation produced a non-finite result"
    ):
        calculate(operation, a, b)


@pytest.mark.parametrize(
    "exception_class",
    [
        InvalidOperandError,
        UnsupportedOperationError,
        DivisionByZeroError,
        InvalidResultError
    ]
)
def test_calculator_exception_hierarchy(exception_class):
    """Verify calculator exceptions share a common base."""

    assert issubclass(exception_class, CalculatorError)
    assert issubclass(exception_class, ValueError)
                
