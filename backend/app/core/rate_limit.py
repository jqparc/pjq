from dataclasses import dataclass
from math import ceil
from threading import Lock
from time import monotonic


class RateLimitExceededError(Exception):
    def __init__(self, retry_after_seconds: int):
        self.retry_after_seconds = retry_after_seconds


@dataclass
class _Bucket:
    count: int
    reset_at: float


class InMemoryRateLimiter:
    def __init__(self) -> None:
        self._buckets: dict[str, _Bucket] = {}
        self._lock = Lock()

    def hit(self, key: str, *, max_attempts: int, window_seconds: int) -> None:
        now = monotonic()
        with self._lock:
            self._prune_expired_locked(now)

            bucket = self._buckets.get(key)
            if bucket is None or now >= bucket.reset_at:
                self._buckets[key] = _Bucket(
                    count=1,
                    reset_at=now + window_seconds,
                )
                return

            if bucket.count >= max_attempts:
                raise RateLimitExceededError(
                    retry_after_seconds=max(1, ceil(bucket.reset_at - now)),
                )

            bucket.count += 1

    def reset(self) -> None:
        with self._lock:
            self._buckets.clear()

    def _prune_expired_locked(self, now: float) -> None:
        expired_keys = [
            key for key, bucket in self._buckets.items() if now >= bucket.reset_at
        ]
        for key in expired_keys:
            del self._buckets[key]


rate_limiter = InMemoryRateLimiter()
