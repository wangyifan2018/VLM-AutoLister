"""Simple in-memory sliding-window rate limiter (per-process)."""

from __future__ import annotations

import time
from collections import defaultdict


class SlidingWindowLimiter:
    """Allow at most `max_events` per `window_seconds` per key."""

    def __init__(self, max_events: int, window_seconds: float = 60.0) -> None:
        self._max = max(0, max_events)
        self._window = window_seconds
        self._hits: dict[str, list[float]] = defaultdict(list)
        self._last_prune: float = 0.0

    def _prune_stale(self, now: float) -> None:
        """Remove entries for keys that have had no hits within the window.

        Runs at most once per window period to bound the O(n) scan cost.
        """
        if now - self._last_prune < self._window:
            return
        self._last_prune = now
        cutoff = now - self._window
        stale = [k for k, v in self._hits.items() if not any(t > cutoff for t in v)]
        for k in stale:
            del self._hits[k]

    def allow(self, key: str) -> bool:
        if self._max == 0:
            return True
        now = time.monotonic()
        bucket = self._hits[key]
        cutoff = now - self._window
        bucket[:] = [t for t in bucket if t > cutoff]
        if len(bucket) >= self._max:
            return False
        bucket.append(now)
        self._prune_stale(now)
        return True
