from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar, copy_context
from dataclasses import dataclass, field
from threading import Lock
from typing import TypeVar

T = TypeVar("T")


@dataclass
class ResearchBudget:
    max_calls: int
    calls: int = 0
    _lock: Lock = field(default_factory=Lock, repr=False)

    def claim(self) -> bool:
        with self._lock:
            if self.calls >= self.max_calls:
                return False
            self.calls += 1
            return True


_active_budget: ContextVar[ResearchBudget | None] = ContextVar(
    "librarian_research_budget", default=None
)


@contextmanager
def research_budget(max_calls: int) -> Iterator[ResearchBudget]:
    budget = ResearchBudget(max_calls=max_calls)
    token = _active_budget.set(budget)
    try:
        yield budget
    finally:
        _active_budget.reset(token)


def claim_research_call() -> bool:
    """Reserve one tool call in the current request's shared budget."""
    budget = _active_budget.get()
    return budget is None or budget.claim()


def stream_with_research_budget(stream: Iterator[T], max_calls: int) -> Iterator[T]:
    """Advance a stream in one isolated context carrying its tool-call budget.

    LangGraph may resume a synchronous stream in a different context after a
    yield. Advancing the iterator through the same copied Context keeps
    ContextVar tokens and parallel tool-call propagation correctly scoped.
    """
    stream_context = copy_context()
    stream_context.run(_active_budget.set, ResearchBudget(max_calls=max_calls))
    iterator = iter(stream)
    try:
        while True:
            try:
                yield stream_context.run(next, iterator)
            except StopIteration:
                return
    finally:
        close = getattr(iterator, "close", None)
        if callable(close):
            stream_context.run(close)
