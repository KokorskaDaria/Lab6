import pytest

from app import make_search
from closures import make_normalizer
from decorators import cached


def test_ttl_and_cache_clear() -> None:
    now = 10.0
    calls: list[int] = []

    @cached(ttl=2.0, time_fn=lambda: now)
    def double(value: int) -> int:
        calls.append(value)
        return value * 2

    assert double(3) == double(3) == 6
    assert calls == [3]
    now = 12.0
    assert double(3) == 6
    assert calls == [3, 3]
    double.cache_clear()
    assert double(3) == 6
    assert calls == [3, 3, 3]


def test_args_kwargs_and_predicate() -> None:
    calls: list[int] = []

    @cached()
    def calculate(value: int, *, scale: int, offset: int) -> int:
        calls.append(value)
        return value * scale + offset

    assert calculate(2, scale=3, offset=1) == calculate(2, offset=1, scale=3) == 7
    assert calculate(2, scale=4, offset=1) == 9
    assert calculate(4, scale=3, offset=1) == 13
    assert calls == [2, 2, 4]
    assert calculate.cache_invalidate(lambda args, kw: args == (2,) and kw["scale"] == 3) == 1
    assert calculate(2, scale=3, offset=1) == 7
    assert calculate(2, scale=4, offset=1) == 9
    assert calls == [2, 2, 4, 2]


def test_failed_calls_are_not_cached() -> None:
    calls: list[int] = []

    @cached()
    def fail() -> None:
        calls.append(1)
        raise RuntimeError

    for _ in range(2):
        with pytest.raises(RuntimeError):
            fail()
    assert len(calls) == 2


def test_normalized_search_and_invalidation() -> None:
    lookups: list[str] = []
    timings: list[str] = []
    search = make_search(
        ("Python Basics", "Databases", "Functional Python"), lookups.append, timings.append
    )
    normalize = make_normalizer()
    assert search(normalize("  PYTHON "), limit=1) == ("Python Basics",)
    assert search(normalize("python"), limit=1) == ("Python Basics",)
    assert len(lookups) == len(timings) == 1
    assert search.cache_invalidate(lambda args, kw: args == ("python",) and kw["limit"] == 1) == 1
    assert search("python", limit=1) == ("Python Basics",)
    assert len(lookups) == len(timings) == 2


def test_invalid_ttl() -> None:
    with pytest.raises(ValueError):
        cached(ttl=-1)
