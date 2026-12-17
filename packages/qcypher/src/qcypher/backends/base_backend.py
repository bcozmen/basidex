from abc import ABC, abstractmethod

from ..registry import QueryRegistry


class BaseBackend(ABC):
    def __init__(self, path, extensions):
        self.query_registry = QueryRegistry(path, extensions=extensions)

    def refresh(self):
        self.query_registry.refresh()

    @property
    def _is_read_only(self):
        """Check whether the configured database is read-only."""
        return False

    @abstractmethod
    def execute(self, query_name, identifiers=None, **vars):
        """\\str -> execute directly
        str -> execute with identifiers
        """
        raise NotImplementedError("Subclasses must implement the 'execute' method.")

    def execute_safe(self, query, identifiers=None, **vars):
        if not self._is_read_only:
            raise RuntimeError("Direct query execution is only allowed in read-only mode.")
        return self.execute(query, identifiers=identifiers, **vars)
