from pathlib import Path
from typing import Any

import pytest

from qcypher.backends.base_backend import BaseBackend


class EchoBackend(BaseBackend):
    def execute(self, query_name: str, identifiers: dict[str, str] | None = None, **params: Any) -> str:
        query, _ = self.query_registry.load(query_name, identifiers)
        return query


def test_base_backend_refreshes_registry_and_defaults_to_writable(tmp_path: Path) -> None:
    backend = EchoBackend(tmp_path, extensions=[".cypher"])
    query_path = tmp_path / "sample.cypher"
    query_path.write_text("RETURN 42", encoding="utf-8")

    backend.refresh()

    assert backend._is_read_only is False
    assert backend.execute("sample") == "RETURN 42"


def test_base_backend_rejects_safe_execution_by_default(tmp_path: Path) -> None:
    backend = EchoBackend(tmp_path, extensions="cypher")

    with pytest.raises(RuntimeError, match="only allowed in read-only mode"):
        backend.execute_safe("RETURN 42")
