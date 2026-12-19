from functools import cached_property
from typing import Protocol

from neo4j import GraphDatabase

from ..base_backend import BaseBackend
from .normalize import normalize


class Neo4jSettings(Protocol):
    neo4j_uri: str
    neo4j_username: str
    neo4j_password: str
    neo4j_database: str


class Neo4jBackend(BaseBackend):
    def __init__(self, path, settings: Neo4jSettings):
        """Create the driver and verify that the server is reachable."""
        super().__init__(path + "/cypher", extensions=[".cypher"])

        self.driver = GraphDatabase.driver(
            settings.neo4j_uri,
            auth=(settings.neo4j_username, settings.neo4j_password),
        )
        self.driver.verify_connectivity()
        self.database = settings.neo4j_database

    def get_session(self):
        return self.driver.session(database=self.database)

    def close(self):
        self.driver.close()

    def health(self):
        """Run a minimal query against the configured database."""
        with self.get_session() as session:
            session.run("RETURN 1").consume()

    def execute(self, query_name, identifiers=None, **params):
        if query_name.startswith("\\"):
            query = query_name[1:]
        else:
            query, _ = self.query_registry.load(query_name, identifiers)

        with self.get_session() as session:
            result = session.run(query, **params)
            data = normalize(result.data())
            notifications = self._parse_notifications(result.consume())

            return {"data": data, "notifications": notifications}

    def _parse_notifications(self, summary):
        notifications = []
        for notification in summary.gql_status_objects:
            severity = getattr(notification, "raw_severity", None)

            if severity == "WARNING":
                notifications.append(notification.status_description)
        return notifications

    @cached_property
    def _is_read_only(self):
        """Check whether the configured database is read-only."""

        with self.driver.session(database="system") as session:
            result = session.run(
                """
                SHOW DATABASES
                YIELD name, access
                WHERE name = $database
                RETURN access
                """,
                database=self.database,
            )

            record = result.single()

            if record is None:
                raise RuntimeError(f"Cannot determine access mode for database '{self.database}'")

            return record["access"] == "read-only"
