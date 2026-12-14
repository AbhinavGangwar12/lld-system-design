import math
import threading
import time
from abc import ABC, abstractmethod
from collections import deque
from dataclasses import dataclass
from typing import Optional


# --- 1. Clock Abstraction (Deterministic Time) ---

class Clock(ABC):
    @abstractmethod
    def now_ms(self) -> int:
        ...


class SystemClock(Clock):
    def now_ms(self) -> int:
        return int(time.monotonic() * 1000)


class ManualClock(Clock):
    """Controllable clock for deterministic unit tests (no sleep needed)."""

    def __init__(self, start_ms: int = 0) -> None:
        self._now_ms = start_ms

    def now_ms(self) -> int:
        return self._now_ms

    def advance(self, delta_ms: int) -> None:
        if delta_ms < 0:
            raise ValueError("Cannot move clock backwards.")
        self._now_ms += delta_ms


# --- 2. Result Contract & Strategy Interface ---

@dataclass(frozen=True)
class RateLimitDecision:
    allowed: bool
    remaining: int
    retry_after_ms: int = 0


class RateLimiterStrategy(ABC):
    @abstractmethod
    def allow_request(self, clock: Clock) -> RateLimitDecision:
        ...


# --- 3. Concrete Stateful Strategies ---

class FixedWindowCounterStrategy(RateLimiterStrategy):
    def __init__(self, max_requests: int, window_ms: int) -> None:
        if max_requests <= 0 or window_ms <= 0:
            raise ValueError("max_requests and window_ms must be positive.")
        self.max_requests = max_requests
        self.window_ms = window_ms

        self._lock = threading.Lock()
        self._current_window: int = -1
        self._count: int = 0

    def allow_request(self, clock: Clock) -> RateLimitDecision:
        with self._lock:
            now_ms = clock.now_ms()
            window_id = now_ms // self.window_ms

            if window_id != self._current_window:
                self._current_window = window_id
                self._count = 0

            if self._count < self.max_requests:
                self._count += 1
                return RateLimitDecision(
                    allowed=True,
                    remaining=self.max_requests - self._count,
                )

            window_end_ms = (window_id + 1) * self.window_ms
            return RateLimitDecision(
                allowed=False,
                remaining=0,
                retry_after_ms=max(0, window_end_ms - now_ms),
            )


class TokenBucketStrategy(RateLimiterStrategy):
    def __init__(self, capacity: int, refill_rate_per_sec: float) -> None:
        if capacity <= 0 or refill_rate_per_sec <= 0:
            raise ValueError("capacity and refill_rate_per_sec must be positive.")
        self.capacity = capacity
        self.refill_rate_per_sec = refill_rate_per_sec

        self._lock = threading.Lock()
        self._tokens: float = float(capacity)
        self._last_refill_ms: Optional[int] = None

    def allow_request(self, clock: Clock) -> RateLimitDecision:
        with self._lock:
            now_ms = clock.now_ms()

            if self._last_refill_ms is None:
                self._last_refill_ms = now_ms
            else:
                elapsed_ms = max(0, now_ms - self._last_refill_ms)
                added_tokens = (elapsed_ms / 1000.0) * self.refill_rate_per_sec
                self._tokens = min(float(self.capacity), self._tokens + added_tokens)
                self._last_refill_ms = now_ms

            if self._tokens >= 1.0:
                self._tokens -= 1.0
                return RateLimitDecision(
                    allowed=True,
                    remaining=int(self._tokens),
                )

            tokens_needed = 1.0 - self._tokens
            retry_after_ms = math.ceil((tokens_needed / self.refill_rate_per_sec) * 1000)
            return RateLimitDecision(
                allowed=False,
                remaining=0,
                retry_after_ms=retry_after_ms,
            )


class SlidingWindowLogStrategy(RateLimiterStrategy):
    def __init__(self, max_requests: int, window_ms: int) -> None:
        if max_requests <= 0 or window_ms <= 0:
            raise ValueError("max_requests and window_ms must be positive.")
        self.max_requests = max_requests
        self.window_ms = window_ms

        self._lock = threading.Lock()
        self._timestamps: deque[int] = deque()

    def allow_request(self, clock: Clock) -> RateLimitDecision:
        with self._lock:
            now_ms = clock.now_ms()
            cutoff = now_ms - self.window_ms

            while self._timestamps and self._timestamps[0] <= cutoff:
                self._timestamps.popleft()

            if len(self._timestamps) < self.max_requests:
                self._timestamps.append(now_ms)
                return RateLimitDecision(
                    allowed=True,
                    remaining=self.max_requests - len(self._timestamps),
                )

            oldest_expiry_ms = self._timestamps[0] + self.window_ms
            return RateLimitDecision(
                allowed=False,
                remaining=0,
                retry_after_ms=max(0, oldest_expiry_ms - now_ms),
            )


# --- 4. Context: Multi-Tenant Rate Limiter Service ---

class RateLimiterService:
    def __init__(self, clock: Optional[Clock] = None) -> None:
        self._clock = clock or SystemClock()
        self._registry_lock = threading.Lock()
        self._tenants: dict[str, RateLimiterStrategy] = {}

    def set_tenant_strategy(self, tenant_id: str, strategy: RateLimiterStrategy) -> None:
        """Assigns or hot-swaps a tenant's rate-limiting strategy safely."""
        with self._registry_lock:
            self._tenants[tenant_id] = strategy

    def remove_tenant(self, tenant_id: str) -> None:
        with self._registry_lock:
            self._tenants.pop(tenant_id, None)

    def allow_request(self, tenant_id: str) -> RateLimitDecision:
        # Hold registry lock only long enough to grab the strategy reference
        with self._registry_lock:
            strategy = self._tenants.get(tenant_id)

        if strategy is None:
            raise KeyError(f"No rate-limiting strategy configured for tenant '{tenant_id}'.")

        # Per-tenant lock inside strategy executes without blocking other tenants
        return strategy.allow_request(self._clock)


# --- 5. Deterministic Tests + Concurrency Check ---

if __name__ == "__main__":
    clock = ManualClock(start_ms=1000)
    service = RateLimiterService(clock=clock)

    # Tenant A: Token Bucket (burst 2, refills 1 token/sec)
    service.set_tenant_strategy("tenant_a", TokenBucketStrategy(capacity=2, refill_rate_per_sec=1.0))
    # Tenant B: Sliding Window Log (2 requests per 1000ms)
    service.set_tenant_strategy("tenant_b", SlidingWindowLogStrategy(max_requests=2, window_ms=1000))

    print("Tenant A req 1:", service.allow_request("tenant_a"))  # allowed, remaining=1
    print("Tenant A req 2:", service.allow_request("tenant_a"))  # allowed, remaining=0
    print("Tenant A req 3:", service.allow_request("tenant_a"))  # rejected, retry_after_ms=1000

    clock.advance(1000)
    print("Tenant A after 1s:", service.allow_request("tenant_a"))  # allowed, remaining=0

    # Hot-swap Tenant A to Fixed Window Counter (3 requests per 5000ms)
    service.set_tenant_strategy("tenant_a", FixedWindowCounterStrategy(max_requests=3, window_ms=5000))
    print("Tenant A post-swap:", service.allow_request("tenant_a"))  # allowed, remaining=2

    # Concurrent burst test on Tenant B (only 2 should pass)
    results: list[RateLimitDecision] = []
    results_lock = threading.Lock()

    def worker() -> None:
        decision = service.allow_request("tenant_b")
        with results_lock:
            results.append(decision)

    threads = [threading.Thread(target=worker) for _ in range(10)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    allowed_count = sum(1 for r in results if r.allowed)
    print(f"Tenant B concurrent burst: {allowed_count}/10 allowed (expected 2)")