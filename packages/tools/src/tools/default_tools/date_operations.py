"""Deterministic date parsing, arithmetic, period, and grouping helpers."""

import calendar
from collections import Counter
from datetime import date, datetime, timedelta
from typing import Any

_DATE_FORMATS = (
    "%m/%d/%Y",
    "%B %d, %Y",
    "%b %d, %Y",
    "%d %b %Y",
)


def _parse(value: str | date | datetime) -> date | datetime:
    if isinstance(value, datetime):
        return value
    if isinstance(value, date):
        return value
    if not isinstance(value, str) or not value.strip():
        raise ValueError("date must be a non-empty date string")
    candidate = value.strip()
    try:
        return datetime.fromisoformat(candidate.replace("Z", "+00:00")) if "T" in candidate or " " in candidate else date.fromisoformat(candidate)
    except ValueError:
        for date_format in _DATE_FORMATS:
            try:
                return datetime.strptime(candidate, date_format).date()
            except ValueError:
                continue
    raise ValueError("unsupported date format; use ISO 8601 or a documented common date format")


def _iso(value: date | datetime) -> str:
    return value.isoformat()


def _add_months(value: date | datetime, months: int) -> date | datetime:
    month_index = value.month - 1 + months
    year = value.year + month_index // 12
    month = month_index % 12 + 1
    day = min(value.day, calendar.monthrange(year, month)[1])
    return value.replace(year=year, month=month, day=day)


def _period_range(period: str, reference: date | datetime) -> tuple[date, date]:
    base = reference.date() if isinstance(reference, datetime) else reference
    if period in {"today", "yesterday", "tomorrow"}:
        offset = {"today": 0, "yesterday": -1, "tomorrow": 1}[period]
        day = base + timedelta(days=offset)
        return day, day
    if period not in {"this_week", "last_week", "next_week", "this_month", "last_month", "next_month", "this_quarter", "last_quarter", "next_quarter", "this_year", "last_year", "next_year"}:
        raise ValueError("unsupported period; use today/yesterday/tomorrow or this/last/next week, month, quarter, year")
    scope, unit = period.split("_", 1)
    offset = {"this": 0, "last": -1, "next": 1}[scope]
    if unit == "week":
        start = base - timedelta(days=base.weekday()) + timedelta(weeks=offset)
        return start, start + timedelta(days=6)
    if unit == "month":
        start = _add_months(base.replace(day=1), offset)
        return start, start.replace(day=calendar.monthrange(start.year, start.month)[1])
    if unit == "quarter":
        current_start_month = ((base.month - 1) // 3) * 3 + 1
        start = _add_months(base.replace(month=current_start_month, day=1), offset * 3)
        end = _add_months(start, 3) - timedelta(days=1)
        return start, end
    start = base.replace(month=1, day=1, year=base.year + offset)
    return start, start.replace(month=12, day=31)


def _period_key(value: date | datetime, unit: str) -> str:
    day = value.date() if isinstance(value, datetime) else value
    if unit == "day":
        return day.isoformat()
    if unit == "week":
        year, week, _ = day.isocalendar()
        return f"{year}-W{week:02d}"
    if unit == "month":
        return day.strftime("%Y-%m")
    if unit == "quarter":
        return f"{day.year}-Q{(day.month - 1) // 3 + 1}"
    if unit == "year":
        return str(day.year)
    raise ValueError("unit must be day, week, month, quarter, or year")


def date_operations(
    operation: str,
    date_value: str | None = None,
    other_date: str | None = None,
    amount: int | None = None,
    unit: str | None = None,
    period: str | None = None,
    reference_date: str | None = None,
    dates: list[str] | None = None,
) -> Any:
    """Dispatch date operations; relative periods always use explicit reference_date."""
    if operation == "period_range":
        if period is None or reference_date is None:
            raise ValueError("period and reference_date are required for period_range")
        start, end = _period_range(period, _parse(reference_date))
        return {"period": period, "start": start.isoformat(), "end": end.isoformat()}
    if operation == "group":
        if dates is None or unit is None:
            raise ValueError("dates and unit are required for group")
        counts = Counter(_period_key(_parse(item), unit) for item in dates)
        return [{"period": key, "count": counts[key]} for key in sorted(counts)]

    if date_value is None:
        raise ValueError("date_value is required")
    parsed = _parse(date_value)
    if operation == "parse":
        return {"date": _iso(parsed), "kind": "datetime" if isinstance(parsed, datetime) else "date"}
    if operation == "components":
        return {"year": parsed.year, "month": parsed.month, "day": parsed.day, "weekday": parsed.strftime("%A"), "iso_weekday": parsed.isoweekday(), "quarter": (parsed.month - 1) // 3 + 1}
    if operation == "add":
        if amount is None or unit is None:
            raise ValueError("amount and unit are required for add")
        if unit == "day":
            result = parsed + timedelta(days=amount)
        elif unit == "week":
            result = parsed + timedelta(weeks=amount)
        elif unit == "month":
            result = _add_months(parsed, amount)
        elif unit == "quarter":
            result = _add_months(parsed, amount * 3)
        elif unit == "year":
            result = _add_months(parsed, amount * 12)
        else:
            raise ValueError("unit must be day, week, month, quarter, or year")
        return {"date": _iso(result)}
    if operation == "difference":
        if other_date is None:
            raise ValueError("other_date is required for difference")
        other = _parse(other_date)
        try:
            delta = parsed - other
        except TypeError as error:
            raise ValueError("cannot compare timezone-aware and timezone-naive datetimes") from error
        days = delta.total_seconds() / 86_400
        return {"days": days, "seconds": delta.total_seconds(), "absolute_days": abs(days)}
    raise ValueError(f"unsupported date operation: {operation}")
