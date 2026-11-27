from collections.abc import Callable
from functools import wraps
from random import random
from threading import Lock
from time import monotonic, perf_counter
from time import sleep as default_sleep
from typing import Literal, ParamSpec, Protocol, TypeVar, cast

P = ParamSpec("P")
R = TypeVar("R")
Result = TypeVar("Result", covariant=True)
Key = tuple[tuple[object, ...], tuple[tuple[str, object], ...]]
Predicate = Callable[[tuple[object, ...], dict[str, object]], bool]


class CachedFunction(Protocol[P, Result]):
    __name__: str
    __doc__: str | None

    @property
    def __wrapped__(self) -> Callable[P, Result]: ...

    def __call__(self, *args: P.args, **kwargs: P.kwargs) -> Result: ...

    def cache_clear(self) -> None: ...

    def cache_invalidate(self, predicate: Predicate) -> int: ...


def timed(
    label: str | None = None,
    *,
    unit: Literal["s", "ms", "us"] = "ms",
    logger: Callable[[str], None] = print,
    clock: Callable[[], float] = perf_counter,
) -> Callable[[Callable[P, R]], Callable[P, R]]:
    """Log elapsed time after success or failure."""
    factor = {"s": 1.0, "ms": 1e3, "us": 1e6}[unit]

    def decorate(func: Callable[P, R]) -> Callable[P, R]:
        name = label or func.__name__

        @wraps(func)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            start = clock()
            try:
                return func(*args, **kwargs)
            finally:
                elapsed = (clock() - start) * factor
                logger(f"[timed] {name} took {elapsed:.3f} {unit}")

        return wrapper

    return decorate


def retries(
    attempts: int = 3,
    exceptions: tuple[type[BaseException], ...] = (Exception,),
    delay: float = 0.0,
    backoff: float = 1.0,
    jitter: float = 0.0,
    *,
    sleep: Callable[[float], None] = default_sleep,
    logger: Callable[[str], None] = lambda _: None,
    random_fn: Callable[[], float] = random,
) -> Callable[[Callable[P, R]], Callable[P, R]]:
    """Retry selected exceptions with increasing delays."""
    if attempts < 1 or delay < 0 or backoff < 1 or jitter < 0:
        raise ValueError("Invalid retry settings")

    def decorate(func: Callable[P, R]) -> Callable[P, R]:
        @wraps(func)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            for attempt in range(1, attempts):
                try:
                    return func(*args, **kwargs)
                except exceptions as error:
                    wait = delay * backoff ** (attempt - 1)
                    if jitter:
                        wait += random_fn() * jitter
                    logger(f"[retries] attempt {attempt} failed: {error!r}; waiting {wait:.3f}s")
                    sleep(wait)
            try:
                return func(*args, **kwargs)
            except exceptions as error:
                logger(f"[retries] failed after {attempts} attempts: {error!r}")
                raise

        return wrapper

    return decorate


def cached(
    *, ttl: float | None = None, time_fn: Callable[[], float] = monotonic
) -> Callable[[Callable[P, R]], CachedFunction[P, R]]:
    """Memoize hashable arguments and expose cache invalidation."""
    if ttl is not None and ttl < 0:
        raise ValueError("TTL must be non-negative")

    def decorate(func: Callable[P, R]) -> CachedFunction[P, R]:
        entries: dict[Key, tuple[float | None, R]] = {}
        lock = Lock()
        revision = 0

        @wraps(func)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            key: Key = (args, tuple(sorted(kwargs.items())))
            with lock:
                entry = entries.get(key)
                if entry is not None:
                    expires, value = entry
                    if expires is None or time_fn() < expires:
                        return value
                    del entries[key]
                started = revision
            result = func(*args, **kwargs)
            with lock:
                if started == revision:
                    expires = None if ttl is None else time_fn() + ttl
                    entries[key] = (expires, result)
            return result

        def cache_clear() -> None:
            nonlocal revision
            with lock:
                revision += 1
                entries.clear()

        def cache_invalidate(predicate: Predicate) -> int:
            nonlocal revision
            with lock:
                keys = [key for key in entries if predicate(key[0], dict(key[1]))]
                revision += 1
                for key in keys:
                    del entries[key]
                return len(keys)

        setattr(wrapper, "cache_clear", cache_clear)
        setattr(wrapper, "cache_invalidate", cache_invalidate)
        return cast(CachedFunction[P, R], wrapper)

    return decorate
