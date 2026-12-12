"""Lab 06: Concurrent Budget Overspend vs. Pre-Dispatch Reservation.

Demonstrates why polling a shared org balance across concurrent workers
overspends under race conditions, and how atomic pre-dispatch reservation
((worst_case_input + max_output) * max_attempts with short TTL) + post-call
reconciliation enforces strict budget caps.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import json
import sys
import threading
from pathlib import Path
from typing import Any

if __package__ is None:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from labs.mock_llm import SimulatedOrgLedger

BUDGET_USD = 1.00
WORST_CASE_CALL_USD = 0.25
ACTUAL_CALL_USD = 0.18


class _ReservationLedger:
    """Atomic authorize/settle budget ledger (payment-style reservation + reconciliation)."""

    def __init__(self, budget_usd: float) -> None:
        self.budget_usd = budget_usd
        self.spent_usd = 0.0
        self.reserved_usd = 0.0
        self._lock = threading.Lock()

    def try_reserve(self, hold_usd: float) -> bool:
        with self._lock:
            available = self.budget_usd - (self.spent_usd + self.reserved_usd)
            if available + 1e-9 < hold_usd:
                return False
            self.reserved_usd += hold_usd
            return True

    def settle(self, hold_usd: float, actual_usd: float) -> None:
        with self._lock:
            self.reserved_usd = max(0.0, self.reserved_usd - hold_usd)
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
        if ledger.try_reserve(WORST_CASE_CALL_USD):
            with lock:
                dispatched += 1
            ledger.settle(WORST_CASE_CALL_USD, ACTUAL_CALL_USD)
        else:
            with lock:
                rejected += 1

    with ThreadPoolExecutor(max_workers=num_workers) as pool:
        list(pool.map(lambda _: worker(), range(num_workers)))

    return {
        "budget_usd": BUDGET_USD,
        "workers_dispatched": dispatched,
        "workers_rejected_safely": rejected,
        "actual_spent_usd": round(ledger.spent_usd, 2),
        "reserved_remaining_usd": round(ledger.reserved_usd, 2),
        "overspent": ledger.spent_usd > BUDGET_USD + 1e-9,
    }


def run() -> dict[str, Any]:
    """Compare naive balance polling vs. pre-dispatch atomic reservation."""
    return {
        "lab": "06_concurrent_budget_reservation",
        "title": "Concurrent Budget Reservation & Settlement",
        "broken": _run_broken_workers(),
        "fixed": _run_fixed_workers(),
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
