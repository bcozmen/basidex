from collections.abc import Callable

import pytest
from archivist import main as archivist_main
from clerk import main as clerk_main
from librarian import main as librarian_main
from qcypher import LangChainBackend, Neo4jBackend


@pytest.mark.parametrize(
    ("main", "expected"),
    [
        (clerk_main, "Hello from clerk!\n"),
        (archivist_main, "Hello from archivist!\n"),
        (librarian_main, "Hello from librarian!\n"),
    ],
)
def test_app_entry_points(
    main: Callable[[], None], expected: str, capsys: pytest.CaptureFixture[str]
) -> None:
    main()

    assert capsys.readouterr().out == expected


def test_qcypher_exports_its_backend_api() -> None:
    assert LangChainBackend.__name__ == "LangChainBackend"
    assert Neo4jBackend.__name__ == "Neo4jBackend"
