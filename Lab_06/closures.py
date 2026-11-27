from collections.abc import Callable


def make_counter(start: int = 0) -> Callable[[], int]:
    """Return a counter with its own state."""
    value = start

    def increment() -> int:
        nonlocal value
        value += 1
        return value

    return increment


def make_normalizer(ignore_case: bool = True) -> Callable[[str], str]:
    """Return a function that normalizes search queries."""

    def normalize(query: str) -> str:
        compact = " ".join(query.split())
        return compact.casefold() if ignore_case else compact

    return normalize
