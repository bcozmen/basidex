"""Call the configured chat model directly and print its parsed answer."""

from __future__ import annotations

from .common import create_manager, print_visible_output


def main() -> None:
    manager = create_manager()
    response = manager.llm.invoke(
        "Explain retrieval-augmented generation in two concise sentences."
    )
    print_visible_output(manager, response)


if __name__ == "__main__":
    main()