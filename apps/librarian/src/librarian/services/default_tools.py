"""LangChain adapters for the framework-neutral default utility operations."""

import json
from typing import Any, Literal

from langchain.tools import tool
from pydantic import BaseModel, Field
from tools import DefaultTools


class MathOperationsInput(BaseModel):
    operation: Literal[
        "calculate", "sum", "mean", "median", "mode", "stdev", "pstdev",
        "min", "max", "percentage", "percentage_change", "ratio",
    ] = Field(description="Safe arithmetic or descriptive-statistics operation.")
    values: list[float] | None = Field(default=None, description="Numbers for aggregate or ratio operations.")
    expression: str | None = Field(default=None, description="Arithmetic expression for calculate; only numeric literals and +, -, *, /, //, %, **, and parentheses are supported.")
    part: float | None = Field(default=None, description="Numerator for percentage.")
    total: float | None = Field(default=None, description="Denominator for percentage.")
    old: float | None = Field(default=None, description="Starting value for percentage_change.")
    new: float | None = Field(default=None, description="Ending value for percentage_change.")
    decimals: int = Field(default=2, description="Decimal places for percentage results, from 0 to 10.")


class DataOperationsInput(BaseModel):
    operation: Literal[
        "sort", "filter", "unique", "count", "group_by", "project", "flatten",
        "chunk", "compare", "merge", "parse_json", "format_json", "parse_csv",
    ] = Field(description="Explicit data transformation to apply.")
    data: Any = Field(default=None, description="Input data: usually a list, a list of objects, an object, or a JSON-compatible value.")
    field: str | None = Field(default=None, description="Object field, optionally dot-separated for nested fields; used by sort/filter/unique/count/group_by.")
    fields: list[str] | None = Field(default=None, description="Fields to keep for project.")
    value: Any = Field(default=None, description="Expected filter value. Use filter_operator=is_null or is_not_null without relying on this field.")
    filter_operator: Literal["eq", "ne", "gt", "gte", "lt", "lte", "contains", "in", "is_null", "is_not_null"] = Field(default="eq", description="Comparison for filter.")
    descending: bool = Field(default=False, description="Sort in descending order.")
    size: int | None = Field(default=None, description="Positive chunk size for chunk.")
    left: Any = Field(default=None, description="Left value for compare.")
    right: Any = Field(default=None, description="Right value for compare.")
    text: str | None = Field(default=None, description="Raw JSON or CSV input text for parse_json or parse_csv.")
    indent: int = Field(default=2, description="Indentation for format_json, from 0 to 8.")


class DateOperationsInput(BaseModel):
    operation: Literal["parse", "difference", "add", "components", "period_range", "group"] = Field(description="Date operation to perform.")
    date_value: str | None = Field(default=None, description="Date/time input. ISO 8601 is preferred; common US month/day/year and named-month formats are also supported.")
    other_date: str | None = Field(default=None, description="Second date/time for difference.")
    amount: int | None = Field(default=None, description="Signed amount for add.")
    unit: Literal["day", "week", "month", "quarter", "year"] | None = Field(default=None, description="Unit for date arithmetic or grouping.")
    period: str | None = Field(default=None, description="Exact relative period for period_range, e.g. this_month or last_quarter.")
    reference_date: str | None = Field(default=None, description="Explicit anchor date required for period_range; no implicit current time is used.")
    dates: list[str] | None = Field(default=None, description="Dates to group by unit.")


class TextOperationsInput(BaseModel):
    operation: Literal["normalize", "count", "compare", "replace", "split", "join", "extract"] = Field(description="Literal text operation to perform.")
    text: str | None = Field(default=None, description="Text to process, limited to 100000 characters.")
    other: str | None = Field(default=None, description="Second string for compare.")
    mode: Literal["lower", "upper", "trim", "collapse_whitespace", "characters", "words", "lines", "exact", "case_insensitive", "contains", "starts_with", "ends_with"] | None = Field(default=None, description="Normalization/count/compare mode.")
    old: str | None = Field(default=None, description="Literal substring to replace.")
    new: str = Field(default="", description="Replacement text.")
    start: int | None = Field(default=None, description="Start character index for extract.")
    end: int | None = Field(default=None, description="Optional end character index for extract.")
    separator: str | None = Field(default=None, description="Literal separator for split/join; None means whitespace split or empty join separator.")
    parts: list[str] | None = Field(default=None, description="String items for join.")


class ValidationOperationsInput(BaseModel):
    operation: Literal["missing", "type", "duplicates", "format"] = Field(description="Validation check to perform.")
    value: Any = Field(default=None, description="Single value to validate for missing/type/format.")
    values: list[Any] | None = Field(default=None, description="Values to inspect for duplicates.")
    expected_type: Literal["string", "integer", "number", "boolean", "array", "object", "null"] | None = Field(default=None, description="Expected JSON value type for type validation.")
    format: Literal["email", "url", "iso_date", "integer", "number"] | None = Field(default=None, description="Common format to validate.")


def _json_result(result: Any) -> str:
    return json.dumps(result, ensure_ascii=False, default=str, allow_nan=False)


def build_default_langchain_tools() -> list[Any]:
    """Build the five explicitly selected general-purpose tools for Librarian."""
    utilities = DefaultTools()

    @tool("math_operations", args_schema=MathOperationsInput)
    def math_operations_tool(
        operation: str,
        values: list[float] | None = None,
        expression: str | None = None,
        part: float | None = None,
        total: float | None = None,
        old: float | None = None,
        new: float | None = None,
        decimals: int = 2,
    ) -> str:
        """Calculate or summarize supplied numbers without searching external data.

        Use calculate for a numeric expression, sum/mean/median/mode/min/max or
        stdev/pstdev for a number list, percentage with part and total,
        percentage_change with old and new, and ratio with two values. This
        tool uses a restricted arithmetic parser, never Python eval, and rejects
        unsupported syntax and non-finite results.
        """
        return _json_result(utilities.math_operations(operation, values, expression, part, total, old, new, decimals))

    @tool("data_operations", args_schema=DataOperationsInput)
    def data_operations_tool(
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
    ) -> str:
        """Transform only the JSON-like data supplied in the arguments.

        Supports sort, explicit-operator filter, unique, count, group_by,
        project, flatten, chunk, compare, merge, parse_json, format_json, and
        parse_csv. Nested field paths use dots. Filtering and sorting use only
        named operations; this tool does not run code, query databases, or
        access files or services.
        """
        return _json_result(utilities.data_operations(operation, data, field, fields, value, filter_operator, descending, size, left, right, text, indent))

    @tool("date_operations", args_schema=DateOperationsInput)
    def date_operations_tool(
        operation: str,
        date_value: str | None = None,
        other_date: str | None = None,
        amount: int | None = None,
        unit: str | None = None,
        period: str | None = None,
        reference_date: str | None = None,
        dates: list[str] | None = None,
    ) -> str:
        """Parse and compare dates, add calendar time, get components, or group dates.

        Relative ranges support exact periods such as this_week, last_month,
        and next_quarter and always require an explicit reference_date, making
        results deterministic. Date addition supports day/week/month/year.
        """
        return _json_result(utilities.date_operations(operation, date_value, other_date, amount, unit, period, reference_date, dates))

    @tool("text_operations", args_schema=TextOperationsInput)
    def text_operations_tool(
        operation: str,
        text: str | None = None,
        other: str | None = None,
        mode: str | None = None,
        old: str | None = None,
        new: str = "",
        start: int | None = None,
        end: int | None = None,
        separator: str | None = None,
        parts: list[str] | None = None,
    ) -> str:
        """Normalize, count, compare, split, join, extract, or literally replace text.

        Operations are bounded to supplied strings and use literal substring
        matching, not arbitrary regular expressions. Inputs are limited to
        100000 characters.
        """
        return _json_result(utilities.text_operations(operation, text, other, mode, old, new, start, end, separator, parts))

    @tool("validation_operations", args_schema=ValidationOperationsInput)
    def validation_operations_tool(
        operation: str,
        value: Any = None,
        values: list[Any] | None = None,
        expected_type: str | None = None,
        format: str | None = None,
    ) -> str:
        """Check missing values, JSON-compatible types, duplicates, or common formats.

        Format checks cover email, HTTP(S) URL, ISO date, integer, and number.
        These are deterministic convenience checks, not full standards
        certification or domain-specific validation.
        """
        return _json_result(utilities.validation_operations(operation, value, values, expected_type, format))

    return [math_operations_tool, data_operations_tool, date_operations_tool, text_operations_tool, validation_operations_tool]
