import pytest

from closures import make_counter
from decorators import retries


def test_third_attempt_with_backoff() -> None:
    count = make_counter()
    waits: list[float] = []
    messages: list[str] = []

    @retries(
        exceptions=(TimeoutError,),
        delay=0.25,
        backoff=2,
        jitter=0.25,
        random_fn=lambda: 0.5,
        sleep=waits.append,
        logger=messages.append,
    )
    def load() -> str:
        if count() < 3:
            raise TimeoutError
        return "ok"

    assert load() == "ok"
    assert waits == [0.375, 0.625]
    assert len(messages) == 2


def test_final_and_unhandled_exceptions() -> None:
    waits: list[float] = []

    @retries(attempts=1, exceptions=(TimeoutError,), sleep=waits.append)
    def timeout() -> None:
        raise TimeoutError("offline")

    @retries(exceptions=(TimeoutError,), sleep=waits.append)
    def fail() -> None:
        raise ValueError("invalid")

    with pytest.raises(TimeoutError, match="offline"):
        timeout()
    with pytest.raises(ValueError, match="invalid"):
        fail()
    assert waits == []


def test_invalid_attempt_count() -> None:
    with pytest.raises(ValueError):
        retries(attempts=0)
