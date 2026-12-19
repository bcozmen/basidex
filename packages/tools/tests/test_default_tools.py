import pytest

from tools import DefaultTools
from tools.default_tools.data_operations import data_operations
from tools.default_tools.date_operations import date_operations
from tools.default_tools.math_operations import math_operations
from tools.default_tools.text_operations import text_operations
from tools.default_tools.validation_operations import validation_operations


def test_default_tools_exposes_five_categories() -> None:
    assert [tool.__name__ for tool in DefaultTools().get_tools()] == [
        "math_operations",
        "data_operations",
        "date_operations",
        "text_operations",
        "validation_operations",
    ]


def test_math_operations_and_restricted_expression_evaluator() -> None:
    assert math_operations("calculate", expression="(12 + 8) * 2 ** 3") == 160
    assert math_operations("mean", values=[2, 4, 6]) == 4
    assert math_operations("mode", values=[1, 2, 2, 3, 3]) == [2, 3]
    assert math_operations("percentage", part=1, total=4) == 25
    assert math_operations("percentage_change", old=20, new=25) == 25
    assert math_operations("ratio", values=[3, 2])["value"] == 1.5

    with pytest.raises(ValueError, match="unsupported operation"):
        math_operations("calculate", expression="__import__('os').system('echo unsafe')")
    with pytest.raises(ValueError, match="division by zero"):
        math_operations("calculate", expression="1 / 0")
    with pytest.raises(ValueError, match="exponents"):
        math_operations("calculate", expression="2 ** 101")


def test_data_operations_are_explicit_and_return_json_like_values() -> None:
    rows = [
        {"person": {"name": "Ada"}, "score": 7, "team": "A"},
        {"person": {"name": "Lin"}, "score": 9, "team": "B"},
        {"person": {"name": "Eds"}, "score": 8, "team": "A"},
    ]
    assert data_operations("sort", rows, field="score")[0]["score"] == 7
    assert data_operations("filter", rows, field="score", value=8, filter_operator="gte") == rows[1:]
    assert data_operations("project", rows, fields=["person.name"])[0] == {"person.name": "Ada"}
    assert data_operations("count", rows, field="team") == [
        {"value": "A", "count": 2},
        {"value": "B", "count": 1},
    ]
    assert data_operations("flatten", [[1, [2]], 3]) == [1, 2, 3]
    assert data_operations("chunk", [1, 2, 3], size=2) == [[1, 2], [3]]
    assert data_operations("compare", left=[1, 2], right=[2, 3]) == {
        "equal": False,
        "left_only": [1],
        "right_only": [3],
    }
    assert data_operations("parse_json", text='{"ok": true}') == {"ok": True}
    assert data_operations("parse_csv", text="name,age\nAda,37\n") == [{"name": "Ada", "age": "37"}]

    with pytest.raises(ValueError, match="unsupported filter operator"):
        data_operations("filter", rows, field="score", filter_operator="execute")


def test_date_operations_use_explicit_dates_and_calendar_arithmetic() -> None:
    assert date_operations("add", date_value="2024-01-31", amount=1, unit="month") == {"date": "2024-02-29"}
    assert date_operations("difference", date_value="2024-01-03", other_date="2024-01-01")["days"] == 2
    assert date_operations(
        "period_range", period="last_month", reference_date="2024-03-15"
    ) == {"period": "last_month", "start": "2024-02-01", "end": "2024-02-29"}
    assert date_operations("group", dates=["2024-01-01", "2024-01-31", "2024-02-02"], unit="month") == [
        {"period": "2024-01", "count": 2},
        {"period": "2024-02", "count": 1},
    ]
    with pytest.raises(ValueError, match="reference_date"):
        date_operations("period_range", period="this_week")


def test_text_and_validation_operations() -> None:
    assert text_operations("normalize", text="  Hello   world ", mode="collapse_whitespace") == "Hello world"
    assert text_operations("count", text="one two\nthree", mode="words") == {"count": 3}
    assert text_operations("compare", text="Hello", other="hello", mode="case_insensitive") is True
    assert text_operations("replace", text="a-b-a", old="a", new="x") == "x-b-x"
    assert text_operations("extract", text="a-b-c", start=2, end=3) == "b"
    assert validation_operations("missing", value={}) is True
    assert validation_operations("type", value=True, expected_type="integer") is False
    assert validation_operations("duplicates", values=[1, 2, 1])["duplicates"] == [1]
    assert validation_operations("format", value="2024-02-29", format="iso_date") is True


def test_invalid_operations_and_inputs_have_actionable_errors() -> None:
    with pytest.raises(ValueError, match="unsupported math operation"):
        math_operations("run_code")
    with pytest.raises(ValueError, match="field is required"):
        data_operations("group_by", data=[{"x": 1}])
    with pytest.raises(ValueError, match="unit must be"):
        date_operations("add", date_value="2024-01-01", amount=1, unit="decade")
    with pytest.raises(ValueError, match="mode must be"):
        text_operations("count", text="hi", mode="regex")
    with pytest.raises(ValueError, match="expected_type must be"):
        validation_operations("type", value=1, expected_type="callable")
