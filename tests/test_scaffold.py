from collections.abc import Callable

import pytest
from archivist import main as archivist_main
from clerk import main as clerk_main
from librarian import main as librarian_main
from models import hello as models_hello
from qcypher import hello as qcypher_hello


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


@pytest.mark.parametrize(
    ("hello", "expected"),
    [
        (models_hello, "Hello from models!"),
        (qcypher_hello, "Hello from qcypher!"),
    ],
)
def test_library_entry_points(hello: Callable[[], str], expected: str) -> None:
    assert hello() == expected
