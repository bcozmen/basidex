from neo4j.graph import Node, Path, Relationship
from neo4j.time import Date, DateTime, Duration, Time


def normalize(value):
    if isinstance(value, (DateTime, Date, Time)):
        return value.iso_format()

    if isinstance(value, Duration):
        return str(value)

    if isinstance(value, Node):
        return {
            "id": value.element_id,
            "labels": list(value.labels),
            "properties": normalize(dict(value)),
        }

    if isinstance(value, Relationship):
        return {
            "id": value.element_id,
            "type": value.type,
            "start_node_id": value.start_node.element_id,
            "end_node_id": value.end_node.element_id,
            "properties": normalize(dict(value)),
        }

    if isinstance(value, Path):
        return {
            "nodes": normalize(list(value.nodes)),
            "relationships": normalize(list(value.relationships)),
        }

    if isinstance(value, dict):
        return {k: normalize(v) for k, v in value.items()}

    if isinstance(value, (list, tuple)):
        return [normalize(v) for v in value]

    return value
