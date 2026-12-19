"""Safe arithmetic and basic statistical operations over supplied values."""

import ast
import math
import operator
import statistics
from collections.abc import Callable
from typing import Any

_MAX_EXPRESSION_LENGTH = 512
_MAX_EXPRESSION_NODES = 128
_MAX_MAGNITUDE = 1e100
_BINARY_OPERATORS: dict[type[ast.operator], Callable[[Any, Any], Any]] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
_UNARY_OPERATORS: dict[type[ast.unaryop], Callable[[Any], Any]] = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}


def _checked_number(value: Any) -> int | float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("mathematical inputs must be numbers")
    try:
        finite = math.isfinite(value)
    except OverflowError as error:
        raise ValueError("numeric result is too large") from error
    if not finite or abs(value) > _MAX_MAGNITUDE:
        raise ValueError("numeric inputs and results must be finite and at most 1e100")
    return value


def _evaluate_node(node: ast.AST) -> int | float:
    if isinstance(node, ast.Expression):
        return _evaluate_node(node.body)
    if isinstance(node, ast.Constant):
        return _checked_number(node.value)
    if isinstance(node, ast.BinOp) and type(node.op) in _BINARY_OPERATORS:
        left = _evaluate_node(node.left)
        right = _evaluate_node(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > 100:
            raise ValueError("exponents must have an absolute value no greater than 100")
        try:
            return _checked_number(_BINARY_OPERATORS[type(node.op)](left, right))
        except (ArithmeticError, OverflowError) as error:
            raise ValueError(f"invalid arithmetic expression: {error}") from error
    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPERATORS:
        return _checked_number(_UNARY_OPERATORS[type(node.op)](_evaluate_node(node.operand)))
    raise ValueError("expression contains an unsupported operation")


def _calculate(expression: str) -> int | float:
    if not expression.strip() or len(expression) > _MAX_EXPRESSION_LENGTH:
        raise ValueError("expression must contain 1 to 512 characters")
    try:
        tree = ast.parse(expression, mode="eval")
    except SyntaxError as error:
        raise ValueError("expression is not valid arithmetic") from error
    if sum(1 for _ in ast.walk(tree)) > _MAX_EXPRESSION_NODES:
        raise ValueError("expression is too complex")
    return _evaluate_node(tree)


def math_operations(
    operation: str,
    values: list[int | float] | None = None,
    expression: str | None = None,
    part: float | None = None,
    total: float | None = None,
    old: float | None = None,
    new: float | None = None,
    decimals: int = 2,
) -> Any:
    """Dispatch a safe calculator or descriptive-statistics operation."""
    supported_operations = {
        "calculate", "sum", "mean", "median", "mode", "stdev", "pstdev",
        "min", "max", "percentage", "percentage_change", "ratio",
    }
    if operation not in supported_operations:
        raise ValueError(f"unsupported math operation: {operation}")
    if operation == "calculate":
        if expression is None:
            raise ValueError("expression is required for calculate")
        return _calculate(expression)

    if operation in {"percentage", "percentage_change", "ratio"}:
        if operation == "percentage":
            if part is None or total is None:
                raise ValueError("part and total are required for percentage")
            part, total = _checked_number(part), _checked_number(total)
            if total == 0:
                raise ValueError("total must not be zero")
            if not 0 <= decimals <= 10:
                raise ValueError("decimals must be between 0 and 10")
            return _checked_number(round(part / total * 100, decimals))
        if operation == "percentage_change":
            if old is None or new is None:
                raise ValueError("old and new are required for percentage_change")
            old, new = _checked_number(old), _checked_number(new)
            if old == 0:
                raise ValueError("old must not be zero for percentage_change")
            if not 0 <= decimals <= 10:
                raise ValueError("decimals must be between 0 and 10")
            return _checked_number(round((new - old) / abs(old) * 100, decimals))
        numbers = _numbers(values, minimum=2)
        if numbers[1] == 0:
            raise ValueError("ratio denominator must not be zero")
        return {
            "numerator": numbers[0],
            "denominator": numbers[1],
            "value": _checked_number(numbers[0] / numbers[1]),
        }

    numbers = _numbers(values, minimum=1)
    operations: dict[str, Callable[[list[int | float]], Any]] = {
        "sum": sum,
        "mean": statistics.mean,
        "median": statistics.median,
        "mode": statistics.multimode,
        "stdev": statistics.stdev,
        "pstdev": statistics.pstdev,
        "min": min,
        "max": max,
    }
    if operation not in operations:
        raise ValueError(f"unsupported math operation: {operation}")
    if operation == "stdev" and len(numbers) < 2:
        raise ValueError("stdev requires at least two values")
    result = operations[operation](numbers)
    if isinstance(result, list):
        return [_checked_number(item) for item in result]
    return _checked_number(result)


def _numbers(values: list[int | float] | None, minimum: int) -> list[int | float]:
    if values is None or len(values) < minimum:
        raise ValueError(f"values must contain at least {minimum} number(s)")
    return [_checked_number(value) for value in values]


