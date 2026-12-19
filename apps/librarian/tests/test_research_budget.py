from concurrent.futures import ThreadPoolExecutor
from contextvars import copy_context

from librarian.services.research_budget import (
    claim_research_call,
    research_budget,
    stream_with_research_budget,
)


def test_research_budget_caps_calls_and_resets_per_request() -> None:
    with research_budget(2) as budget:
        assert claim_research_call()
        assert claim_research_call()
        assert not claim_research_call()
        assert budget.calls == 2

    with research_budget(1):
        assert claim_research_call()
        assert not claim_research_call()


def test_research_budget_is_thread_safe_for_parallel_tool_calls() -> None:
    with research_budget(10) as budget:
        context = copy_context()
        with ThreadPoolExecutor(max_workers=20) as executor:
            outcomes = list(executor.map(lambda _: context.copy().run(claim_research_call), range(20)))

    assert sum(outcomes) == 10
    assert budget.calls == 10


def test_stream_budget_survives_yields_and_does_not_leak() -> None:
    def fake_stream():
        yield claim_research_call()
        yield claim_research_call()
        yield claim_research_call()

    assert list(stream_with_research_budget(fake_stream(), max_calls=2)) == [
        True,
        True,
        False,
    ]
    assert claim_research_call()
