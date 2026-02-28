"""Utilities for estimating live refresh rate from frame timestamps."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from time import perf_counter


@dataclass
class RefreshSampler:
    """Sliding-window Hz estimator."""

    window_sec: float = 1.0
    min_hz: float = 10.0
    max_hz: float = 1000.0
    _timestamps: deque[float] = field(default_factory=deque)

    def add_frame(self, now: float | None = None) -> float | None:
        """Record a frame timestamp and return averaged Hz when possible."""
        t_now = perf_counter() if now is None else now
        self._timestamps.append(t_now)
        min_ts = t_now - self.window_sec
        while self._timestamps and self._timestamps[0] < min_ts:
            self._timestamps.popleft()

        if len(self._timestamps) < 2:
            return None

        duration = self._timestamps[-1] - self._timestamps[0]
        if duration <= 0:
            return None

        hz = (len(self._timestamps) - 1) / duration
        if hz < self.min_hz or hz > self.max_hz:
            return None
        return hz
