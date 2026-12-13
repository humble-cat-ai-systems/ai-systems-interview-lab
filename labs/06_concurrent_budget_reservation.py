"""Lab 06: Concurrent Budget Overspend vs. Pre-Dispatch Reservation.

Demonstrates why polling a shared org balance across concurrent workers
overspends under race conditions, and how atomic pre-dispatch reservation
((worst_case_input + max_output) * max_attempts with short TTL lease expiry) +
post-call usage reconciliation enforces strict budget caps.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import json
import sys
import threading
import time
import uuid
from pathlib import Path
from typing import Any

if __package__ is None:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from labs.mock_llm import SimulatedOrgLedger

BUDGET_USD = 1.00
WORST_CASE_INPUT_TOKENS = 40_000
MAX_OUTPUT_TOKENS = 10_000
MAX_ATTEMPTS = 2
PRICE_PER_TOKEN_USD = 2.50 / 1_000_000  # Blended worst-case ceiling rate
WORST_CASE_CALL_USD = round(
    (WORST_CASE_INPUT_TOKENS + MAX_OUTPUT_TOKENS) * MAX_ATTEMPTS * PRICE_PER_TOKEN_USD,
    4,
)  # $0.25 per worst-case reserved request
ACTUAL_CALL_USD = 0.18


class _ReservationLedger:
    """Atomic authorize/settle budget ledger with short-TTL lease reclamation."""

    def __init__(self, budget_usd: float, default_ttl_s: float = 0.25) -> None:
        self.budget_usd = budget_usd
        self.default_ttl_s = default_ttl_s
        self.spent_usd = 0.0
        # reservation_id -> (hold_usd, expires_at_monotonic)
        self._holds: dict[str, tuple[float, float]] = {}
        self._lock = threading.Lock()

    def _reclaim_expired_locked(self, now: float) -> None:
        expired_ids = [rid for rid, (_, exp) in self._holds.items() if exp <= now]
        for rid in expired_ids:
            del self._holds[rid]

    @property
    def reserved_usd(self) -> float:
        with self._lock:
            self._reclaim_expired_locked(time.monotonic())
            return sum(h for h, _ in self._holds.values())

    def try_reserve(self, hold_usd: float, ttl_s: float | None = None) -> str | None:
        now = time.monotonic()
        with self._lock:
            self._reclaim_expired_locked(now)
            active_reserved = sum(h for h, _ in self._holds.values())
            available = self.budget_usd - (self.spent_usd + active_reserved)
            if available + 1e-9 < hold_usd:
                return None
            rid = uuid.uuid4().hex[:12]
            self._holds[rid] = (hold_usd, now + (ttl_s if ttl_s is not None else self.default_ttl_s))
            return rid

    def settle(self, rid: str, actual_usd: float) -> None:
        with self._lock:
            self._holds.pop(rid, None)
            self.spent_usd += actual_usd


def _run_broken_workers(num_workers: int = 8) -> dict[str, Any]:
    ledger = SimulatedOrgLedger(budget_usd=BUDGET_USD)
    dispatched = 0
    lock = threading.Lock()
    barrier = threading.Barrier(num_workers)

    def worker() -> None:
        nonlocal dispatched
        barrier.wait()
        if ledger.remaining_naive() >= WORST_CASE_CALL_USD:
            with lock:
                dispatched += 1
            ledger.settle_direct(ACTUAL_CALL_USD)

    with ThreadPoolExecutor(max_workers=num_workers) as pool:
        list(pool.map(lambda _: worker(), range(num_workers)))

    return {
        "budget_usd": BUDGET_USD,
        "workers_dispatched": dispatched,
        "actual_spent_usd": round(ledger.spent_usd, 2),
        "overspent": ledger.spent_usd > BUDGET_USD + 1e-9,
    }


def _run_fixed_workers(num_workers: int = 8) -> dict[str, Any]:
    ledger = _ReservationLedger(budget_usd=BUDGET_USD)
    dispatched = 0
    rejected = 0
    lock = threading.Lock()
    barrier = threading.Barrier(num_workers)

    def worker() -> None:
        nonlocal dispatched, rejected
        barrier.wait()
        rid = ledger.try_reserve(WORST_CASE_CALL_USD)
        if rid is not None:
            with lock:
                dispatched += 1
            actual = 0.0
            try:
                time.sleep(0.004)  # Symmetric network/inference latency window
                actual = ACTUAL_CALL_USD
            finally:
                ledger.settle(rid, actual)
        else:
            with lock:
                rejected += 1

    with ThreadPoolExecutor(max_workers=num_workers) as pool:
        list(pool.map(lambda _: worker(), range(num_workers)))

    return {
        "budget_usd": BUDGET_USD,
        "worst_case_hold_usd": WORST_CASE_CALL_USD,
        "workers_dispatched": dispatched,
        "workers_rejected_safely": rejected,
        "actual_spent_usd": round(ledger.spent_usd, 2),
        "reserved_remaining_usd": round(ledger.reserved_usd, 2),
        "overspent": ledger.spent_usd > BUDGET_USD + 1e-9,
    }


def run() -> dict[str, Any]:
    """Compare naive balance polling vs. pre-dispatch atomic reservation w/ TTL."""
    return {
        "lab": "06_concurrent_budget_reservation",
        "title": "Concurrent Budget Reservation & Settlement",
        "broken": _run_broken_workers(),
        "fixed": _run_fixed_workers(),
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
