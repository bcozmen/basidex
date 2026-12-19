from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from qcypher.backends.neo4j_backend import neo4j_backend as neo4j_backend_module
from qcypher.backends.neo4j_backend.neo4j_backend import Neo4jBackend


QUERY_ROOT = Path(__file__).parent / "queries"


class FakeSummary:
    def __init__(self, gql_status_objects: list[Any] | None = None) -> None:
        self.gql_status_objects = gql_status_objects or []


class FakeResult:
    def __init__(
        self,
        rows: list[dict[str, Any]] | None = None,
        summary: FakeSummary | None = None,
        record: dict[str, Any] | None = None,
    ) -> None:
        self.rows = rows or []
        self.summary = summary or FakeSummary()
        self.record = record
        self.data_called = False
        self.consume_called = False

    def data(self) -> list[dict[str, Any]]:
        self.data_called = True
        return self.rows

    def consume(self) -> FakeSummary:
        self.consume_called = True
        return self.summary

    def single(self) -> dict[str, Any] | None:
        return self.record


class FakeSession:
    def __init__(self, driver: "FakeDriver", database: str | None) -> None:
        self.driver = driver
        self.database = database

    def __enter__(self) -> "FakeSession":
        return self

    def __exit__(self, exc_type: Any, exc: Any, traceback: Any) -> None:
        return None

    def run(self, query: str, **params: Any) -> FakeResult:
        self.driver.calls.append((self.database, query, params))
        if self.database == "system" and "SHOW DATABASES" in query:
            record = None if self.driver.database_missing else {"access": self.driver.access}
            return FakeResult(record=record)
        return self.driver.query_result


class FakeDriver:
    def __init__(
        self,
        *,
        access: str = "read-write",
        database_missing: bool = False,
        query_result: FakeResult | None = None,
    ) -> None:
        self.access = access
        self.database_missing = database_missing
        self.query_result = query_result or FakeResult()
        self.calls: list[tuple[str | None, str, dict[str, Any]]] = []
        self.sessions: list[str | None] = []
        self.connectivity_verified = False
        self.closed = False
        self.driver_args: tuple[str, tuple[str, str]] | None = None

    def verify_connectivity(self) -> None:
        self.connectivity_verified = True

    def session(self, *, database: str | None = None) -> FakeSession:
        self.sessions.append(database)
        return FakeSession(self, database)

    def close(self) -> None:
        self.closed = True


@pytest.fixture
def backend(monkeypatch: pytest.MonkeyPatch) -> tuple[Neo4jBackend, FakeDriver]:
    result = FakeResult(
        rows=[{"person": {"name": "Ada", "aliases": ["A", "Countess"]}}],
        summary=FakeSummary(
            [
                SimpleNamespace(raw_severity="WARNING", status_description="A warning"),
                SimpleNamespace(raw_severity="INFORMATION", status_description="Informational"),
                SimpleNamespace(status_description="No severity"),
            ]
        ),
    )
    driver = FakeDriver(query_result=result)

    def create_driver(uri: str, auth: tuple[str, str]) -> FakeDriver:
        driver.driver_args = (uri, auth)
        return driver

    monkeypatch.setattr(
        neo4j_backend_module.GraphDatabase,
        "driver",
        staticmethod(create_driver),
    )
    backend = Neo4jBackend(
        path=str(QUERY_ROOT),
        settings=SimpleNamespace(
            neo4j_uri="neo4j://example.invalid:7687",
            neo4j_username="test-user",
            neo4j_password="test-password",
            neo4j_database="test-database",
        ),
    )
    return backend, driver


def test_init_builds_driver_and_verifies_connectivity(
    backend: tuple[Neo4jBackend, FakeDriver],
) -> None:
    instance, driver = backend

    assert driver.driver_args == (
        "neo4j://example.invalid:7687",
        ("test-user", "test-password"),
    )
    assert driver.connectivity_verified is True
    assert instance.database == "test-database"


def test_health_runs_query_against_configured_database(
    backend: tuple[Neo4jBackend, FakeDriver],
) -> None:
    instance, driver = backend

    instance.health()

    assert driver.calls == [("test-database", "RETURN 1", {})]
    assert driver.query_result.consume_called is True


def test_named_query_executes_with_parameters_and_normalizes_result(
    backend: tuple[Neo4jBackend, FakeDriver],
) -> None:
    instance, driver = backend

    result = instance.execute("people.find_by_name", name="Ada")

    assert result == {
        "data": [{"person": {"name": "Ada", "aliases": ["A", "Countess"]}}],
        "notifications": ["A warning"],
    }
    assert driver.calls == [
        (
            "test-database",
            "MATCH (person:Person {name: $name})\nRETURN person\n",
            {"name": "Ada"},
        )
    ]
    assert driver.query_result.data_called is True
    assert driver.query_result.consume_called is True


def test_named_query_applies_identifier_replacements(
    backend: tuple[Neo4jBackend, FakeDriver],
) -> None:
    instance, driver = backend

    instance.execute("identifiers.by_label", identifiers={"label": "Movie"}, limit=5)

    assert driver.calls[0][1] == "MATCH (node:Movie)\nRETURN node\n"
    assert driver.calls[0][2] == {"limit": 5}


def test_direct_query_execution_strips_leading_backslash(
    backend: tuple[Neo4jBackend, FakeDriver],
) -> None:
    instance, driver = backend

    instance.execute("\\RETURN $value AS value", value=42)

    assert driver.calls == [("test-database", "RETURN $value AS value", {"value": 42})]


def test_missing_named_query_raises(backend: tuple[Neo4jBackend, FakeDriver]) -> None:
    instance, _ = backend

    with pytest.raises(ValueError, match="Query 'missing' not found"):
        instance.execute("missing")


def test_read_only_status_is_cached(backend: tuple[Neo4jBackend, FakeDriver]) -> None:
    instance, driver = backend
    driver.access = "read-only"

    assert instance._is_read_only is True
    driver.access = "read-write"
    assert instance._is_read_only is True
    assert driver.sessions == ["system"]
    assert driver.calls[0][2] == {"database": "test-database"}


def test_writable_database_rejects_safe_direct_execution(
    backend: tuple[Neo4jBackend, FakeDriver],
) -> None:
    instance, driver = backend

    assert instance._is_read_only is False
    assert instance._is_read_only is False

    with pytest.raises(RuntimeError, match="only allowed in read-only mode"):
        instance.execute_safe("\\RETURN 1")

    assert driver.sessions == ["system"]
    assert len(driver.calls) == 1


def test_read_only_database_allows_safe_direct_execution(
    backend: tuple[Neo4jBackend, FakeDriver],
) -> None:
    instance, driver = backend
    driver.access = "read-only"

    result = instance.execute_safe("\\RETURN $value AS value", value=42)

    assert result["data"] == [{"person": {"name": "Ada", "aliases": ["A", "Countess"]}}]
    assert driver.calls[1] == (
        "test-database",
        "RETURN $value AS value",
        {"value": 42},
    )


def test_unknown_database_access_raises_runtime_error(monkeypatch: pytest.MonkeyPatch) -> None:
    driver = FakeDriver(database_missing=True)
    monkeypatch.setattr(
        neo4j_backend_module.GraphDatabase,
        "driver",
        staticmethod(lambda uri, auth: driver),
    )
    instance = Neo4jBackend(
        path=str(QUERY_ROOT),
        settings=SimpleNamespace(
            neo4j_uri="neo4j://example.invalid",
            neo4j_username="user",
            neo4j_password="password",
            neo4j_database="missing-db",
        ),
    )

    with pytest.raises(RuntimeError, match="Cannot determine access mode.*missing-db"):
        _ = instance._is_read_only


def test_close_closes_driver(backend: tuple[Neo4jBackend, FakeDriver]) -> None:
    instance, driver = backend

    instance.close()

    assert driver.closed is True
