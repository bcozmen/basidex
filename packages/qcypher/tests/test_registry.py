from pathlib import Path

import pytest

from qcypher.registry import QueryRegistry


QUERY_ROOT = Path(__file__).parent / "queries"


def test_registry_discovers_nested_queries_and_normalizes_extensions() -> None:
    registry = QueryRegistry(QUERY_ROOT, extensions=[".cypher", "prompt"])

    assert registry.extensions == ["cypher", "prompt"]
    assert "cypher.people.find_by_name" in registry.registry
    assert "cypher.identifiers.by_label" in registry.registry
    assert registry.registry["prompts.summarize"][1] == "prompt"


def test_registry_loads_nested_query_and_extension() -> None:
    registry = QueryRegistry(QUERY_ROOT / "cypher")

    query, extension = registry.load("people.find_by_name")

    assert query == "MATCH (person:Person {name: $name})\nRETURN person\n"
    assert extension == "cypher"


def test_registry_replaces_identifiers_without_changing_parameters() -> None:
    registry = QueryRegistry(QUERY_ROOT / "cypher")

    query, extension = registry.load("identifiers.by_label", {"label": "Movie"})

    assert extension == "cypher"
    assert query == "MATCH (node:Movie)\nRETURN node\n"


def test_registry_replaces_repeated_identifiers(tmp_path: Path) -> None:
    query_path = tmp_path / "repeated.cypher"
    query_path.write_text(
        "MATCH (a:{label})-[:KNOWS]->(b:{label}) RETURN a, b", encoding="utf-8"
    )
    registry = QueryRegistry(tmp_path)

    query, _ = registry.load("repeated", {"label": "Person"})

    assert query == "MATCH (a:Person)-[:KNOWS]->(b:Person) RETURN a, b"


def test_registry_raises_for_missing_identifier() -> None:
    registry = QueryRegistry(QUERY_ROOT / "cypher")

    with pytest.raises(ValueError, match="Identifier 'label' not provided"):
        registry.load("identifiers.by_label", {})


def test_registry_raises_for_unknown_query_with_available_names() -> None:
    registry = QueryRegistry(QUERY_ROOT / "cypher")

    with pytest.raises(ValueError, match="Query 'missing' not found") as error:
        registry.load("missing")

    assert "people.find_by_name" in str(error.value)


def test_registry_refresh_picks_up_new_files(tmp_path: Path) -> None:
    query_dir = tmp_path / "nested"
    query_dir.mkdir()
    stale_query = tmp_path / "stale.cypher"
    stale_query.write_text("RETURN -1", encoding="utf-8")
    registry = QueryRegistry(tmp_path, extensions="cypher")
    stale_query.unlink()

    (query_dir / "new_query.cypher").write_text("RETURN 42", encoding="utf-8")
    registry.refresh()

    assert registry.load("nested.new_query") == ("RETURN 42", "cypher")
    assert "stale" not in registry.registry


def test_registry_uses_default_query_directory() -> None:
    registry = QueryRegistry()

    assert registry.path.is_dir()
    assert registry.extensions == ["cypher"]
    assert "cypher.search.fulltext" in registry.registry
