from typing import Any

from neo4j.graph import Graph, Node, Path, Relationship
from neo4j.time import Date, DateTime, Duration, Time

from qcypher.backends.neo4j_backend.normalize import normalize


def test_normalize_temporal_values() -> None:
    values = {
        "datetime": DateTime(2026, 12, 17, 10, 30, 45),
        "date": Date(2026, 12, 17),
        "time": Time(10, 30, 45),
        "duration": Duration(days=2, hours=3),
    }

    normalized = normalize(values)

    assert normalized["datetime"] == values["datetime"].iso_format()
    assert normalized["date"] == values["date"].iso_format()
    assert normalized["time"] == values["time"].iso_format()
    assert normalized["duration"] == str(values["duration"])


def test_normalize_nodes_relationships_and_paths_recursively() -> None:
    graph = Graph()
    ada = Node(graph, "node-1", 1, ["Person"], {"name": "Ada"})
    grace = Node(graph, "node-2", 2, ["Person"], {"name": "Grace"})
    knows_type = graph.relationship_type("KNOWS")
    knows = knows_type(graph, "relationship-1", 3, {"since": 2020})
    knows._start_node = ada
    knows._end_node = grace
    path = Path(ada, knows)

    normalized: dict[str, Any] = normalize({"node": ada, "relationship": knows, "path": path})

    assert normalized["node"] == {
        "id": "node-1",
        "labels": ["Person"],
        "properties": {"name": "Ada"},
    }
    assert normalized["relationship"] == {
        "id": "relationship-1",
        "type": "KNOWS",
        "start_node_id": "node-1",
        "end_node_id": "node-2",
        "properties": {"since": 2020},
    }
    assert normalized["path"] == {
        "nodes": [normalized["node"], {
            "id": "node-2",
            "labels": ["Person"],
            "properties": {"name": "Grace"},
        }],
        "relationships": [normalized["relationship"]],
    }


def test_normalize_nested_sequences_and_plain_values() -> None:
    assert normalize((1, {"items": ["two", 3]})) == [1, {"items": ["two", 3]}]
    assert normalize(None) is None
