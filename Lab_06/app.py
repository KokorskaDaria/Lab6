from collections.abc import Callable

from closures import make_counter, make_normalizer
from decorators import CachedFunction, cached, retries, timed


def make_search(
    titles: tuple[str, ...],
    on_lookup: Callable[[str], None] = print,
    logger: Callable[[str], None] = print,
) -> CachedFunction[..., tuple[str, ...]]:
    """Create a cached search over a fixed catalogue."""
    normalize = make_normalizer()
    lookup_count = make_counter()

    @cached(ttl=30.0)
    @timed("catalogue lookup", logger=logger)
    def lookup(query: str, *, limit: int = 5) -> tuple[str, ...]:
        if limit < 0:
            raise ValueError("Limit must be non-negative")
        on_lookup(f"Lookup {lookup_count()}: {query!r}, limit={limit}")
        return tuple(title for title in titles if query in normalize(title))[:limit]

    return lookup


def main() -> None:
    normalize = make_normalizer()
    search = make_search(("Python Basics", "Functional Python", "Database Design"))
    query = normalize("  PYTHON ")
    print("Normalized query:", query)
    print("First search:", search(query, limit=2))
    print("Repeated search:", search(normalize("Python"), limit=2))
    print("Different limit:", search(query, limit=1))
    print("Removed entries:", search.cache_invalidate(lambda args, kwargs: args == (query,)))
    print("After invalidation:", search(query, limit=2))

    count = make_counter()

    @retries(attempts=3, exceptions=(TimeoutError,), sleep=lambda _: None, logger=print)
    def load() -> str:
        if count() < 3:
            raise TimeoutError("Temporary error")
        return "Catalogue ready"

    print(load())


if __name__ == "__main__":
    main()
