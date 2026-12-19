"""Explicit, bounded transformations for JSON-like input data."""

import csv
import io
import json
from collections.abc import Mapping, Sequence
from typing import Any


def _field_value(item: Any, field: str) -> Any:
    value = item
    for part in field.split("."):
        if isinstance(value, Mapping):
            value = value.get(part)
        else:
            return None
    return value


def _canonical(value: Any) -> str:
    try:
        return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError) as error:
        raise ValueError("data operations accept JSON-compatible values only") from error


def _as_list(data: Any) -> list[Any]:
    if not isinstance(data, list):
        raise ValueError("data must be a list for this operation")
    return data


def _flatten(value: Any, depth: int = 0) -> list[Any]:
    if depth > 50:
        raise ValueError("nested data exceeds the maximum flatten depth")
    if not isinstance(value, list):
        return [value]
    result: list[Any] = []
    for child in value:
        result.extend(_flatten(child, depth + 1))
    return result


def data_operations(
    operation: str,
    data: Any = None,
    field: str | None = None,
    fields: list[str] | None = None,
    value: Any = None,
    filter_operator: str = "eq",
    descending: bool = False,
    size: int | None = None,
    left: Any = None,
    right: Any = None,
    text: str | None = None,
    indent: int = 2,
) -> Any:
    """Dispatch safe list, mapping, JSON, and CSV operations."""
    if operation == "parse_json":
        if text is None:
            raise ValueError("text is required for parse_json")
        try:
            return json.loads(text)
        except json.JSONDecodeError as error:
            raise ValueError(f"invalid JSON at character {error.pos}: {error.msg}") from error
    if operation == "format_json":
        if not 0 <= indent <= 8:
            raise ValueError("indent must be between 0 and 8")
        try:
            return json.dumps(data, ensure_ascii=False, indent=indent, sort_keys=True, allow_nan=False)
        except (TypeError, ValueError) as error:
            raise ValueError("data must contain finite JSON-compatible values") from error
    if operation == "parse_csv":
        if text is None:
            raise ValueError("text is required for parse_csv")
        return list(csv.DictReader(io.StringIO(text)))
    if operation == "compare":
        return _compare(left, right)
    if operation == "merge":
        if not isinstance(data, list) or not all(isinstance(item, dict) for item in data):
            raise ValueError("data must be a list of objects for merge")
        merged: dict[str, Any] = {}
        for item in data:
            merged.update(item)
        return merged

    items = _as_list(data)
    if operation == "sort":
        try:
            return sorted(items, key=(lambda item: _field_value(item, field)) if field else None, reverse=descending)
        except TypeError as error:
            raise ValueError("values must be mutually sortable") from error
    if operation == "filter":
        if field is None:
            raise ValueError("field is required for filter")
        if filter_operator not in {"eq", "ne", "gt", "gte", "lt", "lte", "contains", "in", "is_null", "is_not_null"}:
            raise ValueError(f"unsupported filter operator: {filter_operator}")
        return [item for item in items if _matches(_field_value(item, field), value, filter_operator)]
    if operation == "unique":
        seen: set[str] = set()
        result = []
        for item in items:
            key = _canonical(_field_value(item, field) if field else item)
            if key not in seen:
                seen.add(key)
                result.append(item)
        return result
    if operation == "count":
        if field is None:
            return {"count": len(items)}
        counts: dict[str, dict[str, Any]] = {}
        for item in items:
            item_value = _field_value(item, field)
            key = _canonical(item_value)
            if key not in counts:
                counts[key] = {"value": item_value, "count": 0}
            counts[key]["count"] += 1
        return list(counts.values())
    if operation == "group_by":
        if field is None:
            raise ValueError("field is required for group_by")
        groups: dict[str, dict[str, Any]] = {}
        for item in items:
            group_value = _field_value(item, field)
            key = _canonical(group_value)
            if key not in groups:
                groups[key] = {"key": group_value, "items": []}
            groups[key]["items"].append(item)
        return list(groups.values())
    if operation == "project":
        if not fields:
            raise ValueError("fields must contain at least one field for project")
        if not all(isinstance(item, Mapping) for item in items):
            raise ValueError("data must contain objects for project")
        return [
            {name: _field_value(item, name) for name in fields} for item in items
        ]
    if operation == "flatten":
        return _flatten(items)
    if operation == "chunk":
        if size is None or size <= 0:
            raise ValueError("size must be a positive integer for chunk")
        return [items[index:index + size] for index in range(0, len(items), size)]
    raise ValueError(f"unsupported data operation: {operation}")


def _matches(actual: Any, expected: Any, comparison: str) -> bool:
    if comparison == "eq":
        return bool(actual == expected)
    if comparison == "ne":
        return bool(actual != expected)
    if comparison in {"gt", "gte", "lt", "lte"}:
        try:
            if comparison == "gt":
                return bool(actual > expected)
            if comparison == "gte":
                return bool(actual >= expected)
            if comparison == "lt":
                return bool(actual < expected)
            return bool(actual <= expected)
        except TypeError as error:
            raise ValueError(f"filter operator {comparison} requires comparable values") from error
    if comparison == "contains":
        try:
            return bool(expected in actual)
        except TypeError as error:
            raise ValueError("contains requires a string, list, or mapping field") from error
    if comparison == "in":
        if not isinstance(expected, list):
            raise ValueError("filter value must be a list when using in")
        return actual in expected
    if comparison == "is_null":
        return actual is None
    if comparison == "is_not_null":
        return actual is not None
    raise ValueError(f"unsupported filter operator: {comparison}")


def _compare(left: Any, right: Any) -> dict[str, Any]:
    result: dict[str, Any] = {"equal": left == right}
    if isinstance(left, list) and isinstance(right, list):
        right_keys = {_canonical(item) for item in right}
        left_keys = {_canonical(item) for item in left}
        result["left_only"] = [item for item in left if _canonical(item) not in right_keys]
        result["right_only"] = [item for item in right if _canonical(item) not in left_keys]
    elif isinstance(left, Mapping) and isinstance(right, Mapping):
        keys = set(left) | set(right)
        result["differences"] = {
            key: {"left": left.get(key), "right": right.get(key)}
            for key in sorted(keys, key=str)
            if left.get(key) != right.get(key)
        }
    return result
