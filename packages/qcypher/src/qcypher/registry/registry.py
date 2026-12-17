import re
from pathlib import Path

from .utils import normalize_extensions, replace_identifiers


class QueryRegistry:
    IDENTIFIER_PATTERN = re.compile(r"\{([A-Za-z_][A-Za-z0-9_]*)\}")

    def __init__(self, path=None, extensions=[".cypher"]):
        if path is None:
            path = Path(__file__).parent.parent / "queries"
        self.path = Path(path)
        self.extensions = normalize_extensions(extensions)

        self.registry = {}
        self.refresh()

    def refresh(self):
        self.registry.clear()
        all_query_paths = []
        for ext in self.extensions:
            all_query_paths.extend(self.path.rglob(f"*.{ext}"))

        for query_path in all_query_paths:
            extension = query_path.suffix.lstrip(".")
            name = query_path.relative_to(self.path).with_suffix("").as_posix().replace("/", ".")
            self.registry[name] = (query_path.read_text(encoding="utf-8"), extension)

    def load(self, name, identifiers=None):
        if name not in self.registry:
            raise ValueError(
                f"Query '{name}' not found in registry. Available queries: {list(self.registry.keys())}"
            )

        query, extension = self.registry[name]
        if identifiers is not None:
            query = replace_identifiers(self.IDENTIFIER_PATTERN, query, identifiers)
        return query, extension
