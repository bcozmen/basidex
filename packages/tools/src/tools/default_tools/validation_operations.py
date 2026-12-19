"""Pure checks for common values and JSON-like collections."""

import math
import re
from collections.abc import Mapping
from datetime import date
from typing import Any
from urllib.parse import urlsplit


def validation_operations(
    operation: str,
    value: Any = None,
    values: list[Any] | None = None,
    expected_type: str | None = None,
    format: str | None = None,
) -> Any:
    """Dispatch missing/type/duplicate/common-format validation operations."""
    if operation == "missing":
        return value is None or value == "" or value == [] or value == {}
    if operation == "type":
        if expected_type is None:
            raise ValueError("expected_type is required for type validation")
        checks = {
            "string": lambda item: isinstance(item, str),
            "integer": lambda item: isinstance(item, int) and not isinstance(item, bool),
            "number": lambda item: isinstance(item, (int, float)) and not isinstance(item, bool) and math.isfinite(item),
            "boolean": lambda item: isinstance(item, bool),
            "array": lambda item: isinstance(item, list),
            "object": lambda item: isinstance(item, Mapping),
            "null": lambda item: item is None,
        }
        if expected_type not in checks:
            raise ValueError("expected_type must be string, integer, number, boolean, array, object, or null")
        return checks[expected_type](value)
    if operation == "duplicates":
        if values is None:
            raise ValueError("values is required for duplicate detection")
        seen: set[str] = set()
        duplicates: list[Any] = []
        duplicate_keys: set[str] = set()
        for item in values:
            key = repr(item) if not isinstance(item, (list, dict)) else _json_key(item)
            if key in seen and key not in duplicate_keys:
                duplicates.append(item)
                duplicate_keys.add(key)
            seen.add(key)
        return {"has_duplicates": bool(duplicates), "duplicates": duplicates}
    if operation == "format":
        if not isinstance(value, str) or format is None:
            raise ValueError("string value and format are required for format validation")
        if format == "email":
            return bool(re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", value))
        if format == "url":
            parsed = urlsplit(value)
            return parsed.scheme in {"http", "https"} and bool(parsed.netloc)
        if format == "iso_date":
            try:
                return date.fromisoformat(value).isoformat() == value
            except ValueError:
                return False
        if format == "integer":
            return bool(re.fullmatch(r"[+-]?\d+", value))
        if format == "number":
            try:
                return math.isfinite(float(value))
            except ValueError:
                return False
        raise ValueError("format must be email, url, iso_date, integer, or number")
    raise ValueError(f"unsupported validation operation: {operation}")


def _json_key(value: Any) -> str:
    import json

    try:
        return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    except (TypeError, ValueError) as error:
        raise ValueError("values must be JSON-compatible for duplicate detection") from error
