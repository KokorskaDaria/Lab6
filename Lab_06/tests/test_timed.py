import pytest

from decorators import timed


def test_timing_and_metadata() -> None:
    ticks = iter([0.0, 0.012345])
    messages: list[str] = []

    def work(value: int) -> int:
        """Square a number."""
        return value * value

    wrapped = timed("work", clock=ticks.__next__, logger=messages.append)(work)
    assert wrapped(5) == 25
    assert messages == ["[timed] work took 12.345 ms"]
    assert wrapped.__name__ == work.__name__
    assert wrapped.__doc__ == work.__doc__
    assert getattr(wrapped, "__wrapped__") is work


def test_timing_logs_exception() -> None:
    messages: list[str] = []
    ticks = iter([0.0, 0.5])

    @timed(unit="s", clock=ticks.__next__, logger=messages.append)
    def fail() -> None:
        raise RuntimeError("failed")

    with pytest.raises(RuntimeError, match="failed"):
        fail()
    assert messages == ["[timed] fail took 0.500 s"]
